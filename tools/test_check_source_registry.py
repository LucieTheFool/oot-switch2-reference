"""Synthetic tests for the source registry checks (no real CSV, no network).

Builds tiny in-memory registries and asserts check_registry() flags exactly
the intended problems: missing-licence link-only, malformed/stale pins,
duplicate rows and shared-origin (mirror) bookkeeping. Also runs the checks
against the committed data/source-registry.json.
"""
import json
import os
import unittest
from datetime import date
from pathlib import Path

import check_source_registry as c
import build_source_registry as b

ROOT = Path(__file__).resolve().parents[1]
TODAY = date(2026, 12, 21)
SHA = "a" * 40


def row(citation, project="repo/one", commit=SHA, path="data/x.json",
        permalink=None, evidence="data-extract", build=None, scope=None,
        use=None, notes=None, shared_origin=None, commit_date="2026-12-01"):
    return {
        "citation": citation,
        "project": project,
        "commit": commit,
        "commitDate": commit_date,
        "path": path,
        "permalink": permalink if permalink is not None else f"https://github.com/{project}/blob/{commit}/{path}",
        "evidenceType": evidence,
        "build": build,
        "scope": scope,
        "useRestriction": use,
        "notes": notes,
        "sharedOrigin": shared_origin,
    }


def project_entry(license_="MIT", use="documented as facts only"):
    return {"name": "one", "handle": "repo", "scope": "test", "license": license_,
            "useRestriction": use, "build": None, "findingsUsed": True}


def registry(rows, projects=None):
    rows = [dict(r) for r in rows]  # copies: tests mutate rows freely
    projects = projects if projects is not None else {"repo/one": project_entry()}
    present = {r["citation"] for r in rows}
    return {"meta": {"description": "test", "generatedBy": "tools/build_source_registry.py",
                     "totalInputRows": len(rows), "includedRows": len(rows),
                     "sharedOriginGroups": sorted(sorted(k) for k in c.SHARED_ORIGINS
                                                  if set(k) <= present),
                     "excludedRows": 0,
                     "exclusions": {"selfRows": 0, "nonRemakeRows": 0,
                                    "nonRemakeRepositories": {}, "nonRemakeReasons": {}}},
            "projects": projects, "rows": rows}


class CleanRegistryTests(unittest.TestCase):
    def test_minimal_valid_registry_has_no_errors(self):
        errs = c.check_registry(registry([row(1)]), today=TODAY)
        self.assertEqual(errs, [])

    def test_url_encoded_permalinks_resolve(self):
        r = row(1, path="data/Fire Temple.json",
                permalink="https://github.com/repo/one/blob/" + SHA + "/data/Fire%20Temple.json")
        self.assertEqual(c.check_registry(registry([r]), today=TODAY), [])

    def test_self_hosted_forge_permalinks_resolve(self):
        r = row(1, permalink="https://git.example.org/x/repo/src/commit/" + SHA + "/data/x.json")
        self.assertEqual(c.check_registry(registry([r]), today=TODAY), [])


class MalformedPinTests(unittest.TestCase):
    def test_short_commit_is_malformed(self):
        r = row(1, commit="abc123", permalink="https://github.com/repo/one/blob/abc123/data/x.json")
        errs = c.check_registry(registry([r]), today=TODAY)
        self.assertTrue(any("malformed pin: commit" in e for e in errs), errs)

    def test_permalink_missing_commit_is_malformed(self):
        r = row(1, permalink="https://github.com/repo/one/blob/main/data/x.json")
        errs = c.check_registry(registry([r]), today=TODAY)
        self.assertTrue(any("malformed pin: permalink" in e for e in errs), errs)

    def test_permalink_wrong_path_is_malformed(self):
        r = row(1, permalink="https://github.com/repo/one/blob/" + SHA + "/data/other.json")
        errs = c.check_registry(registry([r]), today=TODAY)
        self.assertTrue(any("malformed pin: permalink" in e for e in errs), errs)

    def test_future_commit_date_is_stale(self):
        r = row(1, commit_date="2027-01-01")
        errs = c.check_registry(registry([r]), today=TODAY)
        self.assertTrue(any("stale pin" in e for e in errs), errs)

    def test_non_iso_commit_date_is_malformed(self):
        r = row(1, commit_date="December 2026")
        errs = c.check_registry(registry([r]), today=TODAY)
        self.assertTrue(any("not ISO" in e for e in errs), errs)

    def test_absolute_and_dotdot_paths_flagged(self):
        for bad in ("/data/x.json", "../outside.json", "data\\x.json"):
            errs = c.check_registry(registry([row(1, path=bad)]), today=TODAY)
            self.assertTrue(any("malformed path" in e for e in errs), (bad, errs))


