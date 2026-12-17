"""Invariants for the published key-name recovery (reads committed data only)."""
import collections
import json
import re
import unittest
from pathlib import Path

import mmh3

ROOT = Path(__file__).resolve().parents[1]
M = lambda s: mmh3.hash(s, 0, signed=False)


class RecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads((ROOT / "data/key-name-recovery.json").read_text(encoding="utf-8"))

    def test_murmur_known_vectors(self):
        self.assertEqual(M(""), 0)
        self.assertEqual(M("foo"), 0xF6A5C420)
        self.assertEqual(M("hello"), 0x248BFA47)

    def test_every_lead_hash_is_the_murmur_of_its_name(self):
        for h, name, fam, method, conf in self.d["leads"]:
            self.assertEqual(M(name), int(h, 16), (h, name))

    def test_no_duplicate_hashes(self):
        hs = [x[0] for x in self.d["leads"]]
        self.assertEqual(len(hs), len(set(hs)))

    def test_counts_are_consistent(self):
        d = self.d
        self.assertEqual(d["named32"], len(d["leads"]))
        self.assertEqual(d["named32"] + d["unnamed32"], d["keyCount32"])
        self.assertEqual(sum(d["byMethod"].values()), d["named32"])
        self.assertEqual(sum(d["byFamily"].values()), d["named32"])
        self.assertEqual(sum(d["byConfidence"].values()), d["named32"])
        self.assertEqual(sum(d["unnamedByFamily"].values()), d["unnamed32"])
        c = collections.Counter(x[3] for x in d["leads"])
        self.assertEqual(dict(c), d["byMethod"])

    def test_confirmed_rows_are_rule_derived(self):
        for h, name, fam, method, conf in self.d["leads"]:
            if conf == "confirmed-by-reproduction":
                self.assertIn(method, ("struct-member-rule", "placement-id-rule", "event-hash-triple",
                                       "member-affix-rule", "struct-name"))
                if method != "struct-name":
                    self.assertIn(".", name)  # Struct.Member form

    def test_placement_rows_use_decimal_ids(self):
        for h, name, fam, method, conf in self.d["leads"]:
            if method == "placement-id-rule":
                self.assertRegex(name.rsplit(".", 1)[-1], r"^(IsGoldSkullDead_)?\d{12,20}$")

    def test_repo_names_agree(self):
        self.assertEqual(self.d["repoDisagree"], 0)

    def test_keys64_no_hash_algorithm_reproduced(self):
        self.assertEqual(self.d["keys64"]["hashHits"], {})
        rel = self.d["keys64"]["placementIdRelation"]
        self.assertEqual(rel["explainedByPlacementIdOrXor2"], rel["equalsPlacementId"] + rel["equalsPlacementIdXor2"])

    def test_no_private_text(self):
        text = (ROOT / "data/key-name-recovery.json").read_text(encoding="utf-8") + \
            (ROOT / "docs/key-name-recovery.md").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"C:[\\/]|Users[\\/]", text))


if __name__ == "__main__":
    unittest.main()
