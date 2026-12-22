# Ordinary chests and the six trap chests

[Machine-readable](../data/chest-evidence.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the data files; no chest was opened.

**Of the 138 dungeon chests with a room, 132 are ordinary and each has its own `IsTreasureBoxOpen` flag. The other six are a different actor, `Obj_TBox_A_04`, and have no such flag. Each trap has a flag of its own instead, in its logic group.**

## The check

All 138 were joined by exact placement ID, dungeon and room:

| Source | Agrees |
|---|---:|
| [areas.json](../data/areas.json): dungeon, room, actor, contents | 138 of 138 |
| [randomizer-crossref.json](../data/randomizer-crossref.json) `chestAudit`: dungeon, room, flag | 138 of 138 |
| [Public scene list](https://github.com/tustin2121/OoT26-docs/blob/4466f1a18c955d4e9af4e2b178c8b798f6464495/src/data/1.0.0/scene_index.json) (1.0.0): dungeon, room, actor | 138 of 138 |
| [Public drop list](https://github.com/tustin2121/OoT26-docs/blob/4466f1a18c955d4e9af4e2b178c8b798f6464495/src/data/1.0.0/drops.json) (1.0.0): actor, item | 138 of 138 |
| [Randomizer trap list](https://github.com/ootrando/ootrr/blob/ac51690817cffe63d3fb201b8ed88cdb935753e0/randomizer/core/src/slice/trap_chests.rs): the same six IDs and actor | 6 of 6 |

These sources were made from the same game files, so they confirm the reading, not the behaviour. The key list has 206 `IsTreasureBoxOpen` flags in the whole game, one for each of the 206 ordinary chest IDs and none for a trap.

## The six traps

| Placement ID | Dungeon | Room | Own flag | Raw ID in the finished save |
|---|---|---:|---|---|
| `876108895472176682` | Spirit Temple | 18 | `0xC78E4DC2` | no |
| `7881496104962067240` | Gerudo Training Ground | 10 | `0x43C7D0D9` | no |
| `3253191540272036329` | Inside Ganon's Castle | 5 | `0xE9D28E15` | no |
| `5732331492537302993` | Inside Ganon's Castle | 12 | `0xE34EE9EA` | yes |
| `11406545451127340703` | Inside Ganon's Castle | 12 | `0x8B299E2F` | yes |
| `17726220643880970879` | Inside Ganon's Castle | 12 | `0x60B5375D` | yes |

## Ordinary and trap compared

| | Ordinary | Trap |
|---|---|---|
| Logic node | `TreasureBox` | `TrapTreasureBox` |
| Respawn policy | `AlwaysRespawn` | `NoRespawn` |
| Open flag | `IsTreasureBoxOpen.<ID>`, saved, reset type 24 | none |
| Other flag | | `AutogenGameDataLogicNode.<…>`, saved, reset type 8, starts false |
| 64-bit keys | ID and ID xor 2, both reset type 24 | the same |
| Opening event | the actor's default or `GetEventName` | `TrapTreasureBoxOpen`, entry point `TrapOpen` |
| Contents | 129 name an item | none named |

**The trap's own flag.** The module `Gimmick_TrapTreasureBox_Set` has a node that creates a flag. Its name is the logic group's ID, the path inside the group and a constant from the module; for all six the result is in the key list and hashes correctly. The names were already in [key-name-recovery.json](../data/key-name-recovery.json), without a link to traps. The [public logic list](https://github.com/tustin2121/OoT26-docs/blob/4466f1a18c955d4e9af4e2b178c8b798f6464495/src/data/1.0.0/logic_rules.json) says this flag is written by the opening event and tells the chest it is open. That is community evidence; the module was not decoded here.

**What the trap does.** Its own files give an attack of power 2 with damage element `0xA7ED3902`, which is the hash of `Frozen`. That word came from a list of 12 guessed element names, so it is a strong lead, not a stated name. It fits the randomizer, which calls these ice traps. Whether it freezes, and for how much damage, was not tested.

**Reward.** The placements name none. The actor has a drop table with one green rupee at 100, and 1 life. Whether that ever drops, for example when the chest is destroyed, is unknown.

## Ordinary chests without a plain item

- `15117164073907033527` (Forest Temple, room 24) and `11182647876438515984` (Training Ground, room 0) name no item. The chest actor's default is `Obj_Rupee_Green`; that they give one is inferred.
- `4961588221597286817` (Training Ground, room 5) names only a check for the bow and a substitute, a medium arrow bundle.

## Two more dungeon chests

[rooms.md](rooms.md) counts 140 dungeon chests, two without a room. Both are ordinary and have the open flag:

- `10743352138513225188`, Training Ground: room 8, from its logic module's name.
- `5306318520835485827`, Forest Temple boss key: unknown. Groups with its module name state rooms 10 and 11.

## Not known

- Whether an opened trap stays open after a reload, and whether it can be opened again. The flag suggests it stays open.
- What the two 64-bit keys of a chest record. Three traps had their raw ID set in one finished save; that could mean opened, destroyed or something else.

One pair settles most of this: step 5e of the [in-game runbook](ingame-runbook.md), with ordinary chest `3750231902048775592` and trap `7881496104962067240` in the same room.

## Run it on your own copy

```
python tools/build_chest_evidence.py --romfs DIR --extract PRIVATE_DIR --sources SOURCES_DIR
```

`SOURCES_DIR` holds the cited files as `<owner>__<repo>/<path>`.
