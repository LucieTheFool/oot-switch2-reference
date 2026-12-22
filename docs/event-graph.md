# Events, cutscenes and flags: what depends on what

[Tables](../data/event-graph.json) · [Edges](../data/event-graph-edges.json) · [Conditions](../data/event-graph-conditions.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the data files, not checked in the running game.

**26,225 links between flags, quest steps, events, event charts and logic modules, with the condition for each one where the files give it.** Every number in the public 1.0.0 tables was reproduced or explained.

Look something up without any game files:

```
python tools/build_event_graph.py --show seen:Dm_Kakariko_0040
```

## Nodes

| Node | Meaning |
|---|---|
| `flag:NAME` | a saved or temporary value of the game |
| `seen:EVENT` | the saved flag `HavePlayedEvent.EVENT`: this cutscene **has been seen** |
| `event:EVENT` | the event itself, as something that can be **started** |
| `quest:QUEST/STEP` | a quest step; `quest:QUEST` is the quest's current step |
| `expression:NAME` | a saved formula over other values; its content is in `expressions` |
| `entry:CHART/ENTRY` | an entry point of an event chart |
| `logic:MODULE` | a node graph from an [AINB file](ainb.md) |
| `object:ACTOR` | placed actors of this kind |

## Links

| Kind | From → to | Count |
|---|---|---:|
| `checks` | chart or module → value it reads | 7,101 |
| `sets` | chart or module → value or quest step it changes | 7,287 |
| `plays` | chart, module or object → event it starts | 1,402 |
| `calls` | chart → chart, module → module, event → its entry point | 6,447 |
| `requires` | object → module that controls it; expression or quest → value it needs | 3,988 |

- 15,334 calls are left out because nothing behind them touches a flag, quest or event.
- `requires` for objects covers only inputs that depend on a flag, quest or seen cutscene.
- A target of `null` means the name is not in the file: 489 links. `unresolved` says why, usually "the name comes from another node".

## Seen, started, finished, running

These are four different things and are never mixed:

| Question | In the data |
|---|---|
| Has it been seen? | `seen:EVENT` |
| What starts it? | a `plays` link to `event:EVENT` |
| Has the one started here finished? | a clause with `state: EventFinish` and the event names |
| Is something running now? | a clause `running: any main event` |

**No file checks whether one particular cutscene is running.** The only such question found is about any main event. Which code sets `HavePlayedEvent.*` when a cutscene plays is not in these files: only 26 of these flags are changed by a chart or module.

## Conditions

`all`, `any` and `not` nest. A node alone means "is true". Other clauses:

| Clause | Meaning |
|---|---|
| `node`, `op`, `value` | comparison; for quests, `after` and `before` are the game's words and whether `after` includes the step itself is not known |
| `query`, `is` | a question to the game's code and the answers that lead on, as raw numbers |
| `state`, `of` | an output of an actor or module, such as `Dead` or `IsHit` |
| `answer_of`, `is` | the answer of another entry point (32-bit values without a known name) |
| `input` | a value the calling module passes in |
| `unknown` | could not be read, with the reason: 1,698 of 17,670 clauses, in 1,401 of 7,206 conditions |

For charts, a condition holds what **every** way from the entry point to that step needs. If other branches also decide but no single answer is needed, that is an `unknown` clause. The way is not checked for a flag that changes in between.

`evaluate` in the tool works out a condition from known values and answers "not known" when an unknown clause decides.

### Which answer means yes

The files number the answers of a question; they do not say which is which.

- **Yes/no questions: 0 is yes, 1 is no.** In 1,100 of 1,102 places where a chart sets a flag behind a check of that same flag, the way there is answer 1 (not set yet). Where it clears the flag, it is answer 0 in 118 of 122. All 11 checks for "seen" in front of playing the same cutscene use answer 1.
- Checks of texts and enum values are read the same way; that was not tested separately.
- **Number questions: 0 is less, 1 is equal, 2 is more.** This rests on few charts, which count a value up one by one.

An answer that a chart does not list is taken to end the chart.

## Compared with the public 1.0.0 tables

| Public table | Theirs | Here |
|---|---:|---|
| Flags used by events | 2,497 | all found; 96 more here |
| Quest step names | 262 | all found; 25 have an empty step because "go back" and "show progress" actions store it under another name or not at all |
| Cutscenes | 335 | 334; the other is the literal text `EventName`, a placeholder. 2 more here |
| Called entry points | 3,194 | all found |
| Event priorities | 2,380 | all equal |
| Logic rules | 8,881 | see below |

94 of the 96 extra flags and the 2 extra cutscenes have names that the caller of an entry point passes in; the public tables do not follow those. The other 2 flags have generated names with a long number.

| Rules by kind | Theirs | Here |
|---|---:|---|
| `set` | 2,106 | 2,105 with the same target and value, plus 1 without a name. 28 more setters exist that nothing triggers |
| `event` | 403 | 403 connected triggers |
| `actor` | 2,846 | 2,829 connected "create" and "delete" inputs. 17 of theirs are doors opening or closing and the like |
| `other` | 3,526 | not counted one by one; only those that depend on a flag, quest or seen cutscene are links here |

In 2,020 of the 2,105 `set` rules the condition names the same values. In the other 85 more values are named here, because the public text cuts long conditions short. None names a value that is missing here.

## Also in the tables

- `events`: 2,380 events with chart, entry point, category and priority. 282 events have a chart but name no entry point: 279 are taken to start at `EntryPoint0` (their links are marked `inferred`), for 3 none could be found.
- **Priority numbers** (such as 300 or 600) in the public table are not in these files; only the names are. 1,236 events have no priority setting.
- `quests`: 45 quests with their steps, the 8 steps with a flag that forces progress, and the 5 quests that depend on a flag.
- `expressions`: 884 formulas, 8 still without a name.
- 65 entry points can end up calling themselves again.
- No link leads to an event, quest step or entry point that does not exist.

## Not known

- Whether a link ever happens in play: these are files, not a recording.
- What most `query` and `state` names do exactly; the names are the game's, the meaning is in its code.
- How long an answer lasts in modules: `Pulse`, `FixInputTrue` and delays are kept as `unknown` clauses with that name.
- Flags that only the game's code reads or writes. 630 flags are only set and 459 only checked in these files.
- 261 cutscene timelines have no chart. They contain no flag or quest names.

## Build it

```
python tools/build_event_graph.py --romfs DIR --baseline OoT26-docs/src/data
```

`DIR` is an extracted romfs of your own 1.1.1 game and is only read. The same input gives the same bytes. Needs `mmh3`, and Python 3.14+ or `zstandard`. Master Quest data (`AoC1`) and the 13 `.110` copies are left out.

Comparison data: [tustin2121/OoT26-docs](https://github.com/tustin2121/OoT26-docs/tree/4466f1a18c955d4e9af4e2b178c8b798f6464495/src/data) at `4466f1a1` (`event_index.json`, `logic_rules.json`, `event_priority.csv`). How those were made was read in [mrissaoussama/oot26-save-editor](https://github.com/mrissaoussama/oot26-save-editor/tree/fe630bb3539c88c5525d3e37bc36bd0c203e2815/tools). The code here is our own.
