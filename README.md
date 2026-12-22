# Ocarina of Time (Switch 2) — reference

What has been mapped of the game's GameData store: save file format, key hashes,
names, types, what each key means, live process memory layout, and area/stage
mapping — for the Switch 2 remake (Hookshot / Longshot / Triforce / NX2navi ports).
This reference combines our own research on the Ocarina of Time remake with findings from
community repositories. We credit the original sources and note what we have independently
verified. See [CREDITS](CREDITS.md) for the full list.

Counts: 968 identified keys, 122 64-bit keys, 6 ports (5 game processes), 80 stages, 12 dungeons with 274 rooms.

Grant recipes (the exact writes that give each item) and per-location checklist
recipes are specific to one project and live in
[Boomerang Tracker's reference section](https://github.com/LucieTheFool/boomerang-tracker/tree/main/reference).

Looking for something to verify in game? See [open questions](docs/open-questions.md) and the [JSON index](data/open-questions.json).

## Start here

| I want to know… | Read |
|---|---|
| How save files are laid out (header, sections, type ids, Int64 area, checksum = none, account/option/caption, port differences, round-trip test vector) and how key hashes are computed; includes cross-validation against Bomb Flower's independent BYML-dump schema ; also the option ring buffers (event log, position trail), UInt64 key meanings and the autosave cooldown | [docs/save-format.md](docs/save-format.md) · [data/save-format.json](data/save-format.json) |
| How to attach to a port and read the tables from the running game (process names, guest-to-host mapping, strides, value copies, per-port changes, re-derive guide) | [docs/live-memory.md](docs/live-memory.md) · [data/live-memory.json](data/live-memory.json) |
| How Ocarina Atlas reaches each backend, locates GameData, and reads live collectibles and player position | [docs/live-memory-emulators.md](docs/live-memory-emulators.md) · [data/live-memory-emulators.json](data/live-memory-emulators.json) |
| What a specific save key means | [docs/keys/](docs/keys/index.md) by category, or [data/keys/index.json](data/keys/index.json) (all 968) |
| Which Scarecrow's Song key controls the songbook, and what is known about the notes and timing data | [docs/keys/scarecrow.md](docs/keys/scarecrow.md) · [data/keys/scarecrow.json](data/keys/scarecrow.json) |
| 64-bit placed-object flags (Skulltulas, some heart pieces) | [docs/keys64.md](docs/keys64.md) · [data/keys64.json](data/keys64.json) |
| What clears each key (area change, new day, title screen), with evidence from saves | [docs/reset-types.md](docs/reset-types.md) |
| Allowed values of every Enum key (144 keys: bottles, steps, options, UI, appearance) and the equipment text ids | [docs/enums.md](docs/enums.md) · [data/enums.json](data/enums.json) |
| Items, pouch contents and equipment: row names, key names, capacity steps, slots, amiibo masks | [docs/items.md](docs/items.md) · [data/items.json](data/items.json) |
| Stage ids, area groups, sub-locations | [docs/areas.md](docs/areas.md) · [data/areas.json](data/areas.json) · flag groups in [data/flag-groups.json](data/flag-groups.json) |
| Every stage id with its area number, rooms per dungeon (with their chests, Skulltulas and named room keys), and how the minimap is picked | [docs/rooms.md](docs/rooms.md) · [data/areas.json](data/areas.json) |
| Which keys are safe to write, which need companions (amiibo mask swap, bags, heart pieces, Skulltulas, save warp), which the game recomputes, and live-write versus save-file rules | [docs/editing.md](docs/editing.md) · [data/write-recipes.json](data/write-recipes.json) |
| The adult/child stage-name vocabulary and alias table | [docs/area-names.md](docs/area-names.md) |
| Zelda Notes medal counters and Hall of the Fallen Foes keys | [docs/achievements.md](docs/achievements.md) · [data/achievements.json](data/achievements.json) |
| Every Threads of Time entry (20) with its `Step_*` key, step values, and the `HavePlayedEvent.*` keys that complete it; what `Step_AllSage` means | [docs/threads-of-time.md](docs/threads-of-time.md) · [data/threads-of-time.json](data/threads-of-time.json) |
| What each check needs (region, age, items, songs; tricks off), the region graph and warp songs, bean patches, quest-chain turn-ins, dungeon maps and compasses, and where the remake differs from N64 | [docs/logic.md](docs/logic.md) · [data/logic.json](data/logic.json) |
| Day/night flags across saves, sunrise and sunset per world, lighting hours, fishing windows, the unsaved clock keys, and what is still unknown about the clock | [docs/time-of-day.md](docs/time-of-day.md) · [data/time-of-day.json](data/time-of-day.json) |
| Every 100% item and location (hearts, Skulltulas, songs, equipment, masks, Great Fairies, bosses, side quests, Big Poes, beans, trade turn-ins) with the save key(s) that mark it done, confidence and saves check | [docs/checklist.md](docs/checklist.md) · [data/checklist.json](data/checklist.json) |
| What public save editors know that our key lists lack, and which mappings disagree | [docs/save-editor-coverage.md](docs/save-editor-coverage.md) · [data/save-editor-coverage.json](data/save-editor-coverage.json) |
| How OOTRR and Clawshot locations map to reference save keys and logic, and how ordinary chest-open flags differ from placement IDs | [docs/randomizer-crossref.md](docs/randomizer-crossref.md) · [data/randomizer-crossref.json](data/randomizer-crossref.json) |
| Name candidates for unnamed keys from Murmur3 matches against OOTRR's list, and why the named overlap is small | [docs/key-name-leads.md](docs/key-name-leads.md) · [data/key-name-leads.json](data/key-name-leads.json) |
| Published GameData, BoolExp, pouch and dungeon-item function offsets and the GameDataMgr pointer chain, per build (likely, not verified by us) | [docs/gamedata-functions.md](docs/gamedata-functions.md) · [data/gamedata-functions.json](data/gamedata-functions.json) |
| Original N64 flag names and bit positions linked to our keys by meaning (53 of 364 matched; likely/guess only) | [docs/oot-original-flag-crosswalk.md](docs/oot-original-flag-crosswalk.md) · [data/oot-original-flag-crosswalk.json](data/oot-original-flag-crosswalk.json) |
| GameData key tables and hash lookup layout (build 1.1.1): hash-table slots, per-type entry layouts and counts, the `Struct.Member` Murmur3 name rule, key handle; no key-name table in the module | [docs/gamedata-key-tables.md](docs/gamedata-key-tables.md) · [data/gamedata-key-tables.json](data/gamedata-key-tables.json) |
| Where the game builds, parses and commits its save files (build 1.1.1): header, sections, Bool64 ordering, no checksum, commit calls | [docs/gamedata-container-path.md](docs/gamedata-container-path.md) · [data/gamedata-container-path.json](data/gamedata-container-path.json) |
| Item grant, dungeon-item, event-flow and warp call paths (build 1.1.1; static, likely): argument layouts, categories, threading | [docs/grant-and-warp-paths.md](docs/grant-and-warp-paths.md) · [data/grant-and-warp-paths.json](data/grant-and-warp-paths.json) |
| Static locations and read recipes for player, scene, event, dialogue, clock and medal state (build 1.1.1; likely) | [docs/runtime-state-locations.md](docs/runtime-state-locations.md) · [data/runtime-state-locations.json](data/runtime-state-locations.json) |
| How placements load and how a placement id becomes its save flag key (Murmur3 of `<Struct>.<decimal id>`; 64-bit id and id xor 2 pairs; build 1.1.1) | [docs/placement-flag-derivation.md](docs/placement-flag-derivation.md) · [data/placement-flag-derivation.json](data/placement-flag-derivation.json) |
| The game's own key list: format, counts per type, how our keys compare (26,654 entries; no names inside) | [docs/gamedatalist-facts.md](docs/gamedatalist-facts.md) · [data/gamedatalist-facts.json](data/gamedatalist-facts.json) |
| Save diff tool: diff two saves and print proposed evidence blocks | [docs/save-diff-tool.md](docs/save-diff-tool.md) (`tools/save_diff.py`) |
| The GameBanana mods for this game (284) classified by how much game data they touch, with build 1.1.1 offsets from mod notes and hash-confirmed key names | [docs/gamebanana-mods-survey.md](docs/gamebanana-mods-survey.md) · [data/gamebanana-mods-survey.json](data/gamebanana-mods-survey.json) |
| Mass key-name recovery: 13,179 of 14,997 32-bit keys named by hash-exact rules, and why the 64-bit keys are placement ids rather than name hashes | [docs/key-name-recovery.md](docs/key-name-recovery.md) · [data/key-name-recovery.json](data/key-name-recovery.json) |
| Key names confirmed from mod notes: MP, MPMax and CurrentRupee member hashes and six `PouchContentMaxNum.*` keys | [docs/key-name-leads-mods.md](docs/key-name-leads-mods.md) · [data/key-name-leads-mods.json](data/key-name-leads-mods.json) |
| ImHex pattern for all GameData saves and `fasttravel.sav`, verified headless against our parser, with a comparison to gamedatalib | [docs/imhex-pattern.md](docs/imhex-pattern.md) · [tools/imhex](tools/imhex) |
| GameDataList record formats from 17 modded lists: layouts, BoolExp opcode table, reset-type bit mask, ExtraByte | [docs/gamedatalist-record-formats.md](docs/gamedatalist-record-formats.md) · [data/gamedatalist-record-formats.json](data/gamedatalist-record-formats.json) |
| 100% save gap: what the extra 64-bit flags are, completion evidence beyond the checklist, Giant's Knife, `fasttravel.sav` layout | [docs/hundo-gap-analysis.md](docs/hundo-gap-analysis.md) · [data/hundo-gap-analysis.json](data/hundo-gap-analysis.json) |
| Cheat GUI and Wayfarer 1.1.1 offsets checked against our own module: GameData tables, wallet and magic getters, 17 hook sites, the Atlas offset | [docs/mod-offsets-verification.md](docs/mod-offsets-verification.md) · [data/mod-offsets-verification.json](data/mod-offsets-verification.json) |
| Key-name recovery pass 2: 249 more names (13,428 of 14,997 32-bit keys named) and the negative results for the remaining families | [docs/key-name-recovery-2.md](docs/key-name-recovery-2.md) · [data/key-name-recovery-2.json](data/key-name-recovery-2.json) |
| Where the 11,657 64-bit flag keys come from: 6,302 in area files, 407 proven Master Quest-only, 4,948 inferred; categories a tracker can use | [docs/placement-key-coverage.md](docs/placement-key-coverage.md) · [data/placement-key-coverage.json](data/placement-key-coverage.json) |
| Key-name recovery pass 3: 107 more names, 1,463 keys still unnamed | [docs/key-name-recovery-3.md](docs/key-name-recovery-3.md) · [data/key-name-recovery-3.json](data/key-name-recovery-3.json) |
| Scarecrow's Song: the four save records, note ids, 8-byte timing-blob layout and a likely save-edit recipe | [docs/scarecrow-song.md](docs/scarecrow-song.md) · [data/scarecrow-song.json](data/scarecrow-song.json) |
| Equipment and D-pad: equip String64 keys per slot, worn-state bools, assignable-item enums, per-slot save-edit recipes (likely) | [docs/equipment-and-dpad.md](docs/equipment-and-dpad.md) · [data/equipment-and-dpad.json](data/equipment-and-dpad.json) |
| Zelda Notes recorder: 28 event kinds mapped (static), the 27-entry statistics enum linked to 13 medals; no medal tier table exists in the main module | [docs/zelda-notes-recorder.md](docs/zelda-notes-recorder.md) · [data/zelda-notes-recorder.json](data/zelda-notes-recorder.json) |
| The in-game confirmation session: ordered steps, a one-page checklist, a results template and a read-only probe (`tools/live_probe.py`) | [docs/ingame-runbook.md](docs/ingame-runbook.md) · [checklist](docs/ingame-runbook-checklist.md) · [template](data/ingame-results-template.json) |
| Zelda Notes medals and Hall statues, static pass: Quest Challenger and Traveler derived, four more Hall keys, thresholds not in game files | [docs/zelda-notes-medals.md](docs/zelda-notes-medals.md) · [data/zelda-notes-medals.json](data/zelda-notes-medals.json) |
| Public projects that researched the same format (save editors, randomizers, live-memory trackers, recompiles) and how they cross-validate our facts | [docs/external-references.md](docs/external-references.md) |
| Reading your own 1.1.1 copy: file formats, extraction tool, and what changed since the public 1.0.0 tables (one event flag) | [docs/remake-extract.md](docs/remake-extract.md) · [data/remake-extract.json](data/remake-extract.json) (`tools/romfs_extract.py`) |
| Save fields checked against the game's own list: which community names hold, eight corrections | [docs/field-reconciliation.md](docs/field-reconciliation.md) · [data/field-reconciliation.json](data/field-reconciliation.json) (`tools/build_field_reconciliation.py`) |
| What checks, sets, plays, calls and requires each flag, quest step and event, with conditions; and the logic file format | [docs/event-graph.md](docs/event-graph.md) · [docs/ainb.md](docs/ainb.md) · [data/event-graph.json](data/event-graph.json) (`tools/build_event_graph.py`) |
| Placed objects that matter to play: save links, rooms, repeated IDs | [docs/scene-objects.md](docs/scene-objects.md) · [data/scene-objects.json](data/scene-objects.json) (`tools/build_scene_objects.py`) |
| Dungeon chests: 132 ordinary and 6 traps with their own flag | [docs/chest-evidence.md](docs/chest-evidence.md) · [data/chest-evidence.json](data/chest-evidence.json) (`tools/build_chest_evidence.py`) |
| Every actor: parent, category, gameplay components, life | [docs/actor-registry.md](docs/actor-registry.md) · [data/actor-registry.json](data/actor-registry.json) (`tools/build_actor_registry.py`) |
| Weapon damage, resistances and exception rules | [docs/combat-damage.md](docs/combat-damage.md) · [data/combat-damage.json](data/combat-damage.json) (`tools/build_combat_damage.py`) |
| Enemies: every placement, what summons or spawns the rest, and respawn settings | [docs/enemy-spawns.md](docs/enemy-spawns.md) · [data/enemy-spawns.json](data/enemy-spawns.json) (`tools/build_enemy_spawns.py`) |
| Loot tables, drop rules and placed drops (no odds: the files do not hold the drawing code) | [docs/loot-tables.md](docs/loot-tables.md) · [data/loot-tables.json](data/loot-tables.json) (`tools/build_loot_tables.py`) |
| Shop shelves, prices, discounts, stock limits and restocking | [docs/shop-stock.md](docs/shop-stock.md) · [data/shop-stock.json](data/shop-stock.json) (`tools/build_shop_stock.py`) |
| Exits, start positions, event map changes and grottos, with era and return path | [docs/world-transitions.md](docs/world-transitions.md) · [data/world-transitions.json](data/world-transitions.json) (`tools/build_world_transitions.py`) |
| Barriers, fall and restart volumes, paths, talk and lock-on settings (no meshes) | [docs/world-interactions.md](docs/world-interactions.md) · [data/world-interactions.json](data/world-interactions.json) (`tools/build_world_interactions.py`) |
| Items: owned, held and usable; upgrades and what a pickup does | [docs/item-acquisition.md](docs/item-acquisition.md) · [data/item-acquisition.json](data/item-acquisition.json) (`tools/build_item_acquisition.py`) |
| Amiibo: rewards, refusals, the daily limit and the scan log | [docs/amiibo-rules.md](docs/amiibo-rules.md) · [data/amiibo-rules.json](data/amiibo-rules.json) (`tools/build_amiibo_rules.py`) |
| 742 community location records against the game files, and checks a tracker does not have yet | [docs/location-checks.md](docs/location-checks.md) · [data/location-checks.json](data/location-checks.json) (`tools/build_location_checks.py`) |
| What raises the Zelda Notes counters, and when a Hall of the Fallen Foes statue opens | [docs/medal-evidence.md](docs/medal-evidence.md) · [data/medal-evidence.json](data/medal-evidence.json) (`tools/build_medal_evidence.py`) |
| NPC schedules, dialogue choices and quest outcomes | [docs/npc-quests.md](docs/npc-quests.md) · [data/npc-quests.json](data/npc-quests.json) · [data/npc-quests-choices.json](data/npc-quests-choices.json) (`tools/build_npc_quests.py`) |
| Live telemetry: the Longshot stream, a read-only parser, and where values live in memory | [docs/live-observations.md](docs/live-observations.md) · [data/live-observations.json](data/live-observations.json) (`tools/telemetry.py`) |
| Link's movement: rolls, hops, swimming, gliding, timing and input | [docs/player-motion.md](docs/player-motion.md) · [data/player-motion.json](data/player-motion.json) (`tools/build_player_motion.py`) |
| Camera, animation, sound, effect and rendering names, and where they are used | [docs/presentation-systems.md](docs/presentation-systems.md) · [data/presentation-systems.json](data/presentation-systems.json) (`tools/build_presentation_systems.py`) |
| Dungeon rooms, doors, locks, keys and switches, checked against community key counts | [docs/dungeon-routes.md](docs/dungeon-routes.md) · [data/dungeon-routes.json](data/dungeon-routes.json) (`tools/build_dungeon_routes.py`) |
| World clock (also in the save), day and night, weather and water levels | [docs/world-state.md](docs/world-state.md) · [data/world-state.json](data/world-state.json) (`tools/build_world_state.py`) |
| Minigames and fishing: prices, timers, score limits, prizes and records | [docs/minigame-rules.md](docs/minigame-rules.md) · [data/minigame-rules.json](data/minigame-rules.json) (`tools/build_minigame_rules.py`) |
| Boss fights: stun windows, phases, scenes and rematches | [docs/boss-mechanics.md](docs/boss-mechanics.md) · [data/boss-mechanics.json](data/boss-mechanics.json) (`tools/build_boss_mechanics.py`) |
| How enemies notice, move, attack and die | [docs/enemy-behaviour.md](docs/enemy-behaviour.md) · [data/enemy-behaviour.json](data/enemy-behaviour.json) (`tools/build_enemy_behaviour.py`) |
| How facts are provenanced: origin/verification/contributor axes, pinned source references, conflict history, exact identifier normalisation | [docs/evidence-model.md](docs/evidence-model.md) · [schemas/evidence-record.schema.json](schemas/evidence-record.schema.json) · `tools/evidence.py`, `tools/normalize_id.py` |

Machine-readable files have JSON Schemas in [schemas/](schemas/) (one per `data/*.json`, plus `schemas/keys/` for the key files); `python3 tools/validate.py` checks every data file against them.

## Versioning

- All facts are for game version **1.1.1** unless a row says otherwise; other builds are listed where tested (see `testedBuilds` in [data/live-memory.json](data/live-memory.json)).
- Releases are git tags `game-<version>-r<N>`, e.g. `game-1.1.1-r1`: the game build the facts describe, plus a revision counter for the data. The [CHANGELOG](CHANGELOG.md) has dated entries.
- When a new game build appears, facts are re-checked and the tag's version part changes; unchecked facts keep their old confidence and are not retagged.

## Confidence levels

- **confirmed**: seen in game, or in a save diff at the right moment.
- **likely**: the key name and the saves agree; not checked in game.
- **guess**: indirect inference; needs a diff before use.
- **verified in game** (grants): the write itself was tried in the running game and held.

## Reading vs writing

Reading a save or the live tables is safe. Writing live memory changes the running game: back up saves first, write only records you resolved through the hash map, check the vtable, write every copy and read it back. Write save files only with the game closed.

## Layout

`docs/` is human-readable; `data/` holds the same facts machine-readable.
Generated — do not edit by hand; it is regenerated after data changes.

## License

Code and our own prose and data: [MIT](LICENSE). Third-party sources and their licenses are cited where used; those sources are not relicensed here. No game files, assets, extracted text, save files or memory dumps are included; only names, hashes, offsets, types and counts.

## How to contribute findings

1. Pick the doc/data pair the finding belongs to (see the table above); for a new topic, add a `docs/<topic>.md` and `data/<topic>.json` pair and link it from this README.
2. Give each fact a confidence (confirmed / likely / guess) and one line of evidence (a save diff, a live read, a data table, the game version).
3. Any method is fine (saves, live memory, data tables, static analysis), but publish facts only: names, hashes, offsets, types, counts, each with the game build. No game files, keys, firmware, decompiled code, disassembly listings or copied game text; write in your own words.
4. Edit the JSON, then run `python3 tools/validate.py`; update the doc to match and add a dated line to the [CHANGELOG](CHANGELOG.md).
5. Open an issue or pull request. Keep local paths, real names and private notes out.

## How to contribute corrections

Found a key that behaves differently, a better name, or a confirmation? Open an issue or pull request with the key hash, the game build, what you did in game, and the before/after values (a save diff is ideal). Please send facts in your own words: no game files, assets or extracted text.
