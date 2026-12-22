"""Synthetic tests for the evidence/provenance schema and helper (no game data).

Builds tiny in-memory registries and evidence documents and asserts
check_evidence() flags exactly the intended problems. The required
synthetic cases are covered explicitly: a community discovery later
confirmed locally, mixed origin, a missing reference, and conflicting
builds. Also validates the schema file against a well-formed record and
runs the checks against the committed source registry linkage.
"""
import json
import os
import unittest
from pathlib import Path

import evidence as ev

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schemas" / "evidence-record.schema.json"

SHA_A = "a" * 40
SHA_B = "b" * 40


def reg_row(citation, project="repo/one", commit=SHA_A, path="data/x.json",
            build=None, shared_origin=None, notes=None):
    return {
        "citation": citation, "project": project, "commit": commit,
        "commitDate": "2026-12-01", "path": path,
        "permalink": f"https://github.com/{project}/blob/{commit}/{path}",
        "evidenceType": "data-extract", "build": build, "scope": None,
        "useRestriction": None, "notes": notes, "sharedOrigin": shared_origin,
    }


def registry(rows):
    return {"rows": rows, "projects": {}, "meta": {}}


def ref(citation=1, project="repo/one", commit=SHA_A, path="data/x.json",
        build_tag=None, credit="upstream", permalink=None):
    return {
        "citation": citation, "project": project, "commit": commit, "path": path,
        "permalink": permalink if permalink is not None
        else f"https://github.com/{project}/blob/{commit}/{path}",
        "buildTag": build_tag, "credit": credit,
    }


def record(rid="rec-1", origin="own", verification="unverified", role="maintainer",
           name="handle", sources=None, disagreements=None, legacy_gaps=None,
           claim="a claim", builds=None):
    rec = {
        "id": rid, "claim": claim, "origin": origin, "verification": verification,
        "contributor": {"role": role, "name": name},
        "sources": sources if sources is not None else [ref()],
        "disagreements": disagreements or [], "legacyGaps": legacy_gaps or [],
    }
    if builds is not None:
        rec["builds"] = builds
    return rec


def check(rec, reg):
    return ev.check_evidence({"records": [rec]}, reg)


class AxisSeparationTests(unittest.TestCase):
    def test_own_unverified_is_valid(self):
        self.assertEqual(check(record(origin="own", verification="unverified"),
                               registry([reg_row(1)])), [])

    def test_community_unverified_is_valid(self):
        reg = registry([reg_row(1)])
        self.assertEqual(check(record(origin="community", verification="unverified",
                                      sources=[ref(1)]), reg), [])

    def test_contributor_role_independent_of_origin(self):
        reg = registry([reg_row(1)])
        # A tool emits an own finding: role and origin are separate axes.
        self.assertEqual(check(record(origin="own", role="tool", name="probe",
                                      sources=[ref(1)]), reg), [])
        # A maintainer records a community claim: also fine.
        self.assertEqual(check(record(origin="community", role="maintainer",
                                      sources=[ref(1)]), reg), [])

    def test_combined_requires_local_confirmation(self):
        reg = registry([reg_row(1)])
        errs = check(record(origin="combined", verification="unverified",
                            sources=[ref(1)]), reg)
        self.assertTrue(any("requires verification=locally-confirmed" in e for e in errs), errs)
        self.assertEqual(check(record(origin="combined", verification="locally-confirmed",
                                      sources=[ref(1)]), reg), [])

    def test_bad_axis_value_rejected(self):
        reg = registry([reg_row(1)])
        self.assertTrue(check(record(origin="somewhere", sources=[ref(1)]), reg))
        self.assertTrue(check(record(verification="mostly-confirmed", sources=[ref(1)]), reg))
        self.assertTrue(check(record(role="guest", sources=[ref(1)]), reg))


