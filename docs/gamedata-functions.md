# GameData functions and the GameDataMgr chain (third-party symbol pack)

Machine-readable copy: [data/gamedata-functions.json](../data/gamedata-functions.json).

**Source:** [Kabosune/oot-remake-modding](https://github.com/Kabosune/oot-remake-modding), commit `df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498`, MIT licence. Read from its address notes and per-build symbol files. Facts are restated in our own words. We have not run, disassembled or checked any of it against a game, so **every entry is likely, not confirmed**. Evidence on each entry: *published by Kabosune/oot-remake-modding @ df9c426, MIT; not yet verified by us*.

## Builds and offsets

| Version | Build id (main) |
|---|---|

| 1.1.1 | `E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348` |
| 1.0.0 | `33FA6C2C23848282A77E8B88A0A93F4887C55920` |

The pack assumes `main` is loaded at `0x80020000`. Every offset below is `address - 0x80020000`, an offset into `main`. Offsets are **per build**: do not use a 1.1.1 offset on 1.0.0 or the reverse. The pack says the 1.0.0 `PouchAddContent` skips a separate notification that 1.1.1 has, and that 1.0.0's `DungeonSetMap`/`SetCompass`/`SetBossKey` only set the flag while 1.1.1's make one more call when the value is true.

## GameDataMgr chain (1.1.1)

1. A singleton slot at `main + 0x4C7E180` (GameDataMgr) holds the address of the pointer variable. A second slot at `main + 0x4C7E090` does the same for the EventMgr.
2. The pointer variable (`GameDataMgrPtr`, offsets below) holds the manager object.
3. Getters and setters take that manager as their first argument.

Per the pack, each slot is a GOT-style entry whose content is the address of the matching pointer variable; the variable holds the manager object. Slots are listed for 1.1.1 only. The PouchMgr has a pointer variable but no slot in the pack.

`PouchMgr` has a pointer variable in the pack but no slot. Slot offsets are given for 1.1.1 only; the 1.0.0 file lists the variables.

## Pointer variables

| Name | 1.1.1 | 1.0.0 | What |
|---|---|---|---|
| `GameDataMgrPtr` | `0x4E842A8` | `0x4E13E48` | Pointer variable holding the GameDataMgr. |
| `PouchMgrPtr` | `0x4E78E28` | `0x4E08A30` | Pointer variable holding the PouchMgr. |
| `EventMgrPtr` | `0x4E94840` | `0x4E243E0` | Pointer variable holding the EventMgr. |

## Functions

Arguments are the pack's own wording as a type list; `Key*` is a struct handle filled by `GameDataFindStruct`. "Not listed" means the pack gives no signature. Offsets are into `main`.

| Name | 1.1.1 | 1.0.0 | Arguments | Returns | What |
|---|---|---|---|---|---|
| `GameDataFindStruct` | `0x9B3EB0` | `0xEFBC60` | `GameDataMgr*`, `Key* out`, `u32 structHash` | not listed | Finds a GameData struct by its hash and fills a key handle. |
| `GameDataGetBool` | `0x179F70` | `0x59A6C0` | `GameDataMgr*`, `bool* out`, `Key*`, `u32 memberHash` | not listed | Reads a bool member of a struct. |
| `GameDataGetInt` | `0x17B3B0` | `0x59BB00` | `GameDataMgr*`, `int* out`, `Key*`, `u32 memberHash` | not listed | Reads an int member of a struct. |
| `GameDataGetEnum` | `0x17BF90` | `0x59C6E0` | `GameDataMgr*`, `u32* out`, `Key*`, `u32 memberHash` | not listed | Reads an enum member of a struct. |
| `GameDataSetBool` | `0x608A10` | `0x6DCFA0` | `GameDataMgr*`, `bool value`, `Key*`, `u32 memberHash` | not listed | Writes a bool member of a struct. |
| `GameDataSetInt` | `0x9B39E0` | `0xBAE7D0` | `GameDataMgr*`, `int value`, `Key*`, `u32 memberHash` | not listed | Writes an int member of a struct. |
| `GameDataSetBoolByHash` | `0x682B20` | `0x691500` | `GameDataMgr*`, `bool value`, `u32 hash` | not listed | Writes a bool that is not inside a struct, by its own hash. |
| `GameDataSetEnumByHash` | `0x3E0980` | `0x397A20` | `GameDataMgr*`, `u32 value`, `u32 hash` | not listed | Writes an enum by its own hash. |
| `BoolExpEvaluate` | `0x3E29E0` | `0x399D20` | not listed | not listed | Evaluates a GameData condition expression (BoolExp); the pack lists no signature. |
| `BoolExpCompareEnumOrder` | `0x4048F0` | `0xA07490` | not listed | not listed | Compares the order of two enum values for the BoolExp evaluators; no signature listed. |
| `PouchAddContent` | `0x110D570` | `0x11378F0` | not listed | not listed | Adds a content (item, ammo, rupees...) to the pouch. Behaves differently in 1.0.0 (no separate notification, per the pack). |
| `PouchGetContentNum` | `0x5963E0` | `0x47B950` | not listed | not listed | How many of a content the pouch holds, by actor name; no signature listed. |
| `PouchInfoFind` | `0x58ED10` | `0x473490` | not listed | not listed | Finds a content's pouch info by actor name; no signature listed. |
| `PouchCategoryFromString` | `0x13FDD0` | `0x47AAF0` | `u32* out`, `const char** name` | bool | Converts a pouch category name to its number. |
| `PouchPushPickedUp` | `0xC6F620` | `0x2E34EF0` | not listed | not listed | Pushes a picked-up item's content into the pouch; no signature listed. |
| `PouchEquip` | `0xA7ACD0` | `0xA12F60` | `PouchMgr*`, `name`, `int mode`, `int flag` | not listed | Equips an item by actor name into its equipment slot (the pause menu passes a fixed mode). |
| `PouchIsEquipped` | `0xA71080` | `0xA0CA40` | `PouchMgr*`, `name` | bool-like (1 if the item is the one in its slot) | Whether the item is the one in its slot. |
| `PouchUnequip` | `0x33A6A40` | `0x3347170` | `PouchMgr*`, `name`, `int flag (0)` | not listed | The pause menu's unequip: finds the item's category and writes the empty string into that equip slot. |
| `DungeonAddSmallKey` | `0x3283160` | `0x3224110` | `DungeonMgr*`, `int count` | not listed | Adds small keys. |
| `DungeonSetBossKey` | `0x32830E0` | `0x32240E0` | `DungeonMgr*`, `bool` | not listed | Sets the boss key flag. 1.1.1 makes one extra call when the value is true; 1.0.0 only sets the flag. |
| `DungeonSetMap` | `0x3282FE0` | `0x3224080` | `DungeonMgr*`, `bool` | not listed | Sets the dungeon map flag. Same 1.0.0/1.1.1 difference as the boss key. |
| `DungeonSetCompass` | `0x3283060` | `0x32240B0` | `DungeonMgr*`, `bool` | not listed | Sets the compass flag. Same 1.0.0/1.1.1 difference as the boss key. |
| `EventRequest` | `0xD7A820` | `0xD3D2B0` | `EventMgr*`, `EventRequest*` | bool | Requests an event. |
| `GameDataGetIntByHash` | `0x163D20` | n/a | `GameDataMgr*`, `int* out`, `u32 hash` | not listed | Reads an int by its own hash. Only in the pack's sloperinaGZ notes, not in its symbol file; 1.1.1 only. |
| `GameDataSetIntByHash` | `0x163B70` | n/a | `GameDataMgr*`, `int value`, `u32 hash` | not listed | Writes an int by its own hash. Only in the pack's sloperinaGZ notes, not in its symbol file; 1.1.1 only. |

`GameDataGetIntByHash` / `GameDataSetIntByHash` come from the pack's sloperinaGZ notes (address labels from the 1.1.1 pack) and have no entry in the symbol file.

Hash scheme: the pack's engine notes say values are looked up by name hash through the GameDataMgr. Our key tables use Murmur3 hashes; this pack's notes were not compared for the hash function.

## Static check on our own 1.1.1 module

We loaded our own copy of the 1.1.1 main module in a disassembler, labelled the pack's offsets and counted references to each (structure only, nothing run). Confidence stays **likely**: the offsets are consistent with our build, which is not the same as knowing what each function does.

| Entry | References | Distinct callers |
|---|---|---|
| GameDataMgr pointer variable | 2,243 | 1,044 |
| PouchMgr pointer variable | 653 | 268 |
| EventMgr pointer variable | 425 | 280 |
| GameDataGetBool / Int / Enum | 138 / 77 / 48 | n/a |
| GameDataSetBool / Int | 83 / 51 | n/a |
| GameDataSetBoolByHash / EnumByHash | 119 / 28 | n/a |
| GameDataFindStruct | 125 | n/a |
| BoolExpEvaluate | 94 | n/a |
| PouchAddContent | 13 | n/a |
| DungeonAddSmallKey | 4 | n/a |

The pointer variables sit in the data area and the functions in code, with call counts that look like real call sites. The module has 185,387 functions after auto-analysis. The Ocarina Atlas offset conflict below is not settled by this: it supports the pack's pointer variable as a heavily used one, but Atlas's build is unknown.

## Cross-check against our live-memory docs

| Topic | Ours | Theirs | Result |
|---|---|---|---|
| GameDataMgr location | live-memory-emulators: Atlas reads a u64 at main+0x04E90CE8 and expects an object vtable at main+0x04C58270 | pointer variable at main+0x4E842A8 (1.1.1) / main+0x4E13E48 (1.0.0) | **differ, checked in our 1.1.1 module** ([mod-offsets-verification.md](mod-offsets-verification.md)): `0x4E842A8` is the GameDataMgr (factory `0x11FCF90`, table layout matches the Cheat GUI config; confirmed). The Atlas pair `0x4E90CE8`/`0x4C58270` is a consistent pair for a different 0xAE8-byte singleton (factory `0xEA4660`), so Atlas's GDM offset is likely not the GameDataMgr in 1.1.1; Atlas's record vtables (`0x4C20658`, `0x4C20718`, `0x4C20E98`) do match 1.1.1 element classes. |
| Engine vtable main+0x4B63438 | live-memory.md: found live in two ports (confirmed) | no vtable at that offset in the pack | **exists in our module**: a constructed vtable (data array of code pointers, referenced only by one 5 KB function at `0x2E43210`); health-record role likely, see [mod-offsets-verification.md](mod-offsets-verification.md). The pack just does not name it. |
| GameData is the store the saves come from | live-memory.md: live tables are a copy of the GameData store | engine notes: flags and values are looked up by name hash through the GameDataMgr | **agrees**: Consistent in kind only; hash scheme not compared. |

## Uncertainties

- No offset here has been tried on a running game by us.
- The pack's author credits some names to disassembly and others to a contributor's findings; we did not separate them.
- The Atlas-vs-pack GameDataMgr offsets differ and the Atlas build is unnamed (see above).

**Versions read:** the pack's summary of sloperina is in its [sloperina findings page](https://github.com/Kabosune/oot-remake-modding/blob/df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498/docs/sloperina-findings.md); sloperina itself was read at [PracticeROM/sloperina](https://github.com/PracticeROM/sloperina/blob/0459b7a2bff5e0aa4fe44173436730cfab6d11b6/docs/FINDINGS.md) at `0459b7a2`. Atlas is [antonioalvromero/Ocarina-Atlas](https://github.com/antonioalvromero/Ocarina-Atlas/blob/4ae9f3c985741be118a130aef1be7a85804070cd/src/lib/lichii/memory-reader.ts) at `4ae9f3c9`.
