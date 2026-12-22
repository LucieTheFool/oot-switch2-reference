#!/usr/bin/env python3
"""Audit of the whole reference: totals, dead references, conflicts, stale
statements, attribution and privacy.

    python tools/build_coverage_audit.py             write the report
    python tools/build_coverage_audit.py --check     compare the committed report with a fresh run (CI)
    python tools/build_coverage_audit.py --strict    also fail while attribution gaps are open
    python tools/build_coverage_audit.py --private-terms FILE
                                                     also search for words that must stay private,
                                                     one per line; hits are printed, never written

Reads only this repository: no game data, no network. Standard library only.
Output is deterministic. A new file in data/ needs no change here: it is counted
by a general rule and listed under `unregistered` until it has a row in DATASETS.
"""
import argparse
import json
import posixpath
import re
import sys
import urllib.parse
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from save_diff import TYPES, murmur3_32  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT_JSON = "data/coverage-audit.json"
OUT_DOC = "docs/coverage-audit.md"
OWN = {OUT_JSON, OUT_DOC}
SELF_HANDLE = "LucieTheFool"

# What one dataset counts: (unit, [places of its main records], basis).
# basis: files = read from the game's data files or program; saves / live = seen
# in saves or in a running game; community = taken from or about other projects.
DATASETS = {
    "reference-index": ("datasets", ["datasets"], "files"),
    "verification-delta": ("checks", ["checks"], "files, saves"),
    "achievements": ("medals and statues", ["medals", "hallOfTheFallenFoes"], "saves, live"),
    "actor-registry": ("actors", ["actors"], "files"),
    "amiibo-rules": ("rules", ["rules"], "files"),
    "areas": ("areas", ["bancStages"], "files, saves"),
    "boss-mechanics": ("fights", ["fights"], "files"),
    "checklist": ("checklist entries", ["entries"], "saves, live"),
    "chest-evidence": ("placed objects", ["chests"], "files"),
    "combat-damage": ("actors", ["targets"], "files"),
    "dungeon-routes": ("dungeons", ["dungeons"], "files"),
    "enemy-behaviour": ("actors", ["enemies"], "files"),
    "enemy-spawns": ("placed objects", ["placements"], "files"),
    "enums": ("32-bit keys", ["enums"], "files, saves"),
    "equipment-and-dpad": ("32-bit keys", ["keys"], "files, saves"),
    "event-graph": ("events", ["events"], "files"),
    "event-graph-conditions": ("conditions", ["conditions"], "files"),
    "event-graph-edges": ("links", ["edges"], "files"),
    "field-reconciliation": ("32-bit keys", ["candidates", "conflicts"], "files, community"),
    "flag-groups": ("groups", [""], "files"),
    "gamebanana-mods-survey": ("mods", ["mods"], "community"),
    "gamedata-container-path": ("functions", ["functions"], "files"),
    "gamedata-functions": ("functions", ["functions"], "community"),
    "gamedata-key-tables": ("tables", ["tables"], "files"),
    "gamedatalist-facts": ("key types", ["perType"], "files"),
    "gamedatalist-record-formats": ("record layouts", ["recordLayouts"], "files, community"),
    "grant-and-warp-paths": ("functions", ["functions"], "files"),
    "hundo-gap-analysis": ("64-bit keys", ["bool64.flags"], "saves"),
    "ingame-results-template": ("test steps", ["steps"], "none yet"),
    "item-acquisition": ("items", ["items"], "files, saves"),
    "items": ("items", ["entries"], "files, saves"),
    "key-name-leads": ("32-bit keys", ["leads"], "community"),
    "key-name-leads-mods": ("32-bit keys", ["leads"], "community"),
    "key-name-recovery": ("32-bit keys", ["leads"], "files"),
    "key-name-recovery-2": ("32-bit keys", ["leads"], "files"),
    "key-name-recovery-3": ("32-bit keys", ["leads"], "files, community"),
    "keys64": ("64-bit keys", [""], "saves, community"),
    "live-memory": ("game ports", ["games"], "live"),
    "live-memory-emulators": ("backends", ["backends"], "community"),
    "live-observations": ("topics", ["topics"], "community"),
    "location-checks": ("placed objects and events", ["records"], "files, community"),
    "logic": ("locations", ["locations"], "saves, files"),
    "loot-tables": ("tables and placed drops", ["tables", "subtables", "placed"], "files"),
    "medal-evidence": ("medals and statues", ["medals", "statues"], "files, saves"),
    "minigame-rules": ("minigames", ["games"], "files"),
    "mod-offsets-verification": ("offsets", ["entries", "hookSites"], "files, community"),
    "npc-quests": ("actors, schedules, quests", ["npcs", "schedules", "quests"], "files"),
    "npc-quests-choices": ("choices", ["choices"], "files"),
    "oot-original-flag-crosswalk": ("N64 flag names", ["rows"], "community"),
    "open-questions": ("questions", ["questions"], "all"),
    "placement-flag-derivation": ("rules", ["derivationRules"], "files, saves"),
    "placement-key-coverage": ("sources searched", ["sourcesSearched"], "files, saves"),
    "player-motion": ("parameters", ["parameters"], "files, community"),
    "presentation-systems": ("camera modes and scenes", ["cameraModes", "scenes"], "files"),
    "randomizer-crossref": ("community locations", ["locations"], "community"),
    "remake-extract": ("inputs", ["inputs"], "files"),
    "runtime-state-locations": ("runtime values", ["entries"], "files, community"),
    "save-editor-coverage": ("editors", ["editors"], "community"),
    "save-format": ("value types", ["saveFormat.types"], "saves"),
    "scarecrow-song": ("32-bit keys", ["keys"], "saves"),
    "scene-objects": ("scenes", ["scenes"], "files"),
    "shop-stock": ("shelves", ["shelves"], "files"),
    "source-registry": ("source files", ["rows"], "community"),
    "threads-of-time": ("quests", ["entries"], "saves, files"),
    "time-of-day": ("statements", ["facts"], "saves, files"),
    "world-interactions": ("barriers, paths, settings", ["barriers", "rails", "settings"], "files"),
    "world-state": ("time checks and maps", ["timeChecks", "startingWeather"], "files"),
    "world-transitions": ("exits, starts, moves", ["exits", "startPositions", "eventMoves"], "files"),
    "write-recipes": ("recipes", ["recipes"], "live, saves"),
    "zelda-notes-medals": ("medals and keys", ["medals", "unmappedInt64"], "saves, files"),
    "zelda-notes-recorder": ("statistics", ["statsEnum.entries"], "files"),
}
KEY_FILES = ("32-bit keys", "saves, live, community")  # every data/keys/<category>.json

# Datasets that repeat what others say. Their labels are claims, not our statements.
CLAIMS = {"save-editor-coverage", "randomizer-crossref", "gamebanana-mods-survey",
          "field-reconciliation", "open-questions", "oot-original-flag-crosswalk"}

LEVELS = ("confirmed", "likely", "guess")
OBSERVED = re.compile(r"(?i)\bsaves?\b|\bslots?\b|slot_|\blive\b|in[- ]game|\bplay(?:ing|ed|through)?\b|watch|"
                      r"\bdiff|\bseen\b|flip|\bheld\b|tracker|collect|observ|\blog\b|real files|reference files")
HASH_FIELDS = ("hash", "key", "stockKey", "isGetKey", "capacityHash", "saveKey", "openFlag")
HEX32 = re.compile(r"^0x[0-9A-Fa-f]{8}$")
HEX64 = re.compile(r"^0x[0-9A-Fa-f]{16}$")
PLACEMENT = re.compile(r"^\d{12,20}$")
TYPE_ALIASES = {"u32": "UInt", "s32": "Int", "bool": "Bool"}
SAVE_FILES = {"progress.sav": 0, "option.sav": 1, "caption.sav": 2, "account.sav": 3}
FLAG_FIELDS = ("flag", "openFlag", "presenceFlag", "existsIf", "keyName", "countKey", "unlockFlag")
ACTOR_FIELDS = ("actor", "weapon", "keeper")
SCENE_FIELDS = ("scene", "stage")

