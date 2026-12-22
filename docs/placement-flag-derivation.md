# Placement to save-flag derivation (build 1.1.1)

Machine-readable: [../data/placement-flag-derivation.json](../data/placement-flag-derivation.json). Build `E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348` (game 1.1.1); offsets are into `main` (Ghidra address = `0x7100000000` + offset), not valid on other builds.

Method: static reading of the code in a private Ghidra project on the maintainer's own install, plus hash checks against OOTRR's `flag_names.tsv` and aggregate counts from the install's GameDataList. Nothing from game files (no placement lists, ids or code) is stored here; only structure and rules in our own words. Static analysis is at most **likely**; a rule is **confirmed-by-reproduction** only where it recomputes a hash we already hold.

## Result in one paragraph

A placed actor's save flags are keyed by its 64-bit placement id (the Banc record's `Hash`). The named 32-bit Bool is `Murmur3_x86_32(seed 0, "<Struct>.<member>")` where the member name is the id as an unsigned decimal (or `IsGoldSkullDead_<decimal id>`); the 64-bit flag table additionally holds the id and `id xor 2`. So keys for every placement follow from a placement list plus the placement's family. The family (chest, NPC, scrub, ...) comes from the actor class and is not recovered here.

## Loading path

| Fact | Confidence | Evidence |
|---|---|---|
| `BANC_LOAD` is main+0xBFBA50 and has one static caller (main+0xBFAC20); it also calls itself for sub-Bancs | likely | xref scan; decompiled body |
| The Banc file is `Banc/<name>.byml`, path built in main+0x016C20 | likely | rodata format string reference |
| Top-level keys read: `FilePath`, `AiGroups`, `Actors`, `Links`, `Rails` | likely | decompiled `BANC_LOAD` |
| Per `Actors` entry the parser (main+0x3AF2EA0) fills a placement struct, then main+0x3AE72B0 spawns the actor; `BANC_LOAD` also stores `{u64 Hash, u32 slot}` (16 bytes) per actor in a sorted table | likely | decompiled loop |
| `Links` and `Rails` entries name actors by `Hash` (binary search over that table), with `Dst` and `Name` | likely | decompiled body |

## Placement record (`Actors` entry)

| Field | Type | Dest in parsed struct | Meaning | Confidence |
|---|---|---|---|---|
| `Gyaml` | string | +0x28 (pointer) | Actor definition file path; flag at +0x74 set when the path does not start with 'Work/' | likely |
| `Hash` | u64 | +0x38 | Placement id; Links and Rails entries refer to actors by this value (binary search over a sorted {u64 hash, u32 slot} table, 16-byte entries) | likely |
| `Name` | string(hash) | +0x30 | Placement name | likely |
| `SRTHash` | u64 | +0x40 | Hash of the scale/rotate/translate triple | guess |
| `Dynamic` | container | +0x50 | Per-instance parameter dictionary (where per-instance overrides such as flag-name parameters live) | guess |
| `Phive.Placement.GroupGUID` | u64 | +0x48 | Physics placement group id | likely |
| `Translate / Rotate / Scale` | 3 x float each | +0x00..+0x20 | Transform | likely |
| `Bakeable` | bool | +0x70 bit0 | Bake flag | guess |

No field named `IsGet` or `IsOpen` exists in the record. The flag is not a record field: it is derived from `Hash` (below) or carried in the actor's own parameters as a pre-hashed u32.

## Derivation rules

