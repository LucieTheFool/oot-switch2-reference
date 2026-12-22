#!/usr/bin/env python3
"""Validate data/source-registry.json (lineage, licence gaps, duplicate pins).

Focused checks on top of the JSON schema (tools/validate.py covers shapes):

  * missing licence is link-only -- a project with no licence grant must say
    so in its use restriction, and no row may claim more than the project
    entry states (row-level scope/useRestriction stay null = link-only),
  * malformed or stale pins -- commit must be a full 40-char hex sha, the
    permalink must carry that sha and resolve back to the row's path (after
    URL-decoding), and the commit date must be a real, non-future ISO date,
  * duplicate rows -- repeated citation numbers and repeated
    (project, commit, path) pins,
  * shared origin -- every documented mirror/shared-content group must be
    fully present, and each non-origin row must carry a sharedOrigin pointer
    to the origin citation: mirrors are not independent confirmations and
    must keep the upstream's credit.

check_registry(doc, today=None) is pure and returns a list of error strings;
tests import it directly. main() validates the committed registry and exits
non-zero on any error.

Stdlib only. Usage: python3 tools/check_source_registry.py
"""
import json
import os
import re
import sys
import urllib.parse
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_source_registry import SHARED_ORIGINS

COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ROW_FIELDS = ("citation", "project", "commit", "commitDate", "path",
              "permalink", "evidenceType", "build", "scope",
              "useRestriction", "notes", "sharedOrigin")


def _permalink_resolves(row):
    """True when the permalink carries the pinned sha and decodes to the row path."""
    p = row.get("permalink", "")
    if not p.startswith("https://"):
        return False
    m = re.search(r"/(?:blob|tree|src/commit)/" + re.escape(row.get("commit", "")) + r"/(.+)$", p)
    if not m:
        return False
    return urllib.parse.unquote(m.group(1)) == row.get("path")


