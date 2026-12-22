# Ocarina of Time (Switch 2): reference

Facts about the Switch 2 remake for people who make tools: save files, save keys, items, places, enemies, quests and live memory. Every fact has a source and says how sure it is.

**Where the facts come from.** This reference combines our own research on the Ocarina of Time remake with findings from community repositories. We credit the original sources and note what we have independently verified. See [CREDITS](CREDITS.md) for the full list.

## Start here

| I want to… | Read, in this order |
|---|---|
| Edit a save | [Save file format](docs/save-format.md) → [safe editing](docs/editing.md) → [items](docs/items.md) and [equipment](docs/equipment-and-dpad.md) |
| Build a tracker | [100% checklist](docs/checklist.md) → [location checks](docs/location-checks.md) → [what clears a key](docs/reset-types.md) → [reading live memory](docs/live-memory.md) |
| Make a randomizer | [Location checks](docs/location-checks.md) → [logic](docs/logic.md) → [dungeon routes](docs/dungeon-routes.md) → [exits](docs/world-transitions.md) |
| Read live memory | [Reading live memory](docs/live-memory.md) → [where live state sits](docs/runtime-state-locations.md) → [live telemetry](docs/live-observations.md) |
| Look something up | `python tools/lookup.py NAME`, with an actor, item, scene, flag, key hash or placement ID ([how](docs/reference-index.md#look-something-up)) |
| Use the data in a program | [Full index](docs/reference-index.md) → [export](docs/reference-index.md#export-the-data) |
| Report a mistake or add a finding | [How to contribute](docs/contributing.md) · [open questions](docs/open-questions.md) |

Grant recipes (the exact writes that give each item) and per-location checklist recipes belong to one project and live in [Boomerang Tracker's reference section](https://github.com/LucieTheFool/boomerang-tracker/tree/main/reference).

## All pages

Records, sources, confidence and licence notes for each dataset are in the [full index](docs/reference-index.md).

<!-- generated: tables -->
### Save files and editing

| Page | What it tells you | Data |
|---|---|---|
| [Save file format](docs/save-format.md) | Header, sections, value types, key hashing and a round-trip test vector | [JSON](data/save-format.json) |
| [Safe editing](docs/editing.md) | Which keys are safe to write, what must change with them, and the live-write rules | [JSON](data/write-recipes.json) |
| [Equipment and D-pad](docs/equipment-and-dpad.md) | What is worn, what sits on the D-pad, and how to edit both | [JSON](data/equipment-and-dpad.json) |
| [Scarecrow's Song](docs/scarecrow-song.md) | The four song records, note numbers, timing data and an edit recipe | [JSON](data/scarecrow-song.json) |
| [How the game writes saves](docs/gamedata-container-path.md) | Where the program builds, reads and commits each save file | [JSON](data/gamedata-container-path.json) |
| [Public save editors compared](docs/save-editor-coverage.md) | What public editors know that our key lists lack, and where they disagree | [JSON](data/save-editor-coverage.json) |
| [Compare two saves](docs/save-diff-tool.md) | `tools/save_diff.py` lists what changed and drafts the evidence | |
| [ImHex pattern](docs/imhex-pattern.md) | Open any save in the ImHex hex editor ([pattern files](tools/imhex/README.md)) | |

### Save keys and their names

| Page | What it tells you | Data |
|---|---|---|
| [Save keys by category](docs/keys/index.md) | Every identified 32-bit key: name, type, meaning, default and what clears it | [JSON](data/keys/index.json) |
| [64-bit object flags](docs/keys64.md) | Flags of placed objects: Gold Skulltulas and some heart pieces | [JSON](data/keys64.json) |
| [Allowed values](docs/enums.md) | Every value the 144 enum keys can hold: bottles, quest steps, options | [JSON](data/enums.json) |
| [Flag groups](docs/areas.md) | How many flags each group has, such as items, songs and events | [JSON](data/flag-groups.json) |
| [Recovered key names, pass 1](docs/key-name-recovery.md) | Names for 13,178 of 14,997 keys, each reproducing the hash exactly | [JSON](data/key-name-recovery.json) |
| [Recovered key names, pass 2](docs/key-name-recovery-2.md) | 249 more names, and which name patterns do not work | [JSON](data/key-name-recovery-2.json) |
| [Recovered key names, pass 3](docs/key-name-recovery-3.md) | 107 more names; what is still unnamed | [JSON](data/key-name-recovery-3.json) |
| [Names from OOTRR](docs/key-name-leads.md) | 53 unnamed keys whose hash equals a public OOTRR flag name | [JSON](data/key-name-leads.json) |
| [Names from mod notes](docs/key-name-leads-mods.md) | Magic, rupee and pouch-limit key names published with mods | [JSON](data/key-name-leads-mods.json) |
| [Community field names checked](docs/field-reconciliation.md) | Which community names for save fields hold, with eight corrections | [JSON](data/field-reconciliation.json) |
| [From object to save flag](docs/placement-flag-derivation.md) | How a placed object's ID becomes its save key | [JSON](data/placement-flag-derivation.json) |
| [Where the 64-bit keys come from](docs/placement-key-coverage.md) | Which of the 11,657 object flags belong to a placed object or to Master Quest | [JSON](data/placement-key-coverage.json) |
| [The game's key list](docs/gamedatalist-facts.md) | Format and counts of the list that defines all 26,654 keys | [JSON](data/gamedatalist-facts.json) |
| [Key list record formats](docs/gamedatalist-record-formats.md) | Record layouts, expression codes and reset bits | [JSON](data/gamedatalist-record-formats.json) |
| [Key tables in the program](docs/gamedata-key-tables.md) | How the running program looks a key up | [JSON](data/gamedata-key-tables.json) |
| [N64 flag names](docs/oot-original-flag-crosswalk.md) | Original N64 flags matched by meaning to remake keys (53 of 364) | [JSON](data/oot-original-flag-crosswalk.json) |
| [What clears a key](docs/reset-types.md) | Area change, new day or title screen, with evidence from saves | |

### Checks, logic and completion

| Page | What it tells you | Data |
|---|---|---|
| [100% checklist](docs/checklist.md) | Every item and location with the save key that marks it done | [JSON](data/checklist.json) |
| [Location checks](docs/location-checks.md) | 742 community locations looked up in the game files, with reward and flag | [JSON](data/location-checks.json) |
| [Logic: what each check needs](docs/logic.md) | Region, age, items and songs per check, without tricks | [JSON](data/logic.json) |
| [Randomizer locations](docs/randomizer-crossref.md) | OOTRR and Clawshot locations matched to save keys and logic | [JSON](data/randomizer-crossref.json) |
| [What a 100% save adds](docs/hundo-gap-analysis.md) | Extra flags in a 100% save, more completion evidence, `fasttravel.sav` | [JSON](data/hundo-gap-analysis.json) |
| [Zelda Notes medals and Hall statues](docs/achievements.md) | Medal counters, thresholds and the 83 Hall of the Fallen Foes keys | [JSON](data/achievements.json) |
| [What raises the medals](docs/medal-evidence.md) | What moves each Zelda Notes counter, and when a Hall statue opens | [JSON](data/medal-evidence.json) |
| [Medals: how they are derived](docs/zelda-notes-medals.md) | Quest Challenger, Traveler and more Hall keys, from the game files | [JSON](data/zelda-notes-medals.json) |
| [Zelda Notes recorder](docs/zelda-notes-recorder.md) | The 28 kinds of events the game reports to the app | [JSON](data/zelda-notes-recorder.json) |

### Items, loot and shops

| Page | What it tells you | Data |
|---|---|---|
| [Items and equipment](docs/items.md) | Item names, save keys, bag sizes and amiibo masks | [JSON](data/items.json) |
| [Getting and owning items](docs/item-acquisition.md) | Owned, held and usable; upgrades and what a pickup does | [JSON](data/item-acquisition.json) |
| [Loot and drops](docs/loot-tables.md) | Drop tables, drop rules and placed drops; the files hold no odds | [JSON](data/loot-tables.json) |
| [Shops](docs/shop-stock.md) | Shelves, prices, discounts, stock limits and restocking | [JSON](data/shop-stock.json) |
| [Amiibo](docs/amiibo-rules.md) | Rewards, refusals, the daily limit and the scan log | [JSON](data/amiibo-rules.json) |

### World, rooms and time

| Page | What it tells you | Data |
|---|---|---|
| [Areas and dungeon rooms](docs/areas.md) | Stage names, area numbers, sub-locations and the rooms of 12 dungeons | [JSON](data/areas.json) |
| [Placed objects](docs/scene-objects.md) | Chests, doors, enemies and other placed objects with ID, position and flag | [JSON](data/scene-objects.json) |
| [Dungeon chests](docs/chest-evidence.md) | 132 ordinary chests and 6 traps with room, item and open flag | [JSON](data/chest-evidence.json) |
| [Dungeon routes](docs/dungeon-routes.md) | Rooms, doors, locks, keys and switches, checked against known key counts | [JSON](data/dungeon-routes.json) |
| [Exits, entrances and grottos](docs/world-transitions.md) | Where every exit leads, start positions and event map changes | [JSON](data/world-transitions.json) |
| [Barriers, volumes and paths](docs/world-interactions.md) | Invisible walls, fall and restart zones, paths, talk and lock-on settings | [JSON](data/world-interactions.json) |
| [Clock, weather and water](docs/world-state.md) | The world clock, day and night, weather and water levels | [JSON](data/world-state.json) |
| [Day, night and lighting hours](docs/time-of-day.md) | Day and night flags, sunrise and sunset per world, fishing hours | [JSON](data/time-of-day.json) |

### Actors, enemies and combat

| Page | What it tells you | Data |
|---|---|---|
| [Every actor](docs/actor-registry.md) | 8,373 actors with parent and category; components and life for the relevant ones | [JSON](data/actor-registry.json) |
| [Enemy placements](docs/enemy-spawns.md) | Every placed enemy, what summons the rest, and respawn rules | [JSON](data/enemy-spawns.json) |
| [Enemy behaviour](docs/enemy-behaviour.md) | How enemies notice, move, attack and die | [JSON](data/enemy-behaviour.json) |
| [Boss fights](docs/boss-mechanics.md) | Stun windows, phases, scenes, flags and rematches of 18 fights | [JSON](data/boss-mechanics.json) |
| [Damage](docs/combat-damage.md) | Weapon damage, resistances and exception rules | [JSON](data/combat-damage.json) |
| [Link's movement](docs/player-motion.md) | Rolls, hops, swimming, gliding, timing and input | [JSON](data/player-motion.json) |
| [Camera, animation and sound](docs/presentation-systems.md) | Camera, animation, sound, effect and rendering names and where they are used | [JSON](data/presentation-systems.json) |

### Quests, events and minigames

| Page | What it tells you | Data |
|---|---|---|
| [Events and quest steps](docs/event-graph.md) | All events, quest steps and saved expressions | [JSON](data/event-graph.json) |
| [Who sets or checks what](docs/event-graph.md) | 26,225 links: what checks, sets, plays, calls or requires each flag | [JSON](data/event-graph-edges.json) |
| [Conditions of those links](docs/event-graph.md) | 7,206 conditions used by the links | [JSON](data/event-graph-conditions.json) |
| [NPC schedules and quests](docs/npc-quests.md) | Where people are and when, and how quests move on | [JSON](data/npc-quests.json) |
| [Dialogue choices](docs/npc-quests.md) | 742 choices and what each answer leads to; no dialogue text | [JSON](data/npc-quests-choices.json) |
| [Threads of Time log](docs/threads-of-time.md) | The 20 log entries with their quest keys, steps and events | [JSON](data/threads-of-time.json) |
| [Minigames and fishing](docs/minigame-rules.md) | Prices, timers, score limits, prizes and records | [JSON](data/minigame-rules.json) |
| [Logic file format](docs/ainb.md) | How `.ainb` logic, AI and sequence files are built, with a parser | |

### Running game and code

| Page | What it tells you | Data |
|---|---|---|
| [Reading live memory](docs/live-memory.md) | Attach to a port and read the save tables from the running game | [JSON](data/live-memory.json) |
| [How Ocarina Atlas reads memory](docs/live-memory-emulators.md) | Its emulator and port backends, checked against our findings | [JSON](data/live-memory-emulators.json) |
| [Live telemetry](docs/live-observations.md) | The Longshot data stream, and where values live in memory | [JSON](data/live-observations.json) |
| [Where live state sits](docs/runtime-state-locations.md) | Addresses for player, scene, event, dialogue and clock state | [JSON](data/runtime-state-locations.json) |
| [Published function addresses](docs/gamedata-functions.md) | Community addresses for reading keys, pouch and dungeon items, per build | [JSON](data/gamedata-functions.json) |
| [Item, event and warp calls](docs/grant-and-warp-paths.md) | What the program calls to give items, start events and warp | [JSON](data/grant-and-warp-paths.json) |
| [Mod addresses checked](docs/mod-offsets-verification.md) | Cheat GUI and Wayfarer addresses compared with our own copy | [JSON](data/mod-offsets-verification.json) |
| [Reading your own game files](docs/remake-extract.md) | File formats, the extraction tool, and what changed since version 1.0.0 | [JSON](data/remake-extract.json) |

### Sources, evidence and open work

| Page | What it tells you | Data |
|---|---|---|
| [Source list](docs/source-registry.md) | Every community file used, with revision, link and licence | [JSON](data/source-registry.json) |
| [In-game checks](docs/verification-delta.md) | 27 checks to do in the game, most useful first, in 8 sittings | [JSON](data/verification-delta.json) |
| [Coverage audit](docs/coverage-audit.md) | Totals, dead references, conflicts, old statements and credits, checked in CI | [JSON](data/coverage-audit.json) |
| [Open questions](docs/open-questions.md) | 51 things nobody has settled yet, with what to test | [JSON](data/open-questions.json) |
| [In-game test session](docs/ingame-runbook.md) | Ordered steps, a checklist and an empty results form | [JSON](data/ingame-results-template.json) |
| [Mods survey](docs/gamebanana-mods-survey.md) | 284 mods sorted by how much game data they touch | [JSON](data/gamebanana-mods-survey.json) |
| [Evidence rules](docs/evidence-model.md) | How a fact is sourced, checked and kept when sources disagree ([schema](schemas/evidence-record.schema.json)) | |
| [Community projects](docs/external-references.md) | Public projects on the same formats, and how they compare with us | |
| [How to contribute](docs/contributing.md) | Report a mistake, what evidence is needed, how credit works, how to run the checks | |
| [Full index](docs/reference-index.md) | Every dataset in detail, the field dictionary, lookup and export | |
<!-- end of generated part -->

## Confidence levels

- **confirmed**: seen in game, or in a save comparison at the right moment.
- **likely**: names, game files and saves agree; not checked in game.
- **guess**: indirect; test it before use.
- **verified in game** (grants and medals): tried or watched in the running game.

What each level needs as evidence: [How to contribute](docs/contributing.md#what-evidence-each-level-needs).

## Reading and writing

Reading a save or the live tables is safe. Writing live memory changes the running game: back up saves first, write only records you resolved through the hash map, check the vtable, write every copy and read it back. Write save files only with the game closed. Details: [safe editing](docs/editing.md).

## Versioning

- All facts are for game version **1.1.1** unless a row says otherwise; other tested builds are in [live-memory.json](data/live-memory.json) (`testedBuilds`).
- Releases are git tags `game-<version>-r<N>`, for example `game-1.1.1-r1`: the game build, then a counter for the data. The [CHANGELOG](CHANGELOG.md) has dated entries.
- When a new game build appears, facts are checked again. Unchecked facts keep their old build and confidence.

## Files

`docs/` is for reading, `data/` holds the same facts for programs, [`schemas/`](schemas/) describes every data file, `tools/` holds the generators, their tests and these tools:

| Tool | Does |
|---|---|
| `tools/lookup.py`, `tools/export_reference.py` | look something up; export the data ([how](docs/reference-index.md)) |
| `tools/save_diff.py` | compares two saves ([page](docs/save-diff-tool.md)) |
| `tools/live_probe.py`, `tools/telemetry.py` | read a running game, never write ([test session](docs/ingame-runbook.md), [telemetry](docs/live-observations.md)) |
| `tools/romfs_extract.py` | reads your own game files ([page](docs/remake-extract.md)) |
| [`tools/imhex`](tools/imhex) | patterns for the ImHex hex editor ([page](docs/imhex-pattern.md)) |
| `tools/evidence.py`, `tools/normalize_id.py`, `tools/validate.py` | check evidence records, IDs and data files ([page](docs/evidence-model.md)) |

## License

Code and our own text and data: [MIT](LICENSE). Third-party sources keep their own licences and are not relicensed here. No game files, assets, game text, save files or memory dumps are included; only names, hashes, offsets, types and counts.
