# GameData key tables and hash lookup layout (build 1.1.1)

Machine-readable: [../data/gamedata-key-tables.json](../data/gamedata-key-tables.json). Build `E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348` (game 1.1.1). Offsets are into `main` (Ghidra address = `0x7100000000` + offset). Per-build: do not reuse on 1.0.0.

Method: the code was read in a private Ghidra project on the maintainer's own install; nothing from it is stored here, only structure facts in our own words. Code-layout rows are **likely** (static analysis only, no live read). Counts and the name/hash rule are **confirmed** against the install's GameDataList (revision 110) and our named keys. Complements [gamedata-functions.md](gamedata-functions.md) (function offsets) and [save-format.md](save-format.md).

## How a lookup works

| Fact | Confidence | Evidence |
|---|---|---|
| The tables are open-addressed hash tables, not sorted arrays: no binary search exists. Slot = 8 bytes `{u32 hash, u32 index}`, hash 0 = empty; start at `hash % capacity`, step +1 with wrap, stop on match, empty slot or full lap. | likely | GET_BOOL/INT/ENUM, FIND_STRUCT, SET_*_BY_HASH and every loader share the same loop |
| Capacity = 2 x entry count, fixed when the list is loaded. | likely | each loader allocates `count << 1` slots |
| Hash = Murmur3 x86_32, seed 0, over the NUL-terminated name (function at main+0x1739E0, 2487 call sites, 2430 with seed 0). | likely | decompiled body matches Murmur3; confirmed indirectly by the combine row |
| **Full key hash = Murmur3("StructName.MemberName")**, struct hash = Murmur3(StructName), member hash = Murmur3(MemberName). A joined-string hash, not an arithmetic combine. | confirmed | 4805 of 4805 named struct-member keys satisfy it, 0 exceptions |
| The runtime never combines: each struct stores `{member hash, full hash}` pairs read from the GameDataList (874 structs, 10,560 members, no full hash shared between members). | likely | Struct loader and its member table loader |
| Get path: Key -> struct entry -> member table finds the full hash -> typed table finds the entry -> value read from the entry. | likely | GET_BOOL/INT/ENUM |
| `SET_BOOL_BY_HASH` finds the hash in the Bool table, then queues `{value, hash}` in a lock-free ring (capacity field +0x30, array +0x38, counter +0x40 masked 0xFFFFF); the write is deferred. Unknown hashes fall through to the instanced store. | likely | decompiled SET_BOOL_BY_HASH and SET_BOOL |

## Typed tables

Offsets are within the container object passed as the first argument to GET/SET (how it hangs off GameDataMgr is open).

| Type | Entries | Count / entries / hash table / capacity offsets | Entry stride | Value at | Confidence |
|---|---|---|---|---|---|
| Bool | 11,292 | 0x10 / 0x18 / 0x20 / 0x2C | 0x18 | +0x16 (byte) | likely |
| Int | 1,259 | 0xD0 / 0xD8 / 0xE0 / 0xEC | 0x28 | +0x1C (dword) | likely |
| Enum | 130 | 0x250 / 0x258 / 0x260 / 0x26C | 0x38 | +0x1C (dword) | likely |
| Struct | 874 | 0xC10 / 0xC18 / 0xC20 / 0xC2C | 0x20 | see below | likely |
| Bool64bitKey | 11,657 | own loader | 0x10 | `{u64 hash, u32 reset type, u8 save index @+0xD, u8 extra @+0xF}`, capped 0x400 per sub-table | likely |

Entry counts for all 26 sections (26,654 total) are in the JSON. Other sections: BoolExp 884, IntArray 156, UInt 97, Float 89, String64 54, UIntArray 33, Int64 33, Vector3 26, EnumArray 14, BoolArray 13, Binary 11, and small ones. The Bool64bitKey hashes are 64-bit (up to 47 bits seen) and are not Murmur3 x86_32 of a name as far as we can tell (open).

Each section has its own loader function, all with the same shape (read section name, then `Hash` per entry, build the table): Bool main+0x5AED90, Int +0x5B18F0, Struct +0x5B2B60, Bool64bitKey +0x5AE6B0, BoolArray +0xE03A20, IntArray +0xE00320, Enum +0xDFEAC0, EnumArray +0xE02C40; parent +0xDFF1C0. The data file name pattern in the module is `GameData/GameDataList.<name>.byml`. (likely)

## Struct entry (0x20 bytes) and Key handle

| Struct entry offset | Field | Confidence |
|---|---|---|
| +0x08 | pointer to member hash table | likely |
| +0x10 / +0x14 | member count / table capacity | likely |
| +0x18 | instance count (`Size`, default 1; only 8 of 874 structs set it) | likely |

| Key handle offset | Field | Confidence |
|---|---|---|
| +0x00 | pointer to struct entry (from FIND_STRUCT) | likely |
| +0x08 | instance index | likely |
| +0x0C | bit0 = struct has more than one instance; GET/SET then use the instanced stores at container +0x68 (Bool), +0x128 (Int), +0x2A8 (Enum) | likely |

## Key name strings in the module

No key-name table exists. The module has about 100,000 ASCII strings (about 83,800 distinct) in rodata/data; hashing all of them (Murmur3 seed 0, with our own script) matches 6 of our named keys, 22 of the 26,654 GameDataList hashes, 862 distinct member-name hashes and 3 struct-name hashes, and names **0** of our unnamed keys. The six hits are the bottle slot keys and a Cucco minigame flag, which are code-referenced names. `IsGoBackHome`, `PouchData`, `DungeonRoomStep` and `Bool64bitKey` appear only as pieces of unrelated strings or as section labels. (likely: static string scan)

## Open

- How the instanced stores (container +0x68/+0x128/+0x2A8) map bits to instances.
- How the 64-bit Bool64bitKey hashes are derived.
- The container's offset from GameDataMgr (Kabosune and Atlas still disagree).

**Versions read:** the two offsets that disagree come from [Kabosune/oot-remake-modding](https://github.com/Kabosune/oot-remake-modding/blob/df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498/symbols/e0f3ccfa.toml) at `df9c4268` and [antonioalvromero/Ocarina-Atlas](https://github.com/antonioalvromero/Ocarina-Atlas/blob/4ae9f3c985741be118a130aef1be7a85804070cd/src/lib/lichii/memory-reader.ts) at `4ae9f3c9`.
