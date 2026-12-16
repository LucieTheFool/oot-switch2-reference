# 100% checklist: every item and location with its save key

Game version 1.1.1. Machine-readable: [../data/checklist.json](../data/checklist.json). Key layout and hashes: [save-format.md](save-format.md); 64-bit placement keys: [keys64.md](keys64.md); per-key meanings: [keys/](keys/index.md).
Confidence per row: confirmed / likely / guess; the evidence is one line each (in the JSON). Everything comes from saves and the game data tables; nothing was decompiled.

## Counts

339 rows: **305 count toward 100%** and 34 are quest steps that do not (Skulltula House rewards and the two trading sequences). Confidence: 59 confirmed, 280 likely, 0 guess.

| Category | Rows | Counts toward 100% | Confirmed | Likely |
|---|---|---|---|---|
| Heart Pieces | 36 | yes | 0 | 36 |
| Heart Containers | 8 | yes | 0 | 8 |
| Gold Skulltulas | 100 | yes | 15 | 85 |
| Songs | 13 | yes | 1 | 12 |
| Equipment (swords, shields, tunics, boots) | 12 | yes | 2 | 10 |
| Items | 27 | yes | 3 | 24 |
| Key item | 1 | yes | 0 | 1 |
| Masks (including the Zora and Gerudo masks, amiibo masks and the sales) | 13 | yes | 3 | 10 |
| Bottles and their quests | 8 | yes | 2 | 6 |
| Great Fairies | 6 | yes | 0 | 6 |
| Capacity upgrades (wallets, bags, quivers) | 14 | yes | 11 | 3 |
| Spiritual Stones and Medallions | 9 | yes | 0 | 9 |
| Dungeons | 12 | yes | 0 | 12 |
| Bosses | 10 | yes | 0 | 10 |
| Mini-bosses | 10 | yes | 1 | 9 |
| Side quests | 6 | yes | 1 | 5 |
| Big Poes | 10 | yes | 10 | 0 |
| Skulltula House rewards | 6 | no | 0 | 6 |
| Child trading sequence | 6 | no | 3 | 3 |
| Adult trading sequence | 22 | no | 0 | 22 |
| Magic beans planted | 10 | yes | 7 | 3 |

## How to read a row

- **Done when** is a rule over save keys. A plain name means the value is true (or above 0). `Key >= 1` is a counter test. `Step_X = Complete` is an Enum compared by the hash of the value name. `Key[3]` is one element of an array key. A hex number marked 64-bit is a placement key that is present in the save's 64-bit set. `(A OR B)` and `(A AND B)` combine keys; the JSON holds the same rule as data, plus every key with its hash, type and the repo page that describes it.
- **Saves** is how many of 12 save copies satisfy the rule. Six are late-game saves where all 305 counted rules are true; six are earlier (259 to 268 true). A rule that is true in all late saves and false in some earlier ones is not proof of meaning, but a rule that is false in a 100% save would be wrong; none is.
- Rows seen flipping in a diff are **confirmed**. Rows named by the game data, matched by elimination or inferred from ordering are **likely**.
- Most item keys are `IsGet.*` Bools: a pickup sets the flag and it stays true when the item is used up. A consumed trade item or sold mask is therefore tested as "flag true and stock count 0" (a `PouchData.<item>.StockNum` Int).
- Big Poes and bean patches use unnamed keys: an array of ten sold flags (hash `0x40772671`) and ten separate Bool hashes.

