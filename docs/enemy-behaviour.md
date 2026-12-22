# Enemies: how they notice, move, attack and die

[Machine-readable](../data/enemy-behaviour.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the files, not checked in the running game.

**The game's own files say which attack an enemy may pick, when, and with what weight.** 116 enemies use the shared fighter system, 55 have one graph of their own, 164 are gallery copies and 7 have no AI at all.

| | Count |
|---|---:|
| Enemy actors | 342 |
| Fighters: normal / mini-boss / boss class | 92 / 10 / 14 |
| Sequences (what to do in a state, in order of conditions) | 227 |
| Attack lists / choices in them | 75 / 331 |
| Fighters that use an attack list | 50 |
| AI graphs reached from an enemy | 1,384 |
| Enemies whose graphs compare their own life with something | 27 |

## How a fighter decides

1. The **brain** graph picks a state: `Wander`, `Wait`, `LandBattle`, `ReturnToHomePosition` and so on.
2. The state's **sequence** is a list of rows. With `UseConditions`, a row is used when its conditions hold; a row without conditions fits always. We take the order as first match wins: the lists only make sense that way, but the rule itself is in the program.
3. A row names a graph and often an **attack list**: steps such as run to 3 units, then attack, each with start, stop and time limits.
4. An **interrupt** graph takes over on damage, stun or guard.

The other 66 fighters choose their attacks inside graphs. The data names those graphs; it does not describe them step by step.

## Fields of an enemy

| Field | Meaning |
|---|---|
| `senses` | Ranges and angles for sight, hearing, touch-near ("intuition") and the wide sensor. `customSets` names other sets an enemy can switch to |
| `territory`, `goesHome` | How far from home it may go, where stated |
| `speeds` | Movement speeds |
| `states` | State and sequence. `form` marks a second set used after a change of form |
| `graphs` | Entry graphs by job |
| `shows` | Topics found by the class names in its graphs, with the graph. Common graphs are shared, so this says "can", not "does" |
| `lifeChecks` | Comparisons with its own life: graph, node number, sign, value. `RemainingPercent` is a share in graphs (0.5 is half) and a percentage in conditions (35 is 35%) |
| `holds`, `shoots` | Actors it brings along or fires |
| `statusFrames` | Length of boomerang, hookshot, light, ice, hammer and burn effects |
| `death` | Name of its death table, the defeat counter it feeds and whether it counts |

A node is found again with the graph name and its number in the file (`tools/ainb.py show`).

Elsewhere: life and what hurts it in [combat-damage](combat-damage.md) (same actor id), places, spawners and respawning in [enemy-spawns](enemy-spawns.md), bosses in [boss-mechanics](boss-mechanics.md).

## Three worked examples

| Enemy | Stated by the files | Inferred |
|---|---|---|
| **Conditional: `Enemy_ShellBlade`** | In battle, the first row runs a do-nothing graph while `Enemy_ShellBlade_IsInactiveBeforeDemo` is set, it did not appear in an event, and the save flag `WaterTemple_Room02_00` is **not** set. Otherwise it fights | One Shell Blade waits for a scene in that Water Temple room |
| **Summoned: `Enemy_DeadHand_Hand`** | Dead Hand holds up to 6. The hand's brain asks for its own death at start unless `DeadHandHand_IsCancelSleepByDeadHand` or a debug marker is set. It has 3 life and feeds no defeat counter | A hand only lives when Dead Hand woke it. Killing hands is not progress |
| **Not a fighter: `Enemy_KotakeKoumeBattleManager`** | One graph, no life, no attack list, no defeat counter. It runs the class `ExecuteKotakeKoumeBattleManagerAI` with an interval of 480 frames and ranges 8 to 19, and tells the room which floor field is burning or frozen | It decides which witch attacks. That is from the class name only |

## Stated or inferred

- **Stated**: numbers, conditions, order, weights, names.
- **Inferred**: anything that says what it looks like in play. `BasicAttack:Chance` is a name, not a described move.
- Two rows can differ by a slip of the developers: in one Stalfos step the sight check has angle 2.5 and distance 180, in every other back step of that list angle 180 and distance 2.5. We publish what is there.

## Names behind numbers

The files store many names as 32-bit hashes. 115 were matched with a word that is in the game files or, for the few in `builtNames`, with a plain word put together by us that hashes to the exact value and fits the field. 8 stay as `#number`.

Graphs call actions by a small number. 14 of 102 numbers are named, from the variations that go with them. This agrees with the community list for 1 Walk, 3 Strafe, 4 Run, 40 Wait and 112 BasicAttack. We could not settle 2, 22 and 73 by this strict rule; [ootrr](https://github.com/ootrando/ootrr/blob/ac51690817cffe63d3fb201b8ed88cdb935753e0/data/enemy_fight_cards.json) calls them WalkBackwards (guess), Turn (read, and seen in play) and Search (guess).

## Compared with the community list

[ootrr's enemy kinds](https://github.com/ootrando/ootrr/blob/ac51690817cffe63d3fb201b8ed88cdb935753e0/data/enemy_kinds.json): 360 records, of which 37 are made for the mod and left out. All 323 vanilla ones exist here, and both companion links (Dead Hand and its hands) are reproduced. Its difficulty weights are mod values and are not used.

## Not known

- **What the death tables do.** They are named, but their files (`System/CombinationDataTableData`) are not among the extracted data.
- **Values a file leaves out.** The program's default applies and is not in the files. Example: at which life Iron Knuckle's armour breaks (`ArmorBreakLife`).
- Whether a node is reached, what a class does, how long an animation takes, and how many frames make a second.
- Loose reaction, chemical and damage files were checked too: they hold no stun or reaction times.

## Run it

```
python tools/build_enemy_behaviour.py --romfs DIR --community DIR --out data/enemy-behaviour.json
```
