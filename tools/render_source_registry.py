#!/usr/bin/env python3
"""Render data/source-registry.json into docs/source-registry.md.

The registry (tools/build_source_registry.py) is the factual index; this tool
turns it into the deterministic, human-readable project/source list that
CREDITS.md links to. The Markdown carries, per project:

  * the author handle and repository, scope, known licence terms and a link
    to the licence/notice file at the pinned revision when one was read,
  * the build mapping when the pinned revision was mapped to a release,
  * the consulted-only caveat when no findings were landed from the project,
  * one table row per pinned file: citation number, file link (permalink),
    pinned revision, commit date, evidence kind, and stated notes,
  * shared-origin pointers so mirrors never read as independent
    confirmation.

Nothing is copied from upstream sources: the document is generated from the
registry's own fields, and unknown facts stay absent (link-only), never
guessed. Output is deterministic -- projects sorted by key, files sorted by
citation number, no timestamps -- so two runs over the same registry agree
byte for byte.

Stdlib only. Usage: python3 tools/render_source_registry.py [--in PATH]
                                            [--out PATH]
       (defaults: --in data/source-registry.json,
                 --out docs/source-registry.md, relative to the repo root)
"""
import argparse
import json
import os
import sys

REGEN_COMMAND = "python3 tools/render_source_registry.py"


def _cell(text):
    """Escape a value for a Markdown table cell."""
    if text is None:
        return ""
    return str(text).replace("|", "\\|")


def _licence_links(rows):
    """Licence/notice file rows of one project, keyed by upper basename."""
    out = []
    for row in rows:
        base = os.path.basename(row["path"]).upper()
        if row["evidenceType"] == "licence" or base.startswith(
            ("LICENSE", "LICENCE", "COPYING", "NOTICE")
        ):
            out.append(row)
    return sorted(out, key=lambda r: r["citation"])


def _short(commit):
    return commit[:8] if commit else ""


def _project_block(key, meta, proj, rows):
    lines = []
    handle = proj.get("handle") or key.split("/")[0]
    lines.append("### {} -- {} (`{}`)".format(proj["name"], handle, key))
    lines.append("")

    # Status: findings used vs consulted only.
    if proj.get("findingsUsed"):
        lines.append("Findings from this project are used in this reference; "
                     "each doc and data file carries its own pin.")
    else:
        lines.append("*Consulted only:* read during the source review, with no "
                     "findings landed as reference facts yet. Credited so the "
                     "credit survives mirrors of this page.*")
    lines.append("")

    if proj.get("scope"):
        lines.append("- Scope: {}".format(proj["scope"]))
    licence = proj.get("license")
    lic_rows = _licence_links(rows)
    if licence:
        if lic_rows:
            links = ", ".join(
                "[{}]({})".format(_cell(r["path"]), r["permalink"])
                for r in lic_rows
            )
            lines.append("- Licence: {} ({})".format(licence, links))
        else:
            lines.append("- Licence: {} (no licence file row in the pinned "
                         "set; see the repository at the pinned revision)".format(
                             licence))
    else:
        lines.append("- Licence: no licence grant found at the pinned revision")
    if proj.get("useRestriction"):
        lines.append("- Terms: {}".format(proj["useRestriction"]))
    if proj.get("build"):
        lines.append("- Build: {}".format(proj["build"]))
    else:
        lines.append("- Build: the pinned revision is not mapped to a release "
                     "or data version")
    lines.append("")

    lines.append("Pinned files ({} citation{}):".format(
        len(rows), "" if len(rows) == 1 else "s"))
    lines.append("")
    lines.append("| # | File | Pinned revision | Commit date | Evidence "
                 "| Notes |")
    lines.append("|---|------|-----------------|-------------|"
                 "----------|-------|")
    for row in rows:
        note = _cell(row.get("notes"))
        if row.get("sharedOrigin") is not None:
            mirror = ("Mirrors citation {} -- same content as the origin row, "
                      "not an independent confirmation.".format(
                          row["sharedOrigin"]))
            note = (note + " " if note else "") + mirror
        lines.append("| {} | [{}]({}) | [`{}`]({}) | {} | {} | {} |".format(
            row["citation"],
            _cell(row["path"]),
            row["permalink"],
            _short(row["commit"]),
            "{}/tree/{}".format(row["permalink"].rsplit("/blob/", 1)[0],
                                row["commit"]),
            _cell(row.get("commitDate")),
            _cell(row["evidenceType"]),
            note,
        ))
    lines.append("")
    return lines


