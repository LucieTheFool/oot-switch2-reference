# Item grant, dungeon item, event-flow and warp call paths (build 1.1.1)

Machine-readable copy: [data/grant-and-warp-paths.json](../data/grant-and-warp-paths.json). Build `E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348` (1.1.1) only.

**Method and confidence.** Static analysis of our own 1.1.1 `main` in a decompiler, starting from the symbol pack's labels ([gamedata-functions.md](gamedata-functions.md)). Nothing was run, hooked or tried in game. Every row is **likely** or **guess**; none is confirmed. Offsets are offsets into `main` (address - `0x80020000`). Member names were recovered by hashing candidate names (Murmur3 x86_32, seed 0) against the constants in the code, so a name is only given where the hash matched exactly.

## 1. Where the managers live

| Slot (main) | Holds | Note | Confidence |
|---|---|---|---|
| `0x4C7E0D0` | address of the PouchMgr pointer variable (`0x4E78E28`) | the pack lists the variable but no slot | likely |
| `0x4C7E180` | GameDataMgr pointer variable (`0x4E842A8`) | as in the pack | likely |
| `0x4C7E090` | EventMgr pointer variable (`0x4E94840`) | as in the pack | likely |
| `0x4C7E178` | pointer variable to the scene/world holder | holder +0x1F0 is a service container; DungeonMgr is entry 31 | likely |

Evidence for all rows: the code loads exactly these slots before each use.

## 2. Pouch grants: `PouchAddContent` (`0x110D570`)

Signature as read: `bool PouchAddContent(PouchMgr*, const char** nameRef, u32 category, int count, u32 reason, u32 flag6, u32 flag7, u32 flag8, u8 extra)` (likely).

| # | Argument | Meaning | Confidence |
|---|---|---|---|
| 0 | `PouchMgr*` | slot `0x4C7E0D0`, dereferenced twice | likely |
| 1 | `nameRef` | pointer to a record whose first 8 bytes point at the NUL-terminated content (actor) name | likely |
| 2 | `category` | 0..10, table below; normally from the row's category string via `PouchCategoryFromString` | likely |
| 3 | `count` | signed; the add-or-remove event action can pass negatives | likely |
| 4 | `reason` | 0 world pickup, 8 event push, 10 and 11 rebuild from GameData | likely |
| 5-8 | flags | bit 0 of #5: the clamped recursive call; #6: minigame overwrite-item branch; #7: quiet; #8 byte always 0 | guess |

Returns success in bit 0 (0 means nothing was added). The pickup path calls it as `(mgr, &name, category, 1, 0, 0, 0, quietBit, 0)`; that is the minimal grant. The UI notice is a separate call afterwards (notifier at `0x110D0B0`, arguments: success bit and reason); the wrapper at `0x110D020` does both.

Categories (11-entry name table behind `PouchCategoryFromString`, likely): 0 Weapon, 1 Bow, 2 Arrow, 3 Shield, 4 Armor, 5 Material, 6 KeyItem, 7 Rupee, 8 CureItem (bottle contents), 9 HeadArmor, 10 Boot.

Pouch row (from `PouchInfoFind`, likely): +0x28 and +0x40 name strings (+0x40 is the row name used in `PouchData.<row>` keys), +0x70 category string, +0xC4 int units per grant (stock added = units x count), +0xD4 int (KeyItem with 0 means a plain StockNum add), +0xFA byte flag.

How the kinds differ:

| Kind | Behaviour | Confidence |
|---|---|---|
| Rupees (7) | amount clamped so `PlayerStatus.CurrentRupee` stays within the wallet capacity (struct `PouchContentMaxNum`, member `Rupee`); excess dropped; returns 0 if nothing fits; sets `IsGet` for the row; PouchMgr +0x3BD4 and +0x3BD8 track the amount and new total | likely |
| Ammo (arrows, bombs, bombchus, seeds) | added = units x count; the excess over capacity (capacity getter `0x595CF0`) is subtracted; negative result returns 0. If `PlayerStatus.OverwriteItem` names the item (minigame ammo), the count goes to `OverwriteItemNum`, capped by `OverwriteItemMaxNum` | likely |
| Hearts | no heart category. `0x33AB1A0` mirrors `PlayerStatus.MaxLife` and writes `PlayerStatus.MPMax`; heart containers and pieces are not grants through this function | guess |
| Key items and equipment | add-int on `PouchData.<row>.StockNum`, set `IsGet.<row>`; equipment categories reach an equip step that was not traced | likely |

