#!/usr/bin/env python3
"""Generate data/source-registry.json from a local citation CSV.

The registry is the factual file index of the external sources cited by this
reference's community source review, limited to the Switch 2 remake:

  * this repository's own rows are excluded (counted as "self"),
  * N64-era sources (decompilation, N64 ports, N64 randomizer, N64 recomp,
    N64 actor-definition tooling) are excluded as non-remake and counted,
  * every remaining external row is normalised into one record with a stable
    project key, the pinned commit, the repo-relative path and the permalink.

Per-row fields follow "unknown is link-only": build, scope, use restriction and
notes are written explicitly and stay null unless the source review states the
fact; licence and use restrictions live in the project metadata that each row
references through its "project" key.

Stdlib only. Deterministic: no timestamps, sorted rows (by citation), sorted
project keys, sorted JSON keys -- two runs over the same input agree byte for
byte.

Usage: python3 tools/build_source_registry.py <source-index.csv> [--out PATH]
       (default --out is data/source-registry.json next to the repo root)
"""
import argparse
import csv
import json
import os
import sys

# Repositories that are not the Switch 2 remake (N64-era sources consulted for
# naming, expected relationships and tests only -- see the community research
# notes' "N64 sources" section). Excluded from the registry, counted per repo.
NON_REMAKE_REPOSITORIES = {
    "Fast-64/fast64": "N64 actor-definition tooling",
    "HarbourMasters/Shipwright": "N64 port (Ship of Harkinian)",
    "JonB-Dev/oot-recompiled": "N64 recomp symbol data",
    "OoTRandomizer/OoT-Randomizer": "N64 randomizer (upstream of ootrr/Clawshot)",
    "zeldaret/oot": "N64 decompilation",
}

# This repository's own citation rows (the reference being built).
SELF_REPOSITORY = "LucieTheFool/oot-switch2-reference"

# Project metadata: public credit, scope, licence and use restriction, all as
# stated by the credit index (CREDITS.md) and the community source review.
# license null = no licence grant found at the pinned revision; build null =
# the pinned revision was not mapped to a release or data version.
PROJECTS = {
    "ItsNotRexed/Hookshot": {
        "name": "Hookshot",
        "handle": "ItsNotRexed",
        "scope": "Save editing and live memory",
        "license": "GPL-3.0",
        "useRestriction": "GPL: documented as facts only; no code copied into this reference",
        "build": None,
        "findingsUsed": False,
    },
    "MagicBeanDev/Longshot": {
        "name": "Longshot",
        "handle": "MagicBeanDev",
        "scope": "Live memory and state feed",
        "license": "GPL-3.0",
        "useRestriction": "GPL: documented as facts only; no code copied into this reference",
        "build": None,
        "findingsUsed": False,
    },
    "PracticeROM/sloperina": {
        "name": "sloperina",
        "handle": "PracticeROM",
        "scope": "Game data, findings, scene data and collision documentation",
        "license": "GPL-3.0",
        "useRestriction": "GPL: documented as facts only; check each section's build and evidence labels",
        "build": None,
        "findingsUsed": False,
    },
    "pixl27/ProjectReLink": {
        "name": "ProjectReLink",
        "handle": "pixl27",
        "scope": "Native remake port (inventory and teleport data headers)",
        "license": "GPL-3.0",
        "useRestriction": "GPL: documented as facts only; the teleport table is generated from the owner's dump, not a public coordinate table",
        "build": None,
        "findingsUsed": False,
    },
    "tustin2121/OoT26-docs": {
        "name": "OoT26-docs",
        "handle": "tustin2121",
        "scope": "Public data extracts and mechanics documentation for the remake",
        "license": None,
        "useRestriction": "No licence grant found in the pinned tree: reference for names and meanings only, not permission to redistribute code or extracted data",
        "build": "1.0.0 public extracts",
        "findingsUsed": False,
    },
    "pedro-ggomes/oot-remake-easy-fishing": {
        "name": "oot-remake-easy-fishing",
        "handle": "pedro-ggomes",
        "scope": "Fishing mod; parameter notes for cross-check only",
        "license": None,
        "useRestriction": "Licence not verified at the pinned revision; the mod alters numbers from vanilla -- use paths and field meanings only",
        "build": None,
        "findingsUsed": False,
    },
    "hiKareeem/Clawshot": {
        "name": "Clawshot",
        "handle": "hiKareeem",
        "scope": "Randomizer logic, locations, items and shops for the remake",
        "license": "MIT with attribution requirements (NOTICE)",
        "useRestriction": "Attribution required; check NOTICE for upstream terms",
        "build": None,
        "findingsUsed": True,
    },
    "Kabosune/oot-remake-modding": {
        "name": "oot-remake-modding",
        "handle": "Kabosune",
        "scope": "Modding documentation and symbols: camera, animation, structures, enemy spawning",
        "license": "MIT with attribution requirements",
        "useRestriction": "Attribution required",
        "build": None,
        "findingsUsed": True,
    },
    "mrissaoussama/oot26-save-editor": {
        "name": "oot26-save-editor",
        "handle": "mrissaoussama",
        "scope": "Save editor and public extract builders",
        "license": None,
        "useRestriction": "No licence declared at this revision; generated metadata carries absolute local paths that must be redacted before sharing",
        "build": "1.0.0 extracts; build scripts recognise 1.1.1 too",
        "findingsUsed": True,
    },
    "antonioalvromero/Ocarina-Atlas": {
        "name": "Ocarina-Atlas",
        "handle": "antonioalvromero",
        "scope": "Live memory and save reading",
        "license": "AGPL-3.0-or-later",
        "useRestriction": "AGPL: documented as facts only; no code copied into this reference",
        "build": None,
        "findingsUsed": True,
    },
    "ootrando/ootrr": {
        "name": "ootrr",
        "handle": "ootrando",
        "scope": "Randomizer data: enemies, items, locations, shops, logic, flag names",
        "license": "GPL-3.0-or-later",
        "useRestriction": "GPL: documented as facts only; the current licence is GPL-3.0-or-later, not the early MIT release",
        "build": None,
        "findingsUsed": True,
    },
}

