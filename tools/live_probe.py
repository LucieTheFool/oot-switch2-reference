#!/usr/bin/env python3
"""Read-only live probe for the in-game confirmation session (build 1.1.1).

Attaches to a running game or emulator process with ReadProcessMemory (ctypes, Windows,
standard library only) and prints: the world clock, the EventMgr flags, the current scene,
and GameData values by key hash (found through the key tables), including the Int64 medal
counters. The process handle is opened with PROCESS_VM_READ | PROCESS_QUERY_LIMITED_INFORMATION
only: this tool cannot write to, suspend or otherwise change the game.

  python tools/live_probe.py --list-processes
  python tools/live_probe.py --pid 1234 --port-profile hookshot --label step1-before --log run.jsonl
  python tools/live_probe.py --pid 1234 --port-profile rekarina --measure-clock 120
  python tools/live_probe.py --diff run.jsonl

Offsets and layouts come from docs/runtime-state-locations.md and docs/live-memory.md. Every
chain offset is "likely" (static analysis); this tool prints raw candidates where the layout is
not settled, so the session itself can confirm or refute them. See docs/ingame-runbook.md.
"""
import argparse, collections, datetime, glob, json, os, re, struct, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

# ---- read-only access rights (the only two this tool ever asks for) ----
PROCESS_VM_READ = 0x0010
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
ACCESS_MASK = PROCESS_VM_READ | PROCESS_QUERY_LIMITED_INFORMATION

# ---- offsets into the main module, build 1.1.1 (docs/runtime-state-locations.md) ----
OFF_WORLD_MGR = 0x4E7EAB0     # pointer variable; WorldMgr + 0x578 = clock state object
OFF_EVENT_MGR = 0x4E94840     # pointer variable; +0xB8 flags, +0x3C / +0x40 indices
OFF_SCENE_MGR = 0x4E97648     # pointer variable; [mgr + 0x1F0] = scene object
OFF_GAMEDATA_MGR = 0x4E842A8  # pointer variable; Int64 table header at +0x850..+0x86C
OFF_PLAYER_VTABLE = 0x4B4C460
WORLD_CLOCK = 0x578
CLOCK_HELPER = 0xD48
EVENT_FLAGS, EVENT_IDX_A, EVENT_IDX_B = 0xB8, 0x3C, 0x40
SCENE_PTR = 0x1F0
DAY = 86400

# ---- record layouts of the GameData tables (docs/live-memory.md section 4) ----
LAYOUTS = {  # type: (stride, value offset, minRecords)
    "Bool": (0x18, 0x16, 2000), "Int": (0x28, 0x1C, 200), "Enum": (0x38, 0x1C, 30),
    "String64": (0x108, 0x74, 5), "Int64": (0x30, 0x20, 10),
}
COPY_OFFSET = {"Bool": 0x17, "Int": 0x20, "Enum": 0x20, "Int64": 0x28}


class Profile:
    def __init__(self, name, guest_base, main_guest, vt_range, ptr_range, note, windows):
        self.name, self.guest_base, self.main_guest = name, guest_base, main_guest
        self.vt_range, self.ptr_range, self.note, self.windows = vt_range, ptr_range, note, windows

    @property
    def main_host(self):
        return None if self.main_guest is None or self.guest_base is None else self.guest_base + self.main_guest


_HK = dict(guest_base=0x1000_0000_0000, main_guest=0x80020000, vt_range=(1, 1 << 32),
           ptr_range=(0x1000, 0x100_0000_0000),
           windows=[(0x1010_0000_0000, 0x1011_0000_0000)])
PROFILES = {
    "hookshot": Profile("hookshot", note="host = 0x1000_0000_0000 + guest; main base 0x80020000 (project note, not re-measured)", **_HK),
    "longshot": Profile("longshot", note="same exe name as Hookshot (hookshot.exe); same layout, other table address", **_HK),
    "nx2navi": Profile("nx2navi", note="game exe Triforce.exe; same layout as Hookshot", **_HK),
    "relink": Profile("relink", note="game exe relink-game.exe (bin\\); same layout as Hookshot", **_HK),
    "rekarina": Profile("rekarina", guest_base=0, main_guest=0x70_0000_0000, vt_range=(0x70_0000_0000, 0x71_0000_0000),
                        ptr_range=(0x1_0000_0000, 0x100_0000_0000),
                        note="identity mapping; game code at 0x70_0000_0000 (checked on 1.2.1); window [0x1_0000_0000, 0x70_0000_0000)",
                        windows=[(0x1_0000_0000, 0x70_0000_0000)]),
    "fritchii": Profile("fritchii", guest_base=None, main_guest=None, vt_range=(1, 1 << 32), ptr_range=(0x1000, 0x100_0000_0000),
                        note="lichii.exe: guest base changes every run. Tables only unless --guest-base and --main-base are given",
                        windows=None),
}
PROCESS_HINTS = {"hookshot.exe": "hookshot or longshot", "triforce.exe": "nx2navi", "relink-game.exe": "relink",
                 "lichii.exe": "fritchii", "rekarina.exe": "rekarina"}


# ---------------------------------------------------------------- hashing / names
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


def H(name):
    return murmur3_32(name)


VISIT_LOCATIONS = ("BottomOfTheWell DeathMountainCrater DeathMountainTrail DesertColossus DodongoCavern DreamWorld "
                   "FireTemple ForestTemple GanonCastle GerudoFortress GerudoTrainingGround GerudoValley GoronCity "
                   "Graveyard HountedWasteland HyruleCastle HyruleField IceCavern IngoRanch InsideGanonCastle "
                   "InsideJabuJabuBelly InsideTheDekuTree KakarikoVillage KokiriForest LakeHylia LonLonRanch LostWood "
                   "Market SacredForestMeadow ShadowTemple SpiritTemple TimeTemple WaterTemple ZoraDomain ZoraFountain "
                   "ZoraRiver").split()
