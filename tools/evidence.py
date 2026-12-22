#!/usr/bin/env python3
"""Provenance/evidence records: schema cross-checks against the source registry.

A data file of evidence records ({"records": [...]}) conforms to
schemas/evidence-record.schema.json. This module adds the semantic checks
the JSON schema cannot express:

  * axis separation -- origin (own/community/combined), verification
    (unverified/locally-confirmed/upstream-confirmed) and contributor role
    are independent axes; origin=combined means "community claim later
    confirmed locally" and must carry verification=locally-confirmed,
  * registry linkage -- every source reference pins a real row of
    data/source-registry.json: the citation must exist and the pinned
    project/commit/path/permalink must match that row exactly,
  * dropped upstream credit on confirmation -- a confirmed record
    (verification=locally-confirmed or origin=combined) must keep the
    upstream's credit: a registry mirror (sharedOrigin set) may only be
    cited with credit="upstream", and a combined record that cites a
    mirror must also cite the mirror's origin row, so confirmation never
    counts a duplicate as independent proof,
  * empty sources require an explicit legacy gap,
  * conflicting builds -- when pinned sources carry different non-null
    buildTags, the conflict must be recorded as a disagreement, and
    disagreements may only reference the record's own citations,
  * duplicate record ids.

check_evidence(doc, registry) is pure and returns a list of error strings;
tests import it directly. main() validates one evidence file against the
committed registry and exits non-zero on any error.

Stdlib only. Usage: python3 tools/evidence.py <evidence.json>
"""
import json
import os
import re
import sys

COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
ORIGINS = ("own", "community", "combined")
VERIFICATIONS = ("unverified", "locally-confirmed", "upstream-confirmed")
ROLES = ("maintainer", "community", "tool")
CREDITS = ("upstream", "independent")


def load_registry(root=None):
    root = root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(root, "data", "source-registry.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _ref_key(ref):
    return (ref.get("citation"), ref.get("project"), ref.get("commit"), ref.get("path"))


def check_evidence(doc, registry):
    """Return a list of human-readable errors; empty list means sound."""
    errs = []
    records = doc.get("records")
    if not isinstance(records, list):
        return ["document must have a 'records' array"]
    reg_rows = {r.get("citation"): r for r in registry.get("rows", [])}

    seen_ids = set()
    for i, rec in enumerate(records):
        where = f"records[{i}]"
        rid = rec.get("id")
        if not isinstance(rid, str) or not rid:
            errs.append(f"{where}: missing id")
        elif rid in seen_ids:
            errs.append(f"{where}: duplicate record id {rid!r}")
        else:
            seen_ids.add(rid)
        where = f"records[{i}] (id {rid})" if rid else where

        origin = rec.get("origin")
        verification = rec.get("verification")
        contributor = rec.get("contributor") or {}
        sources = rec.get("sources") or []
        disagreements = rec.get("disagreements") or []
        gaps = rec.get("legacyGaps") or []

        # -- axis sanity ------------------------------------------------------
        if origin not in ORIGINS:
            errs.append(f"{where}: origin {origin!r} not in {ORIGINS}")
        if verification not in VERIFICATIONS:
            errs.append(f"{where}: verification {verification!r} not in {VERIFICATIONS}")
        role = contributor.get("role")
        if role not in ROLES:
            errs.append(f"{where}: contributor.role {role!r} not in {ROLES}")
        if not contributor.get("name"):
            errs.append(f"{where}: contributor.name must be a non-empty public handle")
        if origin == "combined" and verification != "locally-confirmed":
            errs.append(f"{where}: origin=combined (community claim confirmed locally) "
                        f"requires verification=locally-confirmed, got {verification!r}")
        if origin == "own" and verification == "upstream-confirmed" and not sources:
            errs.append(f"{where}: origin=own with upstream-confirmed must pin the upstream source")

        # -- empty sources need an explicit legacy gap ------------------------
        if not sources and not gaps:
            errs.append(f"{where}: no pinned source reference and no explicit legacyGap")

        # -- registry linkage: every reference pins a real registry row -------
        cites = set()
        for j, ref in enumerate(sources):
            rwhere = f"{where}.sources[{j}]"
            cit = ref.get("citation")
            cites.add(cit)
            row = reg_rows.get(cit)
            if row is None:
                errs.append(f"{rwhere}: citation {cit!r} is not a row of the source registry")
                continue
            for field in ("project", "commit", "path", "permalink"):
                if ref.get(field) != row.get(field):
                    errs.append(f"{rwhere}: pin drift on {field}: {ref.get(field)!r} != registry row {cit} ({row.get(field)!r})")
            if not COMMIT_RE.match(ref.get("commit") or ""):
                errs.append(f"{rwhere}: commit {ref.get('commit')!r} is not a 40-char hex sha")
            if ref.get("credit") not in CREDITS:
                errs.append(f"{rwhere}: credit {ref.get('credit')!r} not in {CREDITS}")

        # -- dropped upstream credit on confirmation --------------------------
        confirmed = verification == "locally-confirmed" or origin == "combined"
        if confirmed:
            cited = {ref.get("citation"): ref for ref in sources}
            for cit, ref in cited.items():
                row = reg_rows.get(cit)
                if row is None or row.get("sharedOrigin") is None:
                    continue
                if ref.get("credit") != "upstream":
                    errs.append(f"{where}: confirmation dropped upstream credit: mirror citation "
                                f"{cit} (shared origin {row['sharedOrigin']}) must keep credit=upstream")
                if cit != row["sharedOrigin"] and row["sharedOrigin"] not in cited:
                    errs.append(f"{where}: confirmation dropped upstream credit: mirror citation "
                                f"{cit} confirmed without citing its origin citation {row['sharedOrigin']}")

        # -- disagreements reference the record's own citations ---------------
        for k, d in enumerate(disagreements):
            dwhere = f"{where}.disagreements[{k}]"
            dcites = d.get("citations") or []
            if len(dcites) < 2:
                errs.append(f"{dwhere}: a disagreement needs at least 2 citations")
            for c in dcites:
                if c not in cites:
                    errs.append(f"{dwhere}: disagreement cites {c!r}, which is not one of this record's references")

        # -- conflicting builds must be documented ----------------------------
        tags = {}
        for ref in sources:
            bt = ref.get("buildTag")
            if bt is not None:
                tags.setdefault(bt, set()).add(ref.get("citation"))
        if len(tags) > 1:
            documented = set()
            for d in disagreements:
                documented.update(d.get("citations") or [])
            missing = sorted(c for cs in tags.values() for c in cs if c not in documented)
            if missing:
                errs.append(f"{where}: conflicting build tags "
                            f"{ {t: sorted(cs) for t, cs in tags.items()} } without a recorded "
                            f"disagreement covering citations {missing}")

    return errs


def main(argv):
    if len(argv) != 2:
        print(__doc__.strip().splitlines()[-1])
        return 2
    with open(argv[1], encoding="utf-8") as f:
        doc = json.load(f)
    errs = check_evidence(doc, load_registry())
    for e in errs:
        print("FAIL " + e)
    if errs:
        print(f"{len(errs)} error(s)")
        return 1
    print(f"ok: {len(doc['records'])} evidence record(s) linked to the source registry")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))