def render(doc):
    """Render a registry document to Markdown (deterministic, no timestamps)."""
    meta = doc["meta"]
    projects = doc["projects"]
    rows = doc["rows"]
    lines = []

    lines.append("# Source registry")
    lines.append("")
    lines.append("Generated by `{}` from `data/source-registry.json`; do not "
                 "edit by hand. Regenerate with:".format(REGEN_COMMAND))
    lines.append("")
    lines.append("```")
    lines.append(REGEN_COMMAND)
    lines.append("```")
    lines.append("")
    lines.append("This is the deterministic project/source list behind "
                 "[CREDITS.md](../CREDITS.md): every external file this "
                 "reference's community source review cites, pinned to the "
                 "exact revision and path that was read. It covers the "
                 "vanilla Switch 2 remake only. Facts are documented, never "
                 "copied: no code, game files, assets or extracted text is "
                 "taken from these sources, and each project keeps its own "
                 "licence terms as stated at the pinned revision. Where a "
                 "fact is unknown it is left as a link, not guessed.")
    lines.append("")

    excl = meta.get("exclusions", {})
    lines.append("## Exclusions")
    lines.append("")
    self_rows = excl.get("selfRows", 0)
    reasons = excl.get("nonRemakeReasons", {})
    non_remake_rows = excl.get("nonRemakeRows", 0)
    total = meta.get("totalInputRows")
    if total is None:
        total = (meta.get("includedRows", len(rows)) + self_rows
                 + non_remake_rows)
    lines.append("The citation index has {} rows in total. {} rows are listed "
                 "below; {} rows are excluded:".format(
                     total,
                     meta.get("includedRows", len(rows)),
                     meta.get("excludedRows", self_rows + non_remake_rows)))
    lines.append("")
    lines.append("- This repository's own rows: {} (counted as self, not "
                 "credited as external sources).".format(self_rows))
    if reasons:
        lines.append("- N64-era sources: {} rows across {} repositories, "
                     "consulted for naming, expected relationships and tests "
                     "only -- not remake IDs, offsets or numeric balance:".format(
                         non_remake_rows, len(reasons)))
        for repo in sorted(reasons):
            lines.append("  - `{}`: {}".format(repo, reasons[repo]))
    else:
        lines.append("- No N64-era sources were excluded from this index.")
    lines.append("")

    lines.append("## Projects")
    lines.append("")
    lines.append("Projects are listed by repository key; each project's files "
                 "are listed by citation number. A row whose notes point at "
                 "another citation mirrors that row's content and is not "
                 "independent confirmation.")
    lines.append("")
    by_project = {}
    for row in rows:
        by_project.setdefault(row["project"], []).append(row)
    for key in sorted(by_project):
        if key not in projects:
            raise ValueError("row references unknown project {!r}".format(key))
        proj_rows = sorted(by_project[key], key=lambda r: r["citation"])
        lines.extend(_project_block(key, meta, projects[key], proj_rows))

    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser.add_argument("--in", dest="inp",
                        default=os.path.join(root, "data",
                                             "source-registry.json"))
    parser.add_argument("--out",
                        default=os.path.join(root, "docs",
                                             "source-registry.md"))
    args = parser.parse_args(argv)
    with open(args.inp, encoding="utf-8") as fh:
        doc = json.load(fh)
    text = render(doc)
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print("wrote {} ({} projects, {} rows)".format(
        args.out, len(doc.get("projects", {})), len(doc.get("rows", []))))
    return 0


if __name__ == "__main__":
    sys.exit(main())