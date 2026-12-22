# Editing saves and live memory: what is safe to write

Game version 1.1.1. Machine-readable: [../data/write-recipes.json](../data/write-recipes.json) (12 recipes with hashes, types and reset types per write).
Layouts: [save-format.md](save-format.md), [live-memory.md](live-memory.md). Key meanings: [keys/](keys/index.md), [items.md](items.md).
Every rule carries a confidence (**confirmed** / **likely** / **guess**) and a line of evidence. "Verified in game" means the write itself was tried in the running game and held. Everything comes from saves, live observation and the item tables; nothing was decompiled.

## 1. Which keys are safe

| Class | Rule | Examples | Confidence · evidence |
|---|---|---|---|
| Safe alone | Plain flag or counter; nothing else has to change. | song flags (`IsGet.Item_Melody_*`, no count key), stones and medallions, `HavePlayedGetEvent.*`, `PlayerStatus.CurrentRupee` (stay under the wallet capacity), enemy-defeated counters | confirmed for songs, stones, rupees (give-all test shown in menus); likely for enemy and medal counters (not tried) |
| Needs companions | The menus show the result only when other keys change too. | pouch items, bag tiers, heart pieces, Gold Skulltulas, trade items, amiibo masks, save warp | confirmed · recipes in section 2 |
| The game recomputes it | A write may land and then be replaced. | `PlayerStatus.Life` store record, the D-pad icon string `0xB72CD3FC`, last-acquired and quick-select strings (`0x72C4152B`, `0x6BEE602D`), `UI_Get*` counters, `CaptionData.*`, keys with reset bit 0 or 8 (280 and others, not 24), respawning 64-bit entries | confirmed for Life, the D-pad icon and the 64-bit entries; likely for the rest · Life snapped back live; the icon string returned after a save; 54 respawning flags cleared in one step at a load zone |
| Writable, not acted on | The record changes; the game does not react. | `PlayerStatus.EquipWeapon` / `EquipShield`, `Sequence_CurrentBanc`, possession flags of wearables and ability items, bag flags without `Capacity.*` | confirmed · tried live; none took effect (an empty equip string did not unequip even after a loading zone; the stage name did not load) |
| Do not hand-write | A partial write can leave a state the game never produces. | `Step_*` story enums and quest chains, adding or removing save records, unlisted 64-bit keys, Binary lists | likely · several keys gate each other; the file has no checksum, so nothing rejects a bad write |

## 2. Recipes (companions)

Order matters where noted. Counts are the held amount (`StockNum`); `IsGet` means ever obtained. Full step lists with hashes: the JSON.

### Amiibo mask swap — verified in game (triple)

For mask N (0 = Fairy Kid Mask, 1 = Young Zelda Mask), write these four, then read each back:

| # | Key | Type | Value |
|---|---|---|---|
| 1 | `IsGet.Armor_Child_Mask_AmiiboN` | Bool | true |
| 2 | `PouchData.Armor_Child_Mask_AmiiboN.StockNum` | Int | 1 |
| 3 | `HavePlayedGetEvent.Armor_Child_Mask_AmiiboN` | Bool | true |
| 4 | `PouchData.Armor_Child_Mask_Amiibo<other>.StockNum` | Int | 0 |

Hashes: mask 0 `0x06F13BB2` / `0xF5E647DA` / `0x826DB2F9`; mask 1 `0x09DF9D25` / `0x486C59A4` / `0x62B873A9`.