# Statements that later work disproved. `pattern` finds the old wording, `basis`
# is the page that corrects it, `need` is one of the lower-case
# words that must be in a file before it is searched. A match is left out when the
# words around it (RETOLD) show that the statement is quoted as an error.
RETOLD = r"(?i)not a constant|likely wrong for|does not mean|not mean|guessed|was wrong|earlier version|corrected|disproved|no longer"
STALE = [
    {"id": "reset-24-per-scene", "need": ["per-scene", "scene reset", "per scene"],
     "basis": "docs/reset-types.md",
     "pattern": r"(?i)per-scene keys|per-scene and respawning entries|24 scene reset|\b24\b[^.|]{0,15}per scene",
     "say": "Reset value 24 survives an area change (saves hold chests of up to 42 areas at once). 280 is "
            "cleared; 88 can outlast one change. Name 280 instead of 24, and lower 88 to unknown."},
    {"id": "clock-not-in-save", "need": ["clock"],
     "basis": "docs/world-state.md",
     "pattern": r"(?i)clock is not in the (?:save|GameData)|clock value is not in the saves|"
                r"saved counters?[^.]{0,60}neither is a day clock|"
                r"running clock[^.]{0,60}still need",
     "say": "The save holds the clock: UInt64 0xEF10B80F, seconds since midnight in the low half and the moon "
            "phase in the high half."},
    {"id": "clock-value", "need": ["0xef10b80f", "two packed"],
     "basis": "docs/world-state.md",
     "pattern": r"(?i)0xEF10B80F.*Identical in every slot|looks like two packed u32 values",
     "say": "0xEF10B80F is two packed 32-bit numbers and differs between saves: seconds since midnight (low), moon "
            "phase (high)."},
    {"id": "clock-open", "need": ["seconds/float", "outside those saves"],
     "basis": "docs/world-state.md",
     "pattern": r"(?i)live seconds/float location|leads outside those saves",
     "say": "Location and saved copy of the clock are known. A day took 12 real minutes in one live reading. Still open: where the clock stops."},
    {"id": "explorer-constant", "need": ["15ea6aa2"],
     "basis": "docs/medal-evidence.md",
     "pattern": r"(?i)15EA6AA2.*(?:constant|never move|exactly 100|100 on every advanced|guess)",
     "say": "0x15EA6AA2 takes values from 0 to 100 that rise over a playthrough: likely the Explorer percentage."},
    {"id": "historic-battles-guess", "need": ["9004bd5a"],
     "basis": "docs/medal-evidence.md",
     "pattern": r"(?i)9004BD5A.*(?:\bguess|fit equally|boss rush finished)",
     "say": "0x9004BD5A rose from 2 to 3 when the third Boss Rush course was first cleared, the rival keys did "
            "not: likely."},
    {"id": "monsters-bane-sum", "need": ["sum of"],
     "basis": "docs/medal-evidence.md",
     "pattern": r"(?i)higher than the sum of these|sum of the per-enemy keys came out lower",
     "say": "The total is not a sum of the kill counters and can be lower than it (808 against 866): some kills "
            "raise only the enemy's own counter."},
    {"id": "statue-keys", "need": ["defeatedenemynum.enemy_"],
     "basis": "docs/medal-evidence.md",
     "pattern": r"DefeatedEnemyNum\.Enemy_(?:Stalfos|Lizalfos)\b(?!_)", "files": r"docs/achievements\.",
     "say": "No Hall statue uses this counter. Stalfos: Enemy_Stalfos_Weak, and DreamWorld_DefeatStalfos for the "
            "Shadow Temple one. Lizalfos: Enemy_MiddleBoss_Lizalfos."},
    {"id": "amiibo-reward-file", "need": ["reward file"],
     "basis": "docs/amiibo-rules.md",
     "pattern": r"(?i)(?:amiibo[^.\n]{0,40}reward file|reward file[^.\n]{0,40}amiibo)[^.\n]{0,40}"
                r"(?:missing|absent|not (?:found|in|part|included))",
     "say": "The amiibo reward file was read; its rows equal those in data/items.json."},
    {"id": "stun-not-in-files", "need": ["stun"],
     "basis": "docs/boss-mechanics.md",
     "pattern": r"(?i)stays stunned is not in these files|\"claim\": \"(?:stun lasts 385|a boss stun of 105)",
     "say": "Both reported stun times were found in the behaviour graphs."},
    {"id": "switches-unknown", "need": ["switch"],
     "basis": "docs/dungeon-routes.md", "files": r"docs/scene-objects\.md",
     "pattern": r"This is why every switch is `unknown`",
     "say": "The logic modules can be read now; what each dungeon switch does is in dungeon-routes."},
    {"id": "area-volumes-rejected", "need": ["area volumes"],
     "basis": "docs/dungeon-routes.md",
     "pattern": r"(?i)area volumes were tried and rejected\.",
     "say": "Check against dungeon-routes, which uses these volumes for openings between rooms."},
    {"id": "logic-not-decoded", "need": ["not decoded"],
     "basis": "docs/ainb.md",
     "pattern": r"(?i)logic files?,? (?:that is|which are) not decoded",
     "say": "tools/ainb.py reads every logic file now. Say \"not evaluated here\" or read them."},
    {"id": "stage-key-name", "need": ["0x1d6189da"],
     "basis": "data/key-name-recovery.json",
     "pattern": r"CurrentStage`? (?:String64 |key )`?0x1D6189DA",
     "say": "The key 0x1D6189DA is named Sequence_CurrentBanc. CurrentStage does not hash to it."},
    {"id": "room-not-found", "need": ["room"],
     "basis": "docs/live-observations.md",
     "pattern": r"(?i)\| Room / floor \| not found|Room index and floor number live location not found|"
                r"chain to the Player actor, live room and floor|small-key count, live room/floor",
     "say": "The room is the key DungeonRoom (0x9B529F63), -1 outside a dungeon. The floor is still unknown."},
    {"id": "message-window-not-found", "need": ["window", "dialogue-open", "open flag"],
     "basis": "docs/live-observations.md",
     "pattern": r"(?i)no open flag found|Window open/closed flag not found|Global path to the window object not found|"
                r"a dialogue-open flag",
     "say": "sloperina reads the window's state at + 0x2F8 of the screen MessageDialog_00."},
    {"id": "event-running-not-found", "need": ["event-running", "is running"],
     "basis": "docs/live-observations.md",
     "pattern": r"(?i)an event-running boolean|No confirmed 'is running' boolean",
     "say": "Longshot and sloperina agree: an event runs while [[0x4C7E090]] + 0x68 is not 0."},
    {"id": "actor-manager-label", "need": ["label looks wrong", "actormgr"],
     "basis": "docs/live-observations.md",
     "pattern": r"(?i)so that label looks wrong|Static global chain to the player \(ActorMgr list\) not found",
     "say": "sloperina walked the tree at [0x4E90D90] + 0x38 in game and found 140 to 1,000 actors. Its evidence "
            "is stronger; keep both until seen here."},
    {"id": "file-count", "need": ["58 "],
     "basis": "docs/coverage-audit.md",
     "pattern": r"(?i)\b58 (?:committed )?(?:data )?files",
     "say": "The number of data files changes; name the check instead of a count."},
]

PRIVACY = [
    ("user folder", re.compile(r"(?i)(?<![A-Za-z])[A-Z]:[\\/]+(?:Users|home)[\\/]|/(?:home|Users)/\w+|/c/(?:Users)/")),
    ("drive path", re.compile(r"(?<![A-Za-z0-9`])[C-Z]:[\\/]{1,2}[A-Za-z]\w+[\\/]")),
    ("task id", re.compile(r"\bt_[0-9a-f]{8}\b")),
    ("mail address", re.compile(r"\b[\w.+-]+@[\w-]+\.(?:com|net|org|dev|io)\b")),
]