CHALLENGE_STEPS = {  # Step_<row> Enum keys of the 20 main challenges (data/zelda-notes-medals.json)
    "AllSage": 0x003694B5, "Defeat_Ganon": 0x746F47C0, "DoorOfTime": 0x378913CA, "Get_Epona": 0x92431C55,
    "Get_StoneOfFire": 0x1002B466, "Get_StoneOfForest": 0x7D776B61, "Get_StoneOfWater": 0x5BCA02A6,
    "Goto_HyruleCastle": 0xDB89C1A9, "Meet_DekuTree": 0x3372689B, "Meet_GreatFairy": 0x682D1169,
    "SageOfFire": 0xEEA87AEC, "SageOfForest": 0xA9632CCA, "SageOfShadow": 0x7A91DBD5, "SageOfSpirit": 0x19189E9D,
    "SageOfWater": 0x560A64AF, "SubEvent_GetMelodySun": 0x44063C4E, "SubEvent_GetScarecrow": 0x9472302B,
    "SubEvent_GetStormSong": 0x7A5B9537, "SubEvent_GetSwordBigGoron": 0x26A2E01C, "SubEvent_MaskSalesman": 0xEA010310,
}
COMPLETE = 0x4C0A63F4  # Murmur3("Complete")

# (hash, type, label). Known keys first, then guesses and unmapped Int64s to watch.
BASE_KEYS = [
    (0x1D6189DA, "String64", "CurrentStage"), (0x73736CDE, "Int", "CurrentAreaNumber"),
    (0x37C3F735, "Int", "PreviousAreaNumber"),
    (0x31AB5580, "Int", "PlayerStatus.Life"), (0xFBE01DA1, "Int", "PlayerStatus.MaxLife"),
    (0xA77921D7, "Int", "PlayerStatus.CurrentRupee"),
    (0x51EC97B3, "Int", "PouchData.Obj_Heart_Piece.StockNum"), (0x0E34C167, "Int", "heart-pieces-lifetime(unnamed)"),
    (0x20DE11CA, "Int", "Npc_TimeSignal.Hour"), (0xB704A9B1, "Int", "Npc_TimeSignal.Minute"),
    (0x4D22AE4A, "Int", "SimpleHourForMessage"), (0x04735978, "Int", "PouchData.Item_Token_Gold.StockNum"),
]
MEDAL_KEYS = [
    (0xF7CB0EE2, "Int64", "Monster's Bane"), (0x0B7F5726, "Int64", "Wealthy One"),
    (0x3EEAFADD, "Int64", "Distance Trekker"), (0x1957B8C5, "Int64", "Lover of Luxury"),
    (0x55EEF6BB, "Int64", "Economizer"), (0xF5F1954D, "Int64", "Magic User"),
    (0x4766A777, "Int64", "Treasure Hunter"), (0x64B98A4E, "Int64", "Social Butterfly"),
    (0x3F31AD53, "Int64", "Game Player"), (0xCAA00E60, "Int64", "Angler"),
    (0x2A24450A, "Int64", "Grass Slasher"), (0xCB183657, "Int64", "Crusher"),
    (0xD457EE3A, "Int64", "Musician(SunSongCount)"),
    (0x9004BD5A, "Int64", "GUESS Hero of Historic Battles"), (0x15EA6AA2, "Int64", "GUESS Explorer"),
    (0xC0BE46BC, "Int64", "unmapped (Hall pattern)"), (0xFD680ADA, "Int64", "unmapped (Hall pattern)"),
    (0x8BC1257A, "Int64", "unmapped"), (0x70D7014B, "Int64", "unmapped"), (0xE8C057BC, "Int64", "unmapped"),
    (0x824B47B1, "Int64", "unmapped"), (0xA6454431, "Int64", "unmapped"), (0xCE97845E, "Int64", "unmapped(play time-ish)"),
    (0x4AC3FF5D, "Int64", "unmapped"), (0x30BBE1D8, "Int64", "unmapped"), (0x392C7B86, "Int64", "unmapped"),
    (0x578AD591, "Int64", "unmapped"),
]


def default_keys(extra=()):
    ks = list(BASE_KEYS) + list(MEDAL_KEYS)
    ks += [(H("IsVisitLocation." + n), "Bool", "IsVisitLocation." + n) for n in VISIT_LOCATIONS]
    ks += [(h, "Enum", "Step_" + n) for n, h in CHALLENGE_STEPS.items()]
    ks += list(extra)
    seen, out = set(), []
    for h, t, n in ks:
        if (h, t) not in seen:
            seen.add((h, t))
            out.append((h, t, n))
    return out


def parse_key_arg(text):
    """NAME_OR_HEX:TYPE  e.g. DefeatedEnemyNum.Enemy_Dodongo:Int or 0x9004BD5A:Int64"""
    if ":" not in text:
        raise ValueError("--key wants NAME_OR_0xHASH:TYPE")
    k, t = text.rsplit(":", 1)
    if t not in LAYOUTS:
        raise ValueError("type must be one of " + ", ".join(LAYOUTS))
    return (int(k, 16) if k.lower().startswith("0x") else H(k), t, k)


