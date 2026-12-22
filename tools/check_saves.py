#!/usr/bin/env python3
"""Copy the newest save before and after a check, and show the values that matter.

Used with docs/verification-delta.md. It reads saves and writes copies into a
session folder outside the repository. It never writes to a save and never
touches a running game. Standard library only.

  python tools/check_saves.py take NAME          copy the newest save as NAME
  python tools/check_saves.py show V01 NAME...   that check's values, side by side
  python tools/check_saves.py hall NAME          closed statues: game's count and ours

Folders come from --from and --to, or from CHECK_FROM and CHECK_TO.
"""
import argparse
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from save_diff import SaveError, parse  # noqa: E402

GAME_KIND = 0xA3DB7114
UNOPENED = 0x45A18F7E
SHADOW_STALFOS = (0xE3A931BD, 0xC102B496)  # DreamWorld_DefeatStalfos, Stalfos counter
CLOCK = 0xEF10B80F


class CheckError(Exception):
    pass


def find_save(source):
    """Newest slot_NN/progress.sav below source, without backups and running copies."""
    source = Path(source)
    if source.is_file():
        return source
    if not source.is_dir():
        raise CheckError(f"not found: {source}")
    if (source / "progress.sav").is_file():
        return source / "progress.sav"
    found = []
    for path in source.rglob("progress.sav"):
        parts = path.relative_to(source).parts
        if not re.fullmatch(r"slot_\d\d", path.parent.name):
            continue
        if "save-backup" in parts or ("save-tx" in parts and "work" in parts):
            continue
        # A finished but not yet moved commit wins a tie with the older place.
        found.append((path.stat().st_mtime, "save-tx" in parts, str(path), path))
    if not found:
        raise CheckError(f"no slot_NN/progress.sav below {source}")
    return max(found)[3]


def load(path):
    try:
        save = parse(Path(path).read_bytes())
    except (OSError, SaveError) as error:
        raise CheckError(f"{path}: {error}") from error
    if save["kind"] != GAME_KIND:
        raise CheckError(f"{path}: not a progress.sav")
    return save


def session_file(folder, name):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
        raise CheckError("a name may hold letters, digits, - and _ only")
    return Path(folder) / f"{name}.sav"


def take(source, folder, name, now=None):
    folder = Path(folder).resolve()
    if folder == ROOT or ROOT in folder.parents:
        raise CheckError("the session folder must be outside the repository")
    target = session_file(folder, name)
    if target.exists():
        raise CheckError(f"{target.name} exists already; choose another name")
    path = find_save(source)
    load(path)
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, target)
    age = ((time.time() if now is None else now) - path.stat().st_mtime) / 60
    return path, target, age


def clock_text(value):
    seconds, moon = value & 0xFFFFFFFF, value >> 32
    return f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d} moon {moon}"


def value_of(save, watch):
    if watch["type"] == "Bool64":
        return "yes" if int(watch["key"]) in save["bool64"] else "no"
    key = int(watch["key"], 16)
    if key not in save["entries"]:
        return "missing"
    kind, value = save["entries"][key]
    if kind != watch["type"]:
        return f"type {kind}?"
    if kind == "Bool":
        return "yes" if value else "no"
    return clock_text(value) if key == CLOCK else str(value)


def show(check, saves):
    """Rows of (label, [value per save], changed)."""
    rows = []
    for watch in check["watch"]:
        values = [value_of(save, watch) for save in saves]
        rows.append((watch["label"], values, len(set(values)) > 1))
    return rows


def hall(save, medal):
    """(game's count, our list of closed statues) by the rules in medal-evidence."""
    def positive(key):
        value = save["entries"].get(key, (None, 0))[1]
        return bool(value) and value > 0

    closed = []
    for statue in medal["statues"]:
        if not statue["plate"]:
            continue  # shares its name plate with another flag
        if statue["key"] is None:
            is_open = any(positive(key) for key in SHADOW_STALFOS)
        else:
            is_open = positive(int(statue["key"], 16))
        if not is_open:
            closed.append(statue["flag"].removeprefix("HaveDefeatedEnemy_Enemy_"))
    return save["entries"].get(UNOPENED, (None, None))[1], sorted(closed)


def read_json(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf8"))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Copy and compare saves for docs/verification-delta.md.")
    parser.add_argument("--from", dest="source", default=os.environ.get("CHECK_FROM"), help="save folder of the port")
    parser.add_argument("--to", dest="folder", default=os.environ.get("CHECK_TO"), help="session folder")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("take").add_argument("name")
    part = sub.add_parser("show")
    part.add_argument("check")
    part.add_argument("names", nargs="+")
    sub.add_parser("hall").add_argument("name")
    args = parser.parse_args(argv)
    try:
        if not args.folder:
            raise CheckError("set CHECK_TO or pass --to")
        if args.command == "take":
            if not args.source:
                raise CheckError("set CHECK_FROM or pass --from")
            path, target, age = take(args.source, args.folder, args.name)
            print(f"copied {path}\n    to {target}")
            if age > 3:
                print(f"NOTE: that save is {age:.0f} minutes old. Did the game save just now?")
        elif args.command == "show":
            wanted = args.check.upper()
            check = next((c for c in read_json("verification-delta.json")["checks"] if c["id"] == wanted), None)
            if check is None:
                raise CheckError(f"no check {wanted}")
            if not check["watch"]:
                raise CheckError(f"{wanted} has no saved values to show")
            rows = show(check, [load(session_file(args.folder, name)) for name in args.names])
            width = max(len(row[0]) for row in rows)
            print(" " * (width + 4) + "  ".join(f"{name:>22}" for name in args.names))
            for label, values, changed in rows:
                print(f"{'*' if changed else ' '} {label:<{width}}  " + "  ".join(f"{v:>22}" for v in values))
        else:
            count, closed = hall(load(session_file(args.folder, args.name)), read_json("medal-evidence.json"))
            print(f"game's count: {count}   ours: {len(closed)}")
            print("closed by our rules: " + (", ".join(closed) or "none"))
    except CheckError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
