# Key name leads from GameBanana mods

Game version 1.1.1. Machine-readable: [../data/key-name-leads-mods.json](../data/key-name-leads-mods.json) (schema `schemas/key-name-leads-mods.schema.json`, checker `tools/key_name_leads_mods.py`). Source: names and hashes in mod notes and configs listed in [gamebanana-mods-survey.md](gamebanana-mods-survey.md). Method: Murmur3 x86_32, seed 0, unsigned, over the UTF-8 name, case-sensitive. The key files in [keys/](keys/index.md) are not edited here.

**confirmed-by-reproduction** means the name reproduces the hash and the GameDataList type agrees with the type the mod uses. It does not say what the key does in play.

## 13 survey names (all confirmed-by-reproduction)

| Hash | Name | Type | Mod |
|---|---|---|---|
| 0x0187AAA2 | `PlayerStatus.IsActiveGlassTruth` | Bool | 743269 |
| 0x0B570AB2 | `Sequence_ReservedNextStartPosName` | String64 | 743269 |
| 0x1662143E | `Sequence_ReservedNextCancelSleepRot` | Vector3 | 743269 |
| 0x2FD0BC6C | `IsGameOverTrig` | Bool | 743269 |
| 0x52046B85 | `Sequence_ReservedNextPosition` | Vector3 | 743269 |
| 0x706D2E88 | `ShadowTemple_RoomB3FB4FJ_Departure` | Bool | 743269 |
| 0xA14867AC | `Sequence_IsAlternative_KakarikoAdult` | BoolExp | 743269 |
| 0xA242CCC2 | `Sequence_ReservedBootEventName` | String64 | 743269 |
| 0xC7EFCD7A | `Goto_HyruleCastle_IsAfter_Step03_02_Exp` | BoolExp | 743269 |
| 0xEE27BF71 | `Sequence_ReservedNextBanc` | String64 | 743269 |
| 0xEF2B60C2 | `Sequence_IsLoadingBanc` | Bool | 743877, 743269 |
| 0xF5DEEF0A | `System_IsSaveLoading` | Bool | 743269 |
| 0xF96989B6 | `Sequence_IsEventBancChangePause` | Bool | 743269 |

All 13 keys exist in our GameDataList table with save file "none" (not stored in a save) and the type shown. Our table also gained these names from other sources; this file records the mod-side reproduction.

## The wallet / rupee / magic hashes in mod 743877 (resolved)

The three hashes are **bare struct-member names**, not full keys. The mod's data-store getter/setter takes the member hash alone (context = pouch manager + 0x3BC0, per the mod notes), so they are absent from the GameDataList table.

| Hash | Reproduces as | Full GameDataList key | What the mod notes say | Confidence |
|---|---|---|---|---|
| 0x39E8A20D | `MPMax` | `PlayerStatus.MPMax` (0x12D63A97, Int) | "wallet max" in prose, `H_MAGIC_MAX` in the header | confirmed-by-reproduction |
| 0xCBCA2F4D | `MP` | `PlayerStatus.MP` (0x76B18200, Int) | "rupees" in prose, `H_MAGIC_CUR` in the header | confirmed-by-reproduction |
| 0xC995BBB8 | `CurrentRupee` | `PlayerStatus.CurrentRupee` (0xA77921D7, Int) | "magic setter" in prose, "wallet current value" in the header | confirmed-by-reproduction |

So the prose labels in the notes are swapped; the header names and the hashes agree: 0x39E8A20D and 0xCBCA2F4D are the magic max and current, 0xC995BBB8 is the current rupee count. The mod notes themselves say the data-store pair alone does not move the on-screen magic meter. None of the three appears in any of our saves (they are member hashes, not save keys). The rule "full key = struct name + `.` + member" holds for these three (the full-key names are in our table).

## Capacity keys used by the mod 747391 cheat config (6 unnamed Int keys, now named)

These six Int keys were in our table without a name. Each reproduces as `PouchContentMaxNum.<item>` (full dotted name hashed as one string). The config writes them as capacity tiers, and in a maxed save of ours the values match the top tier; in a start-of-game save of ours only the wallet one is non-zero (200).

| Hash | Name | Tiers in the config | Maxed-save value | Confidence |
|---|---|---|---|---|
| 0xE0010A50 | `PouchContentMaxNum.Rupee` | 200 / 500 / 1000 | 1000 | confirmed-by-reproduction |
| 0x418DB791 | `PouchContentMaxNum.Arrow` | 30 / 40 / 50 | 50 | confirmed-by-reproduction |
| 0xE753508B | `PouchContentMaxNum.Bomb` | 20 / 30 / 40 | 40 | confirmed-by-reproduction |
| 0xAE8CC742 | `PouchContentMaxNum.DekuSeed` | 30 / 40 / 50 | 50 | confirmed-by-reproduction |
| 0x735B00F7 | `PouchContentMaxNum.DekuNut` | 20 / 30 / 40 | 40 | confirmed-by-reproduction |
| 0x457616B0 | `PouchContentMaxNum.DekuStick` | 10 / 20 / 30 | 30 | confirmed-by-reproduction |

The names were found by hashing candidate names, not read from the mod. The item-to-hash match is by hash only; tier values fit the item (wallet 200/500/1000, quiver 30/40/50, bomb bag 20/30/40) but Arrow and DekuSeed share tiers, so the hash is the only separator between them.

## Enum value names (bottle contents), mod 747391

| Hash | Name | Confidence |
|---|---|---|
| 0xBE69DE49 | `Empty` | confirmed-by-reproduction (equals the default of the item enum keys in our table, 3194609225) |
| 0xEABA6067 | `RedPotion` | likely |
| 0x049D37C1 | `GreenPotion` | likely |
| 0x73356827 | `MaxMilk` | likely |
| 0x74D62ECB | `Bug` | likely |
| 0x1E834EF8 | `Fish` | likely |

Found by matching against a private token list; short words, so a coincidental match cannot be fully excluded.

## Scan of every hash-like value in the downloaded mods

1426 text files (notes, configs, sources) in the downloaded mod folders hold 463 distinct 8-digit `0x` values. 221 are in our GameDataList table: 215 already named, 6 unnamed (all resolved above). 242 are not in the table; 9 of those matched a name (3 member hashes, 6 enum values above), 1 is a bitmask-like constant (`0x60000000`), and the remaining 232 are mostly code offsets and addresses and were not classified one by one. Nothing else in the mod notes is an unnamed GameData key.

README row (not edited here): Key names confirmed from mod notes, wallet/magic member hashes and `PouchContentMaxNum.*` | [docs/key-name-leads-mods.md](docs/key-name-leads-mods.md) · [data/key-name-leads-mods.json](data/key-name-leads-mods.json).
