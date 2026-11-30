# Threads of Time (pause-menu story log)

Game version 1.1.1. Machine-readable: [../data/threads-of-time.json](../data/threads-of-time.json). Values and hashes of the step keys: [enums.md](enums.md). Key layout: [save-format.md](save-format.md).

## How an entry works

- The game's message archive holds **20 entry files**, one per Threads of Time entry. Each has a title, a text per step, and a `Complete` text that is the whole-story summary.
- Every entry has one save key `Step_<name>` (type Enum, default `NotReady`, reset type 8: on new game, presumed). Its value is the murmur3 of the step's name (e.g. `Complete` = `0x4C0A63F4`). The log text shown is chosen by that value. *Confidence: confirmed* (value tables in [enums.md](enums.md); labels in the message files match the value names, e.g. `GoToHyruleCastle`, `Step02`).
- Values with no text in the message file exist in the enum (marked `hasText: false` in the data); they are hand-off states with no on-screen text. *likely*.
- The game also has boolean expressions named `<entry>_IsCompleted_Exp` and `<entry>_IsAfter_<step>_Exp`. They are not save keys (checked: absent from a save); `IsCompleted` is the test `Step_<entry> == Complete`. *likely* (the one enum whose expression text was checked, Step_SubEvent_GetSwordBigGoron, agrees).
- The menu shows an unopened entry as a placeholder title and caption and a finished one with a `Complete` label. How many lines the list shows and their order are not in the data tables (open question below).

## Step_AllSage: what it means