The [randomizer cross-reference](randomizer-crossref.md#tracker-checklist-gaps) indexes additional location types: ordinary chests, shop shelves, pots and rocks, entrances, and silver-rupee puzzle clears. Those are separate research leads, not extra requirements for this 100% checklist.

## Heart Pieces

| # | Name | Location | Done when | Confidence | Saves | Evidence |
|---|---|---|---|---|---|---|
| 1 | Kakariko Village | Kakariko Village | `Npc_Hylia_001_IsGetHeartPiece` | likely | 12/12 | The game data names this flag in its own heart-piece map marker for the area. |
| 2 | Graveyard | Graveyard | `GraveYard_DiggingHoleTour_Drop_HeartPiece` | likely | 12/12 | The game data names this flag in its own heart-piece map marker for the area. |
| 3 | Lon Lon Ranch | Lon Lon Ranch | `0x88358AF5B5300AA9` (64-bit) | likely | 12/12 | Placement flag matched to this location by area and by elimination among the area's heart pieces. |
| 4 | Gerudo Valley | Gerudo Valley | `0x7001F17C = true` | likely | 12/12 | Seen turning true when the chest was opened, and false in every earlier save. |
| 5 | Gerudo Valley | Gerudo Valley | `0xDFD66C63357CDEA7` (64-bit) | likely | 12/12 | Only heart-piece placement left in its area after the others were matched (elimination). |
| 6 | Lake Hylia | Lake Hylia | `MiniGame_Fishing_GetHeartPiece` | likely | 12/12 | The game data names this flag in its own heart-piece map marker for the area. |
| 7 | Hyrule Castle Town | Hyrule Castle Town | `SubEvent_FindRichard_GetHeartPiece` | likely | 12/12 | The game data names this flag in its own heart-piece map marker for the area. |
| 8 | Lost Woods | Lost Woods | `Minigame_SkullKidSession_IsGetHeartPiece` | likely | 12/12 | The game data names this flag in its own heart-piece map marker for the area. |
| 9 | Lost Woods | Lost Woods | `Npc_SkullKid_Child_IsGetHeartPiece` | likely | 12/12 | The game data names this flag in its own heart-piece map marker for the area. |
| 10 | Goron City | Goron City | `GoronLargePot_IsGetHeartPiece` | likely | 12/12 | The game data names this flag in its own heart-piece map marker for the area. |
| 11 | Death Mountain Crater | Death Mountain Crater | `0x8F5F3D3321AEB7CD` (64-bit) | likely | 12/12 | Chest object id from a public MIT-licensed location list; the key name is built from that id and is present in all 12 saves, but its flip was not watched. |
| 12 | Kakariko Village | Kakariko Village | `0xF8C7601DA7DD887E` (64-bit) | likely | 12/12 | Chest object id from a public MIT-licensed location list; the key name is built from that id and is present in all 12 saves, but its flip was not watched. |
| 13 | Hyrule Castle Town | Hyrule Castle Town | `MiniGame_BombchuBowling_ClearThirdTime` | likely | 12/12 | The game data names this flag in its own heart-piece map marker for the area. |
| 14 | Zora's River | Zora's River | `0x9EFABD5B0516C341` (64-bit) | likely | 12/12 | Chest object id from a public MIT-licensed location list; the key name is built from that id and is present in all 12 saves, but its flip was not watched. |
| 15 | Zora's River | Zora's River | `0x3A23B59EAEDC0510` (64-bit) | likely | 12/12 | Chest object id from a public MIT-licensed location list; the key name is built from that id and is present in all 12 saves, but its flip was not watched. |
| 16 | Zora's Domain | Zora's Domain | `IsTreasureBoxOpen.3130048366421939233` | likely | 12/12 | Chest object id from a public MIT-licensed location list; the key name is built from that id and is present in all 12 saves, but its flip was not watched. Earlier notes called this chest key absent; it is present (true) in all 12 saves. |
| 17 | Graveyard | Graveyard | `0x1DF0DBF50C1732B7` (64-bit) | likely | 12/12 | Only heart-piece placement left in its area after the others were matched (elimination). |
| 18 | Kakariko Village | Kakariko Village | `0xB9D0070B468F26D2` (64-bit) | likely | 12/12 | Chest object id from a public MIT-licensed location list; the key name is built from that id and is present in all 12 saves, but its flip was not watched. |
| 19 | Graveyard | Graveyard | `UnderTheGrave_DampeRace_HeartGeted` | likely | 12/12 | The flag name matches the activity that gives the piece; set in saves that did it. |
| 20 | Kakariko Village | Kakariko Village | `(KakarikoVillage_IsAfterSave_Npc_Hylia_025 OR KakarikoVillage_GatheringTokenGold_GetReward50)` | likely | 12/12 | The game data names this flag in its own heart-piece map marker for the area. Either the village save-point flag or the 50-token reward counts; the reward is this same piece. |
| 21 | Lake Hylia | Lake Hylia | `0xBAEC91D6ED8DD96B` (64-bit) | likely | 12/12 | Placement flag matched to this location by area and by elimination among the area's heart pieces. |
| 22 | Lake Hylia | Lake Hylia | `Npc_Hylia_045_HasDived` | likely | 12/12 | The game data names this flag in its own heart-piece map marker for the area. |
| 23 | Death Mountain Trail | Death Mountain Trail | `0x09ECB6A0150FEE97` (64-bit) | likely | 12/12 | Only heart-piece placement left in its area after the others were matched (elimination). |
| 24 | Death Mountain Crater | Death Mountain Crater | `0x0A564328FAF93C71` (64-bit) | likely | 12/12 | Chest object id from a public MIT-licensed location list; the key name is built from that id and is present in all 12 saves, but its flip was not watched. |
| 25 | Zora's Fountain | Zora's Fountain | `0xAC2E26B5EC7DA3A2` (64-bit) | likely | 12/12 | Chest object id from a public MIT-licensed location list; the key name is built from that id and is present in all 12 saves, but its flip was not watched. |
| 26 | Zora's Fountain | Zora's Fountain | `0x6F736FC80F7B0ACA` (64-bit) | likely | 12/12 | Chest object id from a public MIT-licensed location list; the key name is built from that id and is present in all 12 saves, but its flip was not watched. |
| 27 | Zora's River | Zora's River | `MiniGame_FrogTenors_StormSong` | likely | 12/12 | The game data names this flag in its own heart-piece map marker for the area. |
| 28 | Zora's River | Zora's River | `MiniGame_FrogTenors_InsectRepellent` | likely | 12/12 | The game data names this flag in its own heart-piece map marker for the area. |
| 29 | Hyrule Castle Town | Hyrule Castle Town | `MiniGame_ChoiceTreasure_IsClear` | likely | 12/12 | The game data names this flag in its own heart-piece map marker for the area. |
| 30 | Gerudo Fortress | Gerudo Fortress | `IsTreasureBoxOpen.12343753510713797715` | likely | 12/12 | Chest object id from a public MIT-licensed location list; the key name is built from that id and is present in all 12 saves, but its flip was not watched. Earlier notes called this chest key absent; it is present (true) in all 12 saves. |
| 31 | Gerudo Fortress | Gerudo Fortress | `MiniGame_HorsebackArchery_GotaHeart` | likely | 12/12 | The game data names this flag in its own heart-piece map marker for the area. |
| 32 | Desert Colossus | Desert Colossus | `0x92FEAB9A9810C619` (64-bit) | likely | 6/12 | Only heart-piece placement left in its area after the others were matched (elimination). |
| 33 | Graveyard | Graveyard | `IsTreasureBoxOpen.9622128545943056087` | likely | 12/12 | Chest object id from a public MIT-licensed location list; the key name is built from that id and is present in all 12 saves, but its flip was not watched. Earlier notes called this chest key absent; it is present (true) in all 12 saves. |
| 34 | Hyrule Field (new in remake) | Hyrule Field | `HyruleField_Enemy_Scrub_Business_HeartPiece_01` | likely | 12/12 | The game data names this flag in its own heart-piece map marker for the area. |
| 35 | Hyrule Field (near Gerudo Valley) (new in remake) | Hyrule Field (near Gerudo Valley) | `IsTreasureBoxOpen.2967378296224661060` | likely | 12/12 | Chest object id from a public MIT-licensed location list; the key name is built from that id and is present in all 12 saves, but its flip was not watched. Earlier notes called this chest key absent; it is present (true) in all 12 saves. |
| 36 | Death Mountain Crater (new in remake) | Death Mountain Crater | `DeathMountain_Enemy_Scrub_Business_HeartPiece_01` | likely | 12/12 | The game data names this flag in its own heart-piece map marker for the area. |

## Heart Containers

| # | Name | Location | Done when | Confidence | Saves | Evidence |
|---|---|---|---|---|---|---|
| 1 | Heart Container (Gohma) | Great Deku Tree | `(64-bit flag 0xF914FA367471A3E3 set OR InsideTheDekuTree_Heart_Container_Obtained)` | likely | 12/12 | Placement id from a public MIT-licensed location list, with the boss kill counter as a fallback; both agree with the boss order in saves. |
| 2 | Heart Container (King Dodongo) | Dodongo's Cavern | `(64-bit flag 0x5262CEA56C53554D set OR DefeatedEnemyNum.Enemy_DungeonBoss_Dodongo >= 1)` | likely | 12/12 | Placement id from a public MIT-licensed location list, with the boss kill counter as a fallback; both agree with the boss order in saves. |
| 3 | Heart Container (Barinade) | Lord Jabu-Jabu's Belly | `(64-bit flag 0xF45F5319D88E7AC7 set OR DefeatedEnemyNum.Enemy_DungeonBoss_Barinade >= 1)` | likely | 12/12 | Placement id from a public MIT-licensed location list, with the boss kill counter as a fallback; both agree with the boss order in saves. |
| 4 | Heart Container (Phantom Ganon) | Forest Temple | `(64-bit flag 0xFF11593A22778E7E set OR DefeatedEnemyNum.Enemy_DungeonBoss_PhantomGanon >= 1)` | likely | 12/12 | Placement id from a public MIT-licensed location list, with the boss kill counter as a fallback; both agree with the boss order in saves. |
| 5 | Heart Container (Volvagia) | Fire Temple | `(64-bit flag 0x8389CAFB1277D318 set OR DefeatedEnemyNum.Enemy_DungeonBoss_Volvagia >= 1)` | likely | 12/12 | Placement id from a public MIT-licensed location list, with the boss kill counter as a fallback; both agree with the boss order in saves. |
| 6 | Heart Container (Morpha) | Water Temple | `(64-bit flag 0xC835E1D03656BF46 set OR DefeatedEnemyNum.Enemy_DungeonBoss_Morpha >= 1)` | likely | 12/12 | Placement id from a public MIT-licensed location list, with the boss kill counter as a fallback; both agree with the boss order in saves. |
| 7 | Heart Container (Bongo) | Shadow Temple | `(64-bit flag 0xF43CCB260F5576DC set OR DefeatedEnemyNum.Enemy_DungeonBoss_BongoBongo >= 1)` | likely | 11/12 | Placement id from a public MIT-licensed location list, with the boss kill counter as a fallback; both agree with the boss order in saves. |
| 8 | Heart Container (Twinrova) | Spirit Temple | `(64-bit flag 0x41811F125B1EEDD5 set OR DefeatedEnemyNum.Enemy_DungeonBoss_Twinrova >= 1)` | likely | 6/12 | Placement id from a public MIT-licensed location list, with the boss kill counter as a fallback; both agree with the boss order in saves. |

## Gold Skulltulas

Placement keys are 64-bit; all 100 are catalogued in [keys64.md](keys64.md). The area is the checklist chapter.

| # | Name | Location | Done when | Confidence | Saves | Evidence |
|---|---|---|---|---|---|---|
| 1 | Great Deku Tree | Great Deku Tree | `0xBCE05898CE61F1C0` (64-bit) | confirmed | 12/12 | The 64-bit placement flag was seen set at the moment this Skulltula was collected. |
| 2 | Great Deku Tree | Great Deku Tree | `0xDF73F3739CEF466B` (64-bit) | confirmed | 12/12 | The 64-bit placement flag was seen set at the moment this Skulltula was collected. |
| 3 | Great Deku Tree | Great Deku Tree | `0xFAD8931A0011E1D4` (64-bit) | confirmed | 12/12 | The 64-bit placement flag was seen set at the moment this Skulltula was collected. |
| 4 | Great Deku Tree | Great Deku Tree | `0xF2E27D6A27026ACF` (64-bit) | confirmed | 12/12 | The 64-bit placement flag was seen set at the moment this Skulltula was collected. |
| 5 | Hyrule Castle Town | Hyrule Castle Town | `0x7C1A05315F83C34D` (64-bit) | likely | 12/12 | Only unassigned Skulltula placement left in its area after the others were identified; matched by elimination. |
| 6 | Hyrule Castle | Hyrule Castle | `0x22C0F7DFF5EBB86D` (64-bit) | confirmed | 12/12 | The 64-bit placement flag was seen set at the moment this Skulltula was collected. |
| 7 | Kakariko Village | Kakariko Village | `0xC3C68D0AC4B85831` (64-bit) | confirmed | 12/12 | The 64-bit placement flag was seen set at the moment this Skulltula was collected. |
| 8 | Kakariko Village | Kakariko Village | `0xD4883A16973B1D06` (64-bit) | confirmed | 12/12 | The 64-bit placement flag was seen set at the moment this Skulltula was collected. |
| 9 | Kakariko Village | Kakariko Village | `0x6A8D9B2373D08FCB` (64-bit) | confirmed | 12/12 | The 64-bit placement flag was seen set at the moment this Skulltula was collected. |
| 10 | Kakariko Village | Kakariko Village | `0xD1CEF51CF294FB86` (64-bit) | confirmed | 12/12 | The 64-bit placement flag was seen set at the moment this Skulltula was collected. |
| 11 | Graveyard | Graveyard | `0xE91F6BE796358FFC` (64-bit) | likely | 12/12 | Only unassigned Skulltula placement left in its area after the others were identified; matched by elimination. |
| 12 | Kakariko Village | Kakariko Village | `0xA1632E322C612B97` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 13 | Lon Lon Ranch | Lon Lon Ranch | `0x04BE4A8FF29F2099` (64-bit) | confirmed | 12/12 | The 64-bit placement flag was seen set at the moment this Skulltula was collected. |
| 14 | Lake Hylia | Lake Hylia | `0x61576BEFD16C499A` (64-bit) | likely | 12/12 | Only unassigned Skulltula placement left in its area after the others were identified; matched by elimination. |
| 15 | Gerudo Valley | Gerudo Valley | `0x738F5746CC517702` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 16 | Kokiri Forest | Kokiri Forest | `0xECDC46B409ED7D38` (64-bit) | confirmed | 12/12 | The 64-bit placement flag was seen set at the moment this Skulltula was collected. |
| 17 | Lost Woods | Lost Woods | `0x8186BCB07D6C2CF9` (64-bit) | confirmed | 12/12 | The 64-bit placement flag was seen set at the moment this Skulltula was collected. |
| 18 | Lost Woods | Lost Woods | `0xF6FA6EF0CA152948` (64-bit) | confirmed | 12/12 | The 64-bit placement flag was seen set at the moment this Skulltula was collected. |
| 19 | Kokiri Forest | Kokiri Forest | `0x858F5000AD57B2CC` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 20 | Death Mountain Trail | Death Mountain Trail | `0xF1D32C06612DA232` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 21 | Dodongo's Cavern | Dodongo's Cavern | `0x758CE7B4868447FB` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 22 | Dodongo's Cavern | Dodongo's Cavern | `0x10434342A3917EBD` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 23 | Dodongo's Cavern | Dodongo's Cavern | `0x3F5B150F16D84603` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 24 | Dodongo's Cavern | Dodongo's Cavern | `0xBDFE13C37F356829` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 25 | Death Mountain Crater | Death Mountain Crater | `0xFCD7F04DCF755E8E` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 26 | Death Mountain Trail | Death Mountain Trail | `0x04E03AC27985E328` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 27 | Goron City | Goron City | `0x07E6E21142CC54DB` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 28 | Zora's River | Zora's River | `0xABAD0E9F0D471156` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 29 | Zora's River | Zora's River | `0x78AE4FD90B3CFAAA` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 30 | Zora's Fountain | Zora's Fountain | `0xF0DAC245E2FC448E` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 31 | Lord Jabu-Jabu's Belly | Lord Jabu-Jabu's Belly | `0x9FC92497F014DBD5` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 32 | Lord Jabu-Jabu's Belly | Lord Jabu-Jabu's Belly | `0xC03F282FF60942B6` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 33 | Lord Jabu-Jabu's Belly | Lord Jabu-Jabu's Belly | `0x9C95FD41B89C058A` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 34 | Lord Jabu-Jabu's Belly | Lord Jabu-Jabu's Belly | `0xDDD260AFB6F2989A` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 35 | Zora's Fountain | Zora's Fountain | `0x63446D12663DAA83` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 36 | Lake Hylia | Lake Hylia | `0xC1858A4FCD84A28E` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 37 | Lon Lon Ranch | Lon Lon Ranch | `0xDC8113831C56B194` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 38 | Lon Lon Ranch | Lon Lon Ranch | `0x25E6072D4DF023B3` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 39 | Hyrule Field | Hyrule Field | `0xA6A4E87DA18FA678` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 40 | Gerudo Valley | Gerudo Valley | `0xD3D86D3D6988ED8C` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 41 | Graveyard | Graveyard | `0x032F42F523BE6425` (64-bit) | likely | 12/12 | Only unassigned Skulltula placement left in its area after the others were identified; matched by elimination. |
| 42 | Hyrule Field | Hyrule Field | `0x1E38E8D23596EECF` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 43 | Hyrule Castle (outside Ganon's Castle) | Hyrule Castle (outside Ganon's Castle) | `0x4E13CC311CD04DF4` (64-bit) | likely | 12/12 | Only unassigned Skulltula placement left in its area after the others were identified; matched by elimination. |
| 44 | Kokiri Forest | Kokiri Forest | `0x62C340F0B876C195` (64-bit) | confirmed | 12/12 | The 64-bit placement flag was seen set at the moment this Skulltula was collected. |
| 45 | Lost Woods | Lost Woods | `0x3C2B585AC5C0443E` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 46 | Sacred Forest Meadow | Sacred Forest Meadow | `0xC8DB3346F78EA31B` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 47 | Forest Temple | Forest Temple | `0x99CA89963485DF11` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 48 | Forest Temple | Forest Temple | `0xF46B1710ED0620D1` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 49 | Forest Temple | Forest Temple | `0x984021BC20419EBE` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 50 | Forest Temple | Forest Temple | `0x2AA39F00AAA2D331` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 51 | Forest Temple | Forest Temple | `0x1BF5F0176EF03BDA` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 52 | Dodongo's Cavern | Dodongo's Cavern | `0x0D53E429A1EF383D` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 53 | Goron City | Goron City | `0xFBBC2D490276C68E` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 54 | Death Mountain Crater | Death Mountain Crater | `0x58C75BADF059CA54` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 55 | Fire Temple | Fire Temple | `0x5E3AE6A7CF3AC292` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 56 | Fire Temple | Fire Temple | `0xB0F77B17CFB37458` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 57 | Fire Temple | Fire Temple | `0xCC175A90E0014905` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 58 | Fire Temple | Fire Temple | `0x4D1B7E35CA0C6484` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 59 | Fire Temple | Fire Temple | `0x7F498ADA1C2E9C7A` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 60 | Death Mountain Trail | Death Mountain Trail | `0x0B8E43ABFA0B5F86` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 61 | Death Mountain Trail | Death Mountain Trail | `0xF5359B24FC86AC22` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 62 | Zora's River | Zora's River | `0x97824C2FFEAA877C` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 63 | Zora's Domain | Zora's Domain | `0x853B892663C0215D` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 64 | Ice Cavern | Ice Cavern | `0x63701A2CF70B201C` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 65 | Ice Cavern | Ice Cavern | `0xCDB49F5D0A67FCF6` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 66 | Ice Cavern | Ice Cavern | `0x165FC0BC0ACA1F6C` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 67 | Gerudo Valley | Gerudo Valley | `0xA017CE09904C2DCE` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 68 | Lake Hylia (Lakeside Laboratory) | Lake Hylia (Lakeside Laboratory) | `0x6689BDEBC95368EB` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 69 | Water Temple | Water Temple | `0xD731EA6A04D0FD01` (64-bit) | likely | 6/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 70 | Water Temple | Water Temple | `0xA0973706F6415ECD` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 71 | Water Temple | Water Temple | `0x02974596F92CF377` (64-bit) | likely | 6/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 72 | Water Temple | Water Temple | `0xE03A2965DF9F7B30` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 73 | Water Temple | Water Temple | `0x3D0DE5ADAEB73CC9` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 74 | Lake Hylia | Lake Hylia | `0x0AF4D6F063D3AE9F` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 75 | Hyrule Castle | Hyrule Castle | `0x7F28485FA5D3688F` (64-bit) | confirmed | 12/12 | The 64-bit placement flag was seen set at the moment this Skulltula was collected. |
| 76 | Bottom of the Well | Bottom of the Well | `0x35FB354FAC262D36` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 77 | Bottom of the Well | Bottom of the Well | `0xA8D6182A5C956E16` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 78 | Bottom of the Well | Bottom of the Well | `0x6789388E9FB9C92C` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 79 | Shadow Temple | Shadow Temple | `0xEAFE60E592E9A3FB` (64-bit) | likely | 11/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 80 | Shadow Temple | Shadow Temple | `0xD23A7A2C9ECED9CE` (64-bit) | likely | 11/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 81 | Shadow Temple | Shadow Temple | `0xD7FFBE169189E50D` (64-bit) | likely | 11/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 82 | Shadow Temple | Shadow Temple | `0x7A74BC651F9FE024` (64-bit) | likely | 11/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 83 | Shadow Temple | Shadow Temple | `0x8E87908CB035E950` (64-bit) | likely | 11/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 84 | Gerudo Valley | Gerudo Valley | `0xBC85EFCA2B222CD9` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 85 | Gerudo Fortress | Gerudo Fortress | `0x81ED4ED76699E3D8` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 86 | Haunted Wasteland (Mirage Desert) | Haunted Wasteland (Mirage Desert) | `0xCEED596F17934971` (64-bit) | likely | 6/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 87 | Desert Colossus | Desert Colossus | `0xD0F7E5FFA76BA288` (64-bit) | likely | 6/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 88 | Desert Colossus | Desert Colossus | `0x0341F2C03598C861` (64-bit) | likely | 6/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 89 | Gerudo Fortress | Gerudo Fortress | `0xB4ECE769E6F3A206` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 90 | Desert Colossus | Desert Colossus | `0x9AE3D0AC392E6CDA` (64-bit) | likely | 6/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 91 | Spirit Temple | Spirit Temple | `0x9222E742B73D3D2C` (64-bit) | likely | 6/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 92 | Spirit Temple | Spirit Temple | `0x8C8BB95471D20D02` (64-bit) | likely | 6/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 93 | Spirit Temple | Spirit Temple | `0xB3D9F353599EEA53` (64-bit) | likely | 6/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 94 | Spirit Temple | Spirit Temple | `0x70B0FCA66CA4808A` (64-bit) | likely | 6/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 95 | Spirit Temple | Spirit Temple | `0x4696B2730DE0516C` (64-bit) | likely | 6/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 96 | Kakariko Village | Kakariko Village | `0x2DF265292516BDF0` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 97 | Zora's River | Zora's River | `0x8325FEA55EDFBE97` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 98 | Lake Hylia | Lake Hylia | `0x781E0DE8EED42373` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 99 | Hyrule Field | Hyrule Field | `0x7D8EC14BDD1F6341` (64-bit) | likely | 12/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |
| 100 | Zora's Fountain | Zora's Fountain | `0x845BA51DC18C855E` (64-bit) | likely | 6/12 | Placement id matched to an entry of a public MIT-licensed location list, paired with this number by area and description. |

## Songs

| # | Name | Done when | Confidence | Saves | Evidence |
|---|---|---|---|---|---|
| 1 | Zelda's Lullaby | `IsGet.Item_Melody_ZeldaLullaby` | likely | 12/12 | Flag name in the game data tables names the song. |
| 2 | Sun's Song | `IsGet.Item_Melody_SunSong` | likely | 12/12 | Flag name in the game data tables names the song. |
| 3 | Epona's Song | `IsGet.Item_Melody_EponaSong` | likely | 12/12 | Flag name in the game data tables names the song. |
| 4 | Saria's Song | `IsGet.Item_Melody_SariaSong` | likely | 12/12 | Flag name in the game data tables names the song. |
| 5 | Song of Time | `IsGet.Item_Melody_TimeSong` | likely | 12/12 | Flag name in the game data tables names the song. |
| 6 | Song of Storms | `IsGet.Item_Melody_StormSong` | likely | 12/12 | Flag name in the game data tables names the song. |
| 7 | Minuet of Forest | `IsGet.Item_Melody_ForestMinuet` | likely | 12/12 | Flag name in the game data tables names the song. |
| 8 | Prelude of Light | `IsGet.Item_Melody_LightPrelude` | confirmed | 12/12 | Seen set together with the song-learning cutscene flags in a save diff. |
| 9 | Bolero of Fire | `IsGet.Item_Melody_FireBolero` | likely | 12/12 | Flag name in the game data tables names the song. |
| 10 | Serenade of Water | `IsGet.Item_Melody_WaterSerenade` | likely | 12/12 | Flag name in the game data tables names the song. |
| 11 | Nocturne of Shadow | `IsGet.Item_Melody_ShadowNocturne` | likely | 12/12 | Flag name in the game data tables names the song. |
| 12 | Requiem of Spirit | `IsGet.Item_Melody_SpiritRequiem` | likely | 6/12 | Flag name in the game data tables names the song. |
| 13 | Scarecrow's Song | `IsGet.Item_Melody_ScarecrowSong` | likely | 12/12 | Flag name in the game data tables names the song. |

## Equipment (swords, shields, tunics, boots)

| # | Name | Done when | Confidence | Saves | Evidence |
|---|---|---|---|---|---|
| 1 | Kokiri Sword | `IsGet.Weapon_Sword_Kokiri` | confirmed | 12/12 | Seen turning true in a labelled save snapshot taken right after getting it. |
| 2 | Master Sword | `IsGet.Weapon_Sword_Master` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 3 | Giant's Knife | `IsGet.Weapon_Sword_Giant` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 4 | Biggoron's Sword | `IsGet.Weapon_Sword_Biggoron` | likely | 6/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 5 | Deku Shield | `IsGet.Weapon_Shield_Deku` | confirmed | 12/12 | Seen turning true in a labelled save snapshot taken right after getting it. |
| 6 | Hylian Shield | `IsGet.Weapon_Shield_Hylian` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 7 | Mirror Shield | `IsGet.Weapon_Shield_Mirror` | likely | 6/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 8 | Kokiri Tunic (Hero's Clothes) | `always (starting item)` | likely | 12/12 | Starting outfit; the owned flag is true in every save. |
| 9 | Goron Tunic | `IsGet.Armor_Adult_Goron` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 10 | Zora Tunic | `IsGet.Armor_Adult_Zora` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 11 | Iron Boots | `IsGet.Armor_Adult_HeavyBoot` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 12 | Hover Boots | `IsGet.Armor_Adult_HoverBoot` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |

## Items

| # | Name | Done when | Confidence | Saves | Evidence |
|---|---|---|---|---|---|
| 1 | Fairy Slingshot | `IsGet.Weapon_Range_SlingShot` | confirmed | 12/12 | Seen turning true in a labelled save snapshot taken right after getting it. |
| 2 | Fairy Bow | `IsGet.Weapon_Range_Bow` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 3 | Fire Arrow | `IsGet.Item_Arrow_Fire` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 4 | Ice Arrow | `IsGet.Item_Arrow_Ice` | likely | 6/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 5 | Light Arrow | `IsGet.Item_Arrow_Light` | likely | 6/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 6 | Boomerang | `IsGet.Item_Boomerang` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 7 | Hookshot | `IsGet.Item_Hookshot` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 8 | Longshot | `IsGet.Item_Longshot` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 9 | Megaton Hammer | `IsGet.Item_Hammer` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 10 | Goron's Bracelet | `IsGet.Armor_Child_Gauntlet_Goron` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 11 | Silver Gauntlets | `IsGet.Armor_Adult_Gauntlet_Silver` | likely | 6/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 12 | Golden Gauntlets | `IsGet.Armor_Adult_Gauntlet_Gold` | likely | 6/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 13 | Bomb Bag | `IsGet.Item_BombBag_Small` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 14 | Bombchus | `IsGet.Item_Bombchu` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 15 | Deku Sticks | `IsGet.Item_DekuStick` | confirmed | 12/12 | Seen turning true in a labelled save snapshot taken right after getting it. |
| 16 | Deku Nuts | `IsGet.Item_DekuNut` | confirmed | 12/12 | Seen turning true in a labelled save snapshot taken right after getting it. |
| 17 | Din's Fire | `IsGet.Item_DinFire` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 18 | Farore's Wind | `IsGet.Item_FaroreWind` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 19 | Nayru's Love | `IsGet.Item_NayruLove` | likely | 6/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 20 | Double Magic | `IsGet.Item_FairyBless_MPDouble` | likely | 12/12 | The Death Mountain Crater fountain event gives this blessing (per a public MIT-licensed location list); the flag name matches. |
| 21 | Lenses of Truth | `IsGet.Armor_GlassTruth` | likely | 12/12 | Flag name matches; the Shadow Temple quest enum has steps named for getting the lens. |
| 22 | Silver Scale | `IsGet.Item_Scale_Silver` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 23 | Golden Scale | `IsGet.Item_Scale_Gold` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 24 | Echo Gem | `IsGet.Item_AgonyStone` | likely | 12/12 | The remake row reuses the old Stone of Agony flag name; the village token-guide flags mention the same item. |
| 25 | Fairy Ocarina | `IsGet.Item_Ocarina_Fairy` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 26 | Ocarina of Time | `IsGet.Item_Ocarina_Time` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 27 | Magic Bean | `IsGet.Item_MagicBean` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |

## Key item

| # | Name | Done when | Confidence | Saves | Evidence |
|---|---|---|---|---|---|
| 1 | Gerudo Membership Card | `IsGet.Item_Token_Gerudo` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |

## Masks (including the Zora and Gerudo masks, amiibo masks and the sales)

| # | Name | Done when | Confidence | Saves | Evidence |
|---|---|---|---|---|---|
| 1 | Keaton Mask | `IsGet.Armor_Child_Mask_Keaton` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 2 | Skull Mask | `IsGet.Armor_Child_Mask_Skull` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 3 | Spooky Mask | `IsGet.Armor_Child_Mask_Spooky` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 4 | Bunny Hood | `IsGet.Armor_Child_Mask_Bunny` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 5 | Mask of Truth | `IsGet.Armor_Child_Mask_Truth` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 6 | Keaton Mask sold | `(IsGet.Armor_Child_Mask_Keaton AND PouchData.Armor_Child_Mask_Keaton.StockNum = 0)` | confirmed | 12/12 | Seen: stock count went 1 to 0 at the moment of the sale to the gate guard. |
| 7 | Skull Mask sold | `(IsGet.Armor_Child_Mask_Skull AND PouchData.Armor_Child_Mask_Skull.StockNum = 0)` | confirmed | 12/12 | Seen: stock count went 1 to 0 at the sale to the Skull Kid. |
| 8 | Spooky Mask sold | `(IsGet.Armor_Child_Mask_Spooky AND PouchData.Armor_Child_Mask_Spooky.StockNum = 0)` | confirmed | 12/12 | Seen: stock count went 1 to 0 at the sale to the boy in the graveyard. |
| 9 | Bunny Hood sold | `IsAfterSell_Mask_Bunny` | likely | 12/12 | The "after sell" flag is true with stock 0 and the mask quest complete in later saves; the sale itself was not diffed. |
| 10 | Zora Mask | `(IsGet.Armor_Child_Mask_Truth OR IsGet.Armor_Child_Mask_Zora)` | likely | 12/12 | In the remake the shop hands this out once the Mask of Truth is held; done when that quest is complete or the mask flag was ever set. |
| 11 | Gerudo Mask | `(IsGet.Armor_Child_Mask_Truth OR IsGet.Armor_Child_Mask_Gerudo)` | likely | 12/12 | In the remake the shop hands this out once the Mask of Truth is held; done when that quest is complete or the mask flag was ever set. |
| 12 | Fairy-Kid Mask (Young Link amiibo) | `IsGet.Armor_Child_Mask_Amiibo0` | likely | 6/12 | Writing this flag in a live test put the amiibo mask into the inventory; not earned in normal play. |
| 13 | Princess Mask (Young Zelda amiibo) | `IsGet.Armor_Child_Mask_Amiibo1` | likely | 6/12 | Writing this flag in a live test put the amiibo mask into the inventory; not earned in normal play. |

## Bottles and their quests

| # | Name | Done when | Confidence | Saves | Evidence |
|---|---|---|---|---|---|
| 1 | Potion Shop bottle (new in remake) | `Market_Item_Bottle_TutorialEvent_Cleared` | likely | 12/12 | Flag name says the market bottle tutorial event was cleared. |
| 2 | Cucco Lady bottle | `MiniGame_CatchCucco_IsCompleted` | likely | 12/12 | Flag name says the Kakariko Cucco-pen game is complete; an earlier row used the Lon Lon game flag by mistake. |
| 3 | Lon Lon Milk bottle (Talon) | `IsClear_Minigame_FindOutCucco` | confirmed | 12/12 | Seen turning true when the bottle was won from Talon. |
| 4 | Ruto's Letter bottle | `IsGet.Item_Bottle_Letter` | likely | 12/12 | Flag name matches; set in saves that hold the letter bottle. |
| 5 | Poe Collector bottle | `Step_SubEvent_GhostShop = Complete` | confirmed | 12/12 | Seen in a diff: the quest step stayed in progress while Poes were sold and flipped to Complete when the bottle came. |
| 6 | Ruto's Letter shown to King Zora | `(Get_StoneOfWater_TalkedZoraAboutRutoLetter OR HavePlayedEvent.Get_StoneOfWater_JabuJabuEat)` | likely | 12/12 | Flag name says the Zora was told about the letter; the flip itself was not watched (it was still false in saves where the letter was already picked up). |
| 7 | All seven Cuccos returned | `(MiniGame_CatchCucco_IsCompleted OR at least 7 of (MiniGame_CatchCucco_PutsInFence[0], MiniGame_CatchCucco_PutsInFence[1], MiniGame_CatchCucco_PutsInFence[2], MiniGame_CatchCucco_PutsInFence[3], MiniGame_CatchCucco_PutsInFence[4], MiniGame_CatchCucco_PutsInFence[5], MiniGame_CatchCucco_PutsInFence[6]))` | likely | 12/12 | Seven-element fence array is all true while the Cuccos are penned; it resets after the bottle is given, so the row also accepts the complete flag. |
| 8 | Five Big Poes sold | `GhostShop_CouponNum >= 500` | likely | 12/12 | Sale-points counter is 100 per Poe (1000 with all ten sold); 500 stands for five Poes. |

## Great Fairies

| # | Name | Done when | Confidence | Saves | Evidence |
|---|---|---|---|---|---|
| 1 | Death Mountain summit: Magic Meter + Din's Fire | `(HavePlayedEvent.Dm_FairyFountain_Din OR IsGet.Item_DinFire)` | likely | 12/12 | Fountain cutscene flag, or the blessing it gives being owned; names match the fountain. |
| 2 | Hyrule Castle grounds (child): Enhanced (charged) Spin Attack | `(HavePlayedEvent.Dm_FairyFountain_Power OR IsGet.Item_FairyBless_MP)` | likely | 12/12 | Fountain cutscene flag, or the blessing it gives being owned; names match the fountain. |
| 3 | Zora's Fountain: Farore's Wind | `(HavePlayedEvent.Dm_FairyFountain_Frore OR IsGet.Item_FaroreWind)` | likely | 12/12 | Fountain cutscene flag, or the blessing it gives being owned; names match the fountain. |
| 4 | Death Mountain Crater: Double Magic | `(HavePlayedEvent.Dm_FairyFountain_Wisdom OR IsGet.Item_FairyBless_MPDouble)` | likely | 12/12 | Fountain cutscene flag, or the blessing it gives being owned; names match the fountain. |
| 5 | Desert Colossus: Nayru's Love | `(HavePlayedEvent.Dm_FairyFountain_Nayru OR IsGet.Item_NayruLove)` | likely | 6/12 | Fountain cutscene flag, or the blessing it gives being owned; names match the fountain. |
| 6 | Outside Ganon's Castle (adult): Double Defense (halved damage) | `(HavePlayedEvent.Dm_FairyFountain_Courage OR IsGet.Item_FairyBless_DefenseDouble)` | likely | 6/12 | Fountain cutscene flag, or the blessing it gives being owned; names match the fountain. |

## Capacity upgrades (wallets, bags, quivers)

| # | Name | Done when | Confidence | Saves | Evidence |
|---|---|---|---|---|---|
| 1 | Kokiri Wallet | `always (starting item)` | likely | 12/12 | Starting wallet; nothing to detect. |
| 2 | Adult's Wallet | `IsGet.Item_Wallet_Medium` | likely | 12/12 | Flag name matches the wallet tier. |
| 3 | Giant's Wallet | `IsGet.Item_Wallet_Large` | likely | 12/12 | Flag name matches the wallet tier. |
| 4 | Bomb Bag | `IsGet.Item_BombBag_Small` | confirmed | 12/12 | Seen flipping at the pickup in a change log. |
| 5 | Bigger Bomb Bag | `IsGet.Item_BombBag_Medium` | confirmed | 12/12 | Seen flipping at the pickup in a change log. |
| 6 | Biggest Bomb Bag | `IsGet.Item_BombBag_Large` | confirmed | 12/12 | Seen flipping at the pickup in a change log. |
| 7 | Bigger Deku Seed Bag | `IsGet.Item_BulletBag_Medium` | confirmed | 12/12 | Seen flipping at the pickup in a change log. |
| 8 | Biggest Deku Seed Bag | `IsGet.Item_BulletBag_Large` | confirmed | 12/12 | Seen flipping at the pickup in a change log. |
| 9 | Bigger Quiver | `IsGet.Item_Quiver_Medium` | confirmed | 12/12 | Seen flipping at the pickup in a change log. |
| 10 | Biggest Quiver | `IsGet.Item_Quiver_Large` | confirmed | 12/12 | Seen flipping at the pickup in a change log. |
| 11 | Deku Stick capacity 20 | `IsGet.Item_StickBag_Medium` | confirmed | 12/12 | Seen flipping at the pickup in a change log. |
| 12 | Deku Stick capacity 30 | `IsGet.Item_StickBag_Large` | confirmed | 12/12 | Seen flipping at the pickup in a change log. |
| 13 | Deku Nut capacity 30 | `IsGet.Item_NutBag_Medium` | confirmed | 12/12 | Seen flipping at the pickup in a change log. |
| 14 | Deku Nut capacity 40 | `IsGet.Item_NutBag_Large` | confirmed | 12/12 | Seen flipping at the pickup in a change log. |

## Spiritual Stones and Medallions

| # | Name | Done when | Confidence | Saves | Evidence |
|---|---|---|---|---|---|
| 1 | Kokiri's Emerald | `IsGet.Item_Stone_Forest` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 2 | Goron's Ruby | `IsGet.Item_Stone_Fire` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 3 | Zora's Sapphire | `IsGet.Item_Stone_Water` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 4 | Light Medallion | `IsGet.Item_Medal_Light` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 5 | Forest Medallion | `IsGet.Item_Medal_Forest` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 6 | Fire Medallion | `IsGet.Item_Medal_Fire` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 7 | Water Medallion | `IsGet.Item_Medal_Water` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 8 | Shadow Medallion | `IsGet.Item_Medal_Shadow` | likely | 11/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 9 | Spirit Medallion | `IsGet.Item_Medal_Spirit` | likely | 6/12 | Flag name in the game data tables names the item; true in saves that hold it. |

## Dungeons

| # | Name | Done when | Confidence | Saves | Evidence |
|---|---|---|---|---|---|
| 1 | Great Deku Tree | `HavePlayedEvent.Dm_Deku_BossOut` | likely | 12/12 | Boss-exit cutscene flag; in a late-game save it is true for exactly the dungeons whose boss kill counters are 1 or more. |
| 2 | Dodongo's Cavern | `HavePlayedEvent.Dm_DodongoCave_BossOut` | likely | 12/12 | Boss-exit cutscene flag; in a late-game save it is true for exactly the dungeons whose boss kill counters are 1 or more. |
| 3 | Lord Jabu-Jabu's Belly | `HavePlayedEvent.Dm_InsideJabu_Jabu_BossOut` | likely | 12/12 | Boss-exit cutscene flag; in a late-game save it is true for exactly the dungeons whose boss kill counters are 1 or more. |
| 4 | Forest Temple | `HavePlayedEvent.Dm_ForestTemple_BossOut` | likely | 12/12 | Boss-exit cutscene flag; in a late-game save it is true for exactly the dungeons whose boss kill counters are 1 or more. |
| 5 | Fire Temple | `HavePlayedEvent.Dm_FireTemple_BossOut` | likely | 12/12 | Boss-exit cutscene flag; in a late-game save it is true for exactly the dungeons whose boss kill counters are 1 or more. |
| 6 | Ice Cavern | `IsGet.Armor_Adult_HeavyBoot` | likely | 12/12 | No boss: counted done when its prize (Iron Boots) is owned. |
| 7 | Water Temple | `HavePlayedEvent.Dm_WaterTemple_BossOut` | likely | 12/12 | Boss-exit cutscene flag; in a late-game save it is true for exactly the dungeons whose boss kill counters are 1 or more. |
| 8 | Bottom of the Well | `IsGet.Armor_GlassTruth` | likely | 12/12 | No boss: counted done when its prize (Lens of Truth) is owned. |
| 9 | Shadow Temple | `HavePlayedEvent.Dm_ShadowTemple_BossOut` | likely | 11/12 | Boss-exit cutscene flag; in a late-game save it is true for exactly the dungeons whose boss kill counters are 1 or more. |
| 10 | Spirit Temple | `HavePlayedEvent.Dm_SpiritTemple_BossOut` | likely | 6/12 | Boss-exit cutscene flag; in a late-game save it is true for exactly the dungeons whose boss kill counters are 1 or more. |
| 11 | Gerudo Training Ground | `IsGet.Item_Arrow_Ice` | likely | 6/12 | No boss: counted done when its prize (Ice Arrows) is owned. |
| 12 | Ganon's Castle | `DefeatedEnemyNum.Enemy_DungeonBoss_Ganon >= 1` | likely | 6/12 | Counted done when Ganon's kill counter is 1 or more. |

## Bosses

| # | Name | Done when | Confidence | Saves | Evidence |
|---|---|---|---|---|---|
| 1 | Gohma | `DefeatedEnemyNum.Enemy_DungeonBoss_Gohma >= 1` | likely | 12/12 | Kill counter of at least 1 (the HaveDefeatedEnemy bools stay false after a kill). |
| 2 | King Dodongo | `DefeatedEnemyNum.Enemy_DungeonBoss_Dodongo >= 1` | likely | 12/12 | Kill counter of at least 1 (the HaveDefeatedEnemy bools stay false after a kill). |
| 3 | Barinade | `DefeatedEnemyNum.Enemy_DungeonBoss_Barinade >= 1` | likely | 12/12 | Kill counter of at least 1 (the HaveDefeatedEnemy bools stay false after a kill). |
| 4 | Phantom Ganon | `DefeatedEnemyNum.Enemy_DungeonBoss_PhantomGanon >= 1` | likely | 12/12 | Kill counter of at least 1 (the HaveDefeatedEnemy bools stay false after a kill). |
| 5 | Volvagia | `DefeatedEnemyNum.Enemy_DungeonBoss_Volvagia >= 1` | likely | 12/12 | Kill counter of at least 1 (the HaveDefeatedEnemy bools stay false after a kill). |
| 6 | Morpha | `DefeatedEnemyNum.Enemy_DungeonBoss_Morpha >= 1` | likely | 12/12 | Kill counter of at least 1 (the HaveDefeatedEnemy bools stay false after a kill). |
| 7 | Bongo | `DefeatedEnemyNum.Enemy_DungeonBoss_BongoBongo >= 1` | likely | 11/12 | Kill counter of at least 1 (the HaveDefeatedEnemy bools stay false after a kill). |
| 8 | Twinrova | `DefeatedEnemyNum.Enemy_DungeonBoss_Twinrova >= 1` | likely | 6/12 | Kill counter of at least 1 (the HaveDefeatedEnemy bools stay false after a kill). |
| 9 | Ganondorf | `DefeatedEnemyNum.Enemy_DungeonBoss_Ganondorf >= 1` | likely | 6/12 | Kill counter of at least 1 (the HaveDefeatedEnemy bools stay false after a kill). |
| 10 | Ganon | `DefeatedEnemyNum.Enemy_DungeonBoss_Ganon >= 1` | likely | 6/12 | Kill counter of at least 1 (the HaveDefeatedEnemy bools stay false after a kill). |

## Mini-bosses

| # | Name | Done when | Confidence | Saves | Evidence |
|---|---|---|---|---|---|
| 1 | Big Octo | `DefeatedEnemyNum.Enemy_MiddleBoss_BigOcto >= 1` | likely | 12/12 | Kill counter of at least 1 for this enemy. |
| 2 | Great Moblin | `DefeatedEnemyNum.Enemy_Moblin_Club >= 1` | likely | 12/12 | Kill counter of at least 1 for this enemy. |
| 3 | Poe Sisters | `DefeatedEnemyNum.Enemy_MiddleBoss_Poe_Meg >= 1` | likely | 12/12 | Kill counter of at least 1 for this enemy. |
| 4 | Flare Dancer | `DefeatedEnemyNum.Enemy_MiddleBoss_FlareDancer >= 1` | likely | 12/12 | Kill counter of at least 1 for this enemy. |
| 5 | White Wolfos | `DefeatedEnemyNum.Enemy_Wolfos_White >= 1` | likely | 12/12 | Kill counter of at least 1 for this enemy. |
| 6 | Dark Link | `DefeatedEnemyNum.Enemy_MiddleBoss_DarkLink >= 1` | likely | 12/12 | Kill counter of at least 1 for this enemy. |
| 7 | Dead Hand | `DefeatedEnemyNum.Enemy_DeadHand >= 1` | likely | 12/12 | Kill counter of at least 1 for this enemy. |
| 8 | Gerudo guards (carpenter cells) | `(DefeatedEnemyNum.Enemy_MiddleBoss_GerudoThief >= 4 OR GerudoFortress_Meet_FourCarpenter_NumOfCarpenterHelped >= 4)` | confirmed | 12/12 | Seen in a save after all four guards: the combined kill counter and the helped-carpenters counter both read 4. |
| 9 | Iron Knuckle | `(DefeatedEnemyNum.Enemy_IronKnuckle_Silver >= 1 OR DefeatedEnemyNum.Enemy_IronKnuckle_Black >= 1 OR DefeatedEnemyNum.Enemy_IronKnuckle_White >= 1)` | likely | 6/12 | Any of the three plain Iron Knuckle kill counters counts; Nabooru has her own row. |
| 10 | Iron Knuckle (Nabooru) | `DefeatedEnemyNum.Enemy_MiddleBoss_IronKnuckle_Nabooru >= 1` | likely | 6/12 | Kill counter of at least 1 for this enemy. |

## Side quests

| # | Name | Done when | Confidence | Saves | Evidence |
|---|---|---|---|---|---|
| 1 | Malon's Friend | `Step_Get_Epona = Complete` | likely | 12/12 | Quest step enum reads Complete; the game's own IsCompleted expression for it is the same test. |
| 2 | Happy Mask Shopkeeper | `Step_SubEvent_MaskSalesman = Complete` | likely | 12/12 | Quest step enum reads Complete; the game's own IsCompleted expression for it is the same test. |
| 3 | To the Great Fairy | `(HavePlayedEvent.Dm_FairyFountain_Din OR Step_Meet_GreatFairy = GoToHyruleCastle OR Step_Meet_GreatFairy = Complete)` | confirmed | 12/12 | Seen in a change log: the quest enum stepped through its stages with the Din fountain event set, then stays at the Castle step. |
| 4 | Stir the Scarecrow's Soul! | `Step_SubEvent_GetScarecrow = Complete` | likely | 12/12 | Quest step enum reads Complete; the game's own IsCompleted expression for it is the same test. |
| 5 | From a Pocket Egg Comes… | `Step_SubEvent_GetSwordBigGoron = Complete` | likely | 6/12 | Quest step enum reads Complete; the game's own IsCompleted expression for it is the same test. |
| 6 | Broken Windmill, Dry Well | `Step_SubEvent_GetStormSong = Complete` | likely | 12/12 | Quest enum name found by hashing; quests end at Complete. Key present in all saves. |

## Big Poes

| # | Name | Location | Done when | Confidence | Saves | Evidence |
|---|---|---|---|---|---|---|
| 1 | Ruined bridge entrance (by the sign) | Hyrule Field | `0x40772671[1] = true` | confirmed | 12/12 | Seen in a snapshot series: entry 2 of the sold-flags array turned true right after this Poe was sold. A second array (still-alive flags, 0xEC52C09A) flips false at the kill; only the sold array is used. |
| 2 | Between Lon Lon Ranch and Hyrule Castle | Hyrule Field | `0x40772671[0] = true` | confirmed | 12/12 | Seen in a snapshot series: entry 1 of the sold-flags array turned true right after this Poe was sold. |
| 3 | Lon Lon Ranch entrance (by a tree) | Hyrule Field | `0x40772671[2] = true` | confirmed | 12/12 | Seen in a snapshot series: entry 3 of the sold-flags array turned true right after this Poe was sold. |
| 4 | Behind Lon Lon Ranch | Hyrule Field | `0x40772671[3] = true` | confirmed | 12/12 | Seen in a snapshot series: entry 4 of the sold-flags array turned true right after this Poe was sold. |
| 5 | Base of the hill to Gerudo Valley | Hyrule Field | `0x40772671[6] = true` | confirmed | 12/12 | Seen in a snapshot series: entry 7 of the sold-flags array turned true right after this Poe was sold. |
| 6 | Hill to Gerudo Valley (closer to the ranch) | Hyrule Field | `0x40772671[8] = true` | confirmed | 12/12 | Seen in a snapshot series: entry 9 of the sold-flags array turned true right after this Poe was sold. |
| 7 | Woods south of Lon Lon Ranch | Hyrule Field | `0x40772671[7] = true` | confirmed | 12/12 | Seen in a snapshot series: entry 8 of the sold-flags array turned true right after this Poe was sold. |
| 8 | South of the crab-shaped watering hole | Hyrule Field | `0x40772671[5] = true` | confirmed | 12/12 | Seen in a snapshot series: entry 6 of the sold-flags array turned true right after this Poe was sold. |
| 9 | Left/south of the Kokiri entrance | Hyrule Field | `0x40772671[4] = true` | confirmed | 12/12 | Seen in a snapshot series: entry 5 of the sold-flags array turned true right after this Poe was sold. |
| 10 | Field between Lon Lon Ranch and Kokiri Forest | Hyrule Field | `0x40772671[9] = true` | confirmed | 12/12 | Seen in a snapshot series: entry 10 of the sold-flags array turned true right after this Poe was sold. |

## Skulltula House rewards

| # | Name | Done when | Confidence | Saves | Evidence |
|---|---|---|---|---|---|
| 1 | 10 tokens: Adult's Wallet | `KakarikoVillage_GatheringTokenGold_GetReward10` | likely | 12/12 | Flag name says the reward at this token count was claimed. |
| 2 | 20 tokens: Echo Gem | `KakarikoVillage_GatheringTokenGold_GetReward20` | likely | 12/12 | Flag name says the reward at this token count was claimed. |
| 3 | 30 tokens: Giant's Wallet | `KakarikoVillage_GatheringTokenGold_GetReward30` | likely | 12/12 | Flag name says the reward at this token count was claimed. |
| 4 | 40 tokens: Bombchus (20) | `KakarikoVillage_GatheringTokenGold_GetReward40` | likely | 12/12 | Flag name says the reward at this token count was claimed. |
| 5 | 50 tokens: Piece of Heart | `KakarikoVillage_GatheringTokenGold_GetReward50` | likely | 12/12 | Flag name says the reward at this token count was claimed. |
| 6 | 100 tokens: Gold Rupee (200 Rupees, repeatable) | `Step_GatheringTokenGold = Complete` | likely | 6/12 | Quest enum Step_GatheringTokenGold reaches Complete; no separate 100-token claimed flag exists. |

## Child trading sequence

| # | Name | Done when | Confidence | Saves | Evidence |
|---|---|---|---|---|---|
| 1 | Weird Egg | `IsGet.Item_WeirdEgg` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 2 | Wake-up Cucco | `IsGet.Item_AlarmCucco` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 3 | Zelda's Letter | `IsGet.Item_ZeldaLetter` | likely | 12/12 | Flag name in the game data tables names the item; true in saves that hold it. |
| 4 | Weird Egg hatched | `(IsGet.Item_WeirdEgg AND PouchData.Item_WeirdEgg.StockNum = 0)` | confirmed | 12/12 | Seen: stock went 1 to 0 as it hatched into the Wake-up Cucco in the same step. |
| 5 | Wake-up Cucco turned in | `(IsGet.Item_AlarmCucco AND PouchData.Item_AlarmCucco.StockNum = 0)` | confirmed | 12/12 | Seen: stock went 1 to 0 when the cucco woke Talon. |
| 6 | Zelda's Letter turned in | `(IsGet.Item_ZeldaLetter AND PouchData.Item_ZeldaLetter.StockNum = 0)` | confirmed | 12/12 | Seen: stock went 1 to 0 when the letter was shown at the Kakariko gate; the gate event flag was set in the same step. |

## Adult trading sequence

| # | Name | Done when | Confidence | Saves | Evidence |
|---|---|---|---|---|---|
| 1 | Pocket Egg | `IsGet.Item_PocketEgg` | likely | 11/12 | Owned-and-gone pattern (owned flag true, stock 0), as confirmed for the child trade; this hand-in was not watched in a diff. |
| 2 | Pocket Cucco | `IsGet.Item_PocketCucco` | likely | 11/12 | Owned-and-gone pattern (owned flag true, stock 0), as confirmed for the child trade; this hand-in was not watched in a diff. |
| 3 | Cojiro | `IsGet.Item_CojiroCucco` | likely | 8/12 | Owned-and-gone pattern (owned flag true, stock 0), as confirmed for the child trade; this hand-in was not watched in a diff. |
| 4 | Odd Mushroom | `IsGet.Item_OddMushroom` | likely | 6/12 | Owned-and-gone pattern (owned flag true, stock 0), as confirmed for the child trade; this hand-in was not watched in a diff. |
| 5 | Odd Potion | `IsGet.Item_OddPowder` | likely | 6/12 | Owned-and-gone pattern (owned flag true, stock 0), as confirmed for the child trade; this hand-in was not watched in a diff. |
| 6 | Poacher's Saw | `IsGet.Item_PoacherSaw` | likely | 6/12 | Owned-and-gone pattern (owned flag true, stock 0), as confirmed for the child trade; this hand-in was not watched in a diff. |
| 7 | Broken Goron's Sword | `IsGet.Item_BrokenSword` | likely | 6/12 | Owned-and-gone pattern (owned flag true, stock 0), as confirmed for the child trade; this hand-in was not watched in a diff. |
| 8 | Prescription | `IsGet.Item_Prescription` | likely | 6/12 | Owned-and-gone pattern (owned flag true, stock 0), as confirmed for the child trade; this hand-in was not watched in a diff. |
| 9 | Eyeball Frog | `IsGet.Item_EyeballFrog` | likely | 6/12 | Owned-and-gone pattern (owned flag true, stock 0), as confirmed for the child trade; this hand-in was not watched in a diff. |
| 10 | World's Finest Eye Drops | `IsGet.Item_EyeDrop` | likely | 6/12 | Owned-and-gone pattern (owned flag true, stock 0), as confirmed for the child trade; this hand-in was not watched in a diff. |
| 11 | Claim Check | `IsGet.Item_ClaimCheck` | likely | 6/12 | Owned-and-gone pattern (owned flag true, stock 0), as confirmed for the child trade; this hand-in was not watched in a diff. |
| 12 | Pocket Egg hatched | `(IsGet.Item_PocketEgg AND PouchData.Item_PocketEgg.StockNum = 0)` | likely | 11/12 | Owned-and-gone pattern (owned flag true, stock 0), as confirmed for the child trade; this hand-in was not watched in a diff. |
| 13 | Pocket Cucco turned in | `(IsGet.Item_PocketCucco AND PouchData.Item_PocketCucco.StockNum = 0)` | likely | 8/12 | Owned-and-gone pattern (owned flag true, stock 0), as confirmed for the child trade; this hand-in was not watched in a diff. |
| 14 | Cojiro turned in | `(IsGet.Item_CojiroCucco AND PouchData.Item_CojiroCucco.StockNum = 0)` | likely | 6/12 | Owned-and-gone pattern (owned flag true, stock 0), as confirmed for the child trade; this hand-in was not watched in a diff. |
| 15 | Odd Mushroom turned in | `(IsGet.Item_OddMushroom AND PouchData.Item_OddMushroom.StockNum = 0)` | likely | 6/12 | Owned-and-gone pattern (owned flag true, stock 0), as confirmed for the child trade; this hand-in was not watched in a diff. |
| 16 | Odd Potion turned in | `(IsGet.Item_OddPowder AND PouchData.Item_OddPowder.StockNum = 0)` | likely | 6/12 | Owned-and-gone pattern (owned flag true, stock 0), as confirmed for the child trade; this hand-in was not watched in a diff. |
| 17 | Poacher's Saw turned in | `(IsGet.Item_PoacherSaw AND PouchData.Item_PoacherSaw.StockNum = 0)` | likely | 6/12 | Owned-and-gone pattern (owned flag true, stock 0), as confirmed for the child trade; this hand-in was not watched in a diff. |
| 18 | Broken Goron's Sword turned in | `(IsGet.Item_BrokenSword AND PouchData.Item_BrokenSword.StockNum = 0)` | likely | 6/12 | Owned-and-gone pattern (owned flag true, stock 0), as confirmed for the child trade; this hand-in was not watched in a diff. |
| 19 | Prescription turned in | `(IsGet.Item_Prescription AND PouchData.Item_Prescription.StockNum = 0)` | likely | 6/12 | Owned-and-gone pattern (owned flag true, stock 0), as confirmed for the child trade; this hand-in was not watched in a diff. |
| 20 | Eyeball Frog turned in | `(IsGet.Item_EyeballFrog AND PouchData.Item_EyeballFrog.StockNum = 0)` | likely | 6/12 | Owned-and-gone pattern (owned flag true, stock 0), as confirmed for the child trade; this hand-in was not watched in a diff. |
| 21 | World's Finest Eye Drops turned in | `(IsGet.Item_EyeDrop AND PouchData.Item_EyeDrop.StockNum = 0)` | likely | 6/12 | Owned-and-gone pattern (owned flag true, stock 0), as confirmed for the child trade; this hand-in was not watched in a diff. |
| 22 | Claim Check turned in | `(IsGet.Item_ClaimCheck AND IsGet.Weapon_Sword_Biggoron)` | likely | 6/12 | Read as the sword having arrived (Biggoron's Sword owned); not watched in a diff. |

## Magic beans planted

| # | Name | Location | Done when | Confidence | Saves | Evidence |
|---|---|---|---|---|---|---|
| 1 | Zora's River (by the bean seller) | Zora's River | `0x5EEA40A6 = true` | confirmed | 12/12 | Seen turning true together with the bean count dropping by one at this patch. |
| 2 | Kokiri Forest (by the shop) | Kokiri Forest | `0xB55ACADD = true` | confirmed | 12/12 | Seen turning true together with the bean count dropping by one at this patch. |
| 3 | Graveyard (northwest corner) | Graveyard | `0x274B7E3D = true` | confirmed | 12/12 | Seen turning true together with the bean count dropping by one at this patch. |
| 4 | Death Mountain Trail (Dodongo's rock) | Death Mountain | `0xF2CEBA92 = true` | confirmed | 12/12 | Seen turning true together with the bean count dropping by one at this patch. |
| 5 | Lost Woods (by the Skull Kid) | Lost Woods | `0x610EB13C = true` | likely | 12/12 | Turned true with the bean count dropping by one in a change log; the area is known, which patch of the area it is rests on planting order. |
| 6 | Lost Woods (by the Deku Theater) | Lost Woods | `0x5EBF7C8B = true` | likely | 12/12 | Turned true with the bean count dropping by one in a change log; the area is known, which patch of the area it is rests on planting order. |
| 7 | Lake Hylia (by the laboratory) | Lake Hylia | `0xB0377637 = true` | confirmed | 12/12 | Seen turning true together with the bean count dropping by one at this patch. |
| 8 | Gerudo Valley (below the second bridge) | Gerudo Valley | `0x50A1775E = true` | confirmed | 12/12 | Seen turning true together with the bean count dropping by one at this patch. |
| 9 | Death Mountain Crater (Bolero of Fire) | Death Mountain | `0x562FAB76 = true` | confirmed | 12/12 | Seen turning true together with the bean count dropping by one at this patch. |
| 10 | Desert Colossus (Spirit Temple) | Desert Colossus | `0x2A1C58CE = true` | likely | 6/12 | Turned true with the bean count dropping by one in a change log; the area is known, which patch of the area it is rests on planting order. |

## Findings that changed earlier notes

- The four chest heart pieces (Zora's Domain, Gerudo Fortress, Graveyard, Hyrule Field near Gerudo Valley) use `IsTreasureBoxOpen.<object id>` Bools. Older notes said that key family was missing from the remake; all four keys are present and true in all 12 saves. They stay **likely** (the flip at the chest was not watched), no longer guess.
- `Step_SubEvent_GetStormSong` (the windmill quest) is present in all 12 saves, so the quest-step rule is valid.
- Every named key of the 339 rows resolves in all 12 saves (no row is "unknown"), so there is no lazy-materialisation gap among the 100% keys.

## Open questions

- Chest heart pieces (4 rows), the two Lost Woods bean patches and the Desert Colossus patch need a flip watched in game to become confirmed (needs the game running).
- Adult-trade hand-ins (11 rows: the egg hatch and ten hand-ins) use the owned-and-gone pattern that was confirmed only for the child trade; each hand-in should be diffed once.
- 11 rows were matched by elimination within their area and 101 rest on object ids matched to a third-party location list; each needs one watched flip to become confirmed.
- Whether 100% completion in the remake counts the Zora and Gerudo masks, the Echo Gem row or the two amiibo masks the same as the original rows is a display question for the in-game completion screen; the keys are known, the counting rule is not.
- The Zora and Gerudo masks are tested as "quest complete or mask ever held"; a save where the shop gave them but the quest flag differs has not been seen.
- `bottles.five_poes_sold` uses a points counter of at least 500; whether the bottle quest reads that counter or a per-Poe count is not known.

## Sources

Save diffs and change logs from play sessions, the 12 save copies above, the game data tables (key names, actor names, enum names), and facts from a public MIT-licensed location list used for object ids and area/description matching (cited as facts only).
