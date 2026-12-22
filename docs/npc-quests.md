# NPC schedules, dialogue choices and quest outcomes

[NPCs, schedules, quests](../data/npc-quests.json) · [Dialogue choices](../data/npc-quests-choices.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the data files, not checked in the running game.

**Most NPCs have a schedule, but few follow the clock.** Of 379 `Npc_` actors, 318 name a schedule file. 69 of those have different start times in a day; most others change with story flags only. A quest step can swap an NPC's schedule for another one.

| What the files say | Actors | Without templates | Meaning |
|---|---:|---:|---|
| `scheduled` | 274 | 193 | placed in a scene, and the schedule has at least one action |
| `staticOnly` | 18 | 16 | placed, but no schedule or one without an action |
| `scheduleOnly` | 11 | 7 | has a schedule, but no scene file places it |
| `neither` | 76 | 40 | no placement and no action; 29 of the 40 are `Npc_Equipment_*` props |

A template (`isTemplate`) is an actor other actors inherit from. `staticOnly` means the files hold no timetable, **not** that the NPC is always there: flags, logic modules and code can still remove it. An actor that is not placed can still be created by an event or by code.

The 16 `staticOnly` actors: `Npc_Hylia_079_Child` to `082_Child`, `Npc_Hylia_Fishman_001_Adult`, `Npc_JabuJabu`, `Npc_Zora_004_Frozen`, `Npc_Zora_008_Frozen` and eight `Npc_Invisible_*` helpers. The 7 `scheduleOnly`: `Npc_Goron_007_Adult` to `010_Adult`, `Npc_Hylia_019_Shop_Adult`, `Npc_Hylia_050_Adult`, `Npc_Hylia_Zelda_Adult_Scalable`.

## Schedules

502 files: 315 in `Component/AIScheduleParam`, one per actor or shared, and 187 in `Pack/AIScheduleParam.pack.zs`, of which quest steps use 182.

| Kind | Files | Meaning |
|---|---:|---|
| `timed` | 87 | some block has two or more start times |
| `conditional` | 172 | changes with flags, not with the hour |
| `fixed` | 189 | one block, no times to choose from |
| `talkOnly` | 37 | conversations but no action |
| `empty` | 17 | nothing |

A schedule has a `default` block and `conditional` blocks, each tied to a flag or saved expression (`mustBe` false: the flag must be off). A block has `slots` (start time, division, action) and `events` (what plays on talking, coming near, or when NPCs gather). `slots: null` means the file has no list, `[]` an empty one.

Example, `Npc_Hylia_005_Child` in the child Market: from 07:00 `Wander1`, from 21:30 `GoBackHome`. After `DoorOfTime_IsAfterStep03_AND_SageOfForest_NotCompleted_Exp` another block applies, with 08:00 and 20:00.

- **Actions:** `Action1` to `Action10`, `Sleep1` and `GoBackHome` have the same names as anchors (`AnchorAction1` …) linked to the placed NPC. A placement lists its `anchors`. `actionsWithoutAnchor` lists numbered actions with no such link; what the NPC does then is not known.
- **Action `null`:** the file names none. Probably the NPC stays where it is placed.
- **Inferred, not stated:** a slot lasts until the next start time, and the last one runs past midnight.
- **Inferred, thin evidence:** when several conditions hold, the *last* one in the list probably wins. In 5 pairs a later condition is a special case of an earlier one, and would never be used if the first match won. No pair is the other way round. 318 pairs can hold together without one containing the other, and 100 could not be tested (`conditionOrder`).
- **Names of numbers:** divisions and actions are stored as hashes. Each name in `names` is a whole string in the game's code module and hashes to the stored number exactly.

## Placements

405 placements of `Npc_` actors: 168 in child scenes, 184 in adult scenes (41 of those in the burnt Kakariko or thawed Zora's Domain variant) and 53 in scenes whose name gives no age (`age: null`). 58 have a `presence` flag that must be on or off. `logicConditions` holds what a logic module asks before it switches the actor, from the [event graph](event-graph.md).

## Dialogue choices

742 choices in 163 event charts: 514 with two answers, 156 with three, 71 with four and one with eight. In 400 of them the answers lead to different effects.

- `messages` are the labels of the text shown before the question. The text itself is not here. 45 choices have no fixed label.
- `answers[].effects` lists what can follow: items, rupees, quest steps, flags and events, up to the point where the same question is asked again. `via` names the called entry point that does it, `when` the further questions on the way. An effect without `when` can still depend on questions inside the called entry point.
- `amount` below zero is taken from the player. `null` with `unknown` means the caller or a save value decides.
- `hidden` lists the flags that remove an answer (32 choices). Answer N is matched to `ChoiceExcludeGameDataN+1` by position; that is inferred.

Answers that can be missing:

| Where | Hidden when |
|---|---|
| Business Scrubs (`Enemy_Scrub_Business_*`) | that item's flag is on |
| Bottle buyers `Npc_Hylia_046`, `Npc_Hylia_048` | the player has no bottle with that content |
| Shopkeepers (Goron, Kokiri, Zora, Hylian) | `Disable_Select_ZeldaNotes` is on; removes the third answer |
| Sharp and Flat (`MelodyGet_Sun_SubEvent`, `SharpFlatSpiritTalk_EraseObject`) | the `HaveTalked_Special` flag of that topic is on |
| `SimpleShop` | a flag the calling shop names |

## Quests

45 quests with 311 listed steps. The end is a separate value, `Complete`, which the step list leaves out (`notInStepList`); 29 quests reach it. The 16 that do not are the 14 minigames, the boss rush and the running race, 14 of which can go back to an earlier step instead. For `MiniGame_DiggingHole` and `SubEvent_AllBossBattle` neither an end nor a way back was found.

The 20 quests with `countsForCompletion` are exactly the 20 entries of the [Threads of Time](threads-of-time.md) log.

Each step has `movedBy` (entry point or logic module, direction, conditions, and `sameWay`: goods that change hands on the same way through the chart), `schedules` (NPCs that get another schedule in this step) and `forcedBy` (a flag that forces it).

### Branches and alternate endings

| Quest | What branches |
|---|---|
| `SubEvent_MaskSalesman` | Four masks in turn (Keaton, Skull, Spooky, Bunny). The buyers pay 15, 10 and 50 rupees; the last one hands over `Obj_Rupee_Gold`. The shop then takes 10, 20, 30 and 50, and the quest only goes on if the player has that much. **Each sale has an ending without pay:** a check of the wallet leads to an extra question, and saying yes still takes the mask and moves the quest on, but no money step follows. That the check is about a full wallet is read from its name (`EventQueryCheckLoseMoneyIfSellSome`). |
| `SubEvent_GetSwordBigGoron` | A choice decides 11 of its steps. |
| `Get_Epona` | Completes by four ways out of the ranch: exits A, B, C and the main gate. |
| `AllSage` | Completes by two entry points. |
| `SubEvent_FindRichard` | Two talk entry points lead to step 01; the end gives `Obj_Heart_Piece`. |

**Prerequisites:** five quests name a flag they depend on (`needsFlag`):

| Quest | Flag |
|---|---|
| `DoorOfTime` | `Goto_HyruleCastle_IsCompleted_Exp` |
| `MiniGame_HorseRace` | `Get_Epona_IsCompleted_Exp` |
| `Minigame_FindOutCucco` | `Goto_HyruleCastle_IsAfter_Step03_02_Exp` |
| `SubEvent_FindRichard` | `Npc_Hylia_Soldier_003_GateOpen` |
| `SubEvent_GetFireArrow` | `SageOfWater_IsAfter_Step08_Exp` |

**Lockouts:** no quest file has a field that closes a quest for good. What the files show is hidden answers, `presence` flags and steps that go back (15 quests). Whether a player can lose a reward for good was not tested.

## Not known

- **49 steps have no cause in the files read** (`unknown`), 28 of them the first step of a quest. `Ready` is probably set by code. The other 21 include the four `StepNN_Hint` steps of the mask quest.
- In five minigames a logic module sets a step it picks while running (`movedToUnknownStep`).
- `EventQueryTimeDivision` asks for the time of day in 86 places; which answer means night was not worked out.
- Whether code overrides a schedule, and what happens to an NPC in view when its slot changes.

To check in game: stand near `Npc_Hylia_005_Child` past 21:30, and pick an NPC with two overlapping conditions to see which block it uses.

## Compared with others

- **Kabosune/oot-remake-modding**, `docs/event-flow.md`: counts 149 files with `EventQueryTalkChoice2` and 71 with `…3`. This has 146 and 68. The difference is three `.110` files, byte-for-byte copies of other charts, which are not counted here.
- **ootrando/ootrr**, `data/locations.json` (commit `ac516908`): none of its 439 placement IDs is an NPC. It lists chests, tokens, pots and similar, so it can neither confirm nor contradict the NPC rewards here.

No Master Quest scene file was in the copy, so none had to be left out.

## Run it on your own copy

```
python tools/romfs_extract.py extract --romfs DIR --out PRIVATE_DIR
python tools/build_npc_quests.py --romfs DIR --extract PRIVATE_DIR --community LOCATIONS_JSON
```

It also reads the published `data/event-graph*.json`. Without `--community`, `comparison` is `null`.

**Versions read:** [Kabosune/oot-remake-modding](https://github.com/Kabosune/oot-remake-modding/blob/df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498/docs/event-flow.md) at `df9c4268`.
