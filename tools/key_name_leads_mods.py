#!/usr/bin/env python3
"""Regenerate data/key-name-leads-mods.json.

Every lead is a name found in a third-party GameBanana mod (see
data/gamebanana-mods-survey.json) whose Murmur3 x86_32 seed 0 equals a hash we
have. It is marked 'confirmed-by-reproduction' only when the name reproduces the
hash AND the GameDataList type agrees with the type claimed for it.

Usage: python tools/key_name_leads_mods.py [--tsv PRIVATE_GAMEDATALIST.tsv] [--write]
The tsv (hash<TAB>name<TAB>type<TAB>default...) is private and read, never copied.
Without --tsv the type check is skipped and the existing JSON is only re-verified.
"""
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from save_diff import murmur3_32  # noqa: E402

OUT = ROOT / "data" / "key-name-leads-mods.json"


def load_tsv(path):
    rows = {}
    lines = Path(path).read_text(encoding="utf-8").split("\n")
    head = lines[0].split("\t")
    for ln in lines[1:]:
        if ln.startswith("0x"):
            r = dict(zip(head, ln.split("\t")))
            rows[int(r["hash"], 16)] = r
    return rows


def verify(doc, tsv=None):
    bad = []
    for l in doc["leads"]:
        h = int(l["hash"], 16)
        ok = murmur3_32(l["candidateName"]) == h
        if tsv is not None:
            r = tsv.get(h)
            ok = ok and r is not None and r["type"] == l["type"]
        if l["confidence"] == "confirmed-by-reproduction" and not ok:
            bad.append(l["candidateName"])
    for m in doc.get("memberHashes", []):
        if murmur3_32(m["name"]) != int(m["hash"], 16):
            bad.append(m["name"])
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tsv")
    a = ap.parse_args()
    doc = json.loads(OUT.read_text(encoding="utf-8"))
    bad = verify(doc, load_tsv(a.tsv) if a.tsv else None)
    print(f"{len(doc['leads'])} leads, {len(doc.get('memberHashes', []))} member hashes, failures: {bad or 'none'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
