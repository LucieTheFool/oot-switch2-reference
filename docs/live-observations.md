# Live telemetry: what a running port reports, and where the values live

[Machine-readable](../data/live-observations.json) · [Parser](../tools/telemetry.py) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from source files. No running game was watched for this page.

**Longshot can stream Link's position, facing, camera, map, age, life, rupees and any 64 save keys you name. It does not send enemy life, room, floor or dialogue.** Its `event` field is true for cutscenes, conversations and map changes alike, so it is not a sign of dialogue.

## Versions

The pinned commit `a2dc5385` **is** the release v3.1.1, so there is no difference to explain. The other releases, compared by file hash:

| Release | Telemetry compared with v3.1.1 |
|---|---|
| v3.0.0 | same output; one comment line differs |
| v3.1.0 | same commit |
| v3.2.0 | same files |
| v4.0.0, v4.1.0, v4.2.0 | the event is named `game` instead of `oot`; v4.2.0 has the same fields. Rewritten in Rust |

Everything below is from v3.1.1 unless it says otherwise.

## The stream

One JSON object per line. A client subscribes with `events: ["oot"]`; samples come at least `every` frames apart (60 by default).

| Field | Meaning | Game key |
|---|---|---|
| `t` | seconds on the host's clock, not game time | |
| `frame` | frames presented so far; restarts with the game | |
| `map` | map name | `Sequence_CurrentBanc` |
| `pos` | x, y, z in metres; in a cutscene, the actor's position | |
| `facing` | degrees, 0 toward +z, 90 toward +x | `Player_Rot_For_Map` + 180 |
| `camera` | camera yaw, same zero | |
| `event`, `loading` | some event runs; a map loads | `loading`: `Sequence_IsLoadingBanc` |
| `age` | `child` or `adult` | `Sequence_IsChildhood` |
| `life`, `max_life` | quarter hearts | `PlayerStatus.Life`, `.MaxLife` |
| `rupees` | rupees held | `PlayerStatus.CurrentRupee` |
| `prompt`, `music` | A button action, music | `0x9824206C`, `0xCAD3FFE5`, names not known |
| `flags`, `changed`, `more` | watched keys; keys that changed; how many changes were dropped | |

- `null` means the value could not be read.
- Nothing is sent while Link is not updated: title screen, pause, load. Silence is normal.
- The outer `frame` is when the line was sent, `game.frame` when it was sampled.
- A watched number does not say whether it is a Bool, Int or UInt. A watched Enum is `#` plus the hash of its value.
- `changed` can miss a value that changes and changes back between two scans, and holds 32 changes at most.

## The parser

`python tools/telemetry.py capture.ndjson`, or `-` for standard input. It only reads what it is given: no connection, no attaching, no writing to a game. It was written from the format description, not from Longshot's code.

| Case | Result |
|---|---|
| Line split over several reads | joined |
| Last line cut short | reported, never guessed |
| Broken line | reported, the next one is read normally |
| Value missing | `null`, and `missing` says `unreadable`, `not-sent`, `wrong-type` or `not-in-format` |
| Frames between samples | `gap.late` counts frames beyond `every`; that can be a pause or load as well as lost samples |
| Reconnect, or frame counter going back | new `session`; nothing is compared across it |

`room`, `floor`, `dialogue` and `enemies` are always `null` with `not-in-format`.

## Where values live in memory

For 1.1.1, as offsets from the main module. "Ours" is [runtime-state-locations](runtime-state-locations.md).

| Value | Location | Sources |
|---|---|---|
| Position | actor + 0x31C, three floats | Longshot, sloperina, ours agree; Atlas reads a second object with the same position |
| Facing | see above | Atlas counts from the other side: Atlas = 180 - Longshot, from the formulas |
| Event running | `[[0x4C7E090]] + 0x68` is not 0 | Longshot and sloperina agree. **Ours lists this as not found** |
| Message window | UI screen `MessageDialog_00`, state at + 0x2F8: 2 to 6 while text or a choice is up, 12 closed | sloperina, read live by its author. **Ours lists this as not found** |
| Dungeon room | key `DungeonRoom` (`0x9B529F63`), -1 outside a dungeon | sloperina and [save-format](save-format.md) |
| Menu screen | Enum key `0x578D41E1` | sloperina |
| Clock | `[[0x4C7E898]] + 0x578`, a function returns the seconds | sloperina and ours agree |
| Enemy life | `[[actor + 0x270] + 0x2B8]`; current at + 0x1C10, maximum at + 0x1C18, number at + 0x8 of each | sloperina, checked in game by its author |
| Floor | not found in any source | |

`DungeonRoom` and `0x578D41E1` are save-store keys, so Longshot can send them: put them in `flags`.

## Where sources disagree

| What | Ours | Others | State |
|---|---|---|---|
| `main+0x4E90D90` | not an actor list | sloperina: the actor manager, its tree at + 0x38 walked in game with 140 to 1,000 actors | open; theirs is the stronger evidence |
| `main+0x4B4C460` | the Player vtable | sloperina: the Life component's vtable. Longshot: an actor vtable that other actors share | open; it does not identify Link by itself |
| `main+0x4C7E0D0` | not described | Longshot calls it the actor manager in one file and a pouch singleton in another; sloperina uses it to change equipment | open |

The existing file was not changed. Hookshot is not compared: its pinned file is a save editor catalogue with no running-game location.

## Needs a running game

- Does the tree at `[0x4E90D90] + 0x38` give named actors?
- Which object has `0x4B4C460` as its first 8 bytes?
- When does `DungeonRoom` change at a door, and does it tell floors apart?
- Message window state through a conversation, a cutscene without text and a map change.
- Is `loading` ever sent as true, or do samples only stop?
- `facing` against Atlas's yaw at one spot.
- Same output on Windows and Linux?

Rebuild: `python tools/build_live_observations.py --longshot <clone> --sources <pinned copies>`. It stops if a quoted fact is no longer in its source, a key name does not match its hash, or a slot differs from ours.

**Versions read:** [ItsNotRexed/Hookshot](https://github.com/ItsNotRexed/Hookshot/blob/38b90dfe70abcd9e9a9c09d17b70808c16f0153d/nx2/saveedit/oot_catalog.py) at `38b90dfe` was read and gives no location in the running game.
