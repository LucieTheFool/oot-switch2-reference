import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_coverage_audit as audit  # noqa: E402

SHA = "a" * 40
OLD = "b" * 40
KEY = audit.hash_of("Room.Open")


def row(citation, project, path, commit=SHA, host="https://github.com", kind="data-extract", origin=None):
    return {"citation": citation, "project": project, "commit": commit, "path": path, "evidenceType": kind,
            "permalink": f"{host}/{project}/blob/{commit}/{path}", "sharedOrigin": origin}


def project(licence="MIT"):
    return {"license": licence, "findingsUsed": True}


def repo(files=None, rows=(), projects=None, unpinned=(), credits=None):
    """A small valid repository; `files` adds to it or replaces parts."""
    projects = projects if projects is not None else {"ann/one": project()}
    rows = list(rows) or [row(1, "ann/one", "list.json")]
    if credits is None:
        credits = "\n".join(
            f"| [{p}](https://github.com/{p}) | {', '.join(sorted({r['commit'][:8] for r in rows if r['project'] == p}))}"
            f" | {v['license'] or 'no licence declared'} |" for p, v in projects.items())
    base = {
        "CREDITS.md": credits,
        "data/source-registry.json": {"projects": projects, "rows": rows, "meta": {}, "unpinned": list(unpinned)},
        "data/keys/doors.json": [{"hash": KEY, "name": "Room.Open", "type": "Bool", "resetType": 24,
                                  "confidence": "confirmed", "evidence": "seen in a save"}],
    }
    base.update(files or {})
    return audit.Repo({k: v if isinstance(v, str) else json.dumps(v, indent=1) for k, v in base.items()})


def errors(r):
    return [(e["check"], e["project"]) for e in audit.attribution(r)[0]]


def gaps(r):
    return [(e["check"], e["project"]) for e in audit.attribution(r)[1]]


class Totals(unittest.TestCase):
    def test_new_dataset_is_counted_and_listed(self):
        rows, unregistered = audit.totals(repo({"data/brand-new.json": {"build": "1.1.1", "things": [{}, {}]}}))
        self.assertEqual(unregistered, ["brand-new"])
        new = next(r for r in rows if r["dataset"] == "brand-new")
        self.assertEqual((new["records"], new["build"]), (2, "1.1.1"))

    def test_registered_dataset_that_changed_shape_stops(self):
        with self.assertRaises(SystemExit):
            audit.totals(repo({"data/boss-mechanics.json": {"battles": []}}))

    def test_every_registered_dataset_exists(self):
        names = {audit.stem(f) for f in audit.Repo.load(audit.ROOT).data}
        self.assertEqual(set(audit.DATASETS) - names, set())

    def test_confirmed_marks_are_split_by_evidence(self):
        doc = [{"confidence": "confirmed", "evidence": "seen in a save"},
               {"confidence": "confirmed", "evidence": "parameter table"}, {"confidence": "confirmed"},
               {"confidence": "confirmed-by-reproduction"}]
        marks, evidence, _ = audit.confidence_counts(doc)
        self.assertEqual((marks["confirmed"], marks["likely"]), (3, 1))
        self.assertEqual(evidence, {"observed": 1, "other": 1, "none": 1})


class References(unittest.TestCase):
    def test_links_and_headings(self):
        r = repo({"docs/a.md": "# A\n[ok](b.md#part-two) [gone](c.md) [bad](b.md#part-three)\n```\n[x](no.md)\n```",
                  "docs/b.md": "## Part `two`"})
        checked, broken = audit.doc_links(r)
        self.assertEqual(checked, 3)
        self.assertEqual([(b["line"], b["target"]) for b in broken], [(2, "c.md"), (2, "b.md#part-three")])

    def test_dead_path_but_not_a_cited_file(self):
        r = repo({"docs/a.md": f"see `docs/gone.md`, data/logic/x.json at {SHA} and tools/old.py"},
                 rows=[row(1, "ann/one", "data/logic", kind="directory"), row(2, "ann/one", "tools/old.py")])
        self.assertEqual(audit.path_mentions(r)[1], [{"file": "docs/a.md", "target": "docs/gone.md", "lines": [1]}])

    def test_actor_key_and_hash(self):
        r = repo({"data/actor-registry.json": {"actors": {"Obj_Door": {}}},
                  "data/x.json": [{"actor": "Obj_Dor", "flag": "Room.Open"}, {"actor": "Obj_Door", "flag": "Room.Shut"},
                                  {"hash": KEY, "name": "Room.Shut"}]})
        self.assertEqual([(b["kind"], b["at"]) for b in audit.id_references(r)[1]],
                         [("actor", "[0].actor"), ("key name", "[1].flag"), ("name hashes to its key", "[2]")])