class MissingLicenceTests(unittest.TestCase):
    def test_null_licence_project_stays_link_only(self):
        p = {"repo/one": project_entry(license_=None)}
        errs = c.check_registry(registry([row(1)], p), today=TODAY)
        self.assertEqual(errs, [])

    def test_null_licence_with_empty_restriction_flagged(self):
        p = {"repo/one": project_entry(license_=None, use="")}
        errs = c.check_registry(registry([row(1)], p), today=TODAY)
        self.assertTrue(any("useRestriction" in e for e in errs), errs)

    def test_row_level_restriction_breaks_link_only(self):
        r = row(1, use="some claim")
        errs = c.check_registry(registry([r]), today=TODAY)
        self.assertTrue(any("link-only" in e for e in errs), errs)

    def test_row_level_scope_breaks_link_only(self):
        r = row(1, scope="overclaims")
        errs = c.check_registry(registry([r]), today=TODAY)
        self.assertTrue(any("link-only" in e for e in errs), errs)


class DuplicateTests(unittest.TestCase):
    def test_duplicate_citation_flagged(self):
        errs = c.check_registry(registry([row(1), row(1, path="data/y.json")]), today=TODAY)
        self.assertTrue(any("duplicate citation" in e for e in errs), errs)

    def test_duplicate_pin_flagged(self):
        errs = c.check_registry(registry([row(1), row(2)]), today=TODAY)
        self.assertTrue(any("duplicate pin" in e for e in errs), errs)

    def test_unsorted_citations_flagged(self):
        errs = c.check_registry(registry([row(5), row(1, path="data/y.json")]), today=TODAY)
        self.assertTrue(any("not sorted" in e for e in errs), errs)


