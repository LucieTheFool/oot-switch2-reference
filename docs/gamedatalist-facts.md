# The game's own key list (GameDataList) — facts from build 1.1.1

Machine-readable summary: [data/gamedatalist-facts.json](../data/gamedatalist-facts.json) (schema: `schemas/gamedatalist-facts.schema.json`). Gap tool: `tools/gamedatalist_gap.py`.

**Source:** the key list shipped in the game's own data (`GameData/GameDataList.Product.110`, compressed), read on the maintainer's own install of build `E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348` (1.1.1). Confidence: **confirmed** for everything below (read from the game's own file, cross-checked against our save-derived keys). The file itself and the full per-key table are private and not published; only counts and formats are.

## Key finding: hashes only, no names

The file stores **no key names**. Every entry carries a hash and its metadata. The only strings in it are enum member names (and a few string defaults). Names must still come from outside (Murmur3 x86-32, seed 0, of a candidate name; a match is exact). Hash-checking our 881 named reference keys against their names: 0 mismatches. Of the 14031 keys we lack, 3998 hash-match a name from the randomizer's list or an enum/default string in the file (likely, name-only evidence).

## Format

| Part | Fact |
|---|---|
| Container | BYML version 7, **big-endian** (magic `BY`), then zstd with one of the game's dictionaries (the dictionary is picked by the frame's dictionary id) |
| Root | map with `Data` and `MetaData` |
| `Data` | map: type name -> array of entries, 26 types |
| Entry (all types) | `Hash`, `ResetTypeValue`, `SaveFileIndex`; most also `DefaultValue` |
| Arrays | add `OriginalSize`, `TotalSize` (element count of the stored array) |
| Enum / EnumArray | add `RawValues` (member names) and, for arrays, `Values` (member hashes); the enum default is a member hash |
| Struct | `DefaultValue` is a list of `{Hash, Value}` member pairs (member hash -> default value hash) |
| BoolExp | `Values` is a list of `[opcode, operand]` pairs (opcodes 0..19 seen); no default, never saved |
| Bool64bitKey | 64-bit `Hash` and an `ExtraByte`; no default; always save file 0 |
| Hash width | all types except Bool64bitKey use 32-bit hashes, no collisions among them |

`MetaData`: format version 1; four save files, directories `slot_%02d/progress.sav`, `option.sav`, `slot_%02d/caption.sav`, `account.sav`; per-file data sizes [703884, 44660, 42356, 320]; per-file offsets [95704, 672, 672, 320]; whole-data size 842876 at offset 106216; save-type hashes 0xA3DB7114, 0xA60BA395, 0x26F3523B, 0xBE9F04BD. `SaveFileIndex` 0..3 indexes these arrays (0 = per-slot progress, 1 = option, 2 = per-slot caption, 3 = account, by directory order); -1 = not saved. Reset type is a raw integer (values and counts per type in the JSON); meaning of each value: not yet determined.

## Counts

Total 26654 entries: 14997 with 32-bit hashes, 11657 Bool64bitKey.

| Type | Entries | Top reset values (value:count) | Save file (index:count) |
|---|---|---|---|
| Binary | 11 | 8:10, 0:1 | -1:1, 0:3, 1:6, 2:1 |
| BinaryArray | 2 | 8:2 | 0:2 |
| Bool | 11292 | 8:9784, 9:473, 24:342, 1:174 | -1:1037, 0:10212, 1:14, 2:27, 3:2 |
| Bool64bitKey | 11657 | 24:6727, 88:2444, 280:1911, 25:575 | 0:11657 |
| BoolArray | 13 | 8:9, 1:3, 9:1 | -1:7, 0:6 |
| BoolExp | 884 | 0:480, 8:404 | -1:884 |
| Enum | 130 | 8:96, 9:20, 4:8, 0:5 | -1:21, 0:101, 1:8 |
| EnumArray | 14 | 8:14 | 0:14 |
| Float | 89 | 32:50, 8:37, 0:1, 9:1 | -1:12, 0:76, 2:1 |
| FloatArray | 4 | 8:4 | -1:1, 0:3 |
| Int | 1259 | 8:837, 24:134, 32:118, 2:104 | -1:95, 0:1144, 1:8, 2:12 |
| Int64 | 33 | 8:28, 0:5 | 0:28, 1:5 |
| Int64Array | 4 | 0:4 | 1:4 |
| IntArray | 156 | 32:130, 8:25, 0:1 | 0:155, 1:1 |
| String16 | 1 | 0:1 | -1:1 |
| String32 | 2 | 8:2 | -1:1, 0:1 |
| String64 | 54 | 8:46, 0:7, 9:1 | -1:22, 0:30, 2:2 |
| String64Array | 5 | 8:4, 0:1 | -1:1, 0:3, 2:1 |
| Struct | 874 | 0:874 | -1:874 |
| UInt | 97 | 8:89, 9:7, 0:1 | -1:9, 0:87, 2:1 |
| UInt64 | 6 | 8:5, 9:1 | -1:1, 0:5 |
| UInt64Array | 4 | 8:4 | 0:4 |
| UIntArray | 33 | 8:33 | 0:33 |
| Vector3 | 26 | 8:17, 0:4, 9:4, 1:1 | -1:9, 0:16, 2:1 |
| WString16 | 2 | 8:2 | -1:2 |
| WString16Array | 2 | 8:2 | 0:2 |

## Comparison with data/keys (967 entries)

| Check | Result |
|---|---|
| Distinct hashes in our keys | 966 (one hash is listed twice in our data: `0x7D3ACD77`) |
| Of those present in the file | 966 (missing: 0) |
| File keys (32-bit) we lack | 14031 |
| Differing type / default / reset / save file | 0 / 0 / 0 / 0 (where we have a value) |
| Ours with unknown type, now known | 11 |
| Ours with unknown save file, now known | 86 |
| 64-bit keys in `data/keys64.json` | 122, all present in the file; 11535 more in the file |

So our 967 are a strict, consistent subset (about 6 % of the 32-bit keys, 1 % of all). The missing keys are mostly Bool (hundreds of per-instance flags), BoolExp conditions and Struct entries; run `tools/gamedatalist_gap.py <private tsv>` for the live breakdown.

## Not determined

- Key names (absent from the file); reset-type value meanings; what the Bool64bitKey `ExtraByte` means; the BoolExp opcode table.
