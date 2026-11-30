# Save file format & key hashes

Game version 1.1.1 (GameDataList revision 110). Machine-readable: [../data/save-format.json](../data/save-format.json).
Confidence per fact: confirmed / likely / guess; the evidence is one line each (full tables in the JSON).
Everything here was read from saves and from the game's data tables; nothing was decompiled.

## Files

One user folder holds four kinds of file. All use the same container.

| File | Kind (hash) | Keys | Data start (header 0x08) | Size seen | Data list max size |
|---|---|---|---|---|---|
| `slot_00..05/progress.sav` | Game (`0xA3DB7114`) | 11,925 | 0x175D8 (95704) | 140–146 KB | 703,884 |
| `option.sav` | Option (`0xA60BA395`) | 46 | 0x2A0 (672) | 42,100 | 44,660 |
| `slot_00..05/caption.sav` | Caption (`0x26F3523B`) | 46 | 0x2A0 (672) | 35–42 KB | 42,356 |
| `account.sav` | Account (`0xBE9F04BD`) | 2 | 0x140 (320) | 320 | 320 |

- Paths and the four kind hashes come from the data list's own metadata; the kind hash is murmur3 of "Game", "Option", "Caption", "Account". — confirmed (28 saves; data start matches in all).
- Key counts equal the data list entries for that file exactly, per type. — confirmed.
- "Max size" looks like a buffer upper bound, not a fixed size. — guess.

## Key hashes

MurmurHash3 x86_32, seed 0, over the UTF-8 bytes of the full key name, no terminator. Enum values: an Enum record holds murmur3(value name). A save holds no names, only hashes. — confirmed.

| Name | Hash |
|---|---|
| AttackByWeapon | 0xB58C29C3 |
| PlayerStatus.Life | 0x31AB5580 |
| IsGet.Item_Boomerang | 0x7F4CE38D |
| Normal (enum value) | 0x390B012D |
| CaptionData.Date.Year | 0x9811A3F7 |

Placed-object flags (Skulltulas, some heart pieces, chests) use 64-bit keys that are not a hash of a known name; they are listed raw in [keys64.md](keys64.md).

## Header (0x28 bytes, little-endian)

| Offset | Type | Field | Confidence · evidence |
|---|---|---|---|
| 0x00 | u32 | magic `0x01020304` | confirmed · all 28 files |
| 0x04 | u32 | format version word `0x002D80EB` | confirmed value, meaning unknown · same in every file and port tested; not the data list's FormatVersion (1) |
| 0x08 | u32 | start of the data area = end of the record table = 0x28 + 8 × (key records + 32) | confirmed · equals the data list's offset for the file kind |
| 0x0C | 0x1C bytes | zero | confirmed |

## Record table

From 0x28 to the data start: 8-byte records `{u32 hash, u32 value}`.

- 33 sections, in type-id order 0..32. Section 0 (Bool) has no separator; each of sections 1..32 starts with a record whose hash is 0 and whose value is the type id. Empty sections are a bare separator; all 32 separators are always present. — confirmed (28 files)
- Key order inside a section is fixed: identical in all 12 progress files, not sorted by hash, not the data-list order. Keep it when rewriting; why it is that order is unknown. — confirmed observation
- Inline types keep the value in the record: Bool (non-zero = true), Int (s32), Float (f32 bits), Enum (murmur3 of the value name), UInt (u32). Every other type stores the absolute file offset of its value. — confirmed
- The one Bool64bitKey record's hash is the kind hash of the file (`0xA3DB7114` in progress.sav) — this is the "sentinel" other tools mention. — confirmed

## Types

