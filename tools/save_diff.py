#!/usr/bin/env python3
"""Diff two GameData save files of the same kind and propose evidence blocks.

Pure stdlib (mmh3 is not needed). Parses the container described in
docs/save-format.md, diffs every key (arrays element-wise, Binary by size+sha256,
Bool64bitKey list as a set), resolves names/confidence from data/keys/*.json,
data/keys64.json, data/key-name-leads.json and an optional private tsv.

Usage:
  python tools/save_diff.py BEFORE.sav AFTER.sav [--names names.tsv] [--json]
         [--action "what you did"] [--all-types]
The tsv needs a `name` column (other columns ignored) or one name per line;
every name is hashed with Murmur3 x86_32 seed 0. The tsv is read, never copied.
"""
import argparse, csv, glob, hashlib, json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAGIC = 0x01020304
TYPES = ["Bool", "BoolArray", "Int", "IntArray", "Float", "FloatArray", "Enum", "EnumArray",
         "Vector2", "Vector2Array", "Vector3", "Vector3Array", "String16", "String16Array",
         "String32", "String32Array", "String64", "String64Array", "Binary", "BinaryArray",
         "UInt", "UIntArray", "Int64", "Int64Array", "UInt64", "UInt64Array",
         "WString16", "WString16Array", "WString32", "WString32Array", "WString64",
         "WString64Array", "Bool64bitKey"]
INLINE = {"Bool", "Int", "Float", "Enum", "UInt"}
ESIZE = {"Int": 4, "Float": 4, "Enum": 4, "UInt": 4, "Vector2": 8, "Vector3": 12,
         "String16": 16, "String32": 32, "String64": 64, "WString16": 32, "WString32": 64,
         "WString64": 128, "Int64": 8, "UInt64": 8}
KINDS = {0xA3DB7114: "Game (progress.sav)", 0xA60BA395: "Option (option.sav)",
         0x26F3523B: "Caption (caption.sav)", 0xBE9F04BD: "Account (account.sav)"}
BUILD = "1.1.1"


def murmur3_32(text, seed=0):
    data = text.encode("utf-8") if isinstance(text, str) else bytes(text)
    h, n = seed, len(data)
    for i in range(0, n - n % 4, 4):
        k = struct.unpack_from("<I", data, i)[0]
        k = (k * 0xCC9E2D51) & 0xFFFFFFFF
        k = ((k << 15) | (k >> 17)) & 0xFFFFFFFF
        k = (k * 0x1B873593) & 0xFFFFFFFF
        h ^= k
        h = ((h << 13) | (h >> 19)) & 0xFFFFFFFF
        h = (h * 5 + 0xE6546B64) & 0xFFFFFFFF
    tail, k = data[n - n % 4:], 0
    if tail:
        for j, c in enumerate(tail):
            k |= c << (8 * j)
        k = (k * 0xCC9E2D51) & 0xFFFFFFFF
        k = ((k << 15) | (k >> 17)) & 0xFFFFFFFF
        k = (k * 0x1B873593) & 0xFFFFFFFF
        h ^= k
    h ^= n
    h ^= h >> 16
    h = (h * 0x85EBCA6B) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 0xC2B2AE35) & 0xFFFFFFFF
    h ^= h >> 16
    return h


class SaveError(Exception):
    pass


def _cstr(b, n):
    if b[:1] == b"\0" and any(b):
        b = b[1:]
        pre = "\\0"
    else:
        pre = ""
    e = b.find(b"\0")
    return pre + (b if e < 0 else b[:e]).decode("utf-8", "replace")


def _wstr(b):
    for i in range(0, len(b) - 1, 2):
        if b[i] == 0 and b[i + 1] == 0:
            b = b[:i]
            break
    return b.decode("utf-16le", "replace")


