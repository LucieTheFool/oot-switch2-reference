# Equipment and D-pad slots in the save (build 1.1.1)

Machine-readable copy: [data/equipment-and-dpad.json](../data/equipment-and-dpad.json), schema [schemas/equipment-and-dpad.schema.json](../schemas/equipment-and-dpad.schema.json). Build `E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348` (1.1.1) only.

**Method and confidence.** Static reading of our own 1.1.1 `main` in a decompiler (nothing was run, hooked or tried in game), plus a comparison of 19 `progress.sav` files (6 from the 100% save, 8 from the maintainer's own play, 5 from early or new-game states) and 3 `option.sav` files. Key names are Murmur3 matches against the game data list. **No recipe below is confirmed in game**; recipes are `likely` at most. Offsets are into `main` (Ghidra address minus `0x7100000000`).

## 1. The short answer

- Equipment is stored as **plain-text row names in String64 keys**, not hashes: `PlayerStatus.EquipWeapon` (sword), `EquipShield`, `EquipArmor` (tunic), `EquipBoot`, `EquipHeadArmor` (mask), `EquipHandArmor` (gauntlets), `EquipOcarina`. **confirmed** (all 19 saves).
- Masks and boots have a second key, a Bool (`IsActiveHeadArmor`, `IsActiveBoot`), that says whether the selected item is worn. **confirmed** for masks, **likely** for boots.
- There are **no three C-button slots** in the save. The only assignable-item keys are one Enum per age, `PlayerStatus.AssignableItem.Child` and `.Adult` (plus bottle contents A to E). **likely**
- There is **no key per D-pad direction**. The save holds four things that match the four shortcut categories: ocarina (`EquipOcarina`), mask, boots, one assigned item. Which direction shows which is not determined.
- The ocarina "binding" is one write: `EquipOcarina` = the ocarina row name. No separate binding step was found. **likely**

## 2. Keys

| Name | Hash | Type | Meaning | Confidence | Evidence |
|---|---|---|---|---|---|
| PlayerStatus.EquipWeapon | 0xA95A3521 | String64 | sword row name | confirmed | Kokiri, Master, Biggoron seen |
| PlayerStatus.EquipShield | 0xEE463235 | String64 | shield row name | confirmed | Deku, Hylian, Mirror seen; one diff changed only this |
| PlayerStatus.AnotherEraEquipWeapon | 0xA1F7EE2B | String64 | sword remembered for the other age | likely | child saves hold the Master Sword here, adult saves the Kokiri sword |
| PlayerStatus.AnotherEraEquipShield | 0x2342B619 | String64 | shield remembered for the other age | likely | adult saves hold Deku, child saves Hylian |
| PlayerStatus.EquipArmor | 0x008D7F0C | String64 | tunic row name | confirmed | Armor_Adult_Normal, Armor_Adult_Goron seen; child saves keep Normal |
| PlayerStatus.EquipBoot | 0xD107A85D | String64 | selected boots | confirmed | HoverBoot, HeavyBoot seen |
| PlayerStatus.EquipHeadArmor | 0x59D9C7B3 | String64 | selected head item (mask) | confirmed | Amiibo0/1, Bunny, GlassTruth seen |
| PlayerStatus.EquipHandArmor | 0x7CE1CB81 | String64 | gauntlets | confirmed | Armor_Adult_Gauntlet_Gold in all late saves |
| PlayerStatus.EquipOcarina | 0xB72CD3FC | String64 | ocarina slot | likely | empty before the ocarina, Item_Ocarina_Time after (14 of 14) |
| PlayerStatus.EquipArrow | 0x3615E379 | String64 | slot 2 of the equip table; name by hash match only | guess | empty in all 19 saves |
| PlayerStatus.IsActiveHeadArmor | 0xC27C80FB | Bool | head item is worn | confirmed | flips in live saves; equip step sets it, unequip clears it |
| PlayerStatus.IsActiveBoot | 0xA6719419 | Bool | boots are worn | likely | false in every save; written by the equip and unequip steps |
| PlayerStatus.IsActiveGlassTruth | 0x0187AAA2 | Bool | Lens glass worn | guess | name only |
| PlayerStatus.IsEquipAgonyStone | 0x58BDA396 | Bool | Stone of Agony equipped | likely | true in the 6 hundo saves; equip step sets it for that equip type |
| PlayerStatus.AssignableItem.Child | 0xA0029837 | Enum | the child age's assigned item | likely | see section 5 |
| PlayerStatus.AssignableItem.Adult | 0xBC32CE24 | Enum | the adult age's assigned item | likely | see section 5 |
| OptionData.OcarinaKeyAssign | 0xE2BA0C02 | Enum (option.sav) | ocarina key layout: Game or Performance | likely | all option.sav hold Game |
| (unnamed) | 0xFB117672 | String64 | last equipment row that changed | guess | holds the item changed between two saves |
| (unnamed) | 0x6BEE602D | Enum | quick-selected item (55-value table); the pouch add writes Empty to it | guess | DekuStick in 2 hundo saves, Empty elsewhere |
| PlayerStatus.OverwriteItem | 0x76F85E6D | Enum | minigame override item, same 55-value table | likely | key table |
| (unnamed) | 0x543E7CB4 | Bool | written by hash when a head item is equipped | guess | purpose unknown |

Equip table: a 9-entry table at `main+0x3F0C320` lists, in order, EquipWeapon, EquipShield, EquipArrow, EquipHeadArmor, EquipArmor, EquipBoot, EquipOcarina, EquipHandArmor and the assignable-item enum (Adult, with an age test choosing Child). A logging routine reads them in that order. **likely**

## 3. String64 item name format

- ASCII text, NUL padded, at most 63 characters, exactly the pouch table row name used in `PouchData.<row>.StockNum` and `IsGet.<row>` keys. No prefix, no hash. Empty string = nothing equipped. **confirmed** (saves) / **likely** (code compares names byte by byte against row names).
- Rows per slot (hashes of every row and its `StockNum` and `IsGet` keys are in the JSON):

| Slot | Valid row names | Confidence |
|---|---|---|
| Sword | Weapon_Sword_Kokiri, Weapon_Sword_Master, Weapon_Sword_Giant, Weapon_Sword_Biggoron, Weapon_Sword_BrokenGiant | likely (first three seen in saves; table in the code) |
| Shield | Weapon_Shield_Deku, Weapon_Shield_Hylian, Weapon_Shield_Mirror | confirmed |
| Tunic | Armor_Adult_Normal, Armor_Adult_Goron, Armor_Adult_Zora | likely (Zora not seen worn) |
| Boots | Armor_Adult_HoverBoot, Armor_Adult_HeavyBoot | confirmed |
| Masks | Armor_Child_Mask_Keaton, _Skull, _Spooky, _Bunny, _Truth, _Goron, _Zora, _Gerudo, _Amiibo0, _Amiibo1, Armor_GlassTruth | likely (4 seen) |
| Gauntlets | Armor_Adult_Gauntlet_Silver, Armor_Adult_Gauntlet_Gold, Armor_Child_Gauntlet_Goron | likely |
| Ocarina | Item_Ocarina_Fairy, Item_Ocarina_Time | likely |

The code also carries a 26-name table of equipment rows (swords, shields, tunics, masks, boots, `Item_AgonyStone`) used for an animation parameter; it contains `Obj_Armor_Child_Normal`, which no save holds. **likely**

## 4. Recipes (all likely, none tried in game)

| Slot | Writes | Notes |
|---|---|---|
| Put on a sword | own the row (`StockNum` 1, `IsGet` true); `EquipWeapon` = row name | also set `AnotherEraEquipWeapon` to the other age's sword |
| Take sword off | `EquipWeapon` = empty string | unequip writes the empty string |
| Shield | own the row; `EquipShield` = row name or empty | Mirror appears only in adult saves |
| Tunic | `EquipArmor` = row name | no IsActive flag |
| Boots on | `EquipBoot` = row name, `IsActiveBoot` = true | no save has the flag true; value from the equip code |
| Boots off | `IsActiveBoot` = false | |
| Mask on | own the mask (`IsGet` true); `EquipHeadArmor` = row name; `IsActiveHeadArmor` = true; optionally `StockNum` 0 | granted masks do not auto-equip, so both writes are needed |
| Mask off | `IsActiveHeadArmor` = false; leave `EquipHeadArmor`; restore `StockNum` to 1 if it was 0 | **confirmed**: live p03 to p04 diff, string unchanged |
| Gauntlets | `EquipHandArmor` = row name | rebuilt from owned rows at load |
| Ocarina | own it; `EquipOcarina` = `Item_Ocarina_Time` | |
| Assigned item | `AssignableItem.Child` or `.Adult` = Murmur3 of an item name from section 5 | one item per age |

Worn masks: three live saves with a mask worn hold `StockNum` 0 for it, but hundo slots 02/04 with Bunny worn hold 1, so a worn mask does not need count 0. **confirmed** (observation)

## 5. Assignable item values (Child, Adult, `0x6BEE602D`, OverwriteItem)

55-value Enum, stored as Murmur3 of the name; index 0 is the default. **confirmed** list (game data list). Order (game's own table order): Empty 0xBE69DE49, DekuStick 0xF9E54315, DekuNut 0x83D2E406, Bomb 0xC0F40041, Boomerang 0xD1B7E25F, SlingShot 0xE59D9053, Hookshot 0xB369259B, Longshot 0xDE6256FB, Hammer 0x051677D4, GlassTruth 0xE283DE79, Bombchu 0x98EECBDF, DinFire, FaroreWind, NayruLove, MagicBean 0xC51A84D9, BottleA 0x22C7238C to BottleD, FishingRod, Lure, the eight masks (KeatonMask 0xA0D31259 and others), HeavyBoot 0xFFAD4BB9, HoverBoot 0x3118CF3D, Bow 0x53711589, the trade items, FireArrow, IceArrow, LightArrow, ScrubBusinessSeed, BottleE, Amiibo, SinkLure, NormalLure. Full name/hash list: JSON `enumTables`.

Observed: the 100% save holds Child = BottleA, Adult = Bow; the maintainer's saves hold Child = Boomerang, Adult = Longshot; early saves hold Empty. The pouch manager mirrors them at `+0x830` / `+0x834` as an index into the same table (Empty = -1); the sync writes back the hash of the name at index + 1. An unknown hash maps to -1. **likely**

## 6. What the game does with them (code facts)

| Function | main offset | Fact | Confidence |
|---|---|---|---|
| PouchEquip | `0xA7ACD0` | finds the row by name; category 0, 3, 4, 9, 10 write EquipWeapon, EquipShield, EquipArmor, EquipHeadArmor, EquipBoot; equip type Gauntlet writes EquipHandArmor; Ocarina writes EquipOcarina; AgonyStone sets IsEquipAgonyStone; head armor and boots also set their IsActive bool true; an already-equipped row in a non-head, non-boot slot returns without change | likely |
| PouchUnequip | `0x33A6A40` | clears the IsActive bool, writes the empty string into the slot | likely |
| Load from GameData | `0x33A9620` | reads the strings and bools into the pouch, unequips the five old slots, clears hand armor and ocarina, then re-equips owned rows (calls PouchEquip through `0x33AA980`) | likely |
| Sync to GameData | `0x33AB1A0` | writes IsActive bools and Child/Adult hashes back | likely |
| Layout option sync | `0x32DEDB0` | OcarinaKeyAssign Game = 0, Performance = 1, other = -1 | likely |

**What the game validates (static reading, untested):** the row must exist in the pouch table with a known category; because load re-equips by walking owned rows, an equip string for a row that is not owned is likely dropped, so grant or set `IsGet` and `StockNum` first; enum values must be one of the 55 hashes. A bad String64 cannot be reasoned to crash or not.

## 7. D-pad and ocarina binding

- Shortcut menu key `UI_CurrentShortCutCategory` (`0x2852C25C`) has three values: AssignableItem `0xD6AAB7A5`, HeadArmor `0xF1360E06`, Boot `0x7741490F`. **likely**
- HUD has cross-key widgets (`N_CrossKeyUp_00`, `N_CrossKeyLeft_00`, `N_CrossKeyDown_00`, `OnOff_CrossKey*`). With the ocarina this gives four shortcut slots: item, mask, boots, ocarina. Direction per slot: not determined.
- Binding writes: the add-to-pouch function calls PouchEquip at seven sites; for the ocarina row that writes `EquipOcarina`. Save diff: five saves before the ocarina hold empty `EquipOcarina`; every later save (6 hundo, 8 of the maintainer's) holds `Item_Ocarina_Time`, even where the last pickup was `Item_Ocarina_Fairy`. **likely**
- `OptionData.OcarinaKeyAssign` is a settings entry (option.sav), not the binding. Values Game `0xA3DB7114`, Performance `0xDB209AAF`; all three saved option files hold Game. **likely**
- Recipe: set `IsGet.Item_Ocarina_Time` and `PouchData.Item_Ocarina_Time.StockNum` = 1 and `EquipOcarina` = `Item_Ocarina_Time`. **likely**
- Existing note: `EquipOcarina` was listed as a key the game recomputes; since load clears and rebuilds it, a write is only safe if the row is owned.

## 8. Not determined

- Which D-pad direction shows which slot.
- Whether an equip string for an unowned row is accepted (static reading says dropped).
- Meaning of `0x6BEE602D`, `0xFB117672`, `0x543E7CB4` and the bool member behind `+0x82F`.
- The in-game flow that writes Child/Adult (only the save sync was read).
- Any save with `IsActiveBoot` true or a Zora tunic worn.
- `Sequence_IsDisablePouchSyncEquipment` (`0x5DA9B3B5`): differs between hundo slot 00 and 01; purpose not traced.

## 9. Suggested in-game checks

1. Edit `EquipHeadArmor` + `IsActiveHeadArmor` for Keaton's mask on a save that owns it; load; look at the mask.
2. Set `EquipBoot` = Hover with `IsActiveBoot` = true and load.
3. Set an equip string for an unowned row and see whether it is dropped.
4. Edit `AssignableItem.Adult` to Boomerang on an adult save.
