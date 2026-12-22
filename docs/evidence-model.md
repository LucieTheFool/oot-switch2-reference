# Evidence model: shared schemas, exact identifiers and provenance rules

How this reference decides what a fact is: which build it was seen on, where it
came from, how far it has been checked, and how competing sources are kept.
Three stdlib tools implement it; no game data is required to run any of them.

- `schemas/evidence-record.schema.json` — the provenance record schema (shared; no `data/` file conforms to it yet, so `tools/validate.py` skips it and the existing data files stay compatible).
- `tools/evidence.py` — semantic checks the JSON Schema cannot express, linked against `data/source-registry.json`. Usage: `python3 tools/evidence.py <evidence.json>`.
- `tools/normalize_id.py` — lossless normalisation of unsigned identifier spellings. Usage: `python3 tools/normalize_id.py <id-text>`; import `parse_id()` for values.
- Synthetic tests: `python3 -m unittest test_evidence test_normalize_id` (run from `tools/`; no upstream clones needed).

## Record axes (observation vs interpretation)

One evidence record stands for one claim and keeps three independent axes:

| Axis | Values | Meaning |
|---|---|---|
| `origin` | `own`, `community`, `combined` | Where the claim came from: found locally here, reported by an external source, or externally reported and independently confirmed locally. |
| `verification` | `unverified`, `locally-confirmed`, `upstream-confirmed` | How far it has been checked, independent of origin. Observation (a save diff, a live read, a reproduction) lands as `locally-confirmed`; a statement compared against a pinned source is `upstream-confirmed`. Interpretation never promotes a record past what was observed. |
| `contributor.role` | `maintainer`, `community`, `tool` | Who is credited, separate from origin: a maintainer can record a community claim; a tool can emit an own finding. |

A record is an observation until checked further; `origin=combined` is the one
cross-axis rule (`tools/evidence.py` enforces it): a community claim confirmed
locally must carry `verification=locally-confirmed`.

## Entity keys: exact identifiers

Save data spells the same unsigned ID several ways: fixed-width hex strings
(uppercase or lowercase, `0x`/`0X`, inner underscores), plain decimal text, and
JSON ints — including 64-bit keys above 2^53, which survive only as exact
integers. `tools/normalize_id.py` normalises all of those spellings losslessly:

- the exact value as a Python `int`, the raw spelling kept verbatim (`raw`), a width class (32 or 64, decided by value so the ranges never collide) and a canonical zero-padded lowercase hex form;
- rejects floats, bools, negatives and u64 overflow with `IdError` — no silent rounding through binary floating point;
- alias spellings of one ID normalise to one value and one canonical hex; round-trips are tested, including 0, 2^64−1, values above 2^53 and leading-zero notations.

## Source references and conflict history

Every `sources[]` entry pins one row of `data/source-registry.json`
(citation, project, full 40-hex commit, path, permalink) plus a `buildTag`
(the remake build the reference was observed on; `null` = unknown, the
registry row's build stays the authority) and a `credit` (`upstream` = origin
of the fact, `independent` = re-derivation). `tools/evidence.py` rejects
unknown citations and pin drift, and requires:

- **conflict history**: sources carrying different non-null build tags must
  have the conflict recorded as a `disagreement` (which must reference the
  record's own citations, with a `resolution` or `null` while open). Competing
  evidence is kept, never overwritten;
- **upstream credit after confirmation**: a confirmed record citing a registry
  mirror (`sharedOrigin`) must keep `credit=upstream` and also cite the
  mirror's origin row — a duplicate never counts as independent confirmation;
- **explicit legacy gaps**: a record with no pinned reference must declare a
  `legacyGaps` entry, so missing provenance is visible instead of assumed
  original discovery.

## Backwards compatibility

The schema is additive and optional: existing `data/*.json` files keep their
current schemas and all pass `python3 tools/validate.py` unchanged. No bulk migration was performed; evidence records are adopted file by
file as facts are re-verified. The legacy `confidence` levels in
[README.md](../README.md#confidence-levels) describe how far a fact was
checked and remain the doc-level vocabulary; the evidence model records the
same distinction plus provenance, machine-readably.

## Attribution across all files

`tools/build_coverage_audit.py` applies the same rules to every page and data file, also
those without evidence records. It stops when a cited commit or file is not in the source
registry, when a project has no row in [CREDITS.md](../CREDITS.md), and when a copy is cited
without its original. It lists sources without a pinned revision and community findings
that stand in our tables without their finder. Report: [coverage-audit.md](coverage-audit.md).

## Tests

`tools/test_evidence.py` (21 tests) and `tools/test_normalize_id.py` (16
tests) are synthetic — tiny in-memory registries and records, plus linkage
checks against the committed registry. They cover the required cases: a
community discovery later confirmed in game (`combined`), a mixed-origin
record, a missing reference, conflicting builds without a disagreement, a
dropped-credit mirror, and identifier round-trips above 2^53.