# GameDataList record formats, BoolExp opcodes and reset-type bits (build 1.1.1)

Machine-readable: [data/gamedatalist-record-formats.json](../data/gamedatalist-record-formats.json). Companion to [gamedatalist-facts.md](gamedatalist-facts.md) (counts) and [reset-types.md](reset-types.md) (reset values). Facts only; no game or mod file content is reproduced.

## How this was derived

- The stock list (main build `E0F3CCFA...`, 1.1.1) was read from the maintainer's own install and diffed, record by record, against every modded `GameDataList.Product.110` found in the surveyed mods ([gamebanana-mods-survey.md](gamebanana-mods-survey.md)): 742264 (5 variants), 742285, 743296 (2), 745622 (4), 746031, 746032, 752905, 756154 (2). That is 17 modded 1.1.1 lists.
- Mod 743269 ships no list: its installer patches the stock list byte-wise (clone a template record, rewrite fields, append), so its code documents the layout, the term encoding and the metadata rule. Mod 745121 ships no list (enemy actor stats and a code module), so it contributes nothing here.
- Mods are mostly CC BY-NC-ND; only structural facts (field names, types, counts, rules) are recorded. Confidence: **confirmed** = reproduced in the stock file and at least one mod; **likely** = consistent with all data but not separable from a close alternative; **guess** = pattern only.

## Container

| Fact | Value | Confidence |
|---|---|---|
| Format | BYML version 7, big-endian (magic BY), root dict {Data, MetaData} | confirmed |
| Key table | 50 key names, sorted; dict keys are indices into it | confirmed |
| Data | Data is a dict of 26 type names (sorted), each an array of record dicts (type 0xC1) with no global ordering | confirmed |
| Strings | positional value strings (Enum RawValues, String defaults); mods replace it wholesale and keep stock indices fixed | confirmed |
| Node types used | bool 0xD0, s32 0xD1, f32 0xD2, u32 0xD3, u64 0xD5, string 0xA0, array 0xC0, dict 0xC1 | confirmed |

## Record layout per type

Every record is a dict. Node type of each field is the same for every record of the type. `Hash` is u32 except `Bool64bitKey` (u64); `ResetTypeValue` and `SaveFileIndex` are s32 (mods write `SaveFileIndex` -1 as 0xFFFFFFFF); `DefaultValue` has the type's own value type.