class Conflicts(unittest.TestCase):
    def test_reset_value_and_confidence(self):
        r = repo({"data/x.json": [{"hash": KEY.lower(), "type": "Bool", "resetType": 280, "confidence": "guess"}]})
        ours, labels, confidence, _ = audit.conflicts(r)
        self.assertEqual([(c["key"], c["field"], [v["value"] for v in c["values"]]) for c in ours],
                         [(KEY, "resetType", [24, 280])])
        self.assertEqual(labels, [])
        self.assertEqual(confidence[0]["keys"], [KEY])

    def test_same_value_in_other_words(self):
        name = "NotReady"
        r = repo({"data/x.json": [{"hash": KEY, "saveFile": 0, "default": name}],
                  "data/y.json": [{"hash": KEY, "saveFile": "progress.sav", "default": audit.murmur3_32(name)}]})
        self.assertEqual(audit.conflicts(r)[0], [])

    def test_community_label_stays_a_claim(self):
        r = repo({"data/save-editor-coverage.json": {"editors": [{"hash": KEY, "type": "Int"}]}})
        ours, labels, _, _ = audit.conflicts(r)
        self.assertEqual((ours, len(labels)), ([], 1))

    def test_one_object_two_actors(self):
        ident = "18446744073709551615"
        r = repo({"data/x.json": [{"id": ident, "actor": "A"}], "data/y.json": [{"id": ident, "actor": "B"}]})
        self.assertEqual(audit.conflicts(r)[0][0]["placement"], ident)


class Stale(unittest.TestCase):
    def found(self, text, file="docs/x.md", basis="docs/reset-types.md"):
        return [(s["rule"], s["line"]) for s in audit.stale(repo({file: text, basis: ""}))]

    def test_old_statement_with_line(self):
        self.assertEqual(self.found("one\nPer-scene keys (reset type 24) are cleared"), [("reset-24-per-scene", 2)])

    def test_quoted_as_an_error(self):
        self.assertEqual(self.found("24 does not mean per scene; 24 (per scene) was wrong"), [])

    def test_rule_needs_its_basis(self):
        self.assertEqual(self.found("The clock is not in the save file."), [])
        self.assertEqual(self.found("The clock is not in the save file.", basis="docs/world-state.md"),
                         [("clock-not-in-save", 1)])

    def test_wordings_that_were_in_the_docs(self):
        cases = {
            "docs/medal-evidence.md": ["`0x15EA6AA2`: exactly 100 on every advanced save", "Int64 0x9004BD5A (guess)",
                                       "which is higher than the sum of these keys"],
            "docs/boss-mechanics.md": ["How long an enemy or boss stays stunned is not in these files."],
            "docs/live-observations.md": ["| Room / floor | not found", "no open flag found", "an event-running boolean",
                                          "so that label looks wrong"],
            "data/key-name-recovery.json": ["CurrentStage` String64 `0x1D6189DA`"],
            "docs/dungeon-routes.md": ["Area volumes were tried and rejected."],
            "docs/amiibo-rules.md": ["the amiibo reward file is missing"],
        }
        for basis, lines in cases.items():
            for line in lines:
                with self.subTest(line):
                    self.assertEqual(len(self.found(line, basis=basis) if basis.endswith(".md") else audit.stale(
                        repo({"docs/x.md": line, basis: {"leads": []}}))), 1)

    def test_corrected_wording_passes(self):
        for basis, line in (("docs/dungeon-routes.md", "Area volumes were tried and rejected for the room of an object."),
                            ("docs/world-state.md", "The clock is in the save file (this page first said it was not)."),
                            ("docs/medal-evidence.md", "`0x15EA6AA2` is not a constant")):
            with self.subTest(line):
                self.assertEqual(self.found(line, basis=basis), [])

    def test_section_marked_as_settled(self):
        text = "# A\n**Settled later:** see there.\n`0x15EA6AA2` is a guess\n# B\n`0x15EA6AA2` is a guess"
        self.assertEqual(self.found(text, basis="docs/medal-evidence.md"), [("explorer-constant", 5)])

    def test_old_key_name(self):
        r = repo({"docs/x.md": "`Ohlx`", "docs/field-reconciliation.md": "", "data/field-reconciliation.json": {
            "proposedChanges": {"correctNames": [{"hash": "0x1", "from": "Ohlx", "to": "Good"}]}}})
        self.assertEqual([s["rule"] for s in audit.stale(r)], ["old-key-name"])


