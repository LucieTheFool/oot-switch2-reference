# Per-check requirements (logic)

Game version 1.1.1. Machine-readable: [../data/logic.json](../data/logic.json).

What it takes to get each check in the Switch 2 remake, as small boolean expressions: where you must be able to go, which age, which items and songs, and night-only spots. Glitchless: **no tricks are assumed** (`tricks: "off"`). The rules are our own, written from remake guides, public facts about the original game's logic and our save evidence; they are not copied from any randomizer project. Where the remake differs from the N64 game the difference is listed in [Remake differences](#remake-differences).

Counts: 313 checks in 18 categories, 33 regions, 119 item/flag tests, 50 macros, 6 warp songs, 10 bean patches, 7 quest chains, 20 map/compass checks.
Confidence of the check rules: likely 296, confirmed 9, guess 8.

## How to read the data

Top-level sections of `data/logic.json`:

| Section | What it holds |
|---|---|
| `meta` | game version, counts, confidence key, `tricks: "off"` |
| `grammar` | the expression language (below) |
| `start`, `canBeAdult` | start region per age; the condition that lets the player be an adult at all (`MasterSword`) |
| `atoms` | named tests on save keys (an item owned, a song learned, a flag set, a count) |
| `macros` | named sub-expressions built from atoms and other macros |
| `regions` | the region graph: each region's exits and what each exit needs |
| `warps` | warp songs: usable from anywhere once their condition holds |
| `categoryNeeds` | a condition added to every check in a category |
| `progressiveFamilies` | tiered upgrades (bags, quivers) with their sources |
| `locations` | one entry per check |
| `beans`, `questChains`, `mapsCompasses` | the three sub-systems documented below |
| `remakeDifferences`, `notCovered`, `openQuestions` | what changed, what is missing, what needs a game test |

### Expression language

- `and`, `or`, parentheses; `true` is always satisfied.
- `child` / `adult` test the age being evaluated. `adult` also needs `canBeAdult` (the Master Sword).
- `Name>=N` compares a number atom (only `Tokens`, the Gold Skulltula token count).
- Every other word is an atom or a macro by id.
- Atom tests (`atoms[].test`): `name` = save key by name (true when the value is non-zero); `key` = a key by hash, for flags the game does not name; `eq` / `gte` compare; `in` lists accepted enum step names; `any` / `all` combine tests; `sum` adds several keys; `count` counts set indexed flags. Key semantics: see [keys](keys/index.md), [items](items.md), [enums](enums.md).

### Evaluating a check

A check (`locations[]`) can be done now, as a given age, when:

1. that age can be an adult (for adult) and the check's `age` allows it (`any` = both);
2. its `region` is reachable as that age: start from `start[age]`, add every warp whose condition holds, then follow region exits whose `needs` hold;
3. its `effectiveNeeds` (the category condition AND its own `needs`) holds for that age.

`night: true` marks spots that only open at night; it is informational and does not block the result. `regionSource` says whether the region was set by the rule or taken from the check's chapter name. Locations with `progressiveFamily` are evaluated by the family instead (below).

## Regions and exits

Start: child at Kokiri Forest, adult at Temple of Time. Region aliases (checklist chapter names that map to a region): `Hyrule Field (near Gerudo Valley)` → Hyrule Field; `Hyrule Castle (outside Ganon's Castle)` → Hyrule Castle; `Lake Hylia (Lakeside Laboratory)` → Lake Hylia; `Haunted Wasteland (Mirage Desert)` → Haunted Wasteland.

| Region | Exits (with condition) |
|---|---|
| Kokiri Forest | Lost Woods; Hyrule Field (`adult or DekuTreeCleared`); Great Deku Tree (`child and KokiriSword and (DekuShield or HylianShield)`) |
| Great Deku Tree | Kokiri Forest |
| Lost Woods | Kokiri Forest; Sacred Forest Meadow (`adult or MetZelda`); Hyrule Field (`LeaveForest`); Goron City (`LeaveForest and (BlastOrSmash or DinsFire)`); Zora's River (`LeaveForest and SilverScale`) |
| Sacred Forest Meadow | Lost Woods; Forest Temple (`adult and Hookshot`) |
| Forest Temple | Sacred Forest Meadow |
| Hyrule Field | Kokiri Forest; Lost Woods; Hyrule Castle Town; Lon Lon Ranch; Kakariko Village; Zora's River (`BlastOrSmash`); Lake Hylia; Gerudo Valley |
| Lon Lon Ranch | Hyrule Field |
| Hyrule Castle Town | Hyrule Field; Temple of Time; Hyrule Castle |
| Temple of Time | Hyrule Castle Town |
| Hyrule Castle | Hyrule Castle Town; Ganon's Castle (`adult and ShadowMedallion and SpiritMedallion`) |
| Ganon's Castle | Hyrule Castle |
| Kakariko Village | Hyrule Field; Graveyard; Death Mountain Trail (`adult or ZeldasLetter`); Bottom of the Well (`child and (WellDrained or SongOfStorms)`) |
| Bottom of the Well | Kakariko Village |
| Graveyard | Kakariko Village; Shadow Temple (`adult and Nocturne and DinsFire`) |
| Shadow Temple | Graveyard |
| Death Mountain Trail | Kakariko Village; Goron City; Dodongo's Cavern (`adult or Strength1`); Death Mountain Crater (`BlastOrSmash`) |
| Dodongo's Cavern | Death Mountain Trail |
| Goron City | Death Mountain Trail; Lost Woods (`BlastOrSmash or DinsFire`); Death Mountain Crater (`adult and (Explosives or Bow or Strength1)`) |
| Death Mountain Crater | Death Mountain Trail; Goron City; Fire Temple (`adult and FireTempleGear and (Hookshot or HoverBoots)`) |
| Fire Temple | Death Mountain Crater |
| Zora's River | Hyrule Field; Lost Woods; Zora's Domain (`ZeldasLullaby`) |
| Zora's Domain | Zora's River; Zora's Fountain (`KingZoraMoved or (child and RutosLetter)`); Lake Hylia (`(child and SilverScale) or (adult and WaterTempleCleared and (SilverScale or IronBoots))`) |
| Zora's Fountain | Zora's Domain; Lord Jabu-Jabu's Belly (`child and Bottle and (Slingshot or Boomerang)`); Ice Cavern (`adult`) |
| Lord Jabu-Jabu's Belly | Zora's Fountain |
| Ice Cavern | Zora's Fountain |
| Lake Hylia | Hyrule Field; Water Temple (`adult and WaterTempleGear`) |
| Water Temple | Lake Hylia |
| Gerudo Valley | Hyrule Field; Lake Hylia; Gerudo Fortress (`adult and (Epona or Longshot or GerudoCard)`) |
| Gerudo Fortress | Gerudo Valley; Gerudo Training Ground (`GerudoCard`); Haunted Wasteland (`GerudoCard and (HoverBoots or Longshot)`) |
| Gerudo Training Ground | Gerudo Fortress |
| Haunted Wasteland | Gerudo Fortress; Desert Colossus |
| Desert Colossus | Haunted Wasteland; Spirit Temple |
| Spirit Temple | Desert Colossus |

### Warp songs

| Destination | Needs |
|---|---|
| Sacred Forest Meadow | `Minuet` |
| Death Mountain Crater | `Bolero` |
| Lake Hylia | `Serenade` |
| Desert Colossus | `Requiem` |
| Graveyard | `Nocturne` |
| Temple of Time | `Prelude` |

Warp song: usable from anywhere. The destination counts as reachable for an age once the condition holds for that age; travel onward uses the normal exits.

## Macros

| Macro | Expression |
|---|---|
| `Ocarina` | `FairyOcarina or OcarinaOfTime` |
| `Hookshot` | `HookshotItem or Longshot` |
| `Explosives` | `Bombs or Bombchus` |
| `BlastOrSmash` | `Explosives or (adult and Hammer)` |
| `Strength1` | `GoronsBracelet or SilverGauntlets or GoldenGauntlets` |
| `Strength2` | `SilverGauntlets or GoldenGauntlets` |
| `Strength3` | `GoldenGauntlets` |
| `DinsFire` | `DinsFireItem and MagicMeter` |
| `FireArrows` | `FireArrowsItem and Bow and MagicMeter` |
| `LightArrows` | `LightArrowsItem and Bow and MagicMeter` |
| `Lens` | `LensItem and MagicMeter` |
| `FireSource` | `DinsFire or (adult and FireArrows)` |
| `Sticks_or_Fire` | `(child and Sticks) or FireSource` |
| `ChildWeapon` | `KokiriSword or Sticks` |
| `Projectile` | `(child and (Slingshot or Boomerang)) or (adult and (Bow or Hookshot))` |
| `RangedGrab` | `(child and Boomerang) or (adult and Hookshot)` |
| `AnyWeapon` | `adult or ChildWeapon or Slingshot or Boomerang` |
| `Bugs` | `Bottle` |
| `AllStones` | `KokirisEmerald and GoronsRuby and ZorasSapphire` |
| `AllMedallions` | `ForestMedallion and FireMedallion and WaterMedallion and ShadowMedallion and SpiritMedallion and LightMedallion` |
| `ZeldasLullaby` | `Ocarina and Song_ZeldasLullaby` |
| `EponasSong` | `Ocarina and Song_EponasSong` |
| `SariasSong` | `Ocarina and Song_SariasSong` |
| `SunsSong` | `Ocarina and Song_SunsSong` |
| `SongOfTime` | `Ocarina and Song_SongOfTime` |
| `SongOfStorms` | `Ocarina and Song_SongOfStorms` |
| `Minuet` | `Ocarina and Song_Minuet` |
| `Bolero` | `Ocarina and Song_Bolero` |
| `Serenade` | `Ocarina and Song_Serenade` |
| `Requiem` | `Ocarina and Song_Requiem` |
| `Nocturne` | `Ocarina and Song_Nocturne` |
| `Prelude` | `Ocarina and Song_Prelude` |
| `ScarecrowSong` | `Ocarina and Song_Scarecrow` |
| `Epona` | `EponaOwned and EponasSong` |
| `FrogSongs` | `ZeldasLullaby and EponasSong and SariasSong and SunsSong and SongOfTime and SongOfStorms` |
| `WaterTempleGear` | `IronBoots and ZoraTunic and Hookshot` |
| `FireTempleGear` | `GoronTunic` |
| `ShadowTempleGear` | `Lens and HoverBoots and Hookshot` |
| `SpiritAdultSide` | `Strength2 and Hookshot` |
| `GtgGear` | `Hookshot and Explosives and Bow and Lens and GoronTunic` |
| `LeaveForest` | `adult or DekuTreeCleared` |
| `KillSkulltula` | `adult or KokiriSword or Sticks or Slingshot or Boomerang or Explosives or DinsFire` |
| `StunScrub` | `adult or KokiriSword or Sticks or Nuts or Slingshot or Boomerang or Explosives or DekuShield` |
| `MetZelda` | `Song_ZeldasLullaby or ZeldasLetter` |
| `DodongoDone` | `Strength1 and (Explosives or Slingshot)` |
| `ForestDone` | `Bow and Strength1` |
| `FireDone` | `Hammer and SongOfTime and Explosives` |
| `WaterDone` | `WaterTempleGear and ZeldasLullaby and Longshot and Explosives and Strength1 and Bow` |
| `ShadowDone` | `ShadowTempleGear and ZeldasLullaby and Bombs` |
| `SpiritDone` | `MirrorShield and SpiritAdultSide and Explosives` |

`categoryNeeds`: `gold_skulltulas` needs `KillSkulltula`.

