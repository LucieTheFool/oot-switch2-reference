# OOTRR and Clawshot: locations, save flags and logic

[Machine-readable cross-reference](../data/randomizer-crossref.json) · reference baseline [`f7a1829e006b5912bef36c38b9300cf0c4811d75`](https://github.com/LucieTheFool/oot-switch2-reference/commit/f7a1829e006b5912bef36c38b9300cf0c4811d75) · Switch 2 remake, reference build 1.1.1. No game run or new save diff was performed. A joined record is **likely** at most; contested bindings are **guess**. An original reference key retains its own confidence separately.

## Sources and method

| Project | Pinned revision | Inputs |
|---|---|---|
| [REALAZK/ootrr][ootrr] | [`1e9248f5dd603374b5c87fa4083cedf6d0e87263`][ootrr], 2026-12-16; [GPL-3.0-or-later][oot-license] | [Actor and event locations][oot-data], `items.json`, `flags.json`, `event_chests.json`, `skulltulas.json` and `skull_names.json`, shop and entrance bindings, pots/rocks/grass and loose-rupee catalogs, scan lists, and [per-area logic][oot-world]. |
| [hiKareeem/Clawshot][claw] | [`fd03e78b53b9551232503e2f7afe4f94764240a9`][claw], 2026-12-15; [MIT][claw-license] | [Location census][claw-locations], [shop/entrance/tracker bindings][claw-data], [world and remake rules][claw-world], [native gift-flag audit][claw-gifts], and published chest save comparisons. |

- `source` + `catalog` + `id` identifies a row. Clawshot IDs stay literal. OOTRR actor/flow rows without a single ID use their source location name; `placementIds` and `grantIds` keep the underlying actor and event identifiers separate. Each variant keeps its own flag link. Decimal u64 IDs are strings to avoid JSON/JavaScript rounding. Shop IDs are shelf identities, not raw save keys. Entrance rows are connections or entrance actors, not collectibles.
- `flags` distinguishes named `opened` Bools, raw `pickup` IDs, `check` reward flags, `candidate_check` leads, `sale_counter` and `arrival_init` fields, and `placement_metadata`. `ourKeys` lists matching hashes with their reference files, or the literal `no key in our list`. `saveFile` is the save container when known. An external flag can exist without a match; a row with `flags: []` exposes no suitable binding from the inputs. `itemOwnershipKey` is separate: getting an item from one source is not proof you cleared every location that can give it.
- A placement match uses numerical equality for the applicable actor family. A named u32 match uses Murmur3 x86_32 (seed 0), the published name, and compatible reference type. Checklist links use exact keys or separately identified vanilla rewards; an indexed array is not joined by its hash alone. Logic links point to a source file and check name, not a republished rule or a promise that it works in a vanilla run.
- The export contains only our joins and factual identifiers. It does not include upstream source files, code, rules, event narratives, positions, assets or save contents. OOTRR's 581 unmatched upstream labels and 262 unmatched remake entries are not treated as matches. The 13 broken age fields and six unclassified entrance actors are listed separately from the 167 mapped entrance actors.

To regenerate from local clones containing the two commits (Python 3.11+): `python tools/randomizer_crossref.py <clone-root> --output <output-file>`. The script reads Git blobs at the cited commits. Set `GIT_EXECUTABLE` to a native `git` executable if the default cannot be launched from Python. Neither randomizer is run.

## Coverage

**2,324 source rows**: 1,578 from OOTRR and 746 from Clawshot, including all 392 and 742 rows of their primary location catalogs. Of these, 334 rows have a key in the reference key lists; 285 have a check, pickup or open-state key (the remaining matches include initialization fields and gift-flag candidates). The join touches **146 of 339** distinct checklist IDs and **145 of 313** distinct reference logic IDs. These are links, not a count of newly discovered checks.

| Category | OOTRR rows / rows with our key | Clawshot rows / rows with our key | Identical placement IDs across sources |
|---|---:|---:|---:|
| Chests, including Treasure Chest Game boxes | 196 / 7 | 196 / 7 | 193 |
| Gold Skulltulas | 100 / 92 | 100 / 100 | 100 |
| Heart Pieces (reward, including chest and event variants) | 38 / 37 | 38 / 38 | 23 |
| Shop shelves | 64 / 0 | 128 / 0 | — |
| Pots and flying pots (not crates or beehives) | 472 / 0 | 0 / 0 | — |
| Rocks (not grass) | 134 / 0 | 0 / 0 | — |
| Entrances | 167 / 20 | 4 / 0 | 12 |

Rows are not unique game checks: categories overlap, OOTRR groups some age copies, Clawshot gives many shelf variants individual IDs, and the four Clawshot dungeon mouths each bind three entrance actors. OOTRR's 472 pot rows reduce to 465 distinct labels and include 512 distinct placement IDs. Clawshot's census has no pot/rock rows; its logic still mentions pots. Crates, beehives and grass remain in the JSON under their original kinds. The base pot scan has 315 labels (31 not bound in the catalog); the remake pot and rock catalogs also preserve retired rows. Those scan diagnostics are not additional resolved checks.

All 100 Skulltula placements from Clawshot have a reference key. OOTRR names five disputed assignments and supplies three additional provisional labels here, so the audit keeps eight OOTRR rows unresolved even where the numeric ID is shared. Clawshot's [shuffle tracker][claw-tracker] also distinguishes kill and reward-pickup records: a single placement ID or the aggregate token counter is not a substitute for both in a shuffled seed. OOTRR links all 36 existing Heart Piece IDs using its actor, event and named flags; Clawshot's census links 35, with Goron City's spinning-pot Heart Piece present in [its world logic][claw-goron] but not bound in the primary census. Neither source demonstrates a 37th vanilla Heart Piece.

### Spot checks

| Location / identity | Published flag evidence | Our key |
|---|---|---|
| Gerudo Valley ledge chest · `15856256242099990922` | `IsTreasureBoxOpen.15856256242099990922`, Bool in `progress.sav` | `0x7001F17C` · [room/door/puzzle keys](../data/keys/room-door-puzzle.json); our earlier save diff saw that hash flip when the chest opened |
| Kokiri Sword chest · `16757992849254467386` | `IsTreasureBoxOpen.16757992849254467386` → `0x15C74DE1` | no key in our list |
| Water Temple Skulltula by the Boss Key chest · `186694424287048567` | Placement flag `0x02974596F92CF377` | Same hash · [64-bit keys](../data/keys64.json), `gold_skulltulas.071` |
| Market Treasure Chest Game first-clear reward · `16881481538337649070` | Named open Bool `0x6E1B94A8` and separate minigame clear | `0xB599AEED` (`MiniGame_ChoiceTreasure_IsClear`) · [minigame keys](../data/keys/minigame.json); this is a reward key, not a per-box flag |
| Kokiri Shop top left shelf · `shop:Npc_Kokiri_001_Shop_Child.0` | `Shop_SoldNum.Npc_Kokiri_001_Shop_Child.0` → `0x151A0FA7`, plus adult and short-stock variants | no key in our list |

## Chest-opened flags

**Likely:** ordinary treasure boxes save their open state as `IsTreasureBoxOpen.<decimal placement ID>`, a **named 32-bit Bool** in `progress.sav`, not the raw u64 ID in the `Bool64bitKey` list. OOTRR's [flag schema][oot-flags] names the Struct (`0xCE0C4DFE`) and **206** member Bools (default false, reset type `24`, save index `0`). Murmur3 of the decimal ID reproduces the member hash; Murmur3 of the full dotted name reproduces the Bool hash. The export verifies both joins for all 206. Only **five** of those hashes already appear in our category key lists, all overworld Heart Piece chests. The other 201 remain external leads, not catalog additions.

The [room census](rooms.md#placed-objects-and-save-flags) measured a different thing: **3 of 138** room-tagged placements were present under their **raw u64 ID** in one finished save. The named join covers **132 of 138**. The six unmatched are one Spirit Temple, one Gerudo Training Ground and four Ganon's Castle placements, including the three raw hits. Raw presence does not establish that those three are open; absence does not establish a box is closed. All six IDs are listed in `chestAudit.roomPlacements`.

[Clawshot's correction][claw-chest-correction] reports reading the named Bool as true for an opened Kakariko chest while its raw entry was false. Its [Forest Temple test][claw-forest-chest] gives a before/after control: `IsTreasureBoxOpen.1171460703078800858` (`0x8B9A3D0F`) changed to true, while the raw read stayed false. That was a Clawshot test, not an unmodified-game test by the maintainer. The Gerudo Valley `0x7001F17C` save diff above is our own prior evidence for one location.

**Special events are not equivalent to the native open Bool.** The [OOTRR event audit][oot-events] covers **54 chest placements in 36 events**: 34 labeled safe to strip (one of those untested), eight to keep their event and 12 to leave vanilla. Of the 36 events, 10 list writes and eight list reads (six do both); 24 list neither. Event reads/writes appear separately in `chestAudit.events`:

- The Treasure Chest Game writes `MiniGame_ChoiceTreasure_IsClear` on the clear path, alongside its other game state. Do not use that key for each choice box or for the repeat reward.
- Dampé's goal event uses `Minigame_DampeRace_TreasureBoxState` (`0xA3C2E41D`) for goal-result variants. The checklist's `UnderTheGrave_DampeRace_HeartGeted` (`0x5A66513C`) is a separate reward flag. Clawshot and OOTRR's chest-event audit agree on the goal chest ID `5534919361313859554`; OOTRR's primary location list uses `7277816997830770001` for the named Heart Piece check. The latter placement stays unresolved; the goal chest and reward flag are cross-referenced separately.
- Jabu-Jabu rooms 9 and 12 have distinct Ruto/demo flags; keeping an event can preserve behavior beyond granting the item. The Ice Cavern Iron Boots chest's event also handles the Serenade sequence. Neither set of story flags is a universal chest-open test.

## Logic cross-reference

The audit indexes OOTRR's **35** per-area world files and **1,448** distinct location-rule names; inline catalog rules (such as rocks) are linked separately. It indexes Clawshot's **35** base world files and **1,410** base names, plus **483** location override entries in **86** files (including the top-level remake file); there are **1,568** distinct names across base and override entries. These are indexes, not an evaluation under a particular settings profile. Clawshot's [`port.toml`][claw-port] pins N64 OoT Randomizer revision `526b4c8d81b7c4023ef4573ffbaf39344e270d5b`; remake overrides, age and time, tricks, settings and repeatability still need to be considered. The reference remains a vanilla, tricks-off model.

| Lead | Comparison and what to test | Confidence |
|---|---|---|
| Jabu-Jabu Boomerang chest | Our `items#6` has no local predicate. Clawshot reports killing the four Stingers makes the room-9 chest appear; its separate room-12 Compass chest did not need Ruto in its played seed. Verify both independently in vanilla. [Clawshot logic notes][claw-jabu] | likely |
| Death Mountain Trail roof Heart Piece and Desert Colossus wall Skulltula | The adult planted-bean route and the Skulltula's night/long-range retrieval agree with the intent of `heart_pieces#23` and `gold_skulltulas#87`. Clawshot rejects the ordinary Hookshot range at Colossus; keep our additional child gate until checked. [Remake overrides][claw-world] | likely |
| Held supplies vs reachable supplies | Clawshot's tracker distinguishes held sticks, nuts, beans and spendable rupees from a reachable shop/drop. Treat reachability as *can restock*, not *can do now*; do not map an acquired-once flag to current stock. [Tracker bindings][claw-data] · [tracker behavior][claw-tracker] | likely |
| Persistent bean history | Ten of the 11 region bindings match the checklist (two Crater regions share one Bool). Clawshot's Kokiri binding is `0xE7BB7F2F`; our watched Kokiri planting uses `0xB55ACADD`. Test both cells on one save across planting and reload before changing either interpretation. [Clawshot tracker bindings][claw-data] · [reference checklist](../data/checklist.json) | guess for the discrepant mapping |
| Silver-rupee puzzle clears | 13 of 16 Clawshot named bindings match room flags already in `data/areas.json`. Three do not have that match: GTG lava, Shadow scythe shortcut and Shadow invisible spikes. Room clear flags are not individual silver-rupee pickup flags. [Clawshot tracker bindings][claw-data] · [room flags](../data/areas.json) | likely for the overlap; test persistence and semantics |
| Zora's River frogs | Join by grant event, not label: OOTRR's flow row called `ZR Frogs Ocarina Game` points to `Event384` (the Song of Storms reward); Clawshot calls that `ZR Frogs in the Rain`. `Event161`/`Event75` are the other Heart Piece in both catalogs. The export links access rules by reward rather than transferring the misleading label. [OOTRR flow locations][oot-data] · [Clawshot gift overrides][claw-frogs] | likely |

[ootrr]: https://github.com/REALAZK/ootrr/tree/1e9248f5dd603374b5c87fa4083cedf6d0e87263
[oot-license]: https://github.com/REALAZK/ootrr/blob/1e9248f5dd603374b5c87fa4083cedf6d0e87263/NOTICE
[oot-data]: https://github.com/REALAZK/ootrr/tree/1e9248f5dd603374b5c87fa4083cedf6d0e87263/data
[oot-flags]: https://github.com/REALAZK/ootrr/blob/1e9248f5dd603374b5c87fa4083cedf6d0e87263/data/flags.json
[oot-events]: https://github.com/REALAZK/ootrr/blob/1e9248f5dd603374b5c87fa4083cedf6d0e87263/data/event_chests.json
[oot-world]: https://github.com/REALAZK/ootrr/tree/1e9248f5dd603374b5c87fa4083cedf6d0e87263/data/logic/World
[claw]: https://github.com/hiKareeem/Clawshot/tree/fd03e78b53b9551232503e2f7afe4f94764240a9
[claw-license]: https://github.com/hiKareeem/Clawshot/blob/fd03e78b53b9551232503e2f7afe4f94764240a9/LICENSE
[claw-data]: https://github.com/hiKareeem/Clawshot/tree/fd03e78b53b9551232503e2f7afe4f94764240a9/src/clawshot/data
[claw-locations]: https://github.com/hiKareeem/Clawshot/blob/fd03e78b53b9551232503e2f7afe4f94764240a9/src/clawshot/data/locations.toml
[claw-world]: https://github.com/hiKareeem/Clawshot/tree/fd03e78b53b9551232503e2f7afe4f94764240a9/src/clawshot/data/world
[claw-port]: https://github.com/hiKareeem/Clawshot/blob/fd03e78b53b9551232503e2f7afe4f94764240a9/src/clawshot/data/world/port.toml
[claw-goron]: https://github.com/hiKareeem/Clawshot/blob/fd03e78b53b9551232503e2f7afe4f94764240a9/src/clawshot/data/world/goron_city.toml#L168
[claw-gifts]: https://github.com/hiKareeem/Clawshot/blob/fd03e78b53b9551232503e2f7afe4f94764240a9/src/clawshot/patch/gift_rules.toml
[claw-frogs]: https://github.com/hiKareeem/Clawshot/blob/fd03e78b53b9551232503e2f7afe4f94764240a9/src/clawshot/data/world/remake/gifts.toml#L102-L108
[claw-tracker]: https://github.com/hiKareeem/Clawshot/blob/fd03e78b53b9551232503e2f7afe4f94764240a9/docs/tracker.md
[claw-chest-correction]: https://github.com/hiKareeem/Clawshot/blob/fd03e78b53b9551232503e2f7afe4f94764240a9/plans/rounds/r11-keys.md#priority-correction-chest-open-save-evidence
[claw-forest-chest]: https://github.com/hiKareeem/Clawshot/blob/fd03e78b53b9551232503e2f7afe4f94764240a9/plans/rounds/r13-dungeon-items.md#L249-L257
[claw-jabu]: https://github.com/hiKareeem/Clawshot/blob/fd03e78b53b9551232503e2f7afe4f94764240a9/docs/logic.md#L274-L279

## Tracker checklist gaps

1. **Prioritize ordinary chests.** Start with a controlled vanilla closed → opened → save → reload comparison of an overworld chest and an ordinary dungeon chest. Read both the named Bool and the u64 list; compare an unopened neighbor. Publish the validated cases here first. Treat the six unmatched room IDs, all minigame boxes and event-dependent rewards separately; leave them unknown until their own evidence is in.
2. **Do not increase the vanilla 100% count.** The extra data catalogs chests, shelves, containers, entrances and puzzle clears, not extra vanilla Heart Pieces or Skulltulas. For shuffle support, reconcile the eight uncertain OOTRR Skulltula labels and use collected-reward evidence, not enemy death or total token stock.
3. **Keep repeatable interactions separate.** The 96 candidate shelf-counter names describe purchases, not a permanent shelf-clear bit. Pot/rock placement metadata and entrance initialization similarly do not prove completion. Offer those as location or route information unless persistence and a useful completion definition are verified.
4. **Make reachability more precise before adding predicates.** Verify the room-9 Stinger and room-12 Compass cases, the disputed Kokiri bean key and the three unjoined silver-rupee bindings. Separate held supplies from restock routes, and validate first-clear rewards and repeat variants independently.
