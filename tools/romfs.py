"""Read-only access to a local, extracted copy of the game's data files (romfs).

Formats: Zstandard (with the game's own dictionaries), SARC packs and BYML. Nothing here
writes, downloads or ships game data: the folder is the reader's own copy, named on the
command line or in OOT_ROMFS.

Zstandard comes from the standard library (Python 3.14+) or the `zstandard` package. It is
only needed to open real files; BYML and SARC parsing and their tests need the stdlib only.
"""
import os, struct
from pathlib import Path


class FormatError(ValueError):
    """The bytes are not the format they were opened as."""


# ---- Zstandard

def _zstd(dictionaries):
    """(decompress(data) -> bytes) using whichever zstd module is there."""
    try:
        from compression import zstd
    except ImportError:
        zstd = None
    if zstd:
        by_id = {}
        for raw in dictionaries:
            d = zstd.ZstdDict(raw)
            by_id[d.dict_id] = d
        def run(data):
            i = zstd.get_frame_info(data).dictionary_id
            return zstd.decompress(data, zstd_dict=_pick(by_id, i)) if i else zstd.decompress(data)
        return run
    try:
        import zstandard
    except ImportError:
        raise RuntimeError('opening game files needs Python 3.14+ or the "zstandard" package') from None
    by_id = {}
    for raw in dictionaries:
        d = zstandard.ZstdCompressionDict(raw)
        by_id[d.dict_id()] = d
    def run(data):
        i = zstandard.get_frame_parameters(data).dict_id
        z = zstandard.ZstdDecompressor(dict_data=_pick(by_id, i)) if i else zstandard.ZstdDecompressor()
        return z.decompressobj().decompress(data)
    return run


def _pick(by_id, i):
    if i not in by_id:
        raise FormatError(f'compressed with unknown dictionary {i}')
    return by_id[i]


# ---- SARC

def sarc(b):
    """{path: bytes} of a little-endian SARC pack."""
    if b[:4] != b'SARC' or b[6:8] != b'\xff\xfe':
        raise FormatError('not a little-endian SARC pack')
    header, data = struct.unpack_from('<H', b, 4)[0], struct.unpack_from('<I', b, 12)[0]
    count = struct.unpack_from('<H', b, header + 6)[0]
    nodes, names = header + 12, header + 12 + 16 * count + 8
    out = {}
    for i in range(count):
        _, attr, start, end = struct.unpack_from('<IIII', b, nodes + 16 * i)
        if not attr >> 24:
            raise FormatError('SARC entry without a name')
        o = names + (attr & 0xffffff) * 4
        if data + end > len(b) or start > end:
            raise FormatError('SARC entry runs past the end')
        out[b[o:b.index(0, o)].decode('utf-8')] = b[data + start:data + end]
    return out


# ---- BYML

class UInt(int):
    """A BYML unsigned integer (u32 or u64); plain int is a signed one."""


def byml(b):
    """The root node of a BYML file, as dicts, lists and scalars.

    All files are little-endian except GameData/GameDataList, which is big-endian."""
    if b[:2] not in (b'YB', b'BY'):
        raise FormatError('not a BYML file')
    try:
        return _byml(b)
    except FormatError:
        raise
    except (struct.error, IndexError, ValueError) as e:
        raise FormatError(f'damaged BYML: {e}') from None