def _scalar(t, b, o):
    if t == "Int": return struct.unpack_from("<i", b, o)[0]
    if t in ("UInt", "Enum"): return struct.unpack_from("<I", b, o)[0]
    if t == "Float": return struct.unpack_from("<f", b, o)[0]
    if t == "Int64": return struct.unpack_from("<q", b, o)[0]
    if t == "UInt64": return struct.unpack_from("<Q", b, o)[0]
    if t == "Vector2": return list(struct.unpack_from("<2f", b, o))
    if t == "Vector3": return list(struct.unpack_from("<3f", b, o))
    n = ESIZE[t]
    if t.startswith("WString"): return _wstr(b[o:o + n])
    return _cstr(b[o:o + n], n)


def _blob(b):
    return {"size": len(b), "sha256": hashlib.sha256(b).hexdigest()[:16]}


def _data(t, b, off):
    """Return (value, end offset)."""
    if t == "Binary":
        n = struct.unpack_from("<I", b, off)[0]
        return _blob(b[off + 4:off + 4 + n]), off + 4 + n
    if t == "BinaryArray":
        n = struct.unpack_from("<I", b, off)[0]
        o, out = off + 4, []
        for _ in range(n):
            s = struct.unpack_from("<I", b, o)[0]
            out.append(_blob(b[o + 4:o + 4 + s]))
            o += 4 + s
        return out, o
    if t == "BoolArray":
        n = struct.unpack_from("<I", b, off)[0]
        w = (n + 31) // 32
        return [bool((struct.unpack_from("<I", b, off + 4 + (i >> 5) * 4)[0] >> (i & 31)) & 1)
                for i in range(n)], off + 4 + w * 4
    base = t[:-5] if t.endswith("Array") else t
    sz = ESIZE[base]
    if t.endswith("Array"):
        n = struct.unpack_from("<I", b, off)[0]
        if off + 4 + n * sz > len(b): raise SaveError(f"{t} array runs past end of file")
        return [_scalar(base, b, off + 4 + i * sz) for i in range(n)], off + 4 + n * sz
    if off + sz > len(b): raise SaveError(f"{t} value runs past end of file")
    return _scalar(base, b, off), off + sz


def parse(b):
    """Parse a container. Returns dict(kind, entries{hash:(type,value)}, bool64 set, warnings)."""
    if len(b) < 0x28: raise SaveError("file too small")
    magic, ver, ds = struct.unpack_from("<III", b, 0)
    if magic != MAGIC: raise SaveError(f"bad magic 0x{magic:08X}")
    if ds < 0x28 or ds > len(b) or (ds - 0x28) % 8: raise SaveError(f"bad data start 0x{ds:X}")
    warn, recs, tid = [], [], 0
    for o in range(0x28, ds, 8):
        h, v = struct.unpack_from("<II", b, o)
        if h == 0:
            tid = v
            if tid >= len(TYPES): raise SaveError(f"unknown type id {tid}")
            continue
        recs.append((h, TYPES[tid], v))
    entries, bool64, kind, nxt = {}, set(), None, ds
    for h, t, v in recs:
        if t in INLINE:
            if t == "Bool": val = v != 0
            elif t == "Int": val = struct.unpack("<i", struct.pack("<I", v))[0]
            elif t == "Float": val = struct.unpack("<f", struct.pack("<I", v))[0]
            else: val = v
            entries[h] = (t, val)
        elif t == "Bool64bitKey":
            kind = h
            if v:
                if v > len(b): raise SaveError("Bool64 list past end of file")
                n = (len(b) - v) // 8
                bool64 = {k for k in struct.unpack_from(f"<{n}Q", b, v) if k}
                nxt = len(b)
        else:
            if v > len(b): raise SaveError(f"{t} 0x{h:08X} points past end of file")
            if v != nxt: warn.append(f"{t} 0x{h:08X}: data at 0x{v:X}, expected 0x{nxt:X}")
            try:
                val, nxt = _data(t, b, v)
            except struct.error as e:
                raise SaveError(f"{t} 0x{h:08X}: {e}")
            entries[h] = (t, val)
    if nxt != len(b): warn.append(f"data area ends at 0x{nxt:X}, file is 0x{len(b):X} bytes")
    return {"version": ver, "kind": kind, "entries": entries, "bool64": bool64, "warnings": warn}


