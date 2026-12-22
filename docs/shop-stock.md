# Shops: stock, prices, discounts and restocking

[Machine-readable](../data/shop-stock.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the data files, nothing was bought in the running game.

**Nearly everything is in unlimited supply, and only one price changes with the story:** the Hylian Shield in the child Market drops from 80 to 60 once the gate guard's flag `Npc_Hylia_Soldier_003_GateOpen` is set. Limited stock exists in two places: the Kokiri shop before the Deku Tree quest step, and the Happy Mask Shop. Sold counters are most likely cleared when the day changes.

| | Count |
|---|---:|
| Placed shopkeepers | 20: 16 with 8 shelves each, 4 that only buy bottle contents |
| Shelves | 128 |
| Sold counters | 104 (a shop placed in two versions of a map shares its counters) |
| Shelves with limited stock | 10 |
| Shelves with no price in the files | 8, all masks |

A shelf is identified by scene file + placement ID. Its number (0-7) is only its place in the shop's list.

## Where the game keeps it

| What | Where |
|---|---|
| Which items, in which order, with which stock | the keeper's `ShopParam` file, `GoodsList` |
| Base price | `BuyingPrice` in the item table (`RSDB/PouchActorInfo`) |
| Price change per shop | `PriceOffset` (always) and `ConditionalPriceOffsetList` (with a flag) |
| The shelf object | placed in the scene, linked to the keeper as `ForSale`, with a `ShopItemIndex` |
| The purchase | event chart `DisplayShop`: checks, payment, sold counter +1, autosave |

Price = base + offset is a reading of the names. All 128 shelf objects match the item in the keeper's list.

## Prices

| Shop | Shelves 0-7 |
|---|---|
| Kokiri | heart 5, seeds 15, nuts 20, nuts 30, seeds 30, sticks 40, Deku Shield 40, stick 10 |
| Bazaar (Market, Kakariko) | heart 5, magic jar 10, seeds 15, arrows 20, bombs 35, nuts 20, Hylian Shield 80, stick 10 |
| Potion shop (Market, Kakariko) | red 30, green 30, half milk 20, fairy 50, blue fire 200, Poe 200, bug 30, fish 50 |
| Bombchu shop | 15, 45, 75, 120, 140, 210, 240, 300 |
| Goron | heart 5, red potion 30, bug 30, Goron Tunic 600, bombs **25**, 45, 80, 110 |
| Zora | red 30, green 30, bug 30, Zora Tunic 600, arrows 20, 50, fish **30**, arrows 70 |
| Happy Mask Shop | no price on the shelf; its event chart asks for 10, 20, 30 and 50 |

Bold: a fixed offset for that shop (-10 and -20). The 60-rupee shield exists only in the child Market; Kakariko's stays at 80.

The four mask amounts belong to chart entries `Pay_ki-tan`, `Pay_dokuro`, `Pay_kowaso` and `Pay_usagi`, romanised Japanese for Keaton, skull, scary and rabbit.

## When something is for sale

| Condition | Applies to |
|---|---|
| `Meet_DekuTree_IsAfter_Step02_Exp` | five Kokiri shelves (all but the single nuts bundle, the shield and the single stick). As a child, a second keeper with short stock stands there until this flag is set |
| `Get_StoneOfFire_IsCompleted_Exp` | the Bombchu shop's keeper; bombs in every shop |
| `IsGet.Item_BulletBag_Small`, `IsGet.Item_Quiver_Small` | Deku Seeds; arrows |
| an empty bottle | everything sold in a bottle |
| `IsGet.Item_Bottle_BlueFire` | blue fire in both potion shops |
| `Market_Item_Bottle_TutorialEvent_Shop_Bottle_Insect_Appeared` | the bug in the child Market's potion shop |
| `Npc_Hylia_Soldier_003_GateOpen` | the Happy Mask Shop's keeper |
| `HappyMaskShop_HasMask_…` | each mask |

- The chart numbers its item kinds; which items a kind means is inferred from the flag it checks.
- `soldOutFlag` reads as *sold out until this is true*: the chart shows its "out of stock" lines when the flag is false.
- For the two tunics the chart refuses a child with such a line. The rule itself is code.
- Money and room in the inventory are checked as well.

## Stock and restocking

| Stock value | Shelves | Reading |
|---|---:|---|
| -1 | 117 | no limit |
| 1 | 10 | one: nuts and stick in the short-stock Kokiri shop, and the 8 masks |
| not set | 1 | the Deku Shield in the short-stock shop; the game's default is unknown |

Each purchase adds 1 to `Shop_SoldNum.<keeper>.<shelf>`, which is saved. **What clears it:**

1. All these counters have reset value 2 in the game's key list ([record formats](gamedatalist-record-formats.md)).
2. The module `ResetGameDataOnDayChange` resets type 1.
3. If the type is a bit number, type 1 is value 2: the shop counters. The options screen fits the same rule: it resets type 2, value 4, which only option settings have.

So limited shelves should be full again after a day change. Not seen in game, and which moment counts as a day change was not looked up. The key list adds one lead: `ScrubBusiness_UseNum`, a use counter for the scrub grown from a seed, has the same bit.

## Other sellers

- **Business scrubs:** 53 placed, 30 of them in the boss rush rest room. Each lists up to three offers. Prices are written in the event charts, so the same item can cost more than in a shop: 10 bombs are 60 instead of 45. The boss rush chart has its own prices, and some items have two there (100 and 120).
- **Magic beans:** 10 to 100 in steps of 10.
- **Medigoron:** 200. **The seller in the Haunted Wasteland** (`Npc_Hylia_044_Adult`): Bombchu for 90.
- **Bottle buyers:** bug 20, fish 30, blue fire 40; Poe 15, Big Poe 30 plus points. These are the items' selling prices; the charts do not repeat the amounts.

## Compared with the community tables

| Source | Records | Result |
|---|---:|---|
| Clawshot `shops.toml` | 128 | same IDs, items and prices, except that it writes 0 for the 8 masks, where the files have no price |
| OOTRR `shops.json` | 64 | same items and prices. Its entries name 96 counters, which cover 120 of the 128 shelves; the masks are left out |

- 64 and 128 describe the same shops: OOTRR has one row per shelf of 8 shops, Clawshot one per placed object, age and map version.
- Both serve randomizers. Clawshot's rule that any bomb bag unlocks bombs is its own patch, not the original game. OOTRR leaves out the shield discount, and says so.
- Clawshot's restock test describes how its tracker should behave with made-up saves. It is not evidence for restocking and was not used as such.

## Needs a check in the game

- Buy the single nuts bundle in the early Kokiri shop, let a day pass, and look again.
- Whether the Deku Shield there can be bought twice.
- The shield price before and after the gate guard.

## Run it on your own copy

```
python tools/romfs_extract.py extract --romfs DIR --out PRIVATE_DIR
python tools/build_shop_stock.py --romfs DIR --extract PRIVATE_DIR --community CLONES
```

Sources: [hiKareeem/Clawshot](https://github.com/hiKareeem/Clawshot/blob/ae01d560dead9568befd1420af9fcf229ecf2361/src/clawshot/data/shops.toml) (and its [restock test](https://github.com/hiKareeem/Clawshot/blob/ae01d560dead9568befd1420af9fcf229ecf2361/tests/test_tracker_restock.py)), [ootrando/ootrr](https://github.com/ootrando/ootrr/blob/ac51690817cffe63d3fb201b8ed88cdb935753e0/data/shops.json).
