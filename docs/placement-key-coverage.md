# 64-bit key coverage by placement source (build 1.1.1)

Machine-readable: [../data/placement-key-coverage.json](../data/placement-key-coverage.json) · schema [../schemas/placement-key-coverage.schema.json](../schemas/placement-key-coverage.schema.json).

Builds on [placement-flag-derivation.md](placement-flag-derivation.md), [hundo-gap-analysis.md](hundo-gap-analysis.md) and [key-name-recovery.md](key-name-recovery.md). Placement data was read locally; this page holds only counts, rules and category tables, no ids.

## Result

- The 11,657 `Bool64bitKey` entries split as: **6,302 explained** by the area Banc files (3,686 equal an actor's placement hash, 2,616 equal hash xor 2) and **5,355 not in any Banc file of the install**. — confirmed
- **407 of the 5,355 are proven to belong to the 12 Master Quest (`_MQ`) dungeon scenes**: they appear as `InstanceID`/`DstHash` values in the add-on-content (`AoC1`) copies of `MapParam` and `GmdReset`, whose scene lists differ from the base copies by exactly those 12 scenes (MapParam). — confirmed
- The other 4,948 are not in any file of the install (128,399 romfs entries and the main image scanned). They are most likely the same MQ dungeon placements, whose Banc files ship outside this install. — likely (size caveat below)
- No runtime id-minting rule was found; nothing suggests one. — likely

## 1. Where the ids were searched

Every romfs entry except the `Model/`, `Texture*` and `Movie*` trees (128,399 files, 0 read errors) was decompressed and searched for any of the 11,657 keys, or key xor 2, as a little-endian u64 at 0- and 4-byte alignment. The uncompressed main image was searched the same way.

| Source | New keys explained | Note |
|---|---|---|
| Banc `Actors[].Hash` (Static + Dynamic, 167 files) | 6,302 (earlier) | rule: key = hash, or hash xor 2 |
| Banc other id fields (Src/Dst/Reference/InstanceID/groups/rails) | 0 | only repeat placement ids |
| Base `BancBasedResource` MapParam/GmdReset | 0 | all already explained |
| `AoC1/Banc/BancBasedResource` MapParam + GmdReset | **407** | 318 via MapParam `InstanceID`, 89 via GmdReset; all in `_MQ` scenes |
| `PreComputedCulling/RuntimeId` (about 32,700 files) | 0 | 1,486 keys appear, all explained |
| `Phive` StaticCompoundBody / NavMesh / StitchedNavMesh | 0 | 6,142 keys appear, all explained |
| System lighting-rig settings, Pack dictionary, all other byml/bgyml/ainb/bphsc | 0 | |
| Main image | 0 | 100 explained keys occur as constants |
| AutoPlacement spawn tables | 0 | tables are keyed by names, no u64 ids |
| Save files (6 hundo slots, 6 live, 2 maintainer; 635-706 set 64-bit flags each) | 0 | none of the set flags is in the unexplained group |

Other derivations tried against all placement ids: xor of any single bit 0..63, and ±1, ±2, ±4, ±8. No match, so the xor-2 rule is the only arithmetic relation. — confirmed
Not done: decompiling an actor-spawner for id minting (nothing in the data calls for it). — open

## 2. The Master Quest finding

- The executable has MQ-mode names (`HasAoCMQ`, `SeqQueryHasAoCMQ`, `IsMQModeExist`, `SeqOneShotSetMQMode`, `QueryGameBancParamMQName`): MQ is an add-on-content mode. — likely (strings only)
- The install has Banc files for no `_MQ` scene, no `_MQ` name anywhere in the file list, and no MQ GameBancParam; only the `AoC1` resource copies mention the MQ scenes. — confirmed
- `AoC1` MapParam = base MapParam + exactly 12 scenes (Bottom of the Well, Dodongo's Cavern, Fire, Forest, Gerudo Training Ground, Ice Cavern, Inside Ganon's Castle, Jabu-Jabu, Deku Tree, Shadow, Spirit, Water). `AoC1` GmdReset adds four MQ scenes (Dodongo, Forest, Jabu-Jabu, Deku Tree). — confirmed
- Proven MQ keys per scene (MapParam + GmdReset): Forest 84, Shadow 52, Spirit 46, Deku Tree 38, Fire 36, Gerudo Training Ground 36, Jabu-Jabu 36, Water 22, Dodongo 17, Bottom of the Well 16, Ice Cavern 12, Inside Ganon's Castle 12.
- Same flag-key shape as base: the residual set has the same id / id xor 2 pair structure (2,059 pairs + 1,237 singles = 3,296 placements, against 2,322 pairs among 3,980 explained), and the same four reset classes. The hundo saves, which played no MQ, set none of them. — confirmed
- **Caveat**: the 12 base counterpart dungeons hold 1,816 explained placements; the residual holds 3,296 (ratio 1.8). MQ alone may not fill that. The surplus (up to about 1,500 placements) could be more not-installed content; no file names it. The residual has almost no class-25 keys (126, against 449 explained), so it is dungeon-like, not overworld-like. — open

## 3. What the explained keys are (6,302)

Category from the placed actor's class (rule-based on class name); form = which of hash / hash xor 2 equals the key; reset class = the GameDataList reset column (24, 25, 88, 280).

| Category | Keys | key = hash | key = hash xor 2 | Reset classes |
|---|---|---|---|---|
| Chest (incl. NoBake, shop and glass-truth chests) | 424 | 212 | 212 | 24 |
| Gold Skulltula | 200 | 100 | 100 | 24 |
| Heart (piece / container / recovery) | 46 | 46 | 0 | 24 |
| Rupee pickup (incl. silver rupee tokens, silver-rupee counters) | 214 | 214 | 0 | 24 |
| Enemy | 2,103 | 1,122 | 981 | 280:954, 24:987, 25:159, 88:3 |
| Pot | 1,073 | 511 | 562 | 88:511, 24:562 |
| Grass / plant / tree / beehive | 395 | 144 | 251 | 24:251, 88:144 |
| Rock (lift / bombable) | 517 | 281 | 236 | 24:350, 88:167 |
| Other breakable (crates, ice pillars, cracked walls, icicles, palm fruit) | 493 | 353 | 140 | 88:305, 24:188 |
| Fairy (fairy spirit, butterfly-to-fairy) | 199 | 177 | 22 | 25:155, 88:22, 24:22 |
| Shop item / board | 138 | 138 | 0 | 25:135, 24:3 |
| Animal (fish etc.) | 40 | 40 | 0 | 88 |
| Spawner / enemy counter / supply-reset actor | 218 | 196 | 22 | 88:125, 24:93 |
| Other | 242 | 152 | 90 | 24:227, 88:15 |

Rules seen in the table (likely, from 6,302 mapped keys):
- Reset class 280 is only ever the key of an enemy placement (954 keys); 25 marks fairies, shop items and scrub-type enemies; 88 and 24 are the two states of breakables (key = hash is class 88 for pots, key = hash xor 2 is class 24).
- A chest or Gold Skulltula has both forms in the data (2 keys per placement, both class 24); a rupee or heart has only the hash form.

Explained keys per area: Hyrule Field 639, Shadow 328, Spirit 310, Ice Cavern 308, Kokiri Forest 307, Dream World (boss/enemy rooms) 303, Inside Ganon's Castle 300, Fire 281, Bottom of the Well 257, Dodongo 239, Desert Colossus 237, Market 233, Water 206, Forest 198, Kakariko 192, Jabu-Jabu 175, Deku Tree 168, Goron City 163, Gerudo Training Ground 155, Lost Woods 155, Zora's River 151, DM Crater 148, DM Trail 148, Gerudo Fortress 120, Gerudo Valley 114, Graveyard 111, Sacred Forest Meadow 107, Zora's Fountain 87, Zora's Domain 75, Hyrule Castle 49, Haunted Wasteland 36, Ganon's Castle 2. The 12 base dungeons hold 2,925 keys (1,816 placements). Full area × category matrix is in the JSON.

## 4. What the 5,355 unexplained keys are (by shape)

Category is inferred from the pair shape (reset class of the two keys in an id / id xor 2 pair), using how the same shapes resolve among explained keys. Expected keys per category: enemy about 1,965, pot 892, rock 429, other breakable 413, chest 345, plant/tree 336, other 220, rupee 197, spawner/counter 193, Gold Skulltula 163, fairy 82, shop 43, heart 42, animal 35. — guess (statistical, not per id)

Unambiguous shapes: 957 keys with reset class 280 are enemy-defeated flags (about 926 placements). The 352 placements with two class-24 keys are chests / Gold Skulltulas / rocks / breakables (explained mix: 212 chests, 100 Gold Skulltulas, 68 rocks, 48 breakables). Per-shape mix tables are in the JSON (`sigTable`).

Residual reset classes: 24: 3,160; 88: 1,112; 280: 957; 25: 126.

## 5. For the checklist and tracker

| Class | Categories | Keys explained | Use |
|---|---|---|---|
| Real collectibles | chest, Gold Skulltula, heart | 670 | checklist-worthy candidates; the 107 save-gap flags were mostly world-object states and only 3 chests, see hundo-gap-analysis |
| Counters | rupee pickups, enemy defeated | 2,317 | only for completion percentages; rupees and enemies respawn or are not items |
| World-state noise | pots, grass, rocks, breakables, spawners, animals, fairies, shop, other | 3,315 | do not track |

- For a normal (non-MQ) game, the 6,302 explained keys already cover every placement that exists in the install; the 5,355 residual keys cannot be set by it, so a tracker can ignore them. Evidence: no save in the set has any. — likely
- If MQ is ever enabled on this build, ids for its chests and Gold Skulltulas would need the MQ Banc files, which this install lacks. Expected size (guess): about 350 chest keys and about 160 Gold Skulltula keys.
- To tell a chest from a rock by key, use the placement actor class, not the key form; the shape alone (two class-24 keys) is ambiguous between chest, Skulltula, rock.

## 6. Not determined

- Which of the 4,948 unattributed keys belong to which MQ scene (needs the MQ Banc files).
- The 1.8× surplus over the base dungeons (see §2).
- Whether any runtime code mints ids; not decompiled.
- The meaning of the reset-class numbers (24 / 25 / 88 / 280) beyond the correlations above.

Evidence: scripts run locally against the maintainer's install on build 1.1.1; confidence per row as marked.