def _byml(b):
    end, order = ('<', 'little') if b[:2] == b'YB' else ('>', 'big')
    _, keys_at, strings_at, root = struct.unpack_from(end + 'HIII', b, 2)
    u32 = lambda o: struct.unpack_from(end + 'I', b, o)[0]
    u24 = lambda o: int.from_bytes(b[o:o + 3], order)

    def table(o):
        if not o:
            return []
        if b[o] != 0xc2:
            raise FormatError('bad BYML string table')
        out = []
        for i in range(u24(o + 1)):
            s = o + u32(o + 4 + 4 * i)
            out.append(b[s:b.index(0, s)].decode('utf-8'))
        return out
    keys, strings = table(keys_at), table(strings_at)

    def value(t, o):
        if t == 0xa0: return strings[u32(o)]
        if t == 0xd0: return u32(o) != 0
        if t == 0xd1: return struct.unpack_from(end + 'i', b, o)[0]
        if t == 0xd2: return struct.unpack_from(end + 'f', b, o)[0]
        if t == 0xd3: return UInt(u32(o))
        if t == 0xd4: return struct.unpack_from(end + 'q', b, u32(o))[0]
        if t == 0xd5: return UInt(struct.unpack_from(end + 'Q', b, u32(o))[0])
        if t == 0xd6: return struct.unpack_from(end + 'd', b, u32(o))[0]
        if t == 0xa1:
            p = u32(o)
            return bytes(b[p + 4:p + 4 + u32(p)])
        if t == 0xff: return None
        if t in (0xc0, 0xc1, 0x20): return node(u32(o), t)
        raise FormatError(f'BYML node type 0x{t:02x} is not supported')

    def node(o, expected=None):
        t, n = b[o], u24(o + 1)
        if expected is not None and t != expected:
            raise FormatError('BYML node type does not match its reference')
        if t == 0xc0:
            at = o + 4 + (n + 3) // 4 * 4
            return [value(b[o + 4 + i], at + 4 * i) for i in range(n)]
        if t == 0xc1:
            return {keys[u24(o + 4 + 8 * i)]: value(b[o + 7 + 8 * i], o + 8 + 8 * i) for i in range(n)}
        if t == 0x20:  # keys are 32-bit hashes
            return {UInt(u32(o + 4 + 8 * i)): value(b[o + 4 + 8 * n + i], o + 8 + 8 * i) for i in range(n)}
        raise FormatError(f'BYML container type 0x{t:02x} is not supported')
    return node(root) if root else None


# ---- the folder

class Romfs:
    """One extracted romfs folder, opened read-only."""

    def __init__(self, root):
        self.root = Path(root)
        if not self.root.is_dir():
            raise FileNotFoundError('the romfs folder does not exist')
        self._run = None

    def files(self, folder, suffix=''):
        """Paths under `folder` with this suffix, relative to the romfs root, sorted."""
        base = self.root / folder
        return sorted(p.relative_to(self.root).as_posix() for p in base.rglob('*') if p.is_file() and p.name.endswith(suffix))

    def raw(self, rel):
        return (self.root / rel).read_bytes()

    def read(self, rel):
        """The file's bytes, decompressed when its name ends in .zs."""
        data = self.raw(rel)
        if not rel.endswith('.zs'):
            return data
        if self._run is None:
            plain = _zstd([])
            self._run = _zstd(sarc(plain(self.raw('Pack/ZsDic.pack.zs'))).values())
        return self._run(data)

    def byml(self, rel):
        return byml(self.read(rel))

    def pack(self, rel):
        return sarc(self.read(rel))

    def actor_pack(self, actor):
        return self.pack(f'Pack/Actor/{actor}.pack.zs')


def romfs_from(arg=None):
    path = arg or os.environ.get('OOT_ROMFS')
    if not path:
        raise SystemExit('name your own extracted romfs folder with --romfs or OOT_ROMFS')
    return Romfs(path)


# ---- parameter files inside packs

SHARED_PACK = 'Pack/ResidentCommon.pack.zs'

def file_path(ref):
    """'?Work/A/B.x.gyml' (how files refer to each other) -> 'A/B.x.bgyml' (how packs store them)."""
    ref = ref.lstrip('?')
    if ref.startswith('Work/'): ref = ref[5:]
    return ref[:-5] + '.bgyml' if ref.endswith('.gyml') else ref


def merge(base, over):
    """`over` on top of `base`; dicts merge key by key, anything else is replaced."""
    if not isinstance(base, dict) or not isinstance(over, dict): return over
    return {**base, **{k: merge(base[k], v) if k in base else v for k, v in over.items()}}


class Params:
    """Parameter files of one pack, with $parent inheritance applied on request.

    Many parents are not in the actor's own pack but in SHARED_PACK: pass that pack as `shared`,
    or those files resolve to None (never to a silently incomplete result).
    """

    def __init__(self, files, shared=None):
        self.files, self.shared = files, shared or {}

    def own(self, path):
        """The file as stored, or None when neither pack has it."""
        data = self.files.get(path) or self.shared.get(path)
        return None if data is None else byml(data)

    def chain(self, path):
        """[path, parent, grandparent, ...]; raises FormatError on a cycle."""
        out = []
        while path:
            if path in out: raise FormatError(f'$parent cycle at {path}')
            out.append(path)
            own = self.own(path)
            path = file_path(own['$parent']) if isinstance(own, dict) and own.get('$parent') else None
        return out

    def resolved(self, path):
        """The file with every parent merged in, or None when it or a parent is missing."""
        out = {}
        for p in reversed(self.chain(path)):
            own = self.own(p)
            if not isinstance(own, dict): return None
            out = merge(out, {k: v for k, v in own.items() if k != '$parent'})
        return out
