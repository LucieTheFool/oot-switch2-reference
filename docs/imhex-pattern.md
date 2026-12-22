# ImHex pattern for the GameData container

Game build 1.1.1. Pattern: [../tools/imhex/oot_gamedata.hexpat](../tools/imhex/oot_gamedata.hexpat) (our own, written from [save-format.md](save-format.md) and [gamedata-container-path.md](gamedata-container-path.md)); usage: [../tools/imhex/README.md](../tools/imhex/README.md). Compared with the MIT-licensed `misc/gamedata.hexpat` of McSpazzy/gamedatalib; nothing was copied from it.

## Verification

- ImHex 1.38.1 evaluates patterns headless: `imhex.exe --pl run|format ...` (the `imhex-gui.exe` has no such switch; `imhex.exe` is the CLI front end). — confirmed
- `tools/imhex/check_pattern.py` runs the pattern and compares its output with `tools/save_diff.py`'s independent parser: 33 sections in type-id order, data start word, record counts and hashes per type, inline values, array counts and contents, Binary sizes, Bool64 kind hash and key list. Result on 9 private saves (account, option, caption, 3 progress from two sets plus one more slot, 2 fasttravel): all OK, no layout warnings. — confirmed (same author on both sides for the layout; values are read from the real bytes by two code paths)
- The gamedatalib pattern evaluates without error on account, option and progress, and fails on `fasttravel.sav` ("Array expanded past end of the data"). Its per-type entry counts equal ours plus one separator each. — confirmed

## Field comparison (ours vs gamedatalib)

| Item | Ours | gamedatalib | Result |
|---|---|---|---|
| Magic / version word / data start | u32 ×3 at 0/4/8; version not interpreted | same three words; version commented as the GameDataList revision | agree on offsets; **differ on meaning of the version word** (ours: init parameter `0x002D80EB`, not the list revision; likely) |
| Header end | zero bytes to 0x1F; the `{0,0}` at 0x20 is the Bool section separator | aligns to 0x20, then reads `{0, Bool}` as an ordinary entry | agree on layout |
| Section order / separator | `{0, type id}`, 33 sections in id order 0..32 | same (`mCurrentStruct` state machine; one array per type) | agree |
| Record | `{hash, value-or-offset}`, 8 bytes | same | agree |
| Inline types | Bool (1 byte used, 3 unused), Int, Float, Enum, UInt | same | agree |
| Offset types | absolute file offset to value | same | agree |
| Array | u32 count, elements right after, no padding | same | agree |
| Vector2 / Vector3 | 8 / 12 bytes | same | agree |
| String16/32/64 | fixed 16/32/64 bytes | same | agree |
| WString16/32/64 | 32/64/128 bytes (UTF-16, N chars) | N chars (`size*2` bytes) | agree |
| Binary | u32 size + bytes, no padding | same | agree |
| BinaryArray | u32 count, then per element u32 size + bytes | same | agree |
| Int64 / UInt64 (+Array) | 8-byte values, array count u32 first | same | agree |
| **BoolArray** | u32 bit count, then `ceil(n/32)` u32 words (bit i = word i>>5, bit i&31) | `max(4, n/8)` bytes | **differ for n > 32** (e.g. n=33: ours 8 bytes, theirs 4; n=40: 8 vs 5). Identical for every BoolArray in our saves (all n ≤ 10). Ours matches `save_diff.py` and the writer layout noted in save-format.md; whether a key with n > 32 exists is unknown — open |
| Bool64bitKey record | `hash` = file kind hash, offset 0 = none; list of ascending u64 keys to EOF; the final `0` terminator is shown separately | same offset logic; list stops at the first 0 (terminator not shown) | agree; ours also shows the terminator |
| Record-table end | taken from header data start; section loop `while($ < data_start)` | last array loops `while($ < save_data_offset)` | agree |
| Unknown type id | falls to an empty `(_)` branch | `padding[4]` | agree in spirit (game skips to next separator; likely) |
| `fasttravel.sav` (`FTVR`, 1,024 B) | separate struct: magic, version (1), count (0 or 2), count×u32, zero rest | not supported | **new** |
| Pattern tree | `sections[type].records[]` with decoded value next to each record | flat arrays per type; offset and value nested | different shape, same data |
| Headline difference in method | types in `Record<T>` template, layout dispatch on first word | global state variable set by separator | presentational |

## fasttravel.sav (new in build 1.1.1 saves)

| Offset | Field | Value in samples | Confidence |
|---|---|---|---|
| 0x00 | magic `FTVR` (`0x52565446` as u32) | all 3 files | confirmed |
| 0x04 | u32 version | 1 | likely (always 1) |
| 0x08 | u32 count | 2 (two files), 0 (one file) | guess (name inferred; only two values seen) |
| 0x0C | 8 bytes when count is 2, otherwise 0 | two u32 words; the 8 bytes are identical in the two count-2 files | guess; could be one u64 or two u32 |
| 0x14..0x3FF | zero | zero in all 3 files | confirmed (3 files) |

Total size 1,024 bytes in all 3 files — confirmed. It has no GameData magic, record table or kind hash, so it is not read by the container parser; its reader was not located (open follow-up, needs Ghidra).

## Suggested README / CHANGELOG lines

- README row: `| [docs/imhex-pattern.md](docs/imhex-pattern.md) | ImHex pattern for all GameData saves + fasttravel.sav (headless-verified against save_diff), field comparison with gamedatalib |`
- CHANGELOG: `Added tools/imhex/oot_gamedata.hexpat (own ImHex pattern for progress/option/caption/account and the FTVR fast-travel file), tools/imhex/check_pattern.py and docs/imhex-pattern.md.`

**Versions read:** [McSpazzy/gamedatalib](https://github.com/McSpazzy/gamedatalib/tree/7a285d63a281819b3a51568eb5ef1c68fee959fc) at `7a285d63`. That version was worked out from dates afterwards.
