# External references

Public projects and tools that have researched the Ocarina of Time Switch 2 remake's save format, live memory, or game data. These are citations and cross-validation sources — not copied code or game assets.

## Save format research

### Bomb Flower (MIT, Dart/Flutter)
**Repository:** https://github.com/dazemc/bomb-flower  
**Focus:** Save file editor and save creator for Longshot  
**Published:** Full GameData schema from the game's own BYML dump

- **Schema:** `assets/schema/gamedata_110.json` contains 11,925 on-disk fields, 3,608 with verified names extracted from `GameDataList.Product.110.byml.zs` (provenance: host-code, struct-default, prefix-search, game-string)
- **Documentation:** `docs/SAVE-FORMAT.md`, `docs/FIELDS.md`, `docs/RESEARCH-FORMATS.md`
- **Schema revision:** Targets **2982123 (0x2d80eb)** — our reference is for game version 1.1.1
- **Container layout:** 40-byte header, 8-byte record table, 32 sentinel sections, pointer tail; all little-endian; no checksum
- **Field schema:** Field names not stored — keys are `Murmur3_x86_32(name, seed 0)`

**Cross-validation result (2026-12-12):**
- 216 of our 966 hashes overlap with BF's 3,608 named fields
- 210/216 names agree (leaf comparison)
- 1 conflict: `0x79DAF80A` (Water Temple boss key)
  - Our name: `DungeonInfo.WaterTemple.IsGetBossKey` (evidence: game files)
  - BF name: `GXaBp24` (nameSource: string)
  - Status: **our name preferred** (more specific, from game data; BF's is opaque)
- 643 of our hashes are present in BF but unnamed (presentOnDisk=true, verified=true)
- 107 of our hashes are not in BF at all (mostly PouchData items: Bottle C/D, wallet upgrades, fairy bless, etc.)

**License:** MIT — facts can be cited and cross-checked

## Live memory reading

### Ocarina-Atlas (AGPL-3.0, TypeScript/Electron)
**Repository:** https://github.com/antonioalvromero/Ocarina-Atlas  
**Focus:** Interactive map and collectible tracker with live telemetry from 8+ backends

- **Backends:** Lichii, Fritchii, CheezyEmu, Longshot, Project ReLink, Rekarina, Triforce, HeyListen, NX2Saria, NX2navi/OOT-PC
- **Memory reader:** `src/lib/lichii/memory-reader.ts` (37k chars)
  - Scans for GDM container hash-table
  - Reads master flag table chunks
  - Parses SaveBuf collectible and requirement ranges
  - Reads live position (x/y/z), yaw, scene name, age hint (child/adult)
  - Tracks 184/184 collectibles automatically
- **Approach:** Uses Lichii RPC as primary interface; reads guest heap pointers, validates sub36/sub6/sub24 buffers, derives dynamic vtables
- **Collectibles:** Maintains hash tables for master collected/heart container/heart piece IDs, SaveBuf collectibles, owned requirements

**Key techniques for trainer:**
- Container hash-table scanning with fallback strategies
- Master flag table validation and chunk parsing
- SaveBuf range parsing for collectibles vs requirements
- Live position/scene/age reading with address caching
- Session cache reset listeners for clean state management

**License:** AGPL-3.0 — reference approaches and hash constants only; do not copy code into MIT repos

## Randomizers and logic data

See the [pinned location, flag and logic cross-reference](randomizer-crossref.md) for both projects.

### OOTRR (GPL-3.0-or-later, Rust)
**Repository:** https://github.com/REALAZK/ootrr  
**Focus:** Randomizer for the Ocarina of Time remake (2026), supports Archipelago multiworld

- **Data:** `data/items.json`, `locations.json`, `flags.json`, `event_chests.json`, `entrances.json`, `skulltulas.json`, `shops.json`, per-area logic in `data/logic/World/**/*.json`
- **Scope:** Comprehensive location and item mapping for the remake
- **Tracks:** Pots, rocks, Skulltulas, event chests, entrance shuffle, logic helpers per area

### Clawshot (MIT, Python)
**Repository:** https://github.com/hiKareeem/Clawshot  
**Focus:** Item randomizer with tracker-friendly logic data

- **Data:** `src/clawshot/data/locations.toml` (location IDs and native items), `src/clawshot/data/world/*.toml` (world, port, helpers, items, settings, remake)
- **Port:** Translates from OoT Randomizer (N64) logic; pins upstream commit
- **Remake corrections:** Documents remake-specific regions, checks, items, and helpers
- **Tracker guide:** `docs/logic.md` explicitly maps data for ports and trackers

**License note:** MIT = safe to adapt logic structure; GPL (ootrr) = document facts only, no code

## Save editors

### OOT-SW2SE (MIT, HTML/JavaScript)
**Repository:** https://github.com/Traiver/OOT-SW2SE  
**Focus:** Save editor for the Switch 2 remake  
**Features:** Web version + Linux/macOS builds; regression tests for save editing

### oot26-save-editor (Python)
**Repository:** https://github.com/mrissaoussama/oot26-save-editor  
**Focus:** Desktop save editor; edit rupees, hearts, bottles, equipment, songs, flags, quest progress

### oot-sw2-save (Python CLI)
**Repository:** https://github.com/ZhaowTao/oot-sw2-save  
**Focus:** Command-line save editor; read and write save fields by name

See the [pinned save-editor comparison](save-editor-coverage.md) and its [per-field data](../data/save-editor-coverage.json) for names, hashes, type and default checks, and the option/account/caption findings.

## Trackers

### OOT-Remake-Auto-Tracker (Dart)
**Repository:** https://github.com/CedricKassen/OOT-Remake-Auto-Tracker  
**Focus:** Progress tracker that automatically reads save file for completed items/locations

### OOTRR Tracker
**Repository:** https://github.com/Br00ty/ootrr_tracker  
**Focus:** Location and item tracker for OOTRR randomizer; parses `.ootr` seed files

## Recompilations and modding

### Project ReLink (GPL-3.0, Rust)
**Repository:** https://github.com/pixl27/ProjectReLink  
**Focus:** Native PC recompilation of Ocarina of Time (Switch 2 remake)

### HeyListen (C++)
**Repository:** https://github.com/Sacrappy/HeyListen  
**Focus:** Native recompilation based on Hookshot

### NX2Saria (C, Vulkan)
**Repository:** https://github.com/Larbaco/NX2Saria  
**Focus:** Native PC recompilation for Windows and Linux on Vulkan

**Relevance:** Each recomp is a live target for memory reading and (in the trainer's case) writing; they may expose different internal structures

### HSML (C++)
**Repository:** https://github.com/ClaudioSchmidt/hsml  
**Focus:** Mod loader and shared mod menu for OoT Switch 2 PC ports

**Relevance:** If trainer needs to coexist with mods, HSML shows the modding architecture

## Decompilations (N64)

### zeldaret/oot (C)
**Repository:** https://github.com/zeldaret/oot  
**Focus:** Complete decompilation of The Legend of Zelda: Ocarina of Time (N64)

**Value:** Actor tables, item tables, asset extractors (asm-differ, tool chains) for cross-checking N64 facts against the remake

**License:** Public domain / no explicit license (check repo)

### OoT-Randomizer (Python)
**Repository:** https://github.com/OoTRandomizer/OoT-Randomizer  
**Focus:** Original N64 randomizer with extensive logic data

**Value:** Upstream logic source that both ootrr and Clawshot port from

## Hermes plugins and AI skills

### REA (Reverse Engineer Anything) plugin
**Repository:** https://github.com/NousResearch/hermes-official-plugins/tree/main/rea  
**Focus:** Official Hermes plugin for reverse engineering native binaries, .NET assemblies, Electron apps, Android packages, firmware

- **Skills:** `reverse-engineer-anything` (target routing, summary-first evidence paging, investigation planning)
- **MCP server:** rea-agents@6.7.0 over npx stdio
- **Use case:** Probe Longshot/ReLink/HeyListen binaries when mapping write paths for the trainer (M3 territory)

**Install:** Via `manage_connections` if binary-level RE is needed

### Agent skills (community)
**Repository:** https://github.com/moonlight-lupin/agent-skills  
**Focus:** Collection of AI agent skills for Hermes, organized by domain

**Value:** Scan for reusable workflows (save parsing, memory reading, data validation)

---

## Citation policy

- **MIT-licensed sources:** Facts and approaches can be cited and adapted
- **GPL sources:** Document facts, hashes, offsets, positions — no code copying
- **AGPL sources:** Reference approaches and constants — do not copy into MIT repos
- **No license:** Ideas only; do not adapt without permission

All external sources are **citations**, not dependencies. This repo contains no copied code, no game assets, no extracted text — only names, hashes, offsets, types, and counts found by observing saves and the running game, cross-checked against public research.