# ---------------------------------------------------------------- memory access
class Mem:
    """Interface: read(addr, n) -> bytes or None; regions() -> [(base, size)] committed readable."""

    def read(self, addr, n):
        raise NotImplementedError

    def regions(self):
        raise NotImplementedError

    def u(self, addr, size):
        b = self.read(addr, size)
        return None if b is None or len(b) != size else int.from_bytes(b, "little")

    def i32(self, addr):
        v = self.u(addr, 4)
        return None if v is None else struct.unpack("<i", struct.pack("<I", v))[0]

    def i64(self, addr):
        v = self.u(addr, 8)
        return None if v is None else struct.unpack("<q", struct.pack("<Q", v))[0]


class SyntheticMem(Mem):
    """Sparse in-memory address space for tests (no process)."""

    def __init__(self):
        self.pages = {}

    PG = 0x1000

    def write(self, addr, data):
        data = bytes(data)
        i = 0
        while i < len(data):
            a = addr + i
            pg = self.pages.get(a // self.PG)
            if pg is None:
                pg = self.pages[a // self.PG] = bytearray(self.PG)
            take = min(len(data) - i, self.PG - a % self.PG)
            pg[a % self.PG:a % self.PG + take] = data[i:i + take]
            i += take

    def read(self, addr, n):
        if n < 0 or addr < 0:
            return None
        out = bytearray()
        a, end = addr, addr + n
        while a < end:
            pg = self.pages.get(a // self.PG)
            if pg is None:
                return None
            take = min(end - a, self.PG - a % self.PG)
            out += pg[a % self.PG:a % self.PG + take]
            a += take
        return bytes(out)

    def regions(self):
        out = []
        for p in sorted(self.pages):
            b = p * self.PG
            if out and out[-1][0] + out[-1][1] == b:
                out[-1] = (out[-1][0], out[-1][1] + self.PG)
            else:
                out.append((b, self.PG))
        return out


def _win():
    import ctypes
    from ctypes import wintypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    k32.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
    k32.ReadProcessMemory.restype = wintypes.BOOL
    k32.VirtualQueryEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
    k32.VirtualQueryEx.restype = ctypes.c_size_t
    k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    k32.QueryFullProcessImageNameW.restype = wintypes.BOOL
    return ctypes, wintypes, k32


class ProcessMemory(Mem):
    """Read-only handle on a Windows process. No write API is bound anywhere in this module."""

    def __init__(self, pid):
        self.ct, self.wt, self.k32 = _win()
        self.pid = pid
        self.h = self.k32.OpenProcess(ACCESS_MASK, False, pid)
        if not self.h:
            raise OSError(f"OpenProcess({pid}) failed, error {self.ct.get_last_error()} "
                          "(wrong pid, or the game runs elevated: start this tool from the same kind of prompt)")

    def close(self):
        if self.h:
            self.k32.CloseHandle(self.h)
            self.h = None

    def read(self, addr, n):
        if n <= 0:
            return b""
        buf = self.ct.create_string_buffer(n)
        got = self.ct.c_size_t(0)
        ok = self.k32.ReadProcessMemory(self.h, self.ct.c_void_p(addr), buf, n, self.ct.byref(got))
        if not ok and got.value == 0:
            return None
        return buf.raw[:got.value] if got.value == n else None

    def regions(self, mapped_only=False):
        ct, wt = self.ct, self.wt

        class MBI(ct.Structure):
            _fields_ = [("BaseAddress", ct.c_uint64), ("AllocationBase", ct.c_uint64), ("AllocationProtect", wt.DWORD),
                        ("PartitionId", wt.WORD), ("pad", wt.WORD), ("RegionSize", ct.c_uint64), ("State", wt.DWORD),
                        ("Protect", wt.DWORD), ("Type", wt.DWORD), ("pad2", wt.DWORD)]
        out, addr = [], 0
        mbi = MBI()
        while addr < 0x7FFF_FFFF_FFFF:
            if not self.k32.VirtualQueryEx(self.h, ct.c_void_p(addr), ct.byref(mbi), ct.sizeof(mbi)):
                break
            size = mbi.RegionSize
            ok = (mbi.State == 0x1000 and not (mbi.Protect & 0x101) and mbi.Protect != 0)  # committed, not NOACCESS/GUARD
            if ok and (not mapped_only or mbi.Type == 0x40000):
                if out and out[-1][0] + out[-1][1] == mbi.BaseAddress:
                    out[-1] = (out[-1][0], out[-1][1] + size)
                else:
                    out.append((mbi.BaseAddress, size))
            addr = mbi.BaseAddress + size
            if size == 0:
                break
        return out


def list_processes():
    """[(pid, exe name, full path or '')] for every process (needs no rights on the game)."""
    ct, wt, k32 = _win()

    class PE(ct.Structure):
        _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD), ("th32DefaultHeapID", ct.c_size_t),
                    ("th32ModuleID", wt.DWORD), ("cntThreads", wt.DWORD), ("th32ParentProcessID", wt.DWORD),
                    ("pcPriClassBase", ct.c_long), ("dwFlags", wt.DWORD), ("szExeFile", ct.c_wchar * 260)]
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)
    out = []
    pe = PE()
    pe.dwSize = ct.sizeof(PE)
    k32.Process32FirstW.argtypes = [wt.HANDLE, ct.c_void_p]
    k32.Process32NextW.argtypes = [wt.HANDLE, ct.c_void_p]
    ok = k32.Process32FirstW(snap, ct.byref(pe))
    while ok:
        path = ""
        h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pe.th32ProcessID)
        if h:
            buf, n = ct.create_unicode_buffer(1024), wt.DWORD(1024)
            if k32.QueryFullProcessImageNameW(h, 0, buf, ct.byref(n)):
                path = buf.value
            k32.CloseHandle(h)
        out.append((pe.th32ProcessID, pe.szExeFile, path))
        ok = k32.Process32NextW(snap, ct.byref(pe))
    k32.CloseHandle(snap)
    return out


