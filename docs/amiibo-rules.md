# Amiibo: rewards, restrictions and the daily limit

[Machine-readable](../data/amiibo-rules.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the data files and the program. Nothing was scanned.

**A figure with a daily limit works once per calendar date, not once per 24 hours. The two mask figures have no daily limit. A figure that matches no reward row is refused.**

This page holds no figure data and no way around the checks.

## Before a scan

1. The amiibo setting must be on (`OptionData.IsUseAmiibo`).
2. The amiibo button must be owned (`IsGet.Pouch_Amiibo`). The only chart that gives it is `Goto_HyruleCastle`, in the owl scene.

## Rewards

| Matches by | Value | Reward | Items | Daily limit |
|---|---|---|---:|---|
| product number | `NumberingID_1277` | mask `Obj_Mask_Amiibo0` | 1 | no |
| product number | `NumberingID_1279` | mask `Obj_Mask_Amiibo1` | 1 | no |
| series | `AmiiboSeriesID09` | pickups | 3-5 | yes, likely |
| character | Link, Zelda, Ganon | pickups | 3-5 | yes, likely |

The rows of [items.json](../data/items.json) equal the game's own reward file. The first matching row in list order counts. The file switches the limit off for the two masks and says nothing for the other rows; that nothing means "on" is inferred. The pickup list with its weights is in the data file.

## Accepted or refused

| Situation | Result |
|---|---|
| matches no row | refused as unsupported |
| limited, not used today | accepted |
| limited, already used on this date | refused |
| limited, and the console clock was changed by the user | can be refused |
| a matching row without a limit | accepted, also on the same day |

- "Today" compares year, month and day. Used at 23:59, a figure is free again when the date changes.
- At which hour the date changes for the game was not found.
- Nothing that was read ties the limit to the time of day in the game.
- The program names three refusals: not today, unsupported, not here. Which one appears when is inferred from the names.

## What the save keeps

`AmiiboData.TouchLog` in `progress.sav` has 256 entries, so the log belongs to the save slot. Each entry holds a hash that stands for the figure, product number, character, character family, date and time of the last use, and a use count.

- Two scans are the same figure when the hash is equal. If the hash is all ones, the three ids must be equal too.
- An accepted scan goes to the figure's own entry, else the first empty one, else the one used longest ago.
- A known figure's count goes up by one. A figure that replaces an old entry starts at one.

The key list names 30 product numbers, 12 characters and 10 character families besides `Unknown`. Being on that list does not mean a figure has a reward.

## The masks in the story

Event charts check for a worn amiibo mask in 29 charts. 28 charts set a talk flag for it and 4 ask for that flag. Mask 0 and mask 1 are ordinary items afterwards, see [item-acquisition.md](item-acquisition.md). A third mask exists only as leftover names.

## Compared with other sources

| Source | Result |
|---|---|
| [zelda-notes-medals.md](zelda-notes-medals.md) | also found the log struct; the medal's own counter is still unknown |
| Hookshot `oot_catalog.py` [183] | lists the same two masks, no third |
| Community flag lists | hold the same log fields, no rules |

Emulator settings that skip checks were left out on purpose.

## Not known

| Question | Needs |
|---|---|
| Whether the series and character rows really have the daily limit | two scans on one day |
| The hour the date changes, and the time zone | a scan just before and after midnight |
| How weights become chances | the drawing code |
| A second way a used-up scan can end | the code of that step |
| Where scanning is blocked | in-game checks; the area key is set but no file reads it |
| Whether the third mask will come | a later game version |

## Run it on your own copy

```
python tools/romfs_extract.py extract --romfs DIR --out PRIVATE_DIR
python tools/build_amiibo_rules.py --romfs DIR --extract PRIVATE_DIR
```

The scan rules are written down in the tool, with the source of each; they are not extracted.