ANONYMOUS = re.compile(r"(?i)\ba community (?:tester|member|player|user)\b")
UNNAMED_PACK = re.compile(r"(?i)third-party (?:symbol pack|notes)|modding repo notes")  # fine if the page names it
CITED_AS = {  # how prose names a project, where its plain name would be ambiguous
    "ItsNotRexed/Hookshot": r"ItsNotRexed|oot_catalog\.py",
    "MagicBeanDev/Longshot": r"MagicBeanDev|Longshot \[?`?[0-9a-f]{7,8}\b|Longshot(?:'s)? (?:code|source|stream)",
    "antonioalvromero/Ocarina-Atlas": r"(?i)Ocarina[- ]Atlas|antonioalvromero",
    "hiKareeem/Clawshot": r"(?i)Clawshot",
    "ootrando/ootrr": r"(?i)\bootrr\b(?!_tracker)",
    "mrissaoussama/oot26-save-editor": r"(?i)oot26-save-editor|mrissaoussama",
    "PracticeROM/sloperina": r"(?i)sloperina",
    "tustin2121/OoT26-docs": r"(?i)OoT26-docs|tustin2121",
    "Kabosune/oot-remake-modding": r"(?i)Kabosune",
    "pixl27/ProjectReLink": r"(?i)ProjectReLink",
    "pedro-ggomes/oot-remake-easy-fishing": r"(?i)easy-fishing mod|pedro-ggomes",
    "Miragui/NX2navi-Trainer": r"NX2navi[- ]Trainer",
    "dazemc/bomb-flower": r"Bomb Flower's|dazemc",
    "McSpazzy/gamedatalib": r"(?i)gamedatalib\b",
}
REPO_ALIASES = {"REALAZK/ootrr": "ootrando/ootrr"}
LABEL_SOURCES = {"save-editor": "mrissaoussama/oot26-save-editor", "sloperina": "PracticeROM/sloperina",
                 "ootrr": "ootrando/ootrr"}
REPO_URL = re.compile(r"https?://(github\.com|git\.magicbean\.dev)/([\w.-]+/[\w.-]+?)(?:\.git)?"
                      r"(?=[/#?)\s\"'`>|\\,;]|\.?$|\.\s)"
                      r"(?:/(?:blob|tree|commit|src/commit)/([0-9a-f]{40})((?:/[^\s)\"'\\<>`|#]*)?))?", re.M)

NOT_MEASURED = [
    "How far a pinned source has moved on since it was read. That needs the network; see Updating a source.",
    "Whether a key hash without a name exists in the game's list. The full list is not in this repository; only "
    "named and described keys can be looked up.",
    "Whether a placement id exists in the game, when it is not one of the ids published in scene-objects.",
    "Whether two texts mean different things. Types, names, reset values, defaults, files, confidence, actors and "
    "rooms are compared; free text is only searched for known old statements.",
    "How complete the game itself is covered: scenery, sounds, models, text and program code have no denominator here.",
    "Master Quest. It is left out on purpose.",
    "How often a likely statement is right. That needs checks in the running game.",
]


# --- reading ---------------------------------------------------------------------------------------------

class Repo:
    """Text files by path. Tests build one from a dict."""

    def __init__(self, files):
        self.files = {k: v.replace("\r\n", "\n") for k, v in sorted(files.items()) if k not in OWN}
        self.data = {k: json.loads(v) for k, v in self.files.items()
                     if k.startswith("data/") and k.endswith(".json")}
        self.registry = self.data.get("data/source-registry.json",
                                      {"projects": {}, "rows": [], "meta": {}, "unpinned": []})
        self.nodes = {k: [(p, v) for p, v in walk(d) if isinstance(v, dict)] for k, d in self.data.items()}
        self.lines = {k: v.split("\n") for k, v in self.files.items()}
        self.citations = None
        self.lower = {}
        self.names = {}       # key hash -> name
        for k in sorted(self.data):
            if k.startswith("data/key-name-recovery"):
                for lead in self.data[k].get("leads", []):
                    self.names[hash32(lead[0])] = lead[1]
        self.described = Counter()
        for k in sorted(self.data):
            if is_key_file(k):
                for row in self.data[k]:
                    self.described[hash32(row["hash"])] += 1
                    if row.get("name"):
                        self.names.setdefault(hash32(row["hash"]), row["name"])

    @classmethod
    def load(cls, root):
        files = {}
        paths = [p for p in root.iterdir() if p.is_file()]
        for top in ("data", "docs", "schemas", "tools", ".github"):
            paths += [p for p in (root / top).rglob("*") if p.is_file() and "__pycache__" not in p.parts]
        for p in paths:
            if p.suffix in (".md", ".json", ".py", ".yml", ".toml", ".hexpat", ".txt", ".csv", "") and p.name != ".git":
                files[p.relative_to(root).as_posix()] = p.read_text(encoding="utf-8")
        return cls(files)

    def low(self, path):
        if path not in self.lower:
            self.lower[path] = self.files.get(path, "").lower()
        return self.lower[path]

    def text(self, *prefixes, skip=()):
        for path, text in self.files.items():
            if (not prefixes or path.startswith(prefixes)) and path not in skip:
                yield path, text


def is_key_file(path):
    return path.startswith("data/keys/") and not path.endswith("/index.json")


def stem(path):
    return path[5:-5]


def hash32(text):
    return "0x" + text[2:].upper()


def hash_of(name):
    return "0x%08X" % murmur3_32(name)


def walk(value, path=""):
    yield path, value
    if isinstance(value, dict):
        for k, v in value.items():
            yield from walk(v, f"{path}.{k}" if path else k)
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from walk(v, f"{path}[{i}]")


def dicts(repo, skip=()):
    for file, nodes in repo.nodes.items():
        if stem(file) not in skip:
            for path, value in nodes:
                yield file, path, value


def level(text):
    """confirmed / likely / guess / None, from the many ways the files write it."""
    if not isinstance(text, str):
        return None
    word = text.strip().lower()
    if word.startswith("confirmed-by-reproduction"):
        return "likely"  # the name reproduces the hash; nothing was seen
    if word.startswith("verified in game"):
        return "confirmed"
    for name in LEVELS:
        if re.match(name + r"\b", word):
            return name
    return None


def at(doc, path):
    for part in filter(None, path.split(".")):
        doc = doc.get(part) if isinstance(doc, dict) else None
    return doc


# --- 1. totals -------------------------------------------------------------------------------------------

def build_tag(doc):
    if not isinstance(doc, dict):
        return None
    meta = doc.get("meta") if isinstance(doc.get("meta"), dict) else {}
    for value in (doc.get("build"), doc.get("gameVersion"), doc.get("gameBuild"), meta.get("build"),
                  meta.get("gameVersion"), meta.get("gameBuild"), doc.get("buildId")):
        if isinstance(value, dict):
            value = value.get("version")
        m = re.search(r"\b1\.\d\.\d\b", value) if isinstance(value, str) else None
        if m:
            return m[0]
        if isinstance(value, str) and value.startswith("E0F3CCFA"):
            return "1.1.1"
    return None


def confidence_counts(doc):
    marks, evidence = Counter(), Counter()
    for path, v in walk(doc):
        if isinstance(v, dict):
            lv = level(v.get("confidence")) or (level(v.get("status")) if "confidence" not in v else None)
            if lv and path:
                marks[lv] += 1
                if lv == "confirmed":
                    said = " ".join(str(v[k]) for k in ("evidence", "basis", "note", "finding") if v.get(k))
                    evidence["observed" if OBSERVED.search(said) else "other" if said else "none"] += 1
        elif isinstance(v, list) and len(v) == 5 and all(isinstance(x, str) for x in v) and level(v[4]):
            marks[level(v[4])] += 1
    whole = level(doc.get("confidence")) if isinstance(doc, dict) else None
    return marks, evidence, whole


def totals(repo):
    rows, unregistered = [], []
    for file, doc in repo.data.items():
        name = stem(file)
        if name == "keys/index":
            continue
        if is_key_file(file):
            unit, places, basis = KEY_FILES[0], [""], KEY_FILES[1]
        elif name in DATASETS:
            unit, places, basis = DATASETS[name]
        else:
            unregistered.append(name)
            unit, basis = "records (general rule)", "not registered"
            places = [""] if isinstance(doc, list) else [k for k, v in doc.items() if isinstance(v, list)]
        counts = {}
        for place in places:
            value = doc if place == "" else at(doc, place)
            if value is None:
                raise SystemExit(f"{file}: no '{place}'. Update its row in DATASETS ({__file__.rsplit('/', 1)[-1]}).")
            counts[place or "rows"] = len(value)
        marks, evidence, whole = confidence_counts(doc)
        rows.append({"dataset": name, "unit": unit, "records": sum(counts.values()), "parts": counts,
                     "build": build_tag(doc), "basis": basis, "wholeFile": whole,
                     "marks": {lv: marks[lv] for lv in LEVELS},
                     "confirmedEvidence": {k: evidence[k] for k in ("observed", "other", "none")}})
    return rows, unregistered


