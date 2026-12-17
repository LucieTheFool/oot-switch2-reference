"""Invariants for the published key-name leads (reads committed data only)."""
import json
import re
import unittest
from pathlib import Path

import key_name_leads as k

ROOT = Path(__file__).resolve().parents[1]


class LeadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads((ROOT / "data/key-name-leads.json").read_text(encoding="utf-8"))

    def test_murmur_known_vectors(self):
        self.assertEqual(k.murmur3_32(""), 0)
        self.assertEqual(k.murmur3_32("foo"), 0xF6A5C420)
        self.assertEqual(k.murmur3_32("hello"), 0x248BFA47)

    def test_every_lead_hash_is_the_murmur_of_its_name(self):
        for x in self.d["leads"]:
            self.assertEqual(k.murmur3_32(x["candidateName"]), int(x["hash"], 16), x)

    def test_leads_are_likely_and_for_unnamed_keys_only(self):
        ours = k.load_ours()
        for x in self.d["leads"]:
            self.assertEqual(x["confidence"], "likely")
            self.assertTrue(x["evidence"])
            have = ours[int(x["hash"], 16)][1].get("name")
            # a lead may since have been applied: then the key carries exactly the lead's name
            self.assertTrue(not have or have == x["candidateName"], x)

    def test_counts_are_consistent(self):
        s = self.d["stats"]
        self.assertEqual(s["newLeads"], len(self.d["leads"]))
        self.assertEqual(s["hashesInBoth"], s["bothNamedByUs"] + s["newLeads"])
        self.assertEqual(s["tsvHashMismatches"], 0)
        self.assertEqual(len({x["hash"] for x in self.d["leads"]}), len(self.d["leads"]))

    def test_no_private_text(self):
        text = (ROOT / "data/key-name-leads.json").read_text(encoding="utf-8") + (ROOT / "docs/key-name-leads.md").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"C:[\/]|Users[\/]", text))


if __name__ == "__main__":
    unittest.main()
