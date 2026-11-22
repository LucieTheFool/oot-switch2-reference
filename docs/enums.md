## Enum and text values

### BottleItem

Empty slot = 0xBE69DE49. Values are murmur3 of the value name.

| Value | murmur3 | Status |
|---|---|---|
| AlarmCucco | 0x6B20E6DE |  |
| BigPoe | 0xCDC21471 |  |
| BluePotion | 0xF383D6E5 |  |
| Bomb | 0xC0F40041 |  |
| Bombchu | 0x98EECBDF |  |
| Bug | 0x74D62ECB |  |
| CojiroCucco | 0x06015CCF |  |
| DekuNut | 0x83D2E406 |  |
| DekuStick | 0xF9E54315 |  |
| EggHatched | 0x3E6C49BC |  |
| Empty | 0xBE69DE49 |  |
| EyeballFrog | 0xFCAE10B1 |  |
| Fairy | 0x6F49E357 |  |
| Fish | 0x1E834EF8 |  |
| GreenPotion | 0x049D37C1 |  |
| HalfMilk | 0xEEF6E4B0 |  |
| Letter | 0x0F24E808 |  |
| MagicBean | 0xC51A84D9 |  |
| MaxMilk | 0x73356827 |  |
| NormalLure | 0xED604064 |  |
| OddMushroom | 0x7AA43B67 |  |
| OddPowder | 0xB386C0E6 |  |
| PocketCucco | 0xB239AE0E |  |
| PocketEgg | 0x27F82799 |  |
| Poe | 0x02084F9E |  |
| Prescription | 0x4C922EA3 |  |
| RedPotion | 0xEABA6067 |  |
| SinkLure | 0x80C8163D |  |
| SinkingLure | 0x0005FA8A |  |
| Water | 0xD21B65B6 |  |
| WeirdEgg | 0xBF9564DA |  |

### PlayerStatus.EquipWeapon

String64 text, not a hash. The hash shown is only for matching enum tables.

| Value | murmur3 | Status |
|---|---|---|
| Weapon_Base | 0xCEF0D9FE | candidate (from key names) |
| Weapon_Lure | 0x27D2FDE5 | candidate (from key names) |
| Weapon_Range_Bow | 0xEDA9B3D8 | candidate (from key names) |
| Weapon_Range_SlingShot | 0xFE3EF78E | candidate (from key names) |
| Weapon_SinkingLure | 0x791406DD | candidate (from key names) |
| Weapon_Sword_Biggoron | 0xA135A65C | candidate (from key names) |
| Weapon_Sword_BrokenGiant | 0x1E8BA898 | candidate (from key names) |
| Weapon_Sword_DarkLinkSword | 0xFF39AFB1 | candidate (from key names) |
| Weapon_Sword_Giant | 0xD8BF1A86 | candidate (from key names) |
| Weapon_Sword_Kokiri | 0x67805FDC | seen in a save |
| Weapon_Sword_Master | 0x788667A1 | candidate (from key names) |

### PlayerStatus.EquipShield

String64 text, not a hash. The hash shown is only for matching enum tables.

| Value | murmur3 | Status |
|---|---|---|
| Weapon_Shield_DarkLinkShield | 0x32218914 | candidate (from key names) |
| Weapon_Shield_Deku | 0x63F5AAFB | candidate (from key names) |
| Weapon_Shield_Hylian | 0x9C540F59 | seen in a save |
| Weapon_Shield_Mirror | 0x7463009D | in the game enum table |

### Equipment (tunics, bracelets, masks, other head/boots)

Candidate item ids for the not-yet-identified head/armor records; short-form alternates also exist in the enum table.

