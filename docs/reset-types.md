# When the game clears a key

Every key has a reset value (`ResetTypeValue` in the game's key list). It is a set of bits, one per event that clears the key back to its default. Build 1.1.1.

**In short: 24 survives leaving an area, 280 does not.** An earlier version of this page guessed that 24 meant "per scene". Saves show that was wrong.

## What saves show

33 local save files were read. The ones past the opening hold 103 to 750 saved 64-bit flags each.

| Value | Used by | In the saves | Result |
|---:|---|---|---|
| 24 | opened chests, Gold Skulltulas, hearts, locked doors | up to 176 chests from 42 areas set at once | **survives an area change** (confirmed) |
| 280 | ordinary enemies | 5 files hold some, always from one area only | cleared by an area change (likely) |
| 88 | pots, rupees and other refilling objects | one area in most files; one file holds Hyrule Field and the Shadow Temple | can outlast one area change (likely); what clears it is unknown |

## The bits

The game's sequence files call a reset with a number. Read as a bit position, those numbers fit the keys well, but that reading is inferred.

| Bit | Value | Called in | Meaning | Confidence |
|---:|---:|---|---|---|
| 0 | 1 | `ChangeBanc`, `OnLoadGameSaveData` | area change; loading a save | likely |
| 1 | 2 | `ResetGameDataOnDayChange` | new day (104 of the 105 keys with only this bit are shop sold counts) | likely |
| 2 | 4 | `ConfirmationResetOption` | options reset (all 17 keys are settings) | likely |
| 3 | 8 | `NormalTitle`, `OnLoadGameSaveData` | going to the title screen or loading, before the save is read | likely |
| 4 | 16 | `BeforeInitializeCommon` | unknown | guess |
| 5 | 32 | `NormalTitle` | title screen | likely |
| 6 | 64 | no call found | unknown; only on refilling objects (88) | guess |
| 7 | 128 | no call found | unknown; only boss retry counts | guess |
| 8 | 256 | `ChangeBanc`, `OnLoadGameSaveData` | area change; loading a save | likely |

The conditions around each call were not read. Clearing at the title screen does not lose saved progress: the save is read again afterwards.

**Conflicting evidence:** a comment in the Hyrule Survivors mod says a chest with value 24 does not survive leaving, and gives its own chests 8. The saves above contradict that for the game's own chests.

## All values

| Value | Keys | Bits |
|---:|---:|---|
| 0 | 1,474 | none; 1,408 of these are never saved |
| 1 | 183 | 1 |
| 2 | 105 | 2 |
| 4 | 17 | 4 |
| 8 | 11,454 | 8 |
| 9 | 525 | 1 + 8 |
| 10 | 7 | 2 + 8 |
| 11 | 19 | 1 + 2 + 8 |
| 16 | 1 | 16 |
| 24 | 7,203 | 8 + 16 |
| 25 | 676 | 1 + 8 + 16 |
| 32 | 337 | 32 |
| 33 | 125 | 1 + 32 |
| 40 | 2 | 8 + 32 |
| 88 | 2,444 | 8 + 16 + 64 |
| 160 | 16 | 32 + 128 |
| 264 | 53 | 8 + 256 |
| 280 | 1,911 | 8 + 16 + 256 |
| 288 | 102 | 32 + 256 |

Total 26,654 keys. The values and counts are confirmed from the key list. Examples per value: [gamedatalist-record-formats.md](gamedatalist-record-formats.md). How enemies use them: [enemy-spawns.md](enemy-spawns.md).

## Still to test in game

- What clears 88 and what bits 4, 6 and 7 react to.
- Whether dying, an item warp or a reload clears 280.
- Whether shop stock really returns on a new day.
