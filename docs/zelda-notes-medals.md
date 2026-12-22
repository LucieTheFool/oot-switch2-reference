# Zelda Notes medals without a key, and the Hall statues without a key (build 1.1.1)

Machine-readable: [../data/zelda-notes-medals.json](../data/zelda-notes-medals.json) · schema [../schemas/zelda-notes-medals.schema.json](../schemas/zelda-notes-medals.schema.json). Base list: [achievements.md](achievements.md).

Method: static reading of the game's own data files (challenge table, Hall scene placement, key list) and of the main module, plus a shape comparison with two private saves (the 100% save and the maintainer's). Nothing here was reproduced live, so nothing is `confirmed`. Key names are hash-exact entries of the key list; the *role* of a key is at most `likely`. Save values are only used to say a result is "consistent with" a medal state.

## Result

| Item | Result | Confidence |
|---|---|---|
| Quest Challenger | derived: number of `Step_<Challenge>` Enums equal to Complete (`0x4C0A63F4`), over the 20 main challenges; master = 20 | likely |
| Traveler | derived: number of true `IsVisitLocation.<Location>` Bools, 36 keys; master = 36 | likely |
| Hero of Historic Battles | Int64 `0x9004BD5A`: rose 2 → 3 when the third Boss Rush course was cleared, the two rival keys did not ([medal-evidence.md](medal-evidence.md)) | likely |
| Explorer | Int64 `0x15EA6AA2`: a percentage, 14 different values from 0 to 100 in local saves ([medal-evidence.md](medal-evidence.md)) | likely |
| amiibo Enthusiast | no candidate (`AmiiboData.TouchLog` struct exists) | not found |
| Hall Conqueror | no candidate | not found |
| Statues: Dodongo, Flying Tile, Tailpasaran, Iron Knuckle | keys found (below) | likely |
| Statue: Iron Knuckle (Castle) | White or Black Iron Knuckle key, not separable | guess |
| Treasure Hunter "complete" | not in any game file; 184 (real chests) is the natural guess | guess |
| Bronze/silver/gold/master table | not in the game files; stays as in achievements.md | unchanged |

## Why two medals have no Int64

- No medal key hash other than the play-time key (`0xE573F564`) occurs anywhere in the main module, neither as `mov`/`movk` immediates (598,668 move instructions scanned) nor as raw 4-byte data. The medal Int64 table is reached by index or by runtime-built names, so the update code could not be found by key; the Zelda Notes recorder ring buffer (entry writers 23 functions, kinds 0x03, 0x0C, 0x17-0x1A, 0x1C-0x1E, 0x21-0x26) is not mapped to medals.
- The medal names, tiers and thresholds are not in the game's US English message archive, and no RSDB table holds them; they are in the Zelda Notes app. Actor parameters `IgnoreDefeatTotalInZeldaNotes`, `IgnoreNPCTalkCountInZeldaNotes`, `NeedOtherNPCTalkFlagForZeldaNotes`, `OnlyUseNPCTalkFlagForZeldaNotes` show that kills and NPC talks (Monster's Bane, Social Butterfly) are counted from actor settings.
- Guess: the medals without a game-side counter (Quest Challenger, Traveler, perhaps amiibo and Hall Conqueror) are computed by the app from the save/recorder data.

## Quest Challenger

- The challenge table has 45 rows; 20 carry `IsCompleteTarget`. They are exactly the 20 `ChallengeMenu_State.*` keys: AllSage, Defeat_Ganon, DoorOfTime, Get_Epona, Get_StoneOfFire, Get_StoneOfForest, Get_StoneOfWater, Goto_HyruleCastle, Meet_DekuTree, Meet_GreatFairy, SageOfFire/Forest/Shadow/Spirit/Water, SubEvent_GetMelodySun, SubEvent_GetScarecrow, SubEvent_GetStormSong, SubEvent_GetSwordBigGoron, SubEvent_MaskSalesman.
- `ChallengeMenu_State` is only the menu badge (values None/New/Update). Progress is the Enum `Step_<Challenge>` (e.g. `Step_AllSage` `0x003694B5`); its last member Complete is `Murmur3("Complete")` = `0x4C0A63F4` and the stock `<Challenge>_IsCompleted_Exp` expressions test exactly that. `Step_SubEvent_GetMelodySun` (`0x44063C4E`) is a hash-exact name for a key that was unnamed.
- Consistent with: tiers 5/10/15/complete fit 20; the 100% save has 19 of 20 at Complete (Defeat_Ganon open), the maintainer's save has the same 19. The sub-event challenges (Gold Skulltula, minigames, Ghost Shop, etc.) are not `IsCompleteTarget` and are not counted.

## Traveler

- `IsVisitLocation.*` is a family of 36 Bools: BottomOfTheWell, DeathMountainCrater, DeathMountainTrail, DesertColossus, DodongoCavern, DreamWorld, FireTemple, ForestTemple, GanonCastle, GerudoFortress, GerudoTrainingGround, GerudoValley, GoronCity, Graveyard, HountedWasteland (sic), HyruleCastle, HyruleField, IceCavern, IngoRanch, InsideGanonCastle, InsideJabuJabuBelly, InsideTheDekuTree, KakarikoVillage, KokiriForest, LakeHylia, LonLonRanch, LostWood, Market, SacredForestMeadow, ShadowTemple, SpiritTemple, TimeTemple, WaterTemple, ZoraDomain, ZoraFountain, ZoraRiver.
- Consistent with: tiers 10/20/30/complete fit 36; all 36 are true in both private saves, false on a fresh save. `0x73736CDE` and `0x37C3F735` remain the current and previous area numbers.

