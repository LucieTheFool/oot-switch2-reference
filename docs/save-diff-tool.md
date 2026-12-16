# Save diff tool

`tools/save_diff.py` compares two saves of the same kind (progress, caption, option, account) and prints a proposed evidence block per changed key. Pure Python standard library, no network; build 1.1.1 container layout from [save-format.md](save-format.md).

```
python tools/save_diff.py BEFORE.sav AFTER.sav [--names names.tsv] [--action "what you did"] [--json]
```

Take BEFORE, do exactly one thing in game, save, take AFTER. The fewer unrelated actions in between, the stronger the evidence.

## What it diffs

| Type | Compared as |
|---|---|
| Bool, Int, UInt, Enum, Float, Int64, UInt64, Vector2/3, String/WString | value (floats by bit pattern) |
| Arrays (Bool, Int, Float, Enum, UInt, Int64, UInt64, Vector, String, Binary) | whole array plus the changed elements by index |
| Binary | size + first 16 hex chars of SHA-256 (contents are never printed) |
| Bool64bitKey list | keys set / cleared (set difference) |

Keys present in only one file are reported as added or removed. Different file kinds are refused (exit 2). Layout oddities (gaps in the data chain, trailing bytes) are printed as warnings.

## Name resolution

First match wins, and a named entry is never overwritten by a lead:

1. `data/keys/*.json`: name, type, confidence, meaning.
2. `data/key-name-leads.json`: Murmur3 leads, `likely`.
3. `--names`: an optional private tsv. Use a `name` column (header row) or one name per line; each name is hashed with Murmur3 x86_32 seed 0 and reported as `likely`. The file is only read; keep it out of the repo.
4. 64-bit flag keys: `data/keys64.json` (label, drives, confidence).

Unknown keys print as `unknown`. Nothing a diff shows is a name; a name needs its own evidence.

## Output

Text: one block per changed key (key, type, name and source, existing confidence, before -> after, changed elements, evidence line). `--json` gives the same data (`counts`, `warnings`, `changes`, `bool64Changes`).

The evidence line is a template: `Confirmed by save diff, build 1.1.1: <key> (<name>) <type> <before> -> <after> after <ACTION> (... only this action in between: <yes/no>; other keys changed: <N>)`. Fill the placeholders by hand. Only keep the word "Confirmed" if the diff was clean (one action, few other changes); otherwise use `likely`. Set `--action` to pre-fill the action.

## Tests

`python tools/test_save_diff.py` builds tiny synthetic containers in memory (no real saves, no game content).
