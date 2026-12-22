# Changelog

Dated entries, newest first. Every entry applies to game version 1.1.1 (Switch 2 remake)
unless stated. Format: what changed in the facts, not in the tooling, unless marked *(tooling)*.
Releases are tagged `game-<version>-r<N>` (see [Versioning](README.md#versioning)).

## 2026-12-22

- **Correction, reset values:** 24 does not mean "per scene". Saves hold opened chests from up to 42 areas at once, so 24 survives an area change; 280 (ordinary enemies) does not. The reset bits now have likely meanings: area change, new day, options, title screen. See [docs/reset-types.md](docs/reset-types.md).
- **Correction, key names:** the game's key list is sorted by name, which shows eight recovered names were chance matches. Seven are replaced, `0xE00D05A4` is unnamed again, and 15 community names that pass the checks are added: 13,534 keys are named. See [docs/field-reconciliation.md](docs/field-reconciliation.md).
- Key rows: 103 missing types, save files and names filled in.
- Events: 26,225 links between flags, quest steps, events and logic modules, with conditions. *(tooling)* A read-only parser for the logic files (AINB) reads all 11,707 of them.
- Placed objects (save links, rooms, repeated IDs) and dungeon chests (132 ordinary, 6 traps with their own flag). The in-game runbook has a new step 5e.
- Actors: all 8,373 with parent, category and gameplay components. Combat: weapon damage, resistances of 697 targets and 27 exception rules that public per-enemy tables leave out.
- Enemies: 1,503 placements with conditions and respawn settings, summons and field spawners.
- Loot: 102 drop tables, 80 subtables, the global rules and 2,667 placed drops. Shops: all 128 shelves with prices, the one story discount and stock limits.
- World: 161 exits, 519 start positions, event map changes and grottos; 3,521 barriers, 629 paths and 3,067 talk, lock-on and look settings.
- **Correction, kill counters:** 29 of the 48 counters marked confirmed had no recorded rise behind them and are now likely. The other 19 keep confirmed, with the recorded rise as evidence.
- Items: what counts as owned against held, bag sizes, upgrades and pickup effects. Amiibo: reward rows, refusals and the once per date limit; the two masks have no limit.
- Location checks: 742 community records against the game files, 533 of them one-time checks, with proposals for the checklist (nothing in it was changed).
- Medals: `0x15EA6AA2` behaves like a percentage (Explorer) and `0x9004BD5A` follows the Boss Rush courses (Hero of Historic Battles), both likely. Monster's Bane is not the sum of the kill counters.
- NPCs: 379 actors, 502 schedules, 742 dialogue choices and 45 quests, without any dialogue text.
- Live telemetry: the Longshot stream and a parser that only reads. Movement: 97 values from the parameter files; walking and running speed are not in them.
- An index of camera, animation, sound, effect and rendering names.
- **The clock was read in the running game** (Rekarina 2.0.11): 120 game seconds per real second, so a day lasts 12 real minutes. The table layout found on Rekarina 1.2.1 is the same on 2.0.11.
- In-game checks: 27 checks in 8 sittings, most useful first, with `tools/check_saves.py` to compare saves. Open questions now show what later work answered.
- Reference index: a shorter README, every dataset described with sources and confidence, a field dictionary, `tools/lookup.py`, an export command and a contributor guide.
- *(tooling)* Coverage audit: totals, dead references, conflicts, outdated statements and credits, checked in CI. The source list now has 121 files from 16 projects. 33 outdated statements it found are corrected.
- Dungeons: 206 doors, 39 small-key locks with 39 keys and 6 boss-key locks, with rooms joined where doors and openings show it. 153 of 176 community key counts fit.
- World state: the save holds the clock (`0xEF10B80F`, seconds since midnight and moon phase), what sets and stops it, and each map's starting weather.
- Minigames: 16 games with prices, timers, score limits and prizes, and the fishing pond.
- Enemies: senses, speeds, states and 331 attack choices with conditions, for 342 actors, and what each cause of death leads to.
- Bosses: 18 fights with stun windows, 42 phases, scenes and rematches. Both reported stun times are reproduced; the unnamed boss is Bongo Bongo.
- **Correction, time of day:** the page said the save does not hold the clock. It does.
- Older pages updated to match the new findings: medal counters, Monster's Bane, switches, boss stun times, and live locations where community projects found more or disagree with us.
- Version comparison: the public 1.0.0 tables of scenes, start positions, drops, actor parameters and event links match a full read of the 1.1.1 files, except one flag the boss rush reset now also clears. The public actor stats lack inherited fields in 159 files. See [docs/remake-extract.md](docs/remake-extract.md).
- *(tooling)* `tools/romfs_extract.py` reads your own extracted 1.1.1 files and writes private tables; `tools/romfs.py` and `tools/evfl.py` parse packs, BYML and event charts.
- Keys: nine moved from likely to confirmed on recorded save diffs: the Gohma, King Dodongo and Gold Skulltula kill counters, the Death Mountain fountain event and its quest step, the Poe Collector quest step, and the held counts of the Keaton, Skull and Spooky Masks (which also drop to 0 while the mask is worn). Added the lifetime heart piece counter `0x0E34C167` (likely, no name known).

## 2026-12-21

- *(tooling)* Evidence model: provenance schema (`schemas/evidence-record.schema.json`) with registry-linked attribution checks (`tools/evidence.py`) — origin/verification/contributor axes, pinned source references, conflict history and explicit legacy gaps — plus lossless unsigned ID normalisation (`tools/normalize_id.py`). All existing data files pass `tools/validate.py` unchanged. Documented in [docs/evidence-model.md](docs/evidence-model.md).
- *(tooling)* CI: every push and pull request runs `tools/validate.py`, the source registry check and the tool tests.
- *(tooling)* Source registry: generated pinned file list with licence terms and caveats ([docs/source-registry.md](docs/source-registry.md)), lineage checks (`tools/check_source_registry.py`) and shared-origin bookkeeping so mirrors keep upstream credit.

## 2026-12-16

- Corrections: Hall of the Fallen Foes Stalfos and Lizalfos rows flagged (likely) and a Shabom row added; Giant's Knife checklist entry accepts `IsGet.Weapon_Sword_BrokenGiant` as an alternative; zeldaret/oot licence reworded (none declared); caption-file rupee key clarified (`CaptionData.CurrentRupee` is `0xA9557547`, the wallet is `PlayerStatus.CurrentRupee` `0xA77921D7`); the 54 named keys from the last naming pass now show their names in the key pages.
- [Open questions](docs/open-questions.md): indexed unresolved mappings and proposed checks, including the three recent public-source audits.
- Keys: corrected the [Scarecrow's Song reference](docs/keys/scarecrow.md). `IsGet.Item_Melody_ScarecrowSong` controls songbook visibility; `AskBonooru_listentothesong` marks a conversation step. The note array and timing data are likely; playback is still unverified.
- Live-memory audit: documented Ocarina Atlas v3.0.0's RPC and process-bridge backends, GameDataMgr and SaveBuf lookups, and live player telemetry. All 100 Skulltula pairs join to the reference; 25 u32 hashes are leads outside the structured key lists.
- Randomizer cross-reference: compared pinned OOTRR and Clawshot locations, flag evidence and reachability; 132 of 138 room-tagged chest placement IDs join to named open-state candidates.
- Save-editor coverage: compared three pinned catalogs with the reference and indexed 11,890 u32 and 4,872 u64 IDs not in the structured key lists. Recorded 66 editor leads on existing keys without promoting them to confirmed.
- Key-name leads: 53 Murmur3-matched name candidates (likely) for unnamed keys from OOTRR's flag list, with a gap analysis of why only 10 named keys overlap by name (tools/key_name_leads.py).
- GameData functions: published get/set, BoolExp, pouch and dungeon-item function offsets plus the GameDataMgr/PouchMgr/EventMgr pointer chain for builds 1.1.1 and 1.0.0, from Kabosune/oot-remake-modding (MIT); all likely, unverified by us. Its GameDataMgr offset differs from Ocarina Atlas's, unresolved.
- Original flag crosswalk: 364 zeldaret/oot flag and quest-item names with bit positions, 53 linked to our keys (49 likely, 4 guess), 311 unmatched.
- Key tables (build 1.1.1): open-addressed hash lookup, typed table layouts and counts (26,654 entries), member hash = Murmur3 of "Struct.Member" (confirmed for 4,805 of 4,805 named members), no key-name table in the module.
- Container path (build 1.1.1): serialiser/parser, no checksum, Bool64 list must be ascending, commit via the platform commit call; refines save-format.md (Bool section has a zero separator). Static, likely.
- Grant and warp paths (build 1.1.1): pouch-add arguments and categories, dungeon-item calls, event-action table, warp request arguments, threading notes. Static, likely.
- Runtime state locations (build 1.1.1, static, likely): world/event/scene/game-data manager pointer variables, clock, event and dialogue state, medal table, with read recipes.
- Placement flag derivation (build 1.1.1): per-placement Bool key = Murmur3 of `<Struct>.<decimal id>` (reproduces three known keys); 64-bit table holds id and id xor 2.
- GameDataList facts: the game's key list has 26,654 entries (14,997 32-bit, 11,657 64-bit), no names inside; our 966 distinct hashes are a consistent subset (0 type/default/reset/file differences).
- *(tooling)* tools/save_diff.py and tools/gamedatalist_gap.py.
- Save format: decoded the option.sav event-log and position-trail ring buffers, five progress UInt64 keys, the Int64 keys, the header word, the Bool64 wildcard kind and the autosave cooldown (static analysis, likely).
- GameBanana survey: 284 mods classified (8 high, 88 medium, 188 low value for data mining); build 1.1.1 offsets from mod notes (likely); 13 key names confirmed by hash reproduction.
- Key-name recovery: 12,298 new key names (9,234 confirmed by hash reproduction, 3,945 likely) from derivation rules and game data strings; all 881 names already in the repo agree. The 64-bit keys are the placement ids themselves (or id xor 2), not name hashes.
- Keys: named 54 previously unnamed keys (12 per-instance flags, 42 time-of-day keys) whose names are reproduced exactly by Murmur3 of a derivation rule; 4 further candidates stay as leads.
- Key names from mod notes: MP, MPMax and CurrentRupee member hashes resolved, six PouchContentMaxNum.* keys named (all hash-reproduced).
- ImHex pattern for the GameData saves and fasttravel.sav (tools/imhex), verified against our parser on nine saves.
- GameDataList record formats from 17 modded lists: layouts, BoolExp opcodes, reset types as a bit mask, ExtraByte; Fast Travel destination table added to the grant-and-warp doc. Build ids 8E213F22 and B0110087 are the 1.1.1 rtld and subsdk0 modules.
- 100% save gap: the 87 extra 64-bit flags are world-object states (rupees, rocks, walls, hearts), not collectibles; fasttravel.sav is FTVR v1 and is not written by 1.1.1; the Giant's Knife is a Medigoron purchase.
- Mod offsets verified against our module: GameData chain and table layouts confirmed; the Wayfarer "magic" getters are rupee getters; Atlas's GameDataMgr offset is likely not the GameDataMgr in 1.1.1; 17 hook sites classified (likely).
- Key-name recovery pass 2: 249 new 32-bit names (131 BoolExp step comparisons, 118 HavePlayedEvent); 1,569 still unnamed.
- Placement key coverage: 407 of the unexplained 64-bit keys proven to be Master Quest dungeon placements (files absent from the install), 4,948 more inferred (likely); categories by actor class for tracker use.
- Zelda Notes static pass: Quest Challenger (20 Step_<Challenge> enums at Complete) and Traveler (36 IsVisitLocation bools) derived as likely; Hall keys for Dodongo, Flying Tile, Tailpasaran and Iron Knuckle; guesses for Hero of Historic Battles and Explorer; Stalfos and Lizalfos rows flagged for correction.
- Key-name recovery pass 3: 92 new names (65 confirmed by reproduction, 27 likely); 1,477 keys still unnamed.
- Added the in-game confirmation runbook, a checklist, a results template and tools/live_probe.py (read-only probe, synthetic-memory tests). Nothing in it was run in game yet.
- Note: Master Quest data (1,412 key names, 12 `_MQ` scenes in the add-on content) exists in the 1.1.1 files but the mode is not playable in this build; a Master Quest add-on is reported as planned. Tracked as future work only.
- Scarecrow's Song reference: note-array ids, timing-blob layout, learned-save key diffs and an untested edit recipe; the game's validation was not found.
- Equipment and D-pad reference: equip storage and name format, per-slot recipes, worn-state bools; no per-direction D-pad key exists (likely).
- Zelda Notes recorder (static): 28 recorder kinds, the statistics enum feeds a milestone reporter and not the save medal keys; no medal tier table in the main module, so thresholds must come from live play.

## 2026-12-12

- Keys: `IsAfterSell_Mask_Bunny` (0x7D3ACD77) — new "Masks" category; Bunny Hood sold flag from game-file name + 2026-11-23 save evidence.
- External references: `docs/external-references.md` — public projects that researched the same format (Bomb Flower BYML schema, Ocarina-Atlas live-memory reader, OOTRR/Clawshot randomizer data, save editors, recompiles, Hermes plugins).
- Save format: cross-validation against Bomb Flower's independent schema dump (216 hash overlaps, 210 name agreements, 1 resolved conflict, 0 type conflicts).
- Correction: area-number keys `0x73736CDE` (current) and `0x37C3F735` (previous) retyped Int64 → Int (s32) after Bomb Flower's independent decode of the same revision agreed; the values are small area indices confirmed across six saves, so the Int64 label came from 64-bit live-memory reads, not the save container (docs/rooms.md, docs/keys/other.md, data/keys/other.json).
- Bomb Flower corroboration pass: 14/16 of our Int64-labeled keys match their Int64 set (section-23 medal counters); no MaxRupee/wallet-capacity field on either side; quarter-heart Life units agree; their defaults-differs appendix (86 fields) overlaps 19 of our keys with matching schema defaults.

## 2026-11-30

- *(tooling)* JSON Schemas for all data files in `schemas/`; `tools/validate.py` checks them.
- README: index of every doc/data pair, versioning, license note and contribution steps.
- Time of day: day/night flags across saves, sunrise and sunset per world, lighting hours, unsaved clock keys.
- Checklist: 339 100% rows with save keys, confidence and per-save check.
- Logic: expression language, regions, 313 checks, beans, quest chains, maps and compasses, remake differences.
- Threads of Time: 20 entries with step keys, values and completing events; `Step_AllSage` meaning.
- Live memory: six ports, guest-to-host mapping, table strides and copies, per-port changes.
- Editing guide: key safety classes and 12 write recipes.
- Save format: header, section scheme, all 33 type layouts, Int64 area, checksum (none), ports, round-trip vector.
- Rooms: 80-stage scene table, area numbers, rooms and per-room checks and keys for 12 dungeons.
- Items: pouch table mapped to key names, capacity steps, slots, amiibo masks.
- Enums: all 144 Enum/EnumArray keys with value tables and equipment text vocabularies.
- Keys: reset types and defaults for all 967 keys; confidence and evidence on every key; 416 new keys with GameDataList metadata.

## 2026-11-29

- Keys: 146 new (Zelda Notes stat counters, 56 enemy-defeat counters, time of day, bean patches, pouch, area numbers); 29 confidence upgrades.
- Achievements: Zelda Notes medal counters and Hall of the Fallen Foes keys.
- Docs: per-category key links fixed.

## 2026-11-24

- Docs: keys README and category links regenerated.

## 2026-11-22

- First release: GameData key reference, MIT license.
