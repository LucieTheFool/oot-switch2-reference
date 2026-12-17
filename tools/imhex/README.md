# ImHex pattern for the GameData container

`oot_gamedata.hexpat` is our own [ImHex](https://imhex.werwolv.net/) pattern (pattern language, tested with ImHex 1.38.1) for the Switch 2 remake's save files, game build 1.1.1: `progress.sav`, `option.sav`, `caption.sav`, `account.sav` (GameData container, magic `0x01020304`) and the new 1,024-byte `fasttravel.sav` (magic `FTVR`). Layout source: [../../docs/save-format.md](../../docs/save-format.md) and [../../docs/gamedata-container-path.md](../../docs/gamedata-container-path.md). Comparison with the third-party gamedatalib pattern: [../../docs/imhex-pattern.md](../../docs/imhex-pattern.md).

## Use in the GUI

1. Open a `.sav` file in ImHex (File > Open File).
2. Open the Pattern Editor, load `oot_gamedata.hexpat` (File > Import > Pattern file, or paste it), press Run.
3. The first word picks the layout (`0x01020304` container, `FTVR` fast-travel); anything else raises an error.

Pattern tree: `save.gamedata.sections[0..32]` (one per type id, in order), each with `records[]` (`hash`, `raw` = inline value or absolute offset, plus the decoded value/array at that offset). The Bool64 section's record has `keys[]` and the terminating `0`.

## Headless (no GUI)

```
imhex.exe --pl run   FILE.sav tools/imhex/oot_gamedata.hexpat            # exit 0 and no output = evaluated cleanly
imhex.exe --pl format -f json -i FILE.sav -p tools/imhex/oot_gamedata.hexpat -o out.json
```

`-o` refuses an existing file. A progress.sav (about 160 KB, 11,926 records) evaluates in about 4 s.

## Cross-check against save_diff.py

```
python tools/imhex/check_pattern.py --imhex PATH/TO/imhex.exe FILE.sav [FILE.sav ...]
```

Runs the pattern headless, parses the same file with `tools/save_diff.py` (independent reader) and compares section/type order, data start, per-type record counts, hashes, inline values, array counts and contents, Binary sizes and the Bool64 key list. Prints OK/FAIL and counts only, never save values. Needs your own saves; none are in the repo.

## Limits

- The pattern describes layout, not names: hashes are shown raw (resolve with `data/keys/*.json`).
- Empty arrays are shown as `count = 0` with no elements.
- `fasttravel.sav` fields beyond magic/version/count are guesses; see the doc.
