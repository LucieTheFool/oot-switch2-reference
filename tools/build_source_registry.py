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

Files cited later than that review are in SUPPLEMENT below, sources without a
commit in UNPINNED.

Usage: python3 tools/build_source_registry.py <source-index.csv> [--out PATH]
       python3 tools/build_source_registry.py --refresh   (no CSV needed)
       (default --out is data/source-registry.json next to the repo root)
"""
import argparse
import csv
import json
import os
import sys
import urllib.parse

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
        "findingsUsed": True,
    },
    "MagicBeanDev/Longshot": {
        "name": "Longshot",
        "handle": "MagicBeanDev",
        "scope": "Live memory and state feed",
        "license": "GPL-3.0",
        "useRestriction": "GPL: documented as facts only; no code copied into this reference",
        "build": None,
        "findingsUsed": True,
    },
    "PracticeROM/sloperina": {
        "name": "sloperina",
        "handle": "PracticeROM",
        "scope": "Game data, findings, scene data and collision documentation",
        "license": "GPL-3.0",
        "useRestriction": "GPL: documented as facts only; check each section's build and evidence labels",
        "build": None,
        "findingsUsed": True,
    },
    "pixl27/ProjectReLink": {
        "name": "ProjectReLink",
        "handle": "pixl27",
        "scope": "Native remake port (inventory and teleport data headers)",
        "license": "GPL-3.0",
        "useRestriction": "GPL: documented as facts only; a modified version of Longshot, so its shared files are not a second source; the teleport table is generated from the owner's dump, not a public coordinate table",
        "build": None,
        "findingsUsed": True,
    },
    "tustin2121/OoT26-docs": {
        "name": "OoT26-docs",
        "handle": "tustin2121",
        "scope": "Public data extracts and mechanics documentation for the remake",
        "license": None,
        "useRestriction": "No licence grant found in the pinned tree: reference for names and meanings only, not permission to redistribute code or extracted data",
        "build": "1.0.0 public extracts",
        "findingsUsed": True,
    },
    "pedro-ggomes/oot-remake-easy-fishing": {
        "name": "oot-remake-easy-fishing",
        "handle": "pedro-ggomes",
        "scope": "Fishing mod; parameter notes for cross-check only",
        "license": "MIT",
        "useRestriction": "Keep the MIT notice; the mod changes numbers of the original game -- only the original values it names are used",
        "build": None,
        "findingsUsed": True,
    },
    "Traiver/OOT-SW2SE": {
        "name": "OOT-SW2SE",
        "handle": "Traiver",
        "scope": "Save editor: field IDs, names and value lists",
        "license": "MIT",
        "useRestriction": "Keep the MIT notice",
        "build": None,
        "findingsUsed": True,
    },
    "ZhaowTao/oot-sw2-save": {
        "name": "oot-sw2-save",
        "handle": "ZhaowTao",
        "scope": "Save library: field dictionary and format notes",
        "license": "MIT",
        "useRestriction": "Keep the MIT notice; credits Traiver for much of its field dictionary, so the two are not independent",
        "build": None,
        "findingsUsed": True,
    },
    "dazemc/bomb-flower": {
        "name": "Bomb Flower",
        "handle": "dazemc",
        "scope": "Save editor with its own dump of the key list",
        "license": "MIT",
        "useRestriction": "Keep the MIT notice",
        "build": None,
        "findingsUsed": True,
    },
    "Miragui/NX2navi-Trainer": {
        "name": "NX2navi Trainer",
        "handle": "Miragui",
        "scope": "Live memory trainer: names of stock count keys",
        "license": "MIT",
        "useRestriction": "Keep the MIT notice",
        "build": None,
        "findingsUsed": True,
    },
    "McSpazzy/gamedatalib": {
        "name": "gamedatalib",
        "handle": "McSpazzy",
        "scope": "Library for the save container format shared with other games",
        "license": "MIT",
        "useRestriction": "Keep the MIT notice; written for the file format, not for this game",
        "build": None,
        "findingsUsed": True,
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
    # The editor's oot_flags_db.json and the docs copy parse identically: one
    # flag database, not two confirmations. The editor published it on
    # 2026-11-10, the docs on 2026-12-12, so the editor's file is the origin.
    frozenset({75, 154}): {
        "kind": "sharedContent",
        "origin": 154,
        "note": ("oot_flags_db.json: the save editor's copy and the docs extract parse "
                 "identically -- one shared flag database, not two independent confirmations; the "
                 "editor published it first"),
    },
    # The docs findings page is a mirror of sloperina's findings: prefer the
    # original and credit it.
    frozenset({113, 181}): {
        "kind": "sharedOrigin",
        "origin": 181,
        "note": ("docs/info/mirrors/FINDINGS.mdx mirrors the original sloperina "
                 "findings page -- the mirror is not independent confirmation"),
    },
    # ProjectReLink is a modified version of Longshot; the item list is the same.
    frozenset({97, 147}): {
        "kind": "sharedOrigin",
        "origin": 147,
        "note": ("oot_cheat_items.h: ProjectReLink is a modified version of Longshot and "
                 "both headers hold the same 105 names -- one list, not two sources"),
    },
}

# Files this reference cites that the citation CSV does not list: files read
# later, licence files, and older pins that existing pages were built from.
# (citation, project, commit, commit date, path, note). Numbers below 1000 are
# the source review's own; later additions start at 1001. A path without a
# file extension is a directory and covers everything below it.
_ATLAS = "4ae9f3c985741be118a130aef1be7a85804070cd"
_CLAW_OLD = "fd03e78b53b9551232503e2f7afe4f94764240a9"
_CLAW = "ae01d560dead9568befd1420af9fcf229ecf2361"
_DOCS = "4466f1a18c955d4e9af4e2b178c8b798f6464495"
_EDITOR = "fe630bb3539c88c5525d3e37bc36bd0c203e2815"
_KABOSUNE = "df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498"
_LONGSHOT = "a2dc5385901812d183c4b7f0f9d48b295f17a510"
_OOTRR = "ac51690817cffe63d3fb201b8ed88cdb935753e0"
_OOTRR_OLD = "1e9248f5dd603374b5c87fa4083cedf6d0e87263"
_SW2SE = "738bd1dd1736e7754ae3358301f67bb88bf1f448"
_SW2SAVE = "34f453c37968f88354eec5c3340cfe646c5398e8"
_BOMB = "fc0ec7e261662bff644cce0741973831e80d1566"
_NAVI = "24005436d4506f6016510920c9b310f8b508f04c"
_GDLIB = "7a285d63a281819b3a51568eb5ef1c68fee959fc"
_INFERRED = ("pin worked out afterwards: the page that used it gave no commit, and this was the "
             "newest one at the time of use")
_OLD_OWNER = "cited as REALAZK/ootrr, the repository's earlier address"

SUPPLEMENT = [
    (70, "tustin2121/OoT26-docs", _DOCS, "2026-12-21",
     "src/data/1.0.0/catchable.json", None),
    (102, "Kabosune/oot-remake-modding", _KABOSUNE, "2026-12-06",
     "docs/event-flow.md", None),
    (159, "mrissaoussama/oot26-save-editor", _EDITOR, "2026-12-05",
     "tools/build_event_index.py", None),
    (160, "mrissaoussama/oot26-save-editor", _EDITOR, "2026-12-05",
     "tools/build_item_events.py", None),
    (161, "mrissaoussama/oot26-save-editor", _EDITOR, "2026-12-05",
     "tools/build_logic_dump.py", None),
    (163, "mrissaoussama/oot26-save-editor", _EDITOR, "2026-12-05",
     "tools/build_spawns.py", None),
    (1001, "MagicBeanDev/Longshot", _LONGSHOT, "2026-11-22",
     "docs/dev/reference/input.md", None),
    (1002, "MagicBeanDev/Longshot", _LONGSHOT, "2026-11-22",
     "docs/user/graphics-and-controls.md", None),
    (1003, "MagicBeanDev/Longshot", _LONGSHOT, "2026-11-22",
     "host/hos_main.c", None),
    (1004, "MagicBeanDev/Longshot", "9af4808f8b3e3a4ba1b45bb61cbd3d12a829121f", "2026-11-18",
     "gpu/vk/oot_cheat_items.h", "older revision quoted by the item keys"),
    (1005, "pixl27/ProjectReLink", "6b09809a16ce7bac2b3e2ce5108388d9584eeac0", "2026-12-04",
     "docs/dev/reference/behaviour-trees.md", None),
    (1006, "ootrando/ootrr", _OOTRR, "2026-12-21",
     "LICENSE", None),
    (1007, "ootrando/ootrr", _OOTRR, "2026-12-21",
     "NOTICE", None),
    (1008, "ootrando/ootrr", _OOTRR, "2026-12-21",
     "data/logic/World", None),
    (1009, "hiKareeem/Clawshot", _CLAW, "2026-12-20",
     "src/clawshot/data/world", None),
    (1010, "ootrando/ootrr", _OOTRR_OLD, "2026-12-16",
     "NOTICE", _OLD_OWNER),
    (1011, "ootrando/ootrr", _OOTRR_OLD, "2026-12-16",
     "data", _OLD_OWNER),
    (1012, "hiKareeem/Clawshot", _CLAW_OLD, "2026-12-15",
     "LICENSE", None),
    (1013, "hiKareeem/Clawshot", _CLAW_OLD, "2026-12-15",
     "docs", None),
    (1014, "hiKareeem/Clawshot", _CLAW_OLD, "2026-12-15",
     "plans/rounds", None),
    (1015, "hiKareeem/Clawshot", _CLAW_OLD, "2026-12-15",
     "src/clawshot", None),
    (1016, "tustin2121/OoT26-docs", _DOCS, "2026-12-21",
     "src/data", None),
    (1017, "mrissaoussama/oot26-save-editor", _EDITOR, "2026-12-05",
     "ootcore.py", None),
    (1018, "mrissaoussama/oot26-save-editor", _EDITOR, "2026-12-05",
     "ootsave_gui.py", None),
    (1019, "mrissaoussama/oot26-save-editor", _EDITOR, "2026-12-05",
     "tools", None),
    (1020, "antonioalvromero/Ocarina-Atlas", _ATLAS, "2026-12-13",
     "README.md", None),
    (1021, "antonioalvromero/Ocarina-Atlas", _ATLAS, "2026-12-13",
     "package.json", None),
    (1022, "antonioalvromero/Ocarina-Atlas", _ATLAS, "2026-12-13",
     "launcher", None),
    (1023, "antonioalvromero/Ocarina-Atlas", _ATLAS, "2026-12-13",
     "src/lib", None),
    (1024, "Traiver/OOT-SW2SE", _SW2SE, "2026-11-28",
     "LICENSE", None),
    (1025, "Traiver/OOT-SW2SE", _SW2SE, "2026-11-28",
     "editor.html", None),
    (1026, "ZhaowTao/oot-sw2-save", _SW2SAVE, "2026-11-13",
     "LICENSE", None),
    (1027, "ZhaowTao/oot-sw2-save", _SW2SAVE, "2026-11-13",
     "docs/DISCOVERY.md", None),
    (1028, "ZhaowTao/oot-sw2-save", _SW2SAVE, "2026-11-13",
     "docs/FORMAT.md", None),
    (1029, "ZhaowTao/oot-sw2-save", _SW2SAVE, "2026-11-13",
     "ootsw2/data/fields.json", "much of this dictionary is credited to OOT-SW2SE by its author"),
    (1030, "ZhaowTao/oot-sw2-save", _SW2SAVE, "2026-11-13",
     "ootsw2/savedir.py", None),
    (1031, "pedro-ggomes/oot-remake-easy-fishing", "4b06708de1dc4f652f08588649d18edaa3c783f6", "2026-11-29",
     "LICENSE", None),
    (1032, "dazemc/bomb-flower", _BOMB, "2026-11-24",
     "LICENSE", _INFERRED),
    (1033, "dazemc/bomb-flower", _BOMB, "2026-11-24",
     "assets/schema/gamedata_110.json", _INFERRED),
    (1034, "dazemc/bomb-flower", _BOMB, "2026-11-24",
     "docs/FIELDS.md", _INFERRED),
    (1035, "dazemc/bomb-flower", _BOMB, "2026-11-24",
     "docs/RESEARCH-FORMATS.md", _INFERRED),
    (1036, "dazemc/bomb-flower", _BOMB, "2026-11-24",
     "docs/SAVE-FORMAT.md", _INFERRED),
    (1037, "Miragui/NX2navi-Trainer", _NAVI, "2026-11-14",
     "LICENSE", _INFERRED),
    (1038, "Miragui/NX2navi-Trainer", _NAVI, "2026-11-14",
     "NX2navi_Trainer.py", _INFERRED),
    (1039, "McSpazzy/gamedatalib", _GDLIB, "2026-04-22",
     "LICENSE", _INFERRED),
    (1040, "McSpazzy/gamedatalib", _GDLIB, "2026-04-22",
     "lib", _INFERRED),
    (1047, "MagicBeanDev/Longshot", "09cbdd979eacfbd0c83e27fad7e50380985af02d", "2026-11-19",
     "docs/control.md", "stream description of release v3.0.0, compared with the later ones"),
    (1048, "Kabosune/oot-remake-modding", _KABOSUNE, "2026-12-06",
     "symbols/e0f3ccfa.toml", None),
    (1049, "Kabosune/oot-remake-modding", _KABOSUNE, "2026-12-06",
     "docs/warps.md", None),
    (1050, "hiKareeem/Clawshot", _CLAW_OLD, "2026-12-15",
     "plans/03-game-data.md", None),
    (1051, "ootrando/ootrr", _OOTRR, "2026-12-21",
     "data/flags.json", None),
    (1052, "Kabosune/oot-remake-modding", _KABOSUNE, "2026-12-06",
     "docs/sloperina-findings.md", None),
]

# Sources without a registry row: web pages, or one constant. "revision" says which version was
# used (a date, an archived copy, a page version). Without it the source is an open gap.
UNPINNED = [
    {
        "name": "Zelda Central",
        "url": "https://zeldacentral.com/games/ocarina-of-time-remake/gold-skulltula-locations/",
        "license": None,
        "usedFor": "numbered Gold Skulltula guide, used to match 64-bit flags to checklist numbers",
        "aliases": ["Zelda Central"],
        "reason": "web guide; the date is in our own notes",
        "revision": "read 2026-11-10; archived copy of 2026-11-08: https://web.archive.org/web/20261108023738/https://zeldacentral.com/games/ocarina-of-time-remake/gold-skulltula-locations/",
    },
    {
        "name": "VGC",
        "url": "https://www.videogameschronicle.com/guide/zelda-ocarina-of-time-switch-2-all-gold-skulltula-locations-and-which-have-moved/",
        "license": None,
        "usedFor": "dungeon Skulltula lists, used as a second check of the same matches",
        "aliases": ["VGC"],
        "reason": "web guide; the address was worked out afterwards, used before 2026-11-22",
        "revision": "archived copy of 2026-11-17: https://web.archive.org/web/20261117060527/https://www.videogameschronicle.com/guide/zelda-ocarina-of-time-switch-2-all-gold-skulltula-locations-and-which-have-moved/",
    },
    {
        "name": "zootr-nx (TurtIeSocks)",
        "url": "https://github.com/TurtIeSocks/zootr-nx",
        "license": "MIT until 2026-12-03, GPL-3.0-or-later since",
        "usedFor": "reads the play time key as PLAY_TIME, the same meaning as ours",
        "aliases": ["zootr-nx"],
        "reason": "one constant; the commit was worked out from the line number cited, which fits 2026-11-19 to 2026-11-23 only",
        "revision": "commit eabd0ec3cfc2893f33e4036923d283afd67552bf, crates/zootr/src/sweep/night.rs line 142",
    },
    {
        "name": "ZeldaMods wiki, AINB page",
        "url": "https://epd.zeldamods.org/wiki/AINB",
        "license": None,
        "usedFor": "general description of the AINB file format for older games, used as a guide",
        "aliases": ["epd.zeldamods.org"],
        "reason": "wiki page; the newest version when it was read on 2026-12-22",
        "revision": "page version 162 of 2026-11-09",
    },
    {
        "name": "GameBanana mod pages",
        "url": "https://gamebanana.com",
        "license": None,
        "usedFor": "names, offsets and record formats read from mod notes; every mod has its own row "
                   "with author and link in data/gamebanana-mods-survey.json",
        "aliases": ["gamebanana.com"],
        "reason": "mod pages have dates but no commits; terms differ per mod",
        "revision": "listing of 2026-12-16; every mod row has its link and the date of its last update",
    },
]


# Projects hosted on a Forgejo server instead of GitHub.
FORGEJO_HOSTS = {"MagicBeanDev/Longshot": "git.magicbean.dev"}

EVIDENCE_ENUM = ["license", "readme", "documentation", "data-extract", "source-code", "test", "directory"]


def evidence_type(path: str) -> str:
    base = path.rsplit("/", 1)[-1]
    if base.startswith("LICENSE") or base in ("NOTICE", "COPYING"):
        return "license"
    if base == "README.md":
        return "readme"
    if "." not in base:
        return "directory"
    ext = base.rsplit(".", 1)[-1].lower()
    if ext in ("json", "tsv", "csv", "toml", "xml"):
        return "data-extract"
    if ext in ("md", "mdx"):
        return "documentation"
    if path.startswith("tests/") or base.startswith("test_"):
        return "test"
    if ext in ("py", "c", "h", "cpp", "rs", "ts", "html"):
        return "source-code"
    raise ValueError(f"cannot classify evidence type for {path!r}")


def row_build(path: str):
    # The only build the paths state themselves: OoT26-docs 1.0.0 extracts.
    return "1.0.0" if "/1.0.0/" in path else None


def make_permalink(project, commit, path_):
    """Permalink of a supplement row; a directory uses the host's tree form."""
    quoted = urllib.parse.quote(path_)
    if project in FORGEJO_HOSTS:
        return f"https://{FORGEJO_HOSTS[project]}/{project}/src/commit/{commit}/{quoted}"
    kind = "tree" if evidence_type(path_) == "directory" else "blob"
    return f"https://github.com/{project}/{kind}/{commit}/{quoted}"


