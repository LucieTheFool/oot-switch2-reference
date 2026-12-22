# Dungeon routes: rooms, locked doors, keys and puzzles

[Machine-readable](../data/dungeon-routes.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the data files; no door was opened and no route was walked.

**The 12 dungeons have 206 doors, 39 small-key locks and exactly 39 small keys, 6 boss-key locks and 6 boss keys.** The files give the room on both sides of 192 doors, and every door's condition could be read. Where a check's room can be reached from the entrance through known doors and openings, the community key counts fit the files for 153 of 176 checks.

## Coverage

"Joined" means linked to entrance room 0 by doors and openings found here. The number after the arrow also assumes the game's own neighbour list (see below).

| Dungeon | Rooms joined | Doors with both sides | Small locks / keys | Switches with an effect | Checks: agree / community more / not joined |
|---|---:|---:|---:|---:|---:|
| Deku Tree | 12 of 12 | 8 of 8 | 0 / 0 | 5 of 6 | 11 / 0 / 0 |
| Dodongo's Cavern | 22 → 23 of 23 | 11 of 11 | 0 / 0 | 8 of 9 | 15 / 0 / 1 |
| Jabu-Jabu's Belly | 4 → 7 of 19 | 11 of 17 | 0 / 0 | 9 of 9 | 1 / 0 / 9 |
| Forest Temple | 18 → 28 of 31 | 21 of 22 | 5 / 5 | 11 of 21 | 10 / 2 / 6 |
| Fire Temple | 24 → 26 of 34 | 21 of 22 | 8 / 8 | 16 of 16 | 15 / 2 / 5 |
| Water Temple | 17 → 22 of 26 | 12 of 14 | 4 / 4 | 10 of 10 | 8 / 2 / 5 |
| Shadow Temple | 30 → 31 of 32 | 21 of 21 | 5 / 5 | none listed | 25 / 6 / 1 |
| Spirit Temple | 34 of 34 | 31 of 31 | 5 / 5 | 20 of 22 | 16 / 5 / 0 |
| Bottom of the Well | 13 of 13 | 8 of 9 | 2 / 2 | none listed | 15 / 1 / 0 |
| Ice Cavern | 8 → 12 of 12 | 1 of 1 | 0 / 0 | none listed | 4 / 0 / 3 |
| Gerudo Training Ground | 11 of 11 | 21 of 22 | 9 / 9 | 8 of 8 | 18 / 5 / 0 |
| Inside Ganon's Castle | 19 → 26 of 27 | 26 of 28 | 1 / 1 | 9 of 9 | 15 / 0 / 2 |

- No community number is lower than the files allow. That is a weak test: the file numbers are lower bounds, as long as no way was missed.
- Some listed rooms hold no entrance volume or object, for example 8 of the 34 in the Fire Temple.
- The 122 switches of [scene-objects.md](scene-objects.md) are 110 here and 12 outside dungeons. 14 of the 110 have no effect that could be read.

## Fire Temple

Fewest keys to stand in a room, and keys that are enough in any order of doors:

| Rooms | Fewest | Enough |
|---|---:|---:|
| 0, 2, 33 | 0 | 0 |
| 1, 19, 22 | 1 | 2 |
| 21 | 2 | 3 |
| 4, 5, 6, 16 | 3 | 4 |
| 9, 10, 11, 13, 14, 25, 27 | 4 | 6 |
| 12, 24 | 5 | 8 |
| 3, 15, 17, 18 (Boss Key loop) | 1 | 8 |

- **The Boss Key loop can swallow a key.** Its lock is beside the entrance, so a key spent there early is missing upstairs. The files alone therefore allow a stuck state. Both community projects say a hammer is needed to reach that lock; items are not read here.
- A cage closes the loop from the other door. Its hammer switch is behind it.
- One lock joins rooms 21 and 4 by hand: no entrance volume is near it. Both projects put two locks in a row there, and the neighbour list has 4 and 21 side by side.

## Where files and community disagree

Every case asks for **more** keys than the files. `cause` in `checks` holds the reason.

| Place | Files | Clawshot / OOTRR | Why |
|---|---|---|---|
| Fire rooms 11, 13 | 4 to 6 | 7 / 7 | Fire walls and a lock divide room 10, one room in the files |
| Training Ground room 8 | 0 | 3 to 9 | The whole maze with its locks is one room |
| Shadow rooms 17, 20, 21 | 0 | 4 / 4 | A shaft room (27) joins rooms 6 and 17 past the locks. The neighbour list has both links too. Usable from room 6? Not known. Without it the files give exactly 4 |
| Spirit rooms 29, 31 | 1 | 5 / 4 | Rests on an opening between rooms 7 and 30 that is 4.6 units high and **not** in the neighbour list, so probably no way. Without it: 2 to 5, which fits |
| Spirit rooms 7, 33 | 1 | 3 and 5 / 2 | A switch in room 7 opens the way behind the first lock. Who can reach it, and with what, was not read |
| Well room 4 | 0 | 2 / 2 | Open to room 9 below, also in the neighbour list. Climbable? Not known. Without it: 1 to 2, which fits |
| Water rooms 4, 20 | 0 | 1 / 1 | Open to the main room. The water level is not read as a barrier |
| Forest rooms 14, 24 | 1 | 1 and 5 / 5 | Unbarred doors from room 2. How high they lie was not read |

**The two projects differ from each other on 11 checks:** three in the Forest Temple, eight in the Spirit Temple. The files do not settle these.

## The game's neighbour list

`Game/AdjacentRoomsInfo` has a file per dungeon with two lists: pairs of rooms, and groups of rooms. **It mostly lists neighbours without a door between them.** It says nothing about locks, items or direction, so it is a comparison (`neighbours`), not a route.

| Result | Pairs |
|---|---:|
| In the list | 88 |
| Same as an opening found here | 67 |
| Also joined by a door here | 5 |
| Only in the list | 18 |
| Found here, not in the list | 6 |

- Counts are pairs of rooms; one pair can be both an opening and a door.
- Every pair is listed in both directions. The groups are the pairs followed to the end, except in the Spirit Temple (30, 31) and the Well, where some rooms list only their direct neighbours. Why is not known.
- **The list is not complete.** It lacks Shadow 0–30, where the entrance is. The others it lacks: Water 15–24, Spirit 0–1, 1–5 and 7–30, Well 1–2. The Training Ground, crumbling castle and final battle files are empty.
- If every "only in the list" pair were passable, 245 rooms instead of 212 would be joined and 208 checks would compare as 176 agree, 26 community more, 6 not joined. The three new disagreements are Forest room 8, Water room 25 and Shadow room 24.
- A pair that already has a door never opens a way round its lock.

## How it was read

| Fact | Source | Check |
|---|---|---|
| Room of an entrance volume | `DungeonRoomID` of its logic group; left out means room 0 | 569 of 569 agree with the game's map table; 25 are not in it |
| Sides of a door | The nearest entrance volumes of two rooms, within 4 units; then the door's own room | Nearby objects agree on 199 sides, disagree on 1, say nothing on 152 |
| Lock | The key list has `IsChainLockDoorOpen.<door ID>` | 192 doors agree with the map table; one lock is missing there (Ganon's Castle, rooms 12 and 14) |
| `barred.plus` | `LockPlusZ`: stops whoever stands on the +Z side | 21 of 21 enemies that must die are on that side |
| Opening | Two volumes of different rooms within 5 units, or straight above each other (`shaft`, down only unless `why` says otherwise) | The neighbour list, above |

All 45 lock flags have reset value 24, so an opened door survives an area change ([reset types](reset-types.md)).

## Reading the data

- `doors[].barred`: a condition that keeps that side shut. `all`, `any`, `not` nest; a text is a save flag; `state` with `id` is the state of a placed object. `flags` says when each flag is set, `events` what starts an event.
- `switches[].drives`: doors, gates, chests, flags, events and objects whose condition names the switch.
- `roomKeys`: `fewest` follows the shortest way. `enough` is one more than the most keys that can be spent while the room stays shut.
- `lockOrder`: whether every lock can be opened with the keys found on the way, and whether a bad order can get stuck. Null with a reason when that cannot be worked out.
- `checks[].files` is `[fewest, enough]`; `clawshot` and `ootrr` are the fewest keys their rules ask for.
- [logic.json](../data/logic.json) links here through `dungeonRoutes`. Its own rules do not use this file yet.

Routes only get blocked by locks and conditions. **Items, enemies, height, water and fire are not barriers here**, so a room can need more than its number says.

## Community sources

Rules were parsed as data, never run. Optional tricks count as false, shuffle settings take their vanilla value. Only key counts and the links between check rooms are published, no rules.

- [Clawshot](https://github.com/hiKareeem/Clawshot/tree/ae01d560dead9568befd1420af9fcf229ecf2361/src/clawshot/data/world) (MIT, [notice](https://github.com/hiKareeem/Clawshot/blob/ae01d560dead9568befd1420af9fcf229ecf2361/NOTICE); built on [OoT Randomizer](https://github.com/OoTRandomizer/OoT-Randomizer), MIT), with its [logic notes](https://github.com/hiKareeem/Clawshot/blob/ae01d560dead9568befd1420af9fcf229ecf2361/docs/logic.md).
- [OOTRR](https://github.com/ootrando/ootrr/tree/ac51690817cffe63d3fb201b8ed88cdb935753e0/data/logic/World) (GPL-3.0-or-later; facts only). Its files hold `#` comments, so strict JSON readers fail.

OOTRR's `fire_keys(n)` and `spirit_keys(n)` mean n − 1 keys when keys are in their usual chests; the numbers here use that.

## Not known

- The far side of 14 doors, six of them in Jabu-Jabu's Belly.
- Whether a shaft or a listed neighbour can be used, and in which direction.
- What the items, water levels and fire walls add. An in-game check would settle Shadow room 27, Well rooms 4 and 9, and the Spirit Temple switch first.
- Master Quest is not included. The scene and logic folders hold no such file; the 7 add-on files were left out.

## Run it on your own copy

```
python tools/build_dungeon_routes.py --romfs DIR --sources DIR
```

Without `Game/AdjacentRoomsInfo` the tool says so and leaves `neighbours` null; the rest is the same.
