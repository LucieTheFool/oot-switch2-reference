#!/usr/bin/env python3
"""Tests for build_verification_delta.py and check_saves.py. Synthetic saves only."""
import copy
import json
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_verification_delta as build  # noqa: E402
import check_saves  # noqa: E402

DATA = json.loads((ROOT / build.DATA).read_text(encoding="utf8"))
BOOL, INT, UINT64, BOOL64 = 0, 2, 24, 32


def save_bytes(bools=(), ints=(), clock=None, flags=(), kind=check_saves.GAME_KIND):
    """A tiny container in the layout save_diff.parse reads."""
    rows = [(0, BOOL)] + list(bools) + [(0, INT)] + list(ints)
    wide = [] if clock is None else [clock]
    start = 0x28 + 8 * (len(rows) + (2 if wide else 0) + 2)
    if wide:
        rows += [(0, UINT64), (check_saves.CLOCK, start)]
    rows += [(0, BOOL64), (kind, start + 8 * len(wide))]
    head = struct.pack("<III", 0x01020304, 1, start).ljust(0x28, b"\0")
    return head + b"".join(struct.pack("<II", *r) for r in rows) + struct.pack(f"<{len(wide) + len(flags) + 1}Q", *wide, *flags, 0)


def put(path, data, mtime):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    os.utime(path, (mtime, mtime))


class Plan(unittest.TestCase):
    def test_published_plan_is_sound_and_current(self):
        self.assertEqual(build.problems(DATA), [])
        self.assertEqual((ROOT / build.DOC).read_text(encoding="utf8"), build.render_doc(DATA))
        text = (ROOT / build.TEMPLATE).read_text(encoding="utf8")
        self.assertEqual(text, build.render_template(json.loads(text), DATA))

    def test_every_problem_is_noticed(self):
        def broken(change):
            data = copy.deepcopy(DATA)
            change(data)
            return " / ".join(build.problems(data))

        self.assertIn("more than 45", broken(lambda d: d["checks"][0].update(minutes=20)))
        self.assertIn("used twice", broken(lambda d: d["checks"].append(d["checks"][0])))
        self.assertIn("same question", broken(lambda d: d["checks"][1].update(question=d["checks"][0]["question"].upper())))
        self.assertIn("exactly one sitting", broken(lambda d: d["sittings"][1]["checks"].append("V01")))
        self.assertIn("five checks", broken(lambda d: d["sittings"][0]["checks"].pop()))
        self.assertIn("changes the game", broken(lambda d: d["checks"][0].update(changesGame=True)))
        self.assertIn("different kinds of save", broken(lambda d: d["checks"][0].update(save="new-game")))
        self.assertIn("ifWrong is empty", broken(lambda d: d["checks"][0].update(ifWrong=[])))
        self.assertIn("confirms nothing", broken(lambda d: d["checks"][0].update(confidence="confirmed")))
        self.assertIn("no check V99", broken(lambda d: d["questions"][0].update(checks=["V99"])))
        self.assertIn("no file data/none.json", broken(lambda d: d["checks"][0].update(settles=["data/none.json: x"])))

    def test_wrong_name_for_a_key(self):
        data = copy.deepcopy(DATA)
        watch = next(w for c in data["checks"] for w in c["watch"] if w["name"])
        watch["name"] += "x"
        self.assertIn(watch["key"], " ".join(build.problems(data)))

    def test_template_starts_empty(self):
        for row in build.template_checks(DATA):
            self.assertEqual((row["status"], row["verdict"], row["seen"], row["values"]), ("pending", None, None, None))

    def test_open_questions_name_real_checks(self):
        ids = {c["id"] for c in DATA["checks"]}
        for q in json.loads((ROOT / "data/open-questions.json").read_text(encoding="utf8"))["questions"]:
            self.assertLessEqual(set(q["checks"]), ids, q["id"])
            self.assertTrue(q["status"] == "open" or (q["answer"] and q["answeredBy"]), q["id"])
            for doc in q["answeredBy"]:
                self.assertTrue((ROOT / doc).is_file(), doc)


class Saves(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def test_newest_save_wins_without_backups(self):
        profile = self.dir / "profile"
        put(profile / "save/abc/slot_00/progress.sav", save_bytes(), 1000)
        put(profile / "save-tx/ready-2/slot_00/progress.sav", save_bytes(), 2000)
        put(profile / "save-tx/work/slot_00/progress.sav", save_bytes(), 9000)
        put(profile / "save-backup/x/slot_00/progress.sav", save_bytes(), 9000)
        put(profile / "save/abc/slot_00-old/progress.sav", save_bytes(), 9000)
        path, target, age = check_saves.take(profile, self.dir / "session", "v01-a", now=2300)
        self.assertIn("ready-2", str(path))
        self.assertEqual(target.read_bytes(), path.read_bytes())
        self.assertEqual(age, 5)
        with self.assertRaises(check_saves.CheckError):
            check_saves.take(profile, self.dir / "session", "v01-a")

    def test_refuses_bad_input(self):
        put(self.dir / "s/slot_00/progress.sav", save_bytes(kind=1), 1)
        for args in ((self.dir / "none", self.dir / "o", "a"), (self.dir / "s", self.dir / "o", "a"),
                     (self.dir / "s", self.dir / "o", "../a"), (self.dir / "s", ROOT / "session", "a")):
            with self.assertRaises(check_saves.CheckError):
                check_saves.take(*args)
        self.assertFalse((self.dir / "o").exists())

    def test_show_marks_changes_and_missing_values(self):
        check = {"watch": [
            {"key": "0x00000011", "type": "Bool", "label": "chest"}, {"key": "0x00000022", "type": "Int", "label": "count"},
            {"key": "77", "type": "Bool64", "label": "id"}, {"key": "0xEF10B80F", "type": "UInt64", "label": "clock"},
            {"key": "0x00000099", "type": "Int", "label": "absent"}]}
        a = check_saves.parse(save_bytes([(0x11, 0)], [(0x22, 0xFFFFFFFF)], clock=3 << 32 | 21600))
        b = check_saves.parse(save_bytes([(0x11, 1)], [(0x22, 0xFFFFFFFF)], clock=3 << 32 | 21600, flags=[77]))
        self.assertEqual(check_saves.show(check, [a, b]), [
            ("chest", ["no", "yes"], True), ("count", ["-1", "-1"], False), ("id", ["no", "yes"], True),
            ("clock", ["06:00:00 moon 3"] * 2, False), ("absent", ["missing", "missing"], False)])

    def test_hall_count(self):
        medal = {"statues": [
            {"flag": "HaveDefeatedEnemy_Enemy_A", "key": "0x000000A1", "plate": True},
            {"flag": "HaveDefeatedEnemy_Enemy_B", "key": "0x000000B1", "plate": True},
            {"flag": "HaveDefeatedEnemy_Enemy_Twin", "key": "0x000000C1", "plate": False},
            {"flag": "HaveDefeatedEnemy_Enemy_Stalfos_ShadowTemple", "key": None, "plate": True}]}
        save = check_saves.parse(save_bytes([(check_saves.SHADOW_STALFOS[0], 1)], [(0xA1, 2), (0xB1, 0), (check_saves.UNOPENED, 1)]))
        self.assertEqual(check_saves.hall(save, medal), (1, ["B"]))


if __name__ == "__main__":
    unittest.main()