def gamedata(repo):
    """Key numbers, apart from all other counts."""
    inv = at(repo.data.get("data/field-reconciliation.json", {}), "inventory") or {}
    leads = {hash32(x[0]) for f, d in repo.data.items() if f.startswith("data/key-name-recovery")
             for x in d.get("leads", [])}
    keys64 = {r["key"].upper() for r in repo.data.get("data/keys64.json", [])}
    cover = repo.data.get("data/placement-key-coverage.json", {})
    explained = at(cover, "explainedBefore.total")
    total32, total64 = inv.get("keys32"), inv.get("keys64")
    levels32 = Counter(level(r.get("confidence")) for f, d in repo.data.items() if is_key_file(f) for r in d)
    levels64 = Counter(level(r.get("confidence")) for r in repo.data.get("data/keys64.json", []))
    return {
        "keys32": {"total": total32, "named": len(leads), "unnamed": total32 - len(leads) if total32 else None,
                   "described": len(repo.described), "rows": sum(repo.described.values()),
                   "describedByConfidence": {lv: levels32[lv] for lv in LEVELS}},
        "keys64": {"total": total64, "described": len(keys64), "linkedToPlacement": explained,
                   "notLinked": total64 - explained if total64 and explained else None,
                   "describedByConfidence": {lv: levels64[lv] for lv in LEVELS}},
        "note": "Named means a string hashes to the key. Described means the key has a row with a meaning in "
                "data/keys or data/keys64.json. Neither says the meaning was seen in game.",
    }


# --- 2. references ---------------------------------------------------------------------------------------

def slug(heading):
    heading = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading.strip()).replace("`", "").replace("*", "")
    return re.sub(r"[^\w\- ]", "", re.sub(r"<[^>]+>", "", heading).lower()).replace(" ", "-")


def anchors(text):
    out, seen, code = set(), Counter(), False
    for line in text.split("\n"):
        if line.startswith("```"):
            code = not code
        m = None if code else re.match(r"#{1,6}\s+(.*?)\s*#*$", line)
        if m:
            s = slug(m[1])
            out.add(f"{s}-{seen[s]}" if seen[s] else s)
            seen[s] += 1
        out.update(re.findall(r'(?:id|name)="([^"]+)"', line))
    return out


def doc_links(repo):
    folders = {posixpath.dirname(f) for f in repo.files} | {posixpath.dirname(f) for f in OWN}
    known = {f: anchors(t) for f, t in repo.files.items() if f.endswith(".md")}
    checked, broken = 0, []
    for file, text in repo.files.items():
        if not file.endswith(".md"):
            continue
        code = False
        for n, line in enumerate(text.split("\n"), 1):
            if line.startswith("```"):
                code = not code
            if code:
                continue
            line = re.sub(r"`[^`]*`", "", line)
            for m in [*re.finditer(r"\]\(([^)\s]+)[^)]*\)", line), *re.finditer(r"^\[[^\]]+\]:\s*(\S+)", line)]:
                if re.match(r"[a-z]+:", m[1]):
                    continue
                checked += 1
                path, _, anchor = m[1].partition("#")
                target = posixpath.normpath(posixpath.join(posixpath.dirname(file), path)) if path else file
                if target not in repo.files and target not in folders and target not in OWN:
                    broken.append({"file": file, "line": n, "target": m[1], "problem": "no such file"})
                elif anchor and target in known and anchor not in known[target]:
                    broken.append({"file": file, "line": n, "target": m[1], "problem": "no such heading"})
    return checked, broken


def registered(repo, project, commit, path):
    """The registry row that covers a cited file, or None. A directory covers what is below it."""
    for r in repo.registry["rows"]:
        if r["project"] == project and (commit is None or r["commit"] == commit) and (
                path in ("", r["path"]) or r["evidenceType"] == "directory" and path.startswith(r["path"] + "/")):
            return r
    return None


def path_mentions(repo):
    """docs/…, data/… and tools/… paths named in text that are neither ours nor a cited project's."""
    rows = repo.registry["rows"]
    exact = {r["path"] for r in rows if r["evidenceType"] != "directory"}
    pat = re.compile(r"(?<![\w/.\-@:%])((?:docs|data|tools|schemas)/[\w./-]+\.(?:json|md|py|hexpat))\b")
    checked, broken = 0, defaultdict(list)
    for file, text in repo.text("docs/", "data/", "README", "CREDITS", "CHANGELOG",
                                skip=("data/source-registry.json", "docs/source-registry.md")):
        folders = [r["path"] for r in rows if r["evidenceType"] == "directory" and r["commit"] in text]
        for n, line in enumerate(text.split("\n"), 1):
            for m in pat.finditer(line):
                checked += 1
                if not (m[1] in repo.files or m[1] in OWN or m[1] in exact
                        or any(m[1].startswith(f + "/") for f in folders)):
                    broken[file, m[1]].append(n)
    return checked, [{"file": f, "target": t, "lines": ns} for (f, t), ns in sorted(broken.items())]


def id_references(repo):
    names = set(repo.names.values())
    actors = set(at(repo.data.get("data/actor-registry.json", {}), "actors") or {})
    objects = repo.data.get("data/scene-objects.json", {})
    scenes = {s.get(k) for s in objects.get("scenes", []) for k in ("scene", "stage")}
    placed = {v["id"] for _, v in walk(objects) if isinstance(v, dict) and isinstance(v.get("id"), str)}
    quests = set(at(repo.data.get("data/event-graph.json", {}), "quests") or {})
    checked, broken, unlisted = Counter(), [], defaultdict(set)

    def test(kind, pool, value, file, path):
        checked[kind] += 1
        if value not in pool:
            broken.append({"kind": kind, "value": value, "file": file, "at": path})

    for file, path, v in dicts(repo, CLAIMS):
        for k in ("hash", "key"):
            if isinstance(v.get(k), str) and HEX32.match(v[k]) and isinstance(v.get("name"), str):
                checked["name hashes to its key"] += 1
                if hash_of(v["name"]) != hash32(v[k]):
                    broken.append({"kind": "name hashes to its key", "value": f"{v['name']} / {v[k]}",
                                   "file": file, "at": path})
        if names:
            for k in FLAG_FIELDS:
                value = v.get(k)
                if isinstance(value, str) and re.fullmatch(r"(?:not )?[A-Za-z_][\w.\-]*", value):
                    if not HEX32.match(value):
                        test("key name", names, value.removeprefix("not "), file, f"{path}.{k}")
        if actors:
            for k in ACTOR_FIELDS:
                if isinstance(v.get(k), str) and re.fullmatch(r"[A-Z]\w+", v[k]):
                    test("actor", actors, v[k], file, f"{path}.{k}")
        if len(scenes) > 1:
            for k in SCENE_FIELDS:
                if isinstance(v.get(k), str) and not HEX32.match(v[k]):
                    test("scene", scenes, v[k], file, f"{path}.{k}")
        if quests and isinstance(v.get("quest"), str):
            test("quest", quests, v["quest"], file, f"{path}.quest")
        if placed and isinstance(v.get("id"), str) and PLACEMENT.match(v["id"]):
            checked["placement id"] += 1
            if v["id"] not in placed:
                unlisted[stem(file)].add(v["id"])
    for file, doc in repo.data.items():
        if isinstance(doc, dict) and "nodes" in doc and isinstance(doc["nodes"], list):
            for i, node in enumerate(doc["nodes"]):
                if isinstance(node, str) and node.startswith("flag:") and not HEX32.match(node[5:]) and names:
                    test("key name", names, node[5:], file, f"nodes[{i}]")
    unknown = Counter()
    types = set(TYPES) | {"BoolExp", "Struct"}
    seen = set()
    for file, path, v in dicts(repo, CLAIMS):
        for k in HASH_FIELDS:
            h = v.get(k)
            if isinstance(h, str) and HEX32.match(h) and v.get("type") in types and (file, h) not in seen:
                seen.add((file, h))
                checked["key hash"] += 1
                unknown[stem(file)] += hash32(h) not in repo.names and hash32(h) not in repo.described
    return (dict(sorted(checked.items())), broken,
            {k: len(v) for k, v in sorted(unlisted.items())}, {k: n for k, n in sorted(unknown.items()) if n})


# --- 3. conflicts and old statements ----------------------------------------------------------------------

def same_default(a, b):
    """An enum default is written as its name in some files and as the name's hash in others."""
    a, b = json.loads(a), json.loads(b)
    if isinstance(a, str) and isinstance(b, (int, float)):
        a, b = b, a
    if isinstance(b, str) and isinstance(a, (int, float)):
        return b == str(a) or murmur3_32(b) == a or (HEX32.match(b) is not None and int(b, 16) == a)
    return a == b


