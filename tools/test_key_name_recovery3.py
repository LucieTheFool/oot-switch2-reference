"""Invariants for the third-pass key-name recovery (committed data + pure rules)."""
import json
import sys
import unittest
from pathlib import Path

import mmh3

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import key_name_recovery3 as k3  # noqa: E402

M = lambda s: mmh3.hash(s, 0, signed=False)


class Recovery3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads((ROOT / "data/key-name-recovery-3.json").read_text(encoding="utf-8"))

    def test_every_lead_hash_is_the_murmur_of_its_name(self):
        for h, name, fam, method, conf in self.d["leads"]:
            self.assertEqual(int(h, 16), M(name), name)

    def test_counts_add_up(self):
        leads = self.d["leads"]
        self.assertEqual(len({l[0] for l in leads}), len(leads))
        self.assertEqual(len({l[1] for l in leads}), len(leads))
        self.assertEqual(len(leads), self.d["newlyNamed"])
        for k in ("byMethod", "byFamily", "byConfidence"):
            self.assertEqual(sum(self.d[k].values()), len(leads))
        self.assertEqual(self.d["namedBefore"] + self.d["newlyNamed"], self.d["named32"])
        self.assertEqual(self.d["named32"] + self.d["unnamed32"], self.d["keyCount32"])
        self.assertEqual(sum(self.d["unnamedByFamily"].values()), self.d["unnamed32"])

    def test_no_overlap_with_earlier_passes(self):
        old = set()
        for f in ("key-name-recovery.json", "key-name-recovery-2.json"):
            old |= {l[0] for l in json.loads((ROOT / "data" / f).read_text(encoding="utf-8"))["leads"]}
        self.assertFalse(old & {l[0] for l in self.d["leads"]})

    def test_confidence_matches_method(self):
        for h, name, fam, method, conf in self.d["leads"]:
            if method.startswith("hpe-"):
                self.assertTrue(name.startswith("HavePlayedEvent."))
                self.assertEqual(conf, "confirmed-by-reproduction")
            elif method == "key-list-order":  # settled later with the sort order of the game's list
                self.assertEqual(conf, "confirmed-by-reproduction" if k3.is_struct_path(name) else "likely")
            else:
                self.assertEqual(conf, "likely")
                self.assertFalse(k3.is_struct_path(name), name)

    def test_pure_rules(self):
        got = set(k3.mutations("A_B_C", ["X"]))
        for c in ("A_X_C", "A_B_X_C", "A_X_B_C", "A_C", "X_B_C", "A_B_C_X"):
            self.assertIn(c, got)
        self.assertIn("Test_Npc_Hylia_Talon_001_D_N", set(k3.grammar_names("Hylia", ["Talon"])))
        self.assertTrue(k3.is_struct_path("HavePlayedEvent.Foo"))
        self.assertFalse(k3.is_struct_path("IceCavern_Room10_RedIce_Melted_01"))


if __name__ == "__main__":
    unittest.main()