# Facts stated by the source review that attach to one specific cited file.
ROW_NOTES = {
    116: "JSON file with '#' comments; strict JSON parsing fails",
}

# Shared origins the source review calls out. Two repositories are NOT two
# confirmations: mirrors share one origin and must credit it, and rows of one
# shared origin are not independent of each other. Upstream credit is preserved
# by naming the origin repository in each entry.
#
#   sharedOrigin: citation number of the origin row; every other row listed
#   under it mirrors that origin and must keep the origin's credit.
#   sharedContent: files with identical content under different repositories;
#   the origin is the upstream the other repositories' copies derive from.
#
# Keyed by frozenset of citation numbers, so lookups are order-free.
SHARED_ORIGINS = {
    # The editor's oot_flags_db.json and the docs copy parse identically:
    # one flag database, not two confirmations.
    frozenset({75, 154}): {
        "kind": "sharedContent",
        "origin": 75,
        "note": ("oot_flags_db.json: the save editor's copy and the docs extract parse "
                 "identically -- one shared flag database, not two independent confirmations"),
    },
    # The docs findings page is a mirror of sloperina's findings: prefer the
    # original and credit it.
    frozenset({113, 181}): {
        "kind": "sharedOrigin",
        "origin": 181,
        "note": ("docs/info/mirrors/FINDINGS.mdx mirrors the original sloperina "
                 "findings page -- the mirror is not independent confirmation"),
    },
}


EVIDENCE_ENUM = ["license", "readme", "documentation", "data-extract", "source-code", "test"]


def evidence_type(path: str) -> str:
    base = path.rsplit("/", 1)[-1]
    if base.startswith("LICENSE") or base in ("NOTICE", "COPYING"):
        return "license"
    if base == "README.md":
        return "readme"
    ext = base.rsplit(".", 1)[-1].lower() if "." in base else ""
    if ext in ("json", "tsv", "csv", "toml", "xml"):
        return "data-extract"
    if ext in ("md", "mdx"):
        return "documentation"
    if path.startswith("tests/") or base.startswith("test_"):
        return "test"
    if ext in ("py", "c", "h", "cpp", "rs", "ts"):
        return "source-code"
    raise ValueError(f"cannot classify evidence type for {path!r}")