def conflicts(repo):
    """Different values for one key, or for one placed object."""
    seen = defaultdict(lambda: defaultdict(lambda: defaultdict(set)))
    trust = defaultdict(lambda: defaultdict(set))
    objects = defaultdict(lambda: defaultdict(lambda: defaultdict(set)))
    for file, path, v in dicts(repo):
        name = stem(file)
        for k in HASH_FIELDS:
            h = v.get(k)
            if not (isinstance(h, str) and HEX32.match(h)):
                continue
            h = hash32(h)
            for field, value in (("type", v.get("type")), ("resetType", v.get("resetType", v.get("reset"))),
                                 ("saveFile", v.get("saveFile")), ("default", v.get("default"))):
                if value is None or isinstance(value, (dict, list)):
                    continue
                value = TYPE_ALIASES.get(value, value) if field == "type" else value
                value = SAVE_FILES.get(value, value) if field == "saveFile" else value
                seen[h][field][json.dumps(value)].add(name)
            if k in ("hash", "key") and isinstance(v.get("name"), str) and hash_of(v["name"]) == h:
                seen[h]["name"][json.dumps(v["name"])].add(name)
            lv = level(v.get("confidence")) or level(v.get("status"))
            if lv and name not in CLAIMS and not re.search(r"[vV]alues?(?:\[\d+\])?$", path):  # a value's hash is no key
                trust[h][lv].add(name)
        if isinstance(v.get("id"), str) and PLACEMENT.match(v["id"]):
            for field in ("actor", "room"):
                if isinstance(v.get(field), (str, int)) and not isinstance(v.get(field), bool):
                    objects[v["id"]][field][json.dumps(v[field])].add(name)
    for h, name in repo.names.items():
        seen[h]["name"][json.dumps(name)].add("key-name-recovery")
    ours, labels = [], []
    for table, what in ((seen, "key"), (objects, "placement")):
        for ident in sorted(table):
            for field, values in sorted(table[ident].items()):
                if len(values) < 2:
                    continue
                if field == "default":
                    first, *rest = sorted(values)
                    if all(same_default(first, x) for x in rest):
                        continue
                row = {what: ident, "field": field,
                       "values": [{"value": json.loads(x), "in": sorted(s)} for x, s in sorted(values.items())]}
                own = [x for x, s in values.items() if s - CLAIMS]
                (ours if len(own) > 1 else labels).append(row)
    pairs = defaultdict(list)
    for h in sorted(trust):
        if len(trust[h]) > 1:
            key = "; ".join(f"{lv}: {', '.join(sorted(trust[h][lv]))}" for lv in LEVELS if lv in trust[h])
            pairs[key].append(h)
    confidence = [{"levels": k, "count": len(v), "keys": v} for k, v in
                  sorted(pairs.items(), key=lambda kv: (-len(kv[1]), kv[0]))]
    twice = [{"key": h, "in": [stem(f) for f, d in repo.data.items() if is_key_file(f)
                               for r in d if hash32(r["hash"]) == h]}
             for h, n in sorted(repo.described.items()) if n > 1]
    return ours, labels, confidence, twice


def hall_lists(repo):
    """The two lists of Hall statues, compared by key."""
    ours = at(repo.data.get("data/achievements.json", {}), "hallOfTheFallenFoes")
    game = at(repo.data.get("data/medal-evidence.json", {}), "statues")
    if not ours or not game:
        return None
    a = defaultdict(list)
    for r in ours:
        if r.get("key"):
            a[hash32(r["key"])].append(r["statue"])
    b = {hash32(r["key"]): r["flag"] for r in game if r.get("key")}
    return {"rowsWithoutStatue": [{"key": k, "row": ", ".join(a[k])} for k in sorted(set(a) - set(b))],
            "statuesWithoutRow": [{"key": k, "flag": b[k]} for k in sorted(set(b) - set(a))],
            "rowsWithoutKey": sorted(r["statue"] for r in ours if not r.get("key"))}


def settled(lines):
    """Line numbers of sections that say themselves that later work settled them."""
    out, section = set(), []
    for n, line in [*enumerate(lines, 1), (0, "# end")]:
        if line.startswith("#"):
            if any("**Settled later" in lines[i - 1] for i in section):
                out.update(section)
            section = []
        section.append(n)
    return out


def stale(repo):
    out = []
    unless = re.compile(RETOLD)
    rules = [(r["id"], re.compile(r["pattern"]), re.compile(r.get("files", "")), r["say"], r["basis"], r["need"])
             for r in STALE]
    fixed = at(repo.data.get("data/field-reconciliation.json", {}), "proposedChanges.correctNames") or []
    for c in fixed:
        if c["from"].strip():
            rules.append(("old-key-name", re.compile(r"(?<![\w.])" + re.escape(c["from"].strip()) + r"(?![\w.])"),
                          re.compile(""), f"{c['hash']} is " + (f"named {c['to']}." if c["to"] else "unnamed.")
                          + " The old name only had the same hash.", "docs/field-reconciliation.md",
                          [c["from"].strip().lower()]))
    for file, text in repo.text("docs/", "data/", "README", "CREDITS", skip=("data/save-editor-coverage.json",)):
        low = repo.low(file)
        done = settled(repo.lines[file]) if "settled later" in low and file.endswith(".md") else ()
        for rule, pattern, files, say, basis, need in rules:
            if not any(w in low for w in need) or re.sub(r"^docs/|\.md$", "", basis) in (file[5:-3], file[5:-5]) or not files.match(file) or (basis not in repo.files and basis not in OWN):
                continue
            if file in ("docs/field-reconciliation.md", "data/field-reconciliation.json") and rule == "old-key-name":
                continue
            for n, line in enumerate(repo.lines[file], 1):
                m = pattern.search(line)
                if m and n not in done and not unless.search(line[max(0, m.start() - 120):m.end() + 120]):
                    out.append({"rule": rule, "file": file, "line": n, "text": re.sub(r"\s+", " ", m[0])[:90],
                                "correction": say, "basis": basis})
    return sorted(out, key=lambda r: (r["rule"], r["file"], r["line"]))


# --- 4. attribution --------------------------------------------------------------------------------------

def canonical(repo_name):
    return REPO_ALIASES.get(repo_name, repo_name)


def cited(repo):
    """Every pinned citation: (file, project, commit, path, host)."""
    if repo.citations is not None:
        return repo.citations
    out = set()
    skip = ("data/source-registry.json", "docs/source-registry.md")
    for file, _, v in dicts(repo):
        commit = v.get("commit") or v.get("revision")
        who = v.get("project") or v.get("repo") or v.get("repository")
        if file not in skip and isinstance(commit, str) and isinstance(who, str) and re.fullmatch("[0-9a-f]{40}", commit):
            m = re.match(r"https?://([^/]+)/([\w.-]+/[\w.-]+)", who)
            path = v.get("path") or v.get("file") or ""
            out.add((file, canonical(m[2] if m else who), commit, path if isinstance(path, str) else "",
                     m[1] if m else None))
    for file, text in repo.text("docs/", "data/", "README", "CREDITS", "CHANGELOG", "tools/", skip=skip):
        if posixpath.basename(file).startswith("test_") or file == "tools/build_coverage_audit.py":
            continue
        for m in REPO_URL.finditer(text):
            if not m[2].startswith(SELF_HANDLE + "/"):
                out.add((file, canonical(m[2]), m[3], urllib.parse.unquote((m[4] or "").strip("/")), m[1]))
    repo.citations = sorted(out, key=lambda x: tuple(str(y) for y in x))
    return repo.citations