def check_registry(doc, today=None):
    """Return a list of human-readable errors; empty list means the registry is sound."""
    today = today or date.today()
    errs = []
    rows = doc.get("rows", [])
    projects = doc.get("projects", {})
    meta = doc.get("meta", {})

    # -- meta reconciliation -------------------------------------------------
    if meta.get("includedRows") != len(rows):
        errs.append(f"meta.includedRows {meta.get('includedRows')} != {len(rows)} rows")
    excl = meta.get("exclusions", {})
    if meta.get("totalInputRows") != meta.get("includedRows", 0) + meta.get("excludedRows", 0):
        errs.append("meta: totalInputRows != includedRows + excludedRows")
    if excl.get("selfRows", 0) + excl.get("nonRemakeRows", 0) != meta.get("excludedRows", 0):
        errs.append("meta.exclusions: selfRows + nonRemakeRows != excludedRows")
    if sum(excl.get("nonRemakeRepositories", {}).values()) != excl.get("nonRemakeRows", 0):
        errs.append("meta.exclusions: per-repository counts do not sum to nonRemakeRows")

    # -- shared-origin groups listed in meta must match the documented ones ---
    present_all = {r.get("citation") for r in rows}
    expected_groups = sorted(sorted(k) for k in SHARED_ORIGINS if set(k) <= present_all)
    listed_groups = [sorted(g) for g in meta.get("sharedOriginGroups", [])]
    if sorted(listed_groups) != expected_groups:
        errs.append(f"meta.sharedOriginGroups {listed_groups} != documented groups {expected_groups}")

    # -- projects: missing licence must be link-only -------------------------
    used = {r.get("project") for r in rows}
    for key in sorted(projects):
        p = projects[key]
        if key not in used:
            errs.append(f"projects.{key}: entry not referenced by any row (stale)")
        if not p.get("useRestriction"):
            errs.append(f"projects.{key}: empty useRestriction")
        if p.get("license") is None and not p.get("useRestriction"):
            errs.append(f"projects.{key}: no licence grant must be stated as link-only in useRestriction")
        for field in ("name", "handle", "scope"):
            if not isinstance(p.get(field), str) or not p.get(field):
                errs.append(f"projects.{key}.{field}: must be a non-empty string")

    # -- sources without a commit: the gap must be stated, not hidden ---------
    for i, u in enumerate(doc.get("unpinned", [])):
        for field in ("name", "usedFor", "reason"):
            if not isinstance(u.get(field), str) or not u.get(field):
                errs.append(f"unpinned[{i}].{field}: must be a non-empty string")
        if not u.get("aliases"):
            errs.append(f"unpinned[{i}]: needs at least one alias to be found by")

    # -- rows -----------------------------------------------------------------
    by_citation = {}
    pins = {}
    prev_citation = None
    for i, r in enumerate(rows):
        cit = r.get("citation")
        where = f"rows[{i}]" + (f" (citation {cit})" if cit is not None else "")
        for field in ROW_FIELDS:
            if field not in r:
                errs.append(f"{where}: missing field {field}")
        if not isinstance(cit, int) or isinstance(cit, bool) or cit < 1:
            errs.append(f"{where}: citation must be a positive integer")
            continue
        if cit in by_citation:
            errs.append(f"{where}: duplicate citation (also citation {by_citation[cit]})")
            continue
        by_citation[cit] = cit
        if prev_citation is not None and cit < prev_citation:
            errs.append(f"{where}: rows not sorted by citation")
        prev_citation = cit

        if r.get("project") not in projects:
            errs.append(f"{where}: unknown project {r.get('project')!r}")

        commit = r.get("commit", "")
        if not COMMIT_RE.match(commit):
            errs.append(f"{where}: malformed pin: commit {commit!r} is not a 40-char hex sha")
        if not _permalink_resolves(r):
            errs.append(f"{where}: malformed pin: permalink does not carry the commit and resolve to the path")

        d = r.get("commitDate", "")
        try:
            cd = date.fromisoformat(d)
            if cd > today:
                errs.append(f"{where}: stale pin: commit date {d} is in the future")
        except ValueError:
            errs.append(f"{where}: malformed pin: commit date {d!r} is not ISO YYYY-MM-DD")

        path = r.get("path", "")
        if (not path or path.startswith("/") or path.startswith("\\")
                or ".." in path.split("/") or "\\" in path):
            errs.append(f"{where}: malformed path {path!r}")

        # link-only: row-level scope/useRestriction are project-level facts
        if r.get("scope") is not None or r.get("useRestriction") is not None:
            errs.append(f"{where}: row-level scope/useRestriction must stay null (link-only); "
                        "licence and restrictions live in the project entry")

        pin = (r.get("project"), commit, path)
        if pin in pins:
            errs.append(f"{where}: duplicate pin (project/commit/path already cited as {pins[pin]})")
        else:
            pins[pin] = cit

    # -- shared origin: mirrors are not independent confirmations ------------
    for group in sorted(sorted(k) for k in SHARED_ORIGINS):
        members = sorted(group)
        present = [c for c in members if c in by_citation]
        if not present:
            continue
        if len(present) != len(members):
            errs.append(f"shared-origin group {members}: partially present (missing {sorted(set(members) - set(present))})")
            continue
        entry = next(v for k, v in SHARED_ORIGINS.items() if set(k) == set(group))
        origin = entry["origin"]
        for c in members:
            r = next(x for x in rows if x.get("citation") == c)
            so = r.get("sharedOrigin")
            if c == origin:
                if so is not None:
                    errs.append(f"citation {c}: origin row must not carry a sharedOrigin pointer")
            elif so != origin:
                errs.append(f"citation {c}: mirror of origin {origin} must carry sharedOrigin={origin} (got {so!r})")
            elif not (r.get("notes") or "").strip():
                errs.append(f"citation {c}: mirror row must keep the upstream credit in notes")

    # -- sharedOrigin pointers on rows outside documented groups -------------
    documented = set()
    for k in SHARED_ORIGINS:
        documented.update(k)
    for r in rows:
        so = r.get("sharedOrigin")
        cit = r.get("citation")
        if so is None:
            continue
        if cit in documented:
            continue
        if so not in by_citation or so == cit:
            errs.append(f"citation {cit}: sharedOrigin {so} does not point at another existing row")

    return errs


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(root, "data", "source-registry.json")
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    errs = check_registry(doc)
    for e in errs:
        print("FAIL " + e)
    if errs:
        print(f"{len(errs)} error(s)")
        return 1
    print(f"ok: {len(doc['rows'])} rows, {len(doc['projects'])} projects, "
          f"{len(SHARED_ORIGINS)} shared-origin groups reconciled")
    return 0


if __name__ == "__main__":
    sys.exit(main())