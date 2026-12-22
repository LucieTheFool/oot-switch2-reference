# GameData container read/write path

Game build 1.1.1 (main build id `E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348`). Machine-readable: [../data/gamedata-container-path.json](../data/gamedata-container-path.json).

Source: static analysis of the maintainer's own install. Static analysis alone is at most **likely**; layout rows were also checked against real save files (28 files, see [save-format.md](save-format.md)) and the third-party gamedatalib (MIT). Offsets are main-module offsets for this build only (Ghidra address = 0x7100000000 + offset). Function names are our labels, not game symbols.

## Summary

- One serialiser builds each save file's buffer; one parser reads it. Both work over the GameDataMgr's per-type tables, selected by a per-key **file index** (progress, option, caption, account are file kinds with their own kind hash). — likely
- **No checksum, hash, compression or encryption** in the write path or the parser. — likely
- Writing = serialise, queue a file write, then `nn::fs::Commit` on the mounted save data. The `save-tx` journal (`work` / `new` / `ready-N`) is not game code; it belongs to the runtime that implements the file system. — likely
- The parser's only hard container check is the magic word; other problems come from bad section structure. A hand edit that keeps the layout valid has nothing to fail an integrity check against. — likely (not tried in game)

## Data list metadata that shapes the files

The data list's MetaData block gives, per file kind: `SaveDirectory[]` (path), `SaveDataSize[]` (buffer capacity), `SaveTypeHash[]` (kind hash), `SaveDataOffsetPos[]` (where the data area starts), plus one `FormatVersion`. — likely · reader at `0xC9F5E0`.

Per-file entry in the manager (stride 0x80, array at manager +0xCC8, count at +0xCC0):

| Offset | Meaning | Confidence |
|---|---|---|
| 0x00 | path string pointer (capacity at 0x08) | likely |
| 0x50 | SaveDataSize (buffer capacity) | likely |
| 0x54 | SaveDataOffsetPos (header word 2) | likely |
| 0x58 | byte count produced by the last serialise | likely |
| 0x60 / 0x68 | serialise output buffer / loaded buffer awaiting parse | likely |
| 0x78 | flags: bit0 write pending, bit1 parse pending | likely |
| 0x79 / 0x7A | serialised-ready byte / last parse result (magic ok) | likely |

## File layout

| Offset | Field | Confidence · evidence |
|---|---|---|
| 0x00 | magic `0x01020304` | confirmed · written by serialiser, tested by parser, in all saves |
| 0x04 | version word (`0x002D80EB` in saves). The serialiser writes the manager's FormatVersion slot; the init function overwrites that slot from a parameter when it is non-zero, so the word is the init parameter, not the list's FormatVersion (1). The parser stores the file's word and does not compare it | likely · init `0xDFF010`, serialiser `0xBA8100`, parser `0xBA26C0` |
| 0x08 | data area start (= SaveDataOffsetPos) | likely · matches `0x28 + 8*(records+32)` in real files |
| 0x0C..0x1F | zero | confirmed · real files |
| 0x20 | u64 zero. The parser starts at 0x20 and reads `{hash 0, type 0}` here, so these 8 bytes are the section-0 (Bool) separator | likely · parser loop start; gamedatalib does the same |
| 0x28.. | records `{u32 hash, u32 value}`; sections 1..32 each start with `{0, type id}` | confirmed · real files |

Section handling in the game parser: separator hash must be 0, else it returns false. A type id it has no table for is skipped to the next separator (gamedatalib also skips unknown types). Hashes not found in the loaded data list go to side tables instead of being dropped. Keys absent from the file keep their defaults. — likely

Bool values are written as one inline byte; other inline/offset types follow [save-format.md](save-format.md).

## Bool64bitKey (section 32)

- Writer: separator `{0, 32}`, then a record `{kind hash of this file, offset of the list or 0}`. The list is every 64-bit entry whose file index is this file and whose set bit is on, followed by a u64 `0`. The offset is 0 when the file kind has no 64-bit keys. — likely · `0xBA8100`; matches real files (progress: kind hash `0xA3DB7114`, list to end of file; option: offset 0)
- Reader `0xBA5A70`: accepts the record when its hash is one of the enabled `SaveTypeHash` values, or the special value `0x0179EC2D` (applies to every file index; what it names is unknown). It then walks the stored list and the **sorted** key table together (merge join): matching keys are set, keys of that file index not in the list are cleared. So an unsorted list can make later keys be missed. — likely (code only)
- Definition side (data list array `Bool64bitKey`, reader `0x5AE6B0`): per entry `Hash` (u64), `ResetTypeValue`, `SaveFileIndex`, `ExtraByte`; runtime entry is 0x10 bytes (hash, reset mask, file index byte at +0xD, flags at +0xE with bit1 = set); at most 0x400 entries per file group. — likely

## Write path

