# GameBanana mods survey (Ocarina of Time, Switch 2)

Snapshot 2026-12-16, game page id 26242, game version 1.1.1. Machine-readable: [../data/gamebanana-mods-survey.json](../data/gamebanana-mods-survey.json). Facts only: no file contents, no download links; each mod is cited by its public page.

Counts: 284 mods; HIGH 8, MEDIUM 88, LOW 188.
Classification: HIGH = reveals key names, structures or addresses, or reads/writes GameData; MEDIUM = edits data tables or code whose format we can learn from; LOW = cosmetic (textures, models, audio, text).

## Categories

| Category | Mods |
|---|---|
| Textures and Models | 131 |
| Gameplay | 66 |
| Miscellaneous | 21 |
| UI | 21 |
| Audio | 19 |
| Data and Parameters | 10 |
| Overhaul | 9 |
| Other/Misc | 7 |

## What the mods touch (by archive contents, inspected mods only)

| Kind | Mods |
|---|---|
| actor-pack | 41 |
| external-tool | 28 |
| exefs-ips | 27 |
| rsdb/size-table | 25 |
| byml | 22 |
| model-tex | 21 |
| exefs-subsdk/main | 20 |
| text-archives | 17 |
| exefs-pchtxt | 13 |
| bgyml-params | 12 |
| event-flow | 11 |
| audio | 9 |
| gamedata-list | 8 |
| pouch-table | 7 |
| ainb-logic | 6 |
| save-file | 2 |

## HIGH mods