# ---------- name resolution ----------

def _jl(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def load_names(repo=ROOT, names_tsv=None):
    """hash -> dict(name, type, confidence, source). Best source first; never overwritten."""
    out = {}
    for f in sorted(glob.glob(str(repo / "data/keys/*.json"))):
        if f.endswith("index.json"): continue
        for e in _jl(f):
            if isinstance(e, dict) and "hash" in e:
                out[int(e["hash"], 16)] = {"name": e.get("name") or None, "type": e.get("type"),
                                           "confidence": e.get("confidence"),
                                           "meaning": e.get("meaning"), "source": "data/keys"}
    p = repo / "data/key-name-leads.json"
    if p.exists():
        for e in _jl(p).get("leads", []):
            h = int(e["hash"], 16)
            cur = out.get(h)
            if cur is None or not cur.get("name"):
                out[h] = {"name": e["candidateName"], "type": e.get("type"),
                          "confidence": e.get("confidence"), "meaning": None,
                          "source": "data/key-name-leads.json"}
    if names_tsv:
        csv.field_size_limit(1 << 30)  # the private tsv holds large default blobs
        with open(names_tsv, encoding="utf-8", newline="") as fh:
            rows = list(csv.reader(fh, delimiter="\t"))
        col = 0
        if rows and "name" in [c.strip().lower() for c in rows[0]]:
            col = [c.strip().lower() for c in rows[0]].index("name")
            rows = rows[1:]
        for r in rows:
            if len(r) <= col or not r[col].strip(): continue
            n = r[col].strip()
            h = murmur3_32(n)
            cur = out.get(h)
            if cur is None or not cur.get("name"):
                out[h] = {"name": n, "type": (cur or {}).get("type"), "confidence": "likely",
                          "meaning": (cur or {}).get("meaning"), "source": "private names tsv"}
    return out


def load_keys64(repo=ROOT):
    p = repo / "data/keys64.json"
    out = {}
    if p.exists():
        for e in _jl(p):
            out[int(e["key"], 16)] = e
    return out


# ---------- diff ----------

def _fmt(v):
    if isinstance(v, float): return f"{v:.9g}"
    if isinstance(v, dict) and "sha256" in v: return f"<{v['size']} bytes #{v['sha256'][:8]}>"
    if isinstance(v, list): return "[" + ", ".join(_fmt(x) for x in v) + "]"
    if isinstance(v, str): return json.dumps(v)
    return str(v)


def _same(a, b):
    if isinstance(a, float) and isinstance(b, float):
        return struct.pack("<f", a) == struct.pack("<f", b)  # also NaN-safe
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    return a == b


def _elem_changes(a, b):
    ch = []
    for i in range(max(len(a), len(b))):
        x = a[i] if i < len(a) else None
        y = b[i] if i < len(b) else None
        if x is None or y is None or not _same(x, y):
            ch.append({"index": i, "before": x, "after": y})
    return ch


def diff(a, b, names, keys64, action="<ACTION>"):
    if a["kind"] != b["kind"]:
        raise SaveError(f"different file kinds: 0x{a['kind'] or 0:08X} vs 0x{b['kind'] or 0:08X}")
    changes = []
    for h in sorted(set(a["entries"]) | set(b["entries"])):
        ea, eb = a["entries"].get(h), b["entries"].get(h)
        t = (eb or ea)[0]
        if ea and eb and ea[0] != eb[0]:
            status, va, vb = "type-changed", ea[1], eb[1]
        elif ea is None: status, va, vb = "added", None, eb[1]
        elif eb is None: status, va, vb = "removed", ea[1], None
        else:
            va, vb = ea[1], eb[1]
            if _same(va, vb): continue
            status = "changed"
        c = {"key": f"0x{h:08X}", "type": t, "status": status, "before": va, "after": vb}
        if isinstance(va, list) and isinstance(vb, list):
            c["elements"] = _elem_changes(va, vb)
        info = names.get(h, {})
        c.update(name=info.get("name"), knownType=info.get("type"),
                 confidence=info.get("confidence"), nameSource=info.get("source"),
                 meaning=info.get("meaning"))
        c["evidence"] = evidence_line(c, action)
        changes.append(c)
    b64 = []
    for k in sorted(a["bool64"] ^ b["bool64"]):
        e = keys64.get(k, {})
        c = {"key": f"0x{k:016X}", "decimal": k, "type": "Bool64bitKey",
             "status": "set" if k in b["bool64"] else "cleared",
             "before": k in a["bool64"], "after": k in b["bool64"],
             "name": e.get("label"), "confidence": e.get("confidence"),
             "drives": e.get("drives"), "nameSource": "data/keys64.json" if e else None}
        c["evidence"] = evidence_line(c, action)
        b64.append(c)
    return {"kind": KINDS.get(a["kind"], f"unknown 0x{a['kind'] or 0:08X}"),
            "warnings": {"before": a["warnings"], "after": b["warnings"]},
            "counts": {"keysBefore": len(a["entries"]), "keysAfter": len(b["entries"]),
                       "changed": len(changes), "bool64Changed": len(b64)},
            "changes": changes, "bool64Changes": b64}


def evidence_line(c, action):
    return (f"Confirmed by save diff, build {BUILD}: {c['key']}"
            f"{' (' + c['name'] + ')' if c.get('name') else ''} {c['type']} "
            f"{_fmt(c['before'])} -> {_fmt(c['after'])} after <{action.strip('<>')}> "
            f"(before/after saves of the same slot, only this action in between: <yes/no>; "
            f"other keys changed: <N>).")


def render_text(d):
    L = [f"File kind: {d['kind']}",
         f"Keys: {d['counts']['keysBefore']} before, {d['counts']['keysAfter']} after; "
         f"{d['counts']['changed']} changed, {d['counts']['bool64Changed']} Bool64 flag changes"]
    for side, w in d["warnings"].items():
        for x in w: L.append(f"warning ({side}): {x}")
    for c in d["changes"] + d["bool64Changes"]:
        L += ["", f"## {c['key']}  [{c['type']}, {c['status']}]",
              f"- name: {c.get('name') or 'unknown'}"
              + (f" ({c['nameSource']})" if c.get("nameSource") else ""),
              f"- existing confidence: {c.get('confidence') or 'none'}",
              f"- change: {_fmt(c['before'])} -> {_fmt(c['after'])}"]
        if c.get("meaning"): L.append(f"- meaning: {c['meaning']}")
        if c.get("drives"): L.append(f"- drives: {', '.join(c['drives'])}")
        if c.get("elements") and len(c["elements"]) <= 20:
            L.append("- elements: " + "; ".join(f"[{e['index']}] {_fmt(e['before'])} -> {_fmt(e['after'])}"
                                                for e in c["elements"]))
        elif c.get("elements"):
            L.append(f"- elements changed: {len(c['elements'])}")
        L.append(f"- evidence: {c['evidence']}")
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("before"); ap.add_argument("after")
    ap.add_argument("--names", help="private name tsv (name column)")
    ap.add_argument("--action", default="ACTION", help="what was done between the saves")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        sa, sb = (parse(Path(p).read_bytes()) for p in (a.before, a.after))
        d = diff(sa, sb, load_names(names_tsv=a.names), load_keys64(), a.action)
    except (SaveError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(json.dumps(d, indent=2) if a.json else render_text(d))
    return 0


if __name__ == "__main__":
    sys.exit(main())