## Hero of Historic Battles, Explorer

**Settled later, both now likely:** see [medal-evidence.md](medal-evidence.md). The notes below are the first pass; more saves ruled out the rival keys and the constant.

- `0x9004BD5A`: 0 in the maintainer's saves (no Hall boss rush finished), 3 in the 100% save, and 2 in the one copy of the 100% save whose full Boss Rush best time is unset while both partial runs are set. Two other small Int64s (`0xC0BE46BC`, `0xFD680ADA`) show the same Hall-only difference, so the pick is not unique. A value of 3 against tiers 10/30/50/100 is plausible only as an early count.
- `0x15EA6AA2`: 0 on early saves, exactly 100 on every advanced save and never moves across six snapshots; consistent with a percentage capped at 100 (tiers 25/50/75/100) but equally with a constant.
- The other unmapped Int64 keys (13 more, listed in the JSON) are not identified.

## amiibo Enthusiast, Hall Conqueror

- amiibo: only `AmiiboData.TouchLog` (arrays of character/numbering ids, UID hash, count, date; the 100% save holds two entries, the maintainer's none), `ActionGuide_IsEnd.*Amiibo*` flags and menu message names `IsUseAmiibo_%02d` / `ZeldaNote_%02d`. No scan counter.
- Hall: 27 battle rows in the Hall's battle table, 25 `DreamWorld_TimeTrial.*` structs (`HaveRecordedTime`, `BestTimeFrame`, `TimeLimitFrame`), Boss Rush result/time keys (`DreamWorld_BossRush*`). All 25 time-trial structs are unset in both saves, so they cannot explain a medal count there; no Int64 matched.

## Hall of the Fallen Foes statues

The Hall's scene placement (DreamWorld EnemyMuseum) holds 114 statue actors, each with a presence flag `HaveDefeatedEnemy_<Enemy>`; in the key list this is a BoolExp `DefeatedEnemyNum.<Enemy> > 0` (the Shadow Temple Stalfos flag is the Bool `DreamWorld_DefeatStalfos` OR the Stalfos count). That gives 85 distinct unlock keys (full table in the JSON).

| Statue (row in achievements.md) | Key | Hash | Confidence | Evidence |
|---|---|---|---|---|
| Dodongo | `DefeatedEnemyNum.Enemy_Dodongo` | `0x5E838E7D` | likely | Hall actor `Enemy_Dodongo_Dictionary` (plus `_Undefeated` twin), Dodongo's Cavern wing |
| Flying Tile | `DefeatedEnemyNum.Enemy_CrazyFloorTile` | `0x7C087199` | likely | Hall actor `Enemy_CrazyFloorTile_Dictionary` (the game's name for the Flying Tile) |
| Tailpasaran | `DefeatedEnemyNum.Enemy_Tailpasaran` | `0x122414F6` | likely | Hall actor `Enemy_Tailpasaran_Dictionary` |
| Iron Knuckle | `DefeatedEnemyNum.Enemy_IronKnuckle_Silver` | `0xBABAA2D1` | likely | stands beside the Nabooru statue in the Spirit Temple wing |
| Iron Knuckle (Castle) | `..._IronKnuckle_White` `0x7E07F076` or `..._IronKnuckle_Black` `0x41670C47` | | guess | two statues side by side in the Ganon's Castle wing; the list has one row; both counts are 1 in both saves |

List corrections found on the way (not applied to the other rows):
- Both Stalfos rows use `Enemy_Stalfos`; the Hall has `Enemy_Stalfos_Weak` (`0x8B5B9983`) and the Shadow Temple Stalfos flag instead (likely).
- The Hall has no flag on `Enemy_Lizalfos`; its Lizalfos-type statues use `Enemy_MiddleBoss_Lizalfos` (`0x8B842556`) and `Enemy_Dinolfos` (`0xFE8353AF`); the list has no Dinolfos row (likely).
- Hall flags with no row: Shabom, Dinolfos, MiddleBoss_Lizalfos, Stalfos_Weak, Stalfos Shadow Temple (plus the keyless rows above). The list has 82 rows; the Hall has 85 unlock keys.

## Treasure Hunter "complete"

The key list has 206 `IsTreasureBoxOpen.<placement id>` keys; the checklist counts 184 real chests (excluding 12 Market chest-game and 10 Dream World keys). The 100% save has the Int64 at 175 while 176 real chests are open, so the counter is the open count minus one there. The master value is not in a game file read; 184 (or 183) is a guess.

## Open

- The Zelda Notes app's own tables (needed for tier thresholds and the exact rules) are not in the install.
- Next check: one live pass, as in open-questions.md (record the medal before and after one Hall battle, one new location, one amiibo scan) to confirm or discard the Int64 guesses.
