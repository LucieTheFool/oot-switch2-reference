# AINB: the game's node graphs

[Parser](../tools/ainb.py) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the files, not checked in the running game.

**All 11,707 `.ainb` files of 1.1.1 parse (5,036 distinct), with no byte in front of the strings left unread.** These files hold the logic of rooms and objects (`Logic/`), of game states such as loading a map (`Sequence/`), and of actors (`AI/` and the actor packs).

| Folder | Files | Distinct |
|---|---:|---:|
| `Logic` | 1,822 | 1,822 |
| `Sequence` | 108 | 108 |
| `AI` | 12 | 12 |
| inside packs | 9,765 | 3,094 |

## What a file says

- **Commands**: named starting points, each with a first node.
- **Nodes**: 210,381 in the distinct files. A node is a class of the game's code, a built-in (sequence, selector, module input or output) or a call of another file (`module`).
- Each node has parameters, inputs and outputs. An input is a constant, a blackboard value, an expression or **another node's output**.
- `child` links say what runs next. A selector's child link carries its case; the last one is the default.
- A `query` node answers a question, such as the value of a flag, for the nodes that read it.

What a class does is in the game's code, not here. The class and parameter names are often clear, but the names are all these files give.

## How the layout was checked

The [public AINB description](https://epd.zeldamods.org/wiki/AINB) covers older games and [ProjectReLink's notes](https://github.com/pixl27/ProjectReLink/blob/6b09809a16ce7bac2b3e2ce5108388d9584eeac0/docs/dev/reference/behaviour-trees.md) cover this one. Both were used as a guide; every field was then tested against the bytes. The parser refuses a file unless all of this holds, and it holds for every file:

| Check | Tested on |
|---|---:|
| Every byte in front of the string pool is read | 62 MB |
| Every string offset is the start of a string | all |
| Child links lead to an existing node, or are marked as leading nowhere (13) | 136,312 |
| Data links match an input of this node or an output that the other node reads | 94,455 |
| An output is marked as used exactly when some input reads it | 151,358 |
| The list of queries of a node equals the query nodes its inputs read | 210,381 nodes |
| Parameter, input and output tables are used up in order, nothing shared or left over | 787,750 rows |
| Every module a node calls is in the file's module list | 10,913 calls |

## Not known

Kept in the output under `unknown`, or with a name that starts with `unknown`:

- the second number of a command (0 in all but 8), node flag bits 2 and 3, the two numbers at the end of a file (`ids`), the count in the module list, and one bit on some data sources;
- extra numbers on the child links of the class `SelectorBSABrainVerbUpdater`;
- expressions: the steps are listed with the public names of format version 2, but this game has version 3. Large constants are given as raw bytes and expressions are not turned into formulas;
- 121 strings that nothing refers to.

## Run it

```
python tools/ainb.py stats --romfs DIR
python tools/ainb.py show  --romfs DIR --file Logic/NAME.ainb
```

`stats` takes about a minute and ends with an error code if any file fails. The output of `show` is game data: do not publish it.
