# Enum values

Allowed values for every Enum and EnumArray key in the game data (version 1.1.1). A value is stored as the murmur3 hash of its name (see [save-format.md](save-format.md)), so a save record for an Enum key is only valid if its value is one of the hashes below. Machine-readable: [data/enums.json](../data/enums.json) (`enums[].values` is `[name, hash]` pairs).

- **130 Enum keys + 14 EnumArray keys**, 75 distinct value sets; 66 keys have a known name, 78 are known only by hash.
- **Value lists: confirmed.** They come from the game data list itself, and the hash of every value name was recomputed and matches. Every Enum value found in the reference saves is in its key's table (109 enum keys seen, 0 outliers).
- The per-key *meaning* has its own confidence (table column). Unnamed keys are `guess` unless noted.
- Save file column: `progress` = progress.sav of a slot, `option` = option.sav, `-` = runtime only, never saved.

## Where the headline concepts live (mostly not enums)

| Concept | Stored as | Allowed values | Confidence | Evidence |
|---|---|---|---|---|
| Age (child/adult) | Bool `Sequence_IsChildhood` | true = child | likely | key name; boolean in the game data list, not an enum |
| Equipped sword / shield | String64 `PlayerStatus.EquipWeapon` / `EquipShield` (plus `AnotherEra*` copies) | item-id text, see [text vocabularies](#text-vocabularies-not-hashes) | confirmed | values seen in saves are item ids as plain text |
| Current mask / head gear | no enum found; `PlayerStatus.IsActiveHeadArmor` is a Bool, masks are pouch entries `Armor_Child_Mask_*` | pouch ids | guess | the only head-gear key in the data list is a boolean (see open questions) |
| Shortcut category | Enum `UI_CurrentShortCutCategory` | AssignableItem, HeadArmor, Boot | likely | name and values agree |
| Equipment slot contents | Enums holding the 55-value assignable item list | see Bottles and item slots | guess | saves hold items such as Longshot or Boomerang |
| Ocarina songs | no enum: one Bool per song, `IsGet.Item_Melody_*` (see [keys](keys/index.md)) and `HavePlayedEvent.Dm_MelodyGet_*` | - | likely | no song-valued key exists among the Enum/EnumArray keys |
| Zelda Notes UI state | Enum `OptionData.ZeldaNoteState` (NotSet, Use, NotUse); Bool `UI_IsNeedOptionZeldaNotesButton` | see Options | likely | option file holds NotSet |
| Scene / stage name | String64 `Sequence_CurrentBanc` (+ `ReservedNextBanc`) | stage-name text, see [area-names.md](area-names.md) and [areas.md](areas.md) | confirmed | text values in saves and live memory |
| Last location caption | String64 `CaptionData.LocationName` | stage-name text | likely | caption.sav string |

## Bottles and item slots

| Key | Hash | Type | Default | Save | Values | Confidence | Meaning |
|---|---|---|---|---|---|---|---|
| PlayerStatus.AssignableItem.BottleInfo.BottleA.BottleItem | 0x7D48DF76 | Enum | Empty | progress | 13 (S1) | confirmed | Content of bottle slot A. |
| PlayerStatus.AssignableItem.BottleInfo.BottleB.BottleItem | 0x1EDD164A | Enum | Empty | progress | 13 (S1) | confirmed | Content of bottle slot B. |
| PlayerStatus.AssignableItem.BottleInfo.BottleC.BottleItem | 0xB80C70A8 | Enum | Empty | progress | 13 (S1) | confirmed | Content of bottle slot C. |
| PlayerStatus.AssignableItem.BottleInfo.BottleD.BottleItem | 0xE4C1B1FC | Enum | Empty | progress | 13 (S1) | confirmed | Content of bottle slot D. |
| PlayerStatus.AssignableItem.BottleInfo.BottleE.BottleItem | 0x365E1953 | Enum | Empty | progress | 13 (S1) | confirmed | Content of bottle slot E. |
| Shop_SelectBottleAssignableItem | 0x301F7BB5 | Enum | BottleA | - | 55 (S2) | likely | Assignable item chosen in a shop flow. |
| Shop_SelectBottleContentItem | 0x3F776FD3 | Enum | Empty | - | 13 (S1) | likely | Bottle content chosen in a shop (bottle fill). |
| (unnamed) | 0x6BEE602D | Enum | Empty | progress | 55 (S2) | guess | Item id held in an assignable-item slot (button or shortcut slot). |
| (unnamed) | 0x76F85E6D | Enum | Empty | - | 55 (S2) | guess | Item id held in an assignable-item slot (button or shortcut slot). |
| (unnamed) | 0xA0029837 | Enum | Empty | progress | 55 (S2) | guess | Item id held in an assignable-item slot (button or shortcut slot). |
| (unnamed) | 0xB783CE4C | EnumArray[10] | Empty | progress | 55 (S2) | guess | Item id held in an assignable-item slot (button or shortcut slot). |
| (unnamed) | 0xBC32CE24 | Enum | Empty | progress | 55 (S2) | guess | Item id held in an assignable-item slot (button or shortcut slot). |

**Value set S1** (13 values; used by 6 key(s) here)

| Value | murmur3 |
|---|---|
| Empty | 0xBE69DE49 |
| RedPotion | 0xEABA6067 |
| GreenPotion | 0x049D37C1 |
| BluePotion | 0xF383D6E5 |
| BlueFire | 0x1C293517 |
| Fish | 0x1E834EF8 |
| Letter | 0x0F24E808 |
| BigPoe | 0xCDC21471 |
| Poe | 0x02084F9E |
| Bug | 0x74D62ECB |
| Fairy | 0x6F49E357 |
| MaxMilk | 0x73356827 |
| HalfMilk | 0xEEF6E4B0 |

**Value set S2** (55 values; used by 6 key(s) here)

`Empty`, `DekuStick`, `DekuNut`, `Bomb`, `Boomerang`, `SlingShot`, `Hookshot`, `Longshot`, `Hammer`, `GlassTruth`, `Bombchu`, `DinFire`, `FaroreWind`, `NayruLove`, `MagicBean`, `BottleA`, `BottleB`, `BottleC`, `BottleD`, `FishingRod`, `Lure`, `KeatonMask`, `SkullMask`, `SpookyMask`, `BunnyMask`, `TruthMask`, `GoronMask`, `ZoraMask`, `GerudoMask`, `HeavyBoot`, `HoverBoot`, `Bow`, `WeirdEgg`, `AlarmCucco`, `ZeldaLetter`, `PocketEgg`, `PocketCucco`, `CojiroCucco`, `OddMushroom`, `OddPowder`, `PoacherSaw`, `BrokenSword`, `Prescription`, `EyeballFrog`, `EyeDrop`, `ClaimCheck`, `SheikahWarp`, `FireArrow`, `IceArrow`, `LightArrow`, `ScrubBusinessSeed`, `BottleE`, `Amiibo`, `SinkLure`, `NormalLure`. Hashes: see the JSON.

## Quest, event and minigame steps

| Key | Hash | Type | Default | Save | Values | Confidence | Meaning |
|---|---|---|---|---|---|---|---|
| Minigame_DampeRace_TreasureBoxState | 0xA3C2E41D | Enum | None | progress | 9 (S3) | likely | State of the Dampe race treasure chest (which prize appears or was opened). |
| Step_AllSage | 0x003694B5 | Enum | NotReady | progress | 11 (S4) | likely | Progress state of AllSage (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_Defeat_Ganon | 0x746F47C0 | Enum | NotReady | progress | 12 (S5) | likely | Progress state of Defeat / Ganon (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_DoorOfTime | 0x378913CA | Enum | NotReady | progress | 12 (S6) | likely | Progress state of DoorOfTime (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_EscapeFromCrumblingGanonCastle | 0x4661F050 | Enum | NotReady | progress | 17 (S7) | likely | Progress state of EscapeFromCrumblingGanonCastle (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_GatheringTokenGold | 0x8C5E9F84 | Enum | NotReady | progress | 5 (S8) | likely | Progress state of GatheringTokenGold (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_Get_Epona | 0x92431C55 | Enum | NotReady | progress | 11 (S9) | likely | Progress state of Get / Epona (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_Get_StoneOfFire | 0x1002B466 | Enum | NotReady | progress | 21 (S10) | likely | Progress state of Get / StoneOfFire (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_Get_StoneOfForest | 0x7D776B61 | Enum | NotReady | progress | 8 (S11) | likely | Progress state of Get / StoneOfForest (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_Get_StoneOfWater | 0x5BCA02A6 | Enum | NotReady | progress | 20 (S12) | likely | Progress state of Get / StoneOfWater (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_Goto_HyruleCastle | 0xDB89C1A9 | Enum | NotReady | progress | 10 (S13) | likely | Progress state of Goto / HyruleCastle (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_Meet_DekuTree | 0x3372689B | Enum | NotReady | progress | 6 (S14) | likely | Progress state of Meet / DekuTree (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_Meet_GreatFairy | 0x682D1169 | Enum | NotReady | progress | 7 (S15) | likely | Progress state of Meet / GreatFairy (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_MiniGame_BombchuBowling | 0x7A6D0096 | Enum | NotReady | progress | 6 (S16) | likely | Progress state of MiniGame / BombchuBowling (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_MiniGame_DampeRace | 0xE73DAF62 | Enum | NotReady | progress | 10 (S17) | likely | Progress state of MiniGame / DampeRace (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_MiniGame_DiggingHole | 0x37A4567E | Enum | NotReady | progress | 5 (S18) | likely | Progress state of MiniGame / DiggingHole (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_MiniGame_Diving | 0xA4ED3902 | Enum | NotReady | progress | 6 (S14) | likely | Progress state of MiniGame / Diving (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_MiniGame_Fishing | 0xF6E99816 | Enum | NotReady | progress | 4 (S19) | likely | Progress state of MiniGame / Fishing (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_MiniGame_FrogTenors | 0x916E55C8 | Enum | NotReady | progress | 4 (S20) | likely | Progress state of MiniGame / FrogTenors (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_MiniGame_GambleRace | 0x4969F026 | Enum | NotReady | progress | 5 (S21) | likely | Progress state of MiniGame / GambleRace (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_MiniGame_HitTarget | 0xA3404532 | Enum | NotReady | progress | 6 (S16) | likely | Progress state of MiniGame / HitTarget (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_MiniGame_HorseRace | 0xD601EE20 | Enum | NotReady | progress | 4 (S20) | likely | Progress state of MiniGame / HorseRace (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_MiniGame_SequentialChoiceTreasure | 0x1193A73E | Enum | NotReady | progress | 4 (S20) | likely | Progress state of MiniGame / SequentialChoiceTreasure (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_Minigame_CatchCucco | 0x147138E3 | Enum | NotReady | progress | 5 (S22) | likely | Progress state of Minigame / CatchCucco (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_Minigame_FindOutCucco | 0x3E7D10C0 | Enum | NotReady | progress | 7 (S23) | likely | Progress state of Minigame / FindOutCucco (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_Minigame_HorsebackArchery | 0x55BFDDFA | Enum | NotReady | progress | 5 (S24) | likely | Progress state of Minigame / HorsebackArchery (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_Minigame_SkullKidSession | 0x474F4CA5 | Enum | NotReady | progress | 4 (S20) | likely | Progress state of Minigame / SkullKidSession (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_SageOfFire | 0xEEA87AEC | Enum | NotReady | progress | 14 (S25) | likely | Progress state of SageOfFire (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_SageOfForest | 0xA9632CCA | Enum | NotReady | progress | 16 (S26) | likely | Progress state of SageOfForest (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_SageOfLight | 0x606C3207 | Enum | NotReady | progress | 3 (S27) | likely | Progress state of SageOfLight (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_SageOfShadow | 0x7A91DBD5 | Enum | NotReady | progress | 11 (S28) | likely | Progress state of SageOfShadow (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_SageOfSpirit | 0x19189E9D | Enum | NotReady | progress | 20 (S29) | likely | Progress state of SageOfSpirit (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_SageOfWater | 0x560A64AF | Enum | NotReady | progress | 15 (S30) | likely | Progress state of SageOfWater (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_SubEvent_AllBossBattle | 0xBE19D91A | Enum | NotReady | progress | 6 (S16) | likely | Progress state of SubEvent / AllBossBattle (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_SubEvent_FindRichard | 0x93E84EE3 | Enum | NotReady | progress | 4 (S19) | likely | Progress state of SubEvent / FindRichard (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_SubEvent_GetFireArrow | 0x110F26E4 | Enum | NotReady | progress | 6 (S14) | likely | Progress state of SubEvent / GetFireArrow (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_SubEvent_GetGlassTruth | 0x4DD52013 | Enum | NotReady | progress | 7 (S31) | likely | Progress state of SubEvent / GetGlassTruth (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_SubEvent_GetIceArrow | 0xF7176A52 | Enum | NotReady | progress | 5 (S32) | likely | Progress state of SubEvent / GetIceArrow (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_SubEvent_GetMelodySun | 0x44063C4E | Enum | NotReady | progress | 4 (S33) | likely | Progress state of SubEvent / GetMelodySun (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_SubEvent_GetScarecrow | 0x9472302B | Enum | NotReady | progress | 8 (S34) | likely | Progress state of SubEvent / GetScarecrow (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_SubEvent_GetStormSong | 0x7A5B9537 | Enum | NotReady | progress | 9 (S35) | likely | Progress state of SubEvent / GetStormSong (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_SubEvent_GetSwordBigGoron | 0x26A2E01C | Enum | NotReady | progress | 27 (S36) | likely | Progress state of SubEvent / GetSwordBigGoron (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_SubEvent_GhostShop | 0x6E9B2539 | Enum | NotReady | progress | 4 (S20) | likely | Progress state of SubEvent / GhostShop (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_SubEvent_MaskSalesman | 0xEA010310 | Enum | NotReady | progress | 19 (S37) | likely | Progress state of SubEvent / MaskSalesman (NotReady, Ready, its own steps, then Complete or Finish). |
| Step_SubEvent_RunningRace | 0xF6EB33A1 | Enum | NotReady | progress | 4 (S20) | likely | Progress state of SubEvent / RunningRace (NotReady, Ready, its own steps, then Complete or Finish). |
| (unnamed) | 0x78A93B78 | Enum | NotReady | progress | 4 (S20) | guess | Unnamed step tracker (NotReady, Ready, then its own steps). |

**Value set S3** (9 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| None | 0xB6EEDE09 |
| AppearHookShot | 0x2EF3BDBB |
| OpenedHookShot | 0x290632A8 |
| AppearHeartPiece | 0xBAEC847E |
| OpenedHeartPiece | 0x2AFE8E8A |
| AppearRupee | 0xD0D608A9 |
| OpenedRupee | 0x070B2E51 |
| AppearRupeeLow | 0xB4644630 |
| OpenedRupeeLow | 0x8CDA7DC6 |

**Value set S4** (11 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| Step01 | 0xEB62ADD9 |
| Step01_00 | 0x0D56921E |
| Step01_00_01 | 0xAF77288B |
| Step01_00_02 | 0x5448F7A0 |
| Step01_00_03 | 0x2BDE024D |
| Step01_01 | 0x93E1D7D7 |
| Step01_02 | 0x55CA3A61 |
| Step02 | 0x0E5AFAD8 |
| Complete | 0x4C0A63F4 |

**Value set S5** (12 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| Step01 | 0xEB62ADD9 |
| Step02 | 0x0E5AFAD8 |
| Step03 | 0x6F917DFE |
| Step04 | 0x27F660FE |
| Step05 | 0x5CDE171F |
| Step06 | 0x21D6FA38 |
| Step07 | 0xEE867C27 |
| Step08 | 0xA594ED54 |
| Step09 | 0x5DAECA58 |
| Complete | 0x4C0A63F4 |

**Value set S6** (12 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| Step01 | 0xEB62ADD9 |
| Step02 | 0x0E5AFAD8 |
| Step2_1 | 0xD984A45E |
| Srep2_1_1 | 0x38170256 |
| Step2_2 | 0xB5294BDD |
| Step03 | 0x6F917DFE |
| Step04 | 0x27F660FE |
| Step05 | 0x5CDE171F |
| Step06 | 0x21D6FA38 |
| Complete | 0x4C0A63F4 |

**Value set S7** (17 values; used by 1 key(s) here)

`NotReady`, `Ready`, `Reset`, `Step01`, `Step02`, `Step03`, `Step04`, `Step05`, `Step06`, `Step07`, `Step08`, `Step09`, `Step10`, `Step11`, `Step12`, `Step13`, `Complete`. Hashes: see the JSON.

**Value set S8** (5 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| CollectToken | 0x8D743BDC |
| Finish | 0x2EEB8537 |
| Complete | 0x4C0A63F4 |

**Value set S9** (11 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| GuideToLonLonRanch | 0x43B92C8F |
| GuideToLonLonRanchAdult | 0xD512C4E6 |
| ReadyForGetEponaSong | 0x87C38B24 |
| AfterGetEponaSong | 0xCFBD3BF2 |
| ReadyForGambleRace | 0x4A78580E |
| AfterTalkMalon | 0x9C643D4A |
| GambleRacePlaying | 0x085D18F0 |
| AfterWonGambleRace | 0xDAC3768F |
| Complete | 0x4C0A63F4 |

**Value set S10** (21 values; used by 1 key(s) here)

`NotReady`, `Ready`, `KakarikoVillageNpc`, `KakarikoVillageLetter`, `DeathMtTrailIn`, `DeathMtTrailNpc`, `GoronCityIn`, `GoronCityDarniaroomNpcTalk01`, `GoronCityDarniaroomOpen`, `GoronCityDarniaTalk`, `DarniaRoomKokiriTalk`, `KokiriForestNPCTalk`, `KokiriForestFire`, `KokiriForestIn`, `SariaMelodyGet`, `SariaMelodyPlay`, `DodongoCavernOpne`, `DungeonStart`, `BossBattle`, `EscapeDungeon`, `Complete`. Hashes: see the JSON.

**Value set S11** (8 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| GoInside | 0xD6266E42 |
| MeetBoss | 0xEBE0B5B7 |
| GoToBossRoom | 0xB5DF43CB |
| DefeatBoss | 0x576277FA |
| GoToWarpPoint | 0xD52B1014 |
| Complete | 0x4C0A63F4 |

**Value set S12** (20 values; used by 1 key(s) here)

`NotReady`, `Ready`, `Step01`, `Step02`, `Step03`, `Step03_Impa`, `Step04`, `Step05`, `Step05_01`, `Step06`, `Step07`, `Step08`, `Step09`, `Step10`, `Step11`, `Step12`, `Step13`, `Step13_01`, `Step14`, `Complete`. Hashes: see the JSON.

**Value set S13** (10 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| Step01 | 0xEB62ADD9 |
| Step02 | 0x0E5AFAD8 |
| Step02_01 | 0x608637DF |
| Step03 | 0x6F917DFE |
| Step03_01 | 0x14376953 |
| Step03_02 | 0xD932A31C |
| Step04 | 0x27F660FE |
| Complete | 0x4C0A63F4 |

**Value set S14** (6 values; used by 3 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| Step01 | 0xEB62ADD9 |
| Step02 | 0x0E5AFAD8 |
| Step03 | 0x6F917DFE |
| Complete | 0x4C0A63F4 |

**Value set S15** (7 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| GoToTopOfMountain | 0xC09327B7 |
| GoToFountain | 0xFC199032 |
| GetFairyBreath | 0x4B5DAA62 |
| GoToHyruleCastle | 0x880256BB |
| Complete | 0x4C0A63F4 |

**Value set S16** (6 values; used by 3 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| Retry | 0x8EEFD14C |
| Playing | 0xFFA8DA63 |
| Finish | 0x2EEB8537 |
| Complete | 0x4C0A63F4 |

**Value set S17** (10 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| Playing | 0xFFA8DA63 |
| PlayingSecond | 0x5B8A58E3 |
| Finish | 0x2EEB8537 |
| FinishAfterTalk | 0xB460DD75 |
| Dropout | 0x95C3FE14 |
| Courseout | 0xA0C02165 |
| RetryCheck | 0x37187EEE |
| Complete | 0x4C0A63F4 |

**Value set S18** (5 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| Wait | 0xC083A621 |
| PlayDiggingHole | 0x55DD5CEB |
| Complete | 0x4C0A63F4 |

**Value set S19** (4 values; used by 2 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| Step01 | 0xEB62ADD9 |
| Complete | 0x4C0A63F4 |

**Value set S20** (4 values; used by 7 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| Playing | 0xFFA8DA63 |
| Complete | 0x4C0A63F4 |

**Value set S21** (5 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| HorseRidingPlaying | 0x23D91BE0 |
| GambleRacePlaying | 0x085D18F0 |
| Complete | 0x4C0A63F4 |

**Value set S22** (5 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| Captured | 0x7AAA4A73 |
| WaitingReset | 0xCA6840E7 |
| Complete | 0x4C0A63F4 |

**Value set S23** (7 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| Retry | 0x8EEFD14C |
| Playing | 0xFFA8DA63 |
| GetReady | 0x8F722A88 |
| Finish | 0x2EEB8537 |
| Complete | 0x4C0A63F4 |

**Value set S24** (5 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| Playing | 0xFFA8DA63 |
| Finish | 0x2EEB8537 |
| Complete | 0x4C0A63F4 |

**Value set S25** (14 values; used by 1 key(s) here)

`NotReady`, `Ready`, `StopDaruniaJr`, `TalkDaruniaJr`, `MoveStatue`, `EnterCrater`, `MeetSheik`, `EnterTemple`, `MeetDarunia`, `GetBossKey`, `MeetBoss`, `DefeatBoss`, `GoToWarpPoint`, `Complete`. Hashes: see the JSON.

**Value set S26** (16 values; used by 1 key(s) here)

`NotReady`, `Ready`, `Step01`, `Step02`, `Step03`, `Step04`, `Step05`, `Step06`, `Step06_1_0`, `Step06_1_1`, `Step06_1_2`, `Step06_2`, `Step07`, `Step08`, `Step09`, `Complete`. Hashes: see the JSON.

**Value set S27** (3 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| Complete | 0x4C0A63F4 |

**Value set S28** (11 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| GoToDungeon | 0xF3B75B4A |
| GotGlassTruth | 0x6A0E9E21 |
| GetGlassTruth | 0xC83991EC |
| MeetBoss | 0xEBE0B5B7 |
| BattleOnShip | 0xE5463507 |
| BeforeBossRoom | 0x50D665B4 |
| DefeatBoss | 0x576277FA |
| GoToWarpPoint | 0xD52B1014 |
| Complete | 0x4C0A63F4 |

**Value set S29** (20 values; used by 1 key(s) here)

`NotReady`, `Ready`, `Step01`, `Step02`, `Step03`, `Step04`, `Step05`, `Step05_01`, `Step05_02`, `Step05_03`, `Step06`, `Step07`, `Step07_pre00`, `Step07_00`, `Step08`, `Step08_01`, `Step09`, `Step09_01`, `Step10`, `Complete`. Hashes: see the JSON.

**Value set S30** (15 values; used by 1 key(s) here)

`NotReady`, `Ready`, `Step00`, `Step01`, `Step03`, `Step04`, `Step05`, `Step06`, `Step07`, `Step07_00`, `Step07_1`, `Step07_1_Safety`, `Step07_2`, `Step08`, `Complete`. Hashes: see the JSON.

**Value set S31** (7 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| Step01 | 0xEB62ADD9 |
| Step05 | 0x5CDE171F |
| Step06 | 0x21D6FA38 |
| Step07 | 0xEE867C27 |
| Complete | 0x4C0A63F4 |

**Value set S32** (5 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| Step00 | 0x98635BAD |
| Step01 | 0xEB62ADD9 |
| Complete | 0x4C0A63F4 |

**Value set S33** (4 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| GetMelodySun | 0x39B8B0E3 |
| Complete | 0x4C0A63F4 |

**Value set S34** (8 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| MeetPierre | 0x1D5FFDB0 |
| MeetBonooru | 0x093D3446 |
| IntoThePast | 0x481353DF |
| PlayScarecrowSong | 0x85BD4D84 |
| IntoTheFuture | 0x48B1D388 |
| Complete | 0x4C0A63F4 |

**Value set S35** (9 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| NotReady | 0x57B849F0 |
| Ready | 0x17BFAA46 |
| ReadyForGetStormSong | 0x775F2CBA |
| step02 | 0x102F4382 |
| step03 | 0xC41E738F |
| BeforeBossRoom | 0x50D665B4 |
| step04 | 0x9BDDD011 |
| step05 | 0x5373E724 |
| Complete | 0x4C0A63F4 |

**Value set S36** (27 values; used by 1 key(s) here)

`NotReady`, `Ready`, `StartSubEvent`, `WaitEggHatch`, `EggHatched`, `Step01`, `Step01_01`, `Step02`, `Step03`, `Step03_01`, `Step03_02`, `Step03_03`, `Step04`, `Step05`, `Step05_01`, `Step06`, `Step06_01`, `Step06_02`, `Step06_03`, `Step07`, `Step08`, `Step08_01`, `Step09`, `Step09_01`, `Step10`, `Step11`, `Complete`. Hashes: see the JSON.

**Value set S37** (19 values; used by 1 key(s) here)

`NotReady`, `Ready`, `UntilRentMaskOfKeaton`, `Step01_Hint`, `Step01`, `Step02`, `UntilRentMaskOfSkull`, `Step03_Hint`, `Step03`, `Step04`, `UntilRentMaskOfSpooky`, `Step05_Hint`, `Step05`, `Step06`, `UntilRentMaskOfBunny`, `Step07_Hint`, `Step07`, `Step08`, `Complete`. Hashes: see the JSON.

## Options

| Key | Hash | Type | Default | Save | Values | Confidence | Meaning |
|---|---|---|---|---|---|---|---|
| OptionData.DisplayMode | 0x4E767F10 | Enum | Normal | option | 3 (S38) | likely | Display mode: Normal, Pro, ProMaster. |
| OptionData.ZeldaNoteState | 0x45158091 | Enum | NotSet | option | 3 (S39) | likely | Whether the Zelda Notes screen is used (NotSet until the player chooses). |
| (unnamed) | 0x128D0120 | Enum | Normal | option | 5 (S40) | guess | Five-step speed option (VerySlow..VeryFast), default Normal. |
| (unnamed) | 0x4219063F | Enum | Hold | option | 2 (S41) | guess | Hold or toggle behaviour of an input option (probably targeting). |
| (unnamed) | 0x769D96A5 | Enum | Normal | option | 3 (S42) | guess | Three-step strength option (None, Weak, Normal); likely vibration. |
| (unnamed) | 0xA2DCDC9D | Enum | Japanese | option | 9 (S43) | likely | Text language (9 languages). |
| (unnamed) | 0xDA87A986 | Enum | Disable | option | 3 (S44) | guess | Ocarina input choice (off, instrument, voice). |
| (unnamed) | 0xE2BA0C02 | Enum | Game | option | 2 (S45) | guess | Game or Performance choice of an option (probably the display mode). |

**Value set S38** (3 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| Normal | 0x390B012D |
| Pro | 0xD4B93848 |
| ProMaster | 0xBFAE48CB |

**Value set S39** (3 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| NotSet | 0xD6F10E62 |
| Use | 0x316DE7AC |
| NotUse | 0x870E68E9 |

**Value set S40** (5 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| VerySlow | 0x0C415B69 |
| Slow | 0xFBE02251 |
| Normal | 0x390B012D |
| Fast | 0x18CA6654 |
| VeryFast | 0xA7B47B7B |

**Value set S41** (2 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| Hold | 0x60FC6939 |
| Switch | 0x212DC0E7 |

**Value set S42** (3 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| None | 0xB6EEDE09 |
| Weak | 0x6BCA39BD |
| Normal | 0x390B012D |

**Value set S43** (9 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| Japanese | 0x69B014CE |
| English | 0x82591FA9 |
| French_France | 0x2498C397 |
| French_Canada | 0x7D30FC45 |
| German | 0x515B9EEB |
| Spanish_Spain | 0x33C26987 |
| Spanish_LatinAmerica | 0xA683B1FD |
| Italian | 0x8D62C251 |
| Portuguese_Brazil | 0x1C3498EB |

**Value set S44** (3 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| Disable | 0xA87363E6 |
| Instrument | 0x51245F02 |
| Voice | 0x456117B6 |

**Value set S45** (2 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| Game | 0xA3DB7114 |
| Performance | 0xDB209AAF |

## UI and menus

| Key | Hash | Type | Default | Save | Values | Confidence | Meaning |
|---|---|---|---|---|---|---|---|
| UIAppInnerCategoryMaskType | 0xF4CD2A13 | Enum | RS_LR | - | 2 (S46) | likely | Category tab mask type (LR or RS_LR). |
| UI_CurrentMapType | 0xCD8A5407 | Enum | Field | - | 7 (S47) | likely | Which map view is open. |
| UI_CurrentShortCutCategory | 0x2852C25C | Enum | AssignableItem | - | 3 (S48) | likely | Which shortcut category is open (items, head gear, boots). |
| (unnamed) | 0x16E35A0A | Enum | None | - | 4 (S49) | guess | Stick or button choice for an input action. |
| (unnamed) | 0x578D41E1 | Enum | None | - | 21 (S50) | guess | Menu or screen id (21 screens). |
| (unnamed) | 0xFAE2870A | Enum | A | - | 5 (S51) | guess | Button choice (A, B, X, Y, L). |

**Value set S46** (2 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| LR | 0x13767201 |
| RS_LR | 0x7097BE0B |

**Value set S47** (7 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| Field | 0x97384296 |
| Dungeon_Button | 0x554DD55D |
| World | 0x89408CC1 |
| Dungeon_Icon | 0x617AE787 |
| WorldZoom | 0x2FBF153B |
| MapInvisible_GuideOn | 0x74AE65B6 |
| MapInvisible_GuideOff | 0x48AFA604 |

**Value set S48** (3 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| AssignableItem | 0xD6AAB7A5 |
| HeadArmor | 0xF1360E06 |
| Boot | 0x7741490F |

**Value set S49** (4 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| None | 0xB6EEDE09 |
| LStick | 0x100F90FA |
| LStickUp | 0xAE03CF74 |
| ZL | 0x555584E6 |

**Value set S50** (21 values; used by 1 key(s) here)

`None`, `ItemMenu`, `EquipmentMenu`, `CollectMenu`, `SystemMenu`, `Save`, `Load`, `Option`, `ActionGuide`, `ToTitle`, `WorldMap`, `DungeonMap`, `FieldMap`, `UnopenMap`, `ChallengeMenu`, `ChallengeMenuFullScreen`, `ImportantMenu`, `Ocarina`, `Title`, `Loading`, `GameOver`. Hashes: see the JSON.

**Value set S51** (5 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| A | 0x54DCF7CE |
| B | 0xCCA66A8A |
| X | 0x2814D70C |
| Y | 0xDD29F651 |
| L | 0xF3397F3F |

## Scene and sequence flow

| Key | Hash | Type | Default | Save | Values | Confidence | Meaning |
|---|---|---|---|---|---|---|---|
| Sequence_BancChangeFadePattern | 0x9B2BA99B | Enum | LoadingFade | - | 5 (S52) | likely | Fade used when changing stage. |
| Sequence_ControlInEvent | 0x8C1BBE2F | Enum | Idle | - | 6 (S53) | likely | What the sequence manager does around an event. |
| Sequence_ControlInEvent_ResetNpcType | 0x44B72586 | Enum | WarpToCurrentAnchor | - | 4 (S54) | likely | NPC reset kind during an event. |
| Sequence_LatestRetryType | 0xBD88D758 | Enum | None | - | 3 (S55) | likely | How the last minigame retry was started. |

**Value set S52** (5 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| LoadingFade | 0x6F88B078 |
| BlackFade | 0xCEA5EA8E |
| WhiteFade | 0xA5F668F3 |
| LoadingFadeNoIcon | 0x01BBBF95 |
| WhiteLoadingFadeNoIcon | 0xC5CC1BDC |

**Value set S53** (6 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| Idle | 0x020E0D70 |
| ResetGimmick | 0xA3895D9F |
| BloodyMoon | 0xC48D003E |
| ChangeBancOnEvent | 0xB7AD4C9D |
| MemoryShortageBloodyMoon | 0x25D4866B |
| ResetAIScheduleNpc | 0xC11BCCAE |

**Value set S54** (4 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| WarpToCurrentAnchor | 0xD1CC2BC1 |
| SecurityLifted | 0xB9E04D1D |
| MaskTalkFlag | 0x26B29CC3 |
| AmiiboMaskTalkFlag | 0xA4FA1915 |

**Value set S55** (3 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| None | 0xB6EEDE09 |
| Skip | 0x4F30990A |
| Normal | 0x390B012D |

## Player state

| Key | Hash | Type | Default | Save | Values | Confidence | Meaning |
|---|---|---|---|---|---|---|---|
| AgonyStoneResponse | 0xC1D95FE7 | Enum | None | - | 3 (S56) | likely | Agony Stone rumble strength (None, Weak, Strong). |
| GameOverReason | 0x60BC8CFC | Enum | PlayerDeath | - | 3 (S57) | likely | Why the game over happened. |
| PlayerDeadReason | 0x34843406 | Enum | Undefined | - | 19 (S58) | likely | Why Link died. |
| SensorMode | 0x92D92E37 | Enum | Dungeon | progress | 3 (S59) | guess | Sensor mode (None, Dungeon, Actor). |
| (unnamed) | 0x3E89EA29 | Enum | None | - | 7 (S60) | guess | Aim mode of the current item (Bow, Boomerang, Hookshot variants, Fishing). |
| (unnamed) | 0x578CC703 | Enum | Wait | - | 5 (S61) | guess | Movement speed state (Wait, Walk, Run, Dash, Jog). |

**Value set S56** (3 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| None | 0xB6EEDE09 |
| Weak | 0x6BCA39BD |
| Strong | 0xD2683395 |

**Value set S57** (3 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| PlayerDeath | 0xB7C85D63 |
| DefenseFailure | 0x8C9FF391 |
| OpenDoorFailure | 0x40068EAE |

**Value set S58** (19 values; used by 1 key(s) here)

`Undefined`, `LifeDepleted_Normal`, `LifeDepleted_Fire`, `Other`, `LifeDepleted_Lava`, `LifeDepleted_Drown`, `LifeDepleted_Lightning`, `LifeDepleted_Bomb`, `Unequiped_ExternalRequest`, `Unequiped_EquipmentChange`, `Unequiped_OwnerDeath`, `LifeDepleted_Fall`, `Unequiped_EquipmentPop`, `LifeDepleted_Ice`, `LifeDepleted_UpperCrush`, `LifeDepleted_SideCrush`, `LifeDepleted_Light`, `FallIntoAbyss_Whirlpools`, `FallIntoAbyss_Mountain`. Hashes: see the JSON.

**Value set S59** (3 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| None | 0xB6EEDE09 |
| Dungeon | 0x0741F1B1 |
| Actor | 0x9610D708 |

**Value set S60** (7 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| None | 0xB6EEDE09 |
| Bow | 0x53711589 |
| Boomerang | 0xD1B7E25F |
| HookshotInvalid | 0xDFA25D8E |
| HookshotNormal | 0x9A28A002 |
| HookshotLockOn | 0xB9144382 |
| Fishing | 0x564C1824 |

**Value set S61** (5 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| Wait | 0xC083A621 |
| Walk | 0x73A88931 |
| Run | 0x5AB6C412 |
| Dash | 0x3CB8143D |
| Jog | 0x28E7B426 |

## Tutorial and action guide

| Key | Hash | Type | Default | Save | Values | Confidence | Meaning |
|---|---|---|---|---|---|---|---|
| ActionGuide_RequestTutorialGuideType | 0xDA79DC93 | Enum | AttackByWeapon | - | 68 (S62) | likely | Which action tutorial hint is requested. |
| (unnamed) | 0x34D3C8DB | Enum | AttackByWeapon | progress | 68 (S62) | guess | Action-id slot (same 68 ids as the tutorial request type); saves hold arrow or hookshot ids. |

**Value set S62** (68 values; used by 2 key(s) here)

`AttackByWeapon`, `HorizontalSlash`, `VerticalSlash`, `Thrust`, `JumpSlash`, `RotarySlash`, `SideJump`, `Backflip`, `Ocarina`, `SelectItem`, `SystemPlus`, `SystemMinus`, `LockOn`, `SlingshotAndBow`, `Navi`, `Melody`, `ItemShortcut`, `NaviAdvice`, `Amiibo`, `OcarinaPlay`, `RollAttack`, `Bomb`, `Shield`, `CrabWalk`, `ChangeTarget`, `SlingShot`, `Bow`, `FireArrow`, `IceArrow`, `LightArrow`, `DekuStick`, `DekuNut`, `Boomerang`, `Hookshot`, `Longshot`, `Hammer`, `Bombchu`, `DinFire`, `FaroreWind`, `NayruLove`, `SheikahWarp`, `MagicBean`, `Bottle`, `Save`, `HeadShortcut`, `BootShortcut`, `LockOnShield`, `Jump`, `Camera`, `GoronGauntlet`, `TimeTrail`, `ItemMenu`, `EquipmentMenu`, `ScrubBusinessSeed`, `AgonyStone`, `LockOnSideMove`, `Weapon_Shield_Hylian`, `Armor_Adult_Goron`, `Armor_Adult_Zora`, `FishingRod`, `Weapon_Shield_Mirror`, `SinkingLure`, `EquipmentMenuForHeadArmor`, `EquipmentMenuForBoot`, `OcarinaSongEstimate`, `ActivationAmiibo`, `AlarmCucco`, `ZeldaLetter`. Hashes: see the JSON.

## New and updated markers

| Key | Hash | Type | Default | Save | Values | Confidence | Meaning |
|---|---|---|---|---|---|---|---|
| (unnamed) | 0x04F2CB6B | Enum | None | progress | 3 (S63) | guess | Three-state marker (None, New, Update), probably the new badge on a menu entry. |
| (unnamed) | 0x0D18C28F | Enum | None | progress | 3 (S63) | guess | Three-state marker (None, New, Update), probably the new badge on a menu entry. |
| (unnamed) | 0x1595EA24 | Enum | None | progress | 3 (S63) | guess | Three-state marker (None, New, Update), probably the new badge on a menu entry. |
| (unnamed) | 0x21991141 | Enum | None | progress | 3 (S63) | guess | Three-state marker (None, New, Update), probably the new badge on a menu entry. |
| (unnamed) | 0x312340F5 | Enum | None | progress | 3 (S63) | guess | Three-state marker (None, New, Update), probably the new badge on a menu entry. |
| (unnamed) | 0x4B1B63AE | Enum | None | progress | 3 (S63) | guess | Three-state marker (None, New, Update), probably the new badge on a menu entry. |
| (unnamed) | 0x5E470F94 | Enum | None | progress | 3 (S63) | guess | Three-state marker (None, New, Update), probably the new badge on a menu entry. |
| (unnamed) | 0x6660ED46 | Enum | None | progress | 3 (S63) | guess | Three-state marker (None, New, Update), probably the new badge on a menu entry. |
| (unnamed) | 0x6FE3AF07 | Enum | None | progress | 3 (S63) | guess | Three-state marker (None, New, Update), probably the new badge on a menu entry. |
| (unnamed) | 0x744E29BE | Enum | None | progress | 3 (S63) | guess | Three-state marker (None, New, Update), probably the new badge on a menu entry. |
| (unnamed) | 0x74B0F10B | Enum | None | progress | 3 (S63) | guess | Three-state marker (None, New, Update), probably the new badge on a menu entry. |
| (unnamed) | 0x89C33361 | Enum | None | progress | 3 (S63) | guess | Three-state marker (None, New, Update), probably the new badge on a menu entry. |
| (unnamed) | 0x91CB9DC4 | Enum | None | progress | 3 (S63) | guess | Three-state marker (None, New, Update), probably the new badge on a menu entry. |
| (unnamed) | 0xA1C31018 | Enum | None | progress | 3 (S63) | guess | Three-state marker (None, New, Update), probably the new badge on a menu entry. |
| (unnamed) | 0xBC625BB3 | Enum | None | progress | 3 (S63) | guess | Three-state marker (None, New, Update), probably the new badge on a menu entry. |
| (unnamed) | 0xC5D8A8C5 | Enum | None | progress | 3 (S63) | guess | Three-state marker (None, New, Update), probably the new badge on a menu entry. |
| (unnamed) | 0xCAD2B0F7 | Enum | None | progress | 3 (S63) | guess | Three-state marker (None, New, Update), probably the new badge on a menu entry. |
| (unnamed) | 0xCFE9D2B0 | Enum | None | progress | 3 (S63) | guess | Three-state marker (None, New, Update), probably the new badge on a menu entry. |
| (unnamed) | 0xD585CCC8 | Enum | None | progress | 3 (S63) | guess | Three-state marker (None, New, Update), probably the new badge on a menu entry. |
| (unnamed) | 0xEBA8B943 | Enum | None | progress | 3 (S63) | guess | Three-state marker (None, New, Update), probably the new badge on a menu entry. |

**Value set S63** (3 values; used by 20 key(s) here)

| Value | murmur3 |
|---|---|
| None | 0xB6EEDE09 |
| New | 0x1D7FADF4 |
| Update | 0x56F5A2FA |

## Horse and appearance

| Key | Hash | Type | Default | Save | Values | Confidence | Meaning |
|---|---|---|---|---|---|---|---|
| (unnamed) | 0x02680F85 | Enum | Color0 | progress | 7 (S64) | guess | Color index Color0..Color6 for one of 18 appearance slots. |
| (unnamed) | 0x03D1550F | Enum | Color0 | progress | 7 (S64) | guess | Color index Color0..Color6 for one of 18 appearance slots. |
| (unnamed) | 0x0A529580 | EnumArray[10] | None | progress | 17 (S65) | guess | Horse mane variant. |
| (unnamed) | 0x1DAF6CB4 | EnumArray[10] | None | progress | 11 (S66) | guess | Horse saddle variant. |
| (unnamed) | 0x29FF026A | Enum | 00 | progress | 7 (S67) | guess | Numeric variant 00..06, likely a look option. |
| (unnamed) | 0x33115477 | Enum | Color0 | progress | 7 (S64) | guess | Color index Color0..Color6 for one of 18 appearance slots. |
| (unnamed) | 0x40F42F7B | Enum | Color0 | progress | 7 (S64) | guess | Color index Color0..Color6 for one of 18 appearance slots. |
| (unnamed) | 0x43D425AD | Enum | Color0 | progress | 7 (S64) | guess | Color index Color0..Color6 for one of 18 appearance slots. |
| (unnamed) | 0x48BFCF08 | EnumArray[10] | Black | progress | 2 (S68) | guess | Two-value choice (Black, Blue), likely a look option. |
| (unnamed) | 0x4D2628ED | Enum | Color0 | progress | 7 (S64) | guess | Color index Color0..Color6 for one of 18 appearance slots. |
| (unnamed) | 0x4F5492D7 | Enum | Color0 | progress | 7 (S64) | guess | Color index Color0..Color6 for one of 18 appearance slots. |
| (unnamed) | 0x52191E96 | Enum | Color0 | progress | 7 (S64) | guess | Color index Color0..Color6 for one of 18 appearance slots. |
| (unnamed) | 0x54049354 | EnumArray[10] | None | progress | 17 (S65) | guess | Horse mane variant. |
| (unnamed) | 0x682E195F | EnumArray[10] | 00 | progress | 7 (S67) | guess | Numeric variant 00..06, likely a look option. |
| (unnamed) | 0x6BBFFFFA | Enum | None | progress | 11 (S66) | guess | Horse saddle variant. |
| (unnamed) | 0x877F32F3 | EnumArray[10] | None | progress | 10 (S69) | guess | Horse reins variant. |
| (unnamed) | 0x9516355C | Enum | Color0 | progress | 7 (S64) | guess | Color index Color0..Color6 for one of 18 appearance slots. |
| (unnamed) | 0xA97E6B27 | Enum | Color0 | progress | 7 (S64) | guess | Color index Color0..Color6 for one of 18 appearance slots. |
| (unnamed) | 0xA9FE7467 | Enum | Color0 | progress | 7 (S64) | guess | Color index Color0..Color6 for one of 18 appearance slots. |
| (unnamed) | 0xB4A348D4 | Enum | None | progress | 17 (S65) | guess | Horse mane variant. |
| (unnamed) | 0xB58285A4 | Enum | Color0 | progress | 7 (S64) | guess | Color index Color0..Color6 for one of 18 appearance slots. |
| (unnamed) | 0xC45EA7A6 | Enum | Color0 | progress | 7 (S64) | guess | Color index Color0..Color6 for one of 18 appearance slots. |
| (unnamed) | 0xD2ABF4A7 | Enum | Color0 | progress | 7 (S64) | guess | Color index Color0..Color6 for one of 18 appearance slots. |
| (unnamed) | 0xD770CAB2 | Enum | Color0 | progress | 7 (S64) | guess | Color index Color0..Color6 for one of 18 appearance slots. |
| (unnamed) | 0xD796EF9F | Enum | Black | progress | 2 (S68) | guess | Two-value choice (Black, Blue), likely a look option. |
| (unnamed) | 0xD87AE331 | EnumArray[10] | Black | progress | 2 (S68) | guess | Two-value choice (Black, Blue), likely a look option. |
| (unnamed) | 0xD926393B | Enum | Color0 | progress | 7 (S64) | guess | Color index Color0..Color6 for one of 18 appearance slots. |
| (unnamed) | 0xE06B12A4 | Enum | None | progress | 10 (S69) | guess | Horse reins variant. |
| (unnamed) | 0xE39815C2 | Enum | Color0 | progress | 7 (S64) | guess | Color index Color0..Color6 for one of 18 appearance slots. |
| (unnamed) | 0xF3D0C7D0 | Enum | Color0 | progress | 7 (S64) | guess | Color index Color0..Color6 for one of 18 appearance slots. |
| (unnamed) | 0xF8544897 | EnumArray[10] | None | progress | 11 (S66) | guess | Horse saddle variant. |
| (unnamed) | 0xFBF44DF2 | EnumArray[10] | 00 | progress | 7 (S67) | guess | Numeric variant 00..06, likely a look option. |
| (unnamed) | 0xFEE5CD77 | EnumArray[10] | None | progress | 10 (S69) | guess | Horse reins variant. |

**Value set S64** (7 values; used by 18 key(s) here)

| Value | murmur3 |
|---|---|
| Color0 | 0xA0523D8C |
| Color1 | 0x8FD04FED |
| Color2 | 0x5CF3B380 |
| Color3 | 0x95742A2E |
| Color4 | 0x714B3130 |
| Color5 | 0x2F6C640C |
| Color6 | 0x556A8D69 |

**Value set S65** (17 values; used by 3 key(s) here)

`None`, `Horse_Link_Mane`, `Horse_Link_Mane_01`, `Horse_Link_Mane_02`, `Horse_Link_Mane_03`, `Horse_Link_Mane_04`, `Horse_Link_Mane_05`, `Horse_Link_Mane_06`, `Horse_Link_Mane_07`, `Horse_Link_Mane_08`, `Horse_Link_Mane_09`, `Horse_Link_Mane_00L`, `Horse_Link_Mane_00S`, `Horse_Link_Mane_10`, `Horse_Link_Mane_11`, `Horse_Link_Mane_12`, `Horse_Link_Mane_01L`. Hashes: see the JSON.

**Value set S66** (11 values; used by 3 key(s) here)

| Value | murmur3 |
|---|---|
| None | 0xB6EEDE09 |
| GameRomHorseSaddle_00 | 0x8573AE34 |
| GameRomHorseSaddle_01 | 0x04C6C17B |
| GameRomHorseSaddle_02 | 0x47D0C84E |
| GameRomHorseSaddle_03 | 0xAEAB565A |
| GameRomHorseSaddle_04 | 0xCF167805 |
| GameRomHorseSaddle_05 | 0x6E2DB559 |
| GameRomHorseSaddle_06 | 0x7FEAA5C0 |
| GameRomHorseSaddle_00L | 0xF1435392 |
| GameRomHorseSaddle_00S | 0x8C5BD272 |
| GameRomHorseSaddle_07 | 0xB926ED8B |

**Value set S67** (7 values; used by 3 key(s) here)

| Value | murmur3 |
|---|---|
| 00 | 0x8FF7B62D |
| 01 | 0x61EC6600 |
| 02 | 0x43CAA47B |
| 03 | 0xB8872476 |
| 04 | 0xFDCAA775 |
| 05 | 0xB28F2118 |
| 06 | 0xE7FC193E |

**Value set S68** (2 values; used by 3 key(s) here)

| Value | murmur3 |
|---|---|
| Black | 0x6CBC3CB4 |
| Blue | 0xE2911ABA |

**Value set S69** (10 values; used by 3 key(s) here)

| Value | murmur3 |
|---|---|
| None | 0xB6EEDE09 |
| GameRomHorseReins_00 | 0x1864234B |
| GameRomHorseReins_01 | 0x094F807A |
| GameRomHorseReins_02 | 0xE54ABE55 |
| GameRomHorseReins_03 | 0x0200441D |
| GameRomHorseReins_04 | 0x85610DE7 |
| GameRomHorseReins_05 | 0xBDC6A58B |
| GameRomHorseReins_06 | 0x79C2C72F |
| GameRomHorseReins_00L | 0x4DBF2061 |
| GameRomHorseReins_00S | 0xE8FE6AB7 |

## Characters and ids (EnumArray)

| Key | Hash | Type | Default | Save | Values | Confidence | Meaning |
|---|---|---|---|---|---|---|---|
| (unnamed) | 0x0E71CF92 | EnumArray[256] | Unknown | progress | 31 (S70) | guess | Array of numbering ids (NumberingID_N), probably message or voice numbering. |
| (unnamed) | 0x12A65F19 | EnumArray[256] | Unknown | progress | 13 (S71) | guess | Array of character ids (Link, ToonLink, Zelda, ...). |
| (unnamed) | 0x8D4BC9A1 | EnumArray[256] | Unknown | progress | 11 (S72) | guess | Array of character ids (Link, Zelda, Ganon, ...). |

**Value set S70** (31 values; used by 1 key(s) here)

`Unknown`, `NumberingID_4`, `NumberingID_14`, `NumberingID_22`, `NumberingID_23`, `NumberingID_27`, `NumberingID_591`, `NumberingID_843`, `NumberingID_844`, `NumberingID_845`, `NumberingID_846`, `NumberingID_847`, `NumberingID_848`, `NumberingID_850`, `NumberingID_851`, `NumberingID_852`, `NumberingID_853`, `NumberingID_854`, `NumberingID_856`, `NumberingID_857`, `NumberingID_858`, `NumberingID_859`, `NumberingID_860`, `NumberingID_892`, `NumberingID_921`, `NumberingID_1044`, `NumberingID_1048`, `NumberingID_1049`, `NumberingID_1050`, `NumberingID_1277`, `NumberingID_1279`. Hashes: see the JSON.

**Value set S71** (13 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| Unknown | 0xC525C3ED |
| Link | 0x2D189A57 |
| ToonLink | 0x2671A197 |
| Zelda | 0x1C4D2EA0 |
| Sheik | 0x6BEA1007 |
| Ganondorf | 0x2234B930 |
| WolfLink | 0x34AE3244 |
| Darukel | 0xFC0779B6 |
| Reval | 0xDDD98245 |
| Mifar | 0x84A48C9F |
| Uruboza | 0x2011607D |
| Guardian | 0x5C2718DF |
| Bokoblin | 0x6AFBD3E6 |

**Value set S72** (11 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| Unknown | 0xC525C3ED |
| Link | 0x2D189A57 |
| Zelda | 0x1C4D2EA0 |
| Ganon | 0x4F8F98D7 |
| WolfLink | 0x34AE3244 |
| Darukel | 0xFC0779B6 |
| Reval | 0xDDD98245 |
| Mifar | 0x84A48C9F |
| Uruboza | 0x2011607D |
| Guardian | 0x5C2718DF |
| Bokoblin | 0x6AFBD3E6 |

## Unidentified

| Key | Hash | Type | Default | Save | Values | Confidence | Meaning |
|---|---|---|---|---|---|---|---|
| (unnamed) | 0x34C5D5F7 | Enum | None | - | 512 (S73) | guess | None plus type001..type511, likely an index of an entry kind. |
| (unnamed) | 0x357D42FA | Enum | Water | - | 5 (S74) | guess | Element type (Wind, Fire, Water, Electric, Soul). |
| (unnamed) | 0x59979321 | Enum | None | progress | 4 (S75) | guess | Four-level setting (None, Low, Middle, High); saves hold Low or High, so it is a per-save setting or progress level. |
| (unnamed) | 0x5B3D04C1 | Enum | None | progress | 512 (S73) | guess | None plus type001..type511, likely an index of an entry kind. |

**Value set S73** (512 values; used by 2 key(s) here)

`None`, `type001`, ... `type511`. Hashes: see the JSON.

**Value set S74** (5 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| Wind | 0x8C63F616 |
| Fire | 0x4DD38161 |
| Water | 0xD21B65B6 |
| Electric | 0x361877C4 |
| Soul | 0x15576A07 |

**Value set S75** (4 values; used by 1 key(s) here)

| Value | murmur3 |
|---|---|
| None | 0xB6EEDE09 |
| Low | 0xD9E40095 |
| Middle | 0xB6A1CCDF |
| High | 0x165AF889 |

## Text vocabularies (not hashes)

These keys are String64 text, not enums, but their allowed values form a closed vocabulary. The hash column in the JSON is only for matching against enum tables.

**PlayerStatus.EquipWeapon**: Item id of the equipped weapon, stored as plain text. Weapon ids come from the pouch item names; Weapon_Base/Weapon_Lure/Weapon_SinkingLure are other ids found in key names.

| Value | murmur3 | Confidence | Evidence |
|---|---|---|---|
| Weapon_Base | 0xCEF0D9FE | guess | id found only in a key name; not seen in a save |
| Weapon_Lure | 0x27D2FDE5 | guess | id found only in a key name; not seen in a save |
| Weapon_Range_Bow | 0xEDA9B3D8 | likely | item id named by a pouch entry key |
| Weapon_Range_SlingShot | 0xFE3EF78E | likely | item id named by a pouch entry key |
| Weapon_SinkingLure | 0x791406DD | guess | id found only in a key name; not seen in a save |
| Weapon_Sword_Biggoron | 0xA135A65C | likely | item id named by a pouch entry key |
| Weapon_Sword_BrokenGiant | 0x1E8BA898 | likely | item id named by a pouch entry key |
| Weapon_Sword_DarkLinkSword | 0xFF39AFB1 | guess | id found only in a key name; not seen in a save |
| Weapon_Sword_Giant | 0xD8BF1A86 | likely | item id named by a pouch entry key |
| Weapon_Sword_Kokiri | 0x67805FDC | confirmed | seen in a save |
| Weapon_Sword_Master | 0x788667A1 | likely | item id named by a pouch entry key |

**PlayerStatus.EquipShield**: Item id of the equipped shield, plain text.

| Value | murmur3 | Confidence | Evidence |
|---|---|---|---|
| Weapon_Shield_DarkLinkShield | 0x32218914 | guess | id found only in a key name; not seen in a save |
| Weapon_Shield_Deku | 0x63F5AAFB | likely | item id named by a pouch entry key |
| Weapon_Shield_Hylian | 0x9C540F59 | confirmed | seen in a save |
| Weapon_Shield_Mirror | 0x7463009D | likely | also a value of a GameDataList action/item enum |

**Equipment item ids (tunics, gauntlets, boots, masks)**: Armor_* ids are the pouch entries for tunics, gauntlets, boots, masks and the Lens of Truth glass. No key was found that stores the worn mask or tunic as an id; see the open questions in docs/enums.md.

| Value | murmur3 | Confidence | Evidence |
|---|---|---|---|
| Armor_Adult_Default_Head | 0x0DEB8542 | guess | id found only in a key name; not seen in a save |
| Armor_Adult_Gauntlet_Gold | 0x165720D4 | likely | item id named by a pouch entry key |
| Armor_Adult_Gauntlet_Silver | 0x348480E7 | likely | item id named by a pouch entry key |
| Armor_Adult_Goron | 0x50B5CA70 | likely | also a value of a GameDataList action/item enum |
| Armor_Adult_HeavyBoot | 0xE8CD8170 | likely | item id named by a pouch entry key |
| Armor_Adult_HoverBoot | 0x79D961B0 | likely | item id named by a pouch entry key |
| Armor_Adult_Normal | 0xEE123AF9 | likely | item id named by a pouch entry key |
| Armor_Adult_Zora | 0xD140FE79 | likely | also a value of a GameDataList action/item enum |
| Armor_Child_Default_Head | 0x711A0D06 | guess | id found only in a key name; not seen in a save |
| Armor_Child_Gauntlet_Goron | 0x23745682 | likely | item id named by a pouch entry key |
| Armor_Child_Mask_Amiibo0 | 0x7405E423 | likely | item id named by a pouch entry key |
| Armor_Child_Mask_Amiibo1 | 0xB4B87B0E | likely | item id named by a pouch entry key |
| Armor_Child_Mask_Bunny | 0x938423B7 | likely | item id named by a pouch entry key |
| Armor_Child_Mask_Gerudo | 0x01BA2992 | likely | item id named by a pouch entry key |
| Armor_Child_Mask_Goron | 0xBFB786D0 | likely | item id named by a pouch entry key |
| Armor_Child_Mask_Keaton | 0xB4EDEDDF | likely | item id named by a pouch entry key |
| Armor_Child_Mask_Skull | 0x25DEC978 | likely | item id named by a pouch entry key |
| Armor_Child_Mask_Spooky | 0xA620B286 | likely | item id named by a pouch entry key |
| Armor_Child_Mask_Truth | 0x4A4171C9 | likely | item id named by a pouch entry key |
| Armor_Child_Mask_Zora | 0x168B40D4 | likely | item id named by a pouch entry key |
| Armor_GlassTruth | 0x52B6A71E | likely | item id named by a pouch entry key |
| Armor_Mask_Base | 0xD30AA7E7 | guess | id found only in a key name; not seen in a save |
| BunnyMask | 0x6ADF66BF | likely | also a value of a GameDataList action/item enum |
| GerudoMask | 0x271EEF30 | likely | also a value of a GameDataList action/item enum |
| GoronMask | 0x27A5B0B4 | likely | also a value of a GameDataList action/item enum |
| HeavyBoot | 0xFFAD4BB9 | likely | also a value of a GameDataList action/item enum |
| HoverBoot | 0x3118CF3D | likely | also a value of a GameDataList action/item enum |
| KeatonMask | 0xA0D31259 | likely | also a value of a GameDataList action/item enum |
| SkullMask | 0xF7469FCE | likely | also a value of a GameDataList action/item enum |
| SpookyMask | 0x04427794 | likely | also a value of a GameDataList action/item enum |
| TruthMask | 0x5A4F9388 | likely | also a value of a GameDataList action/item enum |
| ZoraMask | 0x081F0856 | likely | also a value of a GameDataList action/item enum |

## Corrections to earlier revisions

- The bottle content enum has 13 values, not 31. The earlier list mixed in names from the 55-value assignable item list and guesses; the five bottle slot keys and the shop content key all use the 13-value table.
- Fourteen keys that were unnamed are now identified by matching the hash of a candidate name: Step_Defeat_Ganon, Step_Minigame_CatchCucco, Step_Minigame_FindOutCucco, Step_Minigame_HorsebackArchery, Step_Minigame_SkullKidSession, Step_MiniGame_DiggingHole, Step_MiniGame_GambleRace, Step_MiniGame_HorseRace, Step_MiniGame_SequentialChoiceTreasure, Step_SubEvent_AllBossBattle, Step_SubEvent_RunningRace, Step_SubEvent_GetMelodySun, OptionData.DisplayMode and SensorMode (identity confirmed: the full-name hash equals the key hash). Most named enum keys here (these included) are not yet in the key catalog under data/keys; adding them is a follow-up.

## Open questions

- Which key stores the worn mask / head gear id? No Enum or String key with that role exists in the data list; it may be derived from the pouch (an `Armor_Child_Mask_*` entry plus `IsActiveHeadArmor`). Needs a live diff while swapping masks.
- 78 enum keys are still unnamed (mostly the 20 new/update markers, 18 color slots, horse appearance sets, the 512-value index sets and the unnamed assignable-slot keys). Their meaning column is a guess from the value set; a save diff in game (change one setting, diff) would settle each.
- Which of the four unnamed assignable-item slot keys is which button or shortcut slot. Saves show Longshot/Boomerang/Bow/Empty values; a diff while re-assigning buttons would map them.
- Whether the option-file enums (Hold/Switch, Game/Performance, Disable/Instrument/Voice, the VerySlow..VeryFast and None/Weak/Normal sets) are the targeting, performance, ocarina input, speed and vibration settings. Needs toggling each option in game and diffing option.sav.
- Reset types: numbers are in [reset-types.md](reset-types.md); enum keys use 0, 1, 4, 8 and 9.