def make_row(citation, project, commit, commit_date, path_, permalink, note=None):
    return {
        "citation": citation,
        "project": project,
        "commit": commit,
        "commitDate": commit_date,
        "path": path_,
        "permalink": permalink,
        "evidenceType": evidence_type(path_),
        "build": row_build(path_),
        "scope": None,
        "useRestriction": None,
        "notes": note,
        "sharedOrigin": None,  # filled in build_doc from SHARED_ORIGINS
    }


def read_csv(csv_path):
    """Rows of the private citation CSV: (included rows, self counts, N64 counts)."""
    with open(csv_path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    seen, included, excluded_self, excluded_nonremake = set(), [], {}, {}
    for r in rows:
        citation = int(r["citation"])
        if citation in seen:
            raise ValueError(f"duplicate citation {citation}")
        seen.add(citation)
        repo, commit = r["repository"].strip(), r["commit"].strip()
        path_, permalink = r["file"].strip(), r["permalink"].strip()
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
        included.append(make_row(citation, repo, commit, r["commit_date"].strip(), path_,
                                 permalink, ROW_NOTES.get(citation)))
    if len(included) + sum(excluded_self.values()) + sum(excluded_nonremake.values()) != len(rows):
        raise ValueError("reconciliation failed: included + excluded != input rows")
    if not included:
        raise ValueError("no rows included -- check the CSV")
    return included, excluded_self, excluded_nonremake


def read_registry(path):
    """The same three values from an existing registry, so that a change to the
    tables in this file can be applied without the private CSV."""
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    extra = {s[0] for s in SUPPLEMENT}
    included = [make_row(r["citation"], r["project"], r["commit"], r["commitDate"], r["path"],
                         r["permalink"], ROW_NOTES.get(r["citation"]))
                for r in doc["rows"] if r["citation"] not in extra and r["citation"] < 1000]
    excl = doc["meta"]["exclusions"]
    return included, {SELF_REPOSITORY: excl["selfRows"]}, dict(excl["nonRemakeRepositories"])


def build_doc(included, excluded_self, excluded_nonremake):
    included = list(included)
    taken = {r["citation"] for r in included}
    for citation, project, commit, commit_date, path_, note in SUPPLEMENT:
        if citation in taken:
            raise ValueError(f"supplement citation {citation} is already used")
        if project not in PROJECTS:
            raise ValueError(f"supplement citation {citation}: unknown repository {project!r}")
        taken.add(citation)
        included.append(make_row(citation, project, commit, commit_date, path_,
                                 make_permalink(project, commit, path_), note))

    # Shared-origin groups: a group is emitted only when every member row is
    # present in this registry; members must name the origin row so a mirror
    # never passes as independent confirmation (upstream credit preserved).
    present = {r["citation"] for r in included}
    groups = [k for k in SHARED_ORIGINS if k <= present]
    for group in sorted(set(SHARED_ORIGINS) - set(groups), key=sorted):
        print(f"note: shared-origin group {sorted(group)} not emitted (rows {sorted(group - present)} absent)")
    for group in groups:
        entry = SHARED_ORIGINS[group]
        for r in included:
            if r["citation"] in group and r["citation"] != entry["origin"]:
                r["sharedOrigin"] = entry["origin"]
                r["notes"] = r["notes"] or entry["note"]

    excluded = sum(excluded_self.values()) + sum(excluded_nonremake.values())
    return {
        "meta": {
            "description": (
                "Factual index of the external sources this reference cites, limited to the "
                "Switch 2 remake (vanilla, no Master Quest). "
                "This repository's own rows and N64-era sources are excluded and counted "
                "under meta.exclusions. Per-row build, scope, useRestriction and notes are "
                "null unless the source review states the fact (unknown is link-only); "
                "licence and use restrictions live in the referenced project entry. "
                "sharedOrigin names the origin citation when a row mirrors or duplicates "
                "another row's content, so mirrors are never counted as independent "
                "confirmation and keep the upstream's credit. A row of type directory covers "
                "every file below it. unpinned lists sources that have no commit to pin."
            ),
            "generatedBy": "tools/build_source_registry.py",
            "totalInputRows": len(included) + excluded,
            "includedRows": len(included),
            "supplementRows": len(SUPPLEMENT),
            "sharedOriginGroups": sorted(sorted(k) for k in groups),
            "excludedRows": excluded,
            "exclusions": {
                "selfRows": sum(excluded_self.values()),
                "nonRemakeRows": sum(excluded_nonremake.values()),
                "nonRemakeRepositories": dict(sorted(excluded_nonremake.items())),
                "nonRemakeReasons": dict(sorted(NON_REMAKE_REPOSITORIES.items())),
            },
        },
        "projects": {k: dict(sorted(PROJECTS[k].items())) for k in sorted(PROJECTS)},
        "rows": sorted(included, key=lambda r: r["citation"]),
        "unpinned": sorted(UNPINNED, key=lambda u: u["name"].lower()),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("csv_path", nargs="?", help="local citation CSV (columns: citation,repository,commit_date,commit,file,permalink)")
    ap.add_argument("--refresh", action="store_true", help="no CSV: keep the committed CSV rows and apply the tables in this file")
    ap.add_argument("--out", default=None, help="output JSON path (default: data/source-registry.json at the repo root)")
    args = ap.parse_args()
    if bool(args.csv_path) == args.refresh:
        ap.error("give either the CSV or --refresh")

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    committed = os.path.join(root, "data", "source-registry.json")
    out_path = args.out or committed
    doc = build_doc(*(read_registry(committed) if args.refresh else read_csv(args.csv_path)))

    text = json.dumps(doc, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)

    meta = doc["meta"]
    print(f"included:          {meta['includedRows']} ({len(PROJECTS)} projects, {meta['supplementRows']} added here)")
    print(f"excluded (self):   {meta['exclusions']['selfRows']}")
    print(f"excluded (N64):    {meta['exclusions']['nonRemakeRows']}")
    print(f"without a pin:     {len(doc['unpinned'])}")
    print("wrote:             " + os.path.basename(out_path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