Mapping to our save keys (likely): `PouchData.<row>.StockNum` = add-int on struct `PouchData`, member `StockNum` (`0x22344481`); `IsGet.<row>` = set-bool on struct `IsGet` (`0xADE0EF78`), member = hash of the row name; `PlayerStatus.CurrentRupee` = member `0xC995BBB8` of the PlayerStatus key held at PouchMgr +0x3BC0; wallet capacity = `PouchContentMaxNum` (`0xF80F8077`) member `Rupee` (`0x3B58CA14`); minigame overrides = `OverwriteItem` `0xC27E3537`, `OverwriteItemNum` `0x2A765CCA`, `OverwriteItemMaxNum` `0xF5E70380`; also `MP` `0xCBCA2F4D`, `MPMax` `0x39E8A20D`, `MaxLife` `0xAF7068E9`.

The 13 call sites sit in 9 functions (the pack counted 13 references; likely):

| Function | Sites | Role |
|---|---|---|
| `0xC6F620` PushPickedUp | 2 | world pickup, reason 0 (see section 6) |
| `0x110D020` | 1 | pickup path wrapper with UI notice |
| `0x110D370` | 1 | `SeqOneShotPushToPouch` executor, reason 8 |
| `0x110D570` itself | 2 | recursion for the rupee and ammo clamps |
| `0x28B4A70` | 1 | `OneShotAddOrRemovePouchContent` executor |
| `0x33A44F0` | 1 | adds 1 with caller-supplied flags |
| `0x33A8FB0`, `0x33AA980` | 2 + 2 | pouch rebuild from GameData, reason 10 |
| `0x33AB1A0` | 1 | pouch sync, reason 11 |

## 3. Dungeon items

The DungeonMgr is found in two steps: `0xB2AF20` returns the service container (holder +0x1F0) only when called on the owner thread (or a flag bit is clear), then `0xB2AFC0` returns entry 31 (`(*(container+0x58)) + 0xF8`). Its field +0x268 is the Key handle for the current dungeon struct (`DungeonInfo.<Dungeon>`); it is null outside a dungeon, and then every call below does nothing (likely).

| Function (main) | Arguments | Effect (likely) |
|---|---|---|
| `DungeonAddSmallKey` `0x3283160` | `DungeonMgr*`, `int delta` | positive: first key sets `IsGetSmallKeyOnce`, adds to `SmallKeyTotalNum`, shows notice `Item_Dungeon_SmallKey`, adds to `SmallKeyNum`; negative: refused if it would go below 0 |
| `DungeonSetBossKey` `0x32830E0` | `DungeonMgr*`, `bool` | writes `IsGetBossKey`; notice `Item_Dungeon_BossKey` on true |
| `DungeonSetMap` `0x3282FE0` | `DungeonMgr*`, `bool` | writes `IsGetMap`; notice `Item_Dungeon_Map` |
| `DungeonSetCompass` `0x3283060` | `DungeonMgr*`, `bool` | writes `IsGetCompass`; notice `Item_Dungeon_Compass` |

Member hashes: `IsGetBossKey` `0x5FB83617`, `IsGetMap` `0x58AEB8FB`, `IsGetCompass` `0xC7692E3F`, `SmallKeyNum` `0x1AF87831`, `SmallKeyTotalNum` `0x642F7364`, `IsGetSmallKeyOnce` `0x251D4C2A`. Our save tables hold `DungeonInfo.<Dungeon>.IsGetBossKey/IsGetMap/IsGetCompass` but **no** `SmallKeyNum`-style keys, so the small-key members live elsewhere or are not saved (open).

Event actions that call them (slot 20 executors, likely): `OneShotDungeonGetBossKey` `0x28CAE10`, `...GetCompass` `0x28CAFF0`, `...GetMap` `0x28CB1C0`, `...GetSmallKey` `0x28CB390` (adds 1), `...UseSmallKey` `0x28CBD20` (adds -1).

## 4. Event flows, flag-setting and the action table