| Id | Type | Record value | Data (at the offset) | Keys in progress / option / caption / account | Confidence |
|---|---|---|---|---|---|
| 0 | Bool | inline | | 10212 / 14 / 27 / 2 | confirmed |
| 1 | BoolArray | offset | u32 bit count, then u32 words (bit i = word i>>5, bit i&31) | 6 / – / – / – | confirmed |
| 2 | Int | inline s32 | | 1144 / 8 / 12 / – | confirmed |
| 3 | IntArray | offset | u32 count + s32s | 155 / 1 | confirmed |
| 4 | Float | inline | | 76 / – / 1 | confirmed |
| 5 | FloatArray | offset | u32 count + f32s | 3 | confirmed |
| 6 | Enum | inline | murmur3 of the value name | 101 / 8 | confirmed |
| 7 | EnumArray | offset | u32 count + hashes | 14 | confirmed |
| 8, 9 | Vector2 / Array | offset | 2 × f32 (array: count first) | none anywhere | guess |
| 10 | Vector3 | offset | 3 × f32 | 16 / – / 1 | confirmed |
| 11 | Vector3Array | offset | count + 3 × f32 each | none anywhere | guess |
| 12, 13 | String16 / Array | offset | 16 bytes NUL-padded | none saved | guess |
| 14 | String32 | offset | 32 bytes | 1 (text starts after a leading NUL byte) | confirmed |
| 15 | String32Array | offset | count + 32 bytes each | none | guess |
| 16 | String64 | offset | 64 bytes | 30 / – / 2 | confirmed |
| 17 | String64Array | offset | count + 64 bytes each | 3 / – / 1 | confirmed |
| 18 | Binary | offset | u32 size + bytes, no alignment padding | 3 / 6 / 1 | confirmed |
| 19 | BinaryArray | offset | u32 count, then per element u32 size + bytes | 2 (all elements empty) | likely |
| 20 | UInt | inline | | 87 / – / 1 | confirmed |
| 21 | UIntArray | offset | count + u32s | 33 | confirmed |
| 22 | Int64 | offset | s64 | 28 / 5 | confirmed |
| 23 | Int64Array | offset | count + s64s | – / 4 | confirmed |
| 24 | UInt64 | offset | u64 | 5 | confirmed |
| 25 | UInt64Array | offset | count + u64s | 4 | confirmed |
| 26, 28, 30 | WString16 / 32 / 64 | offset | UTF-16LE, 32 / 64 / 128 bytes | none saved | guess |
| 27 | WString16Array | offset | count + 32 bytes each | 2 | confirmed |
| 29, 31 | WString32 / 64 Array | offset | count + 64 / 128 bytes each | none | guess |
| 32 | Bool64bitKey | offset (0 = none) | sorted u64 keys to end of file | one record in every file | confirmed |

Evidence for "confirmed": the offsets chain with zero gaps through the whole data area in all 28 files, and the data-list counts per type match. Types marked guess have no key in any save or in the data list (or are not saved), so their sizes are assumed from the names.

## Data area

- Starts at the header's data start. Values are laid out back to back in record order (section order, then record order); each record's offset is absolute from the start of the file. No padding: an odd-sized JPEG in caption.sav is followed immediately by the next value. — confirmed
- The Bool64 list is last and runs to the end of the file. — confirmed
- Array counts and string sizes are fixed per key (identical in all 12 slots). Only two things vary in size: the Binary `0x70D7C5CB` in progress.sav (16–20 KB of 8-byte entries; grows with play) and the screenshot Binary in caption.sav (34–40 KB JPEG), plus the Bool64 list. — confirmed
- Data-area order in progress.sav (bytes, same in every slot unless noted): BoolArray 48 · IntArray 12,240 · FloatArray 220 · EnumArray 3,568 · Vector3 192 · String32 32 · String64 1,920 · String64Array 1,548 · Binary (varies) · BinaryArray 88 · UIntArray 1,440 · Int64 224 · UInt64 40 · UInt64Array 2,240 · WString16Array 648 · Bool64 list.

### Int64 / UInt64 area