| Type | Records | Fields (node type) |
|---|---|---|
| Binary | 11 | DefaultValue u32, Hash u32, ResetTypeValue s32, SaveFileIndex s32 |
| BinaryArray | 2 | ArraySize u32, DefaultValue u32, Hash u32, OriginalSize u32, ResetTypeValue s32, SaveFileIndex s32 |
| Bool | 11292 | DefaultValue bool, Hash u32, ResetTypeValue s32, SaveFileIndex s32 |
| Bool64bitKey | 11657 | ExtraByte s32 (2424 of 11657), Hash u64, ResetTypeValue s32, SaveFileIndex s32 |
| BoolArray | 13 | DefaultValue bool, Hash u32, OriginalSize u32, ResetTypeValue s32, SaveFileIndex s32, TotalSize u32 |
| BoolExp | 884 | Hash u32, ResetTypeValue s32, SaveFileIndex s32, Values array<array> |
| Enum | 130 | DefaultValue u32, Hash u32, RawValues array<string>, ResetTypeValue s32, SaveFileIndex s32, Values array<u64> |
| EnumArray | 14 | DefaultValue u32, Hash u32, OriginalSize u32, RawValues array<string>, ResetTypeValue s32, SaveFileIndex s32, Size u32, TotalSize u32, Values array<u64> |
| Float | 89 | DefaultValue f32, Hash u32, ResetTypeValue s32, SaveFileIndex s32 |
| FloatArray | 4 | DefaultValue f32, Hash u32, OriginalSize u32, ResetTypeValue s32, SaveFileIndex s32, TotalSize u32 |
| Int | 1259 | DefaultValue s32, Hash u32, ResetTypeValue s32, SaveFileIndex s32 |
| Int64 | 33 | DefaultValue s64, Hash u32, ResetTypeValue s32, SaveFileIndex s32 |
| Int64Array | 4 | DefaultValue s64, Hash u32, OriginalSize u32, ResetTypeValue s32, SaveFileIndex s32, TotalSize u32 |
| IntArray | 156 | DefaultValue s32, Hash u32, OriginalSize u32, ResetTypeValue s32, SaveFileIndex s32, TotalSize u32 |
| String16 | 1 | DefaultValue string, Hash u32, ResetTypeValue s32, SaveFileIndex s32 |
| String32 | 2 | DefaultValue string, Hash u32, ResetTypeValue s32, SaveFileIndex s32 |
| String64 | 54 | DefaultValue string, Hash u32, ResetTypeValue s32, SaveFileIndex s32 |
| String64Array | 5 | DefaultValue string, Hash u32, OriginalSize u32, ResetTypeValue s32, SaveFileIndex s32, TotalSize u32 |
| Struct | 874 | DefaultValue array<dict>, Hash u32, ResetTypeValue s32, SaveFileIndex s32, Size u32 (8 of 874) |
| UInt | 97 | DefaultValue u32, Hash u32, ResetTypeValue s32, SaveFileIndex s32 |
| UInt64 | 6 | DefaultValue u64, Hash u32, ResetTypeValue s32, SaveFileIndex s32 |
| UInt64Array | 4 | DefaultValue u64, Hash u32, OriginalSize u32, ResetTypeValue s32, SaveFileIndex s32, TotalSize u32 |
| UIntArray | 33 | DefaultValue u32, Hash u32, OriginalSize u32, ResetTypeValue s32, SaveFileIndex s32, TotalSize u32 |
| Vector3 | 26 | DefaultValue dict{x:f32,y:f32,z:f32}, Hash u32, ResetTypeValue s32, SaveFileIndex s32 |
| WString16 | 2 | DefaultValue string, Hash u32, ResetTypeValue s32, SaveFileIndex s32 |
| WString16Array | 2 | DefaultValue string, Hash u32, OriginalSize u32, ResetTypeValue s32, SaveFileIndex s32, TotalSize u32 |

Notes:

- `Enum` / `EnumArray`: `Values` is a u64 array of member-name hashes (murmur3 seed 0), `RawValues` the names in the same order, `DefaultValue` the hash of the default member. Array types add `OriginalSize` and `TotalSize` (the 10-wide and 256-wide arrays have `OriginalSize` 1); `BinaryArray` also has `ArraySize` 10; `EnumArray` and 8 `Struct` records have a `Size`.
- `Struct`: `DefaultValue` is an array of `{Hash, Value}` members: `Hash` is the murmur3 of a member name (an instance id, item name or sub-key) and `Value` is the key hash of the member's value (8,239 Bool, 1,027 Int, 805 nested Struct, 154 IntArray and others in stock). A struct holds only link data; reset 0, save file -1. confirmed
- `Vector3` default is a dict `{x, y, z}` of f32.

## Appending records (what a mod must do)

