# Achievements (Zelda Notes medals) and the Hall of the Fallen Foes

Game version 1.1.1 (save format 0x002D80EB). Machine-readable: [../data/achievements.json](../data/achievements.json).
How keys are hashed and laid out: [save-format.md](save-format.md), [live-memory.md](live-memory.md).

## Medals

Each one was checked by doing the action in game with a read-only
memory watcher running and seeing the value rise by exactly one step. All only ever go up.

| Medal | Key | Type | What counts | Bronze / Silver / Gold / Master |
|---|---|---|---|---|
| Citizen of Hyrule | `0xE573F564` | UInt | seconds of play time (wall clock, idle counts); thresholds are 10/20/40/60 h | 36000 / 72000 / 144000 / 216000 |
| Monster's Bane | `0xF7CB0EE2` | Int64 | game's total of enemies defeated, +1 per kill | 100 / 300 / 500 / 1000 |
| Wealthy One | `0x0B7F5726` | Int64 | rupees earned, +1 per rupee picked up, never goes down when spending | 500 / 1000 / 1500 / 3000 |
| Distance Trekker | `0x3EEAFADD` | Int64 | distance moved, about +1 per metre (+10 every ~2.4 s of walking), still while standing; thresholds 30/50/100/150 km | 30000 / 50000 / 100000 / 150000 |
| Lover of Luxury | `0x1957B8C5` | Int64 | consumable items used, +1 per Deku Nut thrown or Slingshot seed fired | 200 / 300 / 500 / 700 |
| Economizer | `0x55EEF6BB` | Int64 | special item uses, +1 per Boomerang throw or Slingshot shot | 100 / 200 / 500 / 1000 |
| Magic User | `0xF5F1954D` | Int64 | magic power used, +1 per magic point spent (Lens of Truth: +2 per second) | 20 / 40 / 60 / 100 |
| Treasure Hunter | `0x4766A777` | Int64 | chests opened, +1 per chest (0 -> 1 on a new save's first chest) | 50 / 100 / 150 / complete |
| Quest Challenger | derived, no Int64 (likely: 20 `Step_<Challenge>` Enums at Complete) |  | see [zelda-notes-medals.md](zelda-notes-medals.md) | 5 / 10 / 15 / complete |
| Token Collector | `0x04735978` | Int | Gold Skulltula tokens held (Int) | 20 / 40 / 50 / 100 |
| Traveler | derived, no Int64 (likely: 36 `IsVisitLocation.*` Bools true) |  | see [zelda-notes-medals.md](zelda-notes-medals.md) | 10 / 20 / 30 / complete |
| Social Butterfly | `0x64B98A4E` | Int64 | people spoken to, +1 the first time you talk to a new NPC (every conversation is counted separately in 0x578AD591) | 20 / 50 / 100 / 150 |
| Hero of Historic Battles | not found yet |  |  | 10 / 30 / 50 / 100 |
| Game Player | `0x3F31AD53` | Int64 | minigames played, +1 when a minigame starts (paid) | 5 / 10 / 20 / 50 |
| Angler | `0xCAA00E60` | Int64 | fish caught, +1 per catch | 5 / 10 / 20 / 50 |
| Grass Slasher | `0x2A24450A` | Int64 | grass cut, +1 per patch | 100 / 300 / 500 / 1000 |
| Crusher | `0xCB183657` | Int64 | pots destroyed, +1 per pot | 50 / 100 / 200 / 300 |
| Musician | `0xD457EE3A` | Int64 | ocarina performances, +1 per song played | 10 / 20 / 50 / 100 |
| Explorer | not found yet |  |  | 25 / 50 / 75 / 100 |
| amiibo Enthusiast | not found yet |  |  | 5 / 10 / 20 / 50 |
| Hall Conqueror | not found yet |  |  | 20 / 40 / 60 / complete |

'Complete' means the stat's maximum (all chests, all places, ...).

Without a counter in this table: amiibo Enthusiast and Hall Conqueror (no key known). Found since: Hero of Historic Battles `0x9004BD5A` and Explorer `0x15EA6AA2`, both likely ([medal-evidence.md](medal-evidence.md)); Quest Challenger and Traveler are worked out from other flags ([zelda-notes-medals.md](zelda-notes-medals.md)). `0x73736CDE` is the current area's number, not places visited; `0x37C3F735` is the previous area.

## Hall of the Fallen Foes

One Int key per enemy type, `DefeatedEnemyNum.Enemy_<Name>`, counting kills (+1 per kill). A statue counts as unlocked once its key is 1 or more. Monster's Bane is the game's own total `0xF7CB0EE2` (Int64), which is **not** the sum of these keys: some kills are left out of it and Boss Rush rematches are added ([medal-evidence.md](medal-evidence.md)).

| Statue | Key name | Hash |
|---|---|---|
| Skull Kid | `DefeatedEnemyNum.Enemy_SkullKid` | `0x56AA5977` |
| Deku Scrub | `DefeatedEnemyNum.Enemy_Scrub_Deku` | `0xAE3DDB40` |
| Gohma Larva | `DefeatedEnemyNum.Enemy_Gohma_Larva` | `0xC9FDD347` |
| Mad Scrub | `DefeatedEnemyNum.Enemy_Scrub_Mad` | `0xD1B8C5CD` |
| Deku Baba | `DefeatedEnemyNum.Enemy_Dekubaba` | `0x4A37FB5D` |
| Floormaster | `DefeatedEnemyNum.Enemy_Floormaster` | `0x49B2B9DB` |
| Jo, Second Born | `DefeatedEnemyNum.Enemy_Poe_Joelle` | `0xD6A7672B` |
| Beth, Third Born | `DefeatedEnemyNum.Enemy_Poe_Beth` | `0xE4E1E1A1` |
| Amy, Fourth Born | `DefeatedEnemyNum.Enemy_Poe_Amy` | `0xF0AD6EBF` |
| Wallmaster | `DefeatedEnemyNum.Enemy_Wallmaster` | `0xC5FBBDAA` |
| Wolfos | `DefeatedEnemyNum.Enemy_Wolfos` | `0x8E7FA890` |
| Meg, Firstborn | `DefeatedEnemyNum.Enemy_MiddleBoss_Poe_Meg` | `0x1381A973` |
| Stalfos (Warrior) | `DefeatedEnemyNum.Enemy_Stalfos` (likely wrong for the Hall, see corrections) | `0xC102B496` |
| Gohma | `DefeatedEnemyNum.Enemy_DungeonBoss_Gohma` | `0xEE850AD3` |
| Phantom Ganon | `DefeatedEnemyNum.Enemy_DungeonBoss_PhantomGanon` | `0xC9175B2A` |
| Octorok | `DefeatedEnemyNum.Enemy_Octorok` | `0xA6CE17F2` |
| Tektite (Red) | `DefeatedEnemyNum.Enemy_Tektite_Red` | `0xAD0C0B76` |
| Baby Dodongo | `DefeatedEnemyNum.Enemy_BabyDodongo` | `0x2BF40C25` |
| Dodongo | `DefeatedEnemyNum.Enemy_Dodongo` (likely) | `0x5E838E7D` |
| Beamos | `DefeatedEnemyNum.Enemy_Beamos` | `0xF7CEFBF2` |
| Armos | `DefeatedEnemyNum.Enemy_Amos` | `0xFE25DFF2` |
| Fire Keese | `DefeatedEnemyNum.Enemy_Keese_Fire` | `0xEE50ECB3` |
| Lizalfos | `DefeatedEnemyNum.Enemy_Lizalfos` (likely wrong for the Hall, see corrections) | `0x96751A0D` |
| Flare Dancer | `DefeatedEnemyNum.Enemy_MiddleBoss_FlareDancer` | `0x8829B312` |
| Torch Slug | `DefeatedEnemyNum.Enemy_TorchSlug` | `0xA839C6A9` |
| Red Bubble | `DefeatedEnemyNum.Enemy_Bubble_Red` | `0x098213C6` |
| False Door (Fire Temple) | `DefeatedEnemyNum.Enemy_TrickyDoor` | `0xDCB9F374` |
| Flying Tile | `DefeatedEnemyNum.Enemy_CrazyFloorTile` (likely) | `0x7C087199` |
| King Dodongo | `DefeatedEnemyNum.Enemy_DungeonBoss_Dodongo` | `0x1DA458D0` |
| Volvagia | `DefeatedEnemyNum.Enemy_DungeonBoss_Volvagia` | `0xF6BBB871` |
| Tektite (Blue) | `DefeatedEnemyNum.Enemy_Tektite_Blue` | `0x40E20D5F` |
| Tailpasaran | `DefeatedEnemyNum.Enemy_Tailpasaran` (likely) | `0x122414F6` |
| Biri | `DefeatedEnemyNum.Enemy_Biri` | `0x3874FCC4` |
| Bari | `DefeatedEnemyNum.Enemy_Bari` | `0xAC49EDDF` |
| Bigocto | `DefeatedEnemyNum.Enemy_MiddleBoss_BigOcto` | `0x4F344BA7` |
| Stinger | `DefeatedEnemyNum.Enemy_Stinger` | `0xADC31692` |
| Shellblade | `DefeatedEnemyNum.Enemy_ShellBlade` | `0xD48AE7E8` |
| Spike | `DefeatedEnemyNum.Enemy_Spike` | `0xC8660894` |
| White Wolfos | `DefeatedEnemyNum.Enemy_Wolfos_White` | `0x38B6203F` |
| Freezard | `DefeatedEnemyNum.Enemy_Freezard` | `0x04BF3D6D` |
| Ice Keese | `DefeatedEnemyNum.Enemy_Keese_Ice` | `0xB39575EE` |
| Dark Link | `DefeatedEnemyNum.Enemy_MiddleBoss_DarkLink` | `0x892D68DE` |
| Barinade | `DefeatedEnemyNum.Enemy_DungeonBoss_Barinade` | `0x725379E3` |
| Morpha | `DefeatedEnemyNum.Enemy_DungeonBoss_Morpha` | `0x88461890` |
| Flying Pot | `DefeatedEnemyNum.Enemy_FlyingPot` | `0xE62BE826` |
| Guay | `DefeatedEnemyNum.Enemy_Guay` | `0x2D66B94D` |
| Green Bubble | `DefeatedEnemyNum.Enemy_Bubble_Green` | `0x0882BFEE` |
| Leever | `DefeatedEnemyNum.Enemy_Leever` | `0x5ED9D3A0` |
| Leever (Big) | `DefeatedEnemyNum.Enemy_Leever_Big` | `0xF21B25E2` |
| White Bubble | `DefeatedEnemyNum.Enemy_Bubble_White` | `0x2F78F392` |
| Like Like | `DefeatedEnemyNum.Enemy_LikeLike` | `0x3FC1CE29` |
| Anubis | `DefeatedEnemyNum.Enemy_Anubis` | `0x1F6CC8EC` |
| False Door (Spirit Temple) | `DefeatedEnemyNum.Enemy_TrickyDoor_SpiritTemple` | `0xA6CB460A` |
| Gerudo Thief | `DefeatedEnemyNum.Enemy_MiddleBoss_GerudoThief` | `0x9C1A3136` |
| Iron Knuckle | `DefeatedEnemyNum.Enemy_IronKnuckle_Silver` (likely) | `0xBABAA2D1` |
| Iron Knuckle (Nabooru) | `DefeatedEnemyNum.Enemy_MiddleBoss_IronKnuckle_Nabooru` | `0xA3490368` |
| Twinrova | `DefeatedEnemyNum.Enemy_DungeonBoss_Twinrova` | `0x76EB9D9E` |
| ReDead | `DefeatedEnemyNum.Enemy_ReDead` | `0x5E40B3FB` |
| Keese | `DefeatedEnemyNum.Enemy_Keese` | `0xBC42404C` |
| Green Bubble (Large) | `DefeatedEnemyNum.Enemy_Bubble_Green_Big` | `0xBB6515FD` |
| Blue Bubble | `DefeatedEnemyNum.Enemy_Bubble_Blue` | `0xC08A0BD6` |
| Gibdo | `DefeatedEnemyNum.Enemy_Gibdo` | `0x5DC62B78` |
| Sharp the Elder | `DefeatedEnemyNum.Enemy_Poe_Sharp` | `0xC263500C` |
| Poe (Graveyard) | `DefeatedEnemyNum.Enemy_Poe` | `0xB14626BF` |
| Big Poe | `DefeatedEnemyNum.Enemy_Poe_Big` | `0x55D0A7A2` |
| Poe (Field) | `DefeatedEnemyNum.Enemy_Poe_Hyrule` | `0x4735EF69` |
| Flat the Younger | `DefeatedEnemyNum.Enemy_Poe_Flat` | `0x4675978D` |
| Stalfos (Knight) | `DefeatedEnemyNum.Enemy_Stalfos` (likely wrong for the Hall, see corrections) | `0xC102B496` |
| Dead Hand | `DefeatedEnemyNum.Enemy_DeadHand` | `0x5E1801C3` |
| Bongo Bongo | `DefeatedEnemyNum.Enemy_DungeonBoss_BongoBongo` | `0xB4396BB4` |
| Peahat Larva | `DefeatedEnemyNum.Enemy_Peahat_Larva` | `0x6A7C6C29` |
| Peahat | `DefeatedEnemyNum.Enemy_Peahat` | `0x95276133` |
| Moblin | `DefeatedEnemyNum.Enemy_Moblin` | `0xDEF6E001` |
| Great Moblin | `DefeatedEnemyNum.Enemy_Moblin_Club` | `0x7FA0D226` |
| Business Scrub | `DefeatedEnemyNum.Enemy_Scrub_Business` | `0x16FA66F9` |
| Skullwalltula | `DefeatedEnemyNum.Enemy_Skullwalltula` | `0xF061F15C` |
| Skulltula | `DefeatedEnemyNum.Enemy_Skulltula` | `0xDCCA4695` |
| Gold Skulltula | `DefeatedEnemyNum.Enemy_Skulltula_Gold` | `0x080C4764` |
| Stalchild | `DefeatedEnemyNum.Enemy_Stalchild` | `0x361B83AD` |
| Shabom | `DefeatedEnemyNum.Enemy_Shabom` (likely) | `0xE489EB00` |
| Iron Knuckle (Castle) | White `0x7E07F076` or Black `0x41670C47` (candidates, see [zelda-notes-medals.md](zelda-notes-medals.md)) |  |
| Ganondorf | `DefeatedEnemyNum.Enemy_DungeonBoss_Ganondorf` | `0xE349F29F` |
| Ganon | `DefeatedEnemyNum.Enemy_DungeonBoss_Ganon` | `0x6D834709` |

### Corrections to the Hall rows (likely)

Evidence for all three: the Hall scene placement and key list, static analysis only; see [zelda-notes-medals.md](zelda-notes-medals.md). Row keys above are left as first recorded.

- **Stalfos (both rows):** the Hall has no statue keyed on `Enemy_Stalfos`. Its two Stalfos statues use `DefeatedEnemyNum.Enemy_Stalfos_Weak` (`0x8B5B9983`) and a Shadow Temple Stalfos flag (the Bool `DreamWorld_DefeatStalfos`, true or the Stalfos count). Which list row maps to which is not resolved.
- **Lizalfos:** no Hall flag on `Enemy_Lizalfos`. Its Lizalfos-type statues use `Enemy_MiddleBoss_Lizalfos` (`0x8B842556`) and `Enemy_Dinolfos` (`0xFE8353AF`); the list has no Dinolfos row.
- **Shabom:** the Hall has a Shabom statue (`DefeatedEnemyNum.Enemy_Shabom`, `0xE489EB00`) that had no row; added above.

## Memory layout (live)

- Memory: the same GameData store lives in the process, one record array per type (each record
  starts with the type's vtable pointer), and just before each array a hash map
  {u32 key hash, u32 record index}. Record = array start + index * stride.
    Bool   stride 0x18, u8 at +0x16
    Int    stride 0x28, s32 at +0x1C
    Enum   stride 0x38, u32 at +0x1C
    UInt   (play time) we read from the save; its live record layout isn't confirmed
    Int64  stride 0x30, s64 at +0x20 (copy at +0x28)
  Rekarina maps guest = host (code at 0x70_0000_0000); the tables aren't at a fixed address,
  we find them by scanning for the record arrays.
