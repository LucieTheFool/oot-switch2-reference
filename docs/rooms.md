# Stages, rooms and minimaps

Game version 1.1.1. Machine-readable: [../data/areas.json](../data/areas.json) (keys `areaIndex`, `bancStages`, `dungeons`, `roomFlagsUnassigned`; the older `stages` list is described in [areas.md](areas.md)).
Facts come from the game's data tables, the program's string table (names only) and reference saves. The live "current room" read needs the running game and is not covered here.

## Current area number

| Fact | Confidence | Evidence |
|---|---|---|
| Key `0x73736CDE` holds the area index of the current stage; `0x37C3F735` holds the previous one (`0xFFFFFFFF` = none) | confirmed | in six reference saves the value equals the stage's area index from the scene table (child town 23, field 15, village 19, Shadow Temple 25, meadow 24, graveyard 13). Type is Int (s32) in the save container — corrected 2026-12-12 after Bomb Flower's independent decode agreed; an earlier Int64 label came from 64-bit live-memory reads |
| One index covers both eras of a place and its sub-places; Lake Hylia and Lon Lon Ranch have no index of their own (they use 15, the field) | likely | the scene table has no stage for them; saves taken at the lake show 15 |
| The town has two indices: 22 (adult) and 23 (child) | confirmed | scene table |

| Index | Area |
|---|---|
| 0 | Dream world and misc |
| 1 | Hyrule Castle / Ganon's Castle group |
| 2 | Bottom of the Well |
| 3 | Death Mountain Crater |
| 4 | Death Mountain Trail |
| 5 | Desert Colossus |
| 6 | Dodongo's Cavern |
| 7 | Fire Temple |
| 8 | Forest Temple |
| 9 | Gerudo Fortress |
| 10 | Gerudo Training Ground |
| 11 | Gerudo Valley |
| 12 | Goron City |
| 13 | Graveyard |
| 14 | Haunted Wasteland |
| 15 | Hyrule Field (incl. Lake Hylia, Lon Lon Ranch) |
| 16 | Ice Cavern |
| 17 | Lord Jabu-Jabu's Belly |
| 18 | Inside the Great Deku Tree |
| 19 | Kakariko Village |
| 20 | Kokiri Forest |
| 21 | Lost Woods |
| 22 | Hyrule Castle Town (adult) |
| 23 | Hyrule Castle Town (child) |
| 24 | Sacred Forest Meadow |
| 25 | Shadow Temple |
| 26 | Spirit Temple |
| 27 | Water Temple |
| 28 | Zora's Domain |
| 29 | Zora's Fountain |
| 30 | Zora River |

## Stages (80)