EVFL_BIND_ACTION (`0xD3C9A0`, likely) is not a handler table: it appends an action **name** to a per-actor vector of 0x18-byte records unless already present. Four callers (`0xD3C820`, `0x122C6E0`, `0x122C920`, `0x3B3E4D0`) bind names while a flow loads. The behaviours are C++ classes listed in the pack's command table (5,238 rows: AI 4,636, Sequence 456, Logic 119, CommonSequence 24, CommonNode 2). We read all 5,238 vtables: slot 6 is one shared function (`0x750AC0`) for 5,237 rows (one row has an empty name), and for one-shot classes the executor is in slot 20 (offset `0xA0`). Slot 20 is null for 949 AI, 99 Sequence and 3 CommonSequence rows; distinct non-null slot-20 targets: AI 3,416, Sequence 355, Logic 85, CommonSequence 17, CommonNode 2 (likely).

Caveat: several slot-20 targets are a 51-byte stub shared by a family (`SeqOneShotSetGameData*`, `OneShotPouchContentPushToPouchOwnInEvent`); the work is in another slot. `OneShotSetGameData{Base,Bool,Enum,Int,UInt}` share one executor (`0x2936390`) that hashes the flow's string parameter and sets the value through per-type virtual setters, so an event can set any GameData key by name (likely, not traced to the store).

Relevant actions with vtable and slot-20 offsets are in the JSON (`events.relevantActions`, 56 rows: pouch, dungeon, set-GameData, banc, warp-manager and start-position actions).

## 5. Scene and warp requests

`EventRequest` (`EVENT_REQUEST` `0xD7A820`, init `0xD79F10`) takes `(EventMgr*, EventRequest*, ...)`, returns bool, refuses when EventMgr flag bit 11 at +0xB8 is set, and takes a mutex stored inside the request (likely).

Layout seen (likely unless marked): header with the argument array pointer at +0x08 and the used count at +0x10; each argument entry is `0xC8` bytes: type u32 at +0 (3 = float, 5 = Vec3), key-string pointer at +0x08, capacity 0x80 at +0x10, inline key buffer from +0x1C, value at +0x98 (up to 12 bytes). Setters: Vec3 `0x26F2870`, float `0x32B0AA0`. More string slots (event name and others) at +0x1950..+0x1A98 with unresolved roles (guess). Buffers are stack-built, up to `0x1BF0` bytes.

**Area or dungeon change.** The entrance actor's query (`QueryBancChangeEventRequestArg`, executor `0x29BF380`) fills the request with the arguments `NextBanc`, `NextStartPos`, `NextStartPosAir`, `BootEventName`, `NextEventName`, `InitEventName`, `AddEventName`, `InitEventFlag`, `AddEventFlag`, `IsChangableAirPos`, `IsCheckAir`. `NextBanc` comes from `NextBancParamNameAdult` or `...Child`, with `_Alternative` (a GameData bool chosen per entrance) and the MQ variant (`IsLastSelectedMQMode`, `0x605E5DF8`) applied; adult versus child follows the GameData bool `Sequence_IsChildhood` (`0xCEA220D3`), not an argument. So a warp needs scene (GameBancParam name), start-position name (the per-scene start-position table is in the game data; 465 positions in 92 scenes per [Kabosune/oot-remake-modding](https://github.com/Kabosune/oot-remake-modding/blob/df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498/docs/warps.md) at `df9c4268`) and the flow event names. **No time-of-day argument was found.** A one-call "go anywhere" function was not found (open).

**Farore's Wind.** Helper `0x32B0800` builds a request with args `Pos` (Vec3) and `YRad` (float) for event `FaroreWind`, calls `EVENT_REQUEST`, and on success loads `Work/Banc/Scene/<WarpPoint_FaroreWind.BancMainPath>` (string, hash `0x067AF928`). The GameData struct `WarpPoint_FaroreWind` also has `BancName`, `Pos`, `YRad`, `DungeonRoomID`, `LocationName`, `MapIconPos`, `MapIconYRad`. Likely route, untested: fill those and drive the return, or build the request by hand and call `EVENT_REQUEST` on a frame hook (guess).

`SeqOneShotChangeScene` (`0x3BB2B30`) only starts an *engine* scene (`Scene/<name>.engine__scene__SceneParam.bgyml`), not a field or dungeon change. `SeqOneShotSetDebugBancParam` (`0x9B76A0`) copies `DebugParam.IsSetChildhoodManually` into `Sequence_IsChildhood`.