- Plain 8-byte little-endian numbers, one after another in record order, directly after the BinaryArray and UIntArray values. Writing one never moves another offset. — confirmed
- progress.sav Int64: 28 keys (224 bytes). 13 are the Zelda Notes medal counters ([achievements.md](achievements.md)); the other 15 read as small non-negative counts (unnamed). — confirmed
- progress.sav UInt64: 5 keys (`0xEE8002A0`, `0xB6CFD0D2`, `0x5CE8221A`, `0xEF10B80F`, `0x5E776346`). One is constant across slots, one drifts slowly, two are 0, one looks like two packed u32 values. Meaning unknown. — guess
- progress.sav UInt64Array: four keys of 256, 10, 10 and 2 elements, all zero in every slot seen. — confirmed
- option.sav Int64 (5 keys) and Int64Array (4 keys, 6/6/20/6 elements; two start `1, -1, -1, …`): meaning unknown.

### Bool64bitKey list

The record's offset points to a list that runs to the end of the file: u64 keys, strictly ascending, only keys that are set, and a final 0 that is padding (always present). Offset 0 means no list (option, caption, account). Stored keys seen: 474–549 in one reference set, 635–639 in the other. — confirmed (12 files)

## Checksum

None. — confirmed
- Every byte of all 28 files is accounted for by header, table, values and the Bool64 list, so there is no room for one.
- No CRC32, Adler32, murmur3 or FNV-1a of the file or of any region (whole file, table, data area, without header) equals any 32-bit word in them.
- The Rekarina progress tool edits values in place without any fix-up (project notes), and the game ships save-repair routines (strings in the program), so it appears to validate content on load rather than sign files. — likely

What to recompute after an edit:

| Edit | Recompute |
|---|---|
| Change an Int, Float, Enum, Bool, UInt or fixed-size value in place | nothing |
| Change a Binary's size (or the Bool64 list) | every later record offset in file order; Bool64 offset; file length follows |
| Add or remove a record | header data start (0x08) and all offsets; the game does not do this itself, so avoid it |

The Bool64 list is rewritten ascending with a trailing 0.

## Round trip

All 28 reference files (two sets × account, option, six slot pairs) were parsed and rebuilt from header + records + raw value bytes + Bool64 keys and came back byte for byte. Edits to an Int, an Int64, an added Bool64 key and a grown Binary re-parsed with zero layout warnings in a second, independently written reader. — confirmed. Whether the game itself accepts such an edit was not tested (needs the game): open question.

Test vector (hashes/offsets only): [data/save-format.json](../data/save-format.json), `testVector`. A 607-byte synthetic container (not a save) with data start `0x1A8` and sha256 `533846f8…f5cc` is built from a listed recipe; the same JSON lists size, data start, the sha256 of the file, record table and data area for eight reference files, and "rebuilt identical" for each.

## account.sav (320 bytes)

Header + 2 Bool records + the Bool64 record (hash `0xBE9F04BD`, offset 0), no data area.

| Hash | Name | Meaning | Confidence |
|---|---|---|---|
| `0x605E5DF8` | IsLastSelectedMQMode | the last-selected quest mode | likely (name from the key table; false in both sets) |
| `0x5526DB84` | – | differs between the two reference sets; unknown | guess |

## option.sav (42,100 bytes)

14 Bool, 8 Int, 1 IntArray (20 × s32), 8 Enum, 6 Binary, 5 Int64, 4 Int64Array, the Bool64 record. Two large Binary blocks (24,576 bytes `0x5392E233` and 16,384 bytes `0x3C99C416`) make up most of the file; their contents differ between sets and are unmapped. Enum option values and defaults are in [enums.md](enums.md). Size is identical in both reference sets (fixed-size file). — confirmed

## caption.sav

The slot picker's summary: 27 Bool, 12 Int, 1 Float, 1 Vector3, 2 String64, 1 String64Array, 1 Binary, 1 UInt, Bool64 record. Every name below was confirmed by hashing it (`CaptionData.` prefix):

