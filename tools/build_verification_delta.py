#!/usr/bin/env python3
"""Build the play checklist from data/verification-delta.json.

The JSON is written by hand and is the only source. This tool checks it, then
writes docs/verification-delta.md and the `checks` part of
data/ingame-results-template.json. Same input, same output.

  python tools/build_verification_delta.py           write both files
  python tools/build_verification_delta.py --check   only report what is wrong or stale
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from save_diff import murmur3_32  # noqa: E402

DATA = "data/verification-delta.json"
DOC = "docs/verification-delta.md"
TEMPLATE = "data/ingame-results-template.json"
MAX_SITTING = 45
SAVES = {"finished": "finished file", "mid-game": "unfinished file", "new-game": "new game"}
TIERS = ("tracker", "safety", "many", "curiosity")
HANDLING = ("check", "runbook", "answered", "not-now", "needs-code", "needs-developer-tool")
WATCH_TYPES = ("Bool", "Int", "UInt", "Int64", "UInt64", "Bool64")


def problems(data, root=ROOT):
    """Everything the plain schema cannot say."""
    out = []
    checks = {c["id"]: c for c in data["checks"]}
    if len(checks) != len(data["checks"]):
        out.append("a check id is used twice")
    questions = [c["question"].casefold() for c in data["checks"]]
    if len(set(questions)) != len(questions):
        out.append("two checks ask the same question")
    placed = [i for s in data["sittings"] for i in s["checks"]]
    if sorted(placed) != sorted(checks):
        out.append("every check must be in exactly one sitting")
    last = max(s["number"] for s in data["sittings"])
    for s in data["sittings"]:
        members = [checks[i] for i in s["checks"] if i in checks]
        minutes = sum(c["minutes"] for c in members)
        if minutes > MAX_SITTING:
            out.append(f"sitting {s['number']}: {minutes} minutes, more than {MAX_SITTING}")
        if len({c["save"] for c in members}) > 1:
            out.append(f"sitting {s['number']}: needs different kinds of save")
        if s["number"] == 1 and len(members) != 5:
            out.append("the first sitting must have five checks")
        if s["number"] != last and any(c["changesGame"] for c in members):
            out.append(f"sitting {s['number']}: a check that changes the game belongs in the last one")
    for c in data["checks"]:
        where = c["id"]
        if not re.fullmatch(r"V\d\d", where):
            out.append(f"{where}: bad id")
        for field in ("steps", "ifRight", "ifWrong", "settles", "docs"):
            if not c[field]:
                out.append(f"{where}: {field} is empty")
        if c["confidence"] == "confirmed":
            out.append(f"{where}: a plan confirms nothing")
        if c["port"] != "any" and not c["portNote"]:
            out.append(f"{where}: says no reason for its port")
        for w in c["watch"]:
            if w["type"] == "Bool64":
                if not re.fullmatch(r"[1-9]\d*", w["key"]) or int(w["key"]) >= 1 << 64:
                    out.append(f"{where}: bad 64-bit key {w['key']}")
            elif not re.fullmatch(r"0x[0-9A-F]{8}", w["key"]):
                out.append(f"{where}: bad key {w['key']}")
            elif w["name"] and int(w["key"], 16) != murmur3_32(w["name"]):
                out.append(f"{where}: {w['name']} is not {w['key']}")
        for target in c["settles"]:
            if not (root / target.split(":")[0]).is_file():
                out.append(f"{where}: no file {target.split(':')[0]}")
        for doc in c["docs"]:
            if not (root / "docs" / doc).is_file():
                out.append(f"{where}: no doc {doc}")
    asked = set()
    for q in data["questions"]:
        where = f"question {q['doc']!r} {q['question'][:40]!r}"
        if not (root / "docs" / q["doc"]).is_file():
            out.append(f"{where}: no such doc")
        if (q["handling"] == "check") != bool(q["checks"]):
            out.append(f"{where}: handling and checks do not fit")
        out += [f"{where}: no check {i}" for i in q["checks"] if i not in checks]
        asked |= set(q["checks"])
    out += [f"{i}: answers no collected question" for i in sorted(set(checks) - asked)]
    return out


def render_check(c):
    head = f"### {c['id']} {c['title']} ({c['minutes']} min)"
    port = "any port" if c["port"] == "any" else f"**{c['port'].capitalize()} only**"
    facts = [SAVES[c["save"]], port]
    if c["bring"]:
        facts.append("bring: " + ", ".join(c["bring"]))
    if c["needsHelper"]:
        facts.append("needs someone who can run scripts")
    lines = [head, "", f"**{c['question']}** {c['why']}", "", "*" + " · ".join(facts) + "*"]
    if c["portNote"]:
        lines += ["", c["portNote"]]
    lines += [""] + [f"{n}. {s}" for n, s in enumerate(c["steps"], 1)] + [""]
    lines += ["- **If we are right:** " + " ".join(c["ifRight"])]
    lines += ["- **If we are wrong:** " + " ".join(c["ifWrong"])]
    links = " · ".join(f"[{d[:-3]}]({d})" for d in c["docs"])
    step = f" · replaces or adds to runbook step {c['runbookStep']}" if c["runbookStep"] else ""
    lines += [f"- **Settles:** {'; '.join(c['settles'])}. Read more: {links}{step}", ""]
    return lines


def render_doc(data):
    checks = {c["id"]: c for c in data["checks"]}
    minutes = {s["number"]: sum(checks[i]["minutes"] for i in s["checks"]) for s in data["sittings"]}
    out = [
        "# What to check in the game, most useful first", "",
        "[Machine-readable](../data/verification-delta.json) · build 1.1.1 (E0F3CCFA…) · a plan: nothing here was seen in the running game.", "",
        f"**{len(checks)} checks in {len(data['sittings'])} sittings. Start with sitting 1: five checks, {minutes[1]} minutes, on a finished file, on any port.** "
        "Stop after any check; each one counts by itself.", "",
        "| Sitting | Checks | Minutes | You need |", "|---|---|---:|---|"]
    for s in data["sittings"]:
        out.append(f"| {s['number']}. {s['title']} | {s['checks'][0]}" + (f" to {s['checks'][-1]}" if len(s["checks"]) > 1 else "")
                   + f" | {minutes[s['number']]} | {s['file']} |")
    out += [
        "", "Minutes are estimated from the steps; nobody has timed them. Order: first what changes a tracker's result or a player's safety, then what settles many records, last curiosities.", "",
        "## Before you start (once)", "",
        "1. Copy your whole save folder somewhere safe. Use a slot you do not mind changing.",
        "2. Open PowerShell in this repository's folder and say where the saves are and where the copies go (outside the repository):", "",
        "```", '$env:CHECK_FROM = "<your game folder>\\profile"', '$env:CHECK_TO = "<a folder for this session>"', "```", "",
        "   Rekarina: the `profile` folder. Hookshot and Longshot: the `save` folder in the game folder.",
        "3. Copy [ingame-results-template.json](../data/ingame-results-template.json) into the session folder. Your answers go there.", "",
        "## How every check works", "",
        "Save in the game, then copy that save under a name. `take v01-a` in the steps means:", "",
        "```", "python tools/check_saves.py take v01-a", "```", "",
        "It takes the newest save, prints which one, and warns if it is old. Afterwards compare; a `*` marks what changed:", "",
        "```", "python tools/check_saves.py show V01 v01-a v01-b", "```", "",
        "Do only what the step says between two saves. This only reads saves, so it does not depend on the port's version. "
        "The live memory reader is not needed: its layout was confirmed on Rekarina 1.2.1 only.", "",
        "**To report a check:** in your copy of the template, find its id under `checks`. Set `status` (done, skipped, failed) and `verdict` "
        "(confirmed, refuted, inconclusive), write what you saw in `seen`, and paste the `show` output into `values`. Say which port and version. Share that file, not the saves.", "",
        "What is already known about each check is in the data file (`knownSoFar`).", ""]
    for s in data["sittings"]:
        out += [f"## Sitting {s['number']}: {s['title']} ({minutes[s['number']]} min)", "", f"You need {s['file']}.", ""]
        for i in s["checks"]:
            out += render_check(checks[i])
    n = {h: sum(q["handling"] == h for q in data["questions"]) for h in HANDLING}
    out += ["## Questions that are not here", "",
            f"{len(data['questions'])} questions were collected from the docs, doubles removed; {n['check']} are covered above. "
            f"The rest are listed with a reason under `questions` in the data file: {n['needs-code']} need the program read instead of played, "
            f"{n['needs-developer-tool']} a developer's tool, {n['runbook']} stay in the [runbook](ingame-runbook.md), "
            f"{n['answered']} are answered, {n['not-now']} cost more time than they are worth now."]
    out += ["", "## Change this page", "",
            "Edit the JSON, then run `python tools/build_verification_delta.py`. It writes this page and the `checks` part of the results template.", ""]
    return "\n".join(out)


def template_checks(data):
    sitting = {i: s["number"] for s in data["sittings"] for i in s["checks"]}
    return [{"id": c["id"], "title": c["title"], "sitting": sitting[c["id"]], "status": "pending", "verdict": None,
             "port": None, "portVersion": None, "expected": c["ifRight"], "disproves": c["ifWrong"],
             "seen": None, "values": None, "files": [], "notes": None} for c in data["checks"]]


def render_template(template, data):
    template = dict(template)
    template["checks"] = template_checks(data)
    return json.dumps(template, ensure_ascii=False, indent=1) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    data = json.loads((ROOT / DATA).read_text(encoding="utf8"))
    bad = problems(data)
    template = json.loads((ROOT / TEMPLATE).read_text(encoding="utf8"))
    for name, text in ((DOC, render_doc(data)), (TEMPLATE, render_template(template, data))):
        path = ROOT / name
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf8") != text:
                bad.append(f"{name} is stale: run this tool without --check")
        elif not bad:
            path.write_text(text, encoding="utf8", newline="\n")
    for line in bad:
        print("FAIL " + line)
    if not bad:
        print(f"ok   {len(data['checks'])} checks, {len(data['sittings'])} sittings, {len(data['questions'])} questions")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