| Rule | Evidence | Confidence |
|---|---|---|
| Order: 14 of the 17 modded 1.1.1 lists append new records at the end of each type array with the stock order unchanged; the Paraglider list (742285) inserts its Bool, Int and Struct records in the middle (stock order kept) and its Bool64bitKey record, like the 743296 ones, at the sorted position; stock Bool64bitKey is one ascending run while the other types are unsorted (Bool has 5,666 ascending runs), so record order is not required for the 32-bit types | 17 modded lists vs stock | confirmed |
| Save size: +8 bytes in MetaData.AllDataSaveOffset, AllDataSaveSize, SaveDataOffsetPos[0] and SaveDataSize[0] for every added record with SaveFileIndex 0 (Bool, Bool64bitKey, Int, Enum counted alike); 0 for SaveFileIndex -1 | all 17 lists; for example 742264 +6 saved Bool = +48, 743296 male +71 saved records = +568, 756154 +4 saved Int (6 transient Int add 0) = +32 | confirmed |
| New item: a new item adds Bool IsGet.<item> + Bool HavePlayedGetEvent.<item> + Int PouchData.<item>.StockNum (reset 32, file 0) and one Struct member per family struct (IsGet, HavePlayedGetEvent, PouchData) pointing at the new key; PouchData's member points at a one-member Struct whose member key hash is murmur3 "StockNum" (0x22344481) | 742285, 743296 | confirmed |
| Struct: Struct record: Hash, DefaultValue = array of {Hash: member-name hash, Value: key hash or nested Struct hash}, ResetTypeValue 0, SaveFileIndex -1; the 874 stock Structs hold 8,239 Bool, 1,027 Int and 805 Struct member targets | stock and mods | confirmed |
| A mod that adds string-valued members (Enum `RawValues`) replaces the string table and keeps every stock index fixed; the key table is untouched | 743269 installer | confirmed |
| Mod-added transient records (`SaveFileIndex` -1) copy a stock transient record of the same type as template; mod-added saved ones copy a saved record (reset 8, file 0) | 743269, 745622, 756154 | confirmed |

## BoolExp

BoolExp record: Hash, ResetTypeValue (0 or 8), SaveFileIndex -1, Values = array of terms; each term is an array of u64 elements [opcode] or [opcode, operand] ([opcode, key, index] for opcode 8); opcode-16 constants are s32.

Evaluation: postfix (RPN) over a boolean stack; opcodes 2 and 16 attach a constant to the preceding comparison; every one of the 884 stock expressions leaves exactly one value. Only 14 opcodes occur: 0, 1, 2, 3, 4, 5, 8, 10, 11, 12, 15, 16, 18, 19 (so 6, 7, 9, 13, 14, 17 are unused in 1.1.1).