def attribution(repo):
    reg = repo.registry
    projects, rows = reg["projects"], reg["rows"]
    outside = at(reg, "meta.exclusions.nonRemakeReasons") or {}
    credits = repo.files.get("CREDITS.md", "")
    listed = {canonical(m[2]) for m in REPO_URL.finditer(
        "\n".join(repo.files.get(f, "") for f in ("docs/external-references.md",
                                                  "docs/gamebanana-mods-survey.md")))}
    errors, gaps = [], []
    hosts = {r["project"]: r["permalink"].split("/")[2] for r in rows}
    unpinned_urls = " ".join(str(u.get("url")) for u in reg.get("unpinned", []))
    users = defaultdict(set)
    for file, project, commit, path, host in cited(repo):
        if project in projects:
            users[project].add(file)
            if host and host != hosts.get(project):
                errors.append({"check": "host", "file": file, "project": project,
                               "detail": f"links to {host}, the project is at {hosts.get(project)}"})
            if commit and not registered(repo, project, commit, ""):
                errors.append({"check": "pin", "file": file, "project": project,
                               "detail": f"commit {commit[:8]} is not in the source registry"})
            elif commit and path and not registered(repo, project, commit, path):
                errors.append({"check": "pin", "file": file, "project": project,
                               "detail": f"{path} at {commit[:8]} is not in the source registry"})
        elif project in outside or project in unpinned_urls:
            users[project].add(file)
        elif commit or project not in listed:
            errors.append({"check": "source", "file": file, "project": project,
                           "detail": "not in the source registry"})
    # credit
    credit_rows = {canonical(m[2]): line for line in credits.split("\n") if line.startswith("|")
                   for m in [REPO_URL.search(line)] if m}
    for project in sorted(set(projects) | set(outside)):
        line = credit_rows.get(project)
        if line is None:
            errors.append({"check": "credit", "file": "CREDITS.md", "project": project, "detail": "no row in CREDITS.md"})
            continue
        for commit in sorted({r["commit"] for r in rows if r["project"] == project}):
            if commit[:8] not in line:
                errors.append({"check": "credit", "file": "CREDITS.md", "project": project,
                               "detail": f"commit {commit[:8]} is missing in its row"})
        if project in projects:
            licence = projects[project]["license"]
            if (licence or "no licence") not in line:
                errors.append({"check": "credit", "file": "CREDITS.md", "project": project,
                               "detail": f"licence differs from the registry ({licence or 'none declared'})"})
    for u in reg.get("unpinned", []):
        if not any(a in credits for a in u["aliases"]):
            errors.append({"check": "credit", "file": "CREDITS.md", "project": u["name"], "detail": "no row in CREDITS.md"})
        if not u.get("revision"): gaps.append({"check": "no pinned revision", "project": u["name"], "detail": u["reason"], "file": ", ".join(
            f for f, t in repo.text("docs/", "data/", skip=("data/source-registry.json", "docs/source-registry.md"))
            if any(a in t for a in u["aliases"]))[:400]})
    # citation numbers
    numbers = {r["citation"] for r in rows}
    for file, text in repo.text("docs/", skip=("docs/source-registry.md",)):
        own_list = set(re.findall(r"^\[(\d+)\] ", text, re.M))
        for m in re.finditer(r"(?<!\w)\[(\d{2,4}(?:, ?\d{2,4})*)\](?![(\[:])|\bcitations? (\d{2,4}(?:(?:,| and) \d{2,4})*)", text):
            for num in re.findall(r"\d+", m[1] or m[2]):
                around = text[max(0, m.start() - 90):m.start()]
                if num not in own_list and int(num) not in numbers and (m[2] or re.search(r"\.(?:json|toml|py|md|h|c|cpp)`?,? ?$", around)):
                    errors.append({"check": "citation", "file": file, "project": None,
                                   "detail": f"citation {num} is not in the source registry"})
    errors += mirrors(repo)
    gaps += relabelled(repo) + loose_mentions(repo)
    pages = {p: sorted(f for f, _ in repo.text("docs/", "data/", skip=(
        "data/source-registry.json", "docs/source-registry.md")) if names_project(repo, p, f, alone=True)
        or f in users[p]) for p in projects}
    return errors, gaps, pages


def mirrors(repo):
    """A file that cites a copy must name the original too."""
    rows = {r["citation"]: r for r in repo.registry["rows"]}
    out = []
    for r in rows.values():
        origin = rows.get(r["sharedOrigin"])
        if not origin:
            continue
        for file in sorted({f for f, p, c, path, _ in cited(repo) if p == r["project"] and path == r["path"]}):
            if not names_project(repo, origin["project"], file):
                out.append({"check": "mirror", "file": file, "project": origin["project"],
                            "detail": f"cites the copy in {r['project']} ({r['path']}) without naming the original"})
    return out


def name_pattern(repo, project):
    return CITED_AS.get(project) or re.escape(project.split("/")[1])


def group(file):
    """A page and its data file belong together."""
    base = re.sub(r"^(?:docs|data)/|\.(?:md|json)$", "", file)
    return f"docs/{base}.md", f"data/{base}.json"


def group_text(repo, file):
    return "\n".join(repo.files.get(f, "") for f in group(file))


def names_project(repo, project, file, alone=False):
    """Is the project named in this page or its data file (or, alone, in this file only)?"""
    owner, name = project.lower().split("/")
    words = (owner, name, name.replace("-", " "), "oot_catalog", "easy-fishing")
    return any(any(w in repo.low(f) for w in words) and re.search(name_pattern(repo, project), repo.files[f])
               for f in ([file] if alone else group(file)) if f in repo.files)


def relabelled(repo):
    """Community findings that now stand in our tables without their finder."""
    out = []
    fields = repo.data.get("data/field-reconciliation.json", {})
    holds = {}
    for c in fields.get("candidates", []):
        for label in c.get("labels", []):
            if label.get("verdict") == "holds":
                holds[hash32(c["hash"]), label["name"]] = [LABEL_SOURCES.get(x, x) for x in label["from"]]
    for file, doc in repo.data.items():
        missing = defaultdict(list)
        if stem(file).startswith("key-name-recovery"):
            for lead in doc.get("leads", []):
                for project in holds.get((hash32(lead[0]), lead[1]), []):
                    if not names_project(repo, project, file):
                        missing[project].append(hash32(lead[0]))
        for project, keys in sorted(missing.items()):
            out.append({"check": "finder not named", "file": file, "project": project,
                        "detail": f"key names found by this project: {len(keys)}. {', '.join(sorted(keys))}"})
    for file, path, v in dicts(repo):
        if v.get("origin") == "own" and file != "data/source-registry.json":
            said = json.dumps(v)
            for project in sorted(repo.registry["projects"]):
                if re.search(name_pattern(repo, project), said):
                    out.append({"check": "finder not named", "file": file, "project": project,
                                "detail": f"{path} says origin own but cites this project"})
    return out


def loose_mentions(repo):
    """Projects named in a page or data file that gives no revision for them."""
    out = []
    pins = defaultdict(set)
    numbers = defaultdict(set)
    for r in repo.registry["rows"]:
        pins[r["project"]].add(r["commit"][:7])
        numbers[r["project"]].add(r["citation"])
    skip = {"source-registry", "external-references", "open-questions"}
    bases = sorted({re.sub(r"^(?:docs|data)/|\.(?:md|json)$", "", f) for f in repo.files
                    if f.startswith(("docs/", "data/")) and f.endswith((".md", ".json"))} - skip)
    for base in bases:
        text = group_text(repo, base)
        for project in sorted(repo.registry["projects"]):
            if names_project(repo, project, f"data/{base}.json") and not any(p in text for p in pins[project]) \
                    and not any(re.search(rf"\[{n}\]|\bcitations? (?:\d+ and )?{n}\b|, {n}\]", text) for n in numbers[project]):
                out.append({"check": "named without a revision", "file": base, "project": project,
                            "detail": "the project is named, but neither a commit nor a citation number"})
    for file, text in repo.text("docs/", "data/"):
        named = not UNNAMED_PACK.search(text) or any(
            names_project(repo, p, file) for p in repo.registry["projects"])
        if named and not ANONYMOUS.search(text):
            continue
        for n, line in enumerate(repo.lines[file], 1):
            m = ANONYMOUS.search(line) or (None if named else UNNAMED_PACK.search(line))
            if m:
                out.append({"check": "source not named", "file": f"{file}:{n}", "project": None, "detail": m[0]})
    return out


# --- 5. privacy ------------------------------------------------------------------------------------------

def privacy(repo, terms=()):
    out = []
    checks = PRIVACY + [("private word", re.compile(r"(?i)\b" + re.escape(t) + r"\b")) for t in terms]
    for file, text in repo.files.items():
        for kind, pattern in checks:
            for m in pattern.finditer(text):
                out.append({"kind": kind, "file": file, "line": text.count("\n", 0, m.start()) + 1})
    return out


# --- report ----------------------------------------------------------------------------------------------

def rebuild_tools(repo):
    out = {}
    for project in sorted(repo.registry["projects"]):
        out[project] = [posixpath.basename(f) for f, t in repo.text("tools/")
                        if not posixpath.basename(f).startswith("test_") and f.endswith(".py")
                        and "source_registry" not in f and "coverage_audit" not in f
                        and (project in t or project.replace("/", "__") in t)]
    return out


