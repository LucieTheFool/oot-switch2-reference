# Credits

This reference combines our own research on the Ocarina of Time remake with findings
from community repositories. We credit the original sources and note what we have
independently verified. A project is credited only after the pinned revision it is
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
| [Bomb Flower — dazemc](https://github.com/dazemc/bomb-flower) | independent schema dump of the same GameData revision (2026-12-12) | Save format | MIT | Cross-validation of the save container, key hashes and types: two area-index keys were retyped Int64 → Int after its decode agreed ([save-format.md](docs/save-format.md), [docs/rooms.md](docs/rooms.md), [keys/other](docs/keys/other.md)) |
| [Ocarina-Atlas — antonioalvromero](https://github.com/antonioalvromero/Ocarina-Atlas) | [`4ae9f3c9`](https://github.com/antonioalvromero/Ocarina-Atlas/tree/4ae9f3c985741be118a130aef1be7a85804070cd) | Live memory and save reading | AGPL-3.0-or-later | Backend, GameDataMgr/SaveBuf and collectible-hash audit: 100 Skulltula pairs join to the reference; 25 u32 hashes kept as leads ([live-memory-emulators.md](docs/live-memory-emulators.md)) |
| [oot26-save-editor — mrissaoussama](https://github.com/mrissaoussama/oot26-save-editor) | [`fe630bb3`](https://github.com/mrissaoussama/oot26-save-editor/tree/fe630bb3539c88c5525d3e37bc36bd0c203e2815) | Save editing | no licence declared at this revision | Public-editor coverage: catalog IDs indexed as leads, 66 leads on existing keys, one public label kept against our live evidence ([save-editor-coverage.md](docs/save-editor-coverage.md)) |
| [OOT-SW2SE — Traiver](https://github.com/Traiver/OOT-SW2SE) | [`738bd1dd`](https://github.com/Traiver/OOT-SW2SE/tree/738bd1dd1736e7754ae3358301f67bb88bf1f448) | Save editing | MIT | Public-editor coverage: ID catalog cross-check ([save-editor-coverage.md](docs/save-editor-coverage.md)) |
| [oot-sw2-save — ZhaowTao](https://github.com/ZhaowTao/oot-sw2-save) | [`34f453c3`](https://github.com/ZhaowTao/oot-sw2-save/tree/34f453c37968f88354eec5c3340cfe646c5398e8) | Save editing | MIT | Public-editor coverage: field dictionary and default cross-check ([save-editor-coverage.md](docs/save-editor-coverage.md)) |
| [ootrr — ootrando](https://github.com/ootrando/ootrr) | [`ac516908`](https://github.com/ootrando/ootrr/tree/ac51690817cffe63d3fb201b8ed88cdb935753e0) | Randomizer data | GPL-3.0-or-later | Location, flag and logic cross-reference ([randomizer-crossref.md](docs/randomizer-crossref.md)); name candidates for unnamed keys by Murmur3 match ([key-name-leads.md](docs/key-name-leads.md)) |
| [Clawshot — hiKareeem](https://github.com/hiKareeem/Clawshot) | [`ae01d560`](https://github.com/hiKareeem/Clawshot/tree/ae01d560dead9568befd1420af9fcf229ecf2361) | Randomizer data | MIT with attribution requirements (NOTICE) | Location, flag and logic cross-reference, including the trap classification of the six chest exceptions ([randomizer-crossref.md](docs/randomizer-crossref.md)) |
| [oot-remake-modding — Kabosune](https://github.com/Kabosune/oot-remake-modding) | [`df9c4268`](https://github.com/Kabosune/oot-remake-modding/tree/df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498) | Modding tools and symbols | MIT with attribution requirements | Published GameData function offsets and the GameDataMgr pointer chain, restated in our own words, all marked likely ([gamedata-functions.md](docs/gamedata-functions.md)) |
| [zeldaret/oot](https://github.com/zeldaret/oot) | [`9c488d1f`](https://github.com/zeldaret/oot/tree/9c488d1fc73b1706eeabaf6cda76798161ca1ede) | Original N64 decompilation | no licence declared at this revision | Original flag-name crosswalk: 364 names with bit positions, 53 linked to our keys by meaning, naming links only ([oot-original-flag-crosswalk.md](docs/oot-original-flag-crosswalk.md)) |

The two randomizer cross-references were built against earlier pinned revisions
(`1e9248f5` of ootrr and `fd03e78b` of Clawshot, 2026-12-16); the table pins the current
revisions read at the 2026-12-21 source review. Each doc and data file carries its own pin.

## Consulted, not used as findings

These projects were read during the community source review. Nothing from them has been
landed as a reference fact yet; they are the place to look next. They are credited so the
credit survives mirrors of this page.

| Project (handle) | Pinned revision | Contribution area | Terms at the pinned revision |
|---|---|---|---|
| [Hookshot — ItsNotRexed](https://github.com/ItsNotRexed/Hookshot) | [`38b90dfe`](https://github.com/ItsNotRexed/Hookshot/tree/38b90dfe70abcd9e9a9c09d17b70808c16f0153d) | Save editing and live memory | GPL-3.0 |
| [Longshot — MagicBeanDev](https://git.magicbean.dev/MagicBeanDev/Longshot) | [`a2dc5385`](https://git.magicbean.dev/MagicBeanDev/Longshot/src/commit/a2dc5385901812d183c4b7f0f9d48b295f17a510) | Live memory and state feed | GPL-3.0 |
| [sloperina — PracticeROM](https://github.com/PracticeROM/sloperina) | [`0459b7a2`](https://github.com/PracticeROM/sloperina/tree/0459b7a2bff5e0aa4fe44173436730cfab6d11b6) | Game data, findings and scene data | GPL-3.0 |
| [ProjectReLink — pixl27](https://github.com/pixl27/ProjectReLink) | [`54c76d55`](https://github.com/pixl27/ProjectReLink/tree/54c76d55c8182a9eaca0db82a12c438842236038) | Native remake port | GPL-3.0 |
| [OoT26-docs — tustin2121](https://github.com/tustin2121/OoT26-docs) | [`4466f1a1`](https://github.com/tustin2121/OoT26-docs/tree/4466f1a18c955d4e9af4e2b178c8b798f6464495) | Public data extracts and mechanics docs | no licence grant found in the pinned tree |
| [oot-recompiled — JonB-Dev](https://github.com/JonB-Dev/oot-recompiled) | [`3c3b0bcc`](https://github.com/JonB-Dev/oot-recompiled/tree/3c3b0bdcc410296aa9efef14c7a67f1eaac24655) | N64 recomp symbol data | see repository |
| [Shipwright — HarbourMasters](https://github.com/HarbourMasters/Shipwright) | [`426b6115`](https://github.com/HarbourMasters/Shipwright/tree/426b6115476505916ba7a707e68aee3f6489d20d) | N64 port actor and location data | see repository |
| [OoT-Randomizer — OoTRandomizer](https://github.com/OoTRandomizer/OoT-Randomizer) | [`dc67b5ee`](https://github.com/OoTRandomizer/OoT-Randomizer/tree/dc67b5ee22221b0da5a04931567f3ce687fef2d1) | N64 randomizer logic (upstream of ootrr and Clawshot) | see repository |
| [fast64 — Fast-64](https://github.com/Fast-64/fast64) | [`7dc7771f`](https://github.com/Fast-64/fast64/tree/7dc7771f0f5ee3f5c4045cc3102e2865b6e3b97a) | N64 actor definitions | see repository |
| [oot-remake-easy-fishing — pedro-ggomes](https://github.com/pedro-ggomes/oot-remake-easy-fishing) | [`4b06708d`](https://github.com/pedro-ggomes/oot-remake-easy-fishing/tree/4b06708de1dc4f652f08588649d18edaa3c783f6) | Fishing mod (mod notes cross-check only) | see repository |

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