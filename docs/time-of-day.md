# Time of day: flags, sunrise/sunset, lighting hours

Game version 1.1.1. Machine-readable: [../data/time-of-day.json](../data/time-of-day.json). The 41 day/night flag keys themselves: [keys/time-of-day.md](keys/time-of-day.md). Key layout: [save-format.md](save-format.md).

Scope: saves (12 copies of two playthroughs) and the game's data tables. **No live reading was done**, so nothing here was watched in the running game. The clock itself is in [world-state.md](world-state.md).

## Short answer

- **The clock is in the save file** (corrected 2026-12-22; this page first said it was not). UInt64 `0xEF10B80F` holds the seconds since midnight in its low half and the moon phase in its high half: see [world-state.md](world-state.md). *likely*
- **The 41 day/night flags do not tell the current time.** Against that clock they were right in 12 of 33 saves and wrong in 18. *likely*
- **The game does have clock keys, but they are never saved:** `Npc_TimeSignal.Hour/.Minute/.HourAMPM`, `SimpleHourForMessage`, `SimpleHourForMessageAs24Hour` (all Int), see [below](#unsaved-clock-keys). They only exist in the running game's table. *confirmed* (data-list entries without a save file)
- **Sunrise and sunset are in the data tables** (hours below). The length of a game day is not found in any table we can read. *guess*
- Two saved counters rise with play time: `0x3F8D9D86` counts game minutes passed in the file, `0xCE97845E` follows play seconds.

## The 41 flags in saves

15 flags true by day, 23 true at night, 4 night-only actors (true whenever the night flags are). Per copy (game A and B are two separate playthroughs, six slot copies each):

| Game / slot | Play seconds | Day flags (of 15) | Night flags (of 23) | Night actors (of 4) | State |
|---|---|---|---|---|---|
| A / 01 | 84753 | 0 | 20 | 4 | night |
| A / 00 | 86877 | 15 | 0 | 0 | day |
| A / 03 | 87212 | 15 | 0 | 0 | day |
| A / 02 | 87525 | 15 | 0 | 0 | day |
| A / 05 | 87693 | 2 | 22 | 4 | night |
| A / 04 | 88104 | 14 | 0 | 0 | day |
| B / 01 | 59296 | 1 | 19 | 4 | night |
| B / 05, 04, 00, 02, 03 | 63114–63480 | 1 | 19 | 4 | night |

- A save is either day-like or night-like; the two groups are never both high. *confirmed* (12 copies)
- The flags are **not one global switch**: night saves keep 1–4 night flags false and 1–2 day flags true; one day save lacks one day flag. A few belong to scenes or actors that update lazily. *likely*
- Order by play time: A goes night, day, day, day, night, day; so day and night alternate within about 3,400 seconds of play. The state is not a function of play time. *confirmed*

## Sunrise and sunset (world parameter tables)

Each world has a parent chain; the resolved values:

| Group | Worlds | Sunrise | Sunset | Sun and moon move | Confidence |
|---|---|---|---|---|---|
| Open field (`MainField`) | 1 | 06:00 | 19:40 | yes | confirmed |
| Hyrule Field child and adult | 2 | 04:00 (override) | 19:40 | yes | confirmed |
| Fixed-sky towns and regions (`FixedField` and its 18 children: Market, Kakariko, Graveyard, Death Mountain Trail, Zora River/Fountain, Gerudo Valley/Fortress, Desert Colossus, Hyrule Castle, Ganon's Castle, final battle) | 19 | 04:00 | 18:00 | no (placed fixed; lighting still follows the hour) | confirmed |
| Sky with no sun or moon (Kokiri Forest, Lost Woods, Sacred Forest Meadow, Zora's Domain, Haunted Wasteland, Ganon's Castle ruin) | 10 | none | none | – | confirmed |
| Dungeons, boss rush, sage room, museum, Goron City, Death Mountain Crater (no sun data) | 20 | – | – | – | confirmed |
| Special field (moon size and motion only) | 1 | not given | not given | – | confirmed |

Evidence: world parameter tables read directly (52 worlds), parents resolved. Sun and moon motion factors: 0.75 and 0.5 (moon 1.49 in the special field). *confirmed*

Other values from the global world table:

| Value | Meaning | Confidence |
|---|---|---|
| Sun/moon swap blend 80 min (40 min "soft") | how long the sun and moon cross-fade around sunrise and sunset | likely (names) |
| Moon rise/set offsets 0 | moon follows the sun times exactly | likely |
| Lens flare starts +120 min after sunrise, ends 30 min before sunset | window with the lens flare | likely |
| Fishing best-bite 05:15–06:15 and 17:30–18:30 | pond prime times (saved Bool `MiniGame_Fishing_IsDawnOrDusk` `0x63CF2999`, false in all 12 copies) | confirmed (table) |

## Lighting hours (environment palette tables)

Field lighting is one palette per hour slot; each blends in over the minutes shown.

| Slot | Hour | Blend (min) |
|---|---|---|
| BeforeSunrise | 03:20 | 20 |
| Sunrise | 05:00 | 30 |
| Morning1 | 06:00 | 30 |
| Morning2 | 07:00 | 30 |
| Noon | 09:00 | 30 |
| Evening1 | 15:00 | 30 |
| Evening2 | 16:00 | 30 |
| Sunset | 17:00 | 30 |
| AfterSunset | 19:00 | 20 |
| Night | 19:40 | 10 |
| MidNight | 23:00 | 80 |

Sunny open field. The cloudy field table has the same hours without Morning2, Evening1 and MidNight; the fixed-sky tables use Sunrise 05:00, Noon 09:00, Sunset 17:00, Night 19:00. *confirmed* (data). So by lighting: dusk begins about 17:00, night is full from 19:40, dawn from 03:20. Which clock time flips the 41 flags is not known (sunrise 06:00 and sunset 19:40 are the natural guess). *guess*

## When the clock runs

Six event kinds (pause-free flowchart events, the four NPC talk kinds, sub-events) carry a setting `KeepWorldTimeRunning` whose only field `IsWorldTimeStop` is false; the world clock keeps running during them. Other event kinds (the cutscenes) do not carry it and presumably stop the clock. *likely* (setting files; the stop is inferred from the field name)

## Unsaved clock keys

Entries in the game's data list with no save file; absent from every save. *confirmed*

| Name | Hash | Type |
|---|---|---|
| `Npc_TimeSignal.Hour` | `0x20DE11CA` | Int |
| `Npc_TimeSignal.HourAMPM` | `0x2F32E980` | Int |
| `Npc_TimeSignal.Minute` | `0xB704A9B1` | Int |
| `Npc_TimeSignal` (4-field struct) | `0x5FFDD697` | Struct |
| `SimpleHourForMessage` | `0x4D22AE4A` | Int |
| `SimpleHourForMessageAs24Hour` | `0x10BCEEAC` | Int |
| `GossipStone_CheckTimeZone_01..04` | `0x5C07B95E`, `0x196E51E0`, `0x720AA69D`, `0xA480BB36` | Bool |
| `KakarikoVillage_Npc_Hylia_016_Child_Night` | `0x880E7F14` | Bool |
| `SunEffectStart` | `0x10C5E8BB` | Bool |

The names suggest message text ("it is N o'clock"), a town-crier time signal, and per-time-zone gossip stone texts. Meaning of the Int values (hour 0–23, 12-hour, minute) is from the names. *likely*

## Counters checked as clock candidates

| Key | Type | What it does | Verdict |
|---|---|---|---|
| `0xCE97845E` | Int64 | play seconds minus 248–344; rises one per second | not the clock; play-time-like. *likely* |
| `0x3F8D9D86` | UInt | rises with play time (rank correlation 1.0 in both games), about 1.4–1.5 per play-second overall, 0.2–4.3 over short spans | game minutes passed in this file, starting at 360; time skipped by songs or beds counts too ([world-state.md](world-state.md)). Not the time of day by itself. *likely* |
| Float keys (76) | Float | none of those that vary between copies is hour-, minute- or phase-like | no clock found. *likely* |

Also seen (not clock): `0x4AC3FF5D` and `0xA6454431` (Int64) rise with play time, probably distance or step counters; `0xE573F564` is play time ([achievements.md](achievements.md)).

## Open questions (need the running game)

- Read `Npc_TimeSignal.*` and `SimpleHourForMessage*` live while time passes: unit, update step, length of a game day.
- Check the saved clock `0xEF10B80F` against the sky or a townsperson's greeting.
- Value of `ClockwiseRatio` (name in the program, no value in data files) and whether the clock stops in menus and interiors.
- At which clock time do the 41 flags flip?
- Why Hyrule Field overrides sunrise to 04:00 while the palette's Sunrise slot starts at 05:00.
- Does the clock run in dungeons (no sun data) and the Temple of Time?