def audit(repo):
    rows, unregistered = totals(repo)
    links, broken_links = doc_links(repo)
    paths, broken_paths = path_mentions(repo)
    checked, broken_ids, unlisted, unknown = id_references(repo)
    ours, labels, confidence, twice = conflicts(repo)
    errors, gaps, users = attribution(repo)
    label_rows = Counter(r["field"] for r in labels)
    tools = rebuild_tools(repo)
    reg = repo.registry
    return {
        "generatedBy": "tools/build_coverage_audit.py",
        "build": "1.1.1",
        "gameData": gamedata(repo),
        "datasets": rows,
        "unregistered": unregistered,
        "references": {
            "checked": {"links between pages": links, "file paths in text": paths, **checked},
            "brokenLinks": broken_links, "deadPaths": broken_paths, "brokenIds": broken_ids,
            "placementIdsNotPublished": unlisted, "keyHashesNotListed": unknown,
        },
        "conflicts": {"values": ours, "confidence": confidence, "describedTwice": twice,
                      "hallOfTheFallenFoes": hall_lists(repo),
                      "communityLabels": {"count": len(labels), "byField": dict(sorted(label_rows.items())),
                                          "rows": labels}},
        "staleStatements": stale(repo),
        "attribution": {
            "projects": [{"project": p, "license": v["license"],
                          "commits": sorted({r["commit"] for r in reg["rows"] if r["project"] == p}),
                          "files": sum(r["project"] == p for r in reg["rows"]),
                          "usedIn": users[p],
                          "tools": tools[p]} for p, v in sorted(reg["projects"].items())],
            "errors": errors, "openGaps": gaps},
        "privacy": privacy(repo),
        "notMeasured": NOT_MEASURED,
    }


MISSING = {"key name": "no named key has this name", "actor": "not in actor-registry", "scene": "not in scene-objects",
           "quest": "not in event-graph", "name hashes to its key": "the name does not hash to the key"}


def num(n):
    return "–" if n is None else f"{n:,}"


def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head),
            *("| " + " | ".join(str(c).replace("|", "\\|") for c in r) + " |" for r in rows), ""]


def render(a):
    g, ref, con, att = a["gameData"], a["references"], a["conflicts"], a["attribution"]
    k32, k64 = g["keys32"], g["keys64"]
    marks = Counter()
    evidence = Counter()
    for d in a["datasets"]:
        marks.update(d["marks"])
        evidence.update(d["confirmedEvidence"])
    broken = len(ref["brokenLinks"]) + len(ref["deadPaths"]) + len(ref["brokenIds"])
    out = ["# Coverage audit: totals, conflicts, old statements and credits", "",
           "Generated by `python tools/build_coverage_audit.py` from this repository alone; do not edit by hand. "
           f"[Machine-readable]({'../' + OUT_JSON}), with every row that is shortened here.", "",
           f"**{len(a['datasets'])} data files. {broken} dead references, {len(con['values'])} keys or objects with "
           f"different values in our own files, {sum(c['count'] for c in con['confidence'])} keys with different "
           f"confidence, {len(a['staleStatements'])} old statements to correct, {len(att['errors'])} credit errors, "
           f"{len(att['openGaps'])} open credit gaps, {len(a['privacy'])} privacy hits.**", "",
           "This page checks the files against each other. It does not check them against the game.", "",
           "## Saved keys", ""]
    pct = lambda n, t: f"{num(n)} ({n / t:.1%})" if n is not None and t else num(n)
    out += table(["", "32-bit keys", "64-bit keys"], [
        ["In the game's list", num(k32["total"]), num(k64["total"])],
        ["Name known", pct(k32["named"], k32["total"]), "have no names"],
        ["Tied to a placed object", "not counted here", pct(k64["linkedToPlacement"], k64["total"])],
        ["Meaning described", pct(k32["described"], k32["total"]), pct(k64["described"], k64["total"])],
        *[[f"– of these {lv}", num(k32["describedByConfidence"][lv]), num(k64["describedByConfidence"][lv])]
          for lv in LEVELS]])
    out += [f"The confidence rows count table rows; keys with two rows: {k32['rows'] - k32['described']}. A known name is "
            "not a known meaning. The two key counts are never added to objects, actors or events below: one object "
            "can have two keys, one or none.", "",
            "## Data files", "",
            "One line per file. Units differ, so there is no grand total. The three confidence columns count marks on "
            "single statements inside the file; \"whole file\" means one level is given for everything else. Basis is "
            "where the content comes from: `files` = our reading of the game's files or program, `saves` and `live` = "
            "seen in saves or in a running game, `community` = other projects.", ""]
    out += table(["File", "Records", "Unit", "Build", "Basis", "Whole file", "Confirmed", "Likely", "Guess"],
                 [[d["dataset"], num(d["records"]), d["unit"], d["build"] or "not stated", d["basis"],
                   d["wholeFile"] or "", *(num(d["marks"][lv]) if d["marks"][lv] else "" for lv in LEVELS)]
                  for d in a["datasets"]])
    if a["unregistered"]:
        out += ["**Not registered in the tool yet** (counted by a general rule): " + ", ".join(a["unregistered"]), ""]
    other = [d for d in a["datasets"] if d["confirmedEvidence"]["other"] or d["confirmedEvidence"]["none"]]
    out += [f"**What \"confirmed\" rests on.** The [README](../README.md#confidence-levels) keeps it for things seen in "
            f"game or in a save. Of {marks['confirmed']} marks, {evidence['observed']} mention a save, a live reading or "
            f"play in their evidence, {evidence['other']} give other evidence (mostly a direct reading of a game file) "
            f"and {evidence['none']} give none beside the mark. This is a word search, so read the row before changing "
            "it. Most without: " + ", ".join(
                f"{d['dataset']} {d['confirmedEvidence']['other'] + d['confirmedEvidence']['none']}" for d in
                sorted(other, key=lambda d: (-d["confirmedEvidence"]["other"] - d["confirmedEvidence"]["none"],
                                             d["dataset"]))[:8]) + ".", "",
            "## References", ""]
    out += table(["Checked", "Number"], [[k, num(v)] for k, v in ref["checked"].items()])
    if broken:
        out += table(["Where", "Points to", "Problem"],
                     [[f"{b['file']}:{b['line']}", f"`{b['target']}`", b["problem"]] for b in ref["brokenLinks"]]
                     + [[f"{b['file']}:{', '.join(map(str, b['lines'][:12]))}", f"`{b['target']}`",
                         "not in this repository and not a cited file"] for b in ref["deadPaths"]]
                     + [[f"{b['file']} {b['at']}", f"`{b['value']}`", MISSING[b["kind"]]] for b in ref["brokenIds"]])
    out += ["Not errors, but not testable here:", "",
            "- Placement ids outside the published object list: " + (", ".join(
                f"{k} {n}" for k, n in ref["placementIdsNotPublished"].items()) or "none") + ". The list leaves out "
            "plain scenery and volumes, so this is expected.",
            "- Key hashes without a name or description: " + (", ".join(
                f"{k} {n}" for k, n in ref["keyHashesNotListed"].items()) or "none") + ".", "",
            "## Conflicts between our files", ""]
    if con["values"]:
        out += table(["Key or object", "Field", "Values"],
                     [[r.get("key") or r.get("placement"), r["field"], "; ".join(
                         f"`{v['value']}` in {', '.join(v['in'])}" for v in r["values"])] for r in con["values"]])
    else:
        out += ["No key has two types, names, reset values, save files or defaults, and no placed object has two "
                "actors or rooms.", ""]
    if con["confidence"]:
        out += ["Same key, different confidence. The levels can be about different statements (that the key exists, "
                "or what it does), so each group needs a look:", ""]
        out += table(["Keys", "Levels", "Examples"], [[c["count"], c["levels"], ", ".join(c["keys"][:3])]
                                                      for c in con["confidence"]])
    if con["describedTwice"]:
        out += ["Described twice in `data/keys`: " + "; ".join(
            f"{t['key']} ({', '.join(t['in'])})" for t in con["describedTwice"]) + ".", ""]
    hall = con["hallOfTheFallenFoes"]
    if hall and any(hall.values()):
        out += ["Hall of the Fallen Foes, [achievements](achievements.md) against the game's own statue list in "
                "[medal-evidence](medal-evidence.md):", "",
                "- Rows whose key opens no statue: " + (", ".join(
                    f"{r['row']} ({r['key']})" for r in hall["rowsWithoutStatue"]) or "none"),
                "- Statues without a row: " + (", ".join(
                    f"`{r['flag']}` ({r['key']})" for r in hall["statuesWithoutRow"]) or "none"),
                "- Rows without a key: " + (", ".join(hall["rowsWithoutKey"]) or "none"), ""]
    lab = con["communityLabels"]
    out += [f"**Community labels that differ from ours: {lab['count']}** ("
            + ", ".join(f"{k} {n}" for k, n in lab["byField"].items()) + "). They are kept as claims, see "
            "`conflicts.communityLabels` in the data file.", "",
            "## Old statements to correct", ""]
    if a["staleStatements"]:
        out += ["Later work disproved or answered these. Places are file and line; lines that quote the old statement "
                "as an error are left out.", ""]
        by_rule = defaultdict(list)
        for s in a["staleStatements"]:
            by_rule[s["rule"], s["correction"], s["basis"]].append(f"{s['file']}:{s['line']}")
        out += table(["Statement", "Where", "Correction", "Source"],
                     [[rule, ", ".join(where), say, f"[{Path(basis).stem}]({posixpath.relpath(basis, 'docs')})"]
                      for (rule, say, basis), where in by_rule.items()])
    else:
        out += ["None found.", ""]
    out += [f"{len(STALE) + 1} statements are searched for. A statement that nobody added to the list is not found.", "",
            "## Credits", "",
            "Every project is in the [source registry](source-registry.md) and in [CREDITS](../CREDITS.md). "
            "\"Named in\" counts the pages and data files that name the project.", ""]
    out += table(["Project", "Licence", "Revisions", "Cited files", "Named in"],
                 [[p["project"], p["license"] or "none declared", ", ".join(c[:8] for c in p["commits"]), p["files"],
                   len(p["usedIn"])] for p in att["projects"]])
    if att["errors"]:
        out += ["Errors (these stop `--check`):", ""]
        out += table(["Check", "File", "Project", "Problem"],
                     [[e["check"], e["file"], e["project"] or "", e["detail"]] for e in att["errors"]])
    if att["openGaps"]:
        groups = defaultdict(list)
        for e in att["openGaps"]:
            groups[e["check"]].append(e)
        out += ["Open gaps (these stop `--strict`):", ""]
        out += table(["Gap", "Project", "File", "Detail"],
                     [[c, e["project"] or "", e["file"].replace("data/keys/", "keys/"), e["detail"]]
                      for c, es in groups.items() if c != "named without a revision" for e in es])
        loose = defaultdict(list)
        for e in groups.get("named without a revision", []):
            loose[e["project"]].append(e["file"])
        if loose:
            out += ["Projects named in a page or data file that gives no revision for them there:", ""]
            out += table(["Project", "Pages"], [[p, ", ".join(f)] for p, f in sorted(loose.items())])
    out += ["## Privacy", "",
            "Searched every text file for user folders, drive paths, task ids and mail addresses: "
            + (f"{len(a['privacy'])} hits." if a["privacy"] else "nothing found.")
            + " Names cannot be listed here without publishing them; use `--private-terms FILE` with a file that stays "
            "outside the repository.", ""]
    if a["privacy"]:
        out += table(["Kind", "Where"], [[p["kind"], f"{p['file']}:{p['line']}"] for p in a["privacy"]])
    out += ["## Not measured", "", *(f"- {x}" for x in a["notMeasured"]), "",
            "## Updating a source", "",
            "Nothing updates by itself. A newer revision is read by a person, and the old pin stays valid for pages "
            "built from it.", "",
            "1. Ask for the newest commit: `git ls-remote https://github.com/<owner>/<repo> HEAD`. Longshot is at "
            "`https://git.magicbean.dev/MagicBeanDev/Longshot`.",
            "2. If it differs from the pin, clone the project outside this repository and list what changed in the cited "
            "files: `git log --oneline PIN..HEAD -- PATH`, then `git diff PIN HEAD -- PATH`. No change in those paths "
            "means nothing to do.",
            "3. Check licence and notice files the same way. Terms can change between revisions (ootrr and zootr-nx "
            "both moved from MIT to GPL).",
            "4. Put the new files in a folder `<owner>__<repo>/<path>` and run the tools of that project from the table below "
            "with `--community` or `--sources` on it. Change the pinned commit inside the tool first. Compare the new "
            "data file with the old one; keep both claims where they differ.",
            "5. Add the new files to `SUPPLEMENT` in `tools/build_source_registry.py` and run it with `--refresh`, then "
            "`tools/render_source_registry.py`. Keep the old rows while a page still cites them. Update the row in "
            "CREDITS.md.",
            "6. Run `tools/build_coverage_audit.py`, `tools/validate.py`, `tools/check_source_registry.py` and the tests. "
            "Read the difference in this page before committing.", ""]
    out += table(["Project", "Tools to run again"], [[p["project"], ", ".join(f"`{t}`" for t in p["tools"])
                                                      or "none; compared by hand"] for p in att["projects"]])
    out += ["## Running the audit", "",
            "```", "python tools/build_coverage_audit.py            # write this page and the data file",
            "python tools/build_coverage_audit.py --check    # fail if they are out of date or credits are wrong",
            "```", "",
            "Run it last, after every other change to `data/` or `docs/`: line numbers are part of the report. A new "
            "data file is counted without any change to the tool and listed as not registered until it gets a row in "
            "`DATASETS`. When later work disproves a statement, add the old wording to `STALE`.", ""]
    return "\n".join(out)