| # | Rule | Confidence | Evidence |
|---|---|---|---|
| R1 | Every GameData key hash is Murmur3 x86_32 (seed 0) of the text 'Struct.Member'. | confirmed | 4,061 of 4,061 OOTRR names reproduce their hash; consistent with docs/gamedata-key-tables.md (4,805 of 4,805) |
| R2 | Per-placement Bool families are structs whose member name is derived from the placement id written as unsigned decimal (no padding): member = '<id>' (IsTreasureBoxOpen, IsGoBackHome, IsPlantedMagicBean_SmallFarm, the three Scrub families, IsCounterAlreadyStarted, IsChainLockDoorOpen, IsDoorKeepOpen, IsOpenHole) or 'IsGoldSkullDead_<id>' (IsGoldSkullDead). Full key = Murmur3('<Struct>.<member>'). | confirmed | 0x7001F17C (seen in play) = Murmur3('IsTreasureBoxOpen.15856256242099990922'); 0x0EA180A0 = Murmur3('IsGoBackHome.11271556320072678979'); 0x274B7E3D = Murmur3('IsPlantedMagicBean_SmallFarm.17500344509500247365'). For the 100 IsGoldSkullDead rows, 0x1A9D30E9 = Murmur3('IsGoldSkullDead.IsGoldSkullDead_186694424287048567') and the member hash is in the GameDataList struct's member list |
| R3 | At run time the game does not join strings for chests and similar actors: ActorInit hashes the decimal text of the actor's u64 id (actor +0x88) into a u32 stored at actor +0x8; that is the member hash. The struct is addressed by its own hash (chest struct 'IsTreasureBoxOpen' = 0xCE0C4DFE, an instanced struct, instance count > 1) and the typed lookup is called with the member hash. Gold Skulltula map markers instead build the text 'IsGoldSkullDead_<id>' with snprintf. | likely | decompiled ActorInit (constant 0xCE0C4DFE equals Murmur3('IsTreasureBoxOpen')); 206 of 206 IsTreasureBoxOpen member hashes in the GameDataList struct equal Murmur3 of the decimal id |
| R4 | The 64-bit flag table (Bool64bitKey, sorted by u64 key in memory, 16-byte entries, state byte at +0xC bit0) holds TWO keys per placement of these families: the placement id X and X xor 2. ActorInit looks up X (sets actor state bit 0x8, and if the state byte is set, marks the actor inactive via +0x98 bit0) and X xor 2 (sets actor state bit 0x10, no deactivation seen). The Gold Skulltula map loader tests X xor 2. | likely | all 100 IsGoldSkullDead ids and all 206 IsTreasureBoxOpen ids have both X and X^2 present as Bool64bitKey hashes; 51/51 per Scrub family too; the 122 keys in keys64.json are all present, 100 of their X^2 partners are too |
| R5 | Saved 64-bit keys in keys64.json are the plain placement ids (Banc 'Hash'), e.g. a Gold Skulltula or heart container id, not X xor 2. | likely | 100 of 122 keys64 ids equal the id inside an OOTRR IsGoldSkullDead name; 0 equal it only after xor 2 |
| R6 | Room clear state is not per placement: struct 'DungeonRoomStep.<Dungeon>.DungeonRoomNNN' style names are per room (see docs/rooms.md), member names ClearRoom/Step/ClearAutoSave etc.; they are not derived from placement ids. | likely | OOTRR names 'DungeonRoomStep.<Dungeon>.DungeonRoomNNN.<Member>' (2,913 rows) contain no 64-bit id |
| R7 | Actors can carry a Presence parameter with FlagName (string): ActorInit hashes the string (name text as given, Murmur3 seed 0) and reads it from the Bool table, falling back to the BoolExp table, to decide presence. | likely | decompiled ActorInit, both table lookups |
| R8 | Heart pieces and map facilities carry GameDataHashName (a string name) and up to two u64 hashes HeartPieceHash0/1 in the map Facility list; these are explicit, not derived. | likely | Facility loaders read those keys |
| R9 | Many actor parameter structs store pre-hashed u32 flag references (e.g. SpawnLiftableGameDataHash, DefeatedNumGameDataHash, EnableGameDataHash, GameDataHash, LifeGameDataHash): the hash is data, not computed from the placement id. | likely | parameter reflection tables list these names as u32 fields |

## Families (member rule, id coverage)

`id in 64-bit` and `id^2 in 64-bit` count placement ids that appear as `Bool64bitKey` entries in the install's GameDataList (aggregate counts only).

| Struct | Struct hash | Member | Rows | id in 64-bit | id^2 in 64-bit | Example (hash = name) | Confidence |
|---|---|---|---|---|---|---|---|
| `IsTreasureBoxOpen` | `0xCE0C4DFE` | `<decimal id>` | 206 | 206 | 206 | `0x7001F17C` = `IsTreasureBoxOpen.15856256242099990922` | confirmed-by-reproduction |
| `IsGoldSkullDead` | `0xAD201C8E` | `IsGoldSkullDead_<decimal id>` | 100 | 100 | 100 | `0x1A9D30E9` = `IsGoldSkullDead.IsGoldSkullDead_186694424287048567` | likely |
| `IsGoBackHome` | `0x5522E472` | `<decimal id>` | 49 | 0 | 0 | `0x0EA180A0` = `IsGoBackHome.11271556320072678979` | confirmed-by-reproduction |
| `IsPlantedMagicBean_SmallFarm` | `0x820C6B5E` | `<decimal id>` | 11 | 0 | 0 | `0x274B7E3D` = `IsPlantedMagicBean_SmallFarm.17500344509500247365` | confirmed-by-reproduction |
| `IsAttacked_ScrubBusiness` | `0x67003A3A` | `<decimal id>` | 51 | 51 | 51 |  | likely |
| `HaveTalked_ScrubBusiness` | `0x22CD1003` | `<decimal id>` | 51 | 51 | 51 |  | likely |
| `IsNPC_ScrubBusiness` | `0x169A147C` | `<decimal id>` | 51 | 51 | 51 |  | likely |
| `IsCounterAlreadyStarted` | `0x1471894A` | `<decimal id>` | 17 | 17 | 0 |  | likely |
| `IsChainLockDoorOpen` | `0x5DCE1B79` | `<decimal id>` | 56 | 0 | 0 |  | likely |
| `IsDoorKeepOpen` | `0x8957D5D9` | `<decimal id>` | 26 | 0 | 0 |  | likely |