| Keys | Type |
|---|---|
| Life `0x1E55ECC5`, MaxLife `0x74BD05D0` (quarter hearts), MP `0x19F26B6A`, MPMax `0x943F8EC3`, CurrentRupee `0xA9557547`, GoldToken `0xDC941483` | Int |
| Date.Year `0x9811A3F7`, .Month `0xDFD840D3`, .Day `0xBD46F485`, .Hour `0x23F3D75E`, .Minute `0x27853BF7`, .Second `0x5EE50BED` | Int |
| Pos `0x8B26618E` | Vector3 |
| Dir `0xACCBDA17` | Float |
| LocationName `0xF74E0E8E`, BancScenePath `0x0CCCC6CD` | String64 |
| TextureNameMain `0x47C0901E` | String64Array (9) |
| ScreenShot `0x63696A32` | Binary (JPEG, FF D8…) |
| SerialNumber `0x51C58419` | UInt |
| IsAutoSave `0x25F03CAA`, IsClear `0xC72044FC`, IsDefenseUP `0xE8BD6759`, IsEnableUseAmiibo `0x7C5B03DC` | Bool |

The other 23 Bool keys mirror songs, medals and stones for the picker. — confirmed

## Game versions and ports

- **Container:** no difference found between ports. Same header word, same 11,925 / 46 / 46 / 2 keys, same section scheme and order in two Hookshot-family reference sets (6 slots each) and an earlier read of a Rekarina install (0 warnings, 0 type mismatches). — confirmed
- **Game versions:** only 1.1.1 / data list revision 110 was available. Whether 1.0.0 saves use another header word or key set is untested — guess.

| Port | Where the saves are | Confidence |
|---|---|---|
| Hookshot | `<game folder>\save\<user id>\slot_NN\` (+ `account.sav`, `option.sav` in the user folder); Linux `~/.local/share/hookshot/save/<user id>/` | confirmed |
| Longshot | same layout (a fork of Hookshot) | likely |
| NX2navi (Triforce) | game folder `Games\Triforce`, saves under `user\save\<account>\` | likely |
| ReLink | `bin\relink-game.exe`; saves under `user\save\` | likely |
| Fritchii (emulator) | `%APPDATA%\fritchii\nand\user\save\0000000000000000\<32-hex account>\0400486024DEC000\slot_NN` | likely |
| Rekarina | `<install>\game\profile\save\<32-hex user id>\slot_NN` (id from `profile\account.uid`) | confirmed |

### Rekarina profile

- Journal: `save-tx\work` (running copy) → `save-tx\new` (commit being written) → `save-tx\ready-<n>` (finished commit, highest n is newest) → swapped into `save\<id>` at the next start; `save-backup\<time>` keeps a few older copies (slot folders may sit a few levels down). Read a pending `ready-<n>` before `save\<id>`; never write while one exists; hold no files open under `save\<id>`. — likely (structure seen; order from earlier project notes, no write observed here)
- Playthroughs: `profile\playthrough.json` (`name`, `created`) marks the active one; `profile\playthroughs\<name>\` has its own `playthrough.json` and a `save\` that holds `slot_NN` directly (no user id folder). — likely
- Tool snapshots (`<slot>-<label>-<time>` folders) are plain copies of the slot files.

## Open questions

- Does the game accept a hand-edited file with a wrong layout, and what do its repair routines do with missing or extra keys? Needs the game running.
- What the header word `0x002D80EB` encodes; whether it differs in 1.0.0 saves.
- The rule behind the fixed record order inside each section.
- The five UInt64 values, 15 unnamed Int64 counters and the two big Binary blocks in option.sav.
- Whether Binary `0x70D7C5CB` (8-byte entries) and `0x3339DF55` (8-byte pairs) are persistent object lists.
- Longshot, NX2navi and ReLink save paths were taken from a tracker's reader, not re-checked.