## Item and flag tests (atoms)

119 atoms. The save keys are listed in [items](items.md) and [keys](keys/index.md); the test is the part the logic adds.

| Atom | Label | Test |
|---|---|---|
| `KokiriSword` | Kokiri Sword | `IsGet.Weapon_Sword_Kokiri` |
| `MasterSword` | Master Sword | `IsGet.Weapon_Sword_Master` |
| `DekuShield` | Deku Shield | `IsGet.Weapon_Shield_Deku` |
| `HylianShield` | Hylian Shield | `IsGet.Weapon_Shield_Hylian` |
| `MirrorShield` | Mirror Shield | `IsGet.Weapon_Shield_Mirror` |
| `GoronTunic` | Goron Tunic | `IsGet.Armor_Adult_Goron` |
| `ZoraTunic` | Zora Tunic | `IsGet.Armor_Adult_Zora` |
| `IronBoots` | Iron Boots | `IsGet.Armor_Adult_HeavyBoot` |
| `HoverBoots` | Hover Boots | `IsGet.Armor_Adult_HoverBoot` |
| `Slingshot` | Fairy Slingshot | `IsGet.Weapon_Range_SlingShot` |
| `Bow` | Fairy Bow | `IsGet.Weapon_Range_Bow` |
| `FireArrowsItem` | Fire Arrows | `IsGet.Item_Arrow_Fire` |
| `IceArrowsItem` | Ice Arrows | `IsGet.Item_Arrow_Ice` |
| `LightArrowsItem` | Light Arrows | `IsGet.Item_Arrow_Light` |
| `Boomerang` | Boomerang | `IsGet.Item_Boomerang` |
| `HookshotItem` | Hookshot | `IsGet.Item_Hookshot` |
| `Longshot` | Longshot | `IsGet.Item_Longshot` |
| `Hammer` | Megaton Hammer | `IsGet.Item_Hammer` |
| `GoronsBracelet` | Goron's Bracelet | `IsGet.Armor_Child_Gauntlet_Goron` |
| `SilverGauntlets` | Silver Gauntlets | `IsGet.Armor_Adult_Gauntlet_Silver` |
| `GoldenGauntlets` | Golden Gauntlets | `IsGet.Armor_Adult_Gauntlet_Gold` |
| `Bombs` | Bomb Bag | `IsGet.Item_BombBag_Small` |
| `Bombchus` | Bombchus | `IsGet.Item_Bombchu` |
| `Sticks` | Deku Sticks | `IsGet.Item_DekuStick` |
| `Nuts` | Deku Nuts | `IsGet.Item_DekuNut` |
| `DinsFireItem` | Din's Fire | `IsGet.Item_DinFire` |
| `FaroresWind` | Farore's Wind | `IsGet.Item_FaroreWind` |
| `NayrusLove` | Nayru's Love | `IsGet.Item_NayruLove` |
| `MagicMeter` | magic | `PlayerStatus.MPMax >= 1` |
| `LensItem` | Lenses of Truth | `IsGet.Armor_GlassTruth` |
| `SilverScale` | Silver Scale | `IsGet.Item_Scale_Silver` |
| `GoldenScale` | Golden Scale | `IsGet.Item_Scale_Gold` |
| `MagicBean` | Magic Beans | `IsGet.Item_MagicBean` |
| `BeanPlanted_ZoraRiver` | a Magic Bean planted in Zora's River (as a child) | `0x5EEA40A6 = true` |
| `BeanPlanted_KokiriForest` | a Magic Bean planted in Kokiri Forest (as a child) | `0xB55ACADD = true` |
| `BeanPlanted_Graveyard` | a Magic Bean planted in the Graveyard (as a child) | `0x274B7E3D = true` |
| `BeanPlanted_DeathMountainTrail` | a Magic Bean planted in Death Mountain Trail (as a child) | `0xF2CEBA92 = true` |
| `BeanPlanted_LostWoodsSkullKid` | a Magic Bean planted in the Lost Woods (by the Skull Kid) (as a child) | `0x610EB13C = true` |
| `BeanPlanted_LostWoodsTheater` | a Magic Bean planted in the Lost Woods (by the Deku Theater) (as a child) | `0x5EBF7C8B = true` |
| `BeanPlanted_LakeHylia` | a Magic Bean planted in Lake Hylia (as a child) | `0xB0377637 = true` |
| `BeanPlanted_GerudoValley` | a Magic Bean planted in Gerudo Valley (as a child) | `0x50A1775E = true` |
| `BeanPlanted_DeathMountainCrater` | a Magic Bean planted in Death Mountain Crater (as a child) | `0x562FAB76 = true` |
| `BeanPlanted_DesertColossus` | a Magic Bean planted in Desert Colossus (as a child) | `0x2A1C58CE = true` |
| `BeanInPouch` | a Magic Bean in your pouch | `PouchData.Item_MagicBean.StockNum >= 1` |
| `Bottle` | a bottle | `sum of 5 keys >= 1` |
| `FairyOcarina` | Fairy Ocarina | `IsGet.Item_Ocarina_Fairy` |
| `OcarinaOfTime` | Ocarina of Time | `IsGet.Item_Ocarina_Time` |
| `WeirdEgg` | Weird Egg | `IsGet.Item_WeirdEgg` |
| `ZeldasLetter` | Zelda's Letter | `IsGet.Item_ZeldaLetter` |
| `GerudoCard` | Gerudo Membership Card | `IsGet.Item_Token_Gerudo` |
| `ClaimCheck` | Claim Check | `IsGet.Item_ClaimCheck` |
| `KeatonMask` | Keaton Mask | `IsGet.Armor_Child_Mask_Keaton` |
| `SkullMask` | Skull Mask | `IsGet.Armor_Child_Mask_Skull` |
| `SpookyMask` | Spooky Mask | `IsGet.Armor_Child_Mask_Spooky` |
| `BunnyHood` | Bunny Hood | `IsGet.Armor_Child_Mask_Bunny` |
| `MaskOfTruth` | Mask of Truth | `IsGet.Armor_Child_Mask_Truth` |
| `KeatonHeld` | Keaton Mask (in hand, can be turned in) | `IsGet.Armor_Child_Mask_Keaton AND PouchData.Armor_Child_Mask_Keaton.StockNum = 1` |
| `SkullHeld` | Skull Mask (in hand, can be turned in) | `IsGet.Armor_Child_Mask_Skull AND PouchData.Armor_Child_Mask_Skull.StockNum = 1` |
| `SpookyHeld` | Spooky Mask (in hand, can be turned in) | `IsGet.Armor_Child_Mask_Spooky AND PouchData.Armor_Child_Mask_Spooky.StockNum = 1` |
| `BunnyHeld` | Bunny Hood (in hand, can be sold) | `IsGet.Armor_Child_Mask_Bunny AND PouchData.Armor_Child_Mask_Bunny.StockNum = 1` |
| `KeatonSold` | Keaton Mask sold | `IsGet.Armor_Child_Mask_Keaton AND PouchData.Armor_Child_Mask_Keaton.StockNum = 0` |
| `SkullSold` | Skull Mask sold | `IsGet.Armor_Child_Mask_Skull AND PouchData.Armor_Child_Mask_Skull.StockNum = 0` |
| `SpookySold` | Spooky Mask sold | `IsGet.Armor_Child_Mask_Spooky AND PouchData.Armor_Child_Mask_Spooky.StockNum = 0` |
| `BunnySold` | Bunny Hood sold | `IsGet.Armor_Child_Mask_Bunny AND PouchData.Armor_Child_Mask_Bunny.StockNum = 0` |
| `GoronBombBagDone` | the rolling Goron's prize | `GoronCity_GetBombBag_fromGoron006` |
| `BowlingPrizeDone` | the Bombchu Bowling prize | `MiniGame_BombchuBowling_ClearFirstTime` |
| `TheaterSkullDone` | the Deku Theater (Skull Mask) | `LostWood_ScrubForestStage_SkullMaskEventLaunched` |
| `TheaterTruthDone` | the Deku Theater (Mask of Truth) | `LostWood_ScrubForestStage_TrueMaskEventLaunched` |
| `HorsebackArcheryQuiverDone` | the horseback archery quiver | `MiniGame_HorseBackArchery_Get_Quiver` |
| `LostWoodsStickScrubDone` | the Lost Woods stick scrub | `LostWood_Enemy_Scrub_Business_DekuStickPouch_01` |
| `LostWoodsNutScrubDone` | the Lost Woods grotto scrub | `Lostwood_Enemy_Scrub_Business_DekuNutsPouch_01` |
| `MarketGalleryDone` | the Market shooting gallery prize | `MiniGame_HitTarget_HrlCity_Get_BulletBag` |
| `KakGalleryDone` | the Kakariko shooting gallery prize | `MiniGame_HitTarget_Kakariko_Get_Quiver` |
| `Song_ZeldasLullaby` | Zelda's Lullaby | `IsGet.Item_Melody_ZeldaLullaby` |
| `Song_EponasSong` | Epona's Song | `IsGet.Item_Melody_EponaSong` |
| `Song_SariasSong` | Saria's Song | `IsGet.Item_Melody_SariaSong` |
| `Song_SunsSong` | Sun's Song | `IsGet.Item_Melody_SunSong` |
| `Song_SongOfTime` | Song of Time | `IsGet.Item_Melody_TimeSong` |
| `Song_SongOfStorms` | Song of Storms | `IsGet.Item_Melody_StormSong` |
| `Song_Minuet` | Minuet of Forest | `IsGet.Item_Melody_ForestMinuet` |
| `Song_Bolero` | Bolero of Fire | `IsGet.Item_Melody_FireBolero` |
| `Song_Serenade` | Serenade of Water | `IsGet.Item_Melody_WaterSerenade` |
| `Song_Requiem` | Requiem of Spirit | `IsGet.Item_Melody_SpiritRequiem` |
| `Song_Nocturne` | Nocturne of Shadow | `IsGet.Item_Melody_ShadowNocturne` |
| `Song_Prelude` | Prelude of Light | `IsGet.Item_Melody_LightPrelude` |
| `Song_Scarecrow` | Scarecrow's Song | `IsGet.Item_Melody_ScarecrowSong` |
| `KokirisEmerald` | Kokiri's Emerald | `IsGet.Item_Stone_Forest` |
| `GoronsRuby` | Goron's Ruby | `IsGet.Item_Stone_Fire` |
| `ZorasSapphire` | Zora's Sapphire | `IsGet.Item_Stone_Water` |
| `ForestMedallion` | Forest Medallion | `IsGet.Item_Medal_Forest` |
| `FireMedallion` | Fire Medallion | `IsGet.Item_Medal_Fire` |
| `WaterMedallion` | Water Medallion | `IsGet.Item_Medal_Water` |
| `ShadowMedallion` | Shadow Medallion | `IsGet.Item_Medal_Shadow` |
| `SpiritMedallion` | Spirit Medallion | `IsGet.Item_Medal_Spirit` |
| `LightMedallion` | Light Medallion | `IsGet.Item_Medal_Light` |
| `DekuTreeCleared` | the Great Deku Tree cleared | `HavePlayedEvent.Dm_Deku_BossOut` |
| `WaterTempleCleared` | the Water Temple cleared | `HavePlayedEvent.Dm_WaterTemple_BossOut` |
| `KingZoraMoved` | King Zora moved (show him Ruto's Letter) | `IsGet.Item_Stone_Water OR HavePlayedEvent.Dm_InsideJabu_Jabu_BossIn` |
| `EponaOwned` | Epona | `Step_Get_Epona in [AfterWonGambleRace, Complete]` |
| `WellDrained` | Kakariko's well drained | `0x7A5B9537 in [step03, BeforeBossRoom, step04, step05, Complete]` |
| `TalonAwake` | Talon woken up | `Talon_AfterWakeUp` |
| `BulletBagMedium` | Bigger Deku Seed Bag | `IsGet.Item_BulletBag_Medium` |
| `BulletBagLarge` | Biggest Deku Seed Bag | `IsGet.Item_BulletBag_Large` |
| `BombBagMedium` | Bigger Bomb Bag | `IsGet.Item_BombBag_Medium` |
| `BombBagLarge` | Biggest Bomb Bag | `IsGet.Item_BombBag_Large` |
| `QuiverMedium` | Bigger Quiver | `IsGet.Item_Quiver_Medium` |
| `QuiverLarge` | Biggest Quiver | `IsGet.Item_Quiver_Large` |
| `StickBagMedium` | Deku Stick capacity 20 | `IsGet.Item_StickBag_Medium` |
| `StickBagLarge` | Deku Stick capacity 30 | `IsGet.Item_StickBag_Large` |
| `NutBagMedium` | Deku Nut capacity 30 | `IsGet.Item_NutBag_Medium` |
| `NutBagLarge` | Deku Nut capacity 40 | `IsGet.Item_NutBag_Large` |
| `LostWoodsTargetDone` | the Lost Woods target game | `LostWood_HitTargetOfDekuScrub_FirstClear` |
| `RutosLetter` | Ruto's Letter | `IsGet.Item_Bottle_Letter` |
| `RutoLetterHeld` | Ruto's Letter (in hand) | `Get_StoneOfWater_GetRutoLetter` |
| `RutosLetterShown` | Ruto's Letter shown | `Get_StoneOfWater_TalkedZoraAboutRutoLetter OR HavePlayedEvent.Get_StoneOfWater_JabuJabuEat` |
| `SevenCuccosReturned` | All seven Cuccos returned | `MiniGame_CatchCucco_IsCompleted OR count of 7 indexed flags >= 7` |
| `FivePoesSold` | Five Big Poes sold | `GhostShop_CouponNum >= 500` |
| `AdultWallet` | Adult's Wallet | `IsGet.Item_Wallet_Medium OR IsGet.Item_Wallet_Large` |
| `Tokens` | {n} Gold Skulltula tokens | `PouchData.Item_Token_Gold.StockNum` |

## Progressive upgrades

Tiered upgrades are offered when the tier below is owned and a source you have not used is open. A source with a `done` atom is known to be used; for the rest only the count of owned tiers is known.

| Family | Rows | Sources (condition) |
|---|---|---|
| seed_bag | `capacity#7`, `capacity#8` | the Lost Woods target game: Lost Woods, child, `Slingshot`, done `LostWoodsTargetDone`<br>the Market shooting gallery: Hyrule Castle Town, child, `Slingshot`, done `MarketGalleryDone` |
| bomb_bag | `capacity#5`, `capacity#6` | the rolling Goron in Goron City: Goron City, child, `Explosives`, done `GoronBombBagDone`<br>Bombchu Bowling: Hyrule Castle Town, child, `Bombs and GoronsRuby`, done `BowlingPrizeDone` |
| quiver | `capacity#9`, `capacity#10` | the Kakariko shooting gallery: Kakariko Village, adult, `Bow`, done `KakGalleryDone`<br>horseback archery at Gerudo Fortress: Gerudo Fortress, adult, `GerudoCard and Epona and Bow`, done `HorsebackArcheryQuiverDone` |
| sticks | `capacity#11`, `capacity#12` | the Lost Woods scrub: Lost Woods, child, `StunScrub`, done `LostWoodsStickScrubDone`<br>the Deku Theater (Skull Mask): Lost Woods, child, `SkullMask`, done `TheaterSkullDone` |
| nuts | `capacity#13`, `capacity#14` | the Lost Woods grotto scrub: Lost Woods, child, `StunScrub and BlastOrSmash`, done `LostWoodsNutScrubDone`<br>the Deku Theater (Mask of Truth): Lost Woods, child, `MaskOfTruth`, done `TheaterTruthDone` |

## Checks

One table per category. `Id` is the category and number used in the data file; `Needs` is the check's own condition (the category condition is added where it applies). Age `any` means both ages can do it. Confidence is in the JSON for each check; a trailing `?` below marks `guess`, `!` marks `confirmed`.


### Magic bean patches (10)

| Id | Name | Region | Age | Needs | Night | Note |
|---|---|---|---|---|---|---|
| magic_beans_planted#1 | Zora's River (by the bean seller) | Zora's River | child | `BeanInPouch` |  |  |
| magic_beans_planted#2 | Kokiri Forest (by the shop) | Kokiri Forest | child | `BeanInPouch` |  |  |
| magic_beans_planted#3 | Graveyard (northwest corner) | Graveyard | child | `BeanInPouch` |  |  |
| magic_beans_planted#4 | Death Mountain Trail (Dodongo's rock) | Death Mountain Trail | child | `BeanInPouch and (GoronsBracelet or Explosives)` |  | The soil is behind the boulder in front of Dodongo's Cavern. |
| magic_beans_planted#5 | Lost Woods (by the Skull Kid) | Lost Woods | child | `BeanInPouch` |  |  |
| magic_beans_planted#6 | Lost Woods (by the Deku Theater) | Lost Woods | child | `BeanInPouch` |  |  |
| magic_beans_planted#7 | Lake Hylia (by the laboratory) | Lake Hylia | child | `BeanInPouch` |  |  |
| magic_beans_planted#8 | Gerudo Valley (below the second bridge) | Gerudo Valley | child | `BeanInPouch` |  |  |
| magic_beans_planted#9 | Death Mountain Crater (Bolero of Fire) | Death Mountain Crater | child | `BeanInPouch and Bolero` |  |  |
| magic_beans_planted#10 | Desert Colossus (Spirit Temple) | Desert Colossus | child | `BeanInPouch and Requiem` |  |  |

### Heart pieces (36)

| Id | Name | Region | Age | Needs | Night | Note |
|---|---|---|---|---|---|---|
| heart_pieces#1 | Kakariko Village | Kakariko Village | any | `child or Hookshot` |  |  |
| heart_pieces#2 | Graveyard | Graveyard | child | `MetZelda` | yes |  |
| heart_pieces#3 | Lon Lon Ranch | Lon Lon Ranch | child | `true` |  |  |
| heart_pieces#4 | Gerudo Valley | Gerudo Valley | any | `child or Longshot` |  |  |
| heart_pieces#5 | Gerudo Valley | Gerudo Valley | any | `true` |  |  |
| heart_pieces#6 | Lake Hylia | Lake Hylia | child | `true` |  |  |
| heart_pieces#7 | Hyrule Castle Town | Hyrule Castle Town | child | `MetZelda` | yes |  |
| heart_pieces#8 | Lost Woods | Lost Woods | child | `Ocarina` |  |  |
| heart_pieces#9 | Lost Woods | Lost Woods | child | `SariasSong` |  |  |
| heart_pieces#10 | Goron City | Goron City | child | `(Bombs or Strength1) and (Sticks or DinsFire)` |  |  |
| heart_pieces#11 | Death Mountain Crater | Death Mountain Crater | any | `child or GoronTunic` |  | A child can grab it before the heat gets too much; as adult, wear the Goron Tunic. No Hookshot needed. |
| heart_pieces#12 | Kakariko Village | Kakariko Village | any | `(child and DinsFireItem and BlastOrSmash) or (adult and Hookshot)` |  | Child: the owl at the Death Mountain summit drops you on Impa's roof, but only once you have Din's Fire. Adult: Hookshot. |
| heart_pieces#13 | Hyrule Castle Town | Hyrule Castle Town | child | `Bombs and GoronsRuby` |  | The Bombchu Bowling Alley opens only after King Dodongo. |
| heart_pieces#14 | Zora's River | Zora's River | any | `child or HoverBoots` |  |  |
| heart_pieces#15 | Zora's River | Zora's River | any | `child or HoverBoots` |  |  |
| heart_pieces#16 | Zora's Domain | Zora's Domain | child | `Sticks` |  |  |
| heart_pieces#17 | Graveyard | Graveyard | adult | `BeanPlanted_Graveyard or Longshot` |  |  |
| heart_pieces#18 | Kakariko Village | Kakariko Village | any | `(child and Boomerang) or (adult and SongOfTime)` |  | Child: the Boomerang. Adult: through Dampé's grave (Song of Time). |
| heart_pieces#19 | Graveyard | Graveyard | adult | `true` |  |  |
| heart_pieces#20 | Kakariko Village | Kakariko Village | any | `Tokens>=50` |  |  |
| heart_pieces#21 | Lake Hylia | Lake Hylia | adult | `BeanPlanted_LakeHylia or (ScarecrowSong and Hookshot)` |  |  |
| heart_pieces#22 | Lake Hylia | Lake Hylia | any | `GoldenScale` |  |  |
| heart_pieces#23 | Death Mountain Trail | Death Mountain Trail | adult | `BeanPlanted_DeathMountainTrail` |  | The soil is behind the Dodongo's Cavern boulder, which the bracelet's bomb flower opens. |
| heart_pieces#24 | Death Mountain Crater | Death Mountain Crater | adult | `Bolero and BeanPlanted_DeathMountainCrater` |  |  |
| heart_pieces#25 | Zora's Fountain | Zora's Fountain | adult | `true` |  |  |
| heart_pieces#26 | Zora's Fountain | Zora's Fountain | adult | `IronBoots and ZoraTunic` |  |  |
| heart_pieces#27 | Zora's River | Zora's River | child | `SongOfStorms` |  |  |
| heart_pieces#28 | Zora's River | Zora's River | child | `FrogSongs` |  |  |
| heart_pieces#29 | Hyrule Castle Town | Hyrule Castle Town | child | `Lens and MetZelda` | yes |  |
| heart_pieces#30 | Gerudo Fortress | Gerudo Fortress | adult | `HoverBoots or (ScarecrowSong and Hookshot) or Longshot` |  |  |
| heart_pieces#31 | Gerudo Fortress | Gerudo Fortress | adult | `Epona and Bow and GerudoCard` |  |  |
| heart_pieces#32 | Desert Colossus | Desert Colossus | adult | `Requiem and BeanPlanted_DesertColossus` |  |  |
| heart_pieces#33 | Graveyard | Graveyard | any | `adult or MetZelda` |  | No Sun's Song in the remake. As a child the grave can only be pulled at night. |
| heart_pieces#34 | Hyrule Field | Hyrule Field | child | `MasterSword and Explosives and StunScrub` |  | Read the password on the Fairy Note by the hole as adult, then buy it as a child for 100 Rupees. |
| heart_pieces#35 | Hyrule Field (near Gerudo Valley) | Hyrule Field | child | `MasterSword` |  | Read the Fairy Note as adult first; the chest is opened as a child. |
| heart_pieces#36 | Death Mountain Crater | Death Mountain Crater | child | `StunScrub` |  | The scrub sells it for 100 Rupees (the starting wallet holds 200). |

### Heart containers (8)

| Id | Name | Region | Age | Needs | Night | Note |
|---|---|---|---|---|---|---|
| heart_containers#1 | Heart Container (Gohma) | Great Deku Tree | child | `Slingshot` |  |  |
| heart_containers#2 | Heart Container (King Dodongo) | Dodongo's Cavern | child | `DodongoDone` |  |  |
| heart_containers#3 | Heart Container (Barinade) | Lord Jabu-Jabu's Belly | child | `Boomerang` |  |  |
| heart_containers#4 | Heart Container (Phantom Ganon) | Forest Temple | adult | `ForestDone` |  |  |
| heart_containers#5 | Heart Container (Volvagia) | Fire Temple | adult | `FireDone` |  |  |
| heart_containers#6 | Heart Container (Morpha) | Water Temple | adult | `WaterDone` |  |  |
| heart_containers#7 | Heart Container (Bongo) | Shadow Temple | adult | `ShadowDone` |  |  |
| heart_containers#8 | Heart Container (Twinrova) | Spirit Temple | adult | `SpiritDone` |  |  |

### Gold Skulltulas (100)

| Id | Name | Region | Age | Needs | Night | Note |
|---|---|---|---|---|---|---|
| gold_skulltulas#1 | Great Deku Tree | Great Deku Tree | child | `KillSkulltula` |  |  |
| gold_skulltulas#2 | Great Deku Tree | Great Deku Tree | child | `(KillSkulltula) and (Slingshot or Boomerang or DinsFire)` |  |  |
| gold_skulltulas#3 | Great Deku Tree | Great Deku Tree | child | `KillSkulltula` |  |  |
| gold_skulltulas#4 | Great Deku Tree | Great Deku Tree | child | `(KillSkulltula) and (Sticks_or_Fire)` |  | Burn the web. In the remake no Deku Tree Skulltula needs bombs, and all of them can be collected on the first visit. |
| gold_skulltulas#5 | Hyrule Castle Town | Hyrule Castle Town | child | `KillSkulltula` |  |  |
| gold_skulltulas#6 | Hyrule Castle | Hyrule Castle | child | `KillSkulltula` |  |  |
| gold_skulltulas#7 | Kakariko Village | Kakariko Village | child | `(KillSkulltula) and (MetZelda)` | yes |  |
| gold_skulltulas#8 | Kakariko Village | Kakariko Village | child | `(KillSkulltula) and (MetZelda)` | yes |  |
| gold_skulltulas#9 | Kakariko Village | Kakariko Village | child | `(KillSkulltula) and (MetZelda)` | yes |  |
| gold_skulltulas#10 | Kakariko Village | Kakariko Village | child | `(KillSkulltula) and (MetZelda and (Slingshot or Bombchus))` | yes |  |
| gold_skulltulas#11 | Graveyard | Graveyard | child | `(KillSkulltula) and (Bugs)` |  |  |
| gold_skulltulas#12 | Kakariko Village | Kakariko Village | child | `(KillSkulltula) and (MetZelda)` | yes |  |
| gold_skulltulas#13 | Lon Lon Ranch | Lon Lon Ranch | child | `KillSkulltula` |  |  |
| gold_skulltulas#14 | Lake Hylia | Lake Hylia | child | `(KillSkulltula) and (Bugs)` |  |  |
| gold_skulltulas#15 | Gerudo Valley | Gerudo Valley | child | `(KillSkulltula) and (Bugs)` |  |  |
| gold_skulltulas#16 | Kokiri Forest | Kokiri Forest | child | `(KillSkulltula) and (MetZelda)` | yes |  |
| gold_skulltulas#17 | Lost Woods | Lost Woods | child | `(KillSkulltula) and (Bugs)` |  |  |
| gold_skulltulas#18 | Lost Woods | Lost Woods | child | `(KillSkulltula) and (Bugs)` |  |  |
| gold_skulltulas#19 | Kokiri Forest | Kokiri Forest | child | `(KillSkulltula) and (Bugs)` |  |  |
| gold_skulltulas#20 | Death Mountain Trail | Death Mountain Trail | child | `(KillSkulltula) and (Bugs and (Strength1 or Explosives))` |  | The soil is behind the boulder that the bracelet's bomb flower opens. |
| gold_skulltulas#21 | Dodongo's Cavern | Dodongo's Cavern | any | `(KillSkulltula) and (Projectile)` |  |  |
| gold_skulltulas#22 | Dodongo's Cavern | Dodongo's Cavern | any | `(KillSkulltula) and (Explosives)` |  |  |
| gold_skulltulas#23 | Dodongo's Cavern | Dodongo's Cavern | any | `(KillSkulltula) and (Explosives)` |  |  |
| gold_skulltulas#24 | Dodongo's Cavern | Dodongo's Cavern | any | `(KillSkulltula) and (Explosives)` |  |  |
| gold_skulltulas#25 | Death Mountain Crater | Death Mountain Crater | child | `KillSkulltula` |  |  |
| gold_skulltulas#26 | Death Mountain Trail | Death Mountain Trail | any | `(KillSkulltula) and (BlastOrSmash)` |  |  |
| gold_skulltulas#27 | Goron City | Goron City | child | `(KillSkulltula) and (Explosives)` |  |  |
| gold_skulltulas#28 | Zora's River | Zora's River | child | `(KillSkulltula) and (Bugs)` |  |  |
| gold_skulltulas#29 | Zora's River | Zora's River | child | `(KillSkulltula) and (MetZelda and (Slingshot or Boomerang))` | yes |  |
| gold_skulltulas#30 | Zora's Fountain | Zora's Fountain | child | `KillSkulltula` |  |  |
| gold_skulltulas#31 | Lord Jabu-Jabu's Belly | Lord Jabu-Jabu's Belly | child | `KillSkulltula` |  |  |
| gold_skulltulas#32 | Lord Jabu-Jabu's Belly | Lord Jabu-Jabu's Belly | child | `(KillSkulltula) and (Boomerang)` |  |  |
| gold_skulltulas#33 | Lord Jabu-Jabu's Belly | Lord Jabu-Jabu's Belly | child | `(KillSkulltula) and (Boomerang)` |  |  |
| gold_skulltulas#34 | Lord Jabu-Jabu's Belly | Lord Jabu-Jabu's Belly | child | `KillSkulltula` |  |  |
| gold_skulltulas#35 | Zora's Fountain | Zora's Fountain | child | `(KillSkulltula) and (MetZelda and Boomerang)` | yes |  |
| gold_skulltulas#36 | Lake Hylia | Lake Hylia | child | `(KillSkulltula) and (MetZelda and Boomerang)` | yes |  |
| gold_skulltulas#37 | Lon Lon Ranch | Lon Lon Ranch | child | `(KillSkulltula) and (MetZelda and Boomerang)` | yes | Out of reach on the house wall: the Boomerang brings the token back. |
| gold_skulltulas#38 | Lon Lon Ranch | Lon Lon Ranch | any | `(KillSkulltula) and ((child and Boomerang and MetZelda) or (adult and Hookshot))` | yes |  |
| gold_skulltulas#39 | Hyrule Field | Hyrule Field | any | `(KillSkulltula) and (Explosives and RangedGrab)` |  |  |
| gold_skulltulas#40 | Gerudo Valley | Gerudo Valley | child | `(KillSkulltula) and (MetZelda and Boomerang)` | yes |  |
| gold_skulltulas#41 | Graveyard | Graveyard | any | `(KillSkulltula) and (MetZelda and Boomerang)` | yes |  |
| gold_skulltulas#42 | Hyrule Field | Hyrule Field | any | `KillSkulltula` |  |  |
| gold_skulltulas#43 | Hyrule Castle (outside Ganon's Castle) | Hyrule Castle | adult | `(KillSkulltula) and (Hookshot)` |  |  |
| gold_skulltulas#44 | Kokiri Forest | Kokiri Forest | adult | `(KillSkulltula) and (Hookshot)` | yes |  |
| gold_skulltulas#45 | Lost Woods | Lost Woods | adult | `(KillSkulltula) and (BeanPlanted_LostWoodsTheater)` | yes |  |
| gold_skulltulas#46 | Sacred Forest Meadow | Sacred Forest Meadow | adult | `(KillSkulltula) and (Hookshot)` | yes |  |
| gold_skulltulas#47 | Forest Temple | Forest Temple | adult | `KillSkulltula` |  |  |
| gold_skulltulas#48 | Forest Temple | Forest Temple | adult | `(KillSkulltula) and (Hookshot)` |  |  |
| gold_skulltulas#49 | Forest Temple | Forest Temple | adult | `(KillSkulltula) and (Hookshot)` |  |  |
| gold_skulltulas#50 | Forest Temple | Forest Temple | adult | `(KillSkulltula) and (Bow)` |  |  |
| gold_skulltulas#51 | Forest Temple | Forest Temple | adult | `(KillSkulltula) and (ScarecrowSong and Hookshot)` |  |  |
| gold_skulltulas#52 | Dodongo's Cavern | Dodongo's Cavern | adult | `(KillSkulltula) and ((ScarecrowSong and Hookshot) or Longshot)` |  |  |
| gold_skulltulas#53 | Goron City | Goron City | adult | `(KillSkulltula) and (Hookshot)` |  |  |
| gold_skulltulas#54 | Death Mountain Crater | Death Mountain Crater | child | `(KillSkulltula) and (Bugs and Bolero)` |  |  |
| gold_skulltulas#55 | Fire Temple | Fire Temple | adult | `(KillSkulltula) and (SongOfTime)` |  |  |
| gold_skulltulas#56 | Fire Temple | Fire Temple | adult | `(KillSkulltula) and (Explosives and Strength1)` |  |  |
| gold_skulltulas#57 | Fire Temple | Fire Temple | adult | `(KillSkulltula) and (Hammer and Explosives and Strength1)` |  |  |
| gold_skulltulas#58 | Fire Temple | Fire Temple | adult | `(KillSkulltula) and (Strength1 and ScarecrowSong and Hookshot)` |  |  |
| gold_skulltulas#59 | Fire Temple | Fire Temple | adult | `(KillSkulltula) and (Strength1 and ScarecrowSong and Hookshot)` |  |  |
| gold_skulltulas#60 | Death Mountain Trail | Death Mountain Trail | adult | `(KillSkulltula) and (Hammer)` | yes |  |
| gold_skulltulas#61 | Death Mountain Trail | Death Mountain Trail | adult | `(KillSkulltula) and (Hammer)` | yes |  |
| gold_skulltulas#62 | Zora's River | Zora's River | adult | `(KillSkulltula) and (Hookshot)` | yes |  |
| gold_skulltulas#63 | Zora's Domain | Zora's Domain | adult | `(KillSkulltula) and (Hookshot)` | yes |  |
| gold_skulltulas#64 | Ice Cavern | Ice Cavern | adult | `(KillSkulltula) and (Hookshot)` |  |  |
| gold_skulltulas#65 | Ice Cavern | Ice Cavern | adult | `(KillSkulltula) and (Bottle and Hookshot)` |  |  |
| gold_skulltulas#66 | Ice Cavern | Ice Cavern | adult | `(KillSkulltula) and (Bottle and Hookshot)` |  |  |
| gold_skulltulas#67 | Gerudo Valley | Gerudo Valley | adult | `(KillSkulltula) and (Hookshot)` | yes |  |
| gold_skulltulas#68 | Lake Hylia (Lakeside Laboratory) | Lake Hylia | adult | `(KillSkulltula) and (IronBoots and Hookshot)` |  |  |
| gold_skulltulas#69 | Water Temple | Water Temple | adult | `(KillSkulltula) and (WaterTempleGear and ZeldasLullaby and Longshot)` |  |  |
| gold_skulltulas#70 | Water Temple | Water Temple | adult | `(KillSkulltula) and (WaterTempleGear and ZeldasLullaby and Longshot)` |  |  |
| gold_skulltulas#71 | Water Temple | Water Temple | adult | `(KillSkulltula) and (WaterTempleGear and ZeldasLullaby and Longshot and Explosives and Strength1)` |  |  |
| gold_skulltulas#72 | Water Temple | Water Temple | adult | `(KillSkulltula) and (WaterTempleGear and ZeldasLullaby)` |  |  |
| gold_skulltulas#73 | Water Temple | Water Temple | adult | `(KillSkulltula) and (WaterTempleGear and ZeldasLullaby and Explosives)` |  |  |
| gold_skulltulas#74 | Lake Hylia | Lake Hylia | adult | `(KillSkulltula) and (Longshot)` | yes |  |
| gold_skulltulas#75 | Hyrule Castle | Hyrule Castle | child | `(KillSkulltula) and (SongOfStorms and Explosives and Boomerang)` |  |  |
| gold_skulltulas#76 | Bottom of the Well | Bottom of the Well | child | `(KillSkulltula) and (Lens and Boomerang)` |  |  |
| gold_skulltulas#77 | Bottom of the Well | Bottom of the Well | child | `(KillSkulltula) and (Lens and Boomerang)` |  |  |
| gold_skulltulas#78 | Bottom of the Well | Bottom of the Well | child | `(KillSkulltula) and (Lens and Boomerang)` |  |  |
| gold_skulltulas#79 | Shadow Temple | Shadow Temple | adult | `(KillSkulltula) and (ShadowTempleGear)` |  |  |
| gold_skulltulas#80 | Shadow Temple | Shadow Temple | adult | `(KillSkulltula) and (ShadowTempleGear)` |  |  |
| gold_skulltulas#81 | Shadow Temple | Shadow Temple | adult | `(KillSkulltula) and (ShadowTempleGear and Longshot)` |  |  |
| gold_skulltulas#82 | Shadow Temple | Shadow Temple | adult | `(KillSkulltula) and (ShadowTempleGear and ScarecrowSong and Longshot)` |  |  |
| gold_skulltulas#83 | Shadow Temple | Shadow Temple | adult | `(KillSkulltula) and (ShadowTempleGear and ZeldasLullaby and Bombs)` |  |  |
| gold_skulltulas#84 | Gerudo Valley | Gerudo Valley | adult | `(KillSkulltula) and (Hookshot)` | yes |  |
| gold_skulltulas#85 | Gerudo Fortress | Gerudo Fortress | adult | `(KillSkulltula) and (Hookshot)` | yes |  |
| gold_skulltulas#86 | Haunted Wasteland (Mirage Desert) | Haunted Wasteland | adult | `(KillSkulltula) and (Hookshot)` |  |  |
| gold_skulltulas#87 | Desert Colossus | Desert Colossus | any | `(KillSkulltula) and ((adult and Longshot) or (child and Boomerang and MetZelda))` | yes |  |
| gold_skulltulas#88 | Desert Colossus | Desert Colossus | child | `(KillSkulltula) and (Bugs)` |  |  |
| gold_skulltulas#89 | Gerudo Fortress | Gerudo Fortress | adult | `(KillSkulltula) and (Hookshot and GerudoCard)` | yes |  |
| gold_skulltulas#90 | Desert Colossus | Desert Colossus | adult | `(KillSkulltula) and (BeanPlanted_DesertColossus or Longshot)` | yes |  |
| gold_skulltulas#91 | Spirit Temple | Spirit Temple | child | `(KillSkulltula) and (Boomerang)` |  |  |
| gold_skulltulas#92 | Spirit Temple | Spirit Temple | any | `(KillSkulltula) and ((child and Boomerang and Explosives) or (adult and SpiritAdultSide))` |  |  |
| gold_skulltulas#93 | Spirit Temple | Spirit Temple | any | `(KillSkulltula) and ((child and Explosives) or (adult and SpiritAdultSide))` |  |  |
| gold_skulltulas#94 | Spirit Temple | Spirit Temple | adult | `(KillSkulltula) and (SpiritAdultSide and SongOfTime)` |  |  |
| gold_skulltulas#95 | Spirit Temple | Spirit Temple | adult | `(KillSkulltula) and (SpiritAdultSide and ScarecrowSong and Longshot)` |  |  |
| gold_skulltulas#96 | Kakariko Village | Kakariko Village | adult | `(KillSkulltula) and (Hookshot)` | yes |  |
| gold_skulltulas#97 | Zora's River | Zora's River | adult | `(KillSkulltula) and (Hookshot)` | yes |  |
| gold_skulltulas#98 | Lake Hylia | Lake Hylia | child | `KillSkulltula` |  |  |
| gold_skulltulas#99 | Hyrule Field | Hyrule Field | adult | `(KillSkulltula) and (Explosives and MasterSword)` |  | Kill the Skulltula in the marsh grotto as a child; as adult, break the crate for the token. |
| gold_skulltulas#100 | Zora's Fountain | Zora's Fountain | adult | `(KillSkulltula) and (Strength2 and Lens and Hookshot)` | yes |  |

### Songs (13)

| Id | Name | Region | Age | Needs | Night | Note |
|---|---|---|---|---|---|---|
| songs#1 | Zelda's Lullaby | Hyrule Castle | child | `WeirdEgg` |  |  |
| songs#2 | Sun's Song | Graveyard | any | `ZeldasLullaby` |  |  |
| songs#3 | Epona's Song | Lon Lon Ranch | child | `Ocarina and TalonAwake` |  | Talon has to be back at the ranch first: get the Weird Egg from Malon at Hyrule Castle, let it hatch, and wake Talon there with the Cucco. |
| songs#4 | Saria's Song | Sacred Forest Meadow | child | `ZeldasLullaby` |  |  |
| songs#5 | Song of Time | Hyrule Field | child | `AllStones` |  |  |
| songs#6 | Song of Storms | Kakariko Village | adult | `Ocarina` |  |  |
| songs#7 | Minuet of Forest | Sacred Forest Meadow | adult | `true` |  |  |
| songs#8 | Prelude of Light | Temple of Time | adult | `ForestMedallion` |  |  |
| songs#9 | Bolero of Fire | Death Mountain Crater | adult | `Hookshot or HoverBoots` |  |  |
| songs#10 | Serenade of Water | Ice Cavern | adult | `Bottle` |  |  |
| songs#11 | Nocturne of Shadow | Kakariko Village | adult | `ForestMedallion and FireMedallion and WaterMedallion` |  |  |
| songs#12 | Requiem of Spirit | Desert Colossus | adult | `true` |  |  |
| songs#13 | Scarecrow's Song | Lake Hylia | adult | `Ocarina` |  |  |

### Equipment (12)

| Id | Name | Region | Age | Needs | Night | Note |
|---|---|---|---|---|---|---|
| equipment#1 | Kokiri Sword | Kokiri Forest | child | `true` |  |  |
| equipment#2 | Master Sword | Temple of Time | child | `AllStones and SongOfTime` |  |  |
| equipment#3 | Giant's Knife | Goron City | adult | `AdultWallet` |  |  |
| equipment#4 | Biggoron's Sword | Death Mountain Trail | adult | `ClaimCheck` |  |  |
| equipment#5 | Deku Shield | Kokiri Forest | child | `true` |  |  |
| equipment#6 | Hylian Shield | Hyrule Castle Town | any | `true` |  |  |
| equipment#7 | Mirror Shield | Spirit Temple | adult | `SpiritAdultSide` |  |  |
| equipment#8 | Kokiri Tunic (Hero's Clothes) | Kokiri Forest | any | `true` |  |  |
| equipment#9 | Goron Tunic | Goron City | adult | `Explosives or Bow or Strength1` |  |  |
| equipment#10 | Zora Tunic | Zora's Domain | adult | `Bottle and KingZoraMoved` |  |  |
| equipment#11 | Iron Boots | Ice Cavern | adult | `Bottle` |  |  |
| equipment#12 | Hover Boots | Shadow Temple | adult | `Lens` |  |  |

### Items (27)

| Id | Name | Region | Age | Needs | Night | Note |
|---|---|---|---|---|---|---|
| items#1 | Fairy Slingshot | Great Deku Tree | child | `true` |  |  |
| items#2 | Fairy Bow | Forest Temple | adult | `Hookshot and Strength1` |  |  |
| items#3 | Fire Arrow | Lake Hylia | adult | `Bow and WaterTempleCleared` |  |  |
| items#4 | Ice Arrow | Gerudo Training Ground | adult | `GtgGear` |  |  |
| items#5 | Light Arrow | Temple of Time | adult | `ShadowMedallion and SpiritMedallion` |  |  |
| items#6 | Boomerang | Lord Jabu-Jabu's Belly | child | `true` |  |  |
| items#7 | Hookshot | Graveyard | adult | `true` |  |  |
| items#8 | Longshot | Water Temple | adult | `WaterTempleGear and ZeldasLullaby` |  |  |
| items#9 | Megaton Hammer | Fire Temple | adult | `Strength1 and Explosives` |  |  |
| items#10 | Goron's Bracelet | Goron City | child | `ZeldasLullaby and SariasSong` |  | Zelda's Lullaby opens Darunia's door; he gives the bracelet after you play Saria's Song. |
| items#11 | Silver Gauntlets | Spirit Temple | child | `true` |  |  |
| items#12 | Golden Gauntlets | Ganon's Castle | adult | `Lens and (Longshot or Bow)` |  |  |
| items#13 | Bomb Bag | Dodongo's Cavern | child | `Strength1 and Slingshot` |  |  |
| items#14 | Bombchus | Hyrule Castle Town | child | `GoronsRuby and MetZelda` | yes | The Bombchu Shop opens at night, after King Dodongo. |
| items#15 | Deku Sticks | Kokiri Forest | any | `true` |  |  |
| items#16 | Deku Nuts | Kokiri Forest | any | `true` |  |  |
| items#17 | Din's Fire | Death Mountain Trail | any | `ZeldasLullaby and BlastOrSmash` |  |  |
| items#18 | Farore's Wind | Zora's Fountain | any | `ZeldasLullaby and Explosives and DinsFireItem` |  |  |
| items#19 | Nayru's Love | Desert Colossus | any | `ZeldasLullaby and BlastOrSmash and DinsFireItem and AdultWallet` |  |  |
| items#20 | Double Magic | Death Mountain Crater | adult | `ZeldasLullaby and Hammer and DinsFireItem` |  |  |
| items#21 | Lenses of Truth | Bottom of the Well | child | `ChildWeapon` |  |  |
| items#22 | Silver Scale | Zora's Domain | child | `true` |  |  |
| items#23 | Golden Scale | Lake Hylia | adult | `true` |  |  |
| items#24 | Echo Gem | Kakariko Village | any | `Tokens>=20` |  |  |
| items#25 | Fairy Ocarina | Kokiri Forest | child | `DekuTreeCleared` |  |  |
| items#26 | Ocarina of Time | Hyrule Field | child | `AllStones` |  |  |
| items#27 | Magic Bean | Zora's River | child | `true` |  |  |

### Key items (1)

| Id | Name | Region | Age | Needs | Night | Note |
|---|---|---|---|---|---|---|
| key_items#1 | Gerudo Membership Card | Gerudo Fortress | adult | `true` |  |  |

### Masks (borrow rows, then sell rows) (11)

| Id | Name | Region | Age | Needs | Night | Note |
|---|---|---|---|---|---|---|
| masks#1 | Keaton Mask | Hyrule Castle Town | child | `ZeldasLetter` |  |  |
| masks#2 ! | Skull Mask | Lost Woods | child | `KeatonSold` |  | Turn in the Keaton Mask to the Kakariko gate guard to get the Skull Mask. |
| masks#3 ! | Spooky Mask | Graveyard | child | `SkullSold` |  | Turn in the Skull Mask to the Skull Kid in the Lost Woods to get the Spooky Mask. |
| masks#4 ! | Bunny Hood | Hyrule Field | child | `SpookySold` |  | Turn in the Spooky Mask to the Graveyard boy to get the Bunny Hood. |
| masks#5 ! | Mask of Truth | Hyrule Castle Town | child | `BunnySold` |  | Borrow it once the Bunny Hood is sold; the running man only buys the Bunny Hood after all three child dungeon bosses are beaten (all three Spiritual Stones). |
| masks#6 | Keaton Mask sold | Kakariko Village | child | `KeatonHeld` |  | Sell the Keaton Mask to the guard at Kakariko's gate; the shop lends the Skull Mask after. |
| masks#7 ! | Skull Mask sold | Lost Woods | child | `SkullHeld` |  | Sell the Skull Mask to the Skull Kid in the Lost Woods; the shop lends the Spooky Mask after. |
| masks#8 ! | Spooky Mask sold | Graveyard | child | `SpookyHeld` |  | Sell the Spooky Mask to the boy in the Graveyard; the shop lends the Bunny Hood after. |
| masks#9 ! | Bunny Hood sold | Hyrule Field | child | `BunnyHeld and AllStones` |  | Sell the Bunny Hood to the running man in Hyrule Field; only after all three Spiritual Stones, and the shop lends the Mask of Truth after. |
| masks#10 | Zora Mask | Hyrule Castle Town | child | `BunnySold` |  |  |
| masks#11 | Gerudo Mask | Hyrule Castle Town | child | `BunnySold` |  |  |

### Bottles (8)

| Id | Name | Region | Age | Needs | Night | Note |
|---|---|---|---|---|---|---|
| bottles#1 | Potion Shop bottle | Hyrule Castle Town | child | `true` |  | Available as soon as you reach Castle Town; no other requirement. |
| bottles#2 | Cucco Lady bottle | Kakariko Village | child | `SevenCuccosReturned` |  | The Cucco Lady gives the bottle once all seven Cuccos are back in her pen. |
| bottles#3 | Lon Lon Milk bottle (Talon) | Lon Lon Ranch | child | `TalonAwake` |  | Talon has to be back at the ranch first: get the Weird Egg from Malon at Hyrule Castle, let it hatch, and wake Talon there with the Cucco. |
| bottles#4 | Ruto's Letter bottle | Lake Hylia | child | `SilverScale and RutosLetterShown` |  | The letter has to be shown to King Zora first (in Zora's Domain). |
| bottles#5 | Poe Collector bottle | Hyrule Castle Town | adult | `Bottle and Epona and Bow and FivePoesSold` |  | The Poe Collector gives the bottle once five Big Poes are sold (500 points). |
| bottles#6 | Ruto's Letter shown to King Zora | Zora's Domain | child | `RutoLetterHeld` |  | Show Ruto's Letter to King Zora; he moves his throne to the Fountain. |
| bottles#7 | All seven Cuccos returned | Kakariko Village | child | `true` |  | Bring all seven Cuccos back to the pen at the Cucco Lady's house. |
| bottles#8 | Five Big Poes sold | Hyrule Castle Town | adult | `Bottle` |  | Sell five Big Poes to the Poe Collector (500 points); each Poe's soul is bottled and sold in the same action. |

### Great Fairies (6)

| Id | Name | Region | Age | Needs | Night | Note |
|---|---|---|---|---|---|---|
| great_fairies#1 | Death Mountain summit: Magic Meter + Din's Fire | Death Mountain Trail | any | `ZeldasLullaby and BlastOrSmash` |  |  |
| great_fairies#2 | Hyrule Castle grounds (child): Enhanced (charged) Spin Attack | Hyrule Castle | child | `ZeldasLullaby and Explosives and DinsFireItem` |  | Appears only once you have Din's Fire. 50 Rupees. |
| great_fairies#3 | Zora's Fountain: Farore's Wind | Zora's Fountain | any | `ZeldasLullaby and Explosives and DinsFireItem` |  | Appears only once you have Din's Fire. 100 Rupees. |
| great_fairies#4 | Death Mountain Crater: Double Magic | Death Mountain Crater | adult | `ZeldasLullaby and Hammer and DinsFireItem` |  | Appears only once you have Din's Fire. 200 Rupees. |
| great_fairies#5 | Desert Colossus: Nayru's Love | Desert Colossus | any | `ZeldasLullaby and BlastOrSmash and DinsFireItem and AdultWallet` |  | Appears only once you have Din's Fire. 300 Rupees: more than the starting wallet holds. |
| great_fairies#6 | Outside Ganon's Castle (adult): Double Defense (halved damage) | Hyrule Castle | adult | `ZeldasLullaby and Strength3 and DinsFireItem and AdultWallet` |  | Appears only once you have Din's Fire. 500 Rupees: needs the Adult's Wallet. |

### Capacity upgrades (14)

| Id | Name | Region | Age | Needs | Night | Note |
|---|---|---|---|---|---|---|
| capacity#1 | Kokiri Wallet | Kokiri Forest | any | `true` |  |  |
| capacity#2 | Adult's Wallet | Kakariko Village | any | `Tokens>=10` |  |  |
| capacity#3 | Giant's Wallet | Kakariko Village | any | `Tokens>=30` |  |  |
| capacity#4 | Bomb Bag | Dodongo's Cavern | child | `Strength1 and Slingshot` |  |  |
| capacity#5 | Bigger Bomb Bag | Goron City | child | `Explosives` |  |  |
| capacity#6 | Biggest Bomb Bag | Hyrule Castle Town | child | `Bombs and GoronsRuby` |  |  |
| capacity#7 | Bigger Deku Seed Bag | Lost Woods | child | `Slingshot` |  |  |
| capacity#8 | Biggest Deku Seed Bag | Hyrule Castle Town | child | `Slingshot` |  |  |
| capacity#9 | Bigger Quiver | Kakariko Village | adult | `Bow` |  |  |
| capacity#10 | Biggest Quiver | Gerudo Fortress | adult | `GerudoCard and Epona and Bow` |  |  |
| capacity#11 | Deku Stick capacity 20 | Lost Woods | child | `StunScrub` |  |  |
| capacity#12 | Deku Stick capacity 30 | Lost Woods | child | `SkullMask` |  |  |
| capacity#13 | Deku Nut capacity 30 | Sacred Forest Meadow | child | `SongOfStorms and StunScrub` |  |  |
| capacity#14 | Deku Nut capacity 40 | Lost Woods | child | `MaskOfTruth` |  |  |

### Dungeon maps and compasses (20)

| Id | Name | Region | Age | Needs | Night | Note |
|---|---|---|---|---|---|---|
| dungeon_items#1 ! | Great Deku Tree Map | Great Deku Tree | child | `true` |  |  |
| dungeon_items#2 ! | Great Deku Tree Compass | Great Deku Tree | child | `true` |  |  |
| dungeon_items#3 | Dodongo's Cavern Map | Dodongo's Cavern | child | `Explosives` |  |  |
| dungeon_items#4 | Dodongo's Cavern Compass | Dodongo's Cavern | child | `Explosives` |  |  |
| dungeon_items#5 | Lord Jabu-Jabu's Belly Map | Lord Jabu-Jabu's Belly | child | `Boomerang` |  |  |
| dungeon_items#6 | Lord Jabu-Jabu's Belly Compass | Lord Jabu-Jabu's Belly | child | `Boomerang` |  |  |
| dungeon_items#7 | Forest Temple Map | Forest Temple | adult | `true` |  |  |
| dungeon_items#8 ? | Forest Temple Compass | Forest Temple | adult | `Bow` |  |  |
| dungeon_items#9 | Fire Temple Map | Fire Temple | adult | `true` |  |  |
| dungeon_items#10 ? | Fire Temple Compass | Fire Temple | adult | `Bow` |  |  |
| dungeon_items#11 ? | Water Temple Map | Water Temple | adult | `WaterTempleGear and ZeldasLullaby` |  |  |
| dungeon_items#12 ? | Water Temple Compass | Water Temple | adult | `Hookshot and Explosives` |  |  |
| dungeon_items#13 ? | Shadow Temple Map | Shadow Temple | adult | `Hookshot and Lens` |  |  |
| dungeon_items#14 ? | Shadow Temple Compass | Shadow Temple | adult | `Hookshot and Lens and Explosives` |  |  |
| dungeon_items#15 ? | Spirit Temple Map | Spirit Temple | adult | `Sticks` |  |  |
| dungeon_items#16 ? | Spirit Temple Compass | Spirit Temple | adult | `Strength2 and Explosives and ZeldasLullaby and (Hookshot or Longshot)` |  |  |
| dungeon_items#17 | Ice Cavern Map | Ice Cavern | adult | `Bottle` |  |  |
| dungeon_items#18 | Ice Cavern Compass | Ice Cavern | adult | `Bottle` |  |  |
| dungeon_items#19 | Bottom of the Well Map | Bottom of the Well | child | `ChildWeapon` |  |  |
| dungeon_items#20 | Bottom of the Well Compass | Bottom of the Well | child | `ChildWeapon` |  |  |

### Stones and medallions (9)

| Id | Name | Region | Age | Needs | Night | Note |
|---|---|---|---|---|---|---|
| stones_medallions#1 | Kokiri's Emerald | Great Deku Tree | child | `Slingshot` |  |  |
| stones_medallions#2 | Goron's Ruby | Dodongo's Cavern | child | `DodongoDone` |  |  |
| stones_medallions#3 | Zora's Sapphire | Lord Jabu-Jabu's Belly | child | `Boomerang` |  |  |
| stones_medallions#4 | Light Medallion | Temple of Time | adult | `true` |  |  |
| stones_medallions#5 | Forest Medallion | Forest Temple | adult | `ForestDone` |  |  |
| stones_medallions#6 | Fire Medallion | Fire Temple | adult | `FireDone` |  |  |
| stones_medallions#7 | Water Medallion | Water Temple | adult | `WaterDone` |  |  |
| stones_medallions#8 | Shadow Medallion | Shadow Temple | adult | `ShadowDone` |  |  |
| stones_medallions#9 | Spirit Medallion | Spirit Temple | adult | `SpiritDone` |  |  |

### Dungeons (12)

| Id | Name | Region | Age | Needs | Night | Note |
|---|---|---|---|---|---|---|
| dungeons#1 | Great Deku Tree | Great Deku Tree | child | `Slingshot` |  |  |
| dungeons#2 | Dodongo's Cavern | Dodongo's Cavern | child | `DodongoDone` |  |  |
| dungeons#3 | Lord Jabu-Jabu's Belly | Lord Jabu-Jabu's Belly | child | `Boomerang` |  |  |
| dungeons#4 | Forest Temple | Forest Temple | adult | `ForestDone` |  |  |
| dungeons#5 | Fire Temple | Fire Temple | adult | `FireDone` |  |  |
| dungeons#6 | Ice Cavern | Ice Cavern | adult | `Bottle` |  |  |
| dungeons#7 | Water Temple | Water Temple | adult | `WaterDone` |  |  |
| dungeons#8 | Bottom of the Well | Bottom of the Well | child | `ChildWeapon` |  |  |
| dungeons#9 | Shadow Temple | Shadow Temple | adult | `ShadowDone` |  |  |
| dungeons#10 | Spirit Temple | Spirit Temple | adult | `SpiritDone` |  |  |
| dungeons#11 | Gerudo Training Ground | Gerudo Training Ground | adult | `GtgGear` |  |  |
| dungeons#12 | Ganon's Castle | Ganon's Castle | adult | `LightArrows and Lens and FireArrows` |  |  |

### Bosses (10)

| Id | Name | Region | Age | Needs | Night | Note |
|---|---|---|---|---|---|---|
| bosses#1 | Gohma | Great Deku Tree | child | `Slingshot` |  |  |
| bosses#2 | King Dodongo | Dodongo's Cavern | child | `DodongoDone` |  |  |
| bosses#3 | Barinade | Lord Jabu-Jabu's Belly | child | `Boomerang` |  |  |
| bosses#4 | Phantom Ganon | Forest Temple | adult | `ForestDone` |  |  |
| bosses#5 | Volvagia | Fire Temple | adult | `FireDone` |  |  |
| bosses#6 | Morpha | Water Temple | adult | `WaterDone` |  |  |
| bosses#7 | Bongo | Shadow Temple | adult | `ShadowDone` |  |  |
| bosses#8 | Twinrova | Spirit Temple | adult | `SpiritDone` |  |  |
| bosses#9 | Ganondorf | Ganon's Castle | adult | `LightArrows and Lens and FireArrows` |  |  |
| bosses#10 | Ganon | Ganon's Castle | adult | `LightArrows and Lens and FireArrows` |  |  |

### Mini-bosses (10)

| Id | Name | Region | Age | Needs | Night | Note |
|---|---|---|---|---|---|---|
| mini_bosses#1 | Big Octo | Lord Jabu-Jabu's Belly | child | `Boomerang` |  |  |
| mini_bosses#2 | Great Moblin | Sacred Forest Meadow | adult | `true` |  |  |
| mini_bosses#3 | Poe Sisters | Forest Temple | adult | `ForestDone` |  |  |
| mini_bosses#4 | Flare Dancer | Fire Temple | adult | `Explosives and Strength1` |  |  |
| mini_bosses#5 | White Wolfos | Ice Cavern | adult | `Bottle` |  |  |
| mini_bosses#6 | Dark Link | Water Temple | adult | `WaterTempleGear and ZeldasLullaby` |  |  |
| mini_bosses#7 | Dead Hand | Bottom of the Well | child | `ChildWeapon` |  |  |
| mini_bosses#8 | Gerudo guards (carpenter cells) | Gerudo Fortress | adult | `true` |  |  |
| mini_bosses#9 | Iron Knuckle | Spirit Temple | adult | `SpiritAdultSide` |  |  |
| mini_bosses#10 | Iron Knuckle (Nabooru) | Spirit Temple | adult | `SpiritAdultSide and MirrorShield` |  |  |

### Side quests (6)

| Id | Name | Region | Age | Needs | Night | Note |
|---|---|---|---|---|---|---|
| side_quests#1 | Malon's Friend | Lon Lon Ranch | adult | `EponasSong` |  |  |
| side_quests#2 | Happy Mask Shopkeeper | Hyrule Castle Town | child | `BunnySold or (BunnyHeld and AllStones)` |  |  |
| side_quests#3 | To the Great Fairy | Death Mountain Trail | any | `ZeldasLullaby and BlastOrSmash` |  |  |
| side_quests#4 | Stir the Scarecrow's Soul! | Lake Hylia | adult | `Ocarina` |  |  |
| side_quests#5 | From a Pocket Egg Comes… | Death Mountain Trail | adult | `ClaimCheck` |  |  |
| side_quests#6 | Broken Windmill, Dry Well | Kakariko Village | child | `SongOfStorms` |  |  |

## Magic beans

Ten patches of soft soil. A patch counts as planted when its own Bool save key is true (set when a bean is planted, never cleared). Beans owned = PouchData.Item_MagicBean.StockNum. The Gimmick_MagicBeanSoil_* flags are area-entry flags, not planted state.

| # | Patch | Age | Needs | Planted flag | Hash | Confidence |
|---|---|---|---|---|---|---|
| 1 | Zora's River (by the bean seller) | child | `BeanInPouch` | `BeanPlanted_ZoraRiver` | `0x5EEA40A6` | confirmed |
| 2 | Kokiri Forest (by the shop) | child | `BeanInPouch` | `BeanPlanted_KokiriForest` | `0xB55ACADD` | confirmed |
| 3 | Graveyard (northwest corner) | child | `BeanInPouch` | `BeanPlanted_Graveyard` | `0x274B7E3D` | confirmed |
| 4 | Death Mountain Trail (Dodongo's rock) | child | `BeanInPouch and (GoronsBracelet or Explosives)` — The patch sits behind a boulder: Goron's Bracelet or explosives. | `BeanPlanted_DeathMountainTrail` | `0xF2CEBA92` | confirmed |
| 5 | Lost Woods (by the Skull Kid) | child | `BeanInPouch` | `BeanPlanted_LostWoodsSkullKid` | `0x610EB13C` | likely |
| 6 | Lost Woods (by the Deku Theater) | child | `BeanInPouch` | `BeanPlanted_LostWoodsTheater` | `0x5EBF7C8B` | likely |
| 7 | Lake Hylia (by the laboratory) | child | `BeanInPouch` | `BeanPlanted_LakeHylia` | `0xB0377637` | confirmed |
| 8 | Gerudo Valley (below the second bridge) | child | `BeanInPouch` | `BeanPlanted_GerudoValley` | `0x50A1775E` | confirmed |
| 9 | Death Mountain Crater (Bolero of Fire) | child | `BeanInPouch and Bolero` — Needs the Bolero of Fire to reach the Crater as a child. | `BeanPlanted_DeathMountainCrater` | `0x562FAB76` | confirmed |
| 10 | Desert Colossus (Spirit Temple) | child | `BeanInPouch and Requiem` — Needs the Requiem of Spirit to reach the Colossus as a child. | `BeanPlanted_DesertColossus` | `0x2A1C58CE` | likely |

BeanPlanted_Graveyard is an alternative route for the Graveyard heart piece (other route: Longshot). No other check requires a planted patch yet. Evidence: Flag flipped true at the planting moment in a change log (bean count dropped by one) and stays true in all later saves.

## Quest chains

Each quest object has a pickup (an `IsGet.*` flag, true forever once obtained) and a turn-in. Items that are consumed are read as **ever owned and no longer held**: the `IsGet` flag true and `PouchData.<item>.StockNum` = 0. Quest steps are enums that end at `Complete`.

### Child trading sequence

| Step | Pickup flag | Turn-in | Turn-in test | Confidence | Evidence |
|---|---|---|---|---|---|
| Weird Egg | `IsGet.Item_WeirdEgg` | hatches overnight into the next item | `IsGet.Item_WeirdEgg AND PouchData.Item_WeirdEgg.StockNum = 0` | confirmed | Egg StockNum 1 to 0 and cucco 0 to 1 at the same moment in a change log. |
| Wake-up Cucco | `IsGet.Item_AlarmCucco` | wake the sleeping guard at the castle | `IsGet.Item_AlarmCucco AND PouchData.Item_AlarmCucco.StockNum = 0` | confirmed | StockNum 1 to 0 at the wake-up in a change log. |
| Zelda's Letter | `IsGet.Item_ZeldaLetter` | show it to the Kakariko gate guard | `IsGet.Item_ZeldaLetter AND PouchData.Item_ZeldaLetter.StockNum = 0` | confirmed | StockNum 1 to 0 with the gate cutscene flag HavePlayedEvent.Dm_Kakariko_0010 set at the same moment. |

### Mask shop chain

The shop lends the next mask only after the previous one is sold, not merely held. The Bunny Hood can only be sold once all three Spiritual Stones are held (the three child bosses beaten); the Mask of Truth has no sell step.

| Step | Pickup flag | Turn-in | Turn-in test | Confidence | Evidence |
|---|---|---|---|---|---|
| Keaton Mask (after: Zelda's Letter) | `IsGet.Armor_Child_Mask_Keaton` | sell to the Kakariko gate guard | `IsGet.Armor_Child_Mask_Keaton AND PouchData.Armor_Child_Mask_Keaton.StockNum = 0` | confirmed | StockNum 1 to 0 at the sale in a change log. |
| Skull Mask (after: Keaton Mask sold) | `IsGet.Armor_Child_Mask_Skull` | sell to the Skull Kid in the Lost Woods | `IsGet.Armor_Child_Mask_Skull AND PouchData.Armor_Child_Mask_Skull.StockNum = 0` | confirmed | StockNum 1 to 0 at the sale in a change log. |
| Spooky Mask (after: Skull Mask sold) | `IsGet.Armor_Child_Mask_Spooky` | sell to the boy in the Graveyard | `IsGet.Armor_Child_Mask_Spooky AND PouchData.Armor_Child_Mask_Spooky.StockNum = 0` | confirmed | StockNum 1 to 0 at the sale in a change log. |
| Bunny Hood (after: Spooky Mask sold) | `IsGet.Armor_Child_Mask_Bunny` | sell to the running man in Hyrule Field (needs all three Spiritual Stones) | `IsAfterSell_Mask_Bunny` | likely | Flag true together with StockNum 0, Mask of Truth held and the quest complete in later saves; the sale itself was not in any diff. |
| Mask of Truth (after: Bunny Hood sold) | `IsGet.Armor_Child_Mask_Truth` | — | — | confirmed | All 30 saves of one playthrough show the Mask of Truth done only after the Bunny Hood was sold. |

### Adult trading sequence

Hand-ins are read as ever owned and no longer held. None was watched flipping in a diff; all are likely.

| Step | Pickup flag | Turn-in | Turn-in test | Confidence | Evidence |
|---|---|---|---|---|---|
| Pocket Egg | `IsGet.Item_PocketEgg` | hatches into the Pocket Cucco | `IsGet.Item_PocketEgg AND PouchData.Item_PocketEgg.StockNum = 0` | likely | Item flag names from the game's name table; saves agree; hand-in not watched. |
| Pocket Cucco | `IsGet.Item_PocketCucco` | hand over | `IsGet.Item_PocketCucco AND PouchData.Item_PocketCucco.StockNum = 0` | likely | Item flag names from the game's name table; saves agree; hand-in not watched. |
| Cojiro | `IsGet.Item_CojiroCucco` | hand over | `IsGet.Item_CojiroCucco AND PouchData.Item_CojiroCucco.StockNum = 0` | likely | Item flag names from the game's name table; saves agree; hand-in not watched. |
| Odd Mushroom | `IsGet.Item_OddMushroom` | hand over | `IsGet.Item_OddMushroom AND PouchData.Item_OddMushroom.StockNum = 0` | likely | Item flag names from the game's name table; saves agree; hand-in not watched. |
| Odd Potion | `IsGet.Item_OddPowder` | hand over | `IsGet.Item_OddPowder AND PouchData.Item_OddPowder.StockNum = 0` | likely | Item flag names from the game's name table; saves agree; hand-in not watched. |
| Poacher's Saw | `IsGet.Item_PoacherSaw` | hand over | `IsGet.Item_PoacherSaw AND PouchData.Item_PoacherSaw.StockNum = 0` | likely | Item flag names from the game's name table; saves agree; hand-in not watched. |
| Broken Goron's Sword | `IsGet.Item_BrokenSword` | hand over | `IsGet.Item_BrokenSword AND PouchData.Item_BrokenSword.StockNum = 0` | likely | Item flag names from the game's name table; saves agree; hand-in not watched. |
| Prescription | `IsGet.Item_Prescription` | hand over | `IsGet.Item_Prescription AND PouchData.Item_Prescription.StockNum = 0` | likely | Item flag names from the game's name table; saves agree; hand-in not watched. |
| Eyeball Frog | `IsGet.Item_EyeballFrog` | hand over | `IsGet.Item_EyeballFrog AND PouchData.Item_EyeballFrog.StockNum = 0` | likely | Item flag names from the game's name table; saves agree; hand-in not watched. |
| World's Finest Eye Drops | `IsGet.Item_EyeDrop` | hand over | `IsGet.Item_EyeDrop AND PouchData.Item_EyeDrop.StockNum = 0` | likely | Item flag names from the game's name table; saves agree; hand-in not watched. |
| Claim Check | `IsGet.Item_ClaimCheck` | hand to Biggoron; read as the sword arriving | `IsGet.Weapon_Sword_Biggoron` | likely | The check is consumed in the same hand-off; not watched. |

### Ruto's Letter

| Step | Pickup flag | Turn-in | Turn-in test | Confidence | Evidence |
|---|---|---|---|---|---|
| Ruto's Letter | `Get_StoneOfWater_GetRutoLetter` | show it to King Zora (the letter bottle is the reward row) | `Get_StoneOfWater_TalkedZoraAboutRutoLetter` | likely | Pickup flag true in saves where the show flag and the bottle are still unset; the show flag was not watched flipping. |

### Cucco Lady

| Step | Pickup flag | Turn-in | Turn-in test | Confidence | Evidence |
|---|---|---|---|---|---|
| Seven Cuccos returned | — | put all seven in the fence | `MiniGame_CatchCucco_IsCompleted OR count of 37 indexed flags >= 7` | likely | Seven indexed fence flags and a completion flag; not watched. |

### Poe Collector

The ten Big Poe rows are themselves the sale; no separate pickup.

| Step | Pickup flag | Turn-in | Turn-in test | Confidence | Evidence |
|---|---|---|---|---|---|
| Sell five Big Poes | — | sell five Big Poes (100 points each, bottle at 500) | `GhostShop_CouponNum >= 500` | likely | Value 1000 seen with all ten sold; the five-Poe threshold is from the game's rule. |

### Side quest completion tests

| Step | Pickup flag | Turn-in | Turn-in test | Confidence | Evidence |
|---|---|---|---|---|---|
| Malon's Friend (Epona) | — | — | `Step_Get_Epona = Complete` | likely | Enum step reaches Complete. |
| Happy Mask Shopkeeper | — | — | `Step_SubEvent_MaskSalesman = Complete` | likely | Enum step reaches Complete. |
| To the Great Fairy | — | — | `Step_Meet_GreatFairy in [at or past the castle step]` | confirmed | Seen in saves and logs. |
| Stir the Scarecrow's Soul | — | — | `Step_SubEvent_GetScarecrow = Complete` | likely | Enum step reaches Complete. |
| From a Pocket Egg Comes... | — | — | `Step_SubEvent_GetSwordBigGoron = Complete` | likely | Enum step reaches Complete. |
| Broken Windmill, Dry Well | — | — | `Step_SubEvent_GetStormSong = Complete` | likely | Enum step reaches Complete. |

## Maps and compasses

Ten dungeons each have a map and a compass chest. Each is gated on the items that reach its chest beyond dungeon entry, never on a dungeon-cleared macro (the chests sit before the boss). Flags: `DungeonInfo.<Dungeon>.IsGetMap / .IsGetCompass (Bool)`.

| Check | Dungeon | Item | Flag | Age | Needs beyond entry | Confidence |
|---|---|---|---|---|---|---|
| dungeon_items#1 | Great Deku Tree | map | `DungeonInfo.InsideTheDekuTree.IsGetMap` | child | `true` | confirmed |
| dungeon_items#2 | Great Deku Tree | compass | `DungeonInfo.InsideTheDekuTree.IsGetCompass` | child | `true` | confirmed |
| dungeon_items#3 | Dodongo's Cavern | map | `DungeonInfo.DodongoCavern.IsGetMap` | child | `Explosives` | likely |
| dungeon_items#4 | Dodongo's Cavern | compass | `DungeonInfo.DodongoCavern.IsGetCompass` | child | `Explosives` | likely |
| dungeon_items#5 | Lord Jabu-Jabu's Belly | map | `DungeonInfo.InsideJabuJabuBelly.IsGetMap` | child | `Boomerang` | likely |
| dungeon_items#6 | Lord Jabu-Jabu's Belly | compass | `DungeonInfo.InsideJabuJabuBelly.IsGetCompass` | child | `Boomerang` | likely |
| dungeon_items#7 | Forest Temple | map | `DungeonInfo.ForestTemple.IsGetMap` | adult | `true` | likely |
| dungeon_items#8 | Forest Temple | compass | `DungeonInfo.ForestTemple.IsGetCompass` | adult | `Bow` | guess |
| dungeon_items#9 | Fire Temple | map | `DungeonInfo.FireTemple.IsGetMap` | adult | `true` | likely |
| dungeon_items#10 | Fire Temple | compass | `DungeonInfo.FireTemple.IsGetCompass` | adult | `Bow` | guess |
| dungeon_items#11 | Water Temple | map | `DungeonInfo.WaterTemple.IsGetMap` | adult | `WaterTempleGear and ZeldasLullaby` | guess |
| dungeon_items#12 | Water Temple | compass | `DungeonInfo.WaterTemple.IsGetCompass` | adult | `Hookshot and Explosives` | guess |
| dungeon_items#13 | Shadow Temple | map | `DungeonInfo.ShadowTemple.IsGetMap` | adult | `Hookshot and Lens` | guess |
| dungeon_items#14 | Shadow Temple | compass | `DungeonInfo.ShadowTemple.IsGetCompass` | adult | `Hookshot and Lens and Explosives` | guess |
| dungeon_items#15 | Spirit Temple | map | `DungeonInfo.SpiritTemple.IsGetMap` | adult | `Sticks` | guess |
| dungeon_items#16 | Spirit Temple | compass | `DungeonInfo.SpiritTemple.IsGetCompass` | adult | `Strength2 and Explosives and ZeldasLullaby and (Hookshot or Longshot)` | guess |
| dungeon_items#17 | Ice Cavern | map | `DungeonInfo.IceCavern.IsGetMap` | adult | `Bottle` | likely |
| dungeon_items#18 | Ice Cavern | compass | `DungeonInfo.IceCavern.IsGetCompass` | adult | `Bottle` | likely |
| dungeon_items#19 | Bottom of the Well | map | `DungeonInfo.BottomOfTheWell.IsGetMap` | child | `ChildWeapon` | likely |
| dungeon_items#20 | Bottom of the Well | compass | `DungeonInfo.BottomOfTheWell.IsGetCompass` | child | `ChildWeapon` | likely |

Great Deku Tree: the map is taken before the Slingshot (it comes later in the remake), so it is gated on entry only. The other eighteen flag names come from the game's name table and the gates from remake walkthroughs; each is *likely* until picked up once with a change log running.

The name table also lists map/compass flags for `DungeonInfo.GerudoFortress.IsGetMap/Compass`, `DungeonInfo.InsideGanonCastle.IsGetMap/Compass`, `DungeonInfo.FinalBattleField.IsGetMap/Compass`. All false in every slot of the latest saves, including saves past the Water Temple; no checks added. Treated as possibly vestigial until a pickup is seen. *(guess)*

## Remake differences

Where the rules deviate from the N64 game.

| Topic | Difference | Confidence | Evidence |
|---|---|---|---|
| Mask chain | The shop lends the next mask only after the previous one is sold; the Mask of Truth follows the sold Bunny Hood, and the Bunny Hood sale needs all three Spiritual Stones. | confirmed | All 30 saves of one playthrough. |
| Deku Tree Skulltulas | No Deku Tree Skulltula needs bombs; all can be taken on the first visit. The web one needs only fire. | confirmed | Done in saves without bombs or the Boomerang. |
| Deku Tree map | The map comes before the Slingshot. | confirmed | Snapshot series. |
| Sun's Song at the heart-piece grave | Not needed; as a child the grave can only be pulled at night. | likely | Remake guides. |
| Rooftop heart piece behind Impa's house | As a child the owl ride appears only after Din's Fire. | likely | Remake guides; open question. |
| Great Fairies | Appear only after Din's Fire (the Hyrule Castle fairy first). | likely | Timing in one playthrough's change log. |
| Gerudo carpenters | Freed-carpenter count is a single counter that reaches 4, not four per-cell counters. | confirmed | Save after the Membership Card: first counter 4, others 0. |
| Bomb bag sources | Goron City's bag is read from its own pickup flag; Bombchu Bowling uses its first-clear flag. | confirmed | Goron flag seen flipping at the pickup; Bowling flag likely. |
| Deku nut and stick upgrades | Nut upgrades: Lost Woods grotto scrub and the Deku Theater (Mask of Truth); stick upgrades: Lost Woods scrub and the Deku Theater (Skull Mask). No storms-grotto source. | likely | The 30 and 40 nut bag pickups in a change log. |
| Water Temple compass | The spot moved: 1F bombable wall, switch, Hookshot over the Like Like. | guess | Remake walkthroughs; unverified. |
| Rainbow bridge | Forms after the Light Arrow scene, which needs the Shadow and Spirit medallions; the Door of Time needs the three stones and the Song of Time, not the medallions. | confirmed | Door of Time saves. |
| Maps and compasses elsewhere | The name table lists map/compass flags for Gerudo Fortress, Ganon's Castle and the final battle area, which the N64 game lacked. | guess | Name table only; flags false in all saves. |

## Not covered

- Dungeon interiors: each dungeon is a single region plus per-chest extras; the cleared macros (DodongoDone etc.) are coarse and used only for medals and bosses. Rooms, locks and keys are in [dungeon-routes.md](dungeon-routes.md); `dungeonRoutes` maps each region to its stage there.
- Room keys (25 rows) have no logic entries.
- Tricks, glitches and skips are not modelled (tricks: off).

## Open questions (need the game)

- Bombchu Bowling heart piece and the biggest bomb bag: needs Bombs and the Goron's Ruby here; unknown whether the alley is really locked before then.
- Gohma and the Kokiri's Emerald: Slingshot here; can Deku Nuts stun Gohma in the remake?
- Spinning-pot heart piece: Bombs or Goron's Bracelet; does a bomb flower work?
- Rooftop heart piece behind Impa's house as a child: owl after Din's Fire, or climb by day?
- Lon Lon Ranch rain-shed Skulltula: Boomerang at night; can a child roll into the shed at any time?
- Desert Colossus tree Skulltula: Longshot here; is the Hookshot enough?
- Dodongo's Cavern alcove-above-stairs Skulltula: explosives here; how is it killed as a child?
- Heart piece 35 (chest by the Gerudo Valley road): flag mapping is a guess.
- Spirit Temple map: the child-side route is modelled with an adult-only region graph.
- Adult-trade hand-ins and the Bunny Hood sale flag have not been watched flipping.
- Per-patch bean state is required by no check except the Graveyard heart piece route.

## Confidence and provenance

- **confirmed**: a save or change log showed the rule right, or the flag flipping at the moment.
- **likely**: remake guides, public facts about the original game and our saves agree; no save has a check done that the rule calls unreachable (every fixture save was run through the rules).
- **guess**: the check is marked unsure: matched by description only, or its gate was not checked in game.

Per-check confidence is the same three levels for all checks of a tier; the evidence line in `data/logic.json` is the tier's reason, not a per-check observation. Source facts about the original game's logic are public knowledge cited for facts only; no text or data was copied.