## How to compute keys from a placement list

1. Take the placement id (Banc actor 'Hash', u64) as an unsigned decimal string.
2. 32-bit Bool key = Murmur3_x86_32(seed 0) of '<Struct>.<member>' with the struct/member rule of the placement's family (table 'families').
3. 64-bit flag keys for the same placement: id and id xor 2 (Bool64bitKey table), where the family has them.
4. Which family a placement uses (chest vs NPC vs Scrub) comes from its actor class, not from the id: the class-to-family map is not recovered here.

Example (reproduces a key seen in play): placement id `15856256242099990922` in the chest family gives `Murmur3("IsTreasureBoxOpen.15856256242099990922")` = `0x7001F17C`.

## Functions

| Name | main offset | Role | Confidence |
|---|---|---|---|
| BANC_LOAD | `0xBFBA50` | Loads one Banc (area placement file); reads Actors, AiGroups, Links, Rails; recurses for sub-Bancs | likely |
| BancLoadCaller | `0xBFAC20` | Only static caller of BANC_LOAD (1 call site) | likely |
| BancPathFormat | `0x016C20` | Builds the file path from the pattern 'Banc/<name>.byml' | likely |
| BancActorRecordParser | `0x3AF2EA0` | Parses one record of the Actors array into a placement struct | likely |
| BancActorSpawn | `0x3AE72B0` | Creates the actor from a parsed record (called once per record from BANC_LOAD) | likely |
| ActorInit | `0x5AF0E0` | Actor initialiser: formats the actor's u64 id as decimal text, Murmur3-hashes it into a u32 member hash, looks up the id and id^2 in the 64-bit flag table, looks up the per-id Bool in struct 0xCE0C4DFE, evaluates the Presence.FlagName condition | likely |
| GoldSkulltulaMapLoader | `0xB65260` | Reads the CollectSign list (InstanceID per Gold Skulltula), builds the member name 'IsGoldSkullDead_<decimal InstanceID>' with snprintf and hashes it; checks the 64-bit flag table with InstanceID^2 | likely |
| FacilityMapLoaders | `0xB63320 / 0xB646E0 / 0xB64E60 / 0xB643A0` | Read the Facility list (InstanceID, IconType, Trans, GameDataHashName string, HeartPieceHash0/1 u64) | likely |
| Murmur3_32 | `0x1739E0` | Murmur3 x86_32 over a NUL-terminated string, seed in 2nd argument (0 for GameData keys) | likely |
| U64ToDecimal | `0x5B26B0` | Writes an unsigned 64-bit number as decimal digits | likely |

## Consistency with other docs

- [randomizer-crossref.md](randomizer-crossref.md): OOTRR/Clawshot object ids are the Banc `Hash` placement ids; the OOTRR flag names are exactly the rules above. Per-room names (`DungeonRoomStep.*`) are per room, not per placement.
- [key-name-leads.md](key-name-leads.md): the 53 leads (IsGoBackHome, IsPlantedMagicBean_SmallFarm, IsTreasureBoxOpen) are all instances of rule R2; IsGoBackHome and IsPlantedMagicBean ids are not in the 64-bit table, so those keys are named Bools only.
- [gamedata-key-tables.md](gamedata-key-tables.md): the joined-string hash rule (R1) and the typed tables; the 64-bit table here is searched by binary search (sorted array in memory), unlike the 32-bit tables.

## Open

- Whether the saved 64-bit entry for a placement is X (keys64 shows plain ids) while the map loader tests X xor 2: role of the pair partner unknown (a second state such as 'seen' or 'collected on map').
- Which actor classes map to which family (chest, pot, grass, rupee, enemy counters): the class parameter that selects the struct was not traced.
- Where ActorInit's +0x88 u64 is written from the Banc record (Hash vs a derived value): expected Hash, not traced end to end.
- Single (unpaired) Bool64bitKey entries (2,895 of 11,657 keys) and IsGoBackHome/IsPlantedMagicBean ids that are not in the 64-bit table: origin unknown.
- Pots, grass, rupee and heart-piece pickup flags: no per-id named family found; heart pieces use explicit hashes (R8), others probably the 64-bit table only.

**Versions read:** [ootrando/ootrr](https://github.com/ootrando/ootrr/blob/ac51690817cffe63d3fb201b8ed88cdb935753e0/data/flag_names.tsv) at `ac516908`, which holds the 4,061 names counted here; [hiKareeem/Clawshot](https://github.com/hiKareeem/Clawshot/blob/fd03e78b53b9551232503e2f7afe4f94764240a9/src/clawshot/data/locations.toml) at `fd03e78b`; [Kabosune/oot-remake-modding](https://github.com/Kabosune/oot-remake-modding/blob/df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498/symbols/e0f3ccfa.toml) at `df9c4268` for labels.
