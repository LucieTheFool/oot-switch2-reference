# Ocarina of Time (Switch 2) — reference

What has been mapped of the game's GameData store: save file format, key hashes,
names, types, what each key means, live process memory layout, and area/stage
mapping — for the Switch 2 remake (Hookshot / Longshot / Triforce / NX2navi ports).
Everything here was found by observing saves and the running game, not decompiled.
Facts taken from other sources are cited where they appear.

Counts: 967 identified keys, 122 64-bit keys, 6 ports (5 game processes), 80 stages, 12 dungeons with 274 rooms.

Grant recipes (the exact writes that give each item) and per-location checklist
recipes are specific to one project and live in
[Boomerang Tracker's reference section](https://github.com/LucieTheFool/boomerang-tracker/tree/main/reference).

Looking for something to verify in game? See [open questions](docs/open-questions.md) and the [JSON index](data/open-questions.json).

## Start here

| I want to know… | Read |
|---|---|
| How save files are laid out (header, sections, type ids, Int64 area, checksum = none, account/option/caption, port differences, round-trip test vector) and how key hashes are computed; includes cross-validation against Bomb Flower's independent BYML-dump schema | [docs/save-format.md](docs/save-format.md) · [data/save-format.json](data/save-format.json) |
| How to attach to a port and read the tables from the running game (process names, guest-to-host mapping, strides, value copies, per-port changes, re-derive guide) | [docs/live-memory.md](docs/live-memory.md) · [data/live-memory.json](data/live-memory.json) |
| How Ocarina Atlas reaches each backend, locates GameData, and reads live collectibles and player position | [docs/live-memory-emulators.md](docs/live-memory-emulators.md) · [data/live-memory-emulators.json](data/live-memory-emulators.json) |
| What a specific save key means | [docs/keys/](docs/keys/index.md) by category, or [data/keys/index.json](data/keys/index.json) (all 967) |
| Which Scarecrow's Song key controls the songbook, and what is known about the notes and timing data | [docs/keys/scarecrow.md](docs/keys/scarecrow.md) · [data/keys/scarecrow.json](data/keys/scarecrow.json) |
| 64-bit placed-object flags (Skulltulas, some heart pieces) | [docs/keys64.md](docs/keys64.md) · [data/keys64.json](data/keys64.json) |
| When keys reset (per scene, on load, never) and their defaults | [docs/reset-types.md](docs/reset-types.md) |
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
| Public projects that researched the same format (save editors, randomizers, live-memory trackers, recompiles) and how they cross-validate our facts | [docs/external-references.md](docs/external-references.md) |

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
3. Black-box only: saves, read-only live memory and data tables. No disassembly or decompilation, and no copied game text; write in your own words.
4. Edit the JSON, then run `python3 tools/validate.py`; update the doc to match and add a dated line to the [CHANGELOG](CHANGELOG.md).
5. Open an issue or pull request. Keep local paths, real names and private notes out.

## How to contribute corrections

Found a key that behaves differently, a better name, or a confirmation? Open an issue or pull request with the key hash, the game build, what you did in game, and the before/after values (a save diff is ideal). Please send facts in your own words: no game files, assets or extracted text.