# ---------------------------------------------------------------- table discovery
def find_runs_in_buffer(buf, base, stride, min_records, vt_range, vtable):
    """Runs of >= min_records records that all start with `vtable`, `stride` apart (8-aligned)."""
    pat = struct.pack("<Q", vtable)
    runs, pos, seen_end = [], buf.find(pat), -1
    while pos != -1:
        if pos % 8 or pos <= seen_end:
            pos = buf.find(pat, pos + 1)
            continue
        s = pos
        while s - stride >= 0 and buf[s - stride:s - stride + 8] == pat:
            s -= stride
        e, n = s, 0
        while e + 8 <= len(buf) and buf[e:e + 8] == pat:
            n += 1
            e += stride
        if n >= min_records:
            runs.append((base + s, n))
        seen_end = e
        pos = buf.find(pat, max(pos + 1, e - stride + 8))
    return runs


def read_index_map(mem, start, count, wanted, max_back=None):
    """Hash map before a record array: {u32 hash, u32 index < count}. Nearest entry wins."""
    back = max_back or max(count * 128, 64 << 10)
    buf, lo = None, start
    while back >= 0x1000 and buf is None:   # the front may be unmapped: halve the window until it reads
        lo = max(0, start - back)
        buf = mem.read(lo, start - lo)
        back //= 2
    if buf is None:
        return {}
    out = {}
    for o in range(len(buf) - 8, -1, -8):
        h, i = struct.unpack_from("<II", buf, o)
        if h in wanted and h not in out and i < count:
            out[h] = i
    return out


class Table:
    def __init__(self, typ, start, count, vtable, index):
        self.type, self.start, self.count, self.vtable, self.index = typ, start, count, vtable, index
        self.stride, self.voff, _ = LAYOUTS[typ]

    def to_json(self):
        return {"type": self.type, "start": self.start, "count": self.count, "vtable": self.vtable,
                "index": {str(k): v for k, v in self.index.items()}}

    @staticmethod
    def from_json(d):
        return Table(d["type"], d["start"], d["count"], d["vtable"], {int(k): v for k, v in d["index"].items()})

    def record(self, mem, h):
        i = self.index.get(h)
        if i is None:
            return None
        return self.start + i * self.stride

    def read(self, mem, h):
        """Current value, or None (unknown key / unreadable / vtable changed). Returns (value, copy)."""
        a = self.record(mem, h)
        if a is None:
            return None
        rec = mem.read(a, self.stride)
        if rec is None or struct.unpack_from("<Q", rec, 0)[0] != self.vtable:
            return None
        t = self.type
        if t == "Bool":
            return (rec[0x16] != 0, rec[0x17] != 0)
        if t == "Int":
            return (struct.unpack_from("<i", rec, 0x1C)[0], struct.unpack_from("<i", rec, 0x20)[0])
        if t == "Enum":
            return (struct.unpack_from("<I", rec, 0x1C)[0], struct.unpack_from("<I", rec, 0x20)[0])
        if t == "Int64":
            return (struct.unpack_from("<q", rec, 0x20)[0], struct.unpack_from("<q", rec, 0x28)[0])
        raw = rec[0x74:0x74 + 64]
        return (raw.split(b"\0")[0].decode("utf-8", "replace"), None)


def sweep_tables(mem, profile, wanted_by_type, types=None, mins=None, windows=None, chunk=8 << 20, overlap=1 << 20,
                 sample=1, progress=None):
    """Find the record runs of each type by counting repeated 8-byte words (candidate vtables) per chunk.

    Slow in pure Python (minutes over 7-10 GB). Use --tables-cache to keep the result for the run.
    """
    types = list(types or LAYOUTS)
    mins = dict({t: LAYOUTS[t][2] for t in LAYOUTS}, **(mins or {}))
    vlo, vhi = profile.vt_range
    wins = windows if windows is not None else profile.windows
    regs = []
    for b, s in mem.regions():
        if wins is None:
            regs.append((b, s))
        else:
            for lo, hi in wins:
                a, z = max(b, lo), min(b + s, hi)
                if z > a:
                    regs.append((a, z - a))
    found = {t: {} for t in types}  # type -> {start: (count, vtable)}
    total = sum(s for _, s in regs)
    done = 0
    min_all = min(mins[t] for t in types)
    for rb, rs in regs:
        off = 0
        while off < rs:
            n = min(chunk + overlap, rs - off)
            buf = mem.read(rb + off, n)
            if buf is not None and len(buf) >= 64:
                usable = len(buf) - len(buf) % 8
                mv = memoryview(buf)[:usable].cast("Q")
                cnt = collections.Counter(mv[::sample] if sample > 1 else mv)
                cands = [w for w, c in cnt.items() if vlo <= w < vhi and c * sample >= min_all]
                for v in cands:
                    # A Bool run (stride 0x18) is also a run at 0x30 (Int64) and 0x108 (String64) with fewer
                    # records: give each stretch of memory to the type with the most records.
                    runs = []
                    for t in types:
                        for st, c in find_runs_in_buffer(buf, rb + off, LAYOUTS[t][0], mins[t], profile.vt_range, v):
                            runs.append((c, t, st, c * LAYOUTS[t][0]))
                    taken = []
                    for c, t, st, span in sorted(runs, reverse=True):
                        if any(st < e and a < st + span for a, e in taken):
                            continue
                        taken.append((st, st + span))
                        old = found[t].get(st)
                        if old is None or old[0] < c:
                            found[t][st] = (c, v)
            off += chunk
            done += min(chunk, rs)
            if progress:
                progress(min(done, total), total)
    tables = {}
    for t in types:
        best = []
        for st, (c, v) in sorted(found[t].items(), key=lambda kv: -kv[1][0])[:6]:
            idx = read_index_map(mem, st, c, wanted_by_type.get(t, set()))
            best.append(Table(t, st, c, v, idx))
        tables[t] = best
    return tables