class Attribution(unittest.TestCase):
    link = f"https://github.com/ann/one/blob/{SHA}/list.json"

    def test_complete(self):
        self.assertEqual(errors(repo({"docs/x.md": f"[list]({self.link})"})), [])

    def test_missing_credit(self):
        self.assertEqual(errors(repo(credits="")), [("credit", "ann/one")])

    def test_credit_lacks_a_revision_or_licence(self):
        r = repo(rows=[row(1, "ann/one", "list.json"), row(2, "ann/one", "list.json", OLD)],
                 credits=f"| [one](https://github.com/ann/one) | {SHA[:8]} | GPL |")
        self.assertEqual(errors(r), [("credit", "ann/one")] * 2)

    def test_unknown_source_commit_and_file(self):
        r = repo({"docs/x.md": f"https://github.com/bob/two/blob/{SHA}/a.json",
                  "docs/y.md": f"https://github.com/ann/one/blob/{OLD}/list.json",
                  "data/z.json": {"sources": [{"project": "ann/one", "commit": SHA, "path": "other.json"}]}})
        self.assertEqual(sorted(errors(r)), [("pin", "ann/one"), ("pin", "ann/one"), ("source", "bob/two")])

    def test_wrong_host(self):
        r = repo({"docs/x.md": "https://github.com/ann/one"},
                 rows=[row(1, "ann/one", "list.json", host="https://git.magicbean.dev")])
        self.assertIn(("host", "ann/one"), errors(r))

    def test_unknown_citation_number(self):
        self.assertEqual(errors(repo({"docs/x.md": "from citation 77"})), [("citation", None)])

    def test_mirror_needs_its_origin(self):
        def copy(text):
            return repo({"docs/x.md": text}, rows=[row(1, "ann/one", "list.json"), row(2, "bob/copy", "list.json", origin=1)],
                        projects={"ann/one": project(), "bob/copy": project()})
        link = f"https://github.com/bob/copy/blob/{SHA}/list.json"
        self.assertEqual(errors(copy(link)), [("mirror", "ann/one")])
        self.assertEqual(errors(copy(link + " (first in ann/one)")), [])

    def test_community_finding_called_ours(self):
        r = repo({"data/x.json": [{"origin": "own", "claim": "door flag, read in ann/one"}]})
        self.assertIn(("finder not named", "ann/one"), gaps(r))

    def test_validated_name_keeps_its_finder(self):
        editor = "mrissaoussama/oot26-save-editor"

        def with_page(text):
            return repo({"data/key-name-recovery-3.json": {"leads": [[KEY, "Room.Open", "s", "order", "likely"]]},
                         "docs/key-name-recovery-3.md": text,
                         "data/field-reconciliation.json": {"candidates": [{"hash": KEY, "labels": [
                             {"name": "Room.Open", "from": ["save-editor"], "verdict": "holds"}]}]}},
                        rows=[row(1, editor, "flags.json")], projects={editor: project()})
        self.assertIn(("finder not named", editor), gaps(with_page("found by order")))
        self.assertNotIn(("finder not named", editor), gaps(with_page("found by oot26-save-editor")))

    def test_source_without_a_pin_is_an_open_gap(self):
        guide = {"name": "Guide", "url": None, "aliases": ["Guide"], "reason": "web page"}
        r = repo(unpinned=[guide], credits=f"| [one](https://github.com/ann/one) | {SHA[:8]} | MIT |\n| Guide |")
        self.assertEqual((errors(r), gaps(r)), ([], [("no pinned revision", "Guide")]))
        dated = repo(unpinned=[dict(guide, revision="archived 2026-11-08")], credits=f"| [one](https://github.com/ann/one) | {SHA[:8]} | MIT |\n| Guide |")
        self.assertEqual(gaps(dated), [])


class Privacy(unittest.TestCase):
    def test_paths_ids_and_private_words(self):
        text = "ok\n" + "C:" + "/Us" + "ers/someone/x\n" + "t_" + "0123abcd\nSecretName"
        r = repo({"docs/x.md": text})
        self.assertEqual([(p["kind"], p["line"]) for p in audit.privacy(r, ["secretname"]) if p["kind"] != "drive path"],
                         [("user folder", 2), ("task id", 3), ("private word", 4)])

    def test_hidden_save_path_with_variable_is_fine(self):
        self.assertEqual(audit.privacy(repo({"docs/x.md": "%APPDATA%\\emu\\save and `C:` alone"})), [])


class Report(unittest.TestCase):
    def test_check_notices_a_change(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(StringIO()):
            root = Path(folder)
            for name, text in repo().files.items():
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text(text, encoding="utf-8")
            args = ["--root", folder]
            self.assertEqual(audit.main(args), 0)
            first = (root / audit.OUT_JSON).read_bytes()
            self.assertEqual(audit.main(args), 0)
            self.assertEqual((root / audit.OUT_JSON).read_bytes(), first)
            self.assertEqual(audit.main([*args, "--check"]), 0)
            (root / "data/new.json").write_text("[1]", encoding="utf-8")
            self.assertEqual(audit.main([*args, "--check"]), 1)


if __name__ == "__main__":
    unittest.main()