`Step_AllSage` (`0x003694B5`) belongs to the entry **"Awakening the Five Sages"**, not to the stones. It reads `Step01_01` while some sages are awakened and the player has not finished the sequence, and `Complete` after the fifth sage and the return to the Temple of Time (Zelda's reveal, `HavePlayedEvent.Dm_SageRoom_0010`). *Confirmed*: six earlier saves hold `Step01_01` (Forest, Water, Fire and usually Shadow already awakened; `Dm_SageRoom_0010` false), six late saves hold `Complete` (all five awakened; `Dm_SageRoom_0010` true).

The three stones are covered by the entry titled "Three Spiritual Stones", whose key is **`Step_DoorOfTime`** (`0x378913CA`), and by one entry per stone (`Step_Get_StoneOfForest`, `Step_Get_StoneOfFire`, `Step_Get_StoneOfWater`). Older notes that said `Step_AllSage` marks the stones are wrong.

`AllSage_AwakeSageCount` (`0xBF5F1321`) is not a 0-to-5 counter: it is 1 or 2 in earlier saves and 0 in late saves, so it looks like sages awakened and not yet reported to Sheik. *likely*. `AllSage_MeetSheikCount` (`0xC96DDD27`) is 3 early and 4 late.

## Entries

Confidence in the "Complete" column is for the statement *this entry is finished when `Step_X` = `Complete`*. Evidence is two groups of six saves (late = all five sages done, early = before that), plus recorded change logs.

| # | Title | Kind | Step key | Hash | Values | With text | Complete | Seen early / late |
|---|---|---|---|---|---|---|---|---|
| 1 | Link Wakes Up | story | `Step_Meet_DekuTree` | `0x3372689B` | 6 | 1 | likely | Complete / Complete |
| 2 | The Great Deku Tree | story | `Step_Get_StoneOfForest` | `0x7D776B61` | 8 | 1 | likely | Complete / Complete |
| 3 | Princess of Hyrule Castle | story | `Step_Goto_HyruleCastle` | `0xDB89C1A9` | 10 | 5 | likely | Complete / Complete |
| 4 | Spiritual Stone of Fire | story | `Step_Get_StoneOfFire` | `0x1002B466` | 21 | 6 | likely | Complete / Complete |
| 5 | Spiritual Stone of Water | story | `Step_Get_StoneOfWater` | `0x5BCA02A6` | 20 | 10 | likely | Complete / Complete |
| 6 | Three Spiritual Stones | story | `Step_DoorOfTime` | `0x378913CA` | 12 | 10 | likely | Complete / Complete |
| 7 | Forest Temple Mysteries | story | `Step_SageOfForest` | `0xA9632CCA` | 16 | 7 | likely | Complete / Complete |
| 8 | Disaster in Goron City | story | `Step_SageOfFire` | `0xEEA87AEC` | 14 | 6 | likely | Complete / Complete |
| 9 | Disaster in Zora Domain | story | `Step_SageOfWater` | `0x560A64AF` | 15 | 8 | likely | Complete / Complete |
| 10 | Creature of Darkness | story | `Step_SageOfShadow` | `0x7A91DBD5` | 11 | 5 | confirmed | Complete, MeetBoss / Complete |
| 11 | Missing in the Desert | story | `Step_SageOfSpirit` | `0x19189E9D` | 20 | 14 | confirmed | Step02 / Complete |
| 12 | Awakening the Five Sages | story | `Step_AllSage` | `0x003694B5` | 11 | 8 | confirmed | Step01_01 / Complete |
| 13 | Light and Darkness | story | `Step_Defeat_Ganon` | `0x746F47C0` | 12 | 8 | guess | Ready / Step04 |
| 14 | Malon's Friend | story | `Step_Get_Epona` | `0x92431C55` | 11 | 8 | likely | Complete / Complete |
| 15 | To the Great Fairy | story | `Step_Meet_GreatFairy` | `0x682D1169` | 7 | 4 | confirmed | GoToHyruleCastle / Complete |
| 16 | A Song of the Royal Family | subevent | `Step_SubEvent_GetMelodySun` | `0x44063C4E` | 4 | 2 | likely | Complete / Complete |
| 17 | Stir the Scarecrow's Soul! | subevent | `Step_SubEvent_GetScarecrow` | `0x9472302B` | 8 | 6 | likely | Complete / Complete |
| 18 | Broken Windmill, Dry Well | subevent | `Step_SubEvent_GetStormSong` | `0x7A5B9537` | 9 | 4 | likely | Complete / Complete |
| 19 | From a Pocket Egg Comes... | subevent | `Step_SubEvent_GetSwordBigGoron` | `0x26A2E01C` | 27 | 22 | confirmed | EggHatched, Ready, Step02, Step03 / Complete |
| 20 | Happy Mask Shopkeeper | subevent | `Step_SubEvent_MaskSalesman` | `0xEA010310` | 19 | 17 | likely | Complete / Complete |

"Kind": `story` entries have no `SubEvent_` prefix in the message files, `subevent` entries do. The in-game grouping into main and side is not known.

## Per entry

### Link Wakes Up

`Step_Meet_DekuTree` `0x3372689B` · message file `ChallengeMsg/Info_Meet_DekuTree` · complete = `Complete` (`0x4C0A63F4`), likely.

Opening chapter: the Deku Tree summons Link; Mido blocks the path until Link owns a sword and shield.

No completing cutscene could be told apart from the others in our saves.

Other cutscenes named in the entry's own event flow (string-table order, not play order; late/early of 6 saves true): `Dm_Kokiri_0070` 6/6, `Dm_Kokiri_0075` 6/6. *guess* for any role.

Related keys: `KokiriForest_Meet_DekuTree_BoughtDekuShield` `0x1EC2CF04`, `KokiriForest_Meet_DekuTree_OpenDekuTreeMouth` `0x9A60A460`.

Game expression: `Meet_DekuTree_IsCompleted_Exp`.

Only the name and the Complete text exist; Step01 to Step03 have no text of their own. The two KokiriForest_Meet_DekuTree_* flags are true in every save and are the likely markers for the shield and the tree opening.

- Open: Which cutscene flips Step_Meet_DekuTree to Complete (the flow holds Dm_Kokiri_0070 and Dm_Kokiri_0075).

### The Great Deku Tree

`Step_Get_StoneOfForest` `0x7D776B61` · message file `ChallengeMsg/Info_Get_StoneOfForest` · complete = `Complete` (`0x4C0A63F4`), likely.

Deku Tree dungeon and Gohma, ending with the Kokiri Emerald.

Steps with text (our wording): `GoInside` enter the tree; `MeetBoss` reach the boss; `GoToBossRoom` boss room reached; `DefeatBoss` Gohma beaten; `GoToWarpPoint` leave through the warp pad.

| Event key | Hash | Role | Late/early (of 6) | Confidence | Evidence |
|---|---|---|---|---|---|
| `HavePlayedEvent.Dm_Deku_BossOut` | `0x5882768C` | moves the step chain forward after Gohma | 6/6 | confirmed | change log of the Gohma fight: the step advanced together with this cutscene |

Other cutscenes named in the entry's own event flow (string-table order, not play order; late/early of 6 saves true): `Dm_Deku_BossIn` 6/6, `Dm_SY_Treasurebox` 6/6, `Dm_Kokiri_0063` 6/6, `Dm_Deku_0003` 6/6. *guess* for any role.

Related keys: `Get_StoneOfForest_Complete_Mido_TalkEnd` `0x356BD37B`, `HaveDefeatedEnemy_Enemy_DungeonBoss_Gohma` `0xC866BDAA`.

Game expression: `Get_StoneOfForest_IsCompleted_Exp`.

Eight values, none with log text. Complete is written after the warp pad; Get_StoneOfForest_Complete_Mido_TalkEnd is true in every save.

- Open: Exact cutscene that writes Complete (after DefeatBoss and GoToWarpPoint).

### Princess of Hyrule Castle

`Step_Goto_HyruleCastle` `0xDB89C1A9` · message file `ChallengeMsg/Info_Goto_HyruleCastle` · complete = `Complete` (`0x4C0A63F4`), likely.

Walk to Hyrule Castle, wake Talon with the cucco, meet Zelda.

Steps with text (our wording): `Step02` owl hint, leave the forest; `Step02_01` reach Castle Town; `Step03` meet Malon, promise to wake Talon; `Step04` Talon woken with the cucco.

| Event key | Hash | Role | Late/early (of 6) | Confidence | Evidence |
|---|---|---|---|---|---|
| `HavePlayedEvent.Dm_HrlCastle_0060` | `0x8E15FFD6` | highest-numbered castle cutscene in the flow | 6/6 | guess | numbering only; the saves cannot separate it from the other castle cutscenes |

Other cutscenes named in the entry's own event flow (string-table order, not play order; late/early of 6 saves true): `Dm_HrlField_0010` 6/6, `Dm_HrlCastle_0045` 6/6, `Dm_HrlCastle_0050` 6/6, `Dm_Kokiri_0150` 6/6, `Dm_Kokiri_0155` 6/6, `Dm_SY_BancChangeArrive_HyruleField` 6/6, `Dm_HrlCastle_0035` 6/6, `Dm_HrlField_0005` 6/6, `Dm_HrlCastle_0020` 6/6, `Dm_HrlField_0000` 6/6, `Dm_HrlCastle_0030` 6/6, `Dm_SY_GetInEvent` 0/0. *guess* for any role.

Related keys: `HaveTalked_Special.Goto_HyruleCastle_Goto_HyruleCastle_AfterMalonAppear_Event38` `0x004F5535`.

Game expression: `Goto_HyruleCastle_IsCompleted_Exp`.

Flow cutscenes: Dm_HrlField_0000/0005/0010, Dm_HrlCastle_0020/0030/0035/0045/0050/0060, Dm_Kokiri_0150/0155, Dm_SY_BancChangeArrive_HyruleField. All true in every save. Step03_01, Step03_02 have no text.

- Open: Which cutscene writes Complete (meeting Zelda); needs a save just before and after.

### Spiritual Stone of Fire

`Step_Get_StoneOfFire` `0x1002B466` · message file `ChallengeMsg/Info_Get_StoneOfFire` · complete = `Complete` (`0x4C0A63F4`), likely.

Kakariko, Death Mountain, Goron City, Saria's Song for Darunia, Dodongo's Cavern, Goron's Ruby.

Steps with text (our wording): `KakarikoVillageNpc` Impa sends Link to Kakariko; `DeathMtTrailIn` gate guard lets Link up the mountain; `GoronCityDarniaroomNpcTalk01` in Goron City; `DarniaRoomKokiriTalk` Darunia will not listen; `DodongoCavernOpne` Saria's Song works; cavern assigned (spelling as in the game); `EscapeDungeon` King Dodongo beaten, leave the cavern.

| Event key | Hash | Role | Late/early (of 6) | Confidence | Evidence |
|---|---|---|---|---|---|
| `HavePlayedEvent.Dm_DodongoCave_BossOut` | `0x764B65D6` | moves the step to EscapeDungeon | 6/6 | confirmed | change log of the boss fight |
| `HavePlayedEvent.Get_StoneOfFire_DefeatBoss` | `0xC1DF671E` | set with the boss-out cutscene | 6/6 | confirmed | same change log |
| `HavePlayedEvent.Dm_Goron_0025` | `0x7BE282FB` | Goron scene in the flow after the boss | 6/6 | guess | flow list only |

Other cutscenes named in the entry's own event flow (string-table order, not play order; late/early of 6 saves true): `Dm_DeathMtTrail_0010` 6/6, `Dm_DodongoCave_BossIn` 6/6, `Dm_Goron_0030` 6/6, `Dm_Goron_0020` 6/6, `Dm_SY_Treasurebox` 6/6, `Dm_Goron_0028` 0/0, `Dm_SY_Ocarina` 6/6. *guess* for any role.

Related keys: `HaveDefeatedEnemy_Enemy_DungeonBoss_Dodongo` `0xE4E3FDB8`, `Get_StoneOfFire_Darunia_PlayOcarina_IsReacted` `0x32B215A7`.

Game expression: `Get_StoneOfFire_IsCompleted_Exp`.

21 values; values with a log text are marked in the data. The step also passes through Kokiri Forest states (KokiriForestNPCTalk, KokiriForestIn, SariaMelodyGet/Play) for Saria's Song.

- Open: Which cutscene follows EscapeDungeon to Complete (the stone hand-over).

### Spiritual Stone of Water

`Step_Get_StoneOfWater` `0x5BCA02A6` · message file `ChallengeMsg/Info_Get_StoneOfWater` · complete = `Complete` (`0x4C0A63F4`), likely.

Impa's hint, Zora's River and Domain, Ruto's letter, Jabu-Jabu's Belly, Barinade, Zora's Sapphire.

Steps with text (our wording): `Step01` Impa names the Zora; `Step03` waterfall opened with the royal song; `Step04` King Zora: Ruto is missing; `Step06` Ruto's bottle at the lake; `Step07` letter shown, Jabu-Jabu path opened; `Step09` swallowed by Jabu-Jabu; `Step11` Ruto found inside; `Step12` stone found, Ruto separated.

| Event key | Hash | Role | Late/early (of 6) | Confidence | Evidence |
|---|---|---|---|---|---|
| `HavePlayedEvent.Dm_InsideJabu_Jabu_BossOut` | `0x8AD33D7F` | boss scene before the stone is given | 6/6 | guess | flow list; the saves cannot order it |

Other cutscenes named in the entry's own event flow (string-table order, not play order; late/early of 6 saves true): `Dm_ZoraFountain_0010` 6/6, `Dm_InsideJabu_Jabu_0000` 6/6, `Dm_InsideJabu_Jabu_0010` 6/6, `Dm_ZoraRiver_0010` 6/6, `Dm_Zora_0010` 6/6, `Dm_ZoraRiver_0000` 6/6, `Dm_InsideJabu_Jabu_0020` 6/6, `Dm_InsideJabu_Jabu_0030` 6/6, `Dm_InsideJabu_Jabu_BossIn` 6/6, `Dm_HrlField_0020` 6/6, `Dm_SY_Ocarina` 6/6. *guess* for any role.

Related keys: `Get_StoneOfWater_MeetImpa` `0xA5C7AEBF`, `Get_StoneOfWater_GetRutoLetter` `0x77DC0488`, `Get_StoneOfWater_DiscoveryStone` `0x3CCBCD59`, `Get_StoneOfWater_BigOctoDefeat` `0x26C6448D`, `Get_StoneOfWater_ReadRutoLetter` `0xBAC58593`.

Game expression: `Get_StoneOfWater_IsCompleted_Exp`.

A change log shows Ready to Step01 with the Impa talk (confirmed). Step13, Step13_01 and Step14 have no text. Get_StoneOfWater_ReadRutoLetter and _TalkedKingZora stay false even in complete saves, so they are not completion flags.

- Open: Meaning of Step13, Step13_01, Step14 (no text).

### Three Spiritual Stones

`Step_DoorOfTime` `0x378913CA` · message file `ChallengeMsg/Info_DoorOfTime` · complete = `Complete` (`0x4C0A63F4`), likely.

Entry titled Three Spiritual Stones: Zelda's request, Zelda's Lullaby, the stones, the Ocarina of Time scene, opening the Door of Time.

Steps with text (our wording): `Step01` promise to Zelda; `Step02` Impa teaches Zelda's Lullaby; `Step2_1` Goron Ruby obtained first; `Srep2_1_1` same, second hint (spelling as in the game); `Step2_2` Zora Sapphire obtained first; `Step03` all three stones collected; `Step04` Impa and Zelda flee on horseback; `Step05` Ocarina of Time and Song of Time; `Step06` stones placed, Door of Time opens.

| Event key | Hash | Role | Late/early (of 6) | Confidence | Evidence |
|---|---|---|---|---|---|
| `HavePlayedEvent.Dm_HrlField_0020` | `0x53EFE6F6` | Impa/Zelda field send-off; the door stays shut until it has played | 6/6 | likely | earlier research note plus its presence in this flow |
| `HavePlayedEvent.Dm_TimeTemple_0040` | `0x3E78EDD3` | temple scene in the flow | 6/6 | guess | flow list only |

Other cutscenes named in the entry's own event flow (string-table order, not play order; late/early of 6 saves true): `Dm_HrlField_0060` 6/6, `Dm_MelodyGet_Time` 6/6, `Dm_TimeTemple_0010` 6/6, `Dm_SageRoom_0000` 6/6, `Dm_TimeTemple_0030` 6/6, `Dm_SageRoom_0005` 6/6, `Dm_MelodyGet_Zelda` 6/6, `Dm_TimeTemple_0020` 6/6, `Dm_SY_Ocarina` 6/6. *guess* for any role.

Related keys: `DoorOfTime_AfterAwakeInpa` `0x5F3EE76A`.

Game expression: `DoorOfTime_IsCompleted_Exp`.

This entry covers the three stones; it is not Step_AllSage. Step_DoorOfTime is Complete in every save we hold. DoorOfTime_AfterAwakeInpa is true only in the late saves.

- Open: Whether Step2_1, Srep2_1_1 and Step2_2 are order-of-stones branches (their texts agree).

### Forest Temple Mysteries

`Step_SageOfForest` `0xA9632CCA` · message file `ChallengeMsg/Info_SageOfForest` · complete = `Complete` (`0x4C0A63F4`), likely.

Forest Temple chain: Sheik's hint, Kakariko graveyard Hookshot, the temple, Phantom Ganon, Saria.

Steps with text (our wording): `Step01` Sheik names the tool in Kakariko; `Step03` graveyard challenge; `Step04` Hookshot obtained; `Step05` Sacred Forest Meadow; `Step06` inside the temple; `Step06_2` four ghosts beaten.

| Event key | Hash | Role | Late/early (of 6) | Confidence | Evidence |
|---|---|---|---|---|---|
| `HavePlayedEvent.Dm_Awake_Forest_Get` | `0xEFA43A16` | Saria awakens and hands over the Forest Medallion | 6/6 | likely | true in every late save; same pattern as Shadow and Spirit where the flip was seen |

Other cutscenes named in the entry's own event flow (string-table order, not play order; late/early of 6 saves true): `Dm_ForestTemple_BossOut` 6/6, `Dm_MelodyGet_Forest` 6/6, `Dm_LostWood_0015` 6/6, `Dm_ForestTemple_0016` 6/6, `Dm_LostWood_0021` 6/6, `Dm_LostWood_0025` 6/6, `Dm_SY_Treasurebox` 6/6, `Dm_ForestTemple_BossIn` 6/6, `Dm_SY_Ocarina` 6/6. *guess* for any role.

Related keys: `ForestTemple_SageOfForest_BossAppearance` `0xD99E718A`, `HaveDefeatedEnemy_Enemy_DungeonBoss_PhantomGanon` `0x92CB86BB`.

Game expression: `SageOfForest_IsCompleted_Exp`.

16 values; Step06_1_0, _1_1, _1_2 and Step07 to Step09 have no text.

- Open: Meaning of Step06_1_x and Step07 to Step09.

### Disaster in Goron City

`Step_SageOfFire` `0xEEA87AEC` · message file `ChallengeMsg/Info_SageOfFire` · complete = `Complete` (`0x4C0A63F4`), likely.

Goron City after seven years, Darunia's son, Fire Temple, Volvagia, Fire Medallion.

Steps with text (our wording): `StopDaruniaJr` meets Darunia's son; `MoveStatue` shortcut learned; `MeetDarunia` Death Mountain Crater; `GetBossKey` Darunia heads for the boss; `MeetBoss` Gorons rescued.

| Event key | Hash | Role | Late/early (of 6) | Confidence | Evidence |
|---|---|---|---|---|---|
| `HavePlayedEvent.Dm_Awake_Fire_Get` | `0x6631263D` | Darunia awakens and hands over the Fire Medallion | 6/6 | likely | true in every late save; same pattern as Shadow and Spirit |

Other cutscenes named in the entry's own event flow (string-table order, not play order; late/early of 6 saves true): `Dm_FireTemple_0000` 6/6, `Dm_FireTemple_0010` 6/6, `Dm_MelodyGet_Fire` 6/6, `Dm_FireTemple_BossIn` 6/6, `Dm_FireTemple_BossOut` 6/6, `Dm_SY_GetInEvent` 0/0, `SageOfFire_CityIn` 6/6, `SageOfFire_DefeatBoss` 6/6. *guess* for any role.

Related keys: `SageOfFire_GenerateDaruniaJr` `0x07BAC3CE`, `SageOfFire_Step02_DoorOpen` `0x56F40096`, `HaveDefeatedEnemy_Enemy_DungeonBoss_Volvagia` `0xE46A9E97`.

Game expression: `SageOfFire_IsCompleted_Exp`.

14 values; TalkDaruniaJr, EnterCrater, MeetSheik, EnterTemple, DefeatBoss and GoToWarpPoint have no text.

### Disaster in Zora Domain

`Step_SageOfWater` `0x560A64AF` · message file `ChallengeMsg/Info_SageOfWater` · complete = `Complete` (`0x4C0A63F4`), likely.

Frozen Zora's Domain, Ice Cavern, Water Temple, Morpha, Water Medallion.

Steps with text (our wording): `Step00` lake dried, Zora Domain sealed; `Step01` Zora Domain frozen; `Step03` cold traced to the Ice Cavern; `Step04` Sheik in the cavern; `Step05` King Zora freed, Serenade of Water; `Step06` Iron Boots, entering the temple; `Step07` meets Ruto inside.

| Event key | Hash | Role | Late/early (of 6) | Confidence | Evidence |
|---|---|---|---|---|---|
| `HavePlayedEvent.Dm_Awake_Water_Get` | `0xC83F6E66` | Ruto awakens and hands over the Water Medallion | 6/6 | likely | true in every late save; same pattern as Shadow and Spirit |

Other cutscenes named in the entry's own event flow (string-table order, not play order; late/early of 6 saves true): `Dm_WaterTemple_0010` 6/6, `Dm_WaterTemple_BossIn` 6/6, `Dm_WaterTemple_BossOut` 6/6, `Dm_WaterTemple_0020` 6/6, `Dm_WaterTemple_0021` 6/6, `Dm_WaterTemple_0022` 6/6, `Dm_SY_Treasurebox` 6/6, `Dm_WaterTemple_0015` 6/6, `Dm_MelodyGet_Water` 6/6, `Dm_Zora_0010` 6/6, `Dm_SY_GetInEvent` 0/0, `Dm_SY_Ocarina` 6/6. *guess* for any role.

Related keys: `SageOfWater_GetWaterSerenade` `0x85114AE5`, `SageOfWater_EscapeFromWaterTemple` `0x668C0F45`, `HaveDefeatedEnemy_Enemy_DungeonBoss_Morpha` `0x4C96EB50`.

Game expression: `SageOfWater_IsCompleted_Exp`.

15 values; Step07_00, Step07_1, Step07_1_Safety, Step07_2 and Step08 have no text.

### Creature of Darkness

`Step_SageOfShadow` `0x7A91DBD5` · message file `ChallengeMsg/Info_SageOfShadow` · complete = `Complete` (`0x4C0A63F4`), confirmed.

Kakariko under attack, Lens of Truth, Nocturne of Shadow, Shadow Temple, Bongo Bongo, Impa as Shadow Sage.

Steps with text (our wording): `GoToDungeon` need the eyes of truth; `GotGlassTruth` hint: Nocturne of Shadow; `GetGlassTruth` Lens obtained; `MeetBoss` inside the temple before the boss.

| Event key | Hash | Role | Late/early (of 6) | Confidence | Evidence |
|---|---|---|---|---|---|
| `HavePlayedEvent.Dm_Awake_Shadow_Get` | `0x213CDEF4` | Impa awakens and hands over the Shadow Medallion | 6/5 | confirmed | one earlier save sits at MeetBoss with every Shadow Temple cutscene and Dm_Awake_Shadow(_Get) false; the other five earlier saves and all late saves read Complete with them true |
| `HavePlayedEvent.Dm_ShadowTemple_BossOut` | `0x3DFBF016` | boss scene; flips in the same saves | 6/5 | likely | same pair of saves |

Other cutscenes named in the entry's own event flow (string-table order, not play order; late/early of 6 saves true): `Dm_ShadowTemple_BossIn` 6/5, `Dm_ShadowTemple_0010` 6/5, `Dm_SY_Treasurebox` 6/6, `Dm_SY_Ocarina` 6/6. *guess* for any role.

Related keys: `HaveDefeatedEnemy_Enemy_DungeonBoss_BongoBongo` `0xA386FB13`.

Game expression: `SageOfShadow_IsCompleted_Exp`.

BattleOnShip, BeforeBossRoom, DefeatBoss and GoToWarpPoint have no text.

- Open: The saves cannot order the boss-out scene, the medallion scene and the write of Complete against each other.

### Missing in the Desert

`Step_SageOfSpirit` `0x19189E9D` · message file `ChallengeMsg/Info_SageOfSpirit` · complete = `Complete` (`0x4C0A63F4`), confirmed.

Gerudo Fortress carpenters, desert crossing, Requiem of Spirit, Spirit Temple (child and adult halves), Twinrova, Nabooru.

Steps with text (our wording): `Step01` master carpenter, four captives; `Step02` captives freed; `Step03` desert gate open; `Step04` across the desert; `Step05` Requiem of Spirit, temple entered; `Step06` Nabooru met as a child; `Step07` Silver Gauntlets, Nabooru kidnapped; `Step08_01` gauntlets used.

| Event key | Hash | Role | Late/early (of 6) | Confidence | Evidence |
|---|---|---|---|---|---|
| `HavePlayedEvent.Dm_Awake_Spirit_Get` | `0xBD121691` | Nabooru awakens and hands over the Spirit Medallion | 6/0 | confirmed | all six earlier saves sit at Step02 with every Dm_SpiritTemple_*, Dm_DesertColossus_* and Dm_Awake_Spirit* false; all six late saves read Complete with them true |

Other cutscenes named in the entry's own event flow (string-table order, not play order; late/early of 6 saves true): `Dm_DesertColossus_0030` 6/0, `Dm_SpiritTemple_BossIn` 6/0, `Dm_SpiritTemple_0030` 6/0, `Dm_SpiritTemple_BossOut` 6/0, `Dm_DesertColossus_0020` 6/0, `Dm_SY_Treasurebox` 6/6, `Dm_SpiritTemple_0010` 6/0, `Dm_SpiritTemple_0020` 6/0, `Dm_Gerudo_0010` 6/6, `Dm_Gerudo_0025` 6/6, `Dm_DesertColossus_0025` 6/0, `Dm_SY_BancChangeArrive_GerudoValley_01` 6/6, `Dm_TimeTemple_0086` 6/0, `Dm_SY_BancChangeGo` 6/6, `Dm_TimeTemple_0087` 6/0. *guess* for any role.

Related keys: `SageOfSpirit_BossIn` `0xFADC6F48`, `SageOfSpirit_DungeonBoss_KotakeKoume_Off` `0xC2A38CD0`, `HaveDefeatedEnemy_Enemy_DungeonBoss_Twinrova` `0x4FE914E3`.

Game expression: `SageOfSpirit_IsCompleted_Exp`.

20 values; Step09, Step09_01 and Step10 have no text of their own.

### Awakening the Five Sages

`Step_AllSage` `0x003694B5` · message file `ChallengeMsg/Info_AllSage` · complete = `Complete` (`0x4C0A63F4`), confirmed.

Entry for awakening all five sages and returning to the Temple of Time; ends with Zelda's reveal. It is not the stones entry.

Steps with text (our wording): `Step01` start: Sheik asks for the five sages; `Step01_00` text variant: Forest sage awakened; `Step01_00_01` text variant: two sages; `Step01_00_02` text variant: three sages; `Step01_00_03` text variant: Shadow sage awakened; `Step01_01` Prelude of Light taught, remaining temples listed; `Step02` all five awakened, go to the Temple of Time.

| Event key | Hash | Role | Late/early (of 6) | Confidence | Evidence |
|---|---|---|---|---|---|
| `HavePlayedEvent.Dm_SageRoom_0010` | `0x9D5BF985` | Zelda's reveal scene at the Temple of Time | 6/0 | confirmed | six earlier saves read Step01_01 with it false; six late saves read Complete with it true |
| `HavePlayedEvent.Dm_TimeTemple_0135` | `0x0ACD9540` | Temple of Time scene of the same sequence | 6/0 | likely | false in earlier saves, true in late saves |
| `HavePlayedEvent.Dm_TimeTemple_0090` | `0xFC835FB0` | same sequence | 6/0 | likely | same |
| `HavePlayedEvent.Dm_TimeTemple_0095` | `0x0C143657` | same sequence | 6/0 | likely | same |
| `HavePlayedEvent.Dm_TimeTemple_0110` | `0x280C4C1A` | same sequence | 6/0 | likely | same |
| `HavePlayedEvent.Dm_TimeTemple_0115` | `0x9A8B7436` | same sequence | 6/0 | likely | same |
| `HavePlayedEvent.Dm_TimeTemple_0125` | `0x5ED43C81` | same sequence | 6/0 | likely | same |
| `HavePlayedEvent.Dm_TimeTemple_0130` | `0x01D0A36B` | same sequence | 6/0 | likely | same |

Other cutscenes named in the entry's own event flow (string-table order, not play order; late/early of 6 saves true): `Dm_TimeTemple_0050` 6/6, `Dm_TimeTemple_0055` 6/6, `Dm_MelodyGet_Shine` 6/6, `Dm_MelodyGet_Spilit` 6/0. *guess* for any role.

Related keys: `AllSage_AwakeSageCount` `0xBF5F1321`, `AllSage_MeetSheikCount` `0xC96DDD27`, `AllSage_MeetSheik_And_Gone` `0xE7836D43`.

The earlier saves already had Forest, Water, Fire (and in five of six Shadow) awakened yet read Step01_01, so Step01_00 to _03 are not a plain sage counter and Complete needs the fifth sage plus the return. AllSage_AwakeSageCount reads 0 in late saves and 1-2 in earlier ones: it counts sages awakened but not yet reported, it does not count up to 5. AllSage_MeetSheikCount is 3 early, 4 late.

- Open: What Step01_00 to Step01_00_03 and Step01_02 mean exactly (never seen in a diff).
- Open: Which value Step02 takes in practice (never observed in our saves).

### Light and Darkness

`Step_Defeat_Ganon` `0x746F47C0` · message file `ChallengeMsg/Info_Defeat_Ganon` · complete = `Complete` (`0x4C0A63F4`), guess.

Ganon's Castle, six barrier areas, Ganondorf, the collapsing castle, Ganon.

Complete is not seen in any save we hold; it is inferred.

Steps with text (our wording): `Step01` Zelda revealed, light arrows; `Step02` Rauru's bridge; `Step03` castle entered, six barriers; `Step04` six barriers cleansed; `Step05` Ganondorf waiting at the top; `Step06` Ganondorf beaten; `Step07` escape from the castle; `Step08` Ganon appears.

| Event key | Hash | Role | Late/early (of 6) | Confidence | Evidence |
|---|---|---|---|---|---|
| `HavePlayedEvent.InsideGanonCastle_Dungeon_BarrierRemove_Light` | `0x21CB4C92` | one of six barrier flags | 6/0 | likely | true only in the late saves (Step04) |
| `HavePlayedEvent.InsideGanonCastle_Dungeon_BarrierRemove_Forest` | `0x4CB4F6CE` | barrier flag | 6/0 | likely | same |
| `HavePlayedEvent.InsideGanonCastle_Dungeon_BarrierRemove_Water` | `0x6D1C0287` | barrier flag | 6/0 | likely | same |
| `HavePlayedEvent.InsideGanonCastle_Dungeon_BarrierRemove_Shadow` | `0x32571ECE` | barrier flag | 6/0 | likely | same |
| `HavePlayedEvent.InsideGanonCastle_Dungeon_BarrierRemove_Fire` | `0x4D80C496` | barrier flag | 6/0 | likely | same |
| `HavePlayedEvent.InsideGanonCastle_Dungeon_BarrierRemove_Spirit` | `0xE54A2050` | barrier flag | 6/0 | likely | same |
| `HavePlayedEvent.Dm_Ending_0000` | `0xCEB8B52E` | ending, expected near Complete | 0/0 | guess | not set in any save we hold |

Other cutscenes named in the entry's own event flow (string-table order, not play order; late/early of 6 saves true): `Dm_InsideGanonCastle_0000` 6/0, `Dm_InsideGanonCastle_0070` 6/0, `Dm_InsideGanonCastle_0020` 6/0, `Dm_InsideGanonCastle_0030` 6/0, `Dm_InsideGanonCastle_0010` 6/0, `Dm_InsideGanonCastle_0050` 6/0, `Dm_InsideGanonCastle_0080` 6/0, `Dm_InsideGanonCastle_0090` 6/0, `Dm_InsideGanonCastle_BossIn` 0/0, `Dm_InsideGanonCastle_BossOut` 0/0, `Dm_FinalBattle_BossIn` 0/0, `Dm_FinalBattle_BossOut` 0/0, `Dm_StaffCredit_0000` 0/0, `Dm_SageRoom_0020` 0/0, `Dm_InsideGanonCastle_0110` 0/0, `Dm_InsideGanonCastle_0003` 6/0, `Dm_FinalBattle_0010` 0/0, `Dm_StaffCredit_0005` 0/0, `Dm_StaffCredit_0007` 0/0, `Dm_InsideGanonCastle_0025` 6/0, `Dm_InsideGanonCastle_0032` 6/0, `Dm_InsideGanonCastle_0015` 6/0, `Dm_InsideGanonCastle_0055` 6/0, `Dm_InsideGanonCastle_0075` 6/0, `Dm_InsideGanonCastle_0085` 6/0, `Dm_FinalBattle_0005` 0/0, `Dm_SageRoom_0025` 0/0, `Dm_SageRoom_0027` 0/0, `Dm_SY_Treasurebox` 6/6, `Dm_InsideGanonCastle_0006` 6/0, `Dm_FinalBattle_0030` 0/0, `Dm_SY_Ocarina` 6/6. *guess* for any role.

Related keys: `HaveDefeatedEnemy_Enemy_DungeonBoss_Ganondorf` `0x0C3743B0`, `HaveDefeatedEnemy_Enemy_DungeonBoss_Ganon` `0xE84B960E`, `Step_EscapeFromCrumblingGanonCastle` `0x4661F050`.

Earlier saves read Ready (before the castle), late saves read Step04. Step05 to Step09 and Complete are unobserved; Step09 has no text.

- Open: Which cutscenes write Step05 to Step09 and Complete (Dm_FinalBattle_*, Dm_Ending_0000); none is set in any save we hold.

### Malon's Friend

`Step_Get_Epona` `0x92431C55` · message file `ChallengeMsg/Info_Get_Epona` · complete = `Complete` (`0x4C0A63F4`), likely.

Malon, Epona's Song, Ingo's ranch, winning Epona.

Steps with text (our wording): `GuideToLonLonRanch` Malon invites Link; `ReadyForGetEponaSong` Epona introduced; `AfterGetEponaSong` Epona's Song learned; `ReadyForGambleRace` ranch changed hands; `AfterTalkMalon` Ingo plans to sell Epona; `AfterWonGambleRace` race won, locked in the arena.

| Event key | Hash | Role | Late/early (of 6) | Confidence | Evidence |
|---|---|---|---|---|---|
| `HavePlayedEvent.Dm_MelodyGet_Epona` | `0xDB8433F7` | Epona's Song scene (own flow SubEvent_GetEponaSong) | 6/6 | likely | flow list; true in every save |
| `HavePlayedEvent.Dm_HrlField_0072` | `0x0FBA19E9` | one of four field cutscenes in the flow; the 0070, 0071 and 0073 variants are unplayed in every save | 6/6 | guess | save counts only |

Other cutscenes named in the entry's own event flow (string-table order, not play order; late/early of 6 saves true): `Dm_LonLon_0020` 6/6, `Dm_LonLon_0030` 6/6, `Dm_LonLon_0040` 6/6, `Dm_HrlField_0070` 0/0, `Dm_HrlField_0073` 0/0, `Dm_HrlField_0071` 0/0. *guess* for any role.

Related keys: `Get_Epona_RidingEpona` `0x71551C24`, `Get_Epona_Ingo_IsTalkAboutLonLonRanch` `0x8811E37D`, `Get_Epona_AfterWonGambleRaceAndBeforeTalonBacked` `0x10F16021`.

Game expression: `Get_Epona_IsCompleted_Exp`.

GambleRacePlaying has no text. Get_Epona_AfterWonGambleRaceAndBeforeTalonBacked is true in earlier saves and false in late ones (transient).

- Open: Which cutscene writes Complete.

### To the Great Fairy

`Step_Meet_GreatFairy` `0x682D1169` · message file `ChallengeMsg/Info_Meet_GreatFairy` · complete = `Complete` (`0x4C0A63F4`), confirmed.

The six Great Fairy fountains; Complete only when the last one is visited.

Steps with text (our wording): `GoToTopOfMountain` Darunia advises visiting; `GoToFountain` climb Death Mountain; `GetFairyBreath` (no text); `GoToHyruleCastle` Din's power received; more fountains remain.

| Event key | Hash | Role | Late/early (of 6) | Confidence | Evidence |
|---|---|---|---|---|---|
| `HavePlayedEvent.Dm_FairyFountain_Courage` | `0x1330A253` | one of the last two fountain scenes | 6/0 | likely | six earlier saves hold four fountains (Din, Power, Wisdom, Frore), step GoToHyruleCastle, RemainNumber 2; six late saves hold all six, Complete, RemainNumber 0 |
| `HavePlayedEvent.Dm_FairyFountain_Nayru` | `0x75B6F007` | one of the last two fountain scenes | 6/0 | likely | same |

Related keys: `Meet_GreatFairy_RemainNumber` `0x53C5F0EA`, `Meet_GreatFairy_CompleteMessage` `0x2FE03182`, `GreatFairy_MeetFirst` `0x508B472D`.

A change log shows the step moving GoToFountain, GetFairyBreath, GoToHyruleCastle at the first fountain (confirmed). Complete matches RemainNumber reaching 0, not the first fairy. Meet_GreatFairy_CompleteMessage is true in late saves only.

### A Song of the Royal Family

`Step_SubEvent_GetMelodySun` `0x44063C4E` · message file `ChallengeMsg/Info_SubEvent_GetMelodySun` · complete = `Complete` (`0x4C0A63F4`), likely.

Playing Zelda's Lullaby at the royal tomb to learn Sun's Song.

Steps with text (our wording): `GetMelodySun` tomb opened.

| Event key | Hash | Role | Late/early (of 6) | Confidence | Evidence |
|---|---|---|---|---|---|
| `HavePlayedEvent.Dm_MelodyGet_Sun` | `0x35925FB8` | Sun's Song learned | 6/6 | likely | true in every save; flow MelodyGet_Sun_SubEvent covers the tomb scene |
| `HavePlayedEvent.Dm_MelodyGet_Sun_03` | `0xA9413095` | related scene | 6/6 | guess | save counts only |

Related keys: `IsGet.Item_Melody_SunSong` `0x165DD1AD`.

Complete in every save we hold, so no transition was seen.

- Open: Whether Complete is written at tomb opening or when the song is learned.

### Stir the Scarecrow's Soul!

`Step_SubEvent_GetScarecrow` `0x9472302B` · message file `ChallengeMsg/Info_SubEvent_GetScarecrow` · complete = `Complete` (`0x4C0A63F4`), likely.

Teaching Bonooru a song as a child and meeting Pierre as an adult.

Steps with text (our wording): `MeetPierre` child meets Pierre; `MeetBonooru` meets Bonooru; `IntoThePast` adult, song forgotten; `PlayScarecrowSong` song played; `IntoTheFuture` adult again, song forgotten.

No completing cutscene could be told apart from the others in our saves.

Related keys: `IsGet.Item_Melody_ScarecrowSong` `0x5E86FB4D`, `SubEvent_GetScarecrow_Pierre_Appear` `0x05EE2222`.

Game expression: `SubEvent_GetScarecrow_IsCompleted_Exp`.

SubEvent_GetScarecrow_Pierre_Appear is false in every save, including those with Step Complete, so it is not a completion flag. Complete in every save we hold.

- Open: Which action writes Complete (the adult replay in front of Bonooru is the text's end state).

### Broken Windmill, Dry Well

`Step_SubEvent_GetStormSong` `0x7A5B9537` · message file `ChallengeMsg/Info_SubEvent_GetStormSong` · complete = `Complete` (`0x4C0A63F4`), likely.

Windmill man teaches Song of Storms; child visit shows the cause; Bottom of the Well.

Steps with text (our wording): `ReadyForGetStormSong` adult talks to the music man; `step02` song learned; `step03` child visit.

| Event key | Hash | Role | Late/early (of 6) | Confidence | Evidence |
|---|---|---|---|---|---|
| `HavePlayedEvent.Dm_MelodyGet_Storm` | `0x9E1EFBA1` | Song of Storms learned | 6/6 | likely | true in every save |

Other cutscenes named in the entry's own event flow (string-table order, not play order; late/early of 6 saves true): `Dm_SY_Ocarina` 6/6. *guess* for any role.

Related keys: `IsGet.Item_Melody_StormSong` `0x2B39DD4F`.

The enum also has BeforeBossRoom, step04 and step05 with no text. Complete in every save we hold.

- Open: Meaning of BeforeBossRoom, step04, step05; the Complete text also covers the Lens of Truth, so it may wait on the Bottom of the Well.

### From a Pocket Egg Comes...

`Step_SubEvent_GetSwordBigGoron` `0x26A2E01C` · message file `ChallengeMsg/Info_SubEvent_GetSwordBigGoron` · complete = `Complete` (`0x4C0A63F4`), confirmed.

Trading sequence from the pocket egg to the Biggoron Sword.

Steps with text (our wording): `StartSubEvent` pocket egg received; `Step01_01` cucco hatched, Talon woken; `Step02` Talon runs home; `Step03` Cojiro received; `Step04` mushroom request; `Step05` poultice; `Step06` poacher saw; `Step07` broken Goron sword; `Step08` prescription; `Step09` eyeball frog; `Step10` eye drops; `Step11` Biggoron receipt.

No completing cutscene could be told apart from the others in our saves.

Related keys: `IsGet.Weapon_Sword_Biggoron` `0x33466812`, `GetSwordBigGoron_ElapsedTime` `0x5F25CAFB`.

Game expression: `SubEvent_GetSwordBigGoron_IsCompleted_Exp`.

27 values. Earlier saves read Step02, Ready, Step03, Step03, EggHatched, EggHatched; late saves read Complete. GetSwordBigGoron_ElapsedTime is 0 early and 111175 late (the spoilage timer).

### Happy Mask Shopkeeper

`Step_SubEvent_MaskSalesman` `0xEA010310` · message file `ChallengeMsg/Info_SubEvent_MaskSalesman` · complete = `Complete` (`0x4C0A63F4`), likely.

Happy Mask Shop: borrow and sell Keaton, Skull, Spooky and Bunny Hood in order, then Mask of Truth.

Steps with text (our wording): `Step01` Keaton Mask to sell; `Step02` Keaton sold; `Step03` Skull Mask borrowed; `Step04` Skull sold; `Step05` Spooky borrowed; `Step06` Spooky sold; `Step07` Bunny Hood borrowed; `Step08` Bunny Hood sold.

No completing cutscene could be told apart from the others in our saves.

Other cutscenes named in the entry's own event flow (string-table order, not play order; late/early of 6 saves true): `Dm_Kakariko_0060` 0/0. *guess* for any role.

Related keys: `IsAfterSell_Mask_Bunny` `0x7D3ACD77`, `IsGet.Armor_Child_Mask_Truth` `0xF7D5BD9C`, `HavePlayedGetEvent.Armor_Child_Mask_Truth` `0x7B320777`.

Game expression: `SubEvent_MaskSalesman_IsCompleted_Exp`.

The Hint steps are the states before the matching sale. Complete in every save we hold; Mask of Truth is owned in all of them.

## Step keys that are not Threads of Time entries

The enum list has 24 more `Step_*` keys with no log entry (no message file). Hashes and values are in [enums.md](enums.md); values seen in our twelve saves:

| Key | Hash | Values | Seen |
|---|---|---|---|
| `Step_EscapeFromCrumblingGanonCastle` | `0x4661F050` | 17 | Ready |
| `Step_GatheringTokenGold` | `0x8C5E9F84` | 5 | CollectToken, Complete |
| `Step_MiniGame_BombchuBowling` | `0x7A6D0096` | 6 | Ready |
| `Step_MiniGame_DampeRace` | `0xE73DAF62` | 10 | Ready |
| `Step_MiniGame_DiggingHole` | `0x37A4567E` | 5 | Wait |
| `Step_MiniGame_Diving` | `0xA4ED3902` | 6 | Ready |
| `Step_MiniGame_Fishing` | `0xF6E99816` | 4 | Ready |
| `Step_MiniGame_FrogTenors` | `0x916E55C8` | 4 | Ready |
| `Step_MiniGame_GambleRace` | `0x4969F026` | 5 | Ready |
| `Step_MiniGame_HitTarget` | `0xA3404532` | 6 | Ready |
| `Step_MiniGame_HorseRace` | `0xD601EE20` | 4 | Ready |
| `Step_MiniGame_SequentialChoiceTreasure` | `0x1193A73E` | 4 | Ready |
| `Step_Minigame_CatchCucco` | `0x147138E3` | 5 | Ready |
| `Step_Minigame_FindOutCucco` | `0x3E7D10C0` | 7 | Ready |
| `Step_Minigame_HorsebackArchery` | `0x55BFDDFA` | 5 | Ready |
| `Step_Minigame_SkullKidSession` | `0x474F4CA5` | 4 | Ready |
| `Step_SageOfLight` | `0x606C3207` | 3 | Complete |
| `Step_SubEvent_AllBossBattle` | `0xBE19D91A` | 6 | Ready |
| `Step_SubEvent_FindRichard` | `0x93E84EE3` | 4 | Complete |
| `Step_SubEvent_GetFireArrow` | `0x110F26E4` | 6 | Complete |
| `Step_SubEvent_GetGlassTruth` | `0x4DD52013` | 7 | Step07 |
| `Step_SubEvent_GetIceArrow` | `0xF7176A52` | 5 | Complete, Ready |
| `Step_SubEvent_GhostShop` | `0x6E9B2539` | 4 | Complete |
| `Step_SubEvent_RunningRace` | `0xF6EB33A1` | 4 | Ready |

`Step_SageOfLight` is `Complete` in every save, including the earlier ones; it has no log entry, so it is not part of the log. *likely*.

## Open questions

- How many lines the pause-menu list shows and in what order: the message archive holds 20 entry files, public guides list 13 headings; grouping and order are not in the data tables we can read.
- Whether the Quest Challenger medal (thresholds 5/10/15/complete) counts these entries; 20 entries would fit 'complete' = 20. Unverified.
- Event flows list their cutscenes in string-table order, not execution order; only the entries marked confirmed separate the completing cutscene from the rest.
- Step values with no log text (see hasText in the data) have no known on-screen meaning; they may be silent hand-off states.

## Sources

- Value tables: [enums.md](enums.md) (from the game's data list).
- Entry titles, step labels, which steps have text: the game's message archive (read-only, English). No text is reproduced here.
- Which cutscenes belong to which entry: the entry's own event-flow file (cutscene names it references), compared with 12 saves (6 late, 6 earlier).
- Change logs: earlier live recordings of the Gohma and Dodongo fights, the Impa/Zora quest start and the first Great Fairy visit.
