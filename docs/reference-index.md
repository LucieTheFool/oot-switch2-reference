# Full index: datasets, fields, lookup and export

[README](../README.md) · [Credits](../CREDITS.md) · [machine-readable](../data/reference-index.json) ([schema](../schemas/reference-index.schema.json)) · [how to contribute](contributing.md)

- [Look something up](#look-something-up)
- [Follow a fact to its source](#follow-a-fact-to-its-source)
- [Export the data](#export-the-data)
- [Field dictionary](#field-dictionary)
- [All datasets](#all-datasets)
- [Add a dataset](#add-a-dataset)

The tools need Python 3.13 and `pip install mmh3`. They read only this repository and work offline.

## Look something up

```
python tools/lookup.py NAME
```

NAME is an actor, item, scene, flag, key name, key hash (`0x1D1793E9`) or placement ID (`2967378296224661060`). A key name also finds its hash, a hash finds its name, and a placement ID finds the save keys made from it. Every record comes with its source and confidence.

| Option | Does |
|---|---|
| `--follow` | also looks up the location's ID, save flag and reward |
| `--dataset shop-stock` | searches one dataset |
| `--all`, `--full` | every record; whole records |
| `--json` | output for programs |

**Example: from an actor to its location and reward**

```
python tools/lookup.py Obj_TBox_A_01_memo11 --follow
```

```
Location and reward
  Obj_TBox_A_01_memo11 -> Hyrule Field Chest (Obj_Heart_Piece) (HyruleField_Adult_Dynamic, HyruleField_Child_Static, ID 2967378296224661060) -> Obj_Heart_Piece
    save flag 0xDA9DFF2C · checklist heart_pieces.035 · likely · hiKareeem/Clawshot@ae01d560, ootrando/ootrr@ac516908
```

Below that it lists what the other datasets know: position, drop table, the button action, who checks the flag, and more.

One chest uses this actor. It stands in Hyrule Field, holds a Piece of Heart, sets flag `0xDA9DFF2C` when opened, and is row `heart_pieces.035` of the checklist. The location's name is Clawshot's; the object, reward and flag come from the game files.

## Follow a fact to its source

| Origin | Fact | Where it is | Evidence |
|---|---|---|---|
| Community | Key `0x0EA180A0` is named `IsGoBackHome.11271556320072678979` | [key-name-leads.json](../data/key-name-leads.json) | The name is from OOTRR's [flag list](https://github.com/ootrando/ootrr/blob/1e9248f5/data/flag_names.tsv); our part is the hash match ([page](key-name-leads.md)) |
| Game files, read here | Queen Gohma's first stun window is 180 frames | [boss-mechanics.json](../data/boss-mechanics.json) | Each number names its parameter ([page](boss-mechanics.md)) |
| Save files | Keys with reset value 24 survive leaving an area | [reset-types.md](reset-types.md) | Up to 176 chests from 42 areas are set at once in one save |
| Seen in the running game | Flag `0xBCE05898CE61F1C0` is a Gold Skulltula in the Deku Tree | [checklist.json](../data/checklist.json), `gold_skulltulas.001` | It was seen set at the moment of the pickup ([page](checklist.md)) |
| Community and own | The example above | [location-checks.json](../data/location-checks.json) | Clawshot's record, looked up by ID in the game files ([page](location-checks.md)) |

## Export the data

```
python tools/export_reference.py --out FOLDER
python tools/export_reference.py --out FOLDER --format csv --dataset shop-stock --dataset items
```

- FOLDER must be outside this repository. Exports are not committed.
- JSON Lines gives one file per dataset, CSV one per table.
- Every record carries its id, build, confidence, origin, sources, licence and notice. `NOTICES.md`, `CREDITS.md`, `LICENSE` and `manifest.json` (with checksums) are written next to the data. **Keep them with it.**
- Fields marked private or restricted are left out; the manifest lists each one with the reason.
- The records of the tables listed below are exported. Totals and notes at the top of a data file are not.
- The same data gives the same files, byte for byte.

**Record ids** look like `location-checks:records:2967378296224661060`: dataset, table, record. The index says what the last part is made of. Where it says `content`, the record has no name of its own: the last part is a checksum and changes only when the record does.

## Field dictionary

<!-- generated: fields -->
| Field | What it means | Where the same name means something else |
|---|---|---|
| `id` | On placed objects: the placement ID, an exact unsigned 64-bit number written as decimal text. Never read it as a floating-point number. | **100% checklist, Logic: what each check needs, Threads of Time log, Areas and dungeon rooms:** a short name made up here, such as `heart_pieces.035` or a stage name<br>**Randomizer locations:** the randomizer's own location name; placement IDs are in `placementIds`<br>**Dialogue choices:** a running number inside this file<br>**Mods survey:** the GameBanana mod number<br>**Open questions, Amiibo, Minigames and fishing, How Ocarina Atlas reads memory, Flag groups, What a 100% save adds, Mod addresses checked, Where live state sits, Day, night and lighting hours, Safe editing:** a short name for the row<br>**Boss fights, Location checks, Exits, entrances and grottos:** a placement ID on objects, a short name on fights, groups of checks and maps |
| `hash` | The 32-bit save key as `0x` and 8 hex digits: Murmur3 x86_32, seed 0, of the key name. | **Loot and drops, Damage, Enemy placements:** the same kind of hash as a plain number, usually of a parameter value and not of a save key<br>**Amiibo:** in the scan log, the hash of a member name |
| `key` | A save key: a 32-bit hash, a 64-bit flag (`0x` and 16 hex digits) or a key name. | **Placed objects, Dungeon chests:** the **reset value** of the save key made from the ID, or `None`; the key itself is in `openFlag` for chests<br>**Dungeon routes:** the kind of dungeon key a door needs: `small` or `boss`<br>**Link's movement:** the number of a button action<br>**Damage, Enemy behaviour:** a name inside the actor's own files<br>**Boss fights:** a name in the boss's own working memory, which is not saved |
| `keyXor2` | The same as `key` in the object tables, for the second save key made from the ID with bit 1 flipped (`id xor 2`). |  |
| `name` | The key's name when it is known. A name counts as recovered only when it reproduces the hash. | **100% checklist, Location checks, Randomizer locations:** a place or item name for people; in the last two it is the randomizer's<br>**Areas and dungeon rooms, Loot and drops:** the game's internal name |
| `flag` | The name of a yes/no save key. | **Location checks:** an object with the key, how its name is built (`form`), its reset value and whether it survives an area change<br>**Randomizer locations:** an object with the flag and its role in the randomizer's logic |
| `actor` | The game's internal actor name, the same in every dataset. One actor usually has many placements. |  |
| `scene` | A scene file, with age and layer in its name: `BottomOfTheWell_Dynamic`. |  |
| `map` | A map without age or layer: `BottomOfTheWell`. |  |
| `stage` | A stage as the area list names it. In dungeon tables it is the dungeon. |  |
| `room` | The dungeon room number, counted from 0. The number inside a logic file's name is **not** this number. |  |
| `resetType` | What clears the key, as a set of bits. 24 survives an area change, 280 does not. See docs/reset-types.md. |  |
| `reset` | Short form of `resetType`. | **Enemy placements:** an object: the respawn setting with the reset values it leads to<br>**Community field names checked:** how many reset values were compared with another project |
| `confidence` | `confirmed`, `likely` or `guess`; see README.md. At the top of a file it holds for every record that has none of its own. | **Mods survey, Names from mod notes, From object to save flag:** also `confirmed-by-reproduction`: the name reproduces the hash exactly. That says the name is right, not that anyone saw what it does |
| `status` | How far one row got. It is not the confidence scale. | **Zelda Notes medals and Hall statues:** used in place of confidence: `verified in game` and similar<br>**In-game test session:** whether a test step was done |
| `evidence` | One line saying how the row is known. |  |
| `type` | The value type of a save key: Bool, Int, UInt, Enum and so on. | **Barriers, volumes and paths:** the shape or kind of a zone or path<br>**Damage, Loot and drops:** the kind of weapon or drop<br>**Camera, animation and sound:** the kind of camera, area or effect |
| `saveFile` | Which save file holds the key: 0 `progress.sav`, 1 `option.sav`, 2 `caption.sav`, 3 `account.sav`, -1 not saved. |  |
| `logic` | The logic files that use the object, by name. | **Placed objects:** positions in the file's own `logicModules` list; lookup and export print the names<br>**Randomizer locations:** the randomizer's own requirement rules<br>**Enemy behaviour:** how conditions are joined: `And` or `Or` |
| `savesSet` | In how many local saves the flag is set. It shows a state, not when or why it was set. |  |
| `item` | The game's internal item name. |  |
| `reward` | The internal name of what the location gives, from the game files. |  |
| `communityReward` | The reward as the community project lists it, kept next to `reward` for comparison. |  |
| `age` | Which Link it is for: child, adult or both. |  |
| `era` | Which version of the map: child, adult or any. |  |
| `commit` | The exact revision of a community project that was read. |  |
| `unknown` | Something the source does not settle. Unknown is never the same as no or zero. |  |
<!-- end of generated part -->

## All datasets

**Licence for all of them:** our own work is [MIT](../LICENSE). Facts from others keep the credit and terms of their project, named in each entry and in [CREDITS](../CREDITS.md).

<!-- generated: datasets -->
72 datasets with 79,873 main records. All are for build 1.1.1 unless a row says otherwise.

### Save files and editing

#### Save file format

`save-format` · Header, sections, value types, key hashing and a round-trip test vector.

- **Records:** 5; each is one port and where it keeps its saves. Also: one open question (7).
- **Key fields:** `ports`, `hashing`, `testVector`
- **Confidence:** 1 confirmed, 1 likely, 1 guess
- **Read:** [save-format.md](save-format.md) · [save-format.json](../data/save-format.json) · [schema](../schemas/save-format.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-12
- **Comes from:** save files, our own reading of the game files or code, community
- **Found by others:** Bomb Flower's independent field list confirmed the layout and corrected the type of two area keys to 32-bit. Sources: [dazemc/bomb-flower](https://github.com/dazemc/bomb-flower/tree/fc0ec7e261662bff644cce0741973831e80d1566) `fc0ec7e2` (MIT): its field list, to cross-check hashes and types.
- **Added or tested here:** The layout, the hash rule and the test vector, read from saves and the game's key list.

#### Safe editing

`write-recipes` · Which keys are safe to write, what must change with them, and the live-write rules.

- **Records:** 12; each is one edit with every write it needs. Also: one rule for writing live memory (11); one rule for writing a save file (6); one group of keys by how safe it is (5); one thing that must stay true (5); one open question (9).
- **Key fields:** `id`
- **Confidence:** 14 confirmed, 12 likely, 2 guess
- **Read:** [editing.md](editing.md) · [write-recipes.json](../data/write-recipes.json) · [schema](../schemas/write-recipes.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-16
- **Comes from:** save files, seen in the running game
- **Added or tested here:** Built from save comparisons and writes tried in the running game.

#### Equipment and D-pad

`equipment-and-dpad` · What is worn, what sits on the D-pad, and how to edit both.

- **Records:** 21; each is one save key. Also: one item and the text stored for it (30); one edit (10); one function in the program (6).
- **Key fields:** `hash`, `slot`, `row`
- **Confidence:** 8 confirmed, 24 likely, 5 guess
- **Read:** [equipment-and-dpad.md](equipment-and-dpad.md) · [equipment-and-dpad.json](../data/equipment-and-dpad.json) · [schema](../schemas/equipment-and-dpad.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-16
- **Comes from:** save files, our own reading of the game files or code
- **Added or tested here:** 19 progress files compared, plus a reading of the program.

#### Scarecrow's Song

`scarecrow-song` · The four song records, note numbers, timing data and an edit recipe.

- **Records:** 4; each is one save key. Also: one progress key of the scarecrows (9); one open question (4).
- **Key fields:** `hash`, `name`
- **Confidence:** 2 confirmed, 2 likely
- **Read:** [scarecrow-song.md](scarecrow-song.md) · [keys/scarecrow.md](keys/scarecrow.md) · [scarecrow-song.json](../data/scarecrow-song.json) · [schema](../schemas/scarecrow-song.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-16
- **Comes from:** save files, our own reading of the game files or code
- **Added or tested here:** 19 saves compared (14 with the song), plus a reading of the program.

#### How the game writes saves

`gamedata-container-path` · Where the program builds, reads and commits each save file.

- **Records:** 4; each is one save file. Also: one function in the program (15); one comparison with real saves (9).
- **Key fields:** `file`, `mainOffset`
- **Confidence:** 4 confirmed, 14 likely, 1 guess
- **Read:** [gamedata-container-path.md](gamedata-container-path.md) · [gamedata-container-path.json](../data/gamedata-container-path.json) · [schema](../schemas/gamedata-container-path.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-16
- **Comes from:** our own reading of the game files or code, save files, community
- **Found by others:** The layout was compared with gamedatalib; its header size differs from ours. Sources: [McSpazzy/gamedatalib](https://github.com/McSpazzy/gamedatalib/tree/7a285d63a281819b3a51568eb5ef1c68fee959fc) `7a285d63` (MIT): file layout, compared.
- **Added or tested here:** Read from the program and checked against 28 save files.

#### Public save editors compared

`save-editor-coverage` · What public editors know that our key lists lack, and where they disagree.

- **Records:** 2,179; each is one editor field that is also in our key lists. Also: one editor field that is not in our key lists (29,601); one field where an editor and this reference disagree (4); one name an editor offers for an unnamed key (66); one field whose type the editors report differently (6).
- **Key fields:** `hash`, `name`, `type`
- **Confidence:** 21,163 likely, 10,693 guess
- **Read:** [save-editor-coverage.md](save-editor-coverage.md) · [save-editor-coverage.json](../data/save-editor-coverage.json) · [schema](../schemas/save-editor-coverage.schema.json) · [`tools/save_editor_coverage.py`](../tools/save_editor_coverage.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** community
- **Found by others:** All field names and meanings listed per editor are the editors' own work. Sources: [Traiver/OOT-SW2SE](https://github.com/Traiver/OOT-SW2SE/tree/738bd1dd) `738bd1dd` (MIT): field catalogue; [mrissaoussama/oot26-save-editor](https://github.com/mrissaoussama/oot26-save-editor/tree/fe630bb3539c88c5525d3e37bc36bd0c203e2815) `fe630bb3` (no licence declared): field and flag lists; [ZhaowTao/oot-sw2-save](https://github.com/ZhaowTao/oot-sw2-save/tree/34f453c3) `34f453c3` (MIT): field dictionary.
- **Added or tested here:** The comparison, and recomputing every name's hash.
- **Left out of exports:** `matched` (this editor declares no licence, so its list is not handed on); `missing` (this editor declares no licence, so its list is not handed on); `referenceConflicts` (this editor declares no licence, so its list is not handed on); `editorMeaning` (the editors' own wording).

### Save keys and their names

#### Save keys by category

`keys` · Every identified 32-bit key: name, type, meaning, default and what clears it.

- **Records:** 968; each is one save key.
- **Key fields:** `hash`, `name`, `drives`
- **Confidence:** 182 confirmed, 781 likely, 5 guess
- **Read:** [keys/index.md](keys/index.md) · [cutscene-event-seen.json](../data/keys/cutscene-event-seen.json) · [dungeon-map-compass-keys.json](../data/keys/dungeon-map-compass-keys.json) · [enemies-defeated-count.json](../data/keys/enemies-defeated-count.json) · [item-owned.json](../data/keys/item-owned.json) · [masks.json](../data/keys/masks.json) · [minigame.json](../data/keys/minigame.json) · [other.json](../data/keys/other.json) · [player-status.json](../data/keys/player-status.json) · [pouch-contents.json](../data/keys/pouch-contents.json) · [quest-story-progress.json](../data/keys/quest-story-progress.json) · [room-door-puzzle.json](../data/keys/room-door-puzzle.json) · [scarecrow.json](../data/keys/scarecrow.json) · [shop.json](../data/keys/shop.json) · [time-of-day.json](../data/keys/time-of-day.json) · [where-you-got-it.json](../data/keys/where-you-got-it.json) · [zelda-notes-stats.json](../data/keys/zelda-notes-stats.json) · [schema](../schemas/keys/key-category.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** save files, our own reading of the game files or code, seen in the running game, community
- **Found by others:** Names marked `editorLead` come from public save editors. Where Clawshot, OOTRR or Bomb Flower helped, the row's evidence says so. Sources: [Traiver/OOT-SW2SE](https://github.com/Traiver/OOT-SW2SE/tree/738bd1dd) `738bd1dd` (MIT): name leads; [mrissaoussama/oot26-save-editor](https://github.com/mrissaoussama/oot26-save-editor/tree/fe630bb3539c88c5525d3e37bc36bd0c203e2815) `fe630bb3` (no licence declared): name leads; [ZhaowTao/oot-sw2-save](https://github.com/ZhaowTao/oot-sw2-save/tree/34f453c3) `34f453c3` (MIT): name leads; [hiKareeem/Clawshot](https://github.com/hiKareeem/Clawshot) (MIT with attribution requirements (NOTICE)): item and event findings; [ootrando/ootrr](https://github.com/ootrando/ootrr) (GPL-3.0-or-later): one small-key name; [dazemc/bomb-flower](https://github.com/dazemc/bomb-flower/tree/fc0ec7e261662bff644cce0741973831e80d1566) `fc0ec7e2` (MIT): the type of two area keys.
- **Added or tested here:** Meanings, defaults and evidence, from saves, the game's key list and play.

#### 64-bit object flags

`keys64` · Flags of placed objects: Gold Skulltulas and some heart pieces.

- **Records:** 122; each is one 64-bit flag.
- **Key fields:** `key`, `drives`
- **Confidence:** 15 confirmed, 107 likely
- **Read:** [keys64.md](keys64.md) · [keys64.json](../data/keys64.json) · [schema](../schemas/keys64.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-11-22
- **Comes from:** save files, seen in the running game, community
- **Found by others:** Clawshot's placement IDs led to the flags that were not seen in play; each row says so. Sources: [hiKareeem/Clawshot](https://github.com/hiKareeem/Clawshot) (MIT with attribution requirements (NOTICE)): Skulltula placement IDs.
- **Added or tested here:** Flags seen set at pickup, and the check of every flag in saves.

#### Allowed values

`enums` · Every value the 144 enum keys can hold: bottles, quest steps, options.

- **Records:** 144; each is one enum key with its values. Also: one text id used by equipment keys (47).
- **Key fields:** `hash`, `name`, `values`
- **Confidence:** 7 confirmed, 98 likely, 86 guess
- **Read:** [enums.md](enums.md) · [enums.json](../data/enums.json) · [schema](../schemas/enums.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-11-30
- **Comes from:** our own reading of the game files or code, save files
- **Added or tested here:** Read from the game's key list; every value name's hash was recomputed.

#### Flag groups

`flag-groups` · How many flags each group has, such as items, songs and events.

- **Records:** 19; each is one group of flags.
- **Key fields:** `id`, `count`
- **Confidence:** likely: counted from key names
- **Read:** [areas.md](areas.md) · [flag-groups.json](../data/flag-groups.json) · [schema](../schemas/flag-groups.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-11-22
- **Comes from:** our own reading of the game files or code
- **Added or tested here:** Counted from the identified keys.

#### Recovered key names, pass 1

`key-name-recovery` · Names for 13,178 of 14,997 keys, each reproducing the hash exactly.

- **Records:** 13,178; each is one key and its recovered name.
- **Key fields:** `hash`, `name`
- **Confidence:** 9,234 confirmed-by-reproduction, 3,944 likely
- **Read:** [key-name-recovery.md](key-name-recovery.md) · [key-name-recovery.json](../data/key-name-recovery.json) · [schema](../schemas/key-name-recovery.schema.json) · [`tools/key_name_recovery.py`](../tools/key_name_recovery.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** Some candidate names were first published in OOTRR's flag list. Sources: [REALAZK/ootrr](https://github.com/ootrando/ootrr/tree/1e9248f5) `1e9248f5` (GPL-3.0-or-later): public flag names, as candidates.
- **Added or tested here:** The naming rules and the hash checks against the game's key list.

#### Recovered key names, pass 2

`key-name-recovery-2` · 249 more names, and which name patterns do not work.

- **Records:** 249; each is one key and its recovered name.
- **Key fields:** `hash`, `name`
- **Confidence:** 249 confirmed-by-reproduction
- **Read:** [key-name-recovery-2.md](key-name-recovery-2.md) · [key-name-recovery-2.json](../data/key-name-recovery-2.json) · [schema](../schemas/key-name-recovery-2.schema.json) · [`tools/key_name_recovery2.py`](../tools/key_name_recovery2.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code
- **Added or tested here:** The naming rules and the hash checks.

#### Recovered key names, pass 3

`key-name-recovery-3` · 107 more names; what is still unnamed.

- **Records:** 107; each is one key and its recovered name.
- **Key fields:** `hash`, `name`
- **Confidence:** 69 confirmed-by-reproduction, 38 likely
- **Read:** [key-name-recovery-3.md](key-name-recovery-3.md) · [key-name-recovery-3.json](../data/key-name-recovery-3.json) · [schema](../schemas/key-name-recovery-3.schema.json) · [`tools/key_name_recovery3.py`](../tools/key_name_recovery3.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code
- **Added or tested here:** The naming rules and the hash checks.

#### Names from OOTRR

`key-name-leads` · 53 unnamed keys whose hash equals a public OOTRR flag name.

- **Records:** 53; each is one key and the name that fits it. Also: one family of names we lack (12).
- **Key fields:** `hash`, `candidateName`
- **Confidence:** 53 likely
- **Read:** [key-name-leads.md](key-name-leads.md) · [key-name-leads.json](../data/key-name-leads.json) · [schema](../schemas/key-name-leads.schema.json) · [`tools/key_name_leads.py`](../tools/key_name_leads.py)
- **Build and date:** 1.1.1, updated 2026-12-16
- **Comes from:** community
- **Found by others:** The names are OOTRR's. Sources: [REALAZK/ootrr](https://github.com/ootrando/ootrr/tree/1e9248f5) `1e9248f5` (GPL-3.0-or-later): data/flag_names.tsv, 4,061 names.
- **Added or tested here:** The hash match against our unnamed keys.

#### Names from mod notes

`key-name-leads-mods` · Magic, rupee and pouch-limit key names published with mods.

- **Records:** 13; each is one key and the name that fits it. Also: one struct member name (15).
- **Key fields:** `hash`, `name`
- **Confidence:** 23 confirmed-by-reproduction, 5 likely
- **Read:** [key-name-leads-mods.md](key-name-leads-mods.md) · [key-name-leads-mods.json](../data/key-name-leads-mods.json) · [schema](../schemas/key-name-leads-mods.schema.json) · [`tools/key_name_leads_mods.py`](../tools/key_name_leads_mods.py)
- **Build and date:** 1.1.1, updated 2026-12-16
- **Comes from:** community
- **Found by others:** The names come from the mods' notes and files. Sources: [GameBanana mod pages](https://gamebanana.com/games/26242) (no licence declared): notes and files of the surveyed mods.
- **Added or tested here:** The hash match and the type check against the game's key list.

#### Community field names checked

`field-reconciliation` · Which community names for save fields hold, with eight corrections.

- **Records:** 26; each is one key with competing names. Also: one key with a proposed name (21); one proposed correction (33).
- **Key fields:** `hash`, `labels`
- **Confidence:** likely for the whole file
- **Read:** [field-reconciliation.md](field-reconciliation.md) · [field-reconciliation.json](../data/field-reconciliation.json) · [schema](../schemas/field-reconciliation.schema.json) · [`tools/build_field_reconciliation.py`](../tools/build_field_reconciliation.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, save files, community
- **Found by others:** The competing names are from the three projects; each label names its source. Sources: [PracticeROM/sloperina](https://github.com/PracticeROM/sloperina/tree/0459b7a2bff5e0aa4fe44173436730cfab6d11b6) `0459b7a2` (GPL-3.0): field list; [mrissaoussama/oot26-save-editor](https://github.com/mrissaoussama/oot26-save-editor/tree/fe630bb3539c88c5525d3e37bc36bd0c203e2815) `fe630bb3` (no licence declared): field list; [ootrando/ootrr](https://github.com/ootrando/ootrr/tree/ac51690817cffe63d3fb201b8ed88cdb935753e0) `ac516908` (GPL-3.0-or-later): flag names.
- **Added or tested here:** The check against the game's own key list, its name order and local saves.

#### From object to save flag

`placement-flag-derivation` · How a placed object's ID becomes its save key.

- **Records:** 10; each is one kind of flag and how its name is built. Also: one rule (9); one function in the program (10).
- **Key fields:** `struct`, `memberRule`
- **Confidence:** 2 confirmed, 3 confirmed-by-reproduction, 24 likely
- **Read:** [placement-flag-derivation.md](placement-flag-derivation.md) · [placement-flag-derivation.json](../data/placement-flag-derivation.json) · [schema](../schemas/placement-flag-derivation.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-16
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** OOTRR's flag names and both randomizers' object IDs tested the rule; some function names are Kabosune's. Sources: [REALAZK/ootrr](https://github.com/ootrando/ootrr/tree/1e9248f5) `1e9248f5` (GPL-3.0-or-later): public flag names, to test the rule; [hiKareeem/Clawshot](https://github.com/hiKareeem/Clawshot/tree/fd03e78b) `fd03e78b` (MIT with attribution requirements (NOTICE)): object IDs, to test the rule; [Kabosune/oot-remake-modding](https://github.com/Kabosune/oot-remake-modding/tree/df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498) `df9c4268` (MIT with attribution requirements): symbol names.
- **Added or tested here:** The rule itself, read from the program.

#### Where the 64-bit keys come from

`placement-key-coverage` · Which of the 11,657 object flags belong to a placed object or to Master Quest.

- **Records:** 10; each is one place that was searched. Also: one area and its key counts (32); one group a tracker can use (3).
- **Key fields:** `class`, `explainedKeys`
- **Confidence:** 9 confirmed, 1 guess
- **Read:** [placement-key-coverage.md](placement-key-coverage.md) · [placement-key-coverage.json](../data/placement-key-coverage.json) · [schema](../schemas/placement-key-coverage.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-16
- **Comes from:** our own reading of the game files or code, save files
- **Added or tested here:** Counted from the area files and saves.

#### The game's key list

`gamedatalist-facts` · Format and counts of the list that defines all 26,654 keys.

- **Records:** 26; each is one value type and its counts. Also: one reset value and how many keys use it (19).
- **Key fields:** `perType`, `resetTypeTotals`
- **Confidence:** confirmed: counted directly from the file
- **Read:** [gamedatalist-facts.md](gamedatalist-facts.md) · [gamedatalist-facts.json](../data/gamedatalist-facts.json) · [schema](../schemas/gamedatalist-facts.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-16
- **Comes from:** our own reading of the game files or code
- **Added or tested here:** Read from the maintainer's own copy; no names are inside the file.

#### Key list record formats

`gamedatalist-record-formats` · Record layouts, expression codes and reset bits.

- **Records:** 26; each is one record type. Also: one mod and what it changed in the list (10).
- **Key fields:** `mod`, `recordLayouts`
- **Confidence:** 16 confirmed, 11 likely, 4 guess
- **Read:** [gamedatalist-record-formats.md](gamedatalist-record-formats.md) · [gamedatalist-record-formats.json](../data/gamedatalist-record-formats.json) · [schema](../schemas/gamedatalist-record-formats.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** The mods' changed lists showed which fields can be edited. Sources: [GameBanana mod pages](https://gamebanana.com/games/26242) (no licence declared): 17 modified key lists.
- **Added or tested here:** The comparison with the unmodified list.

#### Key tables in the program

`gamedata-key-tables` · How the running program looks a key up.

- **Records:** 5; each is one table of values. Also: one further value type (21).
- **Key fields:** `type`, `count`
- **Confidence:** 5 likely
- **Read:** [gamedata-key-tables.md](gamedata-key-tables.md) · [gamedata-key-tables.json](../data/gamedata-key-tables.json) · [schema](../schemas/gamedata-key-tables.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-16
- **Comes from:** our own reading of the game files or code
- **Added or tested here:** Read from the program and compared with the key list.

#### N64 flag names

`oot-original-flag-crosswalk` · Original N64 flags matched by meaning to remake keys (53 of 364).

- **Records:** 364; each is one N64 flag.
- **Key fields:** `name`, `ourKeys`, `hash64`
- **Confidence:** 38 likely, 15 guess
- **Read:** [oot-original-flag-crosswalk.md](oot-original-flag-crosswalk.md) · [oot-original-flag-crosswalk.json](../data/oot-original-flag-crosswalk.json) · [schema](../schemas/oot-original-flag-crosswalk.schema.json) · [`tools/oot_flag_crosswalk.py`](../tools/oot_flag_crosswalk.py)
- **Build and date:** 1.1.1, updated 2026-12-16
- **Comes from:** community
- **Found by others:** Names and bit positions come from the N64 decompilation. Sources: [zeldaret/oot](https://github.com/zeldaret/oot/tree/9c488d1f) `9c488d1f` (no licence declared): flag names and bit positions.
- **Added or tested here:** The match by meaning. It says nothing about how the remake works inside.

### Checks, logic and completion

#### 100% checklist

`checklist` · Every item and location with the save key that marks it done.

- **Records:** 339; each is one thing to find or do. Also: one checklist category (21).
- **Key fields:** `id`, `keys`, `doneWhen`
- **Confidence:** 59 confirmed, 280 likely
- **Read:** [checklist.md](checklist.md) · [checklist.json](../data/checklist.json) · [schema](../schemas/checklist.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-16
- **Comes from:** save files, seen in the running game, our own reading of the game files or code
- **Added or tested here:** Checked against 12 save copies; rows marked confirmed were seen changing in play.

#### Location checks

`location-checks` · 742 community locations looked up in the game files, with reward and flag. Also lists checks a tracker does not have yet.

- **Records:** 742; each is one location with its object, reward and save flag. Also: one location only OOTRR has (66); one group of checks missing from the checklist (10); one trap chest (6).
- **Key fields:** `id`, `actor`, `reward`, `flag`, `checklist`
- **Confidence:** likely for the whole file
- **Read:** [location-checks.md](location-checks.md) · [location-checks.json](../data/location-checks.json) · [schema](../schemas/location-checks.schema.json) · [`tools/build_location_checks.py`](../tools/build_location_checks.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** community, our own reading of the game files or code, save files
- **Found by others:** The list of locations and their names are Clawshot's; grades are OOTRR's. Sources: [hiKareeem/Clawshot](https://github.com/hiKareeem/Clawshot/tree/ae01d560dead9568befd1420af9fcf229ecf2361) `ae01d560` (MIT with attribution requirements (NOTICE)): the 742 records and their names; [ootrando/ootrr](https://github.com/ootrando/ootrr/tree/ac51690817cffe63d3fb201b8ed88cdb935753e0) `ac516908` (GPL-3.0-or-later): grades and further locations.
- **Added or tested here:** Object, reward, flag and reset value from the game files, and how many saves hold the flag.

#### Logic: what each check needs

`logic` · Region, age, items and songs per check, without tricks.

- **Records:** 313; each is one check and what it needs. Also: one region and its exits (33); one test on the save (119); one named combination of tests (50); one chain of quest steps (7); one difference from the N64 game (12).
- **Key fields:** `id`, `needs`
- **Confidence:** 15 confirmed, 300 likely, 10 guess
- **Read:** [logic.md](logic.md) · [logic.json](../data/logic.json) · [schema](../schemas/logic.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** save files, community
- **Found by others:** Public remake guides and well-known rules of the original game; no project's logic was copied.
- **Added or tested here:** The rules as written here, and the checks against saves.

#### Randomizer locations

`randomizer-crossref` · OOTRR and Clawshot locations matched to save keys and logic.

- **Records:** 2,324; each is one location in one randomizer.
- **Key fields:** `id`, `placementIds`, `flags`, `ourKeys`
- **Confidence:** 2,315 likely, 9 guess
- **Read:** [randomizer-crossref.md](randomizer-crossref.md) · [randomizer-crossref.json](../data/randomizer-crossref.json) · [schema](../schemas/randomizer-crossref.schema.json) · [`tools/randomizer_crossref.py`](../tools/randomizer_crossref.py)
- **Build and date:** 1.1.1, updated 2026-12-16
- **Comes from:** community
- **Found by others:** Locations, names and logic are the two randomizers' work. Sources: [REALAZK/ootrr](https://github.com/ootrando/ootrr/tree/1e9248f5) `1e9248f5` (GPL-3.0-or-later): locations, flags and logic; [hiKareeem/Clawshot](https://github.com/hiKareeem/Clawshot/tree/fd03e78b) `fd03e78b` (MIT with attribution requirements (NOTICE)): locations, items and logic.
- **Added or tested here:** The links to our keys, checklist and logic.

#### What a 100% save adds

`hundo-gap-analysis` · Extra flags in a 100% save, more completion evidence, `fasttravel.sav`.

- **Records:** 7; each is one possible addition to the checklist. Also: one checklist category, counted in two saves (21).
- **Key fields:** `id`
- **Confidence:** 7 likely
- **Read:** [hundo-gap-analysis.md](hundo-gap-analysis.md) · [hundo-gap-analysis.json](../data/hundo-gap-analysis.json) · [schema](../schemas/hundo-gap-analysis.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-16
- **Comes from:** save files, our own reading of the game files or code
- **Added or tested here:** One 100% save compared with the maintainer's own.
- **Left out of exports:** `hundo` (a count from one person's save); `mine` (a count from one person's save).

#### Zelda Notes medals and Hall statues

`achievements` · Medal counters, thresholds and the 83 Hall of the Fallen Foes keys.

- **Records:** 21; each is one medal. Also: one statue in the Hall (83).
- **Key fields:** `medal`, `key`, `statue`
- **Confidence:** each row has its own `status`, from "verified in game" to not found
- **Read:** [achievements.md](achievements.md) · [achievements.json](../data/achievements.json) · [schema](../schemas/achievements.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-16
- **Comes from:** seen in the running game, save files
- **Added or tested here:** Counters watched in play and compared with the medal screen.
- **Left out of exports:** `exampleValue` (a value from one person's save).

#### What raises the medals

`medal-evidence` · What moves each Zelda Notes counter, and when a Hall statue opens.

- **Records:** 21; each is one medal with its counter and thresholds. Also: one Hall statue and the flag that opens it (85); one event step that raises a counter (19); one thing seen by comparing saves (6); one test still needed in game (7).
- **Key fields:** `medal`, `flag`, `key`
- **Confidence:** likely for the whole file · 6 likely
- **Read:** [medal-evidence.md](medal-evidence.md) · [medal-evidence.json](../data/medal-evidence.json) · [schema](../schemas/medal-evidence.schema.json) · [`tools/build_medal_evidence.py`](../tools/build_medal_evidence.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, save files, community
- **Found by others:** One competing name for a key is kept and answered. Sources: [mrissaoussama/oot26-save-editor](https://github.com/mrissaoussama/oot26-save-editor/tree/fe630bb3539c88c5525d3e37bc36bd0c203e2815) `fe630bb3` (no licence declared): one competing key name.
- **Added or tested here:** Event files, tags and save comparisons.

#### Medals: how they are derived

`zelda-notes-medals` · Quest Challenger, Traveler and more Hall keys, from the game files.

- **Records:** 6; each is one medal. Also: one counter without a known medal (13).
- **Key fields:** `medal`, `key`
- **Confidence:** 4 likely
- **Read:** [zelda-notes-medals.md](zelda-notes-medals.md) · [zelda-notes-medals.json](../data/zelda-notes-medals.json) · [schema](../schemas/zelda-notes-medals.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, save files
- **Added or tested here:** Read from the game files and compared with two saves.

#### Zelda Notes recorder

`zelda-notes-recorder` · The 28 kinds of events the game reports to the app.

- **Records:** 23; each is one place in the program that reports an event. Also: one statistic and its medal (27).
- **Key fields:** `kind`, `medal`, `saveKey`
- **Confidence:** 24 likely, 13 guess
- **Read:** [zelda-notes-recorder.md](zelda-notes-recorder.md) · [zelda-notes-recorder.json](../data/zelda-notes-recorder.json) · [schema](../schemas/zelda-notes-recorder.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-16
- **Comes from:** our own reading of the game files or code
- **Added or tested here:** Read from the program.

### Items, loot and shops

#### Items and equipment

`items` · Item names, save keys, bag sizes and amiibo masks.

- **Records:** 167; each is one item or piece of equipment. Also: one bag or wallet and its sizes (6); one item with a fixed maximum (3).
- **Key fields:** `internalName`, `keys`
- **Confidence:** 12 confirmed, 158 likely
- **Read:** [items.md](items.md) · [items.json](../data/items.json) · [schema](../schemas/items.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-11-30
- **Comes from:** our own reading of the game files or code, save files
- **Added or tested here:** Read from the game's item table and checked in saves.

#### Getting and owning items

`item-acquisition` · Owned, held and usable; upgrades and what a pickup does.

- **Records:** 395; each is one item with its owned and held keys. Also: one item an event gives (53); one event call that changes items (7).
- **Key fields:** `item`
- **Confidence:** likely for the whole file
- **Read:** [item-acquisition.md](item-acquisition.md) · [item-acquisition.json](../data/item-acquisition.json) · [schema](../schemas/item-acquisition.schema.json) · [`tools/build_item_acquisition.py`](../tools/build_item_acquisition.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, save files, community
- **Found by others:** Five projects' item lists were compared by name. Sources: [hiKareeem/Clawshot](https://github.com/hiKareeem/Clawshot/tree/ae01d560dead9568befd1420af9fcf229ecf2361) `ae01d560` (MIT with attribution requirements (NOTICE)): item names; [ootrando/ootrr](https://github.com/ootrando/ootrr/tree/ac51690817cffe63d3fb201b8ed88cdb935753e0) `ac516908` (GPL-3.0-or-later): item names; [ItsNotRexed/Hookshot](https://github.com/ItsNotRexed/Hookshot/tree/38b90dfe70abcd9e9a9c09d17b70808c16f0153d) `38b90dfe` (GPL-3.0): item names; [MagicBeanDev/Longshot](https://git.magicbean.dev/MagicBeanDev/Longshot/src/commit/a2dc5385901812d183c4b7f0f9d48b295f17a510) `a2dc5385` (GPL-3.0): item names; [pixl27/ProjectReLink](https://github.com/pixl27/ProjectReLink/tree/54c76d55c8182a9eaca0db82a12c438842236038) `54c76d55` (GPL-3.0): item names.
- **Added or tested here:** The table itself, from the game files, checked in 33 saves.

#### Loot and drops

`loot-tables` · Drop tables, drop rules and placed drops; the files hold no odds.

- **Records:** 102; each is one drop table. Also: one part of a drop table (80); one actor and what it can drop (194); one placed object with its own drop (2,667); one hash and its name (41).
- **Key fields:** `name`, `actor`, `id`
- **Confidence:** likely for the whole file
- **Read:** [loot-tables.md](loot-tables.md) · [loot-tables.json](../data/loot-tables.json) · [schema](../schemas/loot-tables.schema.json) · [`tools/build_loot_tables.py`](../tools/build_loot_tables.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** Candidate names for some hashes. Sources: [tustin2121/OoT26-docs](https://github.com/tustin2121/OoT26-docs/tree/4466f1a18c955d4e9af4e2b178c8b798f6464495) `4466f1a1` (no licence declared): 1.0.0 drop list, compared; [mrissaoussama/oot26-save-editor](https://github.com/mrissaoussama/oot26-save-editor/tree/fe630bb3539c88c5525d3e37bc36bd0c203e2815) `fe630bb3` (no licence declared): candidate names for hashes.
- **Added or tested here:** The tables, from the game files.

#### Shops

`shop-stock` · Shelves, prices, discounts, stock limits and restocking.

- **Records:** 128; each is one shelf in a shop. Also: one shopkeeper (20); one Business Scrub (53); one sale made by talking (93); one bottle content and its buyer (5); one mask fee (4).
- **Key fields:** `id`, `item`, `price`, `soldOutFlag`
- **Confidence:** likely for the whole file
- **Read:** [shop-stock.md](shop-stock.md) · [shop-stock.json](../data/shop-stock.json) · [schema](../schemas/shop-stock.schema.json) · [`tools/build_shop_stock.py`](../tools/build_shop_stock.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** Both shop lists were compared with the result; they fill nothing in. Sources: [hiKareeem/Clawshot](https://github.com/hiKareeem/Clawshot/tree/ae01d560dead9568befd1420af9fcf229ecf2361) `ae01d560` (MIT with attribution requirements (NOTICE)): shop list, compared; [ootrando/ootrr](https://github.com/ootrando/ootrr/tree/ac51690817cffe63d3fb201b8ed88cdb935753e0) `ac516908` (GPL-3.0-or-later): shop list, compared.
- **Added or tested here:** The shelves and prices, from the game files.

#### Amiibo

`amiibo-rules` · Rewards, refusals, the daily limit and the scan log.

- **Records:** 10; each is one rule. Also: one outcome of a scan (6); one field of the scan log (10); one save key (8); one thing not known (7).
- **Key fields:** `id`, `hash`, `key`
- **Confidence:** likely for the whole file
- **Read:** [amiibo-rules.md](amiibo-rules.md) · [amiibo-rules.json](../data/amiibo-rules.json) · [schema](../schemas/amiibo-rules.schema.json) · [`tools/build_amiibo_rules.py`](../tools/build_amiibo_rules.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code
- **Added or tested here:** Read from the game files.

### World, rooms and time

#### Areas and dungeon rooms

`areas` · Stage names, area numbers, sub-locations and the rooms of 12 dungeons.

- **Records:** 80; each is one stage in the game files. Also: one stage name in the save (58); one group of stages (18); one area number (31); one dungeon room (274).
- **Key fields:** `id`, `name`, `areaIndex`, `room`
- **Confidence:** 55 confirmed, 25 likely
- **Read:** [areas.md](areas.md) · [rooms.md](rooms.md) · [area-names.md](area-names.md) · [areas.json](../data/areas.json) · [schema](../schemas/areas.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-11-30
- **Comes from:** our own reading of the game files or code, save files, seen in the running game
- **Added or tested here:** Read from the game files, saves and the running game.

#### Placed objects

`scene-objects` · Chests, doors, enemies and other placed objects with ID, position and flag. 6,621 further actors are only counted per scene.

- **Records:** 7,327; each is one placed object. Also: one scene file (160); one actor and its respawn rule (841); one flag that decides whether objects exist (474); one ID used in more than one scene file (221).
- **Key fields:** `id`, `actor`, `scene`, `key`
- **Confidence:** likely for the whole file
- **Read:** [scene-objects.md](scene-objects.md) · [scene-objects.json](../data/scene-objects.json) · [schema](../schemas/scene-objects.schema.json) · [`tools/build_scene_objects.py`](../tools/build_scene_objects.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** The public 1.0.0 scene list was compared row by row. Sources: [tustin2121/OoT26-docs](https://github.com/tustin2121/OoT26-docs/tree/4466f1a18c955d4e9af4e2b178c8b798f6464495) `4466f1a1` (no licence declared): 1.0.0 scene list, compared; [mrissaoussama/oot26-save-editor](https://github.com/mrissaoussama/oot26-save-editor/tree/fe630bb3539c88c5525d3e37bc36bd0c203e2815) `fe630bb3` (no licence declared): how that list picks its rows.
- **Added or tested here:** All objects, from the scene files.

#### Dungeon chests

`chest-evidence` · 132 ordinary chests and 6 traps with room, item and open flag.

- **Records:** 138; each is one dungeon chest. Also: one kind of chest (10); one chest without a room number (2).
- **Key fields:** `id`, `openFlag`, `item`, `room`
- **Confidence:** likely for the whole file
- **Read:** [chest-evidence.md](chest-evidence.md) · [chest-evidence.json](../data/chest-evidence.json) · [schema](../schemas/chest-evidence.schema.json) · [`tools/build_chest_evidence.py`](../tools/build_chest_evidence.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, save files, community
- **Found by others:** Rooms, contents and the six traps agree with the public lists. Sources: [tustin2121/OoT26-docs](https://github.com/tustin2121/OoT26-docs/tree/4466f1a18c955d4e9af4e2b178c8b798f6464495) `4466f1a1` (no licence declared): chest rooms and contents, compared; [ootrando/ootrr](https://github.com/ootrando/ootrr/tree/ac51690817cffe63d3fb201b8ed88cdb935753e0) `ac516908` (GPL-3.0-or-later): trap list, compared.
- **Added or tested here:** The table, from the scene files.

#### Dungeon routes

`dungeon-routes` · Rooms, doors, locks, keys and switches, checked against known key counts.

- **Records:** 12; each is one dungeon. Also: one door (206); one way between rooms (78); one switch (110); one check in a dungeon (208).
- **Key fields:** `stage`, `id`, `room`
- **Confidence:** likely for the whole file
- **Read:** [dungeon-routes.md](dungeon-routes.md) · [dungeon-routes.json](../data/dungeon-routes.json) · [schema](../schemas/dungeon-routes.schema.json) · [`tools/build_dungeon_routes.py`](../tools/build_dungeon_routes.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** Key counts and logic of both randomizers were used as a test. Sources: [hiKareeem/Clawshot](https://github.com/hiKareeem/Clawshot/tree/ae01d560dead9568befd1420af9fcf229ecf2361) `ae01d560` (MIT with attribution requirements (NOTICE)): dungeon logic and key counts, compared; [ootrando/ootrr](https://github.com/ootrando/ootrr/tree/ac51690817cffe63d3fb201b8ed88cdb935753e0) `ac516908` (GPL-3.0-or-later): dungeon logic and key counts, compared.
- **Added or tested here:** Rooms, doors and conditions, from the game files.

#### Exits, entrances and grottos

`world-transitions` · Where every exit leads, start positions and event map changes.

- **Records:** 161; each is one exit. Also: one start position (519); one map change made by an event (152); one grotto (73); one map (80); one exit without a destination (6).
- **Key fields:** `id`, `era`
- **Confidence:** likely for the whole file
- **Read:** [world-transitions.md](world-transitions.md) · [world-transitions.json](../data/world-transitions.json) · [schema](../schemas/world-transitions.schema.json) · [`tools/build_world_transitions.py`](../tools/build_world_transitions.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** Public warp and entrance lists were compared with the result. Sources: [PracticeROM/sloperina](https://github.com/PracticeROM/sloperina/tree/0459b7a2bff5e0aa4fe44173436730cfab6d11b6) `0459b7a2` (GPL-3.0): warp and entrance lists, compared; [pixl27/ProjectReLink](https://github.com/pixl27/ProjectReLink/tree/54c76d55c8182a9eaca0db82a12c438842236038) `54c76d55` (GPL-3.0): teleport list, compared; [tustin2121/OoT26-docs](https://github.com/tustin2121/OoT26-docs/tree/4466f1a18c955d4e9af4e2b178c8b798f6464495) `4466f1a1` (no licence declared): scene names, compared.
- **Added or tested here:** The table, from the scene and event files.

#### Barriers, volumes and paths

`world-interactions` · Invisible walls, fall and restart zones, paths, talk and lock-on settings.

- **Records:** 968; each is one actor and its interaction settings. Also: one zone that reacts to Link (247); one path (629); one interaction setting (674); one kind of barrier (50); one barrier with a condition (40); one boss arena zone (48); one hash and its name (64).
- **Key fields:** `id`, `actor`, `map`
- **Confidence:** likely for the whole file
- **Read:** [world-interactions.md](world-interactions.md) · [world-interactions.json](../data/world-interactions.json) · [schema](../schemas/world-interactions.schema.json) · [`tools/build_world_interactions.py`](../tools/build_world_interactions.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** Barriers and settings were compared by ID, shape and action. Sources: [PracticeROM/sloperina](https://github.com/PracticeROM/sloperina/tree/0459b7a2bff5e0aa4fe44173436730cfab6d11b6) `0459b7a2` (GPL-3.0): barrier and interaction lists, compared.
- **Added or tested here:** The tables, from the game files. No meshes are included.

#### Clock, weather and water

`world-state` · The world clock, day and night, weather and water levels.

- **Records:** 202; each is one test on the time of day. Also: one event that sets the time (36); one map's first weather (80); one kind of weather (12); one change of weather (24); one water level that moves (19); one water level that is switched (22); one change to a world key (42); one thing not known (8).
- **Key fields:** `map`, `key`, `kind`
- **Confidence:** likely for the whole file
- **Read:** [world-state.md](world-state.md) · [world-state.json](../data/world-state.json) · [schema](../schemas/world-state.schema.json) · [`tools/build_world_state.py`](../tools/build_world_state.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, save files, community
- **Found by others:** sloperina's note on the frozen early clock is reproduced; its open question is answered. Sources: [PracticeROM/sloperina](https://github.com/PracticeROM/sloperina/tree/0459b7a2bff5e0aa4fe44173436730cfab6d11b6) `0459b7a2` (GPL-3.0): clock notes, tested.
- **Added or tested here:** The tables, from the game files, and the clock check in 33 saves.

#### Day, night and lighting hours

`time-of-day` · Day and night flags, sunrise and sunset per world, fishing hours.

- **Records:** 16; each is one fact about time. Also: one world's sunrise and sunset (53); one clock key that is not saved (12).
- **Key fields:** `id`, `world`, `hash`
- **Confidence:** 8 confirmed, 7 likely, 1 guess
- **Read:** [time-of-day.md](time-of-day.md) · [time-of-day.json](../data/time-of-day.json) · [schema](../schemas/time-of-day.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** save files, our own reading of the game files or code
- **Added or tested here:** 12 save copies and the game's data tables.
- **Left out of exports:** `flagStates` (play time and counters of the maintainer's own saves).

### Actors, enemies and combat

#### Every actor

`actor-registry` · 8,373 actors with parent and category; components and life for the relevant ones.

- **Records:** 8,373; each is one actor. Also: one actor's gameplay components and life (1,278).
- **Key fields:** `parent`, `category`
- **Confidence:** likely for the whole file
- **Read:** [actor-registry.md](actor-registry.md) · [actor-registry.json](../data/actor-registry.json) · [schema](../schemas/actor-registry.schema.json) · [`tools/build_actor_registry.py`](../tools/build_actor_registry.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** The public 1.0.0 statistics were compared with the result. Sources: [tustin2121/OoT26-docs](https://github.com/tustin2121/OoT26-docs/tree/4466f1a18c955d4e9af4e2b178c8b798f6464495) `4466f1a1` (no licence declared): 1.0.0 actor statistics, compared; [mrissaoussama/oot26-save-editor](https://github.com/mrissaoussama/oot26-save-editor/tree/fe630bb3539c88c5525d3e37bc36bd0c203e2815) `fe630bb3` (no licence declared): how that table picks its actors.
- **Added or tested here:** The table, from the game files, including inherited values the public table lacks.

#### Enemy placements

`enemy-spawns` · Every placed enemy, what summons the rest, and respawn rules.

- **Records:** 1,503; each is one placed enemy in one map and age. Also: one kind of enemy (341); one enemy that another one creates (43); one group that appears together (76); one respawn setting (6).
- **Key fields:** `id`, `actor`, `scene`, `age`
- **Confidence:** likely for the whole file
- **Read:** [enemy-spawns.md](enemy-spawns.md) · [enemy-spawns.json](../data/enemy-spawns.json) · [schema](../schemas/enemy-spawns.schema.json) · [`tools/build_enemy_spawns.py`](../tools/build_enemy_spawns.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** Placements and spawning notes were compared with the files. Sources: [ootrando/ootrr](https://github.com/ootrando/ootrr/tree/ac51690817cffe63d3fb201b8ed88cdb935753e0) `ac516908` (GPL-3.0-or-later): enemy placements, compared; [Kabosune/oot-remake-modding](https://github.com/Kabosune/oot-remake-modding/tree/df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498) `df9c4268` (MIT with attribution requirements): spawning notes, tested; [tustin2121/OoT26-docs](https://github.com/tustin2121/OoT26-docs/tree/4466f1a18c955d4e9af4e2b178c8b798f6464495) `4466f1a1` (no licence declared): enemy counts, compared.
- **Added or tested here:** The table, from the scene files.

#### Enemy behaviour

`enemy-behaviour` · How enemies notice, move, attack and die.

- **Records:** 342; each is one enemy. Also: one list of attack choices (75); one behaviour file (1,384); one numbered action (102).
- **Key fields:** `actor`, `graph`
- **Confidence:** likely for the whole file
- **Read:** [enemy-behaviour.md](enemy-behaviour.md) · [enemy-behaviour.json](../data/enemy-behaviour.json) · [schema](../schemas/enemy-behaviour.schema.json) · [`tools/build_enemy_behaviour.py`](../tools/build_enemy_behaviour.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** Enemy names and action numbers were compared with OOTRR's. Sources: [ootrando/ootrr](https://github.com/ootrando/ootrr/tree/ac51690817cffe63d3fb201b8ed88cdb935753e0) `ac516908` (GPL-3.0-or-later): enemy names and action numbers, compared.
- **Added or tested here:** Senses, speeds, states and conditions, from the game files.

#### Boss fights

`boss-mechanics` · Stun windows, phases, scenes, flags and rematches of 18 fights.

- **Records:** 18; each is one boss or mini-boss fight. Also: one community claim and the answer (10).
- **Key fields:** `id`, `name`, `actors`, `phases`
- **Confidence:** likely for the whole file
- **Read:** [boss-mechanics.md](boss-mechanics.md) · [boss-mechanics.json](../data/boss-mechanics.json) · [schema](../schemas/boss-mechanics.schema.json) · [`tools/build_boss_mechanics.py`](../tools/build_boss_mechanics.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** Ten claims from the public boss notes were tested; both reported stun times are reproduced. Sources: [tustin2121/OoT26-docs](https://github.com/tustin2121/OoT26-docs/tree/4466f1a18c955d4e9af4e2b178c8b798f6464495) `4466f1a1` (no licence declared): boss notes, tested, and its 32 boss records.
- **Added or tested here:** Stun windows, phases and scenes, from the game files.

#### Damage

`combat-damage` · Weapon damage, resistances and exception rules.

- **Records:** 697; each is one actor that can be hit. Also: one weapon (54); one actor's attacks (178); one set of resistances (116); one actor that shoots (51); one shield (4); one hash and its name (265).
- **Key fields:** `weapon`, `damageType`, `elements`
- **Confidence:** likely for the whole file
- **Read:** [combat-damage.md](combat-damage.md) · [combat-damage.json](../data/combat-damage.json) · [schema](../schemas/combat-damage.schema.json) · [`tools/build_combat_damage.py`](../tools/build_combat_damage.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** Names for some hashes, and reported stun times. Sources: [tustin2121/OoT26-docs](https://github.com/tustin2121/OoT26-docs/tree/4466f1a18c955d4e9af4e2b178c8b798f6464495) `4466f1a1` (no licence declared): damage tables and boss notes, compared; names for hashes; [mrissaoussama/oot26-save-editor](https://github.com/mrissaoussama/oot26-save-editor/tree/fe630bb3539c88c5525d3e37bc36bd0c203e2815) `fe630bb3` (no licence declared): candidate names for hashes.
- **Added or tested here:** The tables, from the game files.

#### Link's movement

`player-motion` · Rolls, hops, swimming, gliding, timing and input.

- **Records:** 97; each is one movement number. Also: one speed someone measured (6); one input rule (8); one thing not known (8).
- **Key fields:** `field`
- **Confidence:** likely for the whole file
- **Read:** [player-motion.md](player-motion.md) · [player-motion.json](../data/player-motion.json) · [schema](../schemas/player-motion.schema.json) · [`tools/build_player_motion.py`](../tools/build_player_motion.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** The measured speeds are other people's measurements and are kept apart. Sources: [tustin2121/OoT26-docs](https://github.com/tustin2121/OoT26-docs/tree/4466f1a18c955d4e9af4e2b178c8b798f6464495) `4466f1a1` (no licence declared): measured speeds; [MagicBeanDev/Longshot](https://git.magicbean.dev/MagicBeanDev/Longshot/src/commit/a2dc5385901812d183c4b7f0f9d48b295f17a510) `a2dc5385` (GPL-3.0): input handling; [PracticeROM/sloperina](https://github.com/PracticeROM/sloperina/tree/0459b7a2bff5e0aa4fe44173436730cfab6d11b6) `0459b7a2` (GPL-3.0): movement notes.
- **Added or tested here:** The numbers from Link's parameter files.

#### Camera, animation and sound

`presentation-systems` · Camera, animation, sound, effect and rendering names and where they are used.

- **Records:** 50; each is one camera mode. Also: one component (20); one actor that sets the look of an area (17); one event call (151); one option (18); one engine setting file (32); one map's lighting (80); one animation command (283); one logic node (157); one hash and its name (52); one community number that was checked (18).
- **Key fields:** `mode`, `actor`, `call`, `key`
- **Confidence:** likely for the whole file
- **Read:** [presentation-systems.md](presentation-systems.md) · [presentation-systems.json](../data/presentation-systems.json) · [schema](../schemas/presentation-systems.schema.json) · [`tools/build_presentation_systems.py`](../tools/build_presentation_systems.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** Camera numbers were compared; findings that need the running game are not repeated. Sources: [Kabosune/oot-remake-modding](https://github.com/Kabosune/oot-remake-modding/tree/df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498) `df9c4268` (MIT with attribution requirements): camera and animation notes, compared; [MagicBeanDev/Longshot](https://git.magicbean.dev/MagicBeanDev/Longshot/src/commit/a2dc5385901812d183c4b7f0f9d48b295f17a510) `a2dc5385` (GPL-3.0): options, as an example.
- **Added or tested here:** Names and uses, from the game files. No sounds, models or animations.

### Quests, events and minigames

#### Events and quest steps

`event-graph` · All events, quest steps and saved expressions.

- **Records:** 2,380; each is one event. Also: one quest with its steps (45); one saved expression (884).
- **Key fields:** `chart`, `entry`, `steps`
- **Confidence:** likely for the whole file
- **Read:** [event-graph.md](event-graph.md) · [event-graph.json](../data/event-graph.json) · [schema](../schemas/event-graph.schema.json) · [`tools/build_event_graph.py`](../tools/build_event_graph.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** The public 1.0.0 event list was compared; all 2,497 of its flags were found. Sources: [tustin2121/OoT26-docs](https://github.com/tustin2121/OoT26-docs/tree/4466f1a18c955d4e9af4e2b178c8b798f6464495) `4466f1a1` (no licence declared): 1.0.0 event list and rules, compared; [mrissaoussama/oot26-save-editor](https://github.com/mrissaoussama/oot26-save-editor/tree/fe630bb3539c88c5525d3e37bc36bd0c203e2815) `fe630bb3` (no licence declared): how those lists were made.
- **Added or tested here:** The graph, from the event and logic files.

#### Who sets or checks what

`event-graph-edges` · 26,225 links: what checks, sets, plays, calls or requires each flag.

- **Records:** 26,225; each is one link between two things.
- **Key fields:** `from`, `kind`, `to`
- **Confidence:** likely for the whole file
- **Read:** [event-graph.md](event-graph.md) · [event-graph-edges.json](../data/event-graph-edges.json) · [schema](../schemas/event-graph-edges.schema.json) · [`tools/build_event_graph.py`](../tools/build_event_graph.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** Compared with the public 1.0.0 rules. Sources: [tustin2121/OoT26-docs](https://github.com/tustin2121/OoT26-docs/tree/4466f1a18c955d4e9af4e2b178c8b798f6464495) `4466f1a1` (no licence declared): rules, compared; [mrissaoussama/oot26-save-editor](https://github.com/mrissaoussama/oot26-save-editor/tree/fe630bb3539c88c5525d3e37bc36bd0c203e2815) `fe630bb3` (no licence declared): how those rules were made.
- **Added or tested here:** The links, from the event and logic files.

#### Conditions of those links

`event-graph-conditions` · 7,206 conditions used by the links.

- **Records:** 7,206; each is one condition.
- **Key fields:** `node`
- **Confidence:** likely for the whole file
- **Read:** [event-graph.md](event-graph.md) · [event-graph-conditions.json](../data/event-graph-conditions.json) · [schema](../schemas/event-graph-conditions.schema.json) · [`tools/build_event_graph.py`](../tools/build_event_graph.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** Compared with the public 1.0.0 rules. Sources: [tustin2121/OoT26-docs](https://github.com/tustin2121/OoT26-docs/tree/4466f1a18c955d4e9af4e2b178c8b798f6464495) `4466f1a1` (no licence declared): rules, compared; [mrissaoussama/oot26-save-editor](https://github.com/mrissaoussama/oot26-save-editor/tree/fe630bb3539c88c5525d3e37bc36bd0c203e2815) `fe630bb3` (no licence declared): how those rules were made.
- **Added or tested here:** The conditions, from the event and logic files.

#### NPC schedules and quests

`npc-quests` · Where people are and when, and how quests move on.

- **Records:** 444; each is one person. Also: one schedule (502); one quest with its steps (45).
- **Key fields:** `actor`, `name`, `quest`
- **Confidence:** likely for the whole file
- **Read:** [npc-quests.md](npc-quests.md) · [npc-quests.json](../data/npc-quests.json) · [schema](../schemas/npc-quests.schema.json) · [`tools/build_npc_quests.py`](../tools/build_npc_quests.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** No community location sits on an NPC's placement ID; that is what the comparison shows. Sources: [hiKareeem/Clawshot](https://github.com/hiKareeem/Clawshot/tree/ae01d560dead9568befd1420af9fcf229ecf2361) `ae01d560` (MIT with attribution requirements (NOTICE)): location list, compared by ID.
- **Added or tested here:** Schedules and quest steps, from the game files.

#### Dialogue choices

`npc-quests-choices` · 742 choices and what each answer leads to; no dialogue text.

- **Records:** 742; each is one choice.
- **Key fields:** `id`, `answers`
- **Confidence:** likely for the whole file
- **Read:** [npc-quests.md](npc-quests.md) · [npc-quests-choices.json](../data/npc-quests-choices.json) · [schema](../schemas/npc-quests-choices.schema.json) · [`tools/build_npc_quests.py`](../tools/build_npc_quests.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code
- **Added or tested here:** Read from the event files.

#### Threads of Time log

`threads-of-time` · The 20 log entries with their quest keys, steps and events.

- **Records:** 20; each is one log entry. Also: one quest key without a log entry (24).
- **Key fields:** `id`, `hash`
- **Confidence:** 11 confirmed, 37 likely, 8 guess
- **Read:** [threads-of-time.md](threads-of-time.md) · [threads-of-time.json](../data/threads-of-time.json) · [schema](../schemas/threads-of-time.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-11-30
- **Comes from:** our own reading of the game files or code, save files
- **Added or tested here:** Read from the game files and checked in saves.

#### Minigames and fishing

`minigame-rules` · Prices, timers, score limits, prizes and records.

- **Records:** 16; each is one minigame. Also: one prize chest (10); one archery target (4); one thing not known (4).
- **Key fields:** `id`, `prizes`, `keys`
- **Confidence:** likely for the whole file
- **Read:** [minigame-rules.md](minigame-rules.md) · [minigame-rules.json](../data/minigame-rules.json) · [schema](../schemas/minigame-rules.schema.json) · [`tools/build_minigame_rules.py`](../tools/build_minigame_rules.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, save files, community
- **Found by others:** The mod's notes showed where to look; its changed numbers are not used. Sources: [pedro-ggomes/oot-remake-easy-fishing](https://github.com/pedro-ggomes/oot-remake-easy-fishing/tree/4b06708de1dc4f652f08588649d18edaa3c783f6) `4b06708d` (MIT): which fishing numbers exist.
- **Added or tested here:** The rules, from the event and parameter files.

### Running game and code

#### Reading live memory

`live-memory` · Attach to a port and read the save tables from the running game.

- **Records:** 6; each is one port and its process. Also: one table in memory (6).
- **Key fields:** `port`, `type`, `stride`
- **Confidence:** 12 confirmed
- **Read:** [live-memory.md](live-memory.md) · [live-memory.json](../data/live-memory.json) · [schema](../schemas/live-memory.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-11-30
- **Comes from:** seen in the running game
- **Added or tested here:** Read from the running game on each port.

#### How Ocarina Atlas reads memory

`live-memory-emulators` · Its emulator and port backends, checked against our findings.

- **Records:** 12; each is one emulator or port. Also: one group of hashes compared (9); one key Atlas reads that we had not listed (25).
- **Key fields:** `id`, `hash`
- **Confidence:** 46 likely
- **Read:** [live-memory-emulators.md](live-memory-emulators.md) · [live-memory-emulators.json](../data/live-memory-emulators.json) · [schema](../schemas/live-memory-emulators.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-16
- **Comes from:** community
- **Found by others:** The whole method is Ocarina-Atlas's. Sources: [antonioalvromero/Ocarina-Atlas](https://github.com/antonioalvromero/Ocarina-Atlas/tree/4ae9f3c985741be118a130aef1be7a85804070cd) `4ae9f3c9` (AGPL-3.0-or-later): backends, address models and player reads.
- **Added or tested here:** The comparison with our keys and addresses.

#### Live telemetry

`live-observations` · The Longshot data stream, and where values live in memory.

- **Records:** 14; each is one field of the stream. Also: one subject with each project's claim (12); one disagreement between projects (3); one key worth watching (3); one address slot (3).
- **Key fields:** `field`, `hash`, `id`
- **Confidence:** likely for the whole file
- **Read:** [live-observations.md](live-observations.md) · [live-observations.json](../data/live-observations.json) · [schema](../schemas/live-observations.schema.json) · [`tools/build_live_observations.py`](../tools/build_live_observations.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** community, our own reading of the game files or code
- **Found by others:** The stream is Longshot's; addresses come from three projects and disagreements are kept. Sources: [MagicBeanDev/Longshot](https://git.magicbean.dev/MagicBeanDev/Longshot/src/commit/a2dc5385901812d183c4b7f0f9d48b295f17a510) `a2dc5385` (GPL-3.0): the stream and its fields; [PracticeROM/sloperina](https://github.com/PracticeROM/sloperina/tree/0459b7a2bff5e0aa4fe44173436730cfab6d11b6) `0459b7a2` (GPL-3.0): addresses; [antonioalvromero/Ocarina-Atlas](https://github.com/antonioalvromero/Ocarina-Atlas/tree/4ae9f3c985741be118a130aef1be7a85804070cd) `4ae9f3c9` (AGPL-3.0-or-later): addresses.
- **Added or tested here:** The read-only parser and the comparison. Nothing was measured live.

#### Where live state sits

`runtime-state-locations` · Addresses for player, scene, event, dialogue and clock state.

- **Records:** 10; each is one thing to read, with its address path. Also: one global pointer (6).
- **Key fields:** `id`, `name`
- **Confidence:** 6 likely
- **Read:** [runtime-state-locations.md](runtime-state-locations.md) · [runtime-state-locations.json](../data/runtime-state-locations.json) · [schema](../schemas/runtime-state-locations.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** Kabosune's symbol names were the starting point; Longshot and sloperina found where the running event is. Sources: [Kabosune/oot-remake-modding](https://github.com/Kabosune/oot-remake-modding/tree/df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498) `df9c4268` (MIT with attribution requirements): symbol names; [MagicBeanDev/Longshot](https://git.magicbean.dev/MagicBeanDev/Longshot/src/commit/a2dc5385901812d183c4b7f0f9d48b295f17a510) `a2dc5385` (GPL-3.0): address of the event state; [PracticeROM/sloperina](https://github.com/PracticeROM/sloperina/tree/0459b7a2bff5e0aa4fe44173436730cfab6d11b6) `0459b7a2` (GPL-3.0): address of the event state.
- **Added or tested here:** The address paths, read from the program.

#### Published function addresses

`gamedata-functions` · Community addresses for reading keys, pouch and dungeon items, per build.

- **Records:** 25; each is one function. Also: one global pointer (3); one game build (2); one comparison with our own findings (3).
- **Key fields:** `name`
- **Confidence:** 28 likely
- **Read:** [gamedata-functions.md](gamedata-functions.md) · [gamedata-functions.json](../data/gamedata-functions.json) · [schema](../schemas/gamedata-functions.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-16
- **Comes from:** community
- **Found by others:** All addresses are Kabosune's. Sources: [Kabosune/oot-remake-modding](https://github.com/Kabosune/oot-remake-modding/tree/df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498) `df9c4268` (MIT with attribution requirements): address notes and symbol files.
- **Added or tested here:** Three cross-checks with our own reading.

#### Item, event and warp calls

`grant-and-warp-paths` · What the program calls to give items, start events and warp.

- **Records:** 27; each is one function in the program. Also: one address slot (4); one call and whether it is safe to use (6).
- **Key fields:** `name`, `mainOffset`
- **Confidence:** 34 likely, 3 guess
- **Read:** [grant-and-warp-paths.md](grant-and-warp-paths.md) · [grant-and-warp-paths.json](../data/grant-and-warp-paths.json) · [schema](../schemas/grant-and-warp-paths.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-16
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** Kabosune's symbol names were the starting point. Sources: [Kabosune/oot-remake-modding](https://github.com/Kabosune/oot-remake-modding/tree/df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498) `df9c4268` (MIT with attribution requirements): symbol names.
- **Added or tested here:** Arguments and call order, read from the program.

#### Mod addresses checked

`mod-offsets-verification` · Cheat GUI and Wayfarer addresses compared with our own copy.

- **Records:** 18; each is one published address and the verdict. Also: one place a mod changes (17).
- **Key fields:** `id`, `mainOffset`
- **Confidence:** 12 confirmed, 22 likely, 1 guess
- **Read:** [mod-offsets-verification.md](mod-offsets-verification.md) · [mod-offsets-verification.json](../data/mod-offsets-verification.json) · [schema](../schemas/mod-offsets-verification.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-16
- **Comes from:** community, our own reading of the game files or code
- **Found by others:** The addresses are the mod authors'. Sources: [GameBanana mod pages](https://gamebanana.com/games/26242) (no licence declared): notes of mods 747391 and 743877; [Kabosune/oot-remake-modding](https://github.com/Kabosune/oot-remake-modding/tree/df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498) `df9c4268` (MIT with attribution requirements): symbol names, compared.
- **Added or tested here:** The check of each one in the program.

#### Reading your own game files

`remake-extract` · File formats, the extraction tool, and what changed since version 1.0.0.

- **Records:** 12; each is one folder of game files with its checksum.
- **Key fields:** `inputs`, `comparison`
- **Confidence:** likely for the whole file
- **Read:** [remake-extract.md](remake-extract.md) · [remake-extract.json](../data/remake-extract.json) · [schema](../schemas/remake-extract.schema.json) · [`tools/romfs_extract.py`](../tools/romfs_extract.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, community
- **Found by others:** The public 1.0.0 tables were the baseline. Sources: [tustin2121/OoT26-docs](https://github.com/tustin2121/OoT26-docs/tree/4466f1a18c955d4e9af4e2b178c8b798f6464495) `4466f1a1` (no licence declared): 1.0.0 tables, compared; [mrissaoussama/oot26-save-editor](https://github.com/mrissaoussama/oot26-save-editor/tree/fe630bb3539c88c5525d3e37bc36bd0c203e2815) `fe630bb3` (no licence declared): how those tables were made.
- **Added or tested here:** The parsers and the comparison.

### Sources, evidence and open work

#### Source list

`source-registry` · Every community file used, with revision, link and licence.

- **Records:** 126; each is one community file. Also: one community project (16).
- **Key fields:** `citation`, `project`, `commit`, `path`
- **Confidence:** not a game fact: a list of sources
- **Read:** [source-registry.md](source-registry.md) · [source-registry.json](../data/source-registry.json) · [schema](../schemas/source-registry.schema.json) · [`tools/build_source_registry.py`](../tools/build_source_registry.py)
- **Build and date:** 1.1.1, updated 2026-12-21
- **Comes from:** community
- **Found by others:** The projects listed are the authors of the cited work.
- **Added or tested here:** The review and the list.

#### In-game checks

`verification-delta` · 27 checks to do in the game, most useful first, in 8 sittings.

- **Records:** 27; each is one check to do in the game.
- **Key fields:** `id`
- **Confidence:** 26 likely, 1 guess · no facts: a plan of what to check
- **Read:** [verification-delta.md](verification-delta.md) · [verification-delta.json](../data/verification-delta.json) · [schema](../schemas/verification-delta.schema.json) · [`tools/build_verification_delta.py`](../tools/build_verification_delta.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, save files
- **Added or tested here:** The checks, their order and what each one would settle.

#### Coverage audit

`coverage-audit` · Totals, dead references, conflicts, old statements and credits, checked in CI.

- **Records:** 87; each is one data file and its totals.
- **Key fields:** `dataset`
- **Confidence:** no facts about the game: a check of this repository
- **Read:** [coverage-audit.md](coverage-audit.md) · [coverage-audit.json](../data/coverage-audit.json) · [schema](../schemas/coverage-audit.schema.json) · [`tools/build_coverage_audit.py`](../tools/build_coverage_audit.py)
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code
- **Added or tested here:** The audit, from this repository alone.

#### Open questions

`open-questions` · 51 things nobody has settled yet, with what to test.

- **Records:** 51; each is one open question. Also: one project that was reviewed (8).
- **Key fields:** `id`, `section`
- **Confidence:** 15 likely, 36 guess
- **Read:** [open-questions.md](open-questions.md) · [open-questions.json](../data/open-questions.json) · [schema](../schemas/open-questions.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code, save files, community
- **Found by others:** Some questions come from claims in the reviewed projects. Sources: [Kabosune/oot-remake-modding](https://github.com/Kabosune/oot-remake-modding/tree/df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498) `df9c4268` (MIT with attribution requirements): reviewed for open points; [REALAZK/ootrr](https://github.com/ootrando/ootrr/tree/1e9248f5) `1e9248f5` (GPL-3.0-or-later): reviewed for open points; [hiKareeem/Clawshot](https://github.com/hiKareeem/Clawshot/tree/fd03e78b) `fd03e78b` (MIT with attribution requirements (NOTICE)): reviewed for open points; [Traiver/OOT-SW2SE](https://github.com/Traiver/OOT-SW2SE/tree/738bd1dd) `738bd1dd` (MIT): reviewed for open points; [ZhaowTao/oot-sw2-save](https://github.com/ZhaowTao/oot-sw2-save/tree/34f453c3) `34f453c3` (MIT): reviewed for open points; [mrissaoussama/oot26-save-editor](https://github.com/mrissaoussama/oot26-save-editor/tree/fe630bb3539c88c5525d3e37bc36bd0c203e2815) `fe630bb3` (no licence declared): reviewed for open points; [antonioalvromero/Ocarina-Atlas](https://github.com/antonioalvromero/Ocarina-Atlas/tree/4ae9f3c985741be118a130aef1be7a85804070cd) `4ae9f3c9` (AGPL-3.0-or-later): reviewed for open points; [zeldaret/oot](https://github.com/zeldaret/oot/tree/9c488d1f) `9c488d1f` (no licence declared): reviewed for open points.
- **Added or tested here:** The list and the proposed tests.

#### In-game test session

`ingame-results-template` · Ordered steps, a checklist and an empty results form.

- **Records:** 14; each is one step of the session, not filled in.
- **Key fields:** `id`, `status`
- **Confidence:** no facts: an empty form
- **Read:** [ingame-runbook.md](ingame-runbook.md) · [ingame-runbook-checklist.md](ingame-runbook-checklist.md) · [ingame-results-template.json](../data/ingame-results-template.json) · [schema](../schemas/ingame-results-template.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-22
- **Comes from:** our own reading of the game files or code
- **Added or tested here:** Written for the test session.

#### Mods survey

`gamebanana-mods-survey` · 284 mods sorted by how much game data they touch.

- **Records:** 284; each is one mod. Also: one key name found in a mod (13); one address found in a mod (11).
- **Key fields:** `id`, `hash`
- **Confidence:** 1 confirmed, 13 confirmed-by-reproduction, 8 likely, 2 guess
- **Read:** [gamebanana-mods-survey.md](gamebanana-mods-survey.md) · [gamebanana-mods-survey.json](../data/gamebanana-mods-survey.json) · [schema](../schemas/gamebanana-mods-survey.schema.json) · kept by hand
- **Build and date:** 1.1.1, updated 2026-12-16
- **Comes from:** community
- **Found by others:** The mods and their notes; every author is named. Sources: [GameBanana mod pages](https://gamebanana.com/games/26242) (no licence declared): listing, notes and file types.
- **Added or tested here:** The sorting and the hash checks.
<!-- end of generated part -->

## Add a dataset

1. Add the data file, its schema and its page.
2. Add one `[dataset.NAME]` block to [`tools/reference_index.toml`](../tools/reference_index.toml).
3. Run `python tools/build_reference_index.py`. It writes the index, this page and the tables in the README, and says what is missing.