1. A save request (names seen: `OneShotAutoSaveMgrRequestAutoSave`, `TriggerRequestAutoSave`, `SeqExecuteRequestSaveGameData`, `SeqExecuteCommitSave`, `OneShotAutoSaveMgrRequestTemporarySave`) marks the file entry write-pending. — likely (names only)
2. Serialiser `0xBA8100` fills the entry's buffer and stores the byte count. — likely
3. State machine `0x3032330`: kind 0 = `TemporaryGame.sav`, otherwise a file index into `SaveDirectory[]`. Write-begin `0x3032580` queues `writ` then `cmit`. — likely
4. I/O worker `0xDE0260` handles the four-character commands `read`, `writ`, `size`, `cmit`, `copy`, `delt`; `cmit` calls `nn::fs::Commit`. These are the only `Commit` call sites. — likely

Read path: `size` → read-begin `0x3032910` allocates SaveDataSize bytes and issues `read` → `0x3761820` stores the buffer and sets parse-pending → post-load apply `0xB99980` calls the parser and stores the magic result. — likely

## Autosave, slots, save-tx

- AutoSaveMgr is a singleton (vtable at offset `0x4BA0848`; update is slot 6, `0x32762B0`). The ~50 s interval was **not found**: no timer constant was located. — guess
- Slot selection: the request carries a slot/file index (strings `SaveSlotIndex`, `SaveIndex`, `SaveFileIndex`, `SaveReason`); the folder per slot comes from the data list paths, not from serialiser code. — guess
- `save-tx`: the program has no `save-tx`/`work`/`ready` strings in its save code and only imports `MountSaveData` and `Commit`. The work → new → ready-N → swap flow in [save-format.md](save-format.md) is therefore the runtime's implementation of `Commit`; the game's contract is "write file, then Commit". — likely

## What can make a hand edit fail

| Cause | Covered by | Confidence |
|---|---|---|
| word 0 is not `0x01020304` | parser result byte (caller's reaction not traced) | likely |
| a section separator with non-zero hash word | parser aborts (false) | likely |
| unsorted Bool64 list | keys silently missed, not rejected | likely |
| file larger than SaveDataSize | read buffer is that size; outcome unknown | guess |
| version word changed | stored only, not compared in the parser | likely |
| wrong value inside a record | no check at the container level | likely |

No checksum covers any field. Repair routines exist (strings `SeqOneShotRepairSaveData`, `SeqOneShotRepairOptionSaveData`, `SeqOneShotSyncOptionData`); their triggers were not traced.

## Cross-check

| Item | save-format.md / gamedatalib | Result |
|---|---|---|
| magic | both `0x01020304` | agree |
| header size | 0x28 vs 0x20 | consistent: zero u64 at 0x20 is the section-0 separator; records from 0x28 |
| "Bool has no separator" | save-format.md | refine: separator `{0,0}` at 0x20 exists and the parser expects it |
| data start | both | agree; game takes it from SaveDataOffsetPos |
| version word | save-format.md: meaning unknown | adds: comes from the init parameter; not compared |
| Bool64 list | both: ascending, trailing 0 | agree; game reader depends on ascending order |
| Bool64 record hash = kind hash | save-format.md | agree; `0x0179EC2D` also accepted |
| checksum | save-format.md: none | agree, now also from code |
| unknown section types | gamedatalib skips | agree |

## Not determined

- What `0x0179EC2D` names; the autosave interval; how callers handle a rejected parse; when repair runs; max accepted file size; slot-to-folder code.

## Functions (offsets in build 1.1.1)

| Offset | Label | Role |
|---|---|---|
| 0xBA8100 | serialise-file callback | builds header, sections, Bool64 list |
| 0xBA26C0 | parse-file | magic test, section walk |
| 0xBA5A70 | Bool64 reader | merge-join against sorted keys |
| 0xB99980 | post-load apply | calls parser per pending file |
| 0xC9F5E0 | list metadata reader | FormatVersion, SaveDirectory, SaveDataSize, SaveTypeHash, SaveDataOffsetPos |
| 0x5AE6B0 | Bool64 definition reader | Hash, ResetTypeValue, SaveFileIndex, ExtraByte |
| 0xDFF010 | manager init from list | sets version word, creates heap |
| 0x3B4F570 | mount + create managers | calls MountSaveData wrapper |
| 0xDE0260 | file I/O worker | read/writ/size/cmit/copy/delt |
| 0x3032330 | save state machine | temporary vs file-index save |
| 0x3032580 / 0x3032910 | begin write / begin read | |
| 0x3761820 | mark buffer ready | |

**Versions read:** [McSpazzy/gamedatalib](https://github.com/McSpazzy/gamedatalib/tree/7a285d63a281819b3a51568eb5ef1c68fee959fc) at `7a285d63`. That version was worked out from dates afterwards.