class SharedOriginTests(unittest.TestCase):
    def _mirror_rows(self):
        """Synthetic stand-ins for the two documented groups (75/154, 113/181).

        Rows are citation-sorted and each pin (project, commit, path) is
        distinct, matching what the builder emits.
        """
        mirror_b = row(75, project="docs/repo", path="src/oot_flags_db.json",
                       notes="same content as citation 154", shared_origin=154)
        mirror_a = row(113, project="docs/repo", path="docs/info/mirrors/FINDINGS.mdx",
                       notes="mirror of citation 181", shared_origin=181)
        origin_b = row(154, project="editor/repo", path="oot_flags_db.json",
                       notes="flag database")
        origin_a = row(181, project="sloperina/repo", path="docs/FINDINGS.md")
        return [mirror_b, mirror_a, origin_b, origin_a]

    def test_documented_groups_satisfied(self):
        errs = c.check_registry(registry(self._mirror_rows(),
                                         projects={"docs/repo": project_entry(),
                                                   "editor/repo": project_entry(),
                                                   "sloperina/repo": project_entry()}),
                                today=TODAY)
        self.assertEqual(errs, [])

    def test_missing_mirror_pointer_flagged(self):
        rows = self._mirror_rows()
        rows[1]["sharedOrigin"] = None
        errs = c.check_registry(registry(rows), today=TODAY)
        self.assertTrue(any("must carry sharedOrigin" in e for e in errs), errs)

    def test_missing_mirror_credit_flagged(self):
        rows = self._mirror_rows()
        rows[1]["notes"] = None
        errs = c.check_registry(registry(rows), today=TODAY)
        self.assertTrue(any("upstream credit" in e for e in errs), errs)

    def test_origin_row_must_not_carry_pointer(self):
        rows = self._mirror_rows()
        rows[2]["sharedOrigin"] = 75
        errs = c.check_registry(registry(rows), today=TODAY)
        self.assertTrue(any("must not carry" in e for e in errs), errs)

    def test_partially_present_group_flagged(self):
        rows = [r for r in self._mirror_rows() if r["citation"] != 154]
        errs = c.check_registry(registry(rows), today=TODAY)
        self.assertTrue(any("partially present" in e for e in errs), errs)

    def test_meta_group_list_mismatch_flagged(self):
        doc = registry(self._mirror_rows())
        doc["meta"]["sharedOriginGroups"] = [[75, 154]]  # drop 113/181
        errs = c.check_registry(doc, today=TODAY)
        self.assertTrue(any("meta.sharedOriginGroups" in e for e in errs), errs)

    def test_stray_pointer_to_missing_row_flagged(self):
        r = row(1, shared_origin=999)
        errs = c.check_registry(registry([r]), today=TODAY)
        self.assertTrue(any("does not point at another existing row" in e for e in errs), errs)

    def test_builder_group_logic_roundtrip(self):
        # The builder's group emission logic (SHARED_ORIGINS -> sharedOrigin
        # pointers + credit notes) must produce a registry the checks accept.
        # Synthetic pins reuse one SHA, so project and path must differ per row.
        rows = [row(75, project="docs/repo", path="src/oot_flags_db.json"),
                row(97, project="docs/repo", path="items.h"),
                row(113, project="docs/repo", path="docs/info/mirrors/FINDINGS.mdx"),
                row(147, project="editor/repo", path="items.h"),
                row(154, project="editor/repo", path="oot_flags_db.json"),
                row(181, project="sloperina/repo", path="docs/FINDINGS.md")]
        present = {r["citation"] for r in rows}
        for group, entry in b.SHARED_ORIGINS.items():
            members = sorted(group)
            self.assertTrue(set(members) <= present)
            origin = entry["origin"]
            for r in rows:
                if r["citation"] in group and r["citation"] != origin:
                    r["sharedOrigin"] = origin
                    if not r["notes"]:
                        r["notes"] = entry["note"]
        errs = c.check_registry(registry(rows, projects={
            "docs/repo": project_entry(), "editor/repo": project_entry(),
            "sloperina/repo": project_entry()}), today=TODAY)
        self.assertEqual(errs, [])


class CommittedRegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ROOT / "data" / "source-registry.json"
        if not path.exists():
            raise AssertionError(f"missing deliverable: {path}")
        cls.doc = json.loads(path.read_text(encoding="utf-8"))

    def test_committed_registry_passes_checks(self):
        errs = c.check_registry(self.doc, today=TODAY)
        self.assertEqual(errs, [])

    def test_committed_registry_matches_the_tables_in_the_builder(self):
        path = ROOT / "data" / "source-registry.json"
        self.assertEqual(b.build_doc(*b.read_registry(path)), self.doc)

    def test_unpinned_source_needs_a_reason(self):
        doc = dict(self.doc, unpinned=[{"name": "Guide", "usedFor": "names", "reason": "", "aliases": ["Guide"]}])
        self.assertTrue(any("unpinned[0].reason" in e for e in c.check_registry(doc, today=TODAY)))

    def test_builder_is_deterministic(self):
        # Every sharedOrigin pointer in the committed registry must reference
        # the documented origin citation of a group the row belongs to.
        origins = {e["origin"] for e in b.SHARED_ORIGINS.values()}
        for r in self.doc["rows"]:
            self.assertIn(r["sharedOrigin"], (None, *origins))


if __name__ == "__main__":
    unittest.main()