| Opcode | Name (ours) | Terms | Operand | Effect | Stock uses | Confidence | Evidence |
|---|---|---|---|---|---|---|---|
| 0 | Bool | 2 | Bool key hash | push the Bool value | 362 | confirmed | mod 743269 documents 0 = Boolean flag and builds flag terms with it; all 362 stock uses name a Bool |
| 1 | EnumEquals | 2 | Enum key hash, followed by an opcode-2 term | push (enum value == the next term's member) | 91 | confirmed | mod 743269 builds quest-step completion as (1, step enum), (2, Complete); of 91 stock uses 37 compare with the last member (named Complete, the <X>_IsCompleted_Exp family) and the rest with an intermediate state (for example AfterWonGambleRace, HorseRidingPlaying) |
| 2 | EnumMember | 2 | member-name hash (an entry of the preceding enum's Values) | operand constant of the preceding opcode 1/11/12; pushes nothing | 367 | confirmed | all 367 stock opcode-2 terms directly follow an opcode 1, 11 or 12 term and the hash is in that enum's Values list |
| 3 | And | 1 | none | pop 2, push logical AND | 305 | confirmed | mod 743269 documents 3 = AND; its expressions (A, B, 3) match the stock names |
| 4 | Or | 1 | none | pop 2, push logical OR | 213 | confirmed | mod 743269 emits 4 where a stage requires any of two flags (3 for all); stock DreamWorldPlate_* = Undefeated OR Defeated |
| 5 | Not | 1 | none | pop 1, push logical NOT | 131 | confirmed | mod 743269 documents 5 = NOT; Moon Mask and Hyrule Survivors expressions use (flag, NOT, AND) |
| 8 | BoolArrayElement | 3 | BoolArray key hash, element index | push element [index] of the BoolArray | 7 | likely | the 7 stock uses are one BoolArray of size 7 (MiniGame_CatchCucco_PutsInFence) indexed 0..6, matching the 7 named per-element expressions |
| 10 | Expression | 2 | BoolExp key hash | push the value of another BoolExp (evaluated by hash; the target may be defined later in the list) | 356 | confirmed | mod 743269 documents 10 = nested expression and references stock expressions by hash; 327 of 356 stock references point to a later record; no cycles, no dangling target |
| 11 | EnumBefore | 2 | Enum key hash, followed by an opcode-2 term | push (enum member index < the next term's member index) | 5 | likely | only 5 uses, all as NOT(11 Step03) AND NOT(12 Step04) of one step enum, which reads as Step03 <= step < Step04 for the item-swap NPC rows |
| 12 | EnumAtLeast | 2 | Enum key hash, followed by an opcode-2 term | push (enum member index >= the next term's member index); whether it is >= or > is not separable | 271 | likely | 271 uses, 264 against middle members, named <Quest>_IsAfter_<Step>_Exp; the five-row item-swap pattern above pairs it with opcode 11 |
| 15 | IntEquals | 2 | Int key hash, followed by an opcode-16 term | push (value == constant) | 167 | likely | UndefeatedEnemyAfterGameClear_* = (15 DefeatedEnemyNum, 0) AND flag; DreamWorld_CompleteStatue = (15 UnopendEnemyNum, 0); the pair with opcode 19 (> 0) gives HaveDefeatedEnemy_*; strict ==/<= not separable for n=0 |
| 16 | IntConstant | 2 | s32 constant (stock 0..100) | operand constant of the preceding opcode 15/18/19; pushes nothing; stored as s32 where other term elements are u64 | 310 | confirmed | all 310 stock opcode-16 terms follow an opcode 15, 18 or 19 term; node type is s32 |
| 18 | IntLess | 2 | Int key hash, followed by an opcode-16 term | push (value < constant) | 6 | likely | LonLonRanch_WonFirstRoundGambleRace and MiniGame_DampeRace_IsClearLeastOnce are (18 count, 1) NOT = count >= 1; ScrubBusinessSeed_IsSellingDekuShield = child AND (18 StockNum, 1) AND IsGet |
| 19 | IntGreater | 2 | Int key hash, followed by an opcode-16 term | push (value > constant) | 137 | likely | 137 uses, 136 with constant 0, all HaveDefeated* on DefeatedEnemyNum.<actor> (the complement of opcode 15 with 0) |

The names are ours (the game's names are not in the data). Opcode meanings that are only `likely` hinge on the stock expression names (recovered names in the private key list) and the logic of the mod-built expressions; strictness of the comparisons (`>` vs `>=`, `==` vs `<=`) is not separable where the constant is 0 or the member is a boundary.

Worked examples (names are stock or mod-published names): the Hyrule Survivors mod builds "adult-only schedule" as `[flag child, NOT]` then the stock condition then `AND`: terms `(0,h) (5) (0,k) (3)`; the Moon Mask mod uses `(0,a) (0,b) (5) (3)` = a AND NOT b; mod 743269 completes a quest step with `(1, stepEnum) (2, hash("Complete"))`; stock `Npc_Hylia_049_Adult_ShowItemReplace_PocketEgg` = `NOT(11 step < Ready) AND NOT(12 step >= EggHatched)`, i.e. Ready <= step < EggHatched.

Stock statistics: 884 expressions; term lengths 1 (649), 2 (2072), 3 (7, opcode 8 only); at most 26 terms in one expression; no cycles, no dangling nested reference; every expression leaves exactly one value on the stack.

## Reset types

`ResetTypeValue` is a **bit mask** of reset triggers (the runtime entry already calls it a reset mask, see [gamedata-container-path.md](gamedata-container-path.md)). The 19 stock values (counts identical to [reset-types.md](reset-types.md), 26,654 keys) decompose into bits 0-8:

| Bit | Mask | Meaning | Confidence | Evidence |
|---|---|---|---|---|
| 0 | 1 | unknown | guess | set on 183+525+19+676+125 keys, mostly SaveFileIndex -1 and NPC/hint/dialogue flags; no mod toggles it |
| 1 | 2 | unknown (shop sold-count counters) | guess | 104 of its 105 keys are Shop_SoldNum.<shop>.<n> |
| 2 | 4 | options reset (all 17 keys are OptionData.* in option.sav) | guess | only users are OptionData.* with SaveFileIndex 1 |
| 3 | 8 | cleared by a new game / save-slot reset; the normal persistent saved flag | likely | set on 10,468 keys stored in progress.sav and on the 2,611 HavePlayedEvent.* flags; the quest mod 743269 clones a stock reset-8 saved Bool as the template for every saved flag it adds |
| 4 | 16 | cleared when the scene is destroyed (per-scene / per-room state) | likely | stock key DebugParam.IsGameDataAllResetOnSceneDestroy carries 24; all 206 IsTreasureBoxOpen.* carry 24; the Hyrule Survivors mod gives its Temple-of-Light chests reset 8 with the comment that they survive ordinary departures and room resets, unlike the native chest value (24) |
| 5 | 32 | unknown (item stock counts and time-trial records) | guess | all 110 PouchData.*.StockNum keys and the DreamWorld time-trial keys; mods adding an item copy reset 32 for its StockNum |
| 6 | 64 | respawning placement (64-bit entries); only seen as 88 = 8+16+64 | guess | only on 2,444 Bool64bitKey records; stock 24-valued 64-bit keys include the named gold skulltulas and heart pieces/containers that never respawn |
| 7 | 128 | unknown (boss retry counters, 160 = 128+32) | guess | DungeonInfo.*.BossRetryNum only |
| 8 | 256 | unknown (per-instance scrub-business and 64-bit entries, 264/280/288) | guess | HaveTalked_/IsAttacked_ScrubBusiness.<id> and 1,911 Bool64bitKey records |

| Value | Keys | Bits | Save file (index:count) | Examples |
|---|---|---|---|---|
| 0 | 1474 | - | -1:1408, 0:5, 1:15, 2:44, 3:2 | DungeonRoomStep.* (613 named), PouchData.* counters, CaptionData.* |
| 1 | 183 | 1 | -1:137, 0:46 | BlewOcarinaByGossipStone.*, Npc balloon/hint flags |
| 2 | 105 | 2 | -1:1, 0:104 | Shop_SoldNum.<shop>.<n> (104 of 105) |
| 4 | 17 | 4 | 1:17 | OptionData.* (all 17, SaveFileIndex 1) |
| 8 | 11454 | 8 | -1:970, 0:10468, 1:14, 2:2 | HavePlayedEvent.*, HaveTalked.*, IsGet.*, DungeonRoomStep.*; mod-added quest flags |
| 9 | 525 | 1+8 | -1:201, 0:324 | NaviHint.*, Npc_* temporary flags; mod-added transient counters (SaveFileIndex -1) |
| 10 | 7 | 2+8 | -1:2, 0:5 | MiniGame_*_Dead, KakarikoVillage_CarpentersTalk01/02 |
| 11 | 19 | 1+2+8 | -1:10, 0:9 | GraveYard_Hylia_030_Anger*, KakarikoVillage_Npc_*_Action1 |
| 16 | 1 | 16 | -1:1 | 1 unnamed Bool (SaveFileIndex -1) |
| 24 | 7203 | 8+16 | -1:1, 0:7202 | IsTreasureBoxOpen.* (206/206), DefeatedEnemyNum.* (134), IsChainLockDoorOpen.*, DebugParam.IsGameDataAllResetOnSceneDestroy; stock 64-bit gold skulltula/heart keys |
| 25 | 676 | 1+8+16 | -1:100, 0:576 | IsGoldSkullDead.* (100, SaveFileIndex -1), 64-bit entries |
| 32 | 337 | 32 | -1:15, 0:322 | PouchData.*.StockNum (110/110), DreamWorld_TimeTrial.*, AutoPlacementFixedSpawnAreaSpawnNum.* |
| 33 | 125 | 1+32 | -1:114, 0:11 | Npc_*_GlassTruth, Npc_*_Choice* (114) |
| 40 | 2 | 8+32 | -1:1, 0:1 | ForestTemple_Room17_Switch_On_02, KakarikoVillage_Npc_Hylia_005_Adult_IsInHouse_2F |
| 88 | 2444 | 8+16+64 | 0:2444 | 2,444 Bool64bitKey entries (respawning placements), 2,424 with ExtraByte |
| 160 | 16 | 32+128 | -1:16 | DungeonInfo.*.BossRetryNum (all 16 SaveFileIndex -1) |
| 264 | 53 | 8+256 | -1:1, 0:52 | HaveTalked_ScrubBusiness.<id> (51) |
| 280 | 1911 | 8+16+256 | 0:1911 | 1,911 Bool64bitKey entries |
| 288 | 102 | 32+256 | 0:102 | IsAttacked_ScrubBusiness.<id>, IsNPC_* (102) |

Cross-check with [reset-types.md](reset-types.md): the doc's guesses stay consistent. 8 = on new game (bit 3, likely); 24 = per scene (it is 8+16, so a scene reset also applies on a new game); 0 = never reset, but 1,408 of its 1,474 keys have `SaveFileIndex` -1, i.e. they are runtime-only values rather than persistent saved ones; 88 and 280 are the 64-bit placement keys (24 plus bit 6 or bit 8). Not settled: what bits 0, 1, 2, 5, 7 and 8 trigger on (no mod changes them, no save evidence yet); a live test of one key per bit would settle them.

## Bool64bitKey ExtraByte

- Present on 2424 of 11,657 `Bool64bitKey` records, **all** with reset 88; absent on the other 9233 records (reset 24, 25, 280 and 20 of the 88s). Values seen: 1..30 and 129..157 (158 records have bit 7 set). node type s32. confirmed
- Mods 742285 and 743296 add 56 `Bool64bitKey` records without it (reset 24, file 0), so it is optional on load. confirmed
- The list stays ascending by hash, and mods insert at the sorted position (the saved 64-bit list is merged against the sorted table, see [gamedata-container-path.md](gamedata-container-path.md)). confirmed
- Meaning: not determinable from the file or any mod. The pattern (1..30 with bit 7 flagging 158 of them, only on respawning placements) is consistent with a small per-placement index or count plus a flag; **guess**. A runtime read of one reset-88 key before and after a respawn would test it.

## RSDB: PouchActorInfo (item rows)

BYML version 7, little-endian (magic YB), zstd with the game dictionary; root = array of 395 dicts, one per item, keyed by string __RowId, sorted ascending by __RowId. Rows touched by mods:

| Mod | Row | Fields | Position |
|---|---|---|---|
| 742285 | Item_Paraglider | BundleActorNum 1, IsAutoSaveAfterGet true, PouchCategory KeyItem, PouchGetType Large, PouchSpecialDeal None, PouchTabCategory KeyItem | sorted position (index 125 of 396) |
| 742264 | Weapon_Sword_ForgeRed | PouchCategory Weapon, WeaponType LargeSword, WeaponSubType ForAdult, PouchTabCategory Equipment, BuyingPrice 150, EquipmentPerformance 6, ActionGuideType EquipmentMenu, WeaponSheathName = actor-param path string | sorted position (index 392 of 396) |
| 755930 | Weapon_Shield_DarkLinkShield_DF | only BuyingPrice 80 and __RowId (a row may be nearly empty) | sorted position |
| 743402 | existing armour, gauntlet and boot rows | ChildEquipment (actor-param path string) added to 17 rows; WeaponSubType comma flag strings edited (ForAdult removed from Mirror/Biggoron/Master/Giant rows) | edit in place |
| 741615 | Weapon_Shield_Deku, Weapon_Shield_Hylian | WeaponSubType flag text case-edited (CanEat to CanEaT); flags are one comma-separated string | edit in place |

Most frequent fields (rows): __RowId 395, PouchCategory 389, PouchGetType 389, PouchSpecialDeal 389, PouchTabCategory 389, BundleActorNum 387, IsAutoSaveAfterGet 265, ActionGuideType 209, AssignableItem 143, BuyingPrice 116, SellingPrice 97, MaxNumGameData 59. A new item therefore needs a row here, a StockNum `Int` and `IsGet`/`HavePlayedGetEvent` Bools in the GameDataList (see above), plus an actor pack that the mods ship. Other RSDB tables (ActorInfo, GameActorInfo, EventSetting, GameAnalyzedEventInfo) are edited by 742264, 742285, 744578 and 755930 but were not diffed here. confirmed for PouchActorInfo.

## Module build ids seen in mod file names

| Build id | Module | Mods | Confidence | Evidence |
|---|---|---|---|---|
| `8E213F228D12C7B0F8C21C3CE81B95E214417369` | rtld | 744530, 744578 | confirmed | NSO build id at header 0x40 of the maintainer's exefs/rtld; the IPS patches sit at file offsets 0x3000 and 0x2840-0x2FC8 |
| `B0110087A7B339EF74588D3BD0B4DD5D5C7ABD0F` | subsdk0 | 743105 | confirmed | same read on exefs/subsdk0; IPS patch at 0x84870-0x85050 |
| `1643A838814F9C10C696F930ED681E7FA3FB9AF8` | sdk | - | confirmed | not used by any examined mod; listed for completeness |
| `E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348` | main | 738810, 737963, 740835 | confirmed | 740835 (all 15 profiles) ships an E0F3CCFA IPS32 patch of 50 four-byte records; 737963 ships an E0F3CCFA .ips.off of two records (984 B and 4 B); 738810 ships a 81,022,672-byte main whose NSO build-id field is E0F3CCFA (stock main is 81,022,676 bytes, so the field was not updated); 737963 ships an E0F3CCFA .ips.off |
| `5D0EC51BC6A3ACE5673E0741BD5FD08698F3A1FB` | subsdk9 (mod code, 740835) | 740835 | confirmed | build id field of the shipped 132,864-byte subsdk9 NSO; a mod module, not a game module |
| `5C40A09272C01AB7CDF730AD475656B8B9E2591F` | subsdk1 (mod code, 738810) | 738810 | confirmed | build id field of the shipped subsdk1; a mod module, not a game module |

So 8E213F22 and B0110087 are not other game builds: they are the NSO build ids of the 1.1.1 `rtld` and `subsdk0` modules, which the maintainer's install also carries (module file names in `exefs` equal the module build id). Mods 744530 and 744578 patch `rtld` as well as `main`; 743105 patches `subsdk0` as well as `main`. The survey line that called them unknown builds can be corrected. Mods 740835 and 737963 are large archives (106 MB and 67 MB), not small: 740835 (Super Hero Boost 0.12.1, 15 profiles) ships per profile a `main` IPS32 patch for E0F3CCFA (profile 01: 50 four-byte records) and a mod code module `subsdk9` (profile 01 build id above), plus animation sets, actor packs, banc files, event flows, GameParameter files, AutoPlacement params, UI textures and the resource size table, but no GameDataList and no RSDB; 737963 ships an E0F3CCFA `.ips.off` (two records), UI textures and a font, and no data lists. Mod 738810 ships a modified `main` whose build-id field is still E0F3CCFA (81,022,672 bytes against the stock 81,022,676), plus a mod module `subsdk1`.

## Fast Travel destination table (mod 737882)

See the section appended to [grant-and-warp-paths.md](grant-and-warp-paths.md).