Other `EVENT_REQUEST` callers: `0xBD1670` (kind-indexed dispatcher, kinds < 8), `0xF61460` (actor event component; used by the pickup handler for get-item events), `0x326BEF0` (name from a manager string field), `0x32B0800` (above).

## 6. Pickup handler

`PICKUP_HANDLER` (`0x2E8A1E0`, likely) either calls `PouchPushPickedUp` (`0xC6F620`) directly (quick pickup) or builds an EventRequest for the get-item event and sends it through the actor's event component (`0xF61460`). `PouchPushPickedUp` reads the item name from the actor (+0x260) and the category from the item parameters (+0x64), then calls `PouchAddContent` with count 1 and reason 0; modes by a field at +0x60: 0 item, 1 equipment swap, 2 event-only.

## 7. Threading and the frame hook

| Call | Verdict | Confidence |
|---|---|---|
| GameData getters | no lock or thread check; readable off-thread, may be a frame behind | guess |
| GameData setters and add-int (`0x9B39E0`, `0x3748350`) | no mutex; append 12-byte entries (value, key index, op 0 set / 1 add) to a ring at mgr +0xF8 with a packed counter at +0x100; no store write seen in the function, so applied later. Atomicity of the counter not verified | guess |
| `PouchAddContent` and wrappers | game thread only (UI notifier, stats, mutexes) | likely |
| Dungeon functions | game thread only (accessor checks the thread id) | likely |
| `EVENT_REQUEST` | game thread only (mutex, event-state checks) | likely |
| Recommended | queue jobs outside, run them from a hook at `FRAMEWORK_FRAME` (`0x3B4EA90`) | guess |

## Not determined

- Meaning of `PouchAddContent` arguments 5-8 (guessed from use); the equipment-category path.
- Full EventRequest layout beyond the argument array; value types of the area-change args.
- A single scene+spawn+time warp call; time of day has no argument found.
- Which struct stores `SmallKeyNum`, `SmallKeyTotalNum`, `IsGetSmallKeyOnce`.
- Whether setters defer writes (consumer of the ring not traced); struct hash `0x543E7CB4` looked up in the content add body.
- Nothing was run in a live game.

## 8. Fast Travel mod destinations (mod 737882, facts table)

Source: the mod's MIT-licensed destination table (generated from the game's map files), release v1.4.0 era; the two shipped `.pchtxt` files target build `E0F3CCFA...` with `@flag offset_shift 0x100` (15,717 and 17,183 patch lines) and contain compiled code only, so the table is not readable from them (2 of 190 spawn names occur in the patch bytes as plain text). Full table with positions: [data/gamedatalist-record-formats.json](../data/gamedatalist-record-formats.json) key `fastTravel`. Coordinates are the arrival points the game itself uses. confirmed (table), likely (that every row works on 1.1.1: the mod is built for it).

