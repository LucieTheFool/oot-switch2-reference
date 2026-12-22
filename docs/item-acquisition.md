# Items: owning, holding, using and picking up

[Machine-readable](../data/item-acquisition.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the data files, nothing was picked up in the running game.

**Owned, held and usable are three different things.** The game keeps an owned flag (`IsGet.<row>`) and a count (`PouchData.<row>.StockNum`) apart. In the 33 saves read, 26 kinds of item are owned while none is held (traded quest items, masks given back, planted beans). The reverse never occurs.

This page adds to [items.md](items.md) (names and keys), [equipment-and-dpad.md](equipment-and-dpad.md) (slots) and [grant-and-warp-paths.md](grant-and-warp-paths.md) (the code). It is not a recipe for writing saves.

| | Count |
|---|---:|
| Rows in the item table | 395 |
| Rows with their own owned flag | 193 |
| of these, also with a count | 104 |
| Rows that lead to such a row through a link in the files | 78 |
| Rows with neither | 124 |
| of these, exactly one keyed row has the same name after the first word | 92 (a guess) |

## Which row counts as owned

One item has several rows: a chest item, an object on the ground, a menu entry, the thing Link wears. `ownership.rows` gives the row that has the flag and the link that leads there.

| Link | Example |
|---|---|
| `PouchActor` (pouch component of the actor) | `Obj_Bomb` → `Item_Bomb` |
| `BundleActor` (item table) | a bundle → the single item |
| `ChildEquipment`, `AdultEquipment` (item table) | an item row → what each age wears; this can give two rows |

A link shows that the rows belong together. That a pickup sets exactly that flag is an inference. `sameNameGuess` is kept apart because it rests on the name only. The Goron's Bracelet is an example without any link: `Item_Gauntlet_Goron` has no flag, `Armor_Child_Gauntlet_Goron` does.

## Capacity and upgrades

| Bag | Small | Medium | Large |
|---|---:|---:|---:|
| Quiver | 30 | 40 | 50 |
| Bomb bag (bombs and bombchus) | 20 | 30 | 40 |
| Bullet bag | 30 | 40 | 50 |
| Nut bag | 20 | 30 | 40 |
| Stick bag | 10 | 20 | 30 |
| Wallet | 200 | 500 | 1000 |

- All bags carry the "fill when you get it" switch except the small nut bag, the small stick bag and the wallets.
- Fixed limits: beans 10, business scrub seeds 30, gold tokens 100.
- Strength: Goron's Bracelet low, silver gauntlets middle, golden gauntlets high. Dive depth: silver scale 6, golden scale 9.
- Magic maximum 24: the magic blessing, the three spells, the three magic arrows and the Lens of Truth. The double blessing gives 48. So several items name a magic maximum, not only the fairy's gift. Whether each one really unlocks magic needs a check.

## What a pickup does

| Field | Meaning | Rows |
|---|---|---:|
| `autosave` | the game asks for an autosave afterwards | 265 |
| `takenOnTouch` | taken by walking into it | 106 yes, 14 no |
| `sceneEveryTime` | the get-item scene may play again | 96 |
| `sceneWhenFull` | the scene may play when the bag is full | 38 yes, 6 no |

The other rows do not say; `null` is not "no". The meanings follow the field names.

Event charts give or take items in 53 places: 29 give, 24 take. In 6 of them the caller names the item. The common chart `GetPouchContent` opens the window, adds one item and requests an autosave only if the row asks for it. It also records that the scene was seen, which is a third flag and not ownership.

`equipDirect` is set in one place only: the Master Sword in `DoorOfTime`. `chartEffects` lists steps that change hearts, magic, rupees, bottles or equipment without naming an item.

28 rows are marked `NotPushToPouch`: hearts, magic jars and fairies, bottle contents sold in shops, dungeon maps, compasses and boss keys, and fishing lures. By the name they are not stored as ordinary pouch items. Dungeon items have their own fields, see [grant-and-warp-paths.md](grant-and-warp-paths.md).

**Quest progress is not part of any item row.** It is set by the scene around the pickup; look up the chart in the [event graph](event-graph.md).

## Changing age

`ReplaceEquipmentForEraChange` does this:

1. It repairs the memory for the other age. An empty sword entry becomes the Master Sword if Link is a child, else the Kokiri Sword. A Deku, Hylian or Mirror Shield entry is cleared if that shield is not in the pouch; any other shield is cleared too. An empty shield entry can become the Hylian Shield.
2. It copies the remembered sword to the worn sword, and the worn sword to the memory. When `Sequence_IsChildhood` is off, the memory is filled from `PlayerWeaponBeforeForceEquipMasterSword` instead.
3. It does the same two copies for the shield.
4. It switches the mask off. The mask stays owned.

The two copies have no step in between that keeps the old value. That they work as a swap is an inference; saves do show different equipment remembered for the other age.

Tunic and boots do not appear in this chart. `equipmentNamedFor` only says for which age the table names equipment, not that the other age is barred.

## Compared with community lists

| Source | Names | Not in the table | Without a flag of their own | Different amount |
|---|---:|---:|---:|---:|
| Clawshot `item_actors.toml` [92] | 131 | 0 | 34 | none given |
| ootrr `items.json` [88] | 145 | 3 | 43 | 1 of 43 |
| Hookshot `oot_catalog.py` [183] | 104 | 0 | 0 | none given |
| ProjectReLink [97] and Longshot [147] `oot_cheat_items.h` | 86 each | 0 | 2 | none given |

- A chest list uses chest rows, so missing flags are expected there. They are aliases, not errors.
- The two inventory headers name `Item_GlassTruth` and `Item_Gauntlet_Goron`. The flags are on `Armor_GlassTruth` and `Armor_Child_Gauntlet_Goron`.
- ootrr's names outside the table are `Item_BombchuBag`, `Item_Sword_Master` and `Shop_Board_SoldOut`. The first two do not exist as actors either; the third is an actor without an item row.
- The one amount: ootrr maps "Deku Stick (1)" to the bundle of 3 on purpose, and says so.

## Needs a check in the game

- Which flag a pickup sets for the 124 rows without a link.
- What happens to the surplus of a bundle when the bag is nearly full.
- Whether every item with a magic maximum unlocks magic on its own.
- What the unset fields default to.

The saves come from a few playthroughs with several copies each, so they are not 33 independent observations.

## Run it on your own copy

```
python tools/romfs_extract.py extract --romfs DIR --out PRIVATE_DIR
python tools/build_item_acquisition.py --romfs DIR --extract PRIVATE_DIR
```
