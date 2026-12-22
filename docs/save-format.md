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
| 0x04 | u32 | format version word `0x002D80EB` | confirmed value · same in every file and port tested; not the data list's FormatVersion (1). It is the version argument given to the GameData init; the parser keeps the file's word and never compares it (likely, see [Unknown fields decoded](#unknown-fields-decoded-static-analysis-build-111)) |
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
- progress.sav UInt64: 5 keys (`0xEE8002A0`, `0xB6CFD0D2`, `0x5CE8221A`, `0xEF10B80F`, `0x5E776346`). Meanings in [Unknown fields decoded](#unknown-fields-decoded-static-analysis-build-111): `0x5CE8221A` = `LastWildHorse.UidHash`, `0xEF10B80F` = `World_CurrentDateTime`, the other three are code-identified. — likely
- progress.sav UInt64Array: four keys of 256, 10, 10 and 2 elements, all zero in every slot seen. — confirmed
- option.sav Int64 (5 keys) and Int64Array (4 keys, 6/6/20/6 elements): see [Unknown fields decoded](#unknown-fields-decoded-static-analysis-build-111). An Int64Array value is `u32 count` then the s64 values right after it (no padding), so reading the first 8 bytes as one s64 mixes count and data.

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
| `0x5526DB84` | – | account-level Bool set true once after the first autosave step; differs between reference sets | likely (static) |

## option.sav (42,100 bytes)

14 Bool, 8 Int, 1 IntArray (20 × s32), 8 Enum, 6 Binary, 5 Int64, 4 Int64Array, the Bool64 record. Two large Binary blocks (24,576 bytes `0x5392E233` and 16,384 bytes `0x3C99C416`) make up most of the file; they are ring buffers of timed records (event log and position trail); layouts in [Unknown fields decoded](#unknown-fields-decoded-static-analysis-build-111). Enum option values and defaults are in [enums.md](enums.md). Size is identical in both reference sets (fixed-size file). — confirmed

## caption.sav

The slot picker's summary: 27 Bool, 12 Int, 1 Float, 1 Vector3, 2 String64, 1 String64Array, 1 Binary, 1 UInt, Bool64 record. Every name below was confirmed by hashing it (`CaptionData.` prefix). Note `CaptionData.CurrentRupee` (`0xA9557547`) is the slot-preview copy; the live wallet is `PlayerStatus.CurrentRupee` (`0xA77921D7`, progress.sav):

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

## Unknown fields decoded (static analysis, build 1.1.1)

Read from the main module in a disassembler on the maintainer's own install; nothing run, so everything is **likely** unless marked. Offsets are into `main` (build `E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348`; Ghidra address = `0x7100000000` + offset). Saves were used only to check shape and plausibility. Name hashing follows [gamedata-key-tables.md](gamedata-key-tables.md).

### option.sav event log and position trail (the two big Binary blocks)

Both are ring buffers in one manager object (update/flush `main+0x587E80`, load `main+0x10A4EC0`). Each ring has two Int keys beside it: the write position and the number of valid records (capped at 1,024). In the reference file head equals count, so neither ring has wrapped. All 1,024 slots are always stored; unused slots stay zero (A) or hold a fixed filler (B).

| Binary | Size | Records | Head / count Int keys | Record layout | Confidence |
|---|---|---|---|---|---|
| `0x5392E233` | 24,576 | 1,024 × 24 B | `0x25418E68` / `0xE110CEB6` | u32 time = seconds since 2026-01-01 00:00 UTC (epoch built from year 2026, month 1); u32 record type; u32 hash; u64 payload; u32 payload2. Type `16` carries the Murmur3 hash of an event/flow name written when the active event changes. Other types seen: 11, 14, 22, 25, 26, 34 (payloads not decoded). Times are monotonic in the file. | likely (type 16 and layout from the writer; other types unmapped) |
| `0x3C99C416` | 16,384 | 1,024 × 16 B | `0x9B03CB4F` / `0xC2A3144C` | u32 time (same epoch); u32 packed position: bits 0-10 = x+1000, bits 11-21 = z+1000, bits 22-31 = y+500 (integer-truncated, clamped to x,z ±1000 and y ±500); u32 area hash (Murmur3 of a location name); u16 two small flags (`(a<<8)^0x8000` OR `(b+0x80)`, so `0x8080` = both zero); 2 B padding. Unused slots hold `00 00 00 00 00 00 00 00 00 00 00 00 FF FF 00 00`. A breadcrumb trail: when, where, which area. | likely |

Four smaller Binary blocks sit next to them, each with its own count Int key; all are empty (size 0) in the reference file: `0xD29421E9` (1,024 B, count `0xD643F397`), `0x22462AD7` (512 B, count `0xC29F2F7B`), `0x06ED30D8` (512 B, count `0x280267FD`), `0x5214157C` (512 B, count `0x1688EB4C`). They are arrays of u32 ids (256 / 128 / 128 / 128 entries); what each list holds is unknown. — likely (shape only)

So all eight option Int keys are ring heads and list counts, not settings.

### option.sav Int64 and Int64Array

| Key | Type | What | Confidence |
|---|---|---|---|
| `0x7E29CDD4` | Int64 | POSIX time (UTC seconds) stored by the load/sync handler; it falls inside the event-log time range, so most likely the time of the last session or write | guess |
| `0x58F143A7` | Int64 | a network-clock deadline: the game reads `stored - network time now` (seconds left), or "none" when 0; 0 = no pending deadline | likely |
| `0xCDA66450` | Int64 (default -1) | copy of the progress Int64 `0xED4698D9` (default -1, a time value), written by the option sync step (`main+0x323A330`) | likely |
| `0x5EFBD522` | Int64 | set to 1 by the load handler (`main+0x32318F0`) right after it copies `0xED4698D9` once; a "done" marker for that copy | guess |
| `0xD30C8E29` | Int64 | read in the same load handler; purpose not found; 0 | unknown |
| `0xC8E5018D` (+ IntArray `NumberingID` `0xE3CFA2AB`, 20 × s32) | Int64Array (20) | struct `0x73407187` with 20 instances: a POSIX time plus an Int number per entry; a zero number ends the list. Converted to/from a table of 20 calendar-time entries under a mutex (`main+0x3238830` load, `+0x3238940` save). Unused (all 0) in the reference file. | likely |
| `0x692FF139`, `0x28AEECC2`, `0x8ADA17C7` | Int64Array (6 each) | struct `0xFC44C0F1`, 6 instances = one value per save slot (0-5); `-1` = unset for the first two, `0` for the third. Used while the slot picker's data is built, so likely a per-slot cache of progress.sav values | likely (per slot) / guess (contents) |

### progress.sav UInt64

| Key | Name / meaning | Evidence | Confidence |
|---|---|---|---|
| `0x5CE8221A` | `LastWildHorse.UidHash` (struct `0xF7236BE3`, sibling members Name, ColorType, HorsePower, Saddle...) | Murmur3 of the name equals the key | confirmed (name); 0 in every slot we have |
| `0xEF10B80F` | `World_CurrentDateTime`: one u64 of the world clock, read at scene setup (`main+0x345DF40`) and written back (`main+0xBA6CB0`). Two packed 32-bit numbers: seconds since midnight (low half) and moon phase (high half), see [world-state.md](world-state.md) | Murmur3 of the name equals the key | confirmed (name) · likely (meaning) |
| `0xB6CFD0D2` | bit set of visited area sections: bit index = position of `<Area>_<n>` in a 37-entry name table (KokiriForest_0 ... ZoraDomain_0, with `dummy` fillers; HyruleField and Graveyard use bits 37-46), set when a section is entered (`main+0x3227C50`) and copied into a status object (`main+0x5796E0`). 0 in every slot we have | writer code | likely |
| `0xEE8002A0` | u64 stored by the dungeon-room manager (`main+0x3281570`) next to the Int `0x9B529F63` (room index, default -1) when a dungeon room is entered or left, and read back into the manager; probably the id of the dungeon whose room index is saved. 0 in every slot we have | writer code | guess |
| `0x5E776346` | "last trigger id": the autosave gate (`main+0xBA72D0`) refuses when the candidate trigger id equals it; set by `main+0xBA7730` (callers pass 0, i.e. clear) and cleared by room/event handlers. 0 in every slot we have | gate code | likely |

Settled later for `0xEF10B80F`: it is two packed 32-bit values and differs between saves ([world-state.md](world-state.md)). The other one was 0 in every save read for this section.

### `0x5526DB84`, Bool64 kind `0x0179EC2D`, header word

- `0x5526DB84` (account.sav Bool): set true by one function (`main+0x3031AA0`) that AutoSaveMgr's update calls from one of its states. The same function clears a String64, sets Bool `0xB4962FEE` and a Bool in struct `0x46926D32`, and sets two Ints in struct `0xFB4B52F6` to 1. Reads as "this account has completed its first save". False in the Triforce reference set. — likely
- Bool64 kind `0x0179EC2D` is not the hash of any name we tried. The function that applies a stored Bool64 list (`main+0xBA5A70`) treats it as a wildcard kind that applies to every save-file index; any other kind hash is looked up among the four file-kind hashes (Game, Option, Caption, Account) and only entries of that file index are touched. The saves we have carry their own file's kind hash instead. — likely
- Header word `0x002D80EB` (2,982,123 decimal): the GameData init takes a version argument and stores it when non-zero (`main+0xDFF010`, one caller at `main+0x3B4F570`); the serialiser writes that slot and the parser keeps the file's word without comparing. A build constant, not a checksum. — likely

### Autosave interval

AutoSaveMgr's update is `main+0x32762B0` (constructor `main+0xECFC80`, object size 0x220, vtable `main+0x4BA0848`). The object has a countdown float at +0x15C and a step float at +0x164. When its save state machine reports a finished save it sets the countdown to **1800.0** and the step to **1.0**; each later update subtracts the step while the countdown is above zero. The gate `main+0xBA72D0` refuses timed autosave requests (kinds 1 and 3) while the countdown is above zero; other kinds are refused only while an event is active. So the cooldown is 1,800 update ticks: 30 s at 60 ticks/s, 60 s at 30 ticks/s. The "~50 s" figure was **not** reproduced: no 50-second constant is in this path and the update's tick rate was not determined. The gate also refuses when its flag word has bit 2 or 3 set, when the last-trigger id (`0x5E776346`) equals the candidate, when Bool `0x7C138E1F` is true, or when certain player-state bits are set. — likely

### Repair routines and hand-edited saves

- `SeqOneShotRepairSaveData`, `SeqOneShotRepairOptionSaveData` and `SeqOneShotSyncOptionData` (Murmur3 of the names: `0x616438A5`, `0x575520CA`, `0xC9C93F96`) exist only as strings in the module data. No code, pointer or 32-bit hash constant in `main` refers to them, so they are probably event-flow action names bound through the game's data files. **What they check was not found.** — unknown
- What the load path in `main` does: the container parser checks only the magic word; the ring writers clamp their counts to 1,024; no checksum or signature is read. The small list loaders iterate by the stored count; whether the loader clamps a count larger than its buffer was not checked. A layout-preserving value edit has nothing to fail against in `main`. — likely
- Safe-edit rule until the game is run: edit values, keep the layout, keep counts within capacity (1,024 / 256 / 128 entries), and leave the option rings alone.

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

- Does the game accept a hand-edited file with a wrong layout, and what do its repair routines do with missing or extra keys? Needs the game running; the repair routines' code was not found (see the decoded-fields section).
- Whether the header word `0x002D80EB` differs in 1.0.0 saves (its role is identified: the init version argument).
- The rule behind the fixed record order inside each section.
- The 15 unnamed progress Int64 counters, the payload types of the option event-log records, and the contents of the four small option id lists.
- Whether Binary `0x70D7C5CB` (8-byte entries) and `0x3339DF55` (8-byte pairs) are persistent object lists.
- Longshot, NX2navi and ReLink save paths were taken from a tracker's reader, not re-checked.

**Versions read:** [dazemc/bomb-flower](https://github.com/dazemc/bomb-flower/blob/fc0ec7e261662bff644cce0741973831e80d1566/docs/SAVE-FORMAT.md) at `fc0ec7e2`.