How the mod requests a warp (from the table's own comments): it writes the **GameBancParam area name** into the reserved next-area slot and the **spawn point name** (`StartPos`) as the arrival; when the spawn name is empty (24 of 214 spots) it arrives by writing the position instead. Ages: Young areas first, then Adult; an age change goes through the Temple of Time. likely

| # | Area (GameBancParam name) | Menu name | Age | Spots | Spawn points (empty = by position) |
|---|---|---|---|---|---|
| 0 | `KokiriForest_Child` | Kokiri Forest | young | 6 | `FrontDekuTree`, `KokiriForest_FrontOfLostWood`, `LostWoodBridge_FrontOfHyruleField`, `WarpFromDekuTree`, `After_DekuWither`, `ReturnFromDreamWorld` |
| 1 | `InsideTheDekuTree` | Inside the Deku Tree | young | 2 | `Entrance`, `StartPos_Get_StoneOfForest` |
| 2 | `LostWood_Child` | Lost Woods | young | 8 | `LostWood_Entrance`, `LostWood_FrontOfSacredForestMeadow`, `LostWood_ZoraRiverSide`, `LostWood_GoronCitySide_before`, position, position, position, position |
| 3 | `SacredForestMeadow_Child` | Sacred Forest Meadow | young | 3 | `OutsideOfForestTemple`, `SacredForestMeadow_FrontOfLostWood`, `ForestMinuet` |
| 4 | `HyruleField_Child` | Hyrule Field, Lake Hylia | young | 13 | `HyruleField_FrontOfMarket`, `HyruleField_FrontOfZoraRiver`, `HyruleField_FrontOfKakarikoVillage`, `HyruleField_FrontOfGerudoValley`, `HyruleField_FrontOfLostWoodBridge`, `LakeHylia_FromGerudoValley`, `ZoraLakeHylia_FromZoraDomain`, `HyruleField_FromLakeHylia`, `MiniGame_Fishing_PlayerStart`, `WaterSerenade`, `FindCuccoStartPos`, `DoorOfTime_MeetImpa_EndPos`, position |
| 5 | `Market_Child` | Market, Temple of Time | young | 8 | `Market_Entrance`, `Market_FrontOfHyruleCastle`, `LightPrelude`, `HitTargetStartPos`, `StartPos_Market_Item_Bottle_TutorialEvent`, `BombchuBowlingStartPos`, `MiniGameChoiceTreasureRestartPos`, `ReturnFromDreamWorld` |
| 6 | `HyruleCastle` | Hyrule Castle | young | 1 | `HyruleCastle_Entrance` |
| 7 | `KakarikoVillage_Child` | Kakariko Village | young | 6 | `KakarikoVillage_Entrance`, `Kakariko_MountainTrailSide`, `Kakariko_GraveYardSide`, `Kakariko_WellSide`, `FromMountainTrail`, position |
| 8 | `Graveyard_Child` | Graveyard | young | 4 | `GraveYard_KakarikoSide`, `GraveYard_ShadowTempleSide`, `Lear`, `Front` |
| 9 | `BottomOfTheWell` | Bottom of the Well | young | 2 | `Well_KakarikoSide`, `StartPos_SubEvent_GetStormSong` |
| 10 | `DeathMountainTrail_Child` | Death Mountain Trail | young | 5 | `MountainTrail_CraterSide`, `MountainTrail_DodongoCavernSide`, `MountainTrail_GoronCitySide`, `MountainTrail_KakarikoSide`, `DodongoCavernFront` |
| 11 | `DodongoCavern` | Dodongo's Cavern | young | 2 | `DodongoCavern_MountainTrailSide`, `StartPos_Get_StoneOfFire` |
| 12 | `GoronCity_Child` | Goron City | young | 4 | `GoronCity_CraterSide`, `GoronCity_MountainTrailSide`, `GoronCity_LostWoodSide_before`, `ReturnFromDreamWorld` |
| 13 | `DeathMountainCrater_Child` | Death Mountain Crater | young | 4 | `Crater_MountainTrailSide`, `Crater_GoronCitySide`, `OutsideOfFireTemple`, `FireBolero` |
| 14 | `ZoraRiver_Child` | Zora's River | young | 4 | `ZoraRiver_LostWoodSide`, `ZoraRiver_FromZoraDomain`, `ZoraRiver_Entrance`, position |
| 15 | `ZoraDomain_Child` | Zora's Domain | young | 4 | `ZoraDomain_FromZoraRiver`, `ZoraDomain_FromZoraFountain`, `ZoraDomain_FromLakeHylia`, `MiniGame_Diving_PlayerStart` |
| 16 | `ZoraFountain_Child` | Zora's Fountain | young | 3 | `ZoraFountain_FromZoraDomain`, `ZoraFountain_FromInsideJabuJabuBelly`, `ClearJabuJabu` |
| 17 | `InsideJabuJabuBelly` | Jabu-Jabu's Belly | young | 3 | `InsideJabuJabuBelly_FromZoraFountain`, `StartPos_Get_StoneOfWater_MiddleBoss`, `StartPos_StoneOfWater` |
| 18 | `GerudoValley_Child` | Gerudo Valley | young | 3 | `GerudoValley_Entrance`, `GerudoValley_FromLakeHylia`, `ReturnFromDreamWorld` |
| 19 | `HountedWasteland_Child` | Haunted Wasteland | young | 2 | `HountedWasteland_FromDesertColossus`, position |
| 20 | `DesertColossus_Child` | Desert Colossus | young | 6 | `DesertColossus_FromSpiritTempleEntrance`, `DesertColossus_FromSpiritTempleRightHand`, `DesertColossus_FromSpiritTempleLeftHand`, `DesertColossus_FromHountedWasteland`, `SpiritRequiem`, position |
| 21 | `SpiritTemple` | Spirit Temple | young | 4 | `SpiritTemple_Entrance`, `SpiritTemple_FromRightHand`, `SpiritTemple_FromLeftHand`, `StartPos_SageOfSpirit` |
| 22 | `KokiriForest_Adult` | Kokiri Forest | adult | 4 | `KokiriForest_FrontOfLostWood`, `LostWoodBridge_FrontOfHyruleField`, `LinkBed`, `WarpFromForestTemple` |
| 23 | `InsideTheDekuTree` | Inside the Deku Tree | adult | 2 | `Entrance`, `StartPos_Get_StoneOfForest` |
| 24 | `LostWood_Adult` | Lost Woods | adult | 8 | `LostWood_Entrance`, `LostWood_FrontOfSacredForestMeadow`, `LostWood_ZoraRiverSide`, `LostWood_GoronCitySide_before`, position, position, position, position |
| 25 | `SacredForestMeadow_Adult` | Sacred Forest Meadow | adult | 3 | `OutsideOfForestTemple`, `SacredForestMeadow_FrontOfLostWood`, `ForestMinuet` |
| 26 | `ForestTemple` | Forest Temple | adult | 3 | `ForestTemple`, `StartPos_SageOfForest_Step06`, `StartPos_SageOfForest` |
| 27 | `HyruleField_Adult` | Hyrule Field, Lake Hylia | adult | 14 | `HyruleField_FrontOfMarket`, `HyruleField_FrontOfZoraRiver`, `HyruleField_FrontOfKakarikoVillage`, `HyruleField_FrontOfGerudoValley`, `HyruleField_FrontOfLostWoodBridge`, `LakeHylia_FromGerudoValley`, `OutsideOfWaterTemple`, `ZoraLakeHylia_FromZoraDomain`, `HyruleField_FromLakeHylia`, `MiniGame_Fishing_PlayerStart`, `WaterSerenade`, `StartPos_Get_Epona_Race`, position, position |
| 28 | `WaterTemple` | Water Temple | adult | 4 | `WaterTemple_FromLakeHylia`, `StartPos_SageOfWater_MiddleBoss`, `StartPos_SageOfWater`, position |
| 29 | `Market_Adult` | Market, Temple of Time | adult | 3 | `Market_Entrance`, `Market_Entrance_FromCastle`, `LightPrelude` |
| 30 | `GanonCastle` | Ganon's Castle (outside) | adult | 3 | `GanonCastleEntrance_FromInside`, `GanonCastleEntrance`, position |
| 31 | `InsideGanonCastle` | Inside Ganon's Castle | adult | 3 | `Entrance`, `StartPos_Defeat_Ganon`, position |
| 32 | `KakarikoVillage_Adult` | Kakariko Village | adult | 8 | `KakarikoVillage_Entrance`, `Kakariko_MountainTrailSide`, `Kakariko_GraveYardSide`, `Kakariko_WellSide`, `KakarikoWindmill_GraveYardSide`, `HitTargetStartPos`, `ReturnFromDreamWorld`, position |
| 33 | `Graveyard_Adult` | Graveyard | adult | 4 | `GraveYard_KakarikoSide`, `GraveYard_ShadowTempleSide`, `GraveYard_KakarikoWindmillSide`, `4` |
| 34 | `ShadowTemple` | Shadow Temple | adult | 5 | `Entrance`, `StartPos_SageOfShadow_BattleOnShip`, `StartPos_SageOfShadow_BeforeBossRoom`, `StartPos_SageOfShadow`, position |
| 35 | `BottomOfTheWell` | Bottom of the Well | adult | 2 | `Well_KakarikoSide`, `StartPos_SubEvent_GetStormSong` |
| 36 | `DeathMountainTrail_Adult` | Death Mountain Trail | adult | 5 | `MountainTrail_CraterSide`, `MountainTrail_DodongoCavernSide`, `MountainTrail_GoronCitySide`, `MountainTrail_KakarikoSide`, `DodongoCavernFront` |
| 37 | `DodongoCavern` | Dodongo's Cavern | adult | 2 | `DodongoCavern_MountainTrailSide`, `StartPos_Get_StoneOfFire` |
| 38 | `GoronCity_Adult` | Goron City | adult | 4 | `GoronCity_CraterSide`, `GoronCity_MountainTrailSide`, `GoronCity_LostWoodSide_before`, `ReturnFromDreamWorld` |
| 39 | `DeathMountainCrater_Adult` | Death Mountain Crater | adult | 4 | `Crater_MountainTrailSide`, `Crater_GoronCitySide`, `OutsideOfFireTemple`, `FireBolero` |
| 40 | `FireTemple` | Fire Temple | adult | 2 | `FireTemple`, `StartPos_SageOfFire` |
| 41 | `ZoraRiver_Adult` | Zora's River | adult | 4 | `ZoraRiver_LostWoodSide`, `ZoraRiver_FromZoraDomain`, `ZoraRiver_Entrance`, position |
| 42 | `ZoraDomain_Adult` | Zora's Domain | adult | 3 | `ZoraDomain_FromZoraRiver`, `ZoraDomain_FromZoraFountain`, `ZoraDomain_FromLakeHylia` |
| 43 | `ZoraFountain_Adult` | Zora's Fountain | adult | 3 | `ZoraFountain_FromIceCavern`, `ZoraFountain_FromIceCavern_Backdoor`, `ZoraFountain_FromZoraDomain` |
| 44 | `IceCavern` | Ice Cavern | adult | 2 | `IceCavern_FromZoraFountain_Backdoor`, `IceCavern_FromZoraFountain` |
| 45 | `GerudoValley_Adult` | Gerudo Valley | adult | 4 | `GerudoValley_FromGerudoFortress`, `GerudoValley_Entrance`, `GerudoValley_FromLakeHylia`, `RunningRace_pos` |
| 46 | `GerudoFortress_Adult` | Gerudo's Fortress | adult | 3 | `GerudoFortress_FromGerudoValley`, `GerudoFortress_FromHountedWasteland`, `GerudoFortress_FromGerudoTrainingGround` |
| 47 | `GerudoTrainingGround` | Gerudo Training Ground | adult | 2 | `GerudoTrainingGround_FromGerudoFortress`, position |
| 48 | `HountedWasteland_Adult` | Haunted Wasteland | adult | 3 | `HountedWasteland_FromGerudoFortress`, `HountedWasteland_FromDesertColossus`, position |
| 49 | `DesertColossus_Adult` | Desert Colossus | adult | 6 | `DesertColossus_FromSpiritTempleEntrance`, `DesertColossus_FromSpiritTempleRightHand`, `DesertColossus_FromSpiritTempleLeftHand`, `DesertColossus_FromHountedWasteland`, `SpiritRequiem`, position |
| 50 | `SpiritTemple` | Spirit Temple | adult | 4 | `SpiritTemple_Entrance`, `SpiritTemple_FromRightHand`, `SpiritTemple_FromLeftHand`, `StartPos_SageOfSpirit` |

Counts: 51 areas (22 young, 29 adult), 214 spots (190 named spawn points, 24 by position, the position ones are the Lost Woods clearings and similar), 138 loading-zone doorways.

**Visited-places flags.** The visited-places build tags each spot with one of 34 `IsVisitLocation.<place>` flags. All 34 hash (murmur3 seed 0) to Bool keys in the stock GameDataList with reset 8, save file 0, so they are real game flags (name leads confirmed by reproduction): KokiriForest, InsideTheDekuTree, LostWood, SacredForestMeadow, HyruleField, LakeHylia, LonLonRanch, Market, TimeTemple, HyruleCastle, KakarikoVillage, Graveyard, BottomOfTheWell, DeathMountainTrail, DodongoCavern, GoronCity, DeathMountainCrater, ZoraRiver, ZoraDomain, ZoraFountain, InsideJabuJabuBelly, GerudoValley, HountedWasteland, DesertColossus, SpiritTemple, ForestTemple, WaterTemple, GanonCastle, InsideGanonCastle, ShadowTemple, FireTemple, IceCavern, GerudoFortress, GerudoTrainingGround.

**Record key rule.** The mod's per-save visit record names a spot by `murmur3 (seed 0) of "<area banc name>/<spawn point>" or "<area banc name>/@x,y,z" (positions rounded to integers)`; 214 of 214 reproduce.

The spawn names are the game's own `StartPos` names; how they reach the scene request (section 5) is not shown by this table.
