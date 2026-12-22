# World clock, weather and water

[Table](../data/world-state.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the data files, the program and local saves, not tried in the running game.

**The save file does hold the clock.** Key `0xEF10B80F` (UInt64) has the seconds since midnight in its low half and the moon phase in its high half. **Day is 06:00 to 20:00**, night the rest. The clock stands at 06:00 until Kaepora Gaebora has spoken in Hyrule Field.

This page adds to [time-of-day.md](time-of-day.md) (sunrise tables, lighting hours, day and night flags) and [runtime-state-locations.md](runtime-state-locations.md) (where the clock is in memory). Where they differ, see [Conflicts](#conflicts).

## The clock in a save

| Key | Type | Holds |
|---|---|---|
| `0xEF10B80F` | UInt64 | low 32 bits: seconds since midnight, 0 to 86399. High 32 bits: moon phase 0 to 7, one step each midnight |
| `0x3F8D9D86` | UInt | game minutes passed in this file, starting at 360. Time skipped by songs or beds counts too |
| `0x46920F1B` | Float | the seconds that go with those minutes |

The names of these keys are not known. Two independent checks:

- The program writes the three keys from the clock object when saving and reads them back when loading.
- 33 local saves: between neighbouring saves of one playthrough, the clock and the minute counter rose by exactly the same number of seconds in 27 of 27 pairs.

Moon phases as the event question answers them: 0 full, 2 last quarter, 4 new, 6 first quarter.

## When the clock runs

The program asks in this order:

| | Condition | Clock |
|---:|---|---|
| 1 | quest `Meet_DekuTree` has not begun | runs |
| 2 | `HyruleField_ArriveEntrance` is off | stands at 06:00 |
| 3 | `HrlField_HasEnteredFirstTime_Adult` is on | stands at 20:00 |
| 4 | cutscene `Dm_HrlField_0020` (Impa's escort) not seen | runs, but stops at 15:00 |
| 5 | otherwise | runs |

- Switch 2 is set by the talk with Kaepora in Hyrule Field (`Goto_HyruleCastle_Kaepora_00`).
- Switch 3 is set in the Temple of Time after becoming adult (`Dm_TimeTemple_0055`) and cleared on the first arrival in Hyrule Field.
- Saves agree: 3 early files have switch 2 off and stand at exactly 06:00; the other 30 have it on and moved.

**What stops it for a while**

- Events, except the kinds that say otherwise: people talking to you as you pass, events without pause and a few more (`timeStops`, 8 kinds). That the others stop it is inferred from the setting's name, `IsWorldTimeStop`.
- Seven quests while they run: `Get_Epona`, the horse race, the riding track, horseback archery, the target shooting game, Dampé's race and Talon's Cucco game.
- One more check in the program is not identified. One file stood still for 1,960 seconds of play.

## What sets the clock

36 chart steps (`timeSets`), 4 of them change only the look of the sky. The main ones:

| What | By day | At night |
|---|---|---|
| Sun's Song, sleeping in a bed | to 20:00 | to 06:00 |
| the same in 20 places (dungeons, towns, Kokiri Forest, Gerudo Fortress, …) | to 00:00 | to 12:00 |

Leaving a dungeon after its boss sets 12:00 (5 dungeons). Clearing the Water Temple sets 05:30. Kaepora's first talk sets 07:30, then 07:00.

`timeChecks` lists the 202 different time questions in charts, logic and enemy files. Greetings change at 04:00, 10:00 and 19:00. Shops and people use their own hours.

## Weather

The program knows 5 states: 0 clear, 1 rain, 2 snow, 3 thunderstorm, 4 cloudy. The files define 12 kinds; 11 are used by a file here.

**What each map starts with** (`startingWeather`, from the world file each map names):

| Map | Starts | Replaced by |
|---|---|---|
| Kakariko, adult | cloudy | clear once `SageOfFire` is complete; thunderstorm once cutscene `Dm_Kakariko_0030` was seen; clear once `SageOfShadow` is complete |
| Death Mountain Trail, adult | cloudy | clear once `Dm_Kakariko_0025` was seen |
| Zora's Fountain, adult | snow | clear once `SageOfWater` is complete |
| Zora's River, adult | cloudy | clear once `SageOfWater` is complete |
| Graveyard (both ages), Market adult, Ganon's Castle outside, final battle | cloudy | |
| Kokiri Forest, Sacred Forest Meadow | own kind `Kokiri`, no rain | |
| Zora's Domain | own kind `ZoraDomain`, no rain | |
| Other outdoor maps, except the Lost Woods and Haunted Wasteland | clear | |

Dungeons, caves, Goron City, Death Mountain Crater, the Lost Woods and Haunted Wasteland name no weather. Where several replacements are true, the last one probably wins: only that order fits the story in Kakariko.

**What changes it on top of that:**

| Where | Weather | While |
|---|---|---|
| Lake Hylia, adult | rain | `SageOfWater_EscapeFromWaterTemple` is off |
| Zora's River, adult, one area | snow | the Water Temple quest is not complete |
| Graveyard | cloudy, rain or thunderstorm, by area | thunderstorm in all of them while `SageOfShadow_Kakariko_Burning` is true |
| Death Mountain Trail, falling rock area | ash clouds | you are inside |
| Hyrule Field, adult, one area | Ganon's clouds | always |
| Hyrule Field, child, one area | Ganon's clouds | you are inside; back to normal when the Ocarina of Time event ends |
| Kakariko, well cutscene | thunderstorm | during it |
| Fishing pond | rain | see [minigame-rules.md](minigame-rules.md) |

`GanonRainy` exists, but no file here uses it.

## Water levels

`movingWater` has 19 surfaces or groups with their heights and the key that picks one. `switchedWater` has 67 surfaces that exist only while a key is on or off.

**Water Temple:** `WaterTemple_Room00_WaterLevel` is 0, 1 or 2. For most surfaces that is 99.5, 111.1 or 119.0. Cutscenes `Dm_WaterTemple_0020`, `0021` and `0022` set it to 0, 1 and 2.

| Place | Key | Change |
|---|---|---:|
| Bottom of the Well, 4 surfaces | `BottomOfTheWell_Room_01_Blow_Ocarina` | −2.5 to −5.2 |
| Kakariko well | `KakarikoVillage_Npc_Hylia_009_Child_OcarinaPlayedFirsttime` | −18.3 |
| Inside the Deku Tree | `InsideTheDekuTree_RoomG_WaterLevel_timing` | −1.0 |
| Forest Temple | `ForestTemple_Room07_Cleard` | −10.9 |
| Jabu-Jabu's Belly | `Gimmick_Insidejabujabu_Updown_MoveWater` | +2.5 |
| Water Temple rooms 6 and 14 | `WaterTemple_Room06_00`, `WaterTemple_Room14_00` | +3.5, +3.9 |
| Desert Colossus | `DessertClossus_IsStormSongPlayed` | +0.8 |
| Zora's River | `MiniGame_FrogTenors_StormSong` | +0.5 |
| Gerudo Training Ground, lava | `GerudoTrainingGround_Dungeon_Room04_StoneStatue` | −2.0 |

Zora's Domain has water as a child, or once the Water Temple quest is complete. Two Lake Hylia surfaces appear once cutscene `Dm_LakeHrl_0020` has been seen.

## Heat, cold, sand

34 rooms are marked: hot (Death Mountain Crater, 8 rooms of the Fire Temple, and others), cold (all of the Ice Cavern and others) or sandstorm (Haunted Wasteland). Adult Zora's Domain and Fountain are marked cold with the condition `ZoraDomain_ExistWater`; whether the mark applies when it is on or off is not in the file.

Link's limits in frames: heat hurts after 240, then every 60, for 1 damage. Under water it starts after 420, then every 120. The damage under water was not found, and equipment may change these.

## Conflicts

| Statement | Finding |
|---|---|
| time-of-day.md: the clock is not in the save | It is. The key packs two numbers into a UInt64, a type that search did not cover. |
| time-of-day.md: no window of `0x3F8D9D86` separates day from night saves | True, for two reasons. The counter is offset from the clock by a fixed amount per file. And the day and night flags are not current: they match the clock in 12 of 33 files, contradict it in 18 and are all off in 3. They look like the state from the last visit to those people. |
| Community clock tool labels 06:00 to 18:00 as day | The game's own split is 06:00 to 20:00. The Sun's Song and beds use the same two hours. |
| Community notes: what starts the clock is unknown, Kaepora's chart writes no save value | The chart sets `HyruleField_ArriveEntrance`. This also fits their failed tests, which changed only quest steps. |
| Community notes: Impa's escort starts the clock too | The files say it lifts the 15:00 limit. By itself it does not start the clock. Not tested. |

## Not known

- **Where the clock stops.** A day lasts 12 real minutes: the running clock rose 120 game seconds per second, read live on 2026-12-22 on Rekarina 2.0.11 in the child Market (likely; one measurement). Menus, houses, dungeons and other ports were not measured.
- Whether the clock runs in menus, houses and dungeons.
- Any random weather outside the fishing pond: no file has it, the program was not searched. Which weather replacement wins when several are true.
- Whether time ranges include their last hour, and two comparison codes (3 and 5) in time checks.

Good in-game checks: time one game hour, and look at the clock before and after Kaepora's talk and at 15:00 before Impa's escort.

## Rebuild

`python tools/build_world_state.py --romfs DIR`. The clock facts are written down in the tool with their program addresses, because the data files do not hold them. Sources: citations 181 and 188 in the [source registry](source-registry.md), facts only.