| Mod | Category | Handle | Build ids | What it gives us |
|---|---|---|---|---|
| [737882 Fast Travel](https://gamebanana.com/mods/737882) | Miscellaneous | HanSoloBlaster | see note | Fast-travel ExeFS patch for 1.1.1 using a very large pchtxt (shift 0x100) touching many functions. |
| [740007 Save Profiles (Profile 1 to 9 in the Options menu)](https://gamebanana.com/mods/740007) | Miscellaneous | juvxncio | E0F3CCFA (1.1.1) | Save-profile switcher module (GPL-3.0) that redirects save files via an ExeFS module and IPS. |
| [742970 Wind Gear – Feather Tunic and Pegasus Boots](https://gamebanana.com/mods/742970) | Gameplay | saityro | see note | Wearable boots/tunic mod generator that adds pouch/GameData entries and references player-status keys. |
| [743269 Hyrule Survivors [DLC] The Village and the Temple](https://gamebanana.com/mods/743269) | Overhaul | Hyraald | see note | Large story/world mod; its build scripts append new records to the GameData list and use hashed key names and boolean-expression terms. |
| [743877 Infinite Magic + Full Magic Radiance](https://gamebanana.com/mods/743877) | Gameplay | PixelSage | E0F3CCFA (1.1.1) | ExeFS framework mod (IPS + module); its source notes document 1.1.1 function offsets, GameData getter/setter use, hook sites and event-request path. |
| [744570 Goggles of Truth Randomizer](https://gamebanana.com/mods/744570) | Gameplay | AbysswalkerWolf | see note | Item randomizer for the remake with its own docs, discord and repo; writes logic and GameData-related changes. |
| [747391 CHEAT GUI - by a_cow_says](https://gamebanana.com/mods/747391) | UI | a_cow_says | E0F3CCFA (1.1.1), 33FA6C2C (1.0.0) | Standalone cheat GUI; its config documents live-memory save-table layout, record hashes and verified player-object signatures for build 1.1.1. |
| [751542 NPC Spawner / Custom NPCs](https://gamebanana.com/mods/751542) | Data and Parameters | merydiano | see note | NPC spawner changing actor parameter, AI-logic and event-flow files. |

## MEDIUM mods (data or code edits)

Listed by id; open the public page for details. 'IPS' mods ship an exefs patch named by the 1.1.1 build id.

| Id | Name | Touches | Builds |
|---|---|---|---|
| [737306](https://gamebanana.com/mods/737306) | Mirror Mode | exefs-subsdk/main | - |
| [737495](https://gamebanana.com/mods/737495) | Ultrawide + HUD fix | exefs-pchtxt | E0F3CCFA (1.1.1) |
| [737610](https://gamebanana.com/mods/737610) | Bunny Hood Speed Boost | actor-pack, exefs-ips, rsdb/size-table | E0F3CCFA (1.1.1) |
| [737662](https://gamebanana.com/mods/737662) | Ultrawide & 16:10 Mod | exefs-ips | E0F3CCFA (1.1.1) |
| [737663](https://gamebanana.com/mods/737663) | PlayStation & Xbox Button Icons (UI & HUD) | exefs-ips, model-tex | - |
| [737829](https://gamebanana.com/mods/737829) | Always-On Rupee Counter | exefs-ips, exefs-subsdk/main, external-tool | E0F3CCFA (1.1.1) |
| [737834](https://gamebanana.com/mods/737834) | Edge-to-Edge Ultrawide HUD | exefs-ips, exefs-subsdk/main | E0F3CCFA (1.1.1) |
| [737865](https://gamebanana.com/mods/737865) | Classic Item Slots & Tweaks | bgyml-params, exefs-ips, exefs-subsdk/main, model-tex, text-archives | E0F3CCFA (1.1.1) |
| [738009](https://gamebanana.com/mods/738009) | Be Quiet! | actor-pack, event-flow, external-tool | - |
| [738023](https://gamebanana.com/mods/738023) | Shut Up, Navi! | actor-pack, audio, bgyml-params, event-flow, external-tool | - |
| [738051](https://gamebanana.com/mods/738051) | HUD of Time | exefs-ips, exefs-subsdk/main, external-tool | E0F3CCFA (1.1.1) |
| [738610](https://gamebanana.com/mods/738610) | Camera Distance (FOV) | actor-pack | - |
| [738810](https://gamebanana.com/mods/738810) | Freecam | actor-pack, exefs-subsdk/main, rsdb/size-table, text-archives | - |
| [738822](https://gamebanana.com/mods/738822) | 100% Save Game File | save-file | - |
| [738835](https://gamebanana.com/mods/738835) | Ukrainian localization | rsdb/size-table, text-archives | - |
| [738935](https://gamebanana.com/mods/738935) | Faster Sprint | exefs-pchtxt | - |
| [739034](https://gamebanana.com/mods/739034) | Auto Jump | exefs-pchtxt | - |
| [739234](https://gamebanana.com/mods/739234) | Movement Speed Increase | exefs-pchtxt, external-tool | - |
| [740265](https://gamebanana.com/mods/740265) | Türkçe Yama / Turkish patch | bgyml-params, model-tex, rsdb/size-table, text-archives | - |
| [740296](https://gamebanana.com/mods/740296) | OoT Infinite Health | actor-pack | - |
| [740650](https://gamebanana.com/mods/740650) | Ragdoll Button | exefs-subsdk/main, external-tool | - |
| [740689](https://gamebanana.com/mods/740689) | Immersive Camera | exefs-subsdk/main, external-tool | - |
| [740777](https://gamebanana.com/mods/740777) | Ocarina Autoplayer | exefs-ips, external-tool, text-archives | E0F3CCFA (1.1.1) |
| [740938](https://gamebanana.com/mods/740938) | Hyrule Armory | exefs-ips, exefs-subsdk/main, external-tool, model-tex | E0F3CCFA (1.1.1) |
| [741501](https://gamebanana.com/mods/741501) | Sprint Lock | exefs-pchtxt, external-tool | - |
| [741596](https://gamebanana.com/mods/741596) | Harder Combat Mod | actor-pack, byml, rsdb/size-table | - |
| [741611](https://gamebanana.com/mods/741611) | 100% Save File completed Gauntlet | save-file | - |
| [741615](https://gamebanana.com/mods/741615) | Child Link Uses Hylian Shield | actor-pack, byml, pouch-table, rsdb/size-table | - |
| [741862](https://gamebanana.com/mods/741862) | No Melee Auto-aim | exefs-ips | E0F3CCFA (1.1.1) |
| [742028](https://gamebanana.com/mods/742028) | OOT Čeština | model-tex, rsdb/size-table, text-archives | - |
| [742264](https://gamebanana.com/mods/742264) | Hard Mode: Biggoron's Forge Quest | actor-pack, ainb-logic, bgyml-params, byml, event-flow, gamedata-list, model-tex, pouch-table, rsdb/size-table, text-archives | - |
| [742285](https://gamebanana.com/mods/742285) | Paraglider | actor-pack, byml, exefs-pchtxt, gamedata-list, model-tex, pouch-table, rsdb/size-table, text-archives | - |
| [742296](https://gamebanana.com/mods/742296) | Ocarina of Time  - Time Freeze | exefs-ips, exefs-subsdk/main | E0F3CCFA (1.1.1) |
| [742310](https://gamebanana.com/mods/742310) | L3 Sprint Toggle | exefs-pchtxt | - |
| [742366](https://gamebanana.com/mods/742366) | Easy Fishing - Customizable Fishing Difficulty | exefs-ips, external-tool | E0F3CCFA (1.1.1) |
| [742514](https://gamebanana.com/mods/742514) | Easy Fishing | actor-pack | - |
| [742561](https://gamebanana.com/mods/742561) | Fog Remover (for Emulator) | actor-pack | - |
| [742810](https://gamebanana.com/mods/742810) | Farores Wind Anywhere | event-flow | - |
| [743105](https://gamebanana.com/mods/743105) | Classic Projectile Targeting | exefs-ips | E0F3CCFA (1.1.1), B0110087 (1.1.1 subsdk0 module) |
| [743141](https://gamebanana.com/mods/743141) | BigPoe Hint Remover | actor-pack | - |
| [743296](https://gamebanana.com/mods/743296) | Zelda+ (Male+Female) | actor-pack, byml, external-tool, gamedata-list, text-archives | - |
| [743396](https://gamebanana.com/mods/743396) | Young Link Mirror Shield | actor-pack | - |
| [743400](https://gamebanana.com/mods/743400) | Young Link Hylian Shield | actor-pack | - |
| [743402](https://gamebanana.com/mods/743402) | Young Link Use All Items | actor-pack, bgyml-params, byml, pouch-table, rsdb/size-table | - |
| [743405](https://gamebanana.com/mods/743405) | Biggoron One-Handed | actor-pack | - |
| [743459](https://gamebanana.com/mods/743459) | Higher difficulty enemies/bosses | actor-pack | - |
| [743650](https://gamebanana.com/mods/743650) | HS & LS: Double Reach and Any Surface | actor-pack, exefs-ips, external-tool | E0F3CCFA (1.1.1) |
| [743801](https://gamebanana.com/mods/743801) | Charged Spin N64 Restoration. | audio, byml, rsdb/size-table | - |
| [744088](https://gamebanana.com/mods/744088) | Hyrule Masquerade | exefs-ips, exefs-subsdk/main, external-tool | E0F3CCFA (1.1.1) |
| [744530](https://gamebanana.com/mods/744530) | 9,999 Giant's Wallet | exefs-ips, external-tool | E0F3CCFA (1.1.1), 8E213F22 (1.1.1 rtld module) |
| [744541](https://gamebanana.com/mods/744541) | Hyrule After Dark | actor-pack, ainb-logic, byml, event-flow, rsdb/size-table | - |
| [744578](https://gamebanana.com/mods/744578) | Song of Time Age Swap | bgyml-params, byml, event-flow, exefs-ips, external-tool, rsdb/size-table | E0F3CCFA (1.1.1), 8E213F22 (1.1.1 rtld module) |
| [744587](https://gamebanana.com/mods/744587) | Lens of Truth – No Magic Drain | actor-pack | - |
| [744796](https://gamebanana.com/mods/744796) | No More Wallmaster Disco Lights | actor-pack, byml, model-tex | - |
| [744858](https://gamebanana.com/mods/744858) | No Hand Holding - Enemies | actor-pack, audio, byml, model-tex | - |
| [745121](https://gamebanana.com/mods/745121) | Master Mode | actor-pack, exefs-ips, exefs-subsdk/main | E0F3CCFA (1.1.1) |
| [745363](https://gamebanana.com/mods/745363) | Custom Enemy HP Increase, 2x/3x | actor-pack, external-tool | - |
| [745416](https://gamebanana.com/mods/745416) | Improved Heals | actor-pack | - |
| [745622](https://gamebanana.com/mods/745622) | Hyrule Weather System | actor-pack, ainb-logic, bgyml-params, byml, event-flow, gamedata-list, rsdb/size-table | - |
| [745747](https://gamebanana.com/mods/745747) | Permanent Nayrus Love (10 min) | actor-pack | - |
| [745992](https://gamebanana.com/mods/745992) | Stalchild Curfew | actor-pack, bgyml-params | - |
| [746031](https://gamebanana.com/mods/746031) | Moon Mask of Truth (With Powers) | actor-pack, audio, byml, gamedata-list, model-tex, rsdb/size-table, text-archives | - |
| [746032](https://gamebanana.com/mods/746032) | Better Water Temple | byml, gamedata-list | - |
| [746156](https://gamebanana.com/mods/746156) | Manual Guarding & Sword Parrying | ainb-logic, audio, bgyml-params, exefs-pchtxt, model-tex, rsdb/size-table, text-archives | - |
| [746157](https://gamebanana.com/mods/746157) | Custom Enemy Damage Increase, 2x/3x | actor-pack, external-tool | - |
| [746427](https://gamebanana.com/mods/746427) | Business Scrubs - Magic Beans | event-flow, text-archives | - |
| [746506](https://gamebanana.com/mods/746506) | Adult Crawl (+Mini-Dungeon Unlock) | actor-pack, ainb-logic, byml, model-tex, rsdb/size-table | - |
| [747041](https://gamebanana.com/mods/747041) | Remove flashy sword effect and others | actor-pack, byml | - |
| [747979](https://gamebanana.com/mods/747979) | OcarinaPlayer | exefs-subsdk/main | - |
| [748962](https://gamebanana.com/mods/748962) | Hound of Time - Link's Loyal Companion | actor-pack, audio, model-tex, rsdb/size-table | - |
| [749299](https://gamebanana.com/mods/749299) | Unequip Swords and Shields | exefs-ips, external-tool | E0F3CCFA (1.1.1) |
| [749503](https://gamebanana.com/mods/749503) | (TwP) Wolf Link - Companion | actor-pack, audio, model-tex, rsdb/size-table | - |
| [750568](https://gamebanana.com/mods/750568) | Press L to Levitate | exefs-subsdk/main | - |
| [751177](https://gamebanana.com/mods/751177) | Shadow Step (Shade Evade) | actor-pack, byml, rsdb/size-table | - |
| [751190](https://gamebanana.com/mods/751190) | 1998 - Total Item Overhaul | model-tex, pouch-table | - |
| [752080](https://gamebanana.com/mods/752080) | Longer day/night cycle | exefs-ips | E0F3CCFA (1.1.1) |
| [752691](https://gamebanana.com/mods/752691) | Free Dive | actor-pack, byml, exefs-pchtxt | - |
| [752827](https://gamebanana.com/mods/752827) | Item Wheel & C-button Items | exefs-ips, exefs-subsdk/main, model-tex, rsdb/size-table | E0F3CCFA (1.1.1) |
| [752905](https://gamebanana.com/mods/752905) | Sages' Blessing - Medallion Powers for Link | actor-pack, byml, event-flow, gamedata-list, rsdb/size-table, text-archives | - |
| [753116](https://gamebanana.com/mods/753116) | Weather and Time | exefs-ips, exefs-subsdk/main | E0F3CCFA (1.1.1) |
| [755772](https://gamebanana.com/mods/755772) | Young Epona Saddle and Riding v1.1.0 | actor-pack, bgyml-params, model-tex, rsdb/size-table | - |
| [755930](https://gamebanana.com/mods/755930) | Dark Future | actor-pack, bgyml-params, byml, model-tex, pouch-table, rsdb/size-table | - |
| [756154](https://gamebanana.com/mods/756154) | jeremysolo’s Castle Town/Kakariko Bank | byml, event-flow, exefs-ips, exefs-subsdk/main, gamedata-list, rsdb/size-table, text-archives | E0F3CCFA (1.1.1) |
| [756222](https://gamebanana.com/mods/756222) | No Hit Flash (No Flash on Sword Hits) | byml | - |
| [757324](https://gamebanana.com/mods/757324) | Underwater Sword | exefs-ips | E0F3CCFA (1.1.1) |
| [757382](https://gamebanana.com/mods/757382) | Stamina Mod | exefs-pchtxt | - |
| [757951](https://gamebanana.com/mods/757951) | Legacy Glitches 1.0 (HSS, ISG, HSL) | exefs-pchtxt | - |
| [758150](https://gamebanana.com/mods/758150) | N64 Dive | exefs-pchtxt, external-tool | - |

## Build ids seen

- E0F3CCFA... (1.1.1): the target of almost every exefs patch.
- 33FA6C2C... (1.0.0): shipped alongside E0F3CCFA by the cheat GUI (747391).
- 8E213F22 and B0110087 are not game builds: they are the build ids of the 1.1.1 `rtld` and `subsdk0` modules (matched against an install's exefs), used as IPS file names by a few mods (744530, 744578, 743105).
- IPS offsets in these mods are NSO file offsets, i.e. `main` offset + 0x100; pchtxt files use `@flag offset_shift 0x100`.

## Name leads (hash match)

Murmur3 x86_32 seed 0 over the name reproduces the hash and the GameDataList type agrees; our table has no name. Source: the story mod 743269 (and 743877 for one). Caveat: a 32-bit hash plus a type match is strong but not proof the in-game name is identical; treat as confirmed-by-reproduction.

| Hash | Name | Type |
|---|---|---|
| 0x0187aaa2 | `PlayerStatus.IsActiveGlassTruth` | Bool |
| 0x0b570ab2 | `Sequence_ReservedNextStartPosName` | String64 |
| 0x1662143e | `Sequence_ReservedNextCancelSleepRot` | Vector3 |
| 0x2fd0bc6c | `IsGameOverTrig` | Bool |
| 0x52046b85 | `Sequence_ReservedNextPosition` | Vector3 |
| 0x706d2e88 | `ShadowTemple_RoomB3FB4FJ_Departure` | Bool |
| 0xa14867ac | `Sequence_IsAlternative_KakarikoAdult` | BoolExp |
| 0xa242ccc2 | `Sequence_ReservedBootEventName` | String64 |
| 0xc7efcd7a | `Goto_HyruleCastle_IsAfter_Step03_02_Exp` | BoolExp |
| 0xee27bf71 | `Sequence_ReservedNextBanc` | String64 |
| 0xef2b60c2 | `Sequence_IsLoadingBanc` | Bool |
| 0xf5deef0a | `System_IsSaveLoading` | Bool |
| 0xf96989b6 | `Sequence_IsEventBancChangePause` | Bool |

Further matches from the same mods (e.g. PlayerStatus.EquipArmor, IsGameClear, MiniGame_Timer*) hit hashes whose names were already recorded in this repo.

## Offsets and structures reported by mods (build 1.1.1, `main` offsets)

| What | main offset | Confidence | Evidence |
|---|---|---|---|
| GameDataMgr holder slot | 0x4C7E180 | likely | Used as save-table base by mods 747391 and 743877. |
| Record table layout from cheat GUI config: array ptr +0x18, table ptr +0x20, capacity +0x2C, stride 24, value +0x16; second table array +0x258, table +0x260, capacity +0x26C, stride 56, value +0x1C | 0x4C7E180 | likely | Mod 747391 config. |
| Second save-data object: array +0xD8, table +0xE0, capacity +0xEC, stride 40, value +0x1C | 0x4E842A8 | likely | Mod 747391 config top-level save_data. |
| Player health record vtable; current hp at record+0, max hp at +16, quarter hearts | 0x4B63438 | likely | Mod 747391 reports a live watchpoint session. |
| Player global pointer (Link actor at obj+0x480) | 0x4E371D0 | guess | Mod 747391 moon-jump resolver. |
| Physics world pointer chain base (pose pages 42 x 0xC0, rigid-body chunks 64 x 0x80) | 0x4C7DF00 | guess | Mod 747391 moon-jump resolver. |
| GameData bool getter (mgr, out, hash) | 0x20D9C0 | likely | Mod 743877 research notes. |
| Pouch count by name / capacity of current pouch / add | 0x5963E0 / 0x595CF0 / 0x110D570 | likely | Mod 743877 research notes. |
| Event request / make-event-arg | 0xD7A820 / 0xD79F10 | likely | Mod 743877 notes: warp builds an event named Dm_SY_BancChangeGo with args NextBanc, NextStartPos, BootEventName, IsCheckAir. |
| Pouch manager slot | 0x4E78E28 | likely | Mod 743877 notes. |
| IPS offsets are NSO offsets + 0x100; pchtxt uses offset_shift 0x100 | n/a | confirmed | Mods 743877 and 737882. |

The cheat GUI (747391) also lists record hashes for 91 cheats; all 216 distinct hashes exist in our GameDataList table, 15 of them unnamed there (small-key counts for six dungeons, Stone of Agony, wallet and preset values). These are already in this repo's key files.

## Other findings

- Mod 743269 appends quest records to the stock big-endian GameData list and builds boolean expressions as term lists of (operator, hash) tuples; it reuses the MIT utilities from Kabosune/oot-remake-modding for byml, zstd dictionaries and sarc.
- Mod 745121 and similar ship a custom module in subsdk slots; only one mod folder may supply a given subsdk slot at a time.
- Mod 738810 ships a modified `main` plus a subsdk: build id of that main is not recorded here.

## Cross-references (tools, repos linked by the mods)

| Name | Licence | Why |
|---|---|---|
| KeroJester/HookshotMods | GPL-3.0 (per mod 743877 notes) | Teleport destination table and NX2 patches. |
| Kabosune/oot-remake-modding | MIT | byml/zs/sarc utilities reused by mod 743269. |
| AbyssDragonModding/Goggles-of-Truth, ootrando/ootrr, Mozencaz/OotrR | see repos | Randomizer logic and placement. |
| shadowninja108/exlaunch | see repo | Switch module injection framework linked by mods. |
| pixel-sage-mods (hyrule-magic, armory, masquerade, hud-of-time, always-on-rupee-counter) | see repos | Source for IPS/module mods. |
| sonofsilvanus/OoTNS2-Classic-Item-Slots; afiaka87/oots2-release; ClaudioSchmidt/oot-immersive-camera; pophip8/easy-fishing-oot-switch2; hiKareeem/Clawshot | see repos | Source for IPS/module, camera, fishing and tool mods. |

Licences on GameBanana pages: CC BY-NC-ND 4.0 (224), License & Permissions All Rights Reserve (17), MIT License Copyright (c) 2026 HanSoloBl (4), Hyrule HUD Suite — Open Source License C (4), You are welcome to use my mod alongside  (3), GPL-2.0 (GNU General Public License v2), (2). Most listings are CC BY-NC-ND 4.0, so mod files are not redistributed here.

## Not covered

- 175 mods in Textures/Models/Audio were not downloaded; classified LOW from category only.
- Four large tool mods (>30 MB) were not fully inspected except 747391 and 738810.
- Mods were not run; no executables were opened.

**Versions read:** the projects in the last table are named because mods link to them; nothing on this page is taken from them. What other pages took comes from [Kabosune/oot-remake-modding](https://github.com/Kabosune/oot-remake-modding/tree/df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498) at `df9c4268`, [hiKareeem/Clawshot](https://github.com/hiKareeem/Clawshot/tree/fd03e78b53b9551232503e2f7afe4f94764240a9) at `fd03e78b` and [ootrando/ootrr](https://github.com/ootrando/ootrr/tree/ac51690817cffe63d3fb201b8ed88cdb935753e0) at `ac516908`.
