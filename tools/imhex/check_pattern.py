#!/usr/bin/env python3
"""Cross-check oot_gamedata.hexpat against tools/save_diff.py (independent reader).

Runs ImHex headless (`imhex.exe --pl format -f json`) on each given save and compares,
per type section: record count, hashes in order, inline values, array element counts,
Binary sizes and the Bool64 key list. Prints only counts/OK/diffs, never save values.

  python tools/imhex/check_pattern.py --imhex PATH/TO/imhex.exe FILE.sav [FILE.sav ...]
"""
import argparse, json, subprocess, struct, sys, tempfile, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import save_diff as sd

PAT = Path(__file__).with_name("oot_gamedata.hexpat")


def run_imhex(imhex, sav):
    out = Path(tempfile.mkdtemp()) / "o.json"
    r = subprocess.run([imhex, "--pl", "format", "-f", "json", "-i", str(sav), "-p", str(PAT), "-o", str(out)],
                       capture_output=True, text=True, timeout=600)
    if not out.exists():
        raise SystemExit(f"imhex produced no output: {r.stdout}{r.stderr}")
    return json.loads(out.read_text())


def tname(s):
    return s.split("%3A")[-1]


def check(imhex, sav):
    b = Path(sav).read_bytes()
    errs = []
    j = run_imhex(imhex, sav)["save"]
    if "fasttravel" in j:
        f = j["fasttravel"]
        if b[:4] != b"FTVR" or len(b) != 1024: errs.append("ftvr: magic/size")
        if f["version"] != struct.unpack_from("<I", b, 4)[0]: errs.append("ftvr version")
        if f["count"] != struct.unpack_from("<I", b, 8)[0]: errs.append("ftvr count")
        tail = b[12 + 4 * f["count"]:]
        return errs, f"FTVR count={f['count']}, rest {len(tail)} B, nonzero rest={any(tail)}"
    g = j["gamedata"]
    ref = sd.parse(b)
    if g["data_start"] != struct.unpack_from("<I", b, 8)[0]: errs.append("data_start")
    secs = g["sections"]
    if len(secs) != 33: errs.append(f"sections {len(secs)} != 33")
    for tid, s in enumerate(secs):
        if tname(s["type"]) != sd.TYPES[tid]: errs.append(f"section {tid} type {tname(s['type'])}")
    ref_by_type = {}
    for h, (t, v) in ref["entries"].items():
        ref_by_type.setdefault(t, {})[h] = v
    nrec = 0
    for tid, s in enumerate(secs):
        t = sd.TYPES[tid]
        recs = s["records"]
        nrec += len(recs)
        if t == "Bool64bitKey":
            if len(recs) != 1: errs.append("bool64 record count"); continue
            r = recs[0]
            if r["hash"] != ref["kind"]: errs.append("bool64 kind")
            keys = {k for k in r.get("keys", []) if k}
            if keys != ref["bool64"]: errs.append(f"bool64 keys {len(keys)} vs {len(ref['bool64'])}")
            continue
        want = ref_by_type.get(t, {})
        if len(recs) != len(want): errs.append(f"{t}: {len(recs)} records vs {len(want)}")
        for r in recs:
            v = want.get(r["hash"])
            if v is None: errs.append(f"{t} 0x{r['hash']:08X} missing in reference"); continue
            if t == "Bool":
                if bool(r["value"]) != v: errs.append(f"Bool 0x{r['hash']:08X}")
            elif t in ("Int", "UInt", "Enum"):
                if r["value"] != v: errs.append(f"{t} 0x{r['hash']:08X}")
            elif t == "Float":
                if struct.pack("<f", r["value"]) != struct.pack("<f", v): errs.append(f"Float 0x{r['hash']:08X}")
            elif t == "Binary":
                if r["value"]["size"] != v["size"]: errs.append(f"Binary size 0x{r['hash']:08X}")
            elif t == "BinaryArray":
                if r["count"] != len(v): errs.append(f"BinaryArray count 0x{r['hash']:08X}")
            elif t == "BoolArray":
                if r["count"] != len(v): errs.append(f"BoolArray count 0x{r['hash']:08X}")
                words = r["bits"]["words"]
                got = [bool((words[i >> 5] >> (i & 31)) & 1) for i in range(r["count"])]
                if got != v: errs.append(f"BoolArray bits 0x{r['hash']:08X}")
            elif t.endswith("Array"):
                if r["count"] != len(v): errs.append(f"{t} count 0x{r['hash']:08X} {r['count']} vs {len(v)}")
                elif t.startswith(("Int", "UInt", "Enum", "Float")) and "Vector" not in t:
                    a = r["v"]
                    if t.startswith("Float"):
                        if any(struct.pack("<f", x) != struct.pack("<f", y) for x, y in zip(a, v)): errs.append(f"{t} data 0x{r['hash']:08X}")
                    elif list(a) != list(v): errs.append(f"{t} data 0x{r['hash']:08X}")
            elif t in ("Int64", "UInt64"):
                if r["value"] != v: errs.append(f"{t} 0x{r['hash']:08X}")
    return errs, f"{nrec} records, {len(ref['bool64'])} bool64 keys, ref warnings={len(ref['warnings'])}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--imhex", required=True)
    ap.add_argument("files", nargs="+")
    a = ap.parse_args()
    bad = 0
    for f in a.files:
        errs, info = check(a.imhex, f)
        print(("OK  " if not errs else "FAIL"), Path(f).name, info)
        for e in errs[:10]: print("   ", e)
        bad += bool(errs)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