def pick_tables(candidates, wanted_by_type, save=None):
    """One table per type. With a reference save: the candidate whose values agree most; else the longest run."""
    chosen = {}
    for t, lst in candidates.items():
        if not lst:
            continue
        chosen[t] = max(lst, key=lambda tb: (tb.count, len(tb.index)))
    return chosen


def int64_via_manager(mem, profile, main_host, wanted):
    """Fast path for the Int64 table from the GameDataMgr header (+0x850 count, +0x858 records, +0x860 map,
    +0x86C map size; third-party layout, not re-verified). Returns a Table or None."""
    mgr = ptr(mem, profile, main_host + OFF_GAMEDATA_MGR)
    if not mgr:
        return None
    cnt = mem.u(mgr + 0x850, 4)
    rec = mem.u(mgr + 0x858, 8)
    mp = mem.u(mgr + 0x860, 8)
    size = mem.u(mgr + 0x86C, 4)
    if not cnt or not rec or not mp or not size or cnt > 4096 or size > (1 << 20):
        return None
    start = profile.guest_base + rec
    mbase = profile.guest_base + mp
    vt = mem.u(start, 8)
    if vt is None or not (profile.vt_range[0] <= vt < profile.vt_range[1]):
        return None
    index = {}
    for h in wanted:
        for k in range(min(size, 64)):
            e = mem.read(mbase + ((h % size + k) % size) * 8, 8)
            if e is None:
                break
            eh, ei = struct.unpack("<II", e)
            if eh == h and ei < cnt:
                index[h] = ei
                break
            if eh == 0:
                break
    return Table("Int64", start, cnt, vt, index) if index else None


# ---------------------------------------------------------------- chains
def ptr(mem, profile, host_addr):
    """Read a pointer variable at a host address; return the HOST address it points to, or None."""
    g = mem.u(host_addr, 8)
    lo, hi = profile.ptr_range
    if g is None or not (lo <= g < hi):
        return None
    return (profile.guest_base or 0) + g


def read_clock(mem, profile, main_host):
    out = {"ok": False}
    wm = ptr(mem, profile, main_host + OFF_WORLD_MGR)
    out["WorldMgr"] = wm
    if not wm:
        out["note"] = "WorldMgr pointer variable empty or out of range: wrong --main-base, or no world loaded"
        return out
    st = ptr(mem, profile, wm + WORLD_CLOCK)
    out["state"] = st
    if not st:
        out["note"] = "clock state pointer (WorldMgr+0x578) empty or out of range"
        return out
    out["state_vtable"] = mem.u(st, 8)
    helper = ptr(mem, profile, st + CLOCK_HELPER)
    out["helper"] = helper
    cands = {}
    for label, obj in (("state", st), ("helper", helper)):
        if not obj:
            continue
        b9 = mem.u(obj + 9, 1)
        c = {"u32@+0x08": mem.u(obj + 0x08, 4), "u32@+0x0C": mem.u(obj + 0x0C, 4), "u32@+0x10": mem.u(obj + 0x10, 4),
             "byte@+0x09": b9, "u32@+0x28": mem.u(obj + 0x28, 4), "u32@+0x58": mem.u(obj + 0x58, 4)}
        if b9 is not None:
            c["u32@selected(+0x28/+0x58 by byte9 bit1)"] = mem.u(obj + (0x58 if b9 & 2 else 0x28), 4)
        cands[label] = c
    out["candidates"] = cands
    out["ok"] = True
    return out


def clock_seconds_candidates(clk):
    """{name: seconds-of-day} for every candidate value that is a valid second count."""
    out = {}
    for label, c in (clk.get("candidates") or {}).items():
        for k, v in c.items():
            if k.startswith("u32@") and k != "u32@+0x0C" and k != "u32@+0x10" and v is not None and 0 <= v < DAY:
                out[f"{label}.{k}"] = v
    return out


def read_event(mem, profile, main_host):
    em = ptr(mem, profile, main_host + OFF_EVENT_MGR)
    if not em:
        return {"ok": False, "note": "EventMgr pointer empty or out of range"}
    fl = mem.u(em + EVENT_FLAGS, 4)
    a, b = mem.i32(em + EVENT_IDX_A), mem.i32(em + EVENT_IDX_B)
    return {"ok": fl is not None, "EventMgr": em, "flags@+0xB8": None if fl is None else f"0x{fl:08X}",
            "bit11(refuse new)": None if fl is None else bool(fl >> 11 & 1),
            "bit14(event started)": None if fl is None else bool(fl >> 14 & 1),
            "index@+0x3C": a, "index@+0x40": b}


def read_scene(mem, profile, main_host):
    sm = ptr(mem, profile, main_host + OFF_SCENE_MGR)
    if not sm:
        return {"ok": False, "note": "SceneMgr pointer empty or out of range"}
    sc = ptr(mem, profile, sm + SCENE_PTR)
    out = {"ok": True, "SceneMgr": sm, "scene": sc}
    if sc:
        out["scene_vtable"] = mem.u(sc, 8)
        out["scene_u32@+0x50(component count)"] = mem.u(sc + 0x50, 4)
    return out


def read_gamedata(mem, tables, keys):
    out = {}
    for h, t, name in keys:
        tb = tables.get(t)
        if tb is None:
            continue
        v = tb.read(mem, h)
        if v is not None:
            out[f"{name} [0x{h:08X} {t}]"] = v[0] if v[1] is None or v[0] == v[1] else {"value": v[0], "copy": v[1]}
    return out


