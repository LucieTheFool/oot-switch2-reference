#!/usr/bin/env python3
"""Compare a PRIVATE GameDataList table (tsv) with data/keys and print the gap.

The tsv (columns: hash, name, type, default, reset, saveFile[, nameSource]) is made locally from the
maintainer's own game files and is never committed. Usage:
    python tools/gamedatalist_gap.py path/to/gamedatalist-full.tsv [--json]
"""
import csv
import glob
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WIDE = 0xFFFFFFFF
csv.field_size_limit(1 << 26)


def load_ours(root=ROOT):
    ours = {}
    for f in sorted(glob.glob(str(root / "data/keys/*.json"))):
        if f.endswith("index.json"):
            continue
        for e in json.load(open(f, encoding="utf-8")):
            ours[int(e["hash"], 16)] = e
    return ours


def load_tsv(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return [{**r, "h": int(r["hash"], 16)} for r in csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE)]


def _same_default(ours, theirs):
    if ours == theirs:
        return True
    try:
        t = json.loads(theirs)
    except ValueError:
        return False
    if t == ours:
        return True
    return isinstance(ours, str) and ours.lstrip("-").isdigit() and t == int(ours)


def gap(rows, ours, k64=None):
    narrow = [r for r in rows if r["h"] <= WIDE]
    wide = {r["h"] for r in rows if r["h"] > WIDE}
    seen = {r["h"] for r in narrow}
    missing = [r for r in narrow if r["h"] not in ours]
    diffs = []
    for r in narrow:
        o = ours.get(r["h"])
        if not o:
            continue
        if o.get("type") and o["type"] != r["type"]:
            diffs.append((r["hash"], "type", o["type"], r["type"]))
        if str(o.get("resetType")) != r["reset"]:
            diffs.append((r["hash"], "reset", o.get("resetType"), r["reset"]))
        if o.get("saveFile") is not None and str(o["saveFile"]) != r["saveFile"]:
            diffs.append((r["hash"], "saveFile", o["saveFile"], r["saveFile"]))
        if r["default"] != "" and "default" in o and not _same_default(o["default"], r["default"]):
            if not (isinstance(o["default"], list) and json.loads(r["default"]) == [
                    {"Hash": m["Hash"], "Value": m["Value"]} for m in o["default"]]):
                diffs.append((r["hash"], "default", o["default"], r["default"]))
    out = {
        "fileKeys32": len(seen), "fileKeys64": len(wide),
        "oursDistinct": len(ours), "oursInFile": len(set(ours) & seen),
        "oursNotInFile": sorted("0x%08X" % h for h in set(ours) - seen),
        "gap32": len(missing),
        "gap32ByType": dict(Counter(r["type"] for r in missing)),
        "gap32WithName": sum(1 for r in missing if r.get("name")),
        "diffs": diffs,
    }
    if k64 is not None:
        out["keys64Known"] = len(k64 & wide)
        out["keys64Gap"] = len(wide - k64)
    return out


def load_k64(root=ROOT):
    p = root / "data/keys64.json"
    return {int(e["key"], 16) for e in json.load(open(p, encoding="utf-8"))} if p.exists() else None


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__)
        return 2
    g = gap(load_tsv(args[0]), load_ours(), load_k64())
    if "--json" in argv:
        print(json.dumps(g, indent=1))
        return 0
    print(f"file keys: {g['fileKeys32']} 32-bit, {g['fileKeys64']} 64-bit")
    print(f"ours: {g['oursDistinct']} distinct, {g['oursInFile']} in file, not in file: {g['oursNotInFile']}")
    print(f"32-bit gap (in file, not ours): {g['gap32']} ({g['gap32WithName']} with a name in the tsv)")
    for t, n in sorted(g["gap32ByType"].items(), key=lambda x: -x[1]):
        print(f"  {t:16} {n}")
    if "keys64Gap" in g:
        print(f"64-bit keys known: {g['keys64Known']}, gap: {g['keys64Gap']}")
    print(f"differing type/default/reset/saveFile: {len(g['diffs'])}")
    for d in g["diffs"][:20]:
        print("  ", *d)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
