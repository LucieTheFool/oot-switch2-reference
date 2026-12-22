# Enemies: where they are, what spawns them, and which come back

[Machine-readable](../data/enemy-spawns.json) · build 1.1.1 (E0F3CCFA…) · confidence: likely (static files; nothing here was watched in the running game)

The placement files hold **1,503 enemy placements** (1,489 different ids) in 160 scene files. All 981 vanilla placements in the community list are among them, with the same actor, room, age and position, so **nothing is left unmatched**. Most enemies use a setting named `BancResetNoItemWarp`; Gold Skulltulas and two others use `NoRespawn`. Stalchildren, Leevers and Guay flocks are not placed at all: a spawner creates them.

Only the names and values are read from the files. What a setting does in play is inferred from its name.

## The numbers people quote

| Number | Result |
|---|---|
| 981 vanilla placements | Reproduced. 104 extra placements and 37 custom kinds are left out. |
| 893 direct matches, 88 missing | Reproduced, and explained. The public 1.0.0 scene list only holds objects that have parameters or logic. All 88 are in the game files with neither. |
| 20 map-name differences | Reproduced. The community list says `GanonCastle`; the scene file is `CrumblingGanonCastle`. A separate `GanonCastle` scene also exists, so keep both names (`community.map` and `map`). |
| 97 of 112 kinds with stats | Reproduced. Of the other 15, 13 have no life value in the game's own actor list either: eight painting figures, three `Haribote` decoys and two managers. `Enemy_Scrub_ForestStage` and its elder do have one (100). |

`comparison.placementsNotInCommunityListByActor` counts the 250 placements the community list does not have, outside the two gallery scenes: 114 Gold Skulltulas (100 different ids), 77 scrub leaves, bosses, and some boss-stage enemies.

## Where enemies come from

| Origin | Kinds | Where to look |
|---|---|---|
| Placed only | 289 | `placements`; 272 rows are the enemy museum and the boss rush room |
| Placed, and also created by another actor | 6 | Biri, Dead Hand's hands, Bongo Bongo's two hands, two painting horses |
| Placed, and also spawned by a manager | 1 | Poe (graveyard tombstones) |
| Created by another actor only | 30 | `summons`: parent, slot, maximum number |
| Spawned by a manager only | 5 | `spawners`: Stalchild, big Stalchild, big Leever, Guay flock, Guay boss |
| Manager and another actor | 1 | Leever (the big Leever also holds up to 5) |
| Unknown | 9 | Eight are bases that other actors inherit from. `Enemy_DungeonBoss_Ganon_Crystal` is named by one cutscene, `Dm_FinalBattle_0010`. |

`summons` says what an actor *can* create and how many at most. When it does so is in its behaviour files, which were not read.

## Spawners

| Map | Settings |
|---|---|
| Hyrule Field, child | `Enemy_Stalchild` |
| Hyrule Field, adult | `Enemy_Stalchild_Adult`, `Enemy_Stalchild_Big_Adult`, two Guay flocks (field and Lake Hylia) |
| Desert Colossus, both ages | Leevers, one Guay flock |
| Haunted Wasteland, both ages | Leevers |
| Barinade's stage | an empty list: nothing |

| Setting | At once | New ones when fewer than | Interval + random | Strong version after |
|---|---|---|---|---|
| Stalchild, child | up to 3 | 1 | 180 + 360 | 10 defeats |
| Leever, Desert Colossus | 2 to 5 | 0 | 300 + 180 | 20 defeats |
| Leever, Haunted Wasteland | 1 to 3 | 0 | 300 + 180 | 20 defeats |
| Guay flock | 15 | 14 | 0 | 0 defeats |

- The column titles are readings of the field names. Intervals are in fields named `…Frame`; the length of a frame is not stated.
- The adult Stalchild setting has 0 at once. Adult Hyrule Field uses 40 placed `StalchildAutoPlacementArea` boxes with their own counts instead; the child field has 4.
- 689 placed areas forbid automatic spawns. 75 anchors mark Guay flock and boss positions.
- `TombstoneDropManagementActor` (graveyard, both ages) can give a Poe: value 30, at most 5 at a time. The other entries are a green rupee (30) and a blue rupee (10). Whether these are percentages is not stated.
- The other manager type, `EnvAnimalMgrParam`, only spawns forest insects, no enemies.
- `CreateType` is the hash of `Guay`, `Leever` or `Stalchild`, and one flock location is `LakeHylia`. These names came from a short list of words from the setting's own file name and the program's strings. The Hyrule Field location (2358478543) has no name yet.

