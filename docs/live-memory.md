# Live process memory

## Finding the tables in memory

The live tables are a copy of the same GameData store (saves are written from it). Trust them only after they agree with the latest save. Records can move: re-check the vtable before every access.

| Process | Role | Where the game memory is |
|---|---|---|
| hookshot.exe | game | guest address G is at host 0x100000000000 + G |
| lichii.exe | emulator | placed somewhere new every run: sweep MEM_MAPPED regions (VirtualQueryEx) for the tables |
| Longshot.exe | launcher | starts the game; holds no game memory |
| relink-game.exe | game | guest address G is at host 0x100000000000 + G |
| ReLink.exe | launcher | starts the game; holds no game memory |
| Triforce.exe | game | guest address G is at host 0x100000000000 + G |

Tested with: Hookshot v2.1.0, Longshot v1.0.0, Triforce (NX2navi) v0.4.0, Project ReLink v0.7.7, Fritchii (lichii.exe).

| Table | Stride | Value at | Copies |
|---|---|---|---|
| Bool | 0x00000018 | 0x00000016 | 0x00000016, 0x00000017 |
| Int | 0x00000028 | 0x0000001C | 0x0000001C, 0x00000020 |
| Enum | 0x00000038 | 0x0000001C | 0x0000001C, 0x00000020 |
| String64 | 0x00000108 | 0x00000074 | 0x00000074 |
| Int64 | 0x00000030 | 0x00000020 | 0x00000020, 0x00000028 |

- Every record of a table starts with the same 8-byte pointer (the type's vtable). It is read at run time from the table itself, not hard-coded.
- Directly before each record array: a hash map of {u32 key hash, u32 record index}. Resolve a key through it; never guess an address.
- 64-bit keys: entries 0x00000010 apart, u64 key at +0x0, class byte at +0x8 (0x18 permanent, 0x58 respawning), set byte at 0x0000000C (1 = set), sorted by key.
- Locating: Scan readable memory (around the guest base, or every MEM_MAPPED region for emulators) for runs of records that share one 8-byte pointer at the type's stride, at least minRecords long. Read the hash map before the run and compare the values with the latest save; keep the best-scoring run per type. Use the tables only while they still match the save (≥90% of the save's true flags still true).
- Engine value objects (0x00000010 bytes): u64 vtable at +0x0, i32 value at 0x00000008, u32 murmur3(key) at 0x0000000C. Some values (current hearts) really live here; the store record is a per-frame copy. PlayerStatus.Life is directly followed by PlayerStatus.MaxLife with the same vtable. Address changes every run; find by key hash and re-check vtable + hash before each access.
- Writing: To change a value: key hash → hash map → record → check vtable → write every copy → read back. Possession flags do not equip wearables or grant their abilities by themselves.
