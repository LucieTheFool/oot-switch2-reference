"""Invariants for the second-pass key-name recovery (committed data + pure rules)."""
import json
import re
import sys
import unittest
from pathlib import Path

import mmh3

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import key_name_recovery2 as k2  # noqa: E402

M = lambda s: mmh3.hash(s, 0, signed=False)


class Recovery2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads((ROOT / "data/key-name-recovery-2.json").read_text(encoding="utf-8"))

    def test_every_lead_hash_is_the_murmur_of_its_name(self):
        for h, name, fam, method, conf in self.d["leads"]:
            self.assertEqual(int(h, 16), M(name), name)

    def test_leads_are_unique_and_counts_add_up(self):
        leads = self.d["leads"]
        self.assertEqual(len({l[0] for l in leads}), len(leads))
        self.assertEqual(len({l[1] for l in leads}), len(leads))
        self.assertEqual(len(leads), self.d["newlyNamed"])
        self.assertEqual(sum(self.d["byMethod"].values()), len(leads))
        self.assertEqual(sum(self.d["byFamily"].values()), len(leads))
        self.assertEqual(sum(self.d["byConfidence"].values()), len(leads))
        self.assertEqual(self.d["namedBefore"] + self.d["newlyNamed"], self.d["named32"])
        self.assertEqual(self.d["named32"] + self.d["unnamed32"], self.d["keyCount32"])
        self.assertEqual(sum(self.d["unnamedByFamily"].values()), self.d["unnamed32"])

    def test_no_overlap_with_first_pass_json(self):
        first = json.loads((ROOT / "data/key-name-recovery.json").read_text(encoding="utf-8"))
        old = {l[0] for l in first["leads"]}
        self.assertFalse(old & {l[0] for l in self.d["leads"]})

    def test_rule_shapes(self):
        for h, name, fam, method, conf in self.d["leads"]:
            if method == "boolexp-step-compare":
                self.assertTrue(name.endswith("_Exp") and ("_IsAfter_" in name or name.endswith("_IsCompleted_Exp")), name)
            if method == "boolexp-dream-plate":
                self.assertTrue(name.startswith("DreamWorldPlate_"))
            if method == "hpe-test-npc":
                self.assertTrue(name.startswith("HavePlayedEvent."))

    def test_pure_rules(self):
        self.assertEqual(k2.boolexp_step_name("AllSage", "Step02"), "AllSage_IsAfter_Step02_Exp")
        self.assertEqual(M("AllSage_IsAfter_Step02_Exp"), 0xB3C6036B)
        self.assertEqual(k2.boolexp_completed_name("DoorOfTime"), "DoorOfTime_IsCompleted_Exp")
        self.assertEqual(k2.dream_plate_name("HaveDefeatedEnemy_Enemy_Amos"), "DreamWorldPlate_Enemy_Amos")
        self.assertIsNone(k2.dream_plate_name("Other_Enemy"))
        g = k2.test_npc_names()
        first = next(g)
        self.assertEqual(first, "Test_Npc_Hylia_A")
        n = set(k2.numeric_neighbours("Npc_Hylia_Soldier_009_Child_D_T", 40))
        self.assertIn("Npc_Hylia_Soldier_028_Child_D_T", n)
        self.assertEqual(list(k2.numeric_neighbours("1396283892_398436934_2425371882_D_T")), [])


if __name__ == "__main__":
    unittest.main()