Kabosune's notes on these files agree, with two additions: Barinade's list is empty, and the Desert Leever pop-up times run from 0 to 98, not 28 to 82 (those are the base file's).

## Respawn settings

Each enemy names a setting. The game's save-data list then has, or does not have, a key equal to the placement id, with a reset type. Setting and reset type go together for every placed object in the game, not only enemies, apart from six painting figures:

| Setting | Enemy placements | Reset type of the id key | All placed objects with an id key |
|---|---|---|---|
| `BancResetNoItemWarp` | 955 | 280 (948), no key (7) | 948 |
| `AlwaysRespawn` | 253 | no key | 241 (nearly all chests; type 24) |
| `BancReset` | 165 | 25 (159), 280 (6) | 425 |
| `NoRespawn` | 120 | 24 | 895 |
| `Enemy_SkullKid` | 3 | 88 | 3 |
| none | 7 | no key | 15 (type 88) |

- `NoRespawn`: Gold Skulltulas (114), Anubis (4), Nabooru's Iron Knuckle (2).
- No key means the game has nowhere to save that this one was defeated. That fits "always comes back".
- 280, 25 and 88 are 24 plus 256, 1 and 64, so each setting probably adds one reset condition to 24. **Which event triggers each one is unknown**: the setting files themselves are not in the romfs, only their names.
- The seven `BancResetNoItemWarp` placements without a key are the ReDeads in the crumbling castle. The six `BancReset` ones with 280 are painting figures in the Forest Temple. Neither is explained.
- A name is not the setting: `Enemy_Amos_AlwaysRespawn` and `Enemy_ReDead_AlwaysRespawn` use `BancResetNoItemWarp`.
- Many placements have a second key, the id with bit 1 flipped (`idXor2Key`). What it stores for enemies is unknown.

OOTRR's respawn notes agree except for three kinds it calls always respawning: the fixed Leever, Dead Hand's hand and `Enemy_ReDead_AlwaysRespawn`. The files give all three `BancResetNoItemWarp`. Both claims are kept.

## Conditions on a placement

| Condition | Placements | Meaning |
|---|---|---|
| Age | 221 child, 301 adult | The scene file is for one age. The other 981 are in maps with one file for both (the same number as the community list by chance). |
| Presence flag | 223 (164 in the museum) | Placed only when a named save flag is set, or not set (`negated`). Examples: Kokiri Forest's adult enemies go after the Forest Sage step; some Gold Skulltulas need the magic bean soil flag. |
| Night | 35 | 30 Gold Skulltulas and 5 Guays carry a `Nocturnal` parameter. The hours are not stated. |
| Event | 37 | `IsIntendedForEventAppear`: mostly bosses |
| Logic module | 865, in 228 modules | Listed by name only. **Their conditions are unknown here**, including any on time, room or respawn. |

`groups` lists 71 enemy counters and 5 scrub managers with the enemies they are linked to. What a counter does when they are all defeated is in logic. `defeatCounter` and `countsOnDeath` say which kind's defeat total an enemy adds to.

## Not known

- When each reset type fires: leaving the map, warping with an item, saving, a game over, or a full day. This needs an in-game check: defeat one enemy of each setting and try each way out.
- Whether Stalchildren only come at night. [Kabosune/oot-remake-modding](https://github.com/Kabosune/oot-remake-modding/blob/df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498/docs/enemy-spawning.md) at `df9c4268` tried a changed version in the game and saw them in Hyrule Field at night as a child; the setting has no time field.
- How the spawners pick a place, and what the 32-bit `OverrideTerritoryCheckType` style values mean.
- 14 Gold Skulltula ids are used in two scene files each (`sharedIds`). They share one save key, so probably count once.

## Sources and method

- Game files: the maintainer's own copy of 1.1.1. Seven Master Quest add-on files are excluded; the base folders have none.
- [ootrando/ootrr](https://github.com/ootrando/ootrr) `ac51690`, `data/enemy_placements.json` and `data/enemy_kinds.json` [82, 84]: map name, age and respawn word only.
- [Kabosune/oot-remake-modding](https://github.com/Kabosune/oot-remake-modding) `df9c426`, `docs/enemy-spawning.md` [101]: checked against the files.
- [tustin2121/OoT26-docs](https://github.com/tustin2121/OoT26-docs) `4466f1a`, `scene_index.json` and `actor_stats.json` (1.0.0): the 893/88 and 97/112 counts.

```
python tools/build_enemy_spawns.py --romfs <your romfs> --community <folder with owner__repo copies> --out data/enemy-spawns.json
```

Without `--community` the game-file part is the same and the comparison is null. `tools/romfs.py` now also reads big-endian BYML, which the save-data list uses.
