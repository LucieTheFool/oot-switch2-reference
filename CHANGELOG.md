# Changelog

Dated entries, newest first. Every entry applies to game version 1.1.1 (Switch 2 remake)
unless stated. Format: what changed in the facts, not in the tooling, unless marked *(tooling)*.
Releases are tagged `game-<version>-r<N>` (see [Versioning](README.md#versioning)).

## 2026-12-16

- [Open questions](docs/open-questions.md): indexed unresolved mappings and proposed checks, including the three recent public-source audits.
- Keys: corrected the [Scarecrow's Song reference](docs/keys/scarecrow.md). `IsGet.Item_Melody_ScarecrowSong` controls songbook visibility; `AskBonooru_listentothesong` marks a conversation step. The note array and timing data are likely; playback is still unverified.
- Live-memory audit: documented Ocarina Atlas v3.0.0's RPC and process-bridge backends, GameDataMgr and SaveBuf lookups, and live player telemetry. All 100 Skulltula pairs join to the reference; 25 u32 hashes are leads outside the structured key lists.
- Randomizer cross-reference: compared pinned OOTRR and Clawshot locations, flag evidence and reachability; 132 of 138 room-tagged chest placement IDs join to named open-state candidates.
- Save-editor coverage: compared three pinned catalogs with the reference and indexed 11,890 u32 and 4,872 u64 IDs not in the structured key lists. Recorded 66 editor leads on existing keys without promoting them to confirmed.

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
