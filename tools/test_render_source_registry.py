"""Synthetic tests for the source registry Markdown renderer (no network).

Feeds tiny in-memory registries to render() and asserts the document is
deterministic, carries every citation, link, author, term and caveat, and
keeps mirrors marked. Also renders the committed registry and checks the
generated docs/source-registry.md matches byte for byte.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_source_registry import _revision_link, render

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _row(cit, proj, commit, path, ev="data-extract", note=None,
         shared=None, build=None):
    return {
        "build": build,
        "citation": cit,
        "commit": commit,
        "commitDate": "2026-12-20",
        "evidenceType": ev,
        "notes": note,
        "path": path,
        "permalink": "https://github.com/x/y/blob/{}/{}".format(commit, path),
        "project": proj,
        "scope": None,
        "sharedOrigin": shared,
        "useRestriction": None,
    }


def _doc(rows, projects=None, meta=None):
    return {
        "meta": meta or {"description": "test", "totalInputRows": 93,
                         "includedRows": len(rows), "excludedRows": 19,
                         "selfRows": 5,
                         "generatedBy": "tools/build_source_registry.py",
                         "exclusions": {
                             "selfRows": 5,
                             "nonRemakeRows": 14,
                             "nonRemakeReasons": {
                                 "zeldaret/oot": "N64 decompilation"},
                             "nonRemakeRepositories": {"zeldaret/oot": 6}},
                         "sharedOriginGroups": []},
        "projects": projects or {},
        "rows": rows,
    }


A = "a" * 40
B = "b" * 40
C = "c" * 40


class RenderTests(unittest.TestCase):
    def test_deterministic_and_complete(self):
        projects = {
            "o/hookshot": {"name": "Hookshot", "handle": "o",
                           "scope": "Save editing", "license": "GPL-3.0",
                           "useRestriction": "GPL: facts only",
                           "build": None, "findingsUsed": False},
            "p/claw": {"name": "Claw", "handle": "p",
                       "scope": "Randomizer", "license": None,
                       "useRestriction": "No licence found",
                       "build": "1.0.0", "findingsUsed": True},
        }
        rows = [
            _row(17, "o/hookshot", A, "LICENSE", ev="licence"),
            _row(1, "p/claw", B, "README.md", ev="readme"),
            _row(2, "p/claw", B, "data/x.json", note="has pipe | inside"),
            _row(3, "p/claw", C, "data/y.json", shared=2,
                 note="mirror of citation 2"),
        ]
        doc = _doc(rows, projects)
        out = render(doc)
        self.assertEqual(out, render(doc))  # two runs agree byte for byte
        for cit in (1, 2, 3, 17):
            self.assertIn("| {} |".format(cit), out)
        # author handles and pinned links
        self.assertIn("-- o (`o/hookshot`)", out)
        self.assertIn("-- p (`p/claw`)", out)
        self.assertIn("https://github.com/x/y/blob/{}/README.md".format(B),
                      out)
        # licence link + unknown-licence caveat
        self.assertIn("[LICENSE](https://github.com/x/y/blob/{}/LICENSE)"
                      .format(A), out)
        self.assertIn("no licence grant found at the pinned revision", out)
        # terms, build, scope
        self.assertIn("GPL: facts only", out)
        self.assertIn("1.0.0", out)
        self.assertIn("Save editing", out)
        # consulted-only caveat
        self.assertIn("*Consulted only:*", out)
        # shared origin pointer and pipe escaping
        self.assertIn("Mirrors citation 2", out)
        self.assertIn("has pipe \\| inside", out)
        # exclusions section
        self.assertIn("zeldaret/oot", out)
        self.assertIn("N64 decompilation", out)

    def test_unknown_project_raises(self):
        with self.assertRaises(ValueError):
            render(_doc([_row(1, "ghost/proj", A, "README.md")]))

    def test_committed_registry_matches_docs(self):
        import json
        with open(os.path.join(ROOT, "data", "source-registry.json"),
                  encoding="utf-8") as fh:
            doc = json.load(fh)
        with open(os.path.join(ROOT, "docs", "source-registry.md"),
                  encoding="utf-8") as fh:
            committed = fh.read()
        self.assertEqual(render(doc), committed)


class RevisionLinkTests(unittest.TestCase):
    def test_each_host_gets_its_own_form(self):
        sha = "a" * 40
        for part, link in (("src/commit", "src/commit"), ("blob", "tree"), ("tree", "tree")):
            row = {"commit": sha, "permalink": f"https://host/x/y/{part}/{sha}/docs/a.md"}
            self.assertEqual(_revision_link(row), f"https://host/x/y/{link}/{sha}")


if __name__ == "__main__":
    unittest.main()