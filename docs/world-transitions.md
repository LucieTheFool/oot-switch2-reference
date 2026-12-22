# Entrances, exits, start positions and warps

[Machine-readable](../data/world-transitions.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the data files, not checked in the running game.

**The game places 161 exits that lead to another map, 519 start positions and 73 grottos, and its event charts ask for a map change in 79 places.** Every named destination map exists. Four exit directions name a start position that the destination does not have.

**A start position is not proof of a safe arrival.** It is a name, a point and a heading in a file. Nobody loaded these one by one, and a warp also needs the right era, events and flags (see [grant-and-warp-paths.md](grant-and-warp-paths.md)).

| Table (key) | Rows | What a row is |
|---|---:|---|
| `exits` | 161 | an exit object: where it stands, where it leads per era, its events and flags, the volume that triggers it |
| `exitsWithoutDestination` | 6 | the same object with no destination set, five of them in boss arenas or the last battlefield |
| `eventMoves` | 152 | a map change in an event chart (`direct`), or a call that hands a map to such a chart (`passes-map`) |
| `grottos` | 73 | the way in and out of a hole that stays inside the same map |
| `startPositions` | 519 | a placed start position |
| `maps` | 80 | era, area number (as in [rooms.md](rooms.md)) and the neighbours the map loads early |

## How an exit picks its destination

An exit holds one map for a child, one for an adult and a single start name for both. `to` lists only the era that can apply: a `_Child` map gives `child`, an `_Adult` map gives `adult`, and the 19 exits in maps without an era give both. That makes 180 directions.

| `return` | Directions | Meaning |
|---|---:|---|
| `pair` | 154 | the exit on the other side names this one, and this one names it |
| `other-name` | 18 | the other map leads back, but not to this exit: the nine exits per era from the Lost Woods that all arrive at the same place in Kokiri Forest |
| `one-way` | 4 | no exit leads back in that era |
| `start-missing` | 4 | the destination has no start with that name |

This compares names only. It does not mean the way is open: gates, songs, items and story steps are not in this table.

- **One-way:** the end of the castle escape to the last battlefield (both eras), and leaving Ganon's Castle or the Gerudo Training Ground as a child, which leads to an adult map.
- **Start missing:** both Ice Cavern exits as a child, Jabu-Jabu's Belly as an adult and Hyrule Castle as an adult. These are the eras in which one would not expect to be there. What the game does if you are is **unknown**.
- **Burnt Kakariko and thawed Zora's Domain:** 14 exits name a flag, `Sequence_IsAlternative_KakarikoAdult` or `Sequence_IsAlternative_ZoraDomainAdult`. For those with an adult destination, `alternative` gives the `_Adult_Alternative` map, and the start exists there in every case. That the flag selects that map is inferred from the names and from the same flag in the neighbour lists.
- **First visit:** 53 exits play another arrival event tied to a flag (`firstVisit`), and 16 have a further flag and event (`extra`). Whether the event plays when the flag is on or off is not stated.
- **Arriving in the air:** 20 of the 21 directions marked `mayStartInAir` also have a start with `_Air` added to the name.
- `triggerIds` is the volume in the same logic group. Ten exits share a group with other volumes, so it is empty there.

## Event map changes

Of the 79 map change steps, those with a literal map are listed with their start. Fourteen rows pass on a value from their caller; `mapFrom` and `startFrom` name it. The six warp songs are such calls: each names a child map, an adult map and one start, and all twelve starts exist.

| Start name | Map (`_Child` / `_Adult`) |
|---|---|
| `ForestMinuet` | `SacredForestMeadow` |
| `FireBolero` | `DeathMountainCrater` |
| `WaterSerenade` | `HyruleField` (Lake Hylia) |
| `SpiritRequiem` | `DesertColossus` |
| `ShadowNocturne` | `Graveyard` |
| `LightPrelude` | `Market` |

Some steps give a position instead of a start name (`pos`), such as the change of era in the Temple of Time. Farore's Wind stores its own point in the save, so it has no row; six areas in the Fire Temple named `ForbidSetWarpPointArea` probably block setting it. `playerWarpSteps` counts steps that move the player inside a map, mostly to stage cutscenes.

## Start positions

- Several can share a name. The game's own start table keeps one per name, 415 in all; `inTable` marks it. The other 104 are most likely unreachable by name.
- 208 of the 415 are named by an exit or an event here. The rest are mostly named `EntrancePos`, have no name, or belong to the boss rush and dream world.
- `floor` is given in the 12 dungeons: the highest map floor at or below the start. The same rule puts 369 of 370 doors, chests and signs on the floor the map lists for them. The files give no room number for a start, so none is claimed.

## Grottos

The two halves of a grotto are not linked in the files. They are matched by distance (`pairGap`), and each has exactly one partner. The gap is 7 to 16 units except for one grotto in Gerudo Valley (both eras) at 89, which is the only one left over there.

## Compared with community lists

| List | Theirs | Here | Why they differ |
|---|---:|---:|---|
| Start records, OoT26-docs (1.0.0) | 516 | 519 | all 516 match by name and position. Two of ours repeat another record exactly; one, in `EnemyMuseum`, has no stored position (zero is assumed) |
| Exits, sloperina | 151 | 161 | they list trigger volumes, and all 151 match ours. The ten missing are the exits whose logic group holds more than one volume |
| Places, sloperina | 419 | | 257 rooms, 98 interiors and 64 grottos: points of interest, not transitions. 252 room centres match the map data; 62 grottos lie within 15 units of one of ours |
| Warp names, sloperina | 336 | 415 | 323 are in the start table, 13 are not |

- **These numbers must not be added up.** They describe different things, and they overlap.
- **The sloperina exit list shows the child map for adult exits:** 61 of its 75 exits in adult maps name a map other than the adult one.
- Of the 13 unknown warp names, 8 come from the era an exit cannot be used in, 4 are the missing starts above, and `SageRoom/StartPos` is in neither the start table nor an exit.
- ProjectReLink's places header holds no data of its own, only a reader for a file made at build time.

## Not known

- Whether any single exit, start or warp works as listed: this needs the game.
- Entry conditions beyond the flags above. They sit in logic files, which were not evaluated here; `tools/ainb.py` reads them.
- Shop and house doors are not exits: interiors are part of the same map.

## Make it again

```
python tools/build_world_transitions.py --romfs DIR --community DIR
```

`--community` is a folder with the pinned files, as `<owner>__<repo>/<path>`; they are only compared. Sources and commits are in `sources`. No Master Quest placement file is in the folder that was read, so none was excluded.
