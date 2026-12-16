"""Tests for gamedatalist_gap on a synthetic table (no game data)."""
import tempfile
import unittest
from pathlib import Path

import gamedatalist_gap as g

HEAD = "hash\tname\ttype\tdefault\treset\tsaveFile\tnameSource\n"


class GapTests(unittest.TestCase):
    def table(self, body):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        p = Path(d.name) / "t.tsv"
        p.write_text(HEAD + body, encoding="utf-8")
        return g.load_tsv(p)

    def test_gap_and_diffs(self):
        ours = {1: {"type": "Bool", "default": False, "resetType": 8, "saveFile": 0},
                2: {"type": "Int", "default": 0, "resetType": 8, "saveFile": 0},
                9: {"type": "Int", "default": 0, "resetType": 8, "saveFile": None}}
        rows = self.table("0x00000001\t\tBool\tfalse\t8\t0\t\n"
                          "0x00000002\t\tInt\t5\t8\t0\t\n"
                          "0x00000003\tFoo\tInt\t0\t8\t0\tmurmur-candidate\n"
                          "0x0000000100000000\t\tBool64bitKey\t\t24\t0\t\n")
        r = g.gap(rows, ours, {0x100000000})
        self.assertEqual(r["fileKeys32"], 3)
        self.assertEqual(r["fileKeys64"], 1)
        self.assertEqual(r["oursNotInFile"], ["0x00000009"])
        self.assertEqual(r["gap32"], 1)
        self.assertEqual(r["gap32WithName"], 1)
        self.assertEqual(r["gap32ByType"], {"Int": 1})
        self.assertEqual([d[1] for d in r["diffs"]], ["default"])
        self.assertEqual(r["keys64Gap"], 0)

    def test_unknown_ours_fields_are_not_diffs(self):
        ours = {1: {"type": None, "default": 0, "resetType": 8, "saveFile": None}}
        rows = self.table("0x00000001\t\tUInt\t0\t8\t0\t\n")
        self.assertEqual(g.gap(rows, ours)["diffs"], [])


if __name__ == "__main__":
    unittest.main()