def snapshot(mem, profile, main_host, tables, keys, label="", now=None, raw=False, dump_types=(), engine=None):
    s = {"label": label, "wall": (now or datetime.datetime.now().astimezone()).isoformat(timespec="milliseconds"),
         "mono": round(time.monotonic(), 3), "profile": profile.name}
    if main_host is not None:
        s["clock"] = read_clock(mem, profile, main_host)
        s["event"] = read_event(mem, profile, main_host)
        s["scene"] = read_scene(mem, profile, main_host)
        if raw:
            raw_d = {}
            for nm, a in (("clock_state", s["clock"].get("state")), ("clock_helper", s["clock"].get("helper")),
                          ("event_mgr", s["event"].get("EventMgr")), ("scene", s["scene"].get("scene"))):
                if a:
                    b = mem.read(a, 0x120)
                    if b:  # one entry per u32 so a diff names the offsets that moved
                        raw_d[nm] = {f"+0x{o:03X}": f"{struct.unpack_from('<I', b, o)[0]:08X}" for o in range(0, len(b), 4)}
            s["raw"] = raw_d
    else:
        s["note"] = "no main-module base for this profile: chains skipped (give --guest-base and --main-base)"
    s["gamedata"] = read_gamedata(mem, tables, keys)
    s["derived"] = derive(s["gamedata"])
    for t in dump_types:
        tb = tables.get(t)
        if tb is not None:
            s.setdefault("dump", {})[t] = dump_table(mem, tb)
    if engine:
        s["engine_hearts"] = read_engine_hearts(mem, engine)
    return s


def derive(gd):
    """Medals that are counts of existing keys (docs/zelda-notes-medals.md): Traveler and Quest Challenger."""
    visit = [v for k, v in gd.items() if k.startswith("IsVisitLocation.")]
    steps = [v for k, v in gd.items() if k.startswith("Step_")]
    val = lambda v: v["value"] if isinstance(v, dict) else v
    return {"Traveler(IsVisitLocation true of %d read)" % len(visit): sum(1 for v in visit if val(v) is True),
            "QuestChallenger(Step_ Complete of %d read)" % len(steps): sum(1 for v in steps if val(v) == COMPLETE)}


def dump_table(mem, tb):
    """Every record of a table by index (value, and the key hash where the map gave one)."""
    inv = {i: h for h, i in tb.index.items()}
    buf = mem.read(tb.start, tb.count * tb.stride)
    out = {}
    if buf is None:
        return out
    for i in range(tb.count):
        rec = buf[i * tb.stride:(i + 1) * tb.stride]
        if len(rec) < tb.stride or struct.unpack_from("<Q", rec, 0)[0] != tb.vtable:
            continue
        t = tb.type
        v = (rec[0x16] != 0) if t == "Bool" else struct.unpack_from("<i", rec, 0x1C)[0] if t == "Int" else \
            struct.unpack_from("<I", rec, 0x1C)[0] if t == "Enum" else struct.unpack_from("<q", rec, 0x20)[0] if t == "Int64" else \
            rec[0x74:0x74 + 64].split(b"\0")[0].decode("utf-8", "replace")
        out[f"#{i}" + (f"[0x{inv[i]:08X}]" if i in inv else "")] = v
    return out


LIFE_H, MAXLIFE_H = 0x31AB5580, 0xFBE01DA1


def find_engine_hearts(mem, profile, windows=None, chunk=16 << 20):
    """Life/MaxLife engine objects: 16 bytes {u64 vtable, i32 value, u32 murmur3(key)}, MaxLife right after Life
    (docs/live-memory.md). Returns [(life_addr, maxlife_addr)]; the real pair is the one whose vtable is shared."""
    pat = struct.pack("<I", LIFE_H)
    wins = windows if windows is not None else profile.windows
    out = []
    for b, sz in mem.regions():
        spans = [(b, b + sz)] if wins is None else [(max(b, lo), min(b + sz, hi)) for lo, hi in wins if min(b + sz, hi) > max(b, lo)]
        for lo, hi in spans:
            off = lo
            while off < hi:
                n = min(chunk + 32, hi - off)
                buf = mem.read(off, n)
                if buf:
                    i = buf.find(pat)
                    while i != -1:
                        a = off + i - 12
                        if i >= 12 and a % 8 == 0 and buf[i + 16:i + 20] == struct.pack("<I", MAXLIFE_H) and \
                                buf[i - 12:i - 4] == buf[i + 4:i + 12]:
                            out.append((a, a + 16))
                        i = buf.find(pat, i + 1)
                off += chunk
    return out


def read_engine_hearts(mem, pairs):
    res = {}
    for k, (l, m) in enumerate(pairs):
        res[f"pair{k}@0x{l:X}"] = {"Life(quarter hearts)": mem.i32(l + 8), "MaxLife": mem.i32(m + 8), "vtable": f"0x{mem.u(l, 8) or 0:X}"}
    return res


def flatten(d, pre=""):
    out = {}
    if isinstance(d, dict):
        for k, v in d.items():
            out.update(flatten(v, f"{pre}{k}." if isinstance(v, dict) else f"{pre}{k}"))
    else:
        out[pre.rstrip(".")] = d
    return out


SKIP_DIFF = {"wall", "mono", "label", "profile"}


def diff_flat(a, b):
    fa, fb = flatten(a), flatten(b)
    return {k: (fa.get(k), fb.get(k)) for k in sorted(set(fa) | set(fb))
            if k.split(".")[0] not in SKIP_DIFF and fa.get(k) != fb.get(k)}