class CommunityDiscoveryLaterConfirmedTests(unittest.TestCase):
    """The headline case: a community discovery later confirmed locally."""

    def test_mirror_confirmed_without_origin_citation_is_rejected(self):
        # Citation 2 is a mirror of origin 1 (sharedOrigin bookkeeping).
        reg = registry([reg_row(1), reg_row(2, path="data/y.json",
                                shared_origin=1, notes="mirror of citation 1")])
        mirror = ref(2, path="data/y.json", credit="independent")
        # Confirmed locally but only the mirror is cited: dropped upstream credit.
        errs = check(record(origin="combined", verification="locally-confirmed",
                            sources=[mirror]), reg)
        self.assertTrue(any("confirmation dropped upstream credit" in e and "origin citation 1" in e
                            for e in errs), errs)
        # Confirming with mirror + origin, mirror kept as upstream credit: sound.
        self.assertEqual(check(record(origin="combined", verification="locally-confirmed",
                                      sources=[dict(mirror, credit="upstream"), ref(1)]), reg), [])

    def test_mirror_cited_as_independent_after_confirmation_rejected(self):
        reg = registry([reg_row(1), reg_row(2, path="data/y.json", shared_origin=1)])
        errs = check(record(origin="community", verification="locally-confirmed",
                            sources=[ref(2, path="data/y.json", credit="independent")]), reg)
        self.assertTrue(any("must keep credit=upstream" in e for e in errs), errs)

    def test_unconfirmed_mirror_may_be_credited_independent(self):
        # Before local confirmation, credit choice is the recorder's.
        reg = registry([reg_row(1), reg_row(2, path="data/y.json", shared_origin=1)])
        self.assertEqual(check(record(origin="community", verification="unverified",
                                      sources=[ref(2, path="data/y.json", credit="independent")]),
                               reg), [])


class MixedOriginTests(unittest.TestCase):
    def test_mixed_origin_sources_allowed(self):
        # own + community references in one record: fine, both must pin.
        reg = registry([reg_row(1), reg_row(2, project="repo/two", commit=SHA_B,
                                path="other/z.json")])
        rec = record(origin="combined", verification="locally-confirmed",
                     sources=[ref(1), ref(2, project="repo/two", commit=SHA_B,
                                  path="other/z.json")])
        self.assertEqual(check(rec, reg), [])

    def test_own_record_still_needs_a_reference(self):
        reg = registry([reg_row(1)])
        errs = check(record(origin="own", sources=[]), reg)
        self.assertTrue(any("explicit legacyGap" in e for e in errs), errs)


class MissingReferenceTests(unittest.TestCase):
    def test_empty_sources_without_gap_rejected(self):
        reg = registry([reg_row(1)])
        errs = check(record(sources=[], legacy_gaps=[]), reg)
        self.assertTrue(any("no pinned source reference and no explicit legacyGap" in e
                            for e in errs), errs)

    def test_empty_sources_with_declared_gap_ok(self):
        reg = registry([reg_row(1)])
        self.assertEqual(check(record(sources=[], legacy_gaps=[
            {"field": "actorSpawnTable", "reason": "legacy extract predates the registry"}]),
            reg), [])

    def test_unknown_citation_rejected(self):
        reg = registry([reg_row(1)])
        errs = check(record(sources=[ref(99)]), reg)
        self.assertTrue(any("not a row of the source registry" in e for e in errs), errs)

    def test_pin_drift_rejected(self):
        reg = registry([reg_row(1)])
        errs = check(record(sources=[ref(1, commit=SHA_B)]), reg)
        self.assertTrue(any("pin drift on commit" in e for e in errs), errs)