def row_build(path: str):
    # The only build the paths state themselves: OoT26-docs 1.0.0 extracts.
    return "1.0.0" if "/1.0.0/" in path else None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("csv_path", help="local citation CSV (columns: citation,repository,commit_date,commit,file,permalink)")
    ap.add_argument("--out", default=None, help="output JSON path (default: data/source-registry.json at the repo root)")
    args = ap.parse_args()

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_path = args.out or os.path.join(root, "data", "source-registry.json")

    with open(args.csv_path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    seen_citations = set()
    included, excluded_self, excluded_nonremake = [], {}, {}
    for r in rows:
        citation = int(r["citation"])
        if citation in seen_citations:
            raise ValueError(f"duplicate citation {citation}")
        seen_citations.add(citation)
        repo = r["repository"].strip()
        commit = r["commit"].strip()
        path_ = r["file"].strip()
        permalink = r["permalink"].strip()
        if not commit or commit not in permalink:
            raise ValueError(f"citation {citation}: commit {commit!r} not found in permalink")
        if repo == SELF_REPOSITORY:
            excluded_self[repo] = excluded_self.get(repo, 0) + 1
            continue
        if repo in NON_REMAKE_REPOSITORIES:
            excluded_nonremake[repo] = excluded_nonremake.get(repo, 0) + 1
            continue
        if repo not in PROJECTS:
            raise ValueError(f"citation {citation}: unknown repository {repo!r} -- add it to PROJECTS or to the exclusion lists")
        included.append({
            "citation": citation,
            "project": repo,
            "commit": commit,
            "commitDate": r["commit_date"].strip(),
            "path": path_,
            "permalink": permalink,
            "evidenceType": evidence_type(path_),
            "build": row_build(path_),
            "scope": None,
            "useRestriction": None,
            "notes": ROW_NOTES.get(citation),
            "sharedOrigin": None,  # filled below from SHARED_ORIGINS
        })

    if len(included) + sum(excluded_self.values()) + sum(excluded_nonremake.values()) != len(rows):
        raise ValueError("reconciliation failed: included + excluded != input rows")
    if not included:
        raise ValueError("no rows included -- check the CSV")

    # Shared-origin groups: a group is emitted only when every member row is
    # present in this registry; members must name the origin row so a mirror
    # never passes as independent confirmation (upstream credit preserved).
    present = {r["citation"] for r in included}
    for group, entry in sorted(SHARED_ORIGINS.items(), key=lambda kv: sorted(kv[0])):
        members = sorted(group)
        missing = [c for c in members if c not in present]
        if missing:
            print(f"note: shared-origin group {members} not emitted (rows {missing} absent)")
            continue
        origin = entry["origin"]
        if origin not in present:
            raise ValueError(f"shared-origin group {members}: origin citation {origin} absent")
        for r in included:
            if r["citation"] not in group:
                continue
            if r["citation"] != origin:
                r["sharedOrigin"] = origin
                if not r["notes"]:
                    r["notes"] = entry["note"]

    doc = {
        "meta": {
            "description": (
                "Factual index of the external sources cited by this reference's community "
                "source review, limited to the Switch 2 remake (vanilla, no Master Quest). "
                "This repository's own rows and N64-era sources are excluded and counted "
                "under meta.exclusions. Per-row build, scope, useRestriction and notes are "
                "null unless the source review states the fact (unknown is link-only); "
                "licence and use restrictions live in the referenced project entry. "
                "sharedOrigin names the origin citation when a row mirrors or duplicates "
                "another row's content, so mirrors are never counted as independent "
                "confirmation and keep the upstream's credit."
            ),
            "generatedBy": "tools/build_source_registry.py",
            "totalInputRows": len(rows),
            "includedRows": len(included),
            "sharedOriginGroups": sorted(sorted(k) for k in SHARED_ORIGINS
                                         if all(c in {r["citation"] for r in included} for c in k)),
            "excludedRows": sum(excluded_self.values()) + sum(excluded_nonremake.values()),
            "exclusions": {
                "selfRows": sum(excluded_self.values()),
                "nonRemakeRows": sum(excluded_nonremake.values()),
                "nonRemakeRepositories": dict(sorted(excluded_nonremake.items())),
                "nonRemakeReasons": dict(sorted(NON_REMAKE_REPOSITORIES.items())),
            },
        },
        "projects": {k: dict(sorted(PROJECTS[k].items())) for k in sorted(PROJECTS)},
        "rows": sorted(included, key=lambda r: r["citation"]),
    }

    text = json.dumps(doc, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)

    print(f"input rows:        {len(rows)}")
    print(f"included:          {len(included)} ({len(PROJECTS)} projects)")
    print(f"excluded (self):   {sum(excluded_self.values())} {sorted(excluded_self)}")
    print(f"excluded (N64):    {sum(excluded_nonremake.values())} {dict(sorted(excluded_nonremake.items()))}")
    print(f"wrote:             {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())