def measure_clock(mem, profile, main_host, seconds, interval=1.0, sleep=time.sleep, clock=time.monotonic):
    """Sample every candidate seconds value for `seconds` real seconds. Returns per-candidate rates."""
    samples = []
    t0 = clock()
    while True:
        t = clock() - t0
        clk = read_clock(mem, profile, main_host)
        samples.append((t, clock_seconds_candidates(clk), (clk.get("candidates") or {})))
        if t >= seconds:
            break
        sleep(interval)
    names = set()
    for _, c, _ in samples:
        names |= set(c)
    res = {}
    for n in sorted(names):
        pts = [(t, c[n]) for t, c, _ in samples if n in c]
        if len(pts) < 2:
            continue
        adv, ok = 0, True
        for (t1, v1), (t2, v2) in zip(pts, pts[1:]):
            d = v2 - v1
            if d < 0:
                d += DAY  # wrapped past midnight
            if d > DAY // 2:  # a jump backwards: not a monotonic clock
                ok = False
            adv += d
        span = pts[-1][0] - pts[0][0]
        rate = adv / span if span > 0 else 0.0
        res[n] = {"game_seconds_advanced": adv, "real_seconds": round(span, 3), "game_s_per_real_s": round(rate, 4),
                  "real_s_per_game_day": round(DAY / rate, 1) if rate > 0 else None, "monotonic": ok, "first": pts[0][1], "last": pts[-1][1]}
    return res


# ---------------------------------------------------------------- CLI
def load_names_from_repo():
    out = {}
    for f in glob.glob(os.path.join(ROOT, "data", "keys", "*.json")):
        if f.endswith("index.json"):
            continue
        try:
            for e in json.load(open(f, encoding="utf-8")):
                if isinstance(e, dict) and e.get("hash") and (e.get("name") or e.get("label")):
                    out[int(e["hash"], 16)] = e.get("name") or e.get("label")
        except Exception:
            pass
    return out


def build_profile(args):
    p = PROFILES[args.port_profile]
    gb = int(args.guest_base, 16) if args.guest_base else p.guest_base
    mg = int(args.main_base, 16) if args.main_base else p.main_guest
    return Profile(p.name, gb, mg, p.vt_range, p.ptr_range, p.note, p.windows)


def wanted_by_type(keys, save_path=None):
    w = collections.defaultdict(set)
    for h, t, _ in keys:
        w[t].add(h)
    if save_path:
        import save_diff
        with open(save_path, "rb") as fh:
            parsed = save_diff.parse(fh.read())
        for h, (t, _) in parsed["entries"].items():
            if t in LAYOUTS:
                w[t].add(h)
    return w