| Value | murmur3 | Status |
|---|---|---|
| Armor_Adult_Default_Head | 0x0DEB8542 | candidate (from key names) |
| Armor_Adult_Gauntlet_Gold | 0x165720D4 | candidate (from key names) |
| Armor_Adult_Gauntlet_Silver | 0x348480E7 | candidate (from key names) |
| Armor_Adult_Goron | 0x50B5CA70 | in the game enum table |
| Armor_Adult_HeavyBoot | 0xE8CD8170 | candidate (from key names) |
| Armor_Adult_HoverBoot | 0x79D961B0 | candidate (from key names) |
| Armor_Adult_Normal | 0xEE123AF9 | candidate (from key names) |
| Armor_Adult_Zora | 0xD140FE79 | in the game enum table |
| Armor_Child_Default_Head | 0x711A0D06 | candidate (from key names) |
| Armor_Child_Gauntlet_Goron | 0x23745682 | candidate (from key names) |
| Armor_Child_Mask_Amiibo0 | 0x7405E423 | candidate (from key names) |
| Armor_Child_Mask_Amiibo1 | 0xB4B87B0E | candidate (from key names) |
| Armor_Child_Mask_Bunny | 0x938423B7 | candidate (from key names) |
| Armor_Child_Mask_Gerudo | 0x01BA2992 | candidate (from key names) |
| Armor_Child_Mask_Goron | 0xBFB786D0 | candidate (from key names) |
| Armor_Child_Mask_Keaton | 0xB4EDEDDF | candidate (from key names) |
| Armor_Child_Mask_Skull | 0x25DEC978 | candidate (from key names) |
| Armor_Child_Mask_Spooky | 0xA620B286 | candidate (from key names) |
| Armor_Child_Mask_Truth | 0x4A4171C9 | candidate (from key names) |
| Armor_Child_Mask_Zora | 0x168B40D4 | candidate (from key names) |
| Armor_GlassTruth | 0x52B6A71E | candidate (from key names) |
| Armor_Mask_Base | 0xD30AA7E7 | candidate (from key names) |
| BunnyMask | 0x6ADF66BF | short form in the game enum table |
| GerudoMask | 0x271EEF30 | short form in the game enum table |
| GoronMask | 0x27A5B0B4 | short form in the game enum table |
| HeavyBoot | 0xFFAD4BB9 | short form in the game enum table |
| HoverBoot | 0x3118CF3D | short form in the game enum table |
| KeatonMask | 0xA0D31259 | short form in the game enum table |
| SkullMask | 0xF7469FCE | short form in the game enum table |
| SpookyMask | 0x04427794 | short form in the game enum table |
| TruthMask | 0x5A4F9388 | short form in the game enum table |
| ZoraMask | 0x081F0856 | short form in the game enum table |

### 0x59979321

| Value | murmur3 | Status |
|---|---|---|
| High | 0x165AF889 |  |
| Low | 0xD9E40095 |  |
| Middle | 0xB6A1CCDF |  |
| None | 0xB6EEDE09 |  |

### Step_GatheringTokenGold

| Value | murmur3 | Status |
|---|---|---|
| Complete | 0x4C0A63F4 |  |

### Step_Get_Epona

| Value | murmur3 | Status |
|---|---|---|
| Complete | 0x4C0A63F4 |  |

### Step_Meet_GreatFairy

| Value | murmur3 | Status |
|---|---|---|
| Complete | 0x4C0A63F4 |  |

### Step_SubEvent_GetScarecrow

| Value | murmur3 | Status |
|---|---|---|
| Complete | 0x4C0A63F4 |  |

### Step_SubEvent_GetStormSong

| Value | murmur3 | Status |
|---|---|---|
| Complete | 0x4C0A63F4 |  |

### Step_SubEvent_GetSwordBigGoron

| Value | murmur3 | Status |
|---|---|---|
| Complete | 0x4C0A63F4 |  |

### Step_SubEvent_GhostShop

| Value | murmur3 | Status |
|---|---|---|
| Complete | 0x4C0A63F4 |  |

### Step_SubEvent_MaskSalesman

| Value | murmur3 | Status |
|---|---|---|
| Complete | 0x4C0A63F4 |  |