def dump(a):
    """One line per row, so that changes are easy to read."""
    def rows(v, pad):
        inner = ",\n".join(f"{pad} {json.dumps(x, ensure_ascii=False)}" for x in v)
        return "[\n" + inner + f"\n{pad}]" if v else "[]"

    def block(v, pad):
        if isinstance(v, list):
            return rows(v, pad)
        if isinstance(v, dict) and any(isinstance(x, (dict, list)) for x in v.values()):
            return "{\n" + ",\n".join(f"{pad} {json.dumps(k)}: {block(x, pad + ' ')}" for k, x in v.items()) + f"\n{pad}}}"
        return json.dumps(v, ensure_ascii=False)
    return block(a, "") + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--check", action="store_true", help="compare with the committed report, write nothing")
    ap.add_argument("--strict", action="store_true", help="fail while credit gaps are open")
    ap.add_argument("--private-terms", type=Path, help="local file with words that must not appear, one per line")
    args = ap.parse_args(argv)
    repo = Repo.load(args.root)
    a = audit(repo)
    outputs = {OUT_JSON: dump(a), OUT_DOC: render(a)}
    failed = []
    if args.check:
        for path, text in outputs.items():
            file = args.root / path
            if not file.exists() or file.read_text(encoding="utf-8").replace("\r\n", "\n") != text:
                failed.append(f"{path} is out of date: run python tools/build_coverage_audit.py")
    else:
        for path, text in outputs.items():
            (args.root / path).parent.mkdir(exist_ok=True)
            (args.root / path).write_text(text, encoding="utf-8", newline="\n")
    att = a["attribution"]
    failed += [f"{e['check']}: {e['file']}: {e['project']}: {e['detail']}" for e in att["errors"]]
    failed += [f"privacy: {p['file']}:{p['line']}: {p['kind']}" for p in a["privacy"]]
    if args.strict:
        failed += [f"{e['check']}: {e['file']}: {e['project']}: {e['detail']}" for e in att["openGaps"]]
    if args.private_terms:
        terms = [t.strip() for t in args.private_terms.read_text(encoding="utf-8").splitlines() if t.strip()]
        failed += [f"private word: {p['file']}:{p['line']}" for p in privacy(repo, terms) if p["kind"] == "private word"]
    ref = a["references"]
    print(f"{len(a['datasets'])} data files, {len(a['unregistered'])} not registered; dead references "
          f"{len(ref['brokenLinks'])}+{len(ref['deadPaths'])}+{len(ref['brokenIds'])}; conflicts "
          f"{len(a['conflicts']['values'])}; old statements {len(a['staleStatements'])}; credit errors "
          f"{len(att['errors'])}, gaps {len(att['openGaps'])}; privacy {len(a['privacy'])}")
    for line in failed:
        print("FAIL " + line)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