- Both masks appeared in game after steps 1-3. **confirmed**
- Step 4 (swap like a scan; keep the other mask's `IsGet` true): **likely**. In 5 of 6 slots of one save set the held mask has count 1 and the other has `IsGet` true, count 0 and its get-event true. One slot holds both at 1, so the game accepts and saves that state too.
- Clearing the other mask's `IsGet` is not needed and untested. **guess**
- Quirk: a second amiibo mask granted in the same session may not show until a save is reloaded (reload, or grant on a file without the other mask). Cause unknown. **confirmed** (seen once)

### Plain pouch item — verified in game

`IsGet.<row>` true, `PouchData.<row>.StockNum` 1, `HavePlayedGetEvent.<row>` true. No `UI_Get*` counter needs writing for the menu. **confirmed** · give-all test on 165 rows. The get-event is cosmetic: 101 of 1,300 pairs in 12 saves have `IsGet` true with the event false.

### Bags, quivers, wallets — verified in game (nut, stick, seed, wallet keys)

1. Write the unnamed `Capacity.*` Int (`0x418DB791` arrows, `0xE753508B` bombs, `0xAE8CC742` seeds, `0x735B00F7` nuts, `0x457616B0` sticks, `0xE0010A50` wallet) to the tier capacity (steps in [items.md](items.md)).
2. Set the tier row's three keys, and the lower tiers (a fully upgraded save has all three tiers owned with count 1; Small tiers have the event false). **likely**
3. Then set the contents count up to the new capacity (a real pickup refills it).

The tier flags alone changed nothing, even after save and reload. **confirmed** · Bomb and arrow capacity keys: **likely** (not individually tried).

### Ammo counts

`PouchData.Item_Bomb.StockNum` (and bombchus) at or under capacity, with the bag held first. Bombchus share the bomb bag. Fire, ice and light arrows are separate supplies. **confirmed** (bombs, bombchus), **likely** (arrows) · a real save holds 7 bombs, 30 bombchus, 48 arrows under 40 / 40 / 50.

### Hearts

- `Life` and `MaxLife` (quarter-hearts) live in 16-byte engine objects `{vtable, i32 value, murmur3(key)}`, `MaxLife` right after `Life`. The store records are per-frame copies. **confirmed** (Life) · the engine write healed Link and the HUD followed; store writes snapped back.
- Infinite health is a lock: re-write `Life = MaxLife` about four times a second. **confirmed** · held through 30 refills.
- `MaxLife` live write: **likely**. In a save file both are plain Ints (edit with the game closed, untested).
- Heart piece: `PouchData.Obj_Heart_Piece.StockNum` +1 (wraps 3 to 0), unnamed Int `0x0E34C167` +1 (lifetime total, never resets), `MaxLife` +4 on the completing piece, `Life` = `MaxLife`, plus the piece's per-object flag. **likely** · 12+ real pickups and 4 conversions logged; no grant tried.
- Relation: `MaxLife = 12 + 4 × (boss containers + floor(lifetime pieces / 4))`. One save: 36 pieces and 8 containers give 80 (20 hearts). **likely**

### Gold Skulltula token

Per-object 64-bit flag ([keys64.md](keys64.md)), `PouchData.Item_Token_Gold.StockNum` +1 (max 100), `DefeatedEnemyNum.Enemy_Skulltula_Gold` +1; `IsGet` and the get-event of `Item_Token_Gold` on the first token only. **likely** · 26 pickups with the same pattern. The two counters are equal in all 12 saves. **confirmed**

### Trade sequence

Set the new item's triple and clear the previous item's `StockNum` to 0 (its `IsGet` stays true). **confirmed** (state) / **likely** (write) · Weird Egg to Wake-up Cucco cleared the egg; in a late save every trade row has `IsGet` and event true, count 0, except the held one.

### Masks: owned is not worn

The triple only fills the menu. The worn state is separate: while worn, the count goes 1 to 0, `PlayerStatus.IsActiveHeadArmor` is true, and an unnamed String64 `0x59D9C7B3` holds the row name. **confirmed** (no auto-equip) / **likely** (worn keys) · granted masks stayed off the D-pad in game. The same gap applies to scales and Goron's Bracelet (menu yes, ability no).

### Magic

`IsGet.Item_FairyBless_MP`, `PlayerStatus.MPMax` (240 single, 480 double), `PlayerStatus.MP` (at or under `MPMax`), and `IsGet.Item_FairyBless_MPDouble` for double. **likely** · a Great Fairy reward set `MPMax` 0 to 240 and `MP` to full; saves read 480. Magic did not show as live in the give-all test, so prefer a save edit.

### Save warp — confirmed

With the game closed, copy seven values from a save made at the destination: `Sequence_CurrentBanc` `0x1D6189DA`, `Player_Pos_For_Map` `0x960AD56A`, `Player_Rot_For_Map` `0xA4AEE8CD`, unnamed Vector3s `0xC884818D` (position) and `0x8773F02D` (probably the void-out respawn point), unnamed Floats `0x1EA93BD8` (probably facing) and `0x46920F1B` (unknown). Copying only the first three loaded the stage but Link fell forever. Live writes to the stage key load nothing.

### Scarecrow's Song

`IsGet.Item_Melody_ScarecrowSong` (`0x5E86FB4D`) is **confirmed** for songbook visibility only. The [note array and timing blob](keys/scarecrow.md) are **likely** associations from a save comparison, not a verified recipe for playback. One child playback attempt froze the game; adult playback was not tested.

## 3. Invariants real saves keep

Useful as checks before writing and as defaults when a combination is not covered above.

| Rule | Confidence · evidence |
|---|---|
| `StockNum` above 0 implies `IsGet` true | confirmed · 0 violations in 173 pairs across 12 saves |
| `IsGet` = ever obtained, `StockNum` = held now (consumed or traded items keep `IsGet` with count 0) | confirmed · trade rows and masks sold back |
| `Life` ≤ `MaxLife`, `MP` ≤ `MPMax` | confirmed · 12 saves |
| Token count = defeated Gold Skulltula counter | confirmed · 100 and 100 in 12 saves |
| Held ammo count ≤ capacity (bombchus against the bomb capacity) | confirmed · 72 checks in 12 saves, 0 above |

## 4. Live-write rules

| Rule | Confidence · evidence |
|---|---|
| Resolve the key through the table's hash map, check the record still starts with the table's vtable, write **every copy** (Bool `+0x16`/`+0x17`; Int and Enum `+0x1C`/`+0x20`; String64 `+0x74`), read back. | confirmed · records move between runs; the vtable check catches stale addresses |
| Hearts go through the engine object; the store record snaps back. Magic's live path is unchecked. | confirmed (hearts) |
| Menus show possession written through the store at once. The cutscene, get-event and `UI_Get*` counters are not needed. | likely · give-all showed items without events |
| The get-event can arrive seconds to minutes after a real pickup; do not wait on it. | confirmed · a bomb event came six minutes late |
| Write bags and capacity before contents; clear a trade item's predecessor with the new one. | likely |
| A lock is a timed re-write (about 250 ms). Two writers on one key flicker. | confirmed · health lock held through 30 refills |
| Keys with reset bit 0 or 8 (values such as 1, 9, 25, 280) are cleared at a load zone, so a live write to them does not last. Value 24 (chests, Gold Skulltulas) is not one of them. See [reset-types.md](reset-types.md). | likely |
| Float and Vector3 records stay read-only; Int64 (medal counters) writes are untried. | guess |
| A live write reaches disk only when the game saves. Quitting to the title does not save; use the in-game Save, then close. | confirmed · a granted flag was missing from the file after quitting to the title |

## 5. Save-file rules

| Rule | Confidence · evidence |
|---|---|
| Edit with the game closed; it reads the file once on load and overwrites it at its next save. | likely |
| Back up the slot first. Same-size in-place edits only; a size change moves every later offset ([save-format.md](save-format.md)). | confirmed |
| There is no checksum, so keeping values consistent is the editor's job. | confirmed · [save-format.md](save-format.md) |
| `caption.sav` (slot-picker summary) is not updated by a `progress.sav` edit; the picker may show old numbers until the game saves. | likely |
| On Rekarina, read any pending `ready-<n>` commit before the save folder and never write while one exists. | likely · layout seen, no write observed |
| Value edits (the warp set, Scarecrow notes) loaded cleanly. Adding or removing records was not tried. | confirmed (value edits) |

## Open questions

- Does a save edit need the equipped-state keys (`IsActiveHeadArmor`, `0x59D9C7B3`) for a worn mask? Needs a run with a worn mask.
- Does clearing `IsGet` of the other amiibo mask change the menu? Why can a second amiibo mask need a reload?
- Is the live `MaxLife` engine write accepted by the HUD? Does a live `MP` / `MPMax` write hold or snap back?
- Are Int64 medal counters writable, live and in the file?
- Does the companion key two above a Skulltula's 64-bit id matter for registration?
- Does a file with an added or removed record load?
- On Rekarina, do external writes into long-untouched memory regions stick?