class ConflictingBuildsTests(unittest.TestCase):
    def test_conflicting_build_tags_need_disagreement(self):
        reg = registry([reg_row(1), reg_row(2, project="repo/two", commit=SHA_B,
                                path="other/z.json")])
        r2 = ref(2, project="repo/two", commit=SHA_B, path="other/z.json")
        srcs = [dict(ref(1), buildTag="1.0.0"), dict(r2, buildTag="1.1.1")]
        errs = check(record(sources=srcs), reg)
        self.assertTrue(any("conflicting build tags" in e for e in errs), errs)
        # Same tag on both: no conflict.
        same = [dict(ref(1), buildTag="1.1.1"), dict(r2, buildTag="1.1.1")]
        self.assertEqual(check(record(sources=same), reg), [])
        # Conflict documented as a disagreement: sound.
        d = [{"citations": [1, 2], "topic": "build tag differs", "resolution": None}]
        self.assertEqual(check(record(sources=srcs, disagreements=d), reg), [])

    def test_disagreement_must_reference_own_citations(self):
        reg = registry([reg_row(1)])
        d = [{"citations": [1, 7], "topic": "t", "resolution": None}]
        errs = check(record(disagreements=d), reg)
        self.assertTrue(any("not one of this record's references" in e for e in errs), errs)

    def test_null_build_tag_is_not_a_conflict(self):
        reg = registry([reg_row(1), reg_row(2, project="repo/two", commit=SHA_B,
                                path="other/z.json")])
        r2 = ref(2, project="repo/two", commit=SHA_B, path="other/z.json")
        srcs = [dict(ref(1), buildTag="1.1.1"), dict(r2, buildTag=None)]
        self.assertEqual(check(record(sources=srcs), reg), [])


class StructuralTests(unittest.TestCase):
    def test_duplicate_record_ids_rejected(self):
        reg = registry([reg_row(1)])
        doc = {"records": [record(rid="dup"), record(rid="dup")]}
        errs = ev.check_evidence(doc, reg)
        self.assertTrue(any("duplicate record id" in e for e in errs), errs)

    def test_schema_file_declares_the_axes(self):
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        props = schema["properties"]
        self.assertEqual(props["origin"]["enum"], ["own", "community", "combined"])
        self.assertEqual(props["verification"]["enum"],
                         ["unverified", "locally-confirmed", "upstream-confirmed"])
        self.assertEqual(props["contributor"]["properties"]["role"]["enum"],
                         ["maintainer", "community", "tool"])
        self.assertIn("sources", schema["required"])
        self.assertIn("disagreements", schema["required"])
        self.assertIn("legacyGaps", schema["required"])
        # A source reference must pin project/commit/path/permalink/credit.
        src_req = set(props["sources"]["items"]["required"])
        self.assertLessEqual({"citation", "project", "commit", "path", "permalink",
                              "buildTag", "credit"}, src_req)

    def test_committed_registry_links(self):
        # The real registry must supply the rows our synthetic refs imitate.
        with open(ROOT / "data" / "source-registry.json", encoding="utf-8") as f:
            real = json.load(f)
        row17 = next(r for r in real["rows"] if r["citation"] == 17)
        good = record(sources=[ref(17, project=row17["project"], commit=row17["commit"],
                                   path=row17["path"],
                                   permalink=row17["permalink"])])
        self.assertEqual(ev.check_evidence({"records": [good]}, real), [])
        # Pin drift against the real registry is caught.
        drift = record(rid="rec-2", sources=[ref(17, project=row17["project"],
                                                 commit="f" * 40, path=row17["path"],
                                                 permalink=row17["permalink"])])
        self.assertTrue(ev.check_evidence({"records": [drift]}, real))


class CliTests(unittest.TestCase):
    def test_main_exit_codes(self, tmp=None):
        import tempfile
        reg = registry([reg_row(1)])
        with tempfile.TemporaryDirectory() as td:
            good = os.path.join(td, "good.json")
            with open(good, "w", encoding="utf-8") as f:
                json.dump({"records": [record()]}, f)
            bad = os.path.join(td, "bad.json")
            with open(bad, "w", encoding="utf-8") as f:
                json.dump({"records": [record(sources=[], legacy_gaps=[])]}, f)
            orig = ev.load_registry
            ev.load_registry = lambda root=None: reg
            try:
                self.assertEqual(ev.main(["evidence.py", good]), 0)
                self.assertEqual(ev.main(["evidence.py", bad]), 1)
                self.assertEqual(ev.main(["evidence.py"]), 2)
            finally:
                ev.load_registry = orig


if __name__ == "__main__":
    unittest.main()