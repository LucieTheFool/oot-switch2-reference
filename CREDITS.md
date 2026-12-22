# Credits

This reference combines our own research on the Ocarina of Time remake with findings
from community repositories. We credit the original sources and note what we have
independently verified. A project is credited only after the material it is
credited for has been read; each entry links the revision, says what was taken from it
and what licence applies. Sources we consulted but did not use are listed separately at
the end.

The per-project research notes, pins and cross-validation results live in
[docs/external-references.md](docs/external-references.md), which is linked from the
[README](README.md). The full pinned file list — every cited file with its revision,
licence terms and consulted-only caveats — is generated into
[docs/source-registry.md](docs/source-registry.md) from
`data/source-registry.json` (regenerate with `python3 tools/render_source_registry.py`).
This page is the credit index.

## Findings used

| Project (handle) | Pinned revision | Contribution area | Terms at the pinned revision | Where the findings are used |
|---|---|---|---|---|
| [Bomb Flower — dazemc](https://github.com/dazemc/bomb-flower) | [`fc0ec7e2`](https://github.com/dazemc/bomb-flower/tree/fc0ec7e261662bff644cce0741973831e80d1566) | Save format | MIT | Cross-check of the save container, key hashes and types; two area-index keys were retyped Int64 → Int after its decode agreed ([save-format](docs/save-format.md), [rooms](docs/rooms.md), [keys/other](docs/keys/other.md)). No revision was noted at the time (2026-12-12); this was the newest one |
| [Clawshot — hiKareeem](https://github.com/hiKareeem/Clawshot) | [`ae01d560`](https://github.com/hiKareeem/Clawshot/tree/ae01d560dead9568befd1420af9fcf229ecf2361), [`fd03e78b`](https://github.com/hiKareeem/Clawshot/tree/fd03e78b53b9551232503e2f7afe4f94764240a9) | Randomizer data | MIT with attribution requirements (NOTICE) | Names and matches for 64-bit placement flags ([keys64.json](data/keys64.json)), location, flag and logic cross-reference with the trap classification of six chests ([randomizer-crossref](docs/randomizer-crossref.md), [chest-evidence](docs/chest-evidence.md)), the 742 location records checked in [location-checks](docs/location-checks.md), and comparisons in [dungeon-routes](docs/dungeon-routes.md), [item-acquisition](docs/item-acquisition.md), [shop-stock](docs/shop-stock.md). Its world rules are translated from OoT Randomizer (MIT) |
| [gamedatalib — McSpazzy](https://github.com/McSpazzy/gamedatalib) | [`7a285d63`](https://github.com/McSpazzy/gamedatalib/tree/7a285d63a281819b3a51568eb5ef1c68fee959fc) | Save container format | MIT | Compared with our reading of the container ([gamedata-container-path](docs/gamedata-container-path.md), [imhex-pattern](docs/imhex-pattern.md)). No revision was noted at the time; this is the newest one |
| [Hookshot — ItsNotRexed](https://github.com/ItsNotRexed/Hookshot) | [`38b90dfe`](https://github.com/ItsNotRexed/Hookshot/tree/38b90dfe70abcd9e9a9c09d17b70808c16f0153d) | Save editing and live memory | GPL-3.0 | Item catalogue compared with the game's item table and amiibo masks ([item-acquisition](docs/item-acquisition.md), [amiibo-rules](docs/amiibo-rules.md)) |
| [Longshot — MagicBeanDev](https://git.magicbean.dev/MagicBeanDev/Longshot) | [`a2dc5385`](https://git.magicbean.dev/MagicBeanDev/Longshot/src/commit/a2dc5385901812d183c4b7f0f9d48b295f17a510), [`9af4808f`](https://git.magicbean.dev/MagicBeanDev/Longshot/src/commit/9af4808f8b3e3a4ba1b45bb61cbd3d12a829121f), [`09cbdd97`](https://git.magicbean.dev/MagicBeanDev/Longshot/src/commit/09cbdd979eacfbd0c83e27fad7e50380985af02d) | Live memory and state feed | GPL-3.0 | Stream format and runtime locations ([live-observations](docs/live-observations.md)), input and sprint notes ([player-motion](docs/player-motion.md)), port options ([presentation-systems](docs/presentation-systems.md)), item list ([item-acquisition](docs/item-acquisition.md)); an older revision named item flags and stock keys in [keys/item-owned](docs/keys/item-owned.md) and [keys/pouch-contents](docs/keys/pouch-contents.md) |
| [NX2navi Trainer — Miragui](https://github.com/Miragui/NX2navi-Trainer) | [`24005436`](https://github.com/Miragui/NX2navi-Trainer/tree/24005436d4506f6016510920c9b310f8b508f04c) | Live memory | MIT | Names of five stock count keys, found first by this project ([keys/pouch-contents](docs/keys/pouch-contents.md)). No revision was noted at the time (2026-11-17); this was the newest one |
| [Ocarina-Atlas — antonioalvromero](https://github.com/antonioalvromero/Ocarina-Atlas) | [`4ae9f3c9`](https://github.com/antonioalvromero/Ocarina-Atlas/tree/4ae9f3c985741be118a130aef1be7a85804070cd) | Live memory and save reading | AGPL-3.0-or-later | Backend, GameDataMgr/SaveBuf and collectible-hash audit: 100 Skulltula pairs join to the reference; 25 u32 hashes kept as leads ([live-memory-emulators](docs/live-memory-emulators.md)); facing and position compared ([live-observations](docs/live-observations.md)) |
| [oot-remake-easy-fishing — pedro-ggomes](https://github.com/pedro-ggomes/oot-remake-easy-fishing) | [`4b06708d`](https://github.com/pedro-ggomes/oot-remake-easy-fishing/tree/4b06708de1dc4f652f08588649d18edaa3c783f6) | Fishing mod | MIT | The original values it names were compared with the game files, and it showed where they are ([minigame-rules](docs/minigame-rules.md)) |
| [oot-remake-modding — Kabosune](https://github.com/Kabosune/oot-remake-modding) | [`df9c4268`](https://github.com/Kabosune/oot-remake-modding/tree/df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498) | Modding tools and symbols | MIT with attribution requirements | Published GameData function offsets and the GameDataMgr pointer chain, restated in our own words, all marked likely ([gamedata-functions](docs/gamedata-functions.md), [mod-offsets-verification](docs/mod-offsets-verification.md), [runtime-state-locations](docs/runtime-state-locations.md)); camera, animation, enemy spawning and event flow notes compared ([presentation-systems](docs/presentation-systems.md), [enemy-spawns](docs/enemy-spawns.md), [npc-quests](docs/npc-quests.md)) |
| [OoT26-docs — tustin2121](https://github.com/tustin2121/OoT26-docs) | [`4466f1a1`](https://github.com/tustin2121/OoT26-docs/tree/4466f1a18c955d4e9af4e2b178c8b798f6464495) | Public data extracts and mechanics docs | no licence grant found in the pinned tree | The 1.0.0 tables every 1.1.1 table was compared with ([remake-extract](docs/remake-extract.md), [actor-registry](docs/actor-registry.md), [scene-objects](docs/scene-objects.md), [chest-evidence](docs/chest-evidence.md), [enemy-spawns](docs/enemy-spawns.md), [loot-tables](docs/loot-tables.md), [event-graph](docs/event-graph.md), [world-transitions](docs/world-transitions.md)); measured movement speeds ([player-motion](docs/player-motion.md)); damage and boss claims ([combat-damage](docs/combat-damage.md), [boss-mechanics](docs/boss-mechanics.md)); the flag list shared with oot26-save-editor |
| [OOT-SW2SE — Traiver](https://github.com/Traiver/OOT-SW2SE) | [`738bd1dd`](https://github.com/Traiver/OOT-SW2SE/tree/738bd1dd1736e7754ae3358301f67bb88bf1f448) | Save editing | MIT | Public-editor coverage: ID catalog cross-check ([save-editor-coverage](docs/save-editor-coverage.md)) |
| [oot-sw2-save — ZhaowTao](https://github.com/ZhaowTao/oot-sw2-save) | [`34f453c3`](https://github.com/ZhaowTao/oot-sw2-save/tree/34f453c37968f88354eec5c3340cfe646c5398e8) | Save editing | MIT | Public-editor coverage: field dictionary and default cross-check ([save-editor-coverage](docs/save-editor-coverage.md)). It credits Traiver for much of its dictionary |
| [oot26-save-editor — mrissaoussama](https://github.com/mrissaoussama/oot26-save-editor) | [`fe630bb3`](https://github.com/mrissaoussama/oot26-save-editor/tree/fe630bb3539c88c5525d3e37bc36bd0c203e2815) | Save editing and extract builders | no licence declared at this revision | **14 key names** that passed our checks and are now in the key list, and 4 that did not ([field-reconciliation](docs/field-reconciliation.md), [key-name-recovery-3](docs/key-name-recovery-3.md)); catalog IDs indexed as leads ([save-editor-coverage](docs/save-editor-coverage.md)); names of drop tables ([loot-tables](docs/loot-tables.md)); damage analysis ([combat-damage](docs/combat-damage.md)); how the public extracts were made ([remake-extract](docs/remake-extract.md), [event-graph](docs/event-graph.md)) |
| [ootrr — ootrando](https://github.com/ootrando/ootrr) | [`ac516908`](https://github.com/ootrando/ootrr/tree/ac51690817cffe63d3fb201b8ed88cdb935753e0), [`1e9248f5`](https://github.com/ootrando/ootrr/tree/1e9248f5dd603374b5c87fa4083cedf6d0e87263) | Randomizer data | GPL-3.0-or-later | Location, flag and logic cross-reference ([randomizer-crossref](docs/randomizer-crossref.md)); name candidates for unnamed keys by Murmur3 match ([key-name-leads](docs/key-name-leads.md)); enemy placements, kinds and action names ([enemy-spawns](docs/enemy-spawns.md), [enemy-behaviour](docs/enemy-behaviour.md)); comparisons in [dungeon-routes](docs/dungeon-routes.md), [field-reconciliation](docs/field-reconciliation.md), [item-acquisition](docs/item-acquisition.md), [location-checks](docs/location-checks.md), [npc-quests](docs/npc-quests.md), [shop-stock](docs/shop-stock.md). The older revision was read at the project's earlier address, REALAZK/ootrr |
| [ProjectReLink — pixl27](https://github.com/pixl27/ProjectReLink) | [`54c76d55`](https://github.com/pixl27/ProjectReLink/tree/54c76d55c8182a9eaca0db82a12c438842236038), [`6b09809a`](https://github.com/pixl27/ProjectReLink/tree/6b09809a16ce7bac2b3e2ce5108388d9584eeac0) | Native remake port | GPL-3.0 | Notes on the AINB format, used as a guide ([ainb](docs/ainb.md)); item list ([item-acquisition](docs/item-acquisition.md)) and teleport header ([world-transitions](docs/world-transitions.md)) compared. It is a modified version of Longshot: the shared item list counts as one source, Longshot's |
| [sloperina — PracticeROM](https://github.com/PracticeROM/sloperina) | [`0459b7a2`](https://github.com/PracticeROM/sloperina/tree/0459b7a2bff5e0aa4fe44173436730cfab6d11b6) | Game data, findings and scene data | GPL-3.0 | **One key name** now in the key list ([field-reconciliation](docs/field-reconciliation.md), [key-name-recovery-3](docs/key-name-recovery-3.md)); runtime locations of the event flag, message window, enemy life and actor manager, read live by its author ([live-observations](docs/live-observations.md)); clock ([world-state](docs/world-state.md)); physics step ([player-motion](docs/player-motion.md)); chest behaviour ([loot-tables](docs/loot-tables.md)); exits, places, warps, barriers, rails and interactions compared ([world-transitions](docs/world-transitions.md), [world-interactions](docs/world-interactions.md)) |
| [zeldaret/oot](https://github.com/zeldaret/oot) | [`9c488d1f`](https://github.com/zeldaret/oot/tree/9c488d1fc73b1706eeabaf6cda76798161ca1ede) | Original N64 decompilation | no licence declared at this revision | Original flag-name crosswalk: 364 names with bit positions, 53 linked to our keys by meaning, naming links only ([oot-original-flag-crosswalk](docs/oot-original-flag-crosswalk.md)) |

Where two revisions are listed, older pages were built from the older one. Each doc and data
file carries its own pin.

### Web pages and other sources

Which version of each was used is in [docs/source-registry.md](docs/source-registry.md).

| Source | Used for | Terms |
|---|---|---|
| [Zelda Central](https://zeldacentral.com/games/ocarina-of-time-remake/gold-skulltula-locations/) | numbered Gold Skulltula guide, used to match 64-bit flags to checklist numbers ([keys64.json](data/keys64.json)) | web guide, not stated |
| [VGC](https://www.videogameschronicle.com/guide/zelda-ocarina-of-time-switch-2-all-gold-skulltula-locations-and-which-have-moved/) | dungeon Skulltula lists, a second check of the same matches ([keys64.json](data/keys64.json)) | web guide, not stated |
| [zootr-nx — TurtIeSocks](https://github.com/TurtIeSocks/zootr-nx) | reads the play time key with the same meaning ([zelda-notes-stats.json](data/keys/zelda-notes-stats.json)) | MIT when cited; GPL-3.0-or-later since 2026-12-03 |
| [ZeldaMods wiki, AINB page](https://epd.zeldamods.org/wiki/AINB) | general description of the format, used as a guide ([ainb](docs/ainb.md)) | not stated |
| [GameBanana](https://gamebanana.com) mod pages | names, offsets and record formats from mod notes; authors and links per mod are in [gamebanana-mods-survey](docs/gamebanana-mods-survey.md), the names in [key-name-leads-mods](docs/key-name-leads-mods.md) | differ per mod |

## Consulted, not used as findings

These N64-era projects were read during the community source review. Nothing from them has
been landed as a reference fact. They are credited so the credit survives mirrors of this page.

| Project (handle) | Pinned revision | Contribution area | Terms at the pinned revision |
|---|---|---|---|
| [oot-recompiled — JonB-Dev](https://github.com/JonB-Dev/oot-recompiled) | [`3c3b0bdc`](https://github.com/JonB-Dev/oot-recompiled/tree/3c3b0bdcc410296aa9efef14c7a67f1eaac24655) | N64 recomp symbol data | GPL-3.0 |
| [Shipwright — HarbourMasters](https://github.com/HarbourMasters/Shipwright) | [`426b6115`](https://github.com/HarbourMasters/Shipwright/tree/426b6115476505916ba7a707e68aee3f6489d20d) | N64 port actor and location data | see repository |
| [OoT-Randomizer — OoTRandomizer](https://github.com/OoTRandomizer/OoT-Randomizer) | [`dc67b5ee`](https://github.com/OoTRandomizer/OoT-Randomizer/tree/dc67b5ee22221b0da5a04931567f3ce687fef2d1) | N64 randomizer logic (upstream of ootrr and Clawshot) | MIT, some folders GPL |
| [fast64 — Fast-64](https://github.com/Fast-64/fast64) | [`7dc7771f`](https://github.com/Fast-64/fast64/tree/7dc7771f0f5ee3f5c4045cc3102e2865b6e3b97a) | N64 actor definitions | GPL-3.0 |

## Licence and attribution

- This repository's own prose, code and data are MIT ([LICENSE](LICENSE)). Third-party
  sources are not relicensed here; each keeps its own terms, noted per entry above.
- Only facts are taken from other sources: names, hashes, offsets, types, counts and
  classifications, each restated in our own words. No code, game files, assets,
  extracted text or memory dumps are copied.
- GPL and AGPL sources are documented as facts only. Sources with no declared licence are
  used as references for names and meanings, not as permission to redistribute.
- If this page is mirrored or forked, keep the credit table and the pinned revisions with
  it; the pins are part of the credit.