The scene table lists 80 stage ids. Era-split stages come as `<Base>_Child` / `<Base>_Adult`; a few have an `_Adult_Alternative` variant (the burnt village, the thawed Zora's Domain). Single-era places have no suffix. The id is what the game's current-stage string holds.

Confidence: confirmed for the table itself; likely for the host of each dream arena (read from a tag on its scenery label).

| Stage id | Name | Kind | Era | Area | World-map type |
|---|---|---|---|---|---|
| `BarinadeStage` | Barinade arena (dream world; Lord Jabu-Jabu's Belly) | dream-world arena | any | 0 |  |
| `BigOctoStage` | BigOcto arena (dream world; Lord Jabu-Jabu's Belly) | dream-world arena | any | 0 |  |
| `BongoBongoStage` | BongoBongo arena (dream world; Shadow Temple) | dream-world arena | any | 0 |  |
| `BossRushIntervalRoom` | Boss rush rest room | special | any | 0 |  |
| `BottomOfTheWell` | Bottom of the Well | dungeon | any | 2 | `0xB413BD47` |
| `CrumblingGanonCastle` | Crumbling Ganon's Castle | special | any | 1 | `0x4F937451` |
| `DarkLinkStage` | DarkLink arena (dream world; Water Temple) | dream-world arena | any | 0 |  |
| `DeadHandStage` | DeadHand arena (dream world; Bottom of the Well) | dream-world arena | any | 0 |  |
| `DeathMountainCrater_Adult` | Death Mountain Crater | overworld | adult | 3 | `0xF7E2B117` |
| `DeathMountainCrater_Child` | Death Mountain Crater | overworld | child | 3 | `0xF7E2B117` |
| `DeathMountainTrail_Adult` | Death Mountain Trail | overworld | adult | 4 | `0xA499DFAF` |
| `DeathMountainTrail_Child` | Death Mountain Trail | overworld | child | 4 | `0xA499DFAF` |
| `Demo_ShootingLocation_Tapestry_ED` | Ending tapestry scene | special | any | 0 |  |
| `DesertColossus_Adult` | Desert Colossus | overworld | adult | 5 | `0x99EB6A06` |
| `DesertColossus_Child` | Desert Colossus | overworld | child | 5 | `0x99EB6A06` |
| `DinolfosStage` | Dinolfos arena (dream world; (hidden grotto)) | dream-world arena | any | 0 |  |
| `DodongoCavern` | Dodongo's Cavern | dungeon | any | 6 | `0x5B381B0B` |
| `DodongoStage` | Dodongo arena (dream world; Dodongo's Cavern) | dream-world arena | any | 0 |  |
| `EnemyMuseum` | Hall of the Fallen Foes | special | any | 0 |  |
| `FinalBattleField` | Final battle arena | special | any | 1 |  |
| `FireTemple` | Fire Temple | dungeon | any | 7 | `0x4DD38161` |
| `FlareDancerStage` | FlareDancer arena (dream world; Fire Temple) | dream-world arena | any | 0 |  |
| `ForestTemple` | Forest Temple | dungeon | any | 8 | `0xBD66DA08` |
| `GanonCastle` | Ganon's Castle (outside) | overworld | any | 1 | `0x4F937451` |
| `GanonStage` | Ganon arena (dream world; Final battle arena) | dream-world arena | any | 0 |  |
| `GanondorfStage` | Ganondorf arena (dream world; Inside Ganon's Castle) | dream-world arena | any | 0 |  |
| `GerudoFortress_Adult` | Gerudo Fortress | overworld | adult | 9 | `0x1A5E0152` |
| `GerudoThiefStage` | GerudoThief arena (dream world; Gerudo Fortress) | dream-world arena | any | 0 |  |
| `GerudoTrainingGround` | Gerudo Training Ground | dungeon | any | 10 | `0x1A5E0152` |
| `GerudoValley_Adult` | Gerudo Valley | overworld | adult | 11 | `0x34BE0BB9` |
| `GerudoValley_Child` | Gerudo Valley | overworld | child | 11 | `0x34BE0BB9` |
| `GohmaStage` | Gohma arena (dream world; Inside the Great Deku Tree) | dream-world arena | any | 0 |  |
| `GoronCity_Adult` | Goron City | overworld | adult | 12 | `0x426CFF74` |
| `GoronCity_Child` | Goron City | overworld | child | 12 | `0x426CFF74` |
| `Graveyard_Adult` | Graveyard | overworld | adult | 13 | `0x29C1467D` |
| `Graveyard_Child` | Graveyard | overworld | child | 13 | `0x29C1467D` |
| `HountedWasteland_Adult` | Haunted Wasteland | overworld | adult | 14 | `0x592DCF96` |
| `HountedWasteland_Child` | Haunted Wasteland | overworld | child | 14 | `0x592DCF96` |
| `HyruleCastle` | Hyrule Castle | overworld | any | 1 | `0x4F937451` |
| `HyruleField_Adult` | Hyrule Field | overworld | adult | 15 | `0x97384296` |
| `HyruleField_Child` | Hyrule Field | overworld | child | 15 | `0x97384296` |
| `IceCavern` | Ice Cavern | dungeon | any | 16 | `0x0BF2FD46` |
| `InsideGanonCastle` | Inside Ganon's Castle | dungeon | any | 1 | `0x4F937451` |
| `InsideJabuJabuBelly` | Lord Jabu-Jabu's Belly | dungeon | any | 17 | `0x96D0BFA6` |
| `InsideTheDekuTree` | Inside the Great Deku Tree | dungeon | any | 18 | `0x6159F2E2` |
| `IronKnuckleBlackStage` | IronKnuckleBlack arena (dream world; Inside Ganon's Castle) | dream-world arena | any | 0 |  |
| `IronKnuckleWhiteStage` | IronKnuckleWhite arena (dream world; Spirit Temple) | dream-world arena | any | 0 |  |
| `KakarikoVillage_Adult` | Kakariko Village | overworld | adult | 19 | `0x49C7E3AB` |
| `KakarikoVillage_Adult_Alternative` | Kakariko Village | overworld | adult (alternative) | 19 |  |
| `KakarikoVillage_Child` | Kakariko Village | overworld | child | 19 | `0x49C7E3AB` |
| `KokiriForest_Adult` | Kokiri Forest | overworld | adult | 20 |  |
| `KokiriForest_Child` | Kokiri Forest | overworld | child | 20 |  |
| `LizalfosStage` | Lizalfos arena (dream world; Dodongo's Cavern) | dream-world arena | any | 0 |  |
| `LostWood_Adult` | Lost Woods | overworld | adult | 21 | `0x09ACEE02` |
| `LostWood_Child` | Lost Woods | overworld | child | 21 | `0x09ACEE02` |
| `Market_Adult` | Hyrule Castle Town | overworld | adult | 22 | `0x11473A98` |
| `Market_Child` | Hyrule Castle Town | overworld | child | 23 | `0x11473A98` |
| `MegStage` | Meg arena (dream world; Forest Temple) | dream-world arena | any | 0 |  |
| `MorphaStage` | Morpha arena (dream world; Water Temple) | dream-world arena | any | 0 |  |
| `NaboruStage` | Naboru arena (dream world; Spirit Temple) | dream-world arena | any | 0 |  |
| `PhantomGanonStage` | PhantomGanon arena (dream world; Forest Temple) | dream-world arena | any | 0 |  |
| `SacredForestMeadow_Adult` | Sacred Forest Meadow | overworld | adult | 24 | `0x95BBEF13` |
| `SacredForestMeadow_Child` | Sacred Forest Meadow | overworld | child | 24 | `0x95BBEF13` |
| `SageRoom` | Chamber of the Sages | special | any | 0 |  |
| `ShadowTemple` | Shadow Temple | dungeon | any | 25 | `0x99E9FAAD` |
| `SpiritTemple` | Spirit Temple | dungeon | any | 26 | `0x40C39954` |
| `StalfosStage` | Stalfos arena (dream world; Shadow Temple) | dream-world arena | any | 0 |  |
| `StalfosWeakStage` | StalfosWeak arena (dream world; Forest Temple) | dream-world arena | any | 0 |  |
| `TwinrovaStage` | Twinrova arena (dream world; Spirit Temple) | dream-world arena | any | 0 |  |
| `VolvagiaStage` | Volvagia arena (dream world; Fire Temple) | dream-world arena | any | 0 |  |
| `WaterTemple` | Water Temple | dungeon | any | 27 | `0xD21B65B6` |
| `WolfosStage` | Wolfos arena (dream world; Sacred Forest Meadow) | dream-world arena | any | 0 |  |
| `WolfosWhiteStage` | WolfosWhite arena (dream world; Ice Cavern) | dream-world arena | any | 0 |  |
| `ZoraDomain_Adult` | Zora's Domain | overworld | adult | 28 | `0xB4300BA7` |
| `ZoraDomain_Adult_Alternative` | Zora's Domain | overworld | adult (alternative) | 28 |  |
| `ZoraDomain_Child` | Zora's Domain | overworld | child | 28 | `0xB4300BA7` |
| `ZoraFountain_Adult` | Zora's Fountain | overworld | adult | 29 | `0x2B909D29` |
| `ZoraFountain_Child` | Zora's Fountain | overworld | child | 29 | `0x2B909D29` |
| `ZoraRiver_Adult` | Zora River | overworld | adult | 30 | `0x8E13EC15` |
| `ZoraRiver_Child` | Zora River | overworld | child | 30 | `0x8E13EC15` |

Notes:

- The 25 `*Stage` ids are dream-world arenas (boss-rush and challenge fights); each is tagged to a host dungeon or field. They share area index 0 and have no map data.
- `HountedWasteland` is the game's own spelling.
- World-map type is a 32-bit hash; stages sharing a value sit at the same spot on the world map (both eras, and the castle group).
- Inside Ganon's Castle, the outside castle, the courtyard and the final arena all use area index 1.

## Rooms per dungeon

A dungeon room number is the index into the dungeon's room list in the map parameter table, counted from 0. The `<Dungeon>_Level_Room_<NN>_*` keys (and the `<Dungeon>_Room<NN>_*` variants) use the same number. Confidence: confirmed for the number scheme; likely for what each flag means (read from its name suffix).

Evidence for the numbering:

- All 594 room-numbered keys fall inside their dungeon's room count, and the highest numbered key is near the top of each range (10 of 11 rooms in the training grounds, 33 of 34 in the Spirit Temple).
- The boss-room id in the table is the room whose placed objects include the dungeon's heart container (7 of the 8 dungeons with one; the Fire Temple's has no room index stored).
- Objects placed in the dungeon scenes carry a room index (`DefaultDungeonRoomIndex`) in the same range; 4,148 objects carry one.
- Keys named for kills/clears sit in rooms holding enemies in 73 of 79 cases; silver-rupee, crack-wall and water-level keys also line up.

| Dungeon | Stage id | Rooms | Floors (lowest) | Boss room | Named room keys | Chests | Gold Skulltulas |
|---|---|---|---|---|---|---|---|
| Inside the Great Deku Tree | `InsideTheDekuTree` | 12 | 5 (-2) | 10 | 0 | 6 | 4 |
| Dodongo's Cavern | `DodongoCavern` | 23 | 2 (0) | 22 | 12 | 9 | 5 |
| Lord Jabu-Jabu's Belly | `InsideJabuJabuBelly` | 19 | 3 (-1) | 15 | 47 | 4 | 4 |
| Forest Temple | `ForestTemple` | 31 | 5 (-2) | 29 | 59 | 11 | 5 |
| Fire Temple | `FireTemple` | 34 | 5 (0) | 33 | 52 | 16 | 5 |
| Water Temple | `WaterTemple` | 26 | 4 (-1) | 23 | 90 | 9 | 5 |
| Spirit Temple | `SpiritTemple` | 34 | 4 (0) | 33 | 111 | 15 | 5 |
| Shadow Temple | `ShadowTemple` | 32 | 4 (-4) | 24 | 53 | 14 | 5 |
| Bottom of the Well | `BottomOfTheWell` | 13 | 2 (-2) | none | 35 | 12 | 3 |
| Ice Cavern | `IceCavern` | 12 | 1 (0) | none | 36 | 4 | 3 |
| Gerudo Training Ground | `GerudoTrainingGround` | 11 | 2 (0) | none | 54 | 22 | 0 |
| Inside Ganon's Castle | `InsideGanonCastle` | 27 | 7 (0) | 26 | 45 | 16 | 0 |

Floor numbers are the tabs of the dungeon map; negative = below the entrance floor. Chest counts are chests that carry a room index (2 of 140 placed chests do not).

### What `areas.json` stores per room

- `floors`, `zoom`, `onMinimap` (false = hidden from the minimap), `entrances` (door/entrance anchors), `isBossRoom`.
- `chests`: placement id (the 64-bit id the game gives the object), chest model, the item actor it holds, and the event name when it has one.
- `goldSkulltulas`, `heartContainer`, `smallKeyPickups`, `silverRupeeTokens`: same placement ids; a Gold Skulltula carries its checklist number when its key is already in [keys64](keys64.md).
- `flagInFullSave`: whether that placement id is in the 64-bit flag list of a finished save.
- `flags`: named save keys whose name carries this room's number (hash, type, default, reset type from the game data list; `inKeyCatalog` = already in [docs/keys](keys/index.md)). 594 keys, 13 of them already catalogued.

### Placed objects and save flags

| Fact | Confidence | Evidence |
|---|---|---|
| A placed object's 64-bit save key is its placement id from the scene file | confirmed | 325 dungeon placement ids appear in the 64-bit list of a finished save (every Gold Skulltula, heart container, silver rupee token, plus enemy counters and crack walls) |
| Ordinary chests use a named Bool, `IsTreasureBoxOpen.<decimal placement ID>` | likely | [Randomizer cross-reference](randomizer-crossref.md#chest-opened-flags): 132 of 138 room-tagged IDs have a named Bool in OOTRR's schema; the three raw IDs seen in the finished save are all in Ganon's Castle and are not proof of open state |
| The room an object belongs to is its `DefaultDungeonRoomIndex` | confirmed | on 4,148 placed objects, inside the dungeon's room count except 125 in Inside Ganon's Castle that say 62 or 63 (its rooms are 0 to 26; meaning unknown) |

### Per-dungeon room tables

`C` chests, `GS` Gold Skulltulas, `K` small-key pickup objects, `Fl` named room keys, `E` enemy objects. Rooms with no tagged objects and no keys are omitted.

#### Inside the Great Deku Tree (`InsideTheDekuTree`, 12 rooms)

| Room | Floors | C | GS | K | Fl | E | Notes |
|---|---|---|---|---|---|---|---|
| 0 | 0,1,2 | 1 |  |  |  | 9 |  |
| 1 | 1 |  |  |  |  | 1 |  |
| 2 | 1 | 2 |  |  |  | 1 |  |
| 3 | 2 | 2 | 1 |  |  | 3 | zoom 0.8 |
| 4 | -1 | 1 | 2 |  |  | 4 |  |
| 5 | -1 |  |  |  |  | 1 |  |
| 6 | -1 |  |  |  |  |  |  |
| 7 | -1 |  |  |  |  | 4 |  |
| 8 | -1 |  |  |  |  | 6 |  |
| 9 | -2 |  |  |  |  | 3 | zoom 0.8 |
| 10 | -2 |  |  |  |  | 1 | boss room; heart container |
| 11 | -1 |  | 1 |  |  | 1 |  |

#### Dodongo's Cavern (`DodongoCavern`, 23 rooms)

| Room | Floors | C | GS | K | Fl | E | Notes |
|---|---|---|---|---|---|---|---|
| 0 | 0 |  |  |  |  |  |  |
| 1 | 0,1 | 3 |  |  | 2 | 5 |  |
| 2 | 0 |  | 1 |  | 2 | 6 |  |
| 3 | 0 |  | 1 |  |  | 3 |  |
| 4 | 0 |  |  |  |  | 2 |  |
| 5 | 0,1 | 1 |  |  | 1 | 2 |  |
| 6 | 0 |  |  |  |  |  |  |
| 7 | 0 |  |  |  |  | 1 |  |
| 8 | 0 |  |  |  |  | 3 |  |
| 9 | 0 |  |  |  |  |  |  |
| 10 | 0,1 | 1 | 1 |  | 1 | 1 |  |
| 11 | 0 | 1 |  |  |  | 1 |  |
| 12 | 1 |  |  |  |  | 5 |  |
| 13 | 1 | 2 |  |  | 1 |  |  |
| 14 | 0,1 |  |  |  |  |  |  |
| 15 | 1 |  |  |  |  | 3 |  |
| 16 | 1 | 1 |  |  |  | 2 |  |
| 17 | 1 |  |  |  |  |  |  |
| 18 | 1 |  | 1 |  |  | 2 |  |
| 19 | 0 |  |  |  | 5 | 4 |  |
| 20 | 0 |  | 1 |  |  | 4 |  |
| 21 | 0 |  |  |  |  |  | hidden on minimap |
| 22 | 0 |  |  |  |  | 1 | boss room; heart container |

#### Lord Jabu-Jabu's Belly (`InsideJabuJabuBelly`, 19 rooms)

| Room | Floors | C | GS | K | Fl | E | Notes |
|---|---|---|---|---|---|---|---|
| 0 | 0 |  |  |  | 4 | 2 |  |
| 1 | 0 |  |  |  | 4 | 2 |  |
| 2 |  |  |  |  | 2 | 7 |  |
| 3 | -1,0 |  | 2 |  |  | 4 |  |
| 4 | 1 |  |  |  |  | 1 |  |
| 5 | 1 |  | 1 |  | 1 | 4 |  |
| 6 | -1,1 |  |  |  | 1 | 3 |  |
| 7 |  |  |  |  | 13 | 5 |  |
| 8 | 0 |  |  |  | 1 | 3 |  |
| 9 | 0 | 1 |  |  | 4 | 4 |  |
| 10 | 0 |  |  |  | 1 | 1 |  |
| 11 | 0 |  |  |  | 3 | 5 |  |
| 12 |  | 1 |  |  | 4 | 9 |  |
| 13 | -1 | 1 |  |  |  | 2 |  |
| 14 | -1 | 1 | 1 |  | 8 | 7 |  |
| 15 | 1 |  |  |  |  | 1 | boss room; heart container |
| 16 | 1 |  |  |  |  |  |  |
| 17 |  |  |  |  |  |  |  |
| 18 | -1 |  |  |  | 1 | 2 |  |

#### Forest Temple (`ForestTemple`, 31 rooms)

| Room | Floors | C | GS | K | Fl | E | Notes |
|---|---|---|---|---|---|---|---|
| 0 | 0,1 | 1 | 1 |  | 3 | 4 |  |
| 1 | 0 |  |  |  |  | 1 |  |
| 2 | 0 |  | 1 |  | 3 | 1 |  |
| 3 | 0 |  |  |  |  | 1 |  |
| 4 | 0 | 1 |  |  |  | 2 |  |
| 5 | 0 |  |  |  | 1 | 1 |  |
| 6 | 0,1 |  |  |  | 6 | 1 | zoom 1.6 |
| 7 | 0 |  |  |  | 6 | 1 | zoom 1.6 |
| 8 | 1 | 1 |  |  | 7 |  | zoom 1.6 |
| 9 | 2 |  |  |  | 2 | 2 | zoom 1.6 |
| 10 | 2 |  |  |  |  |  |  |
| 11 | 2 |  |  |  | 8 | 1 |  |
| 12 | 0,1 |  | 1 |  | 4 | 7 |  |
| 13 |  |  |  |  | 2 |  |  |
| 14 | 0 | 1 | 1 |  | 1 | 3 |  |
| 15 | -1 | 1 |  |  | 1 |  |  |
| 16 | 1,2 | 1 |  |  | 1 | 1 |  |
| 17 | 1 | 1 |  |  | 2 | 3 |  |
| 18 | 1,2 | 1 |  |  | 3 | 1 |  |
| 19 | 2 |  |  |  | 1 | 1 |  |
| 20 | 2 |  |  |  | 2 | 2 |  |
| 21 | 0,1 |  |  |  | 2 | 2 |  |
| 22 | 0 | 1 |  |  |  | 1 |  |
| 23 | 2 |  |  |  | 1 |  |  |
| 24 | 0,1 | 1 |  |  | 1 | 3 |  |
| 25 | 0 |  |  |  |  | 1 |  |
| 26 | 0 |  |  |  |  |  |  |
| 27 | -2 | 1 | 1 |  | 2 | 1 |  |
| 29 | -2 |  |  |  |  | 1 | boss room; heart container |

#### Fire Temple (`FireTemple`, 34 rooms)

| Room | Floors | C | GS | K | Fl | E | Notes |
|---|---|---|---|---|---|---|---|
| 0 | 0 |  |  |  | 1 | 2 |  |
| 1 | 0 | 1 |  |  | 6 | 12 | zoom 0.78 |
| 2 | 0,1 | 1 |  |  | 1 |  |  |
| 3 | 0 | 1 |  |  | 2 | 1 |  |
| 4 | 1 | 1 |  |  | 6 | 3 |  |
| 5 | 2 | 3 | 1 |  |  | 3 | zoom 0.87 |
| 6 | 2 |  |  |  | 1 |  | zoom 0.87 |
| 7 | 3,4 |  | 1 |  |  |  |  |
| 8 | 4 | 3 | 1 |  | 4 | 4 |  |
| 9 | 3 |  |  |  |  |  |  |
| 10 | 2 | 1 |  |  | 5 | 9 |  |
| 11 | 2 | 1 |  |  | 1 |  |  |
| 12 | 3 |  |  |  | 6 |  |  |
| 13 | 4 | 1 |  |  | 4 | 3 |  |
| 14 | 3 |  |  |  | 6 | 4 |  |
| 15 |  |  |  |  |  | 6 |  |
| 16 | 2 | 1 |  |  | 3 | 10 | zoom 0.87 |
| 17 | 0 | 1 |  |  |  |  |  |
| 18 | 0 |  | 1 |  | 1 | 6 |  |
| 19 | 0 |  | 1 |  |  | 9 | zoom 0.78 |
| 21 | 0 |  |  |  |  | 4 |  |
| 22 | 0 | 1 |  |  |  |  | zoom 0.78 |
| 24 |  |  |  |  | 5 | 1 |  |
| 25 | 1,2 |  |  |  |  |  |  |
| 27 | 3 |  |  |  |  | 1 |  |
| 33 | 0 |  |  |  |  | 1 | boss room |

#### Water Temple (`WaterTemple`, 26 rooms)

| Room | Floors | C | GS | K | Fl | E | Notes |
|---|---|---|---|---|---|---|---|
| 0 | 0,1,2 |  |  |  | 6 | 4 |  |
| 1 | 0,1 |  | 1 |  | 1 |  |  |
| 2 | -1 | 1 | 1 |  | 8 | 4 |  |
| 3 | -1,0 | 1 |  |  | 3 | 4 |  |
| 4 | 1 | 1 |  |  | 7 | 4 |  |
| 5 | -1,0,1,2 |  |  |  | 2 | 2 |  |
| 6 | 1,2 |  |  |  | 7 | 6 |  |
| 7 | 2 | 1 |  |  | 3 |  |  |
| 8 | 0,1 | 1 |  |  | 5 | 3 |  |
| 10 | 1,2 |  |  |  | 5 | 3 |  |
| 11 | 2 |  |  |  |  |  |  |
| 12 | 0 |  |  |  | 1 | 6 |  |
| 14 | 0 |  |  |  | 9 | 5 |  |
| 15 | 0 | 1 |  |  | 3 | 3 |  |
| 16 |  |  |  |  | 1 |  |  |
| 17 | 0,1,2 | 1 |  |  | 7 |  |  |
| 18 | 0 | 1 |  |  | 3 | 3 |  |
| 20 | 1 | 1 |  |  | 7 |  |  |
| 21 | 1 |  | 1 |  | 3 |  | zoom 0.9 |
| 22 | 2 |  |  |  | 4 | 1 |  |
| 23 | 2 |  |  |  | 5 | 1 | boss room; heart container |
| 24 | 0 |  | 1 |  |  | 2 |  |
| 25 | 1 |  | 1 |  |  | 3 |  |

#### Spirit Temple (`SpiritTemple`, 34 rooms)

| Room | Floors | C | GS | K | Fl | E | Notes |
|---|---|---|---|---|---|---|---|
| 0 | 0 |  |  |  |  | 6 |  |
| 1 | 0 |  |  |  | 1 | 5 |  |
| 2 | 0 | 1 |  |  | 6 | 5 |  |
| 3 | 0 |  |  |  | 1 | 1 |  |
| 4 | 0 | 1 | 1 |  | 3 | 6 | 5 silver rupees |
| 5 | 0 |  |  |  | 3 |  |  |
| 6 | 0,1 | 1 |  |  | 1 | 6 |  |
| 7 | 1,2 | 2 | 2 |  | 6 | 1 |  |
| 8 | 2 |  |  |  | 12 |  |  |
| 9 | 2 | 1 |  |  |  | 3 | 5 silver rupees |
| 10 | 2 |  | 1 |  | 4 |  |  |
| 11 | 2 |  |  |  | 1 | 1 |  |
| 12 | 1,2 |  |  |  | 9 |  |  |
| 13 | 0 |  |  |  |  | 1 |  |
| 14 | 0 | 1 |  |  | 2 | 1 |  |
| 15 | 0 |  | 1 |  | 5 |  | 5 silver rupees |
| 16 | 0 | 1 |  |  | 4 | 1 |  |
| 17 | 0 |  |  |  | 1 | 3 |  |
| 18 | 1 | 2 |  |  | 1 | 2 |  |
| 19 | 0,1 |  |  |  | 5 |  |  |
| 20 | 2 |  |  |  | 2 | 1 |  |
| 21 | 2 |  |  |  |  | 4 |  |
| 22 | 2 |  |  |  | 5 | 3 |  |
| 23 | 2 | 2 |  |  | 5 |  |  |
| 24 | 2 |  |  |  |  | 1 |  |
| 25 | 1,2 |  |  |  | 9 |  |  |
| 26 | 2 | 1 |  |  |  |  |  |
| 27 | 2,3 |  |  |  | 1 | 4 |  |
| 28 | 3 |  |  |  | 3 |  |  |
| 29 | 3 | 1 |  |  | 1 | 10 |  |
| 30 | 3 |  |  |  | 5 | 4 |  |
| 31 | 3 | 1 |  |  | 6 | 5 |  |
| 32 | 2 |  |  |  | 2 | 1 | hidden on minimap |
| 33 | 2 |  |  |  | 7 | 3 | boss room; heart container |

#### Shadow Temple (`ShadowTemple`, 32 rooms)

| Room | Floors | C | GS | K | Fl | E | Notes |
|---|---|---|---|---|---|---|---|
| 0 | -1 |  |  |  | 2 |  |  |
| 1 | -1 |  |  |  | 5 |  |  |
| 2 | -1 |  |  |  | 4 | 2 |  |
| 3 | -1 | 1 |  |  | 1 | 3 |  |
| 4 | -1 | 1 |  |  | 2 |  |  |
| 5 | -2,-1 |  |  |  | 1 | 1 |  |
| 6 | -2 | 1 |  |  | 3 |  | 5 silver rupees |
| 7 | -2 | 1 |  |  |  | 2 |  |
| 8 | -2 |  |  |  |  | 4 |  |
| 9 | -3 |  |  |  | 4 | 4 | 5 silver rupees; zoom 0.8 |
| 10 | -3 |  |  |  |  | 4 |  |
| 11 | -3 | 2 | 1 |  | 3 |  |  |
| 12 | -3 |  |  |  | 2 | 2 | 5 silver rupees |
| 13 | -3 |  |  | 1 | 7 | 4 |  |
| 14 | -3 |  | 1 |  | 2 | 1 |  |
| 15 | -3 | 1 |  |  | 1 | 2 |  |
| 16 | -3 | 2 |  |  | 1 | 4 |  |
| 17 | -4 |  | 1 |  | 5 | 2 | zoom 0.25 |
| 18 | -4 |  |  |  |  | 2 |  |
| 19 |  | 2 |  |  | 3 | 2 |  |
| 20 | -4 |  | 1 |  | 1 |  |  |
| 21 | -4 | 1 |  |  | 1 | 1 |  |
| 22 | -4 |  |  |  | 1 |  |  |
| 23 | -4 |  |  |  |  |  | hidden on minimap |
| 24 | -4 |  |  |  |  | 1 | boss room; heart container |
| 26 | -1 |  |  |  | 2 |  |  |
| 27 | -3 |  |  |  | 1 |  |  |
| 29 | -3 |  |  |  |  |  |  |
| 30 | -1 |  |  |  | 1 | 2 |  |
| 31 | -3 | 2 | 1 |  |  |  |  |

#### Bottom of the Well (`BottomOfTheWell`, 13 rooms)

| Room | Floors | C | GS | K | Fl | E | Notes |
|---|---|---|---|---|---|---|---|
| 0 | -1 |  |  |  | 1 | 1 |  |
| 1 | -1 | 7 |  |  | 12 | 6 |  |
| 2 | -1 | 1 |  |  | 2 | 1 |  |
| 3 | -1 |  |  | 1 | 3 | 7 |  |
| 4 | -2,-1 |  | 1 |  |  | 4 |  |
| 5 | -1 |  | 1 |  |  | 1 |  |
| 6 | -1 | 1 |  |  | 3 | 4 |  |
| 7 | -1 |  | 1 |  | 1 | 1 |  |
| 8 | -2,-1 | 1 |  |  | 2 |  |  |
| 9 | -2 | 1 |  |  | 10 | 3 | 5 silver rupees |
| 10 | -2,-1 |  |  |  |  |  |  |
| 11 | -1 | 1 |  |  | 1 |  |  |
| 12 | -2,-1 |  |  |  |  |  |  |

#### Ice Cavern (`IceCavern`, 12 rooms)

| Room | Floors | C | GS | K | Fl | E | Notes |
|---|---|---|---|---|---|---|---|
| 0 | 0 |  |  |  | 2 |  |  |
| 1 | 0 |  |  |  | 6 | 3 |  |
| 2 | 0 |  |  |  | 3 |  |  |
| 3 | 0 |  | 1 |  | 1 | 2 | 5 silver rupees |
| 4 | 0 |  |  |  | 2 | 1 |  |
| 5 | 0 | 1 |  |  | 4 | 8 |  |
| 6 | 0 | 1 | 1 |  | 11 | 3 |  |
| 7 | 0 |  |  |  | 6 |  |  |
| 8 | 0 | 1 | 1 |  |  | 3 | 5 silver rupees |
| 9 | 0 |  |  |  |  | 2 |  |
| 10 | 0 | 1 |  |  | 1 | 1 |  |
| 11 | 0 |  |  |  |  |  |  |

#### Gerudo Training Ground (`GerudoTrainingGround`, 11 rooms)

| Room | Floors | C | GS | K | Fl | E | Notes |
|---|---|---|---|---|---|---|---|
| 0 | 0 | 2 |  |  | 2 |  |  |
| 1 | 0 | 1 |  |  | 5 | 4 |  |
| 2 | 0 |  |  |  | 5 |  | 10 silver rupees |
| 3 | 0,1 | 1 |  |  | 8 | 9 |  |
| 4 | 0,1 | 1 |  |  | 5 |  |  |
| 5 | 0 | 2 |  |  | 9 | 4 |  |
| 6 | 0 |  |  |  | 3 | 2 | 5 silver rupees |
| 7 | 0 | 1 |  |  | 5 | 3 |  |
| 8 | 0,1 | 8 |  |  | 4 |  |  |
| 9 | 0 | 1 |  |  | 4 | 2 | 5 silver rupees |
| 10 | 0 | 5 |  |  | 4 | 3 |  |

#### Inside Ganon's Castle (`InsideGanonCastle`, 27 rooms)

| Room | Floors | C | GS | K | Fl | E | Notes |
|---|---|---|---|---|---|---|---|
| 0 | 0 |  |  |  |  | 2 |  |
| 1 |  |  |  |  | 1 |  |  |
| 2 | 0 | 1 |  |  | 2 | 2 |  |
| 3 | 0 |  |  |  | 2 | 1 | 5 silver rupees |
| 4 | 0 |  |  |  |  |  |  |
| 5 | 0 | 2 |  |  | 1 | 2 |  |
| 6 | 0 |  |  |  | 2 |  |  |
| 7 | 0 |  |  |  |  |  |  |
| 8 | 0 | 2 |  |  | 4 | 3 |  |
| 9 | 0 |  |  |  |  |  |  |
| 10 | 0 |  |  |  | 2 | 5 | 5 silver rupees |
| 11 | 0 |  |  |  |  |  |  |
| 12 | 0 | 7 |  |  | 2 | 4 |  |
| 13 | 0 | 2 |  |  | 2 |  |  |
| 14 | 0 |  |  |  | 1 |  | 5 silver rupees |
| 15 | 0 |  |  |  | 1 | 1 |  |
| 16 | 0 |  |  |  | 1 | 2 | 5 silver rupees |
| 17 | 0 | 1 |  |  | 18 | 14 |  |
| 18 | 0 |  |  |  |  |  |  |
| 19 | 0,1 |  |  |  |  | 4 |  |
| 20 | 1,2 |  |  |  | 1 | 2 |  |
| 21 | 2 |  |  |  |  |  |  |
| 22 | 3 |  |  |  | 1 | 2 |  |
| 23 | 3 |  |  |  |  |  |  |
| 24 | 3,4 | 1 |  |  | 4 | 2 |  |
| 25 | 4,5 |  |  |  |  |  |  |

### Room keys that could not be tied to a dungeon room

Five names carry a room number but no dungeon with a room list: two Gerudo Fortress "get on table" keys, two for the royal family's tomb, and one Water-Stone key naming room 6 without a dungeon (Jabu-Jabu by its content; guess). They are in `roomFlagsUnassigned`. Deku Tree keys use letters (`Level_RoomH_*`) and some Shadow Temple keys use floor codes (`B1F_D`, `B3FB4F`); neither names a room number.

## How the game picks a minimap

Names come from the program's string table and the layout files, values from data tables; no code was read.

| Fact | Confidence | Evidence |
|---|---|---|
| The map screen and the minimap are one layout driven by pattern parameters: `FieldMapPattern`, `FieldMiniMapPattern`, `DungeonMapPattern`, `DungeonMiniMapPattern`, plus `MapType`, `FloorNum`, `WaterLevel`, `MapItemPattern`, `IsReverse`, `FadeMiniMap`, `ZoomMiniMapType` | confirmed | the names are in the program's string table and in the map-menu layout, whose node groups are `N_PatternField`, `N_PatternDungeon`, `N_PatternFieldMini`, `N_PatternDungeonMini` |
| The dungeon pattern values are `Default` plus ten dungeon names: Deku Tree, Dodongo's Cavern, Jabu-Jabu, Forest, Fire, Ice, Water, Bottom of the Well, Shadow, Spirit (that order; Gerudo Training Ground and Ganon's Castle are not in it) | likely | the list sits next to the `DungeonMapPattern` parameter of the map-icon layouts in the string table; the map-menu layout itself was not matched to the list |
| A field map's pattern is chosen per area, most likely by the area index | guess | 31 area indices; no value table found; needs a look in the running game |
| Dungeon maps are drawn per floor: the table gives each dungeon a floor count, a lowest floor and a floor list per room; the layout has floor tabs `Floor_00` to `Floor_04` | likely | map parameter table (1 to 5 floors; Ganon's Castle lists 7, which the five tab names do not cover) and layout node names |
| The map picture is captured from the scene instead of drawn per area: the layout has capture panes (`C_CaptureMap_00`; upper, lower, Gerudo and dungeon variants) and each stage has a height-map block (bounding box, texel size) | likely | layout node names and the stage entries; the shared texture pack holds only world-map pieces and icons, no per-area map picture |
| `mapMode` in the table: 0 = overworld map, 1 = dungeon with a minimap, -1 = Lake Hylia and Lon Lon Ranch (listed in the map table although the scene table has no stage for them); absent for the training grounds, Inside Ganon's Castle, the crumbling castle, the adult town and the child meadow | confirmed | map parameter table; `mapMode` in `bancStages` for the stages that have an entry |
| Rooms can be hidden from the minimap and carry a zoom scale: 3 rooms are hidden (Dodongo's Cavern 21, Spirit Temple 32, Shadow Temple 23); 15 rooms use a zoom other than 1 (0.25 to 1.6) | confirmed | map parameter table |

## Open questions

- Live current room: needs the running game; no room key found yet that acts as a plain "current room" number.
- Value tables behind `FieldMapPattern` / `FieldMiniMapPattern` (index or name).
- Which save cells, if any, record open state for the six room-tagged chests without a named match, and whether the 132 named candidates persist after saving and reloading on an unmodified game.
- Inside the Deku Tree, the room keys use letters, so none are assigned to a room.

**Versions read:** [dazemc/bomb-flower](https://github.com/dazemc/bomb-flower/blob/fc0ec7e261662bff644cce0741973831e80d1566/assets/schema/gamedata_110.json) at `fc0ec7e2`; [ootrando/ootrr](https://github.com/ootrando/ootrr/blob/ac51690817cffe63d3fb201b8ed88cdb935753e0/data/flag_names.tsv) at `ac516908`.