def print_snapshot(s):
    print(f"== {s['label'] or '(no label)'}  {s['wall']}  profile={s['profile']}")
    ptr_names = ("WorldMgr", "state", "helper", "EventMgr", "SceneMgr", "scene", "state_vtable", "scene_vtable")
    for k, v in flatten({x: s[x] for x in s if x not in ("label", "wall", "mono", "profile", "raw")}).items():
        if k.split(".")[-1] in ptr_names and isinstance(v, int):
            v = f"0x{v:X}"
        print(f"  {k} = {v}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list-processes", action="store_true", help="list processes (pid, exe, path) and exit; marks known game exes")
    ap.add_argument("--pid", type=int)
    ap.add_argument("--port-profile", choices=sorted(PROFILES), help="port: sets guest->host mapping, main base, vtable range")
    ap.add_argument("--guest-base", help="hex; override the profile's guest->host offset (needed for fritchii chains)")
    ap.add_argument("--main-base", help="hex guest address of the main module (override; hookshot family 0x80020000, rekarina 0x7000000000)")
    ap.add_argument("--save", help="reference progress.sav: lists every key of the save's types so --all-keys is complete")
    ap.add_argument("--key", action="append", default=[], help="extra key NAME_OR_0xHASH:TYPE (Bool Int Enum Int64 String64); repeatable")
    ap.add_argument("--tables-cache", help="JSON file: reuse table addresses (valid for this process run only) or write them after a sweep")
    ap.add_argument("--no-sweep", action="store_true", help="only use the cache / manager fast path")
    ap.add_argument("--sample", type=int, default=1, help="sweep: count every Nth word (faster, can miss small tables; 1 = exact)")
    ap.add_argument("--types", help="sweep only these types, comma separated (default Bool,Int,Enum,String64,Int64)")
    ap.add_argument("--label", default="", help="free text stored with the sample, e.g. step3-dialogue-open")
    ap.add_argument("--log", help="append each sample as one JSON line to this file")
    ap.add_argument("--watch", type=float, metavar="SECONDS", help="repeat every SECONDS until Ctrl+C (or --count)")
    ap.add_argument("--count", type=int, help="with --watch: stop after N samples")
    ap.add_argument("--changes-only", action="store_true", help="with --watch: print only fields that changed")
    ap.add_argument("--raw", action="store_true", help="include raw hex of clock/event/scene objects in the sample")
    ap.add_argument("--measure-clock", type=float, metavar="SECONDS", help="sample every clock candidate for SECONDS and print game-seconds per real second")
    ap.add_argument("--diff", metavar="JSONL", help="print what changed between consecutive samples of a --log file and exit")
    ap.add_argument("--json", action="store_true", help="print samples as JSON")
    ap.add_argument("--mark", action="store_true", help="with --watch: type a label and press Enter; the next sample carries it")
    ap.add_argument("--dump", help="also record every record of these tables by index, e.g. Int64 or Int64,Int (diff finds unnamed keys)")
    ap.add_argument("--engine-hearts", action="store_true", help="also find and read the Life/MaxLife engine objects (a memory scan)")
    args = ap.parse_args(argv)

    if args.diff:
        with open(args.diff, encoding="utf-8") as fh:
            recs = [json.loads(l) for l in fh if l.strip()]
        for a, b in zip(recs, recs[1:]):
            d = diff_flat(a, b)
            if not d:
                continue
            print(f"-- {a.get('wall', '?')[11:23]} {a.get('label') or '?'} -> {b.get('wall', '?')[11:23]} {b.get('label') or '?'}: {len(d)} field(s) changed")
            for k, (x, y) in d.items():
                print(f"   {k}: {x} -> {y}")
        return 0
    if args.list_processes:
        for pid, name, path in sorted(list_processes(), key=lambda r: (r[1].lower(), r[0])):
            hint = PROCESS_HINTS.get(name.lower())
            print(f"{pid:>7}  {name:<28} {path}" + (f"   <- game? ({hint})" if hint else ""))
        return 0
    if not args.pid or not args.port_profile:
        ap.error("--pid and --port-profile are required (see --list-processes)")

    profile = build_profile(args)
    keys = default_keys([parse_key_arg(k) for k in args.key])
    wanted = wanted_by_type(keys, args.save)
    mem = ProcessMemory(args.pid)
    try:
        main_host = profile.main_host
        tables, cached = {}, False
        if args.tables_cache and os.path.exists(args.tables_cache):
            tables = {t: Table.from_json(d) for t, d in json.load(open(args.tables_cache))["tables"].items()}
            cached = True
            for t, tb in list(tables.items()):  # a stale cache (game restarted) fails the vtable check
                if mem.u(tb.start, 8) != tb.vtable:
                    print(f"cache stale for {t}: vtable mismatch, ignoring cache", file=sys.stderr)
                    tables, cached = {}, False
                    break
        if not tables and main_host is not None:
            tb = int64_via_manager(mem, profile, main_host, wanted.get("Int64", set()))
            if tb:
                tables["Int64"] = tb
                print("Int64 table via GameDataMgr header (fast path)", file=sys.stderr)
        need = [t for t in (args.types.split(",") if args.types else LAYOUTS) if t not in tables]
        if need and not args.no_sweep and not cached:
            print(f"sweeping for {need} (pure Python, can take minutes; --tables-cache keeps the result)", file=sys.stderr)
            last = [0]

            def prog(d, t):
                if time.time() - last[0] > 5:
                    last[0] = time.time()
                    print(f"  {d >> 20} / {t >> 20} MiB", file=sys.stderr)
            cands = sweep_tables(mem, profile, wanted, types=need, sample=args.sample, progress=prog)
            tables.update(pick_tables(cands, wanted))
            if args.tables_cache:
                json.dump({"note": "addresses valid only for the process run they were found in; do not commit",
                           "tables": {t: tb.to_json() for t, tb in tables.items()}}, open(args.tables_cache, "w"))
        for t in LAYOUTS:
            tb = tables.get(t)
            print(f"table {t}: " + (f"start=0x{tb.start:X} count={tb.count} mapped_keys={len(tb.index)} vtable=0x{tb.vtable:X}" if tb else "NOT FOUND"), file=sys.stderr)

        if main_host is not None and ptr(mem, profile, main_host + OFF_WORLD_MGR) is None and ptr(mem, profile, main_host + OFF_EVENT_MGR) is None:
            print("warning: neither WorldMgr nor EventMgr pointer variable reads as a pointer: check --main-base "
                  f"(profile {profile.name}: {profile.note})", file=sys.stderr)

        if args.measure_clock:
            if main_host is None:
                ap.error("--measure-clock needs a main base (--main-base)")
            res = measure_clock(mem, profile, main_host, args.measure_clock)
            print(json.dumps(res, indent=1) if args.json else "\n".join(
                f"{n}: {r['game_s_per_real_s']} game s per real s -> {r['real_s_per_game_day']} real s per game day "
                f"(advanced {r['game_seconds_advanced']} in {r['real_seconds']} s, monotonic={r['monotonic']}, {r['first']} -> {r['last']})"
                for n, r in res.items()) or "no candidate clock value read")
            return 0

        dump_types = [t for t in (args.dump or "").split(",") if t]
        engine = None
        if args.engine_hearts:
            engine = find_engine_hearts(mem, profile)
            print(f"engine Life/MaxLife pairs found: {len(engine)}; vtables (guest value; main base = vtable - 0x4B63438): "
                  + ", ".join(f"0x{mem.u(l, 8) or 0:X}" for l, _ in engine), file=sys.stderr)
        marks = []
        if args.mark and args.watch:
            import threading

            def reader():
                for line in sys.stdin:
                    marks.append(line.strip())
            threading.Thread(target=reader, daemon=True).start()
        prev, n = None, 0
        while True:
            label = marks.pop(0) if marks else (args.label if not args.mark else "")
            s = snapshot(mem, profile, main_host, tables, keys, label or args.label, raw=args.raw, dump_types=dump_types, engine=engine)
            if args.log:
                with open(args.log, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(s) + "\n")
            if args.json:
                print(json.dumps(s))
            elif args.changes_only and prev is not None:
                d = diff_flat(prev, s)
                print(f"== {s['wall']} {s['label']}: {len(d)} change(s)")
                for k, (x, y) in d.items():
                    print(f"   {k}: {x} -> {y}")
            else:
                print_snapshot(s)
            prev, n = s, n + 1
            if not args.watch or (args.count and n >= args.count):
                break
            time.sleep(args.watch)
    except KeyboardInterrupt:
        pass
    finally:
        mem.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
