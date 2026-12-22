# Barriers, trigger volumes, paths and interaction ranges

[Machine-readable](../data/world-interactions.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the data files, not checked in the running game.

**The game places 3,521 invisible barriers of 50 kinds, 879 volumes for falling and restarting, and 629 paths, and gives 968 actors 3,067 talk, lock-on and look settings.** This is metadata, not a collision viewer: no mesh is included, so it cannot tell you where the ground or an ordinary wall is.

| Table (key) | Rows | What a row is |
|---|---:|---|
| `barriers` | 50 | one kind of barrier: shape, what it stops, how many per map |
| `flaggedBarriers` | 40 | a barrier that a flag switches, with its place |
| `volumes` | 247 | a place where Link falls, or that sets a restart point |
| `volumeCounts` | 4 | how many of each volume role, per map |
| `bossRanges` | 48 | the areas named `NoEscapeRangeArea`; 26 of them belong to the boss rush |
| `rails` | 629 | a path: type, length, ends, flags and who uses it |
| `settings` | 674 | one distinct talk, lock-on or look setting |
| `actors` | 968 | an actor and the numbers of its settings |
| `names` | 64 | each type hash, its name and how the name was found |

Coordinates are game units with y up, rotations are radians as stored, and fan angles are degrees. Whether a fan angle is the full width or half of it is not stated. Map names are those in [rooms.md](rooms.md).

## Barriers

- `shapes` are in the object's own axes. To place one: multiply by the object's `scale`, rotate by `rot`, then add `pos`. 598 of the barriers are tilted, so a box around the axes is not enough.
- `layers` holds the game's own words for what a barrier stops, such as `HitOnlyPlayer` or `HitOnlyCharacter`. No word means the file sets no filter, not that nothing is stopped.
- **When a barrier is active:** 40 name a flag, 626 more are driven by a logic file that was not evaluated here, and 2,855 state no condition. `negated` is the file's own field; that it means "present while the flag is off" is inferred.
- **Missing shapes:** ten kinds (17 objects) use a mesh, a polygon body or an incomplete cone. They are named with the reason, without data.

## Volumes

| `role` | Volumes | Listed | Read from |
|---|---:|---|---|
| `fall` | 131 | yes | logic files named `Gimmick_AreaContact_FallDown…` |
| `set-restart` | 116 | yes, with the restart point | `SwapRestartPos` |
| `fall-item` | 342 | counts only | `Gimmick_AreaContact_FallDown_Item` |
| `no-restart` | 290 | counts only | `InvalidateRestartArea` |

The roles come from the file names; the logic itself was not read. **The true size of a volume is unknown.** Its shape file is empty, so only the scale is known, not the size of the unit it scales. sloperina uses a 1-unit box for exits and a 2-unit box for falls, for the same actor. `shapeType` is the stored number: 3 is probably a cylinder and 1, the default, a box.

Lava, poison and other damage floors are not here: they belong to the collision meshes.

## Paths

| Type | Paths | With an owner |
|---|---:|---:|
| no type | 196 | 92 |
| `Guide` | 182 | 177 |
| `NavigationMeshRoad` | 176 | 0 |
| `MiniGameHitTargetConnectable` | 45 | 45 |
| `SoundControl` | 15 | 15 |
| `Route` | 14 | 1 |
| `GambleRaceConnectable` | 1 | 1 |

- An owner is an object that links to the path. No owner means that no placed object links to it; code or logic may still use it.
- `length` is the sum of the distances the file stores between points; curved paths are longer than the straight line. Only the first and last points are given.
- Every link from an object to a path or to another object leads somewhere (12,176 object links, no orphans). Of 14,834 logic references, 1,125 name another logic group instead of an object.

## Talk, lock-on and look

A setting has a list of checks, and probably all must pass. The most common first area is a fan:

| Setting | Count | Most common radius and angle | Largest radius |
|---|---:|---|---:|
| Talk (`action`) | 688 | 2.0 at 60° (309), 3.5 at 60° (263) | 15 |
| Lock-on (`attention`) | 1,216 | 3.5 at 60° (553), 2.0 at 60° (313) | 15 |
| Look only (`attention`) | 378 | 4.0 at 120° (147), 2.0 at 120° (127) | 20 |

- **These radii are not the whole distance.** With `addsObjectSize` the size of the object is probably added, and `margin` is an extra the file sets by hand. The automatic margins are left out.
- `fromPlayer` is the stored `IsAreaExpandFromPlayer`: the area probably starts at Link instead of the object.
- Flags in `GameData` checks turn a setting on or off; `reversed` flips the test.
- **Names:** types are stored as 32-bit hashes. 63 of 64 are named, each by a string that hashes to exactly that number, and `found` says where the string came from. Seven are two words joined by search and one was guessed from a field name; they fit the actors that use them, but a chance match cannot be ruled out. `Swim` (993 checks) is a single common word and the least certain. `0x97E41294`, used by torches and spider webs, stays unnamed.

## Compared with sloperina

| List | Theirs | Here | Why they differ |
|---|---:|---:|---|
| Barriers | 3,635 | 3,521 | theirs is 3,504 barriers plus the 131 fall volumes, and all match by ID. The 17 only here are the ones without a simple shape |
| Rails | 182 | 629 | theirs are the `Guide` paths only, with the same count in every map |
| Interactions | 1,241 on 615 actors | 3,067 on 968 | theirs are settings with an action, less 600 `Awake`, 38 of the 45 `Take` and 1 `Crawl`. Nothing in theirs is missing here |

Barrier shapes agree for 3,502 of 3,504. The other two, `FldObj_AirWall_DedicatedEnemy_Cylinder`, have an offset in the file that their list leaves out, which puts them one unit too low. Their collision document describes the mesh files; nothing from it is used.

## Not known

- Which barriers are really solid in a given state, and what the logic files do: this needs the game or a logic decoder.
- The unit size of trigger volumes: walking up to one known exit volume in game would settle it.
- The exact talk and lock-on distances after object size and margins.

## Make it again

```
python tools/build_world_interactions.py --romfs DIR --community DIR
```

It needs `mmh3`. `--community` is a folder with the pinned files, as `<owner>__<repo>/<path>`; they are only compared. Sources and commits are in `sources`. No Master Quest placement file is in the folder that was read, so none was excluded.
