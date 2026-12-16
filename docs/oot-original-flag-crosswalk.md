# Original N64 flag names vs our keys

[Machine-readable crosswalk](../data/oot-original-flag-crosswalk.json) · generator `tools/oot_flag_crosswalk.py` · tests `tools/test_oot_flag_crosswalk.py`

Source: [zeldaret/oot](https://github.com/zeldaret/oot) at `9c488d1fc73b1706eeabaf6cda76798161ca1ede` (2026-12-09), files `include/save.h` and `include/item.h`. The repository has no licence file at its root and GitHub reports no licence; it is a decompilation of a commercial game, so only names and bit positions are recorded here, in our own words. The original is the 2-byte N64 layout; the Switch 2 remake stores named keys, so a match is a naming and meaning link, never a proof that the remake keeps the same bit.

## Counts

- Originals scanned: **364** (127 carry a descriptive name; the rest are numbered placeholders)
- Matched to at least one of our keys: **53** (all `likely` or `guess`)
- Unmatched (`null`): **311**

| Category | Scanned | Named | Matched |
|---|---|---|---|
| `eventChkInf` | 143 | 53 | 22 |
| `itemGetInf` | 43 | 10 | 5 |
| `infTable` | 134 | 24 | 1 |
| `eventInf` | 15 | 11 | 0 |
| `questItems` | 26 | 26 | 25 |
| `dungeonItems` | 3 | 3 | 0 |

`eventChkInf`, `itemGetInf`, `infTable`, `eventInf` are u16 arrays (index = flag >> 4, bit = flag & 15). `questItems` and `dungeonItems` are bit positions in the quest-status and per-dungeon bitfields. Scene switch, collect and chest flags and Gold Skulltula bits are addressed by scene and number in the original and have no name table, so they are not rows here.

## Matches

| Original | Index/bit | Our key(s) | Conf. | Basis |
|---|---|---|---|---|
| `EVENTCHKINF_RECEIVED_WEIRD_EGG` | 1/2 | `0x44AB1487` IsGet.Item_WeirdEgg | likely | same item (Weird Egg received). Both name the Weird Egg; semantic match only. |
| `EVENTCHKINF_EPONA_OBTAINED` | 1/8 | `0x92431C55` Step_Get_Epona | likely | same event (getting Epona). Our quest step Step_Get_Epona is documented as Complete when Epona is obtained; original is the Epona-obtained bit. |
| `EVENTCHKINF_OBTAINED_SILVER_SCALE` | 3/8 | `0x1208FB3E` IsGet.Item_Scale_Silver, `0x131029C2` HavePlayedGetEvent.Item_Scale_Silver | likely | same item (Silver Scale obtained). Both name the Silver Scale; ownership bool and get-event bool respectively. |
| `EVENTCHKINF_OBTAINED_ZELDAS_LETTER` | 4/0 | `0xF19393B5` IsGet.Item_ZeldaLetter | likely | same item (Zelda's Letter obtained). Both name Zelda's Letter; semantic match only. |
| `EVENTCHKINF_OBTAINED_MASTER_SWORD` | 4/5 | `0x7AE38E5B` IsGet.Weapon_Sword_Master | guess | related item (Master Sword obtained). Original flag marks pulling the sword in the Temple of Time; ours is a weapon-owned bool that may behave differently in the remake. |
| `EVENTCHKINF_BEGAN_GOHMA_BATTLE` | 7/0 | `0x00C0A2F6` HavePlayedEvent.Dm_Deku_BossIn | guess | related event (boss intro cutscene vs battle started). Our key is the boss-intro cutscene seen flag for this dungeon; original bit is set when the fight begins. |
| `EVENTCHKINF_BEGAN_KING_DODONGO_BATTLE` | 7/1 | `0xA3003CE0` HavePlayedEvent.Dm_DodongoCave_BossIn | guess | related event (boss intro cutscene vs battle started). Our key is the boss-intro cutscene seen flag for this dungeon; original bit is set when the fight begins. |
| `EVENTCHKINF_BEGAN_PHANTOM_GANON_BATTLE` | 7/2 | `0x06C2973A` HavePlayedEvent.Dm_ForestTemple_BossIn | guess | related event (boss intro cutscene vs battle started). Our key is the boss-intro cutscene seen flag for this dungeon; original bit is set when the fight begins. |
| `EVENTCHKINF_BEGAN_VOLVAGIA_BATTLE` | 7/3 | `0xDFE6BA57` HavePlayedEvent.Dm_FireTemple_BossIn | guess | related event (boss intro cutscene vs battle started). Our key is the boss-intro cutscene seen flag for this dungeon; original bit is set when the fight begins. |
| `EVENTCHKINF_BEGAN_BARINADE_BATTLE` | 7/6 | `0x5C3D744E` HavePlayedEvent.Dm_InsideJabu_Jabu_BossIn | guess | related event (boss intro cutscene vs battle started). Our key is the boss-intro cutscene seen flag for this dungeon; original bit is set when the fight begins. |
| `EVENTCHKINF_BEGAN_GANONDORF_BATTLE` | 7/8 | `0x5DB588A6` HavePlayedEvent.Dm_InsideGanonCastle_BossIn | guess | related event (boss intro cutscene vs battle started). Dungeon boss intro flag; may belong to the Ganon's Castle boss or the final battle, not checked. |
| `EVENTCHKINF_PAID_BACK_BUNNY_HOOD` | 8/15 | `0x7D3ACD77` IsAfterSell_Mask_Bunny | guess | same event (Bunny Hood sold and paid back). Our key name says after the Bunny mask sale; original bit is paying the mask back, which may be a different stage of the same sequence. |
| `EVENTCHKINF_CARPENTER_0_RESCUED` | 9/0 | `0x290A6222` GerudoFortress_Meet_FourCarpenter_NumOfCarpenterHelped | guess | related event (carpenters rescued; counter vs per-carpenter bit). Our key is a count of carpenters helped, the original has one bit per carpenter. |
| `EVENTCHKINF_CARPENTER_1_RESCUED` | 9/1 | `0x290A6222` GerudoFortress_Meet_FourCarpenter_NumOfCarpenterHelped | guess | related event (carpenters rescued; counter vs per-carpenter bit). Our key is a count of carpenters helped, the original has one bit per carpenter. |
| `EVENTCHKINF_CARPENTER_2_RESCUED` | 9/2 | `0x290A6222` GerudoFortress_Meet_FourCarpenter_NumOfCarpenterHelped | guess | related event (carpenters rescued; counter vs per-carpenter bit). Our key is a count of carpenters helped, the original has one bit per carpenter. |
| `EVENTCHKINF_CARPENTER_3_RESCUED` | 9/3 | `0x290A6222` GerudoFortress_Meet_FourCarpenter_NumOfCarpenterHelped | guess | related event (carpenters rescued; counter vs per-carpenter bit). Our key is a count of carpenters helped, the original has one bit per carpenter. |
| `EVENTCHKINF_SONGS_FOR_FROGS_STORMS` | 13/6 | `0xD578DF95` MiniGame_FrogTenors_StormSong | likely | same event (Zora's River frogs, Song of Storms). Both name the Song of Storms frog round; our key carries a heart-piece map marker. |
| `EVENTCHKINF_SKULLTULA_REWARD_10` | 13/10 | `0x9086A22E` KakarikoVillage_GatheringTokenGold_GetReward10 | likely | same event (Gold Skulltula token reward for 10). Both name the 10-token reward from the Kakariko house; semantic match only. |
| `EVENTCHKINF_SKULLTULA_REWARD_20` | 13/11 | `0x39DAD76D` KakarikoVillage_GatheringTokenGold_GetReward20 | likely | same event (Gold Skulltula token reward for 20). Both name the 20-token reward from the Kakariko house; semantic match only. |
| `EVENTCHKINF_SKULLTULA_REWARD_30` | 13/12 | `0xCDCC9ADD` KakarikoVillage_GatheringTokenGold_GetReward30 | likely | same event (Gold Skulltula token reward for 30). Both name the 30-token reward from the Kakariko house; semantic match only. |
| `EVENTCHKINF_SKULLTULA_REWARD_40` | 13/13 | `0x8DC37AC6` KakarikoVillage_GatheringTokenGold_GetReward40 | likely | same event (Gold Skulltula token reward for 40). Both name the 40-token reward from the Kakariko house; semantic match only. |
| `EVENTCHKINF_SKULLTULA_REWARD_50` | 13/14 | `0xE3C6E4A3` KakarikoVillage_GatheringTokenGold_GetReward50 | likely | same event (Gold Skulltula token reward for 50). Both name the 50-token reward from the Kakariko house; semantic match only. |
| `ITEMGETINF_TALON_BOTTLE` | 0/2 | `0x084DA83F` IsClear_Minigame_FindOutCucco | likely | same reward (Lon Lon bottle from the Cucco-finding game). Our key evidence: became true when the Lon Lon bottle was received; original flag is the bottle from Talon. |
| `ITEMGETINF_BOWLING_HEART_PIECE` | 1/2 | `0x61CF7BA1` MiniGame_BombchuBowling_ClearThirdTime | guess | related event (bombchu bowling heart piece). Our key carries a heart-piece map marker in the Market; which bowling round gives it in the remake is unverified. |
| `ITEMGETINF_FARORES_WIND` | 1/8 | `0xFFABF058` IsGet.Item_FaroreWind | likely | same item (Farore's Wind obtained). Both name the Farore's Wind pickup; original flag is the spell-grant event, ours is the ownership bool. |
| `ITEMGETINF_DINS_FIRE` | 1/9 | `0xFA04E611` IsGet.Item_DinFire | likely | same item (Din's Fire obtained). Both name the Din's Fire pickup; semantic match only. |
| `ITEMGETINF_NAYRUS_LOVE` | 1/10 | `0x00B44241` IsGet.Item_NayruLove | likely | same item (Nayru's Love obtained). Both name the Nayru's Love pickup; semantic match only. |
| `INFTABLE_HORSEBACK_ARCHERY_GOT_HEART_PIECE` | 25/0 | `0x3F43245B` MiniGame_HorsebackArchery_GotaHeart | likely | same event (horseback archery heart piece). Both name the horseback archery heart-piece reward. |
| `QUEST_MEDALLION_FOREST` | bit 0 | `0xFCD8D653` IsGet.Item_Medal_Forest | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_Medal_Forest. |
| `QUEST_MEDALLION_FIRE` | bit 1 | `0x103A0DC7` IsGet.Item_Medal_Fire | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_Medal_Fire. |
| `QUEST_MEDALLION_WATER` | bit 2 | `0xCF64E780` IsGet.Item_Medal_Water | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_Medal_Water. |
| `QUEST_MEDALLION_SPIRIT` | bit 3 | `0xE269DF38` IsGet.Item_Medal_Spirit | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_Medal_Spirit. |
| `QUEST_MEDALLION_SHADOW` | bit 4 | `0x12D63AC6` IsGet.Item_Medal_Shadow | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_Medal_Shadow. |
| `QUEST_MEDALLION_LIGHT` | bit 5 | `0x9026C187` IsGet.Item_Medal_Light | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_Medal_Light. |
| `QUEST_SONG_MINUET` | bit 6 | `0xDC0A0B54` IsGet.Item_Melody_ForestMinuet | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_Melody_ForestMinuet. |
| `QUEST_SONG_BOLERO` | bit 7 | `0x49041AB9` IsGet.Item_Melody_FireBolero | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_Melody_FireBolero. |
| `QUEST_SONG_SERENADE` | bit 8 | `0x3FA63986` IsGet.Item_Melody_WaterSerenade | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_Melody_WaterSerenade. |
| `QUEST_SONG_REQUIEM` | bit 9 | `0x802A36A8` IsGet.Item_Melody_SpiritRequiem | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_Melody_SpiritRequiem. |
| `QUEST_SONG_NOCTURNE` | bit 10 | `0xC2FB95F4` IsGet.Item_Melody_ShadowNocturne | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_Melody_ShadowNocturne. |
| `QUEST_SONG_PRELUDE` | bit 11 | `0xD6320BA4` IsGet.Item_Melody_LightPrelude | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_Melody_LightPrelude. |
| `QUEST_SONG_LULLABY` | bit 12 | `0x01C20002` IsGet.Item_Melody_ZeldaLullaby | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_Melody_ZeldaLullaby. |
| `QUEST_SONG_EPONA` | bit 13 | `0xB492AC33` IsGet.Item_Melody_EponaSong | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_Melody_EponaSong. |
| `QUEST_SONG_SARIA` | bit 14 | `0xD3F8BFCC` IsGet.Item_Melody_SariaSong | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_Melody_SariaSong. |
| `QUEST_SONG_SUN` | bit 15 | `0x165DD1AD` IsGet.Item_Melody_SunSong | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_Melody_SunSong. |
| `QUEST_SONG_TIME` | bit 16 | `0x03B3450E` IsGet.Item_Melody_TimeSong | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_Melody_TimeSong. |
| `QUEST_SONG_STORMS` | bit 17 | `0x2B39DD4F` IsGet.Item_Melody_StormSong | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_Melody_StormSong. |
| `QUEST_KOKIRI_EMERALD` | bit 18 | `0x110B83EC` IsGet.Item_Stone_Forest | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_Stone_Forest. |
| `QUEST_GORON_RUBY` | bit 19 | `0x8908D6AD` IsGet.Item_Stone_Fire | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_Stone_Fire. |
| `QUEST_ZORA_SAPPHIRE` | bit 20 | `0xEEC383F5` IsGet.Item_Stone_Water | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_Stone_Water. |
| `QUEST_STONE_OF_AGONY` | bit 21 | `0xDD587ED8` IsGet.Item_AgonyStone | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_AgonyStone. |
| `QUEST_GERUDOS_CARD` | bit 22 | `0x0E6264C7` IsGet.Item_Token_Gerudo | likely | same item (quest-status item owned). Both name the same item; ours is IsGet.Item_Token_Gerudo. |
| `QUEST_SKULL_TOKEN` | bit 23 | `0x6BA394FE` IsGet.Item_Token_Gold | guess | related item (Gold Skulltula token). Original bit is the quest-screen entry; our key is a Gold token owned bool, count handling unverified. |
| `QUEST_HEART_PIECE` | bit 24 | `0xE6AAAB65` IsGet.Obj_Heart_Piece | guess | related item (piece of heart). Original value 0x18 is only a pause-menu cursor slot; real piece count lives at bit 0x1C. Names match only. |

## Named originals with no match

No key of ours has the same event, item or place by name or description. Listed so a later key discovery can be linked.

- `EVENTCHKINF_MIDO_DENIED_DEKU_TREE_ACCESS` (0/2)
- `EVENTCHKINF_SARIA_WAS_TOLD_ABOUT_MIDO` (0/3)
- `EVENTCHKINF_TALKED_TO_MALON_FIRST_TIME` (1/0)
- `EVENTCHKINF_TALON_WOKEN_IN_CASTLE` (1/3)
- `EVENTCHKINF_TALON_RETURNED_FROM_CASTLE` (1/4)
- `EVENTCHKINF_TALKED_TO_CHILD_MALON_AT_RANCH` (1/5)
- `EVENTCHKINF_CAN_LEARN_EPONAS_SONG` (1/6)
- `EVENTCHKINF_HORSE_RACE_COW_UNLOCK` (1/14)
- `EVENTCHKINF_GAVE_LETTER_TO_KING_ZORA` (3/3)
- `EVENTCHKINF_OPENED_JABU_JABU` (3/10)
- `EVENTCHKINF_DEFEATED_NABOORU_KNUCKLE` (3/12)
- `EVENTCHKINF_OPENED_DOOR_OF_TIME` (4/11)
- `EVENTCHKINF_CREATED_RAINBOW_BRIDGE` (4/13)
- `EVENTCHKINF_CAUGHT_BY_CASTLE_GUARDS` (4/14)
- `EVENTCHKINF_REVEALED_MASTER_SWORD` (4/15)
- `EVENTCHKINF_DRAINED_WELL` (6/7)
- `EVENTCHKINF_HORSEBACK_ARCHERY_EXPLAINED` (6/8)
- `EVENTCHKINF_RESTORED_LAKE_HYLIA` (6/9)
- `EVENTCHKINF_TALON_WOKEN_IN_KAKARIKO` (6/10)
- `EVENTCHKINF_TALON_RETURNED_FROM_KAKARIKO` (6/11)
- `EVENTCHKINF_BEGAN_MORPHA_BATTLE` (7/4)
- `EVENTCHKINF_BEGAN_TWINROVA_BATTLE` (7/5)
- `EVENTCHKINF_BEGAN_BONGO_BONGO_BATTLE` (7/7)
- `EVENTCHKINF_ZELDA_FLED_CASTLE` (8/0)
- `EVENTCHKINF_GERUDO_CAUGHT_TOWER_FALL` (12/7)
- `EVENTCHKINF_SONGS_FOR_FROGS_CHOIR` (13/0)
- `EVENTCHKINF_SONGS_FOR_FROGS_ZL` (13/1)
- `EVENTCHKINF_SONGS_FOR_FROGS_EPONA` (13/2)
- `EVENTCHKINF_SONGS_FOR_FROGS_SUNS` (13/3)
- `EVENTCHKINF_SONGS_FOR_FROGS_SARIA` (13/4)
- `EVENTCHKINF_SONGS_FOR_FROGS_SOT` (13/5)
- `ITEMGETINF_DEKU_HEART_PIECE` (0/11)
- `ITEMGETINF_HORSEBACK_ARCHERY_QUIVER` (0/15)
- `ITEMGETINF_BOWLING_BOMB_BAG` (1/1)
- `ITEMGETINF_FOREST_STAGE_STICK_UPGRADE` (1/14)
- `ITEMGETINF_FOREST_STAGE_NUT_UPGRADE` (1/15)
- `INFTABLE_SARIA_GREETED_LINK` (0/0)
- `INFTABLE_SARIA_NOTICED_FAIRY` (0/1)
- `INFTABLE_SARIA_WAS_TOLD_ABOUT_MIDO` (0/3)
- `INFTABLE_SARIA_SPOKE_IN_HER_HOUSE` (0/5)
- `INFTABLE_TALKED_TO_TALON_IN_RANCH_HOUSE` (7/14)
- `INFTABLE_TALKED_TO_MALON_FIRST_TIME` (8/4)
- `INFTABLE_TOLD_EPONA_IS_SCARED` (8/5)
- `INFTABLE_MALON_SPAWNED_AT_HYRULE_CASTLE` (8/11)
- `INFTABLE_TALKED_TO_ADULT_MALON_AFTER_SONG` (8/12)
- `INFTABLE_PLAYED_SONG_FOR_ADULT_MALON` (8/14)
- `INFTABLE_INGO_TALKED_TO_CHILD_LINK_BEFORE_TALON_RETURNED` (9/4)
- `INFTABLE_INGO_TALKED_TO_CHILD_LINK_AFTER_TALON_RETURNED` (9/7)
- `INFTABLE_INGO_TALKED_TO_ADULT_LINK` (9/10)
- `INFTABLE_RUTO_PLACED_ON_SWITCH` (20/0)
- `INFTABLE_RUTO_MET_FIRST_TIME` (20/1)
- `INFTABLE_RUTO_EXPLAINED_WHY_IN_JABU` (20/2)
- `INFTABLE_RUTO_LET_LINK_CARRY` (20/3)
- `INFTABLE_RUTO_BROUGHT_TO_SAPPHIRE_ROOM` (20/4)
- `INFTABLE_RUTO_HAS_SAPPHIRE` (20/5)
- `INFTABLE_RUTO_ABDUCTED` (20/6)
- `INFTABLE_RUTO_BROUGHT_BACK_TO_HOLES_ROOM` (20/7)
- `INFTABLE_HAS_DEKU_STICK_UPGRADE` (25/2)
- `INFTABLE_HAS_DEKU_NUT_UPGRADE` (25/3)
- `EVENTINF_INGO_RACE_HORSETYPE` (0/4)
- `EVENTINF_INGO_RACE_LOST_ONCE` (0/5)
- `EVENTINF_INGO_RACE_SECOND_RACE` (0/6)
- `EVENTINF_CUCCO_GAME_WON` (0/8)
- `EVENTINF_CUCCO_GAME_FINISHED` (0/10)
- `EVENTINF_MARATHON_ACTIVE` (1/0)
- `EVENTINF_HAGGLING_TOWNSFOLK_MESG_0` (2/0)
- `EVENTINF_HAGGLING_TOWNSFOLK_MESG_1` (2/1)
- `EVENTINF_HAGGLING_TOWNSFOLK_MESG_2` (2/2)
- `EVENTINF_HAGGLING_TOWNSFOLK_MESG_3` (2/3)
- `EVENTINF_HAGGLING_TOWNSFOLK_MESG_4` (2/4)
- `QUEST_HEART_PIECE_COUNT` (bit 28)
- `DUNGEON_BOSS_KEY` (bit 0)
- `DUNGEON_COMPASS` (bit 1)
- `DUNGEON_MAP` (bit 2)

Numbered placeholders without a name are in the JSON only.
