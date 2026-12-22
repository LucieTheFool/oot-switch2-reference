# Placed objects, their save flags and their rooms

[Machine-readable](../data/scene-objects.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the data files, not seen in the running game.

**The game places 120,834 objects in 160 scene files. The 7,327 that matter to a save or to play are listed one by one; the other 113,507 are counted per actor and scene.** Of the listed ones, 5,807 link to save data in some way and 1,520 do not in the files read here.

## What is listed

An object is listed when its actor is one of the kinds below, or when the game's key list has a save key for it (`other_saved`: pots, rocks, grass, crates and similar).

| Kind | Objects | Direct | Derived | Event | Unknown |
|---|---:|---:|---:|---:|---:|
| Other with a save key | 1,977 | 108 | 1,893 | 0 | 0 |
| Triggers (event starters, enemy counters, supply resets) | 1,221 | 84 | 196 | 740 | 201 |
| Enemies | 1,207 | 75 | 1,154 | 73 | 49 |
| Doors, shutters, chain locks | 789 | 8 | 68 | 133 | 616 |
| Collectibles | 633 | 122 | 490 | 0 | 108 |
| NPCs | 406 | 63 | 33 | 35 | 276 |
| Chests | 247 | 0 | 247 | 61 | 0 |
| Puzzle objects | 217 | 132 | 39 | 0 | 66 |
| Shop items | 199 | 43 | 135 | 0 | 48 |
| Warps and area exits | 195 | 65 | 0 | 161 | 34 |
| Switches | 122 | 0 | 0 | 0 | 122 |
| Gold Skulltulas | 114 | 10 | 114 | 0 | 0 |

An object can have more than one link, so rows do not add up. Counted only: scenery, effects, sounds, cameras, plain volumes, anchors, and 182 enemy display figures (`Enemy_*_Dictionary`). The counts are objects in files, not things in the world: the same chest in the child and adult version of an area counts twice.

## How an object links to a save

| `link` | Meaning | Fields |
|---|---|---|
| direct | A parameter names a flag in the key list, or a flag decides whether the object exists | `flags`, `existsIf` |
| derived | A key follows from the placement ID | `key`, `keyXor2`, `structs` |
| event | A parameter names an event that has a `HavePlayedEvent` flag. That flag is about the event, not the object | `playedKeyFor` |
| unknown | None of these. The logic module may still use a flag; its conditions are not read here | `logic` |

- `key` and `keyXor2` hold the reset type of the 64-bit key equal to the ID, and to the ID xor 2 ([rule](placement-flag-derivation.md)). What each of the two records is not known for every kind.
- `structs` names flag groups with a member for this ID. The flag is `Murmur3("<struct>.<ID>")`; for Gold Skulltulas the member is `IsGoldSkullDead_<ID>`. Two groups have no known name and are given by hash.
- 3,980 placements explain 6,302 of the 11,657 64-bit keys, the same numbers as [placement-key-coverage.md](placement-key-coverage.md), from a separate run.
- `existenceFlags` lists all 424 flags that make objects appear or disappear (2,793 objects, including unlisted scenery).

## Respawning

The files name a policy per actor (`actors[].respawnPolicy`). The policy files themselves are not in the packs read, so what each does is unknown; the save keys follow it closely:

| Policy | Objects | Reset type of `key` / `keyXor2` |
|---|---:|---|
| `AlwaysRespawn` | 3,262 | none 2,796 · 24/24 241 (the ordinary chests) · none/24 225 |
| `SupplyObject` | 1,323 | 88/24 928 · 88/none 386 · none 9 |
| `BancResetNoItemWarp` | 955 | 280/24 924 · 280/none 24 · none 7 |
| `NoRespawn` | 901 | 24/none 606 · 24/24 289 · none 6 |
| `BancReset` | 425 | 25/none 399 · 25/24 20 · 280/none 6 |
| `Fairy`, `Enemy_SkullKid` | 33 | 25/none 30 · 88/24 3 |

All 22 objects with a `NoRespawn`, `SupplyObject` or `BancResetNoItemWarp` policy and no key are in the collapsing Ganon's Castle.

**The extra byte on reset-88 keys is the area number.** Its low 7 bits equal the `areaIndex` in [areas.json](../data/areas.json) for all 1,312 placements that have the byte. Bit 7 is set on 124 of them, all `SupplyItemResetSystemActor`. Another 20 reset-88 placements have no byte.

## Room numbers

Only the 12 dungeons have a room list. `roomFrom` says where a number comes from. The two fallbacks were tested on objects that also have the parameter:

| `roomFrom` | Listed objects | Source | Test |
|---|---:|---|---|
| `parameter` | 2,413 | `DefaultDungeonRoomIndex` on the object | |
| `logicGroup` | 75 | `DungeonRoomID` on the logic group that holds the object | right for 221 of 231 |
| `moduleName` | 183 | other groups with the same module name all state one room | right for 796 of 827 |
| `parameterOutsideList` | 32 | the parameter says 62 or 63 in Inside Ganon's Castle, which has rooms 0 to 26 | meaning unknown |
| none | 204 | no room found | |

- **The number in a module name is not the room index.** Where a group states its room, the two differ in 77 of 215 cases: `SpiritTemple_Level_Room_19` is room 18.
- Doors join two rooms, and the fallbacks fail on them (83 of 121 and 132 of 243 right). A door without the parameter gets no room; `roomOfLogic` gives the room of its logic.
- **Area volumes were tried and rejected for the room of an object.** They do work for the two sides of a door ([dungeon-routes.md](dungeon-routes.md)). `DungeonRoomArea` volumes sit at the room entrances, not over whole rooms: at double their stated half-size, only 173 of 4,148 objects fall inside any. The nearest room centre is right for 2,979 of 4,023, too weak to publish.

## Repeated IDs and the 20,304

- **20,304 rows and 20,170 IDs** are the objects with a parameter or a logic reference, the rule the [public scene list](https://github.com/tustin2121/OoT26-docs/blob/4466f1a18c955d4e9af4e2b178c8b798f6464495/src/data/1.0.0/scene_index.json) uses ([its generator](https://github.com/mrissaoussama/oot26-save-editor/blob/fe630bb3539c88c5525d3e37bc36bd0c203e2815/tools/build_scene_index.py)). 1.1.1 gives the same numbers: 124 IDs occur twice and 5 three times, 134 extra rows.
- **Over all objects, 221 IDs repeat** (206 twice, 15 three times), so 120,834 objects have 120,598 IDs. Every repeat is the same actor in two versions of one area: child and adult (204), both plus the alternative adult version (15), or the two adult versions (2). 13 of them stand in different places. One ID means one save key, so both versions share their state (inferred).

## Not included

- **Master Quest:** no scene file in this copy is a Master Quest one. The seven files in the add-on folder (`AoC1`), which name those scenes, were left out.
- `Demo_ShootingLocation_Tapestry_ED_Static` has no objects.
- **Conditions inside logic modules.** `logicModules` gives names only, so every switch is `unknown` in this table. The conditions were read later: switches and doors in [dungeon-routes.md](dungeon-routes.md), everything else through the [event graph](event-graph.md).
- Parameters outside a short list: `otherParams` says how many an object has.

## Run it on your own copy

```
python tools/romfs_extract.py extract --romfs DIR --out PRIVATE_DIR
python tools/build_scene_objects.py --romfs DIR --extract PRIVATE_DIR
```

`scenes[].objects` is grouped by kind, then actor. Placement IDs are decimal text because they do not fit a JavaScript number. In `countedOnly` the inner keys are positions in `scenes`.
