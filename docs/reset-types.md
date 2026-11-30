# GameData reset types

Every GameData key has a `resetType` field (ResetTypeValue in GameDataList) that
controls when the value resets to its default. This is essential for save editing
(knowing what changes stick) and tracking (knowing what's transient).

## Reset type values

The table below shows all 19 reset type values found in game version 1.1.1's
GameDataList, their distribution across keys, and their presumed meaning based
on value patterns and common game save conventions.

| Value | Count | Presumed meaning | Verification |
|-------|-------|------------------|--------------|
| 0 | 1474 | Never reset (persistent) | needs save testing |
| 1 | 183 | Unknown | needs save testing |
| 2 | 105 | Unknown | needs save testing |
| 4 | 17 | Unknown | needs save testing |
| 8 | 11454 | On new game | likely |
| 9 | 525 | Unknown | needs save testing |
| 10 | 7 | Unknown | needs save testing |
| 11 | 19 | Unknown | needs save testing |
| 16 | 1 | Unknown | needs save testing |
| 24 | 7203 | Per scene/area | likely |
| 25 | 676 | Unknown | needs save testing |
| 32 | 337 | Unknown | needs save testing |
| 33 | 125 | Unknown | needs save testing |
| 40 | 2 | Unknown | needs save testing |
| 88 | 2444 | Unknown | needs save testing |
| 160 | 16 | Unknown | needs save testing |
| 264 | 53 | Unknown | needs save testing |
| 280 | 1911 | Unknown | needs save testing |
| 288 | 102 | Unknown | needs save testing |

**Total:** 26654 keys

## Common patterns

The most frequent values are:

- **8** (11454 keys, 43%): Very common, likely "on new game" - values that persist
  through area changes and game over but reset when starting a new save file.
  Examples: player stats, item ownership, quest progress.

- **24** (7203 keys, 27%): Second most common, likely "per scene" - values that
  reset when changing area/stage. Examples: room-specific flags (opened doors,
  defeated enemies in this room).

- **88** (2444 keys, 9%): Unknown meaning but significant population.

- **280** (1911 keys, 7%): Unknown meaning but significant population.

- **0** (1474 keys, 6%): Likely "never reset" - persistent even across new games,
  or test/debug keys.

The other 14 values (1, 2, 4, 9, 10, 11, 16, 25, 32, 33, 40, 160, 264, 288) are
less common, together accounting for ~15% of keys.

## Verification needed

Each reset type's exact behavior needs save testing:

1. Change a key's value in a save
2. Trigger different reset conditions:
   - Change area/stage
   - Reload the save (close game, reopen)
   - Game over (let Link die)
   - Start a new game
3. Read the value again after each condition
4. Document which condition caused the reset

The reset type value determines which condition resets the value to its default.

## Example keys by reset type

### Reset type 8 (presumed: on new game)

- `PlayerStatus.Life` (0x31AB5580): hearts
- `PlayerStatus.MPMax` (0x12D63A97): magic meter size
- `IsGet.Item_Sword_MasterSword` (0x8D8E10DC): Master Sword obtained

### Reset type 24 (presumed: per scene)

- `IsDefeat.Enemy_Bokoblin_Junior_000` (0x63696A32): Bokoblin defeated in specific room
- Many room-specific enemy defeat counters
- Room door/puzzle flags

### Reset type 0 (presumed: never)

- Unknown examples (needs investigation of keys with resetType=0)

## Technical notes

- Reset type is stored in GameDataList's ResetTypeValue field (Int type).
- The value is per key, not per file - different keys can have different reset
  behaviors even in the same save file.
- Default values are also in GameDataList's DefaultValue field. After a reset,
  the key returns to this value.
- Save file writes: a write that survives a save-reload might still reset on
  area change if resetType=24. Test the full reset hierarchy.

## Data extraction

Reset types extracted from GameDataList (GameData/GameDataList.byml.zs) in RomFS
dump, game version 1.1.1, 2026-11-30. All 966 identified keys matched to their
reset types. No keys missing from GameDataList.

Evidence: GameDataList ResetTypeValue field for each key hash.

Confidence: **confirmed** that these are the values in GameDataList; **guess**
for the meaning of each value (needs save testing to confirm behavior).
