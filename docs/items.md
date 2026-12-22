# Items, pouch contents and equipment

Game version 1.1.1. Machine-readable: [../data/items.json](../data/items.json). Key meanings: [keys/pouch-contents.md](keys/pouch-contents.md), [keys/item-owned.md](keys/item-owned.md). Allowed enum values (bottle contents, item slots): [enums.md](enums.md). Owned against held, upgrades and pickup effects: [item-acquisition.md](item-acquisition.md). Amiibo scan rules: [amiibo-rules.md](amiibo-rules.md).

Everything here comes from the game's item table (395 rows), the amiibo settings table, saves, and program strings (names only). Each row has a confidence: **confirmed** (a save or the game shows it), **likely** (table or name says so, not tried in game), **guess**.

## How items are identified

- **There is no numeric item id.** The game identifies an item by its table row name (`Item_Bomb`, `Armor_Child_Mask_Amiibo0`). Equipped weapons and shields are stored as that same text in `PlayerStatus.EquipWeapon` / `EquipShield` (confirmed: saves hold the item's name).
- Save keys are `murmur3` of a name built from the row: `IsGet.<name>` (owned), `PouchData.<name>.StockNum` (count), `PouchData.<name>` (a struct whose only field is `StockNum`; its stored value is the hash of the `.StockNum` key, confirmed on `Item_Arrow_Normal`), `HavePlayedGetEvent.<name>` (first-pickup scene seen).
- `tableIndex` in the data file is the row position in the 1.1.1 table (sorted by name). It is **not** an id the game uses.
- Numbers like 101/102/103 reported for the amiibo masks were not found in any table (see [Amiibo masks](#amiibo-masks)).

## Capacity steps

Capacity is a runtime Int (`Capacity.*`) that the game rewrites when you hold a bag. The item table gives the capacity after each upgrade step. All saves checked are fully upgraded and match the top step.

| Group | Capacity key | Hash | Step 1 | Step 2 | Step 3 | Confidence |
|---|---|---|---|---|---|---|
| Arrows (quiver) | `Capacity.Arrow` | `0x418DB791` | 30 (`Item_Quiver_Small`) | 40 (`Item_Quiver_Medium`) | 50 (`Item_Quiver_Large`) | step 3 confirmed, steps 1-2 likely |
| Bombs (bomb bag) | `Capacity.Bomb` | `0xE753508B` | 20 (`Item_BombBag_Small`) | 30 (`Item_BombBag_Medium`) | 40 (`Item_BombBag_Large`) | step 3 confirmed, steps 1-2 likely |
| Deku Seeds (bullet bag) | `Capacity.DekuSeed` | `0xAE8CC742` | 30 (`Item_BulletBag_Small`) | 40 (`Item_BulletBag_Medium`) | 50 (`Item_BulletBag_Large`) | step 3 confirmed, steps 1-2 likely |
| Deku Nuts (nut bag) | `Capacity.DekuNut` | `0x735B00F7` | 20 (`Item_NutBag_Small`) | 30 (`Item_NutBag_Medium`) | 40 (`Item_NutBag_Large`) | step 3 confirmed, steps 1-2 likely |
| Deku Sticks (stick bag) | `Capacity.DekuStick` | `0x457616B0` | 10 (`Item_StickBag_Small`) | 20 (`Item_StickBag_Medium`) | 30 (`Item_StickBag_Large`) | step 3 confirmed, steps 1-2 likely |
| Rupees (wallet) | `Capacity.Wallet` | `0xE0010A50` | 200 (`Item_Wallet_Small`) | 500 (`Item_Wallet_Medium`) | 1000 (`Item_Wallet_Large`) | step 3 confirmed, steps 1-2 likely |

The starting capacity before any bag is **not in the table** (open question). Bombchus draw on the bomb capacity in the table (likely).

Fixed maximums (no bag): `Item_MagicBean` 10, `Item_ScrubBusinessSeed` 30, `Item_Token_Gold` 100 (likely; table only).

## Amiibo masks

| Item | Drop actor | Amiibo numbering id | Owned key | Count key | Worn in | Confidence |
|---|---|---|---|---|---|---|
| `Armor_Child_Mask_Amiibo0` | `Obj_Mask_Amiibo0` | `NumberingID_1277` | `IsGet.Armor_Child_Mask_Amiibo0` | `PouchData.Armor_Child_Mask_Amiibo0.StockNum` | head slot (shortcut) | likely |
| `Armor_Child_Mask_Amiibo1` | `Obj_Mask_Amiibo1` | `NumberingID_1279` | `IsGet.Armor_Child_Mask_Amiibo1` | `PouchData.Armor_Child_Mask_Amiibo1.StockNum` | head slot (shortcut) | likely |

- The amiibo settings table has one row per mask, keyed by an amiibo numbering id (the hash of `NumberingID_1277` / `NumberingID_1279`), dropping the mask actor with probability 1, no daily limit, replacing any copy already on the ground. Pairing 1277 to mask 0 and 1279 to mask 1 follows list order (likely).
- Other amiibo: a series row (`AmiiboSeriesID09`) and character rows (Link, Zelda, Ganon) roll 3-5 times on a pickup list (heart weight 8, small magic jar 4, bomb / seed / small arrow bundle / stick / nut / bombchu 2 each, business scrub seed 1). Numbers 1277 and 1279 are not consecutive; 1278 is absent from this table.
- **Third mask: not an item in 1.1.1** (confirmed absent). Program strings name `Armor_Child_Mask_Amiibo2` / `Mask_Amiibo2`, and event flows branch on `Mask_Amiibo00_Talk`, `01` and `02`, but there is no table row, actor, game-data key, drop entry or localized name for it.
- **101/102/103: unresolved.** None of these numbers appear for masks in the item, actor or amiibo tables. If they come from an outside tool's own index, they would be mask 0, mask 1 and the absent mask 2 (guess).
- `Pouch_Amiibo` (item-screen slot `Amiibo`, special deal `Amiibo`) is the amiibo button entry, not a mask.

## Bags, quivers and wallets

| Row (internal name) | Owned `IsGet.` | Count `.StockNum` | Capacity after | Capacity key | Confidence |
|---|---|---|---|---|---|
| `Item_BombBag_Large` | `0x968A5A79` | `0xBD3CA2C6` | 40 | `Capacity.Bomb` | likely |
| `Item_BombBag_Medium` | `0xB2C478DA` | `0xE5FF45AA` | 30 | `Capacity.Bomb` | likely |
| `Item_BombBag_Small` | `0xA63F1E2D` | `0xB0A1BF51` | 20 | `Capacity.Bomb` | likely |
| `Item_BulletBag_Large` | `0xB669F025` | `0x7B9673F5` | 50 | `Capacity.DekuSeed` | likely |
| `Item_BulletBag_Medium` | `0xE6CD55D2` | `0x9A30A9E5` | 40 | `Capacity.DekuSeed` | likely |
| `Item_BulletBag_Small` | `0x488CA1BE` | `0xDC52ACAF` | 30 | `Capacity.DekuSeed` | likely |
| `Item_NutBag_Large` | `0x9A5DB0B6` | `0xD60E4B23` | 40 | `Capacity.DekuNut` | likely |
| `Item_NutBag_Medium` | `0x960820DB` | `0xEAA1785E` | 30 | `Capacity.DekuNut` | likely |
| `Item_NutBag_Small` | `0x2BEDD82E` | `0x19B80DBC` | 20 | `Capacity.DekuNut` | likely |
| `Item_Quiver_Large` | `0x21985B09` | `0xD331C7DA` | 50 | `Capacity.Arrow` | likely |
| `Item_Quiver_Medium` | `0x9D872202` | `0x3BB370E1` | 40 | `Capacity.Arrow` | likely |
| `Item_Quiver_Small` | `0x0A550531` | `0xA8C3E1FB` | 30 | `Capacity.Arrow` | likely |
| `Item_StickBag_Large` | `0xA10F2DCF` | `0x48E53698` | 30 | `Capacity.DekuStick` | likely |
| `Item_StickBag_Medium` | `0xCBF00480` | `0x41DB7AB5` | 20 | `Capacity.DekuStick` | likely |
| `Item_StickBag_Small` | `0xDE2389D4` | `0x2FE6AB1A` | 10 | `Capacity.DekuStick` | likely |
| `Item_Wallet_Large` | `0xB5031190` | `0xAFA4BB52` | 1000 | `Capacity.Wallet` | likely |
| `Item_Wallet_Medium` | `0xD1360DE8` | `0x2D2C874B` | 500 | `Capacity.Wallet` | likely |
| `Item_Wallet_Small` | `0xB6E5A3A5` | `0x1D74617E` | 200 | `Capacity.Wallet` | likely |

## Items with an item-screen slot

The slot is the table's assignable-item value (the same vocabulary as the item-slot enums in [enums.md](enums.md)).

| Row (internal name) | Owned `IsGet.` | Count `.StockNum` | Slot | Tab | Capacity | Confidence |
|---|---|---|---|---|---|---|
| `Item_AlarmCucco` | `0x14909166` | `0xB6CA6093` | `AlarmCucco` | Item |  | likely |
| `Item_Arrow_Fire` | `0x4DB7EAE0` | `0x5E529AB9` | `FireArrow` | Item |  | likely |
| `Item_Arrow_Ice` | `0x5C8F3099` | `0x40735A8D` | `IceArrow` | Item |  | likely |
| `Item_Arrow_Light` | `0x8637BAB4` | `0xBFB285C8` | `LightArrow` | Item |  | likely |
| `Item_Arrow_Normal` | `0x572701EA` | `0x518EC74B` | `Bow` | Equipment | `Capacity.Arrow` | likely |
| `Item_Bomb` | `0x2BB00768` | `0xDB1BCD4F` | `Bomb` | Item | `Capacity.Bomb` | likely |
| `Item_Bombchu` | `0x5AB49C8E` | `0xDF7C517A` | `Bombchu` | Item | `Capacity.Bomb` | likely |
| `Item_Boomerang` | `0x7F4CE38D` | `0xA1D76D31` | `Boomerang` | Item |  | likely |
| `Item_BrokenSword` | `0x645A8175` | `0x2815C82A` | `BrokenSword` | Item |  | likely |
| `Item_ClaimCheck` | `0x8B54E680` | `0xDED8E8D3` | `ClaimCheck` | Item |  | likely |
| `Item_CojiroCucco` | `0xFB4442DE` | `0x51D89EF0` | `CojiroCucco` | Item |  | likely |
| `Item_DekuNut` | `0x00C2EE37` | `0xF30D9F54` | `DekuNut` | Item | `Capacity.DekuNut` | likely |
| `Item_DekuStick` | `0xC4E21AC2` | `0xB9494411` | `DekuStick` | Item | `Capacity.DekuStick` | likely |
| `Item_DinFire` | `0xFA04E611` | `0xB796C16D` | `DinFire` | Item |  | likely |
| `Item_EyeDrop` | `0xB7BDD577` | `0x5C41A6B1` | `EyeDrop` | Item |  | likely |
| `Item_EyeballFrog` | `0x8E02D1CA` | `0x919EA324` | `EyeballFrog` | Item |  | likely |
| `Item_FaroreWind` | `0xFFABF058` | `0x47F2CA87` | `FaroreWind` | Item |  | likely |
| `Item_FishingRod` | `0x10C5B9BF` |  | `FishingRod` | Item |  | likely |
| `Item_Hammer` | `0x7227EFD8` | `0x1AAFDB66` | `Hammer` | Item |  | likely |
| `Item_Hookshot` | `0xFF98ED58` | `0x8573D2CD` | `Hookshot` | Item |  | likely |
| `Item_Longshot` | `0x38AEA3BB` | `0x8499EA34` | `Longshot` | Item |  | likely |
| `Item_MagicBean` | `0x6D39C600` | `0xB003124D` | `MagicBean` | Item | 10 | likely |
| `Item_NayruLove` | `0x00B44241` | `0xF0828CD0` | `NayruLove` | Item |  | likely |
| `Item_OddMushroom` | `0xCBD7852A` | `0x07DE3E6F` | `OddMushroom` | Item |  | likely |
| `Item_OddPowder` | `0xB75ACAAD` | `0x58C9BC78` | `OddPowder` | Item |  | likely |
| `Item_PoacherSaw` | `0x888D5059` | `0xA862D276` | `PoacherSaw` | Item |  | likely |
| `Item_PocketCucco` | `0xE82E6413` | `0x0165E7CA` | `PocketCucco` | Item |  | likely |
| `Item_PocketEgg` | `0xEC9C3136` | `0x07F10AAF` | `PocketEgg` | Item |  | likely |
| `Item_Prescription` | `0xD8F1521E` | `0x897CF7EB` | `Prescription` | Item |  | likely |
| `Item_ScrubBusinessSeed` | `0xCFBB16F6` | `0x600E29EB` | `ScrubBusinessSeed` | Item | 30 | likely |
| `Item_WeirdEgg` | `0x44AB1487` | `0x24596E8E` | `WeirdEgg` | Item |  | likely |
| `Item_ZeldaLetter` | `0xF19393B5` | `0x6BE5C3B0` | `ZeldaLetter` | Item |  | likely |
| `Pouch_Amiibo` | `0x3506A557` | `0x20820479` | `Amiibo` | Item |  | likely |
| `Weapon_Lure` | `0xE044B44F` |  | `NormalLure` | KeyItem |  | likely |
| `Weapon_Range_Bow` | `0x69EC28BE` | `0x938D56BF` | `Bow` | Equipment |  | likely |
| `Weapon_Range_SlingShot` | `0x0EC22EE1` | `0x80D34CE9` | `SlingShot` | Equipment |  | likely |
| `Weapon_SinkingLure` | `0x474F9EB9` |  | `SinkLure` | KeyItem |  | likely |

## Bottles and contents

Bottles sit in slots `BottleA`...`BottleE` (each has its own `PouchData.BottleX` keys); the content is a `BottleItem` enum value (see enums.md). `Item_Bottle` is the empty bottle.

| Row (internal name) | Owned `IsGet.` | Count `.StockNum` | Content value | Confidence |
|---|---|---|---|---|
| `Item_Bottle` | `0x1106B082` |  | `(empty bottle)` | likely |
| `Item_Bottle_BigPoe` | `0x03463AB6` |  | `BigPoe` | likely |
| `Item_Bottle_BlueFire` | `0x53DB16A6` |  | `BlueFire` | likely |
| `Item_Bottle_BluePotion` | `0xEA0729FE` |  | `BluePotion` | likely |
| `Item_Bottle_Bug` | `0xCF2D3DB4` |  | `Bug` | likely |
| `Item_Bottle_Fairy` | `0x124C4D3A` |  | `Fairy` | likely |
| `Item_Bottle_Fish` | `0xB46A0394` |  | `Fish` | likely |
| `Item_Bottle_GreenPotion` | `0x75ABC14B` |  | `GreenPotion` | likely |
| `Item_Bottle_HalfMilk` | `0x21FE9FFA` |  | `HalfMilk` | likely |
| `Item_Bottle_Letter` | `0x170B5DF2` |  | `Letter` | likely |
| `Item_Bottle_Milk` | `0xF1232980` |  | `MaxMilk` | likely |
| `Item_Bottle_Poe` | `0xF2001CFD` |  | `Poe` | likely |
| `Item_Bottle_RedPotion` | `0xD8FFAFD1` |  | `RedPotion` | likely |

## Weapons, shields, tunics and boots

Equipped weapon/shield: `PlayerStatus.EquipWeapon` / `EquipShield` (text name of the row; `AnotherEra*` hold the other age's choice). Tunics and boots are worn through the equipment menu / boot shortcut per the table's action-guide type.

| Row (internal name) | Owned `IsGet.` | Count `.StockNum` | Category | Actor(s) worn | Confidence |
|---|---|---|---|---|---|
| `Armor_Adult_Goron` | `0xAE5611AF` | `0x21ECBD19` | Armor |  | likely |
| `Armor_Adult_HeavyBoot` | `0x5FA190E6` | `0x2BAD189A` | Boot |  | likely |
| `Armor_Adult_HoverBoot` | `0x1109C920` | `0xC9220366` | Boot |  | likely |
| `Armor_Adult_Normal` | `0xDE513ABD` | `0x6F631388` | Armor |  | likely |
| `Armor_Adult_Zora` | `0x4F5A929C` | `0xB816AF94` | Armor |  | likely |
| `Item_AgonyStone` | `0xDD587ED8` | `0xF3B14CE2` | KeyItem | adult: `Armor_Adult_AgonyStone`, child: `Armor_Child_AgonyStone` | likely |
| `Item_DekuSeed` | `0x29888E1E` | `0x5FADF7FC` | Arrow |  | likely |
| `Obj_Armor_Child_Normal` | `0xF9594156` | `0x84BA0D24` | Armor |  | likely |
| `Obj_ArrowBundle_Large` | `0xD6168EA8` |  | Arrow |  | likely |
| `Obj_ArrowBundle_Medium` | `0x8D073DCA` |  | Arrow |  | likely |
| `Obj_ArrowBundle_Small` | `0xE15586A1` |  | Arrow |  | likely |
| `Obj_DekuSeed` | `0x4D779571` |  | Arrow |  | likely |
| `Obj_Item_Base` | `0xF400DAFB` |  | Weapon |  | likely |
| `Weapon_Shield_Deku` | `0x5217DA1E` | `0x7CA64F23` | Shield | adult: `Weapon_Shield_Deku`, child: `Weapon_Shield_Deku` | likely |
| `Weapon_Shield_Hylian` | `0x2F817D54` | `0x08BEFD3A` | Shield |  | likely |
| `Weapon_Shield_Mirror` | `0x75E94E42` | `0xF58E0E2F` | Shield |  | likely |
| `Weapon_Sword_Biggoron` | `0x33466812` | `0xB0B3E399` | Weapon |  | likely |
| `Weapon_Sword_BrokenGiant` | `0x720DF203` | `0x8D02F5EA` | Weapon |  | likely |
| `Weapon_Sword_Giant` | `0x1E824EFA` | `0x396A5C02` | Weapon |  | likely |
| `Weapon_Sword_Kokiri` | `0x405D8A0F` | `0xEEB495B9` | Weapon |  | likely |
| `Weapon_Sword_Master` | `0x7AE38E5B` | `0xF1C45294` | Weapon |  | likely |

## Masks and head gear

Worn through the head-gear shortcut (`HeadShortcut`).

| Row (internal name) | Owned `IsGet.` | Count `.StockNum` | Shortcut | Confidence |
|---|---|---|---|---|
| `Armor_Adult_Default_Head` | `0xB24C3BCF` |  | HeadShortcut | likely |
| `Armor_Child_Default_Head` | `0x809787E7` |  | HeadShortcut | likely |
| `Armor_Child_Mask_Amiibo0` | `0x06F13BB2` | `0xF5E647DA` | HeadShortcut | likely |
| `Armor_Child_Mask_Amiibo1` | `0x09DF9D25` | `0x486C59A4` | HeadShortcut | likely |
| `Armor_Child_Mask_Bunny` | `0x65AEBE17` | `0x7E607033` | HeadShortcut | likely |
| `Armor_Child_Mask_Gerudo` | `0xB1FC4C1D` | `0x0E94A8DF` | HeadShortcut | likely |
| `Armor_Child_Mask_Goron` | `0xADFCCD91` | `0xFC508DA7` | HeadShortcut | likely |
| `Armor_Child_Mask_Keaton` | `0x35C60E1D` | `0xB5C10899` | HeadShortcut | likely |
| `Armor_Child_Mask_Skull` | `0xD097482A` | `0x47B2D775` | HeadShortcut | likely |
| `Armor_Child_Mask_Spooky` | `0xC0CF68A7` | `0xF046629E` | HeadShortcut | likely |
| `Armor_Child_Mask_Truth` | `0xF7D5BD9C` | `0x96459CD3` | HeadShortcut | likely |
| `Armor_Child_Mask_Zora` | `0x280EB00E` | `0x924E9A46` | HeadShortcut | likely |
| `Armor_GlassTruth` | `0x7FE2A5B2` | `0x49D1C374` | HeadShortcut | likely |
| `Armor_Mask_Base` | `0xB6E096AE` |  | HeadShortcut | likely |

## Other pouch entries (key items, songs, counters, upgrades)

| Row (internal name) | Owned `IsGet.` | Count `.StockNum` | Tab | Special deal | Upgrade | Confidence |
|---|---|---|---|---|---|---|
| `Animal_Fish_Blue` | `0x40B68073` |  | Item | None |  | likely |
| `Animal_Insect` | `0x4506012D` |  | Item | None |  | likely |
| `Armor_Adult_Gauntlet_Gold` | `0x3EF15EC4` | `0x40AE1183` | KeyItem | Gauntlet | LiftGradeUP | likely |
| `Armor_Adult_Gauntlet_Silver` | `0x87E58DE3` | `0x0012B8C0` | KeyItem | Gauntlet | LiftGradeUP | likely |
| `Armor_Child_Gauntlet_Goron` | `0x9880707E` | `0xD1317941` | KeyItem | GoronGauntlet | LiftGradeUP | likely |
| `Item_BombBundle_Small` | `0x8286C23F` |  | Item | None |  | likely |
| `Item_BombchuBundle_Large` | `0x3D6CAA5C` |  | Item | None |  | likely |
| `Item_BombchuBundle_Medium` | `0xE43215DB` |  | Item | None |  | likely |
| `Item_BombchuBundle_Small` | `0xE01518E8` |  | Item | None |  | likely |
| `Item_DekuStickBundle_Small` | `0xFB777163` |  | Item | None |  | likely |
| `Item_Dungeon_BossKey` | `0x6AC27606` |  | KeyItem | NotPushToPouch |  | likely |
| `Item_Dungeon_Compass` | `0x14FCC563` |  | KeyItem | NotPushToPouch |  | likely |
| `Item_Dungeon_Map` | `0xFFE25805` |  | KeyItem | NotPushToPouch |  | likely |
| `Item_Dungeon_SmallKey` | `0x154EF588` |  | KeyItem | SmallKey |  | likely |
| `Item_FairyBless_DefenseDouble` | `0x944B78BE` | `0x9A826FAB` | KeyItem | FairyBlessDefenseDouble |  | likely |
| `Item_FairyBless_MP` | `0xB1309073` | `0x5E671D92` | KeyItem | FairyBlessMP | MPMaxUP | likely |
| `Item_FairyBless_MPDouble` | `0x87CA4826` | `0x5F043856` | KeyItem | FairyBlessMPDouble | MPMaxUP | likely |
| `Item_Medal_Fire` | `0x103A0DC7` | `0x5CE254A6` | KeyItem | None |  | likely |
| `Item_Medal_Forest` | `0xFCD8D653` | `0x692D57CB` | KeyItem | None |  | likely |
| `Item_Medal_Light` | `0x9026C187` | `0x235C7D9A` | KeyItem | None |  | likely |
| `Item_Medal_Shadow` | `0x12D63AC6` | `0x204D2063` | KeyItem | None |  | likely |
| `Item_Medal_Spirit` | `0xE269DF38` | `0x0C7A5FD0` | KeyItem | None |  | likely |
| `Item_Medal_Water` | `0xCF64E780` | `0x0151A68F` | KeyItem | None |  | likely |
| `Item_Melody_EponaSong` | `0xB492AC33` |  | KeyItem | Melody |  | confirmed |
| `Item_Melody_FireBolero` | `0x49041AB9` |  | KeyItem | Melody |  | confirmed |
| `Item_Melody_ForestMinuet` | `0xDC0A0B54` |  | KeyItem | Melody |  | confirmed |
| `Item_Melody_LightPrelude` | `0xD6320BA4` |  | KeyItem | Melody |  | confirmed |
| `Item_Melody_SariaSong` | `0xD3F8BFCC` |  | KeyItem | Melody |  | confirmed |
| `Item_Melody_ScarecrowSong` | `0x5E86FB4D` |  | KeyItem | Melody |  | likely |
| `Item_Melody_ShadowNocturne` | `0xC2FB95F4` |  | KeyItem | Melody |  | confirmed |
| `Item_Melody_SpiritRequiem` | `0x802A36A8` |  | KeyItem | Melody |  | confirmed |
| `Item_Melody_StormSong` | `0x2B39DD4F` |  | KeyItem | Melody |  | confirmed |
| `Item_Melody_SunSong` | `0x165DD1AD` |  | KeyItem | Melody |  | confirmed |
| `Item_Melody_TimeSong` | `0x03B3450E` |  | KeyItem | Melody |  | confirmed |
| `Item_Melody_WaterSerenade` | `0x3FA63986` |  | KeyItem | Melody |  | confirmed |
| `Item_Melody_ZeldaLullaby` | `0x01C20002` |  | KeyItem | Melody |  | confirmed |
| `Item_Ocarina_Fairy` | `0x42BD296F` | `0xB7DF60F1` | KeyItem | Ocarina |  | likely |
| `Item_Ocarina_Time` | `0x1DA2C511` | `0x54E2A3D1` | KeyItem | Ocarina |  | likely |
| `Item_Scale_Gold` | `0xCCC1909A` | `0x4AEB140A` | KeyItem | None | DiveDepthUP | likely |
| `Item_Scale_Silver` | `0x1208FB3E` | `0x1240044B` | KeyItem | None | DiveDepthUP | likely |
| `Item_Stone_Fire` | `0x8908D6AD` | `0x7D69AD47` | KeyItem | None |  | likely |
| `Item_Stone_Forest` | `0x110B83EC` | `0xCBD1E58C` | KeyItem | None |  | likely |
| `Item_Stone_Water` | `0xEEC383F5` | `0xB8E3BF45` | KeyItem | None |  | likely |
| `Item_Token_Gerudo` | `0x0E6264C7` | `0xFEB4D56B` | KeyItem | None |  | likely |
| `Item_Token_Gold` | `0x6BA394FE` | `0x04735978` | KeyItem | TokenGold |  | likely |
| `Obj_BlueFire_A_01` | `0xC635DD5B` |  | Item | None |  | likely |
| `Obj_Fairy` | `0x597FCA19` |  | Item | NotPushToPouch |  | likely |
| `Obj_FairySpirit` | `0x551D74FA` |  | Item | NotPushToPouch |  | likely |
| `Obj_Heart` | `0x31B8CFE3` |  | Item | NotPushToPouch |  | likely |
| `Obj_Heart_Container` | `0xBB4E20C9` |  | KeyItem | HeartContainer |  | likely |
| `Obj_Heart_Piece` | `0xE6AAAB65` | `0x51EC97B3` | KeyItem | HeartPiece |  | likely |
| `Obj_MagicJar_Large` | `0x778416BD` |  | Item | NotPushToPouch |  | likely |
| `Obj_MagicJar_Small` | `0xEA1484D6` |  | Item | NotPushToPouch |  | likely |
| `Obj_MiniGame_SmallKey` | `0x8F7916A0` |  | KeyItem | NotPushToPouch |  | likely |
| `Obj_Rupee_Blue` | `0x818E5801` |  | KeyItem | None |  | likely |
| `Obj_Rupee_Gold` | `0x7017EE2F` |  | KeyItem | None |  | likely |
| `Obj_Rupee_Green` | `0xAE1A944A` |  | KeyItem | None |  | likely |
| `Obj_Rupee_Purple` | `0x50C65358` |  | KeyItem | None |  | likely |
| `Obj_Rupee_Red` | `0x7637800A` |  | KeyItem | None |  | likely |
| `Obj_Spirit_Poe` | `0x7F967A10` |  | Item | None |  | likely |
| `Obj_Spirit_PoeFlat` | `0x198E75F0` |  | Item | None |  | likely |
| `Obj_Spirit_PoeSharp` | `0x3644577A` |  | Item | None |  | likely |
| `Obj_Spirit_Poe_Big` | `0x34078E23` |  | Item | None |  | likely |
| `Weapon_Shield_DarkLinkShield` | `0x24570B07` |  |  |  |  | likely |

## Open questions

- Starting capacity of each bag group before any bag is held (not in the table; needs a fresh save or a live read).
- Origin of the numbers 101/102/103 for the amiibo masks, and whether a third mask is meant for a later build.
- Shop/world variants (`Shop_*`, `Obj_*`, `TBox_*`) are listed per entry as `actorVariants` by name only; which of them grant the pouch row is not tested.
- Bag steps 1-2 and the fixed maximums (beans, tokens, business scrub seeds) have not been tried in game.
