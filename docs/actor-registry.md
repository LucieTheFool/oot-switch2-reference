# Actor registry: every actor, its parent and its gameplay parts

[Machine-readable](../data/actor-registry.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the data files, not checked in the running game.

**The game has 8,373 actor packs. 1,278 of them take part in play; the rest is scenery, effects and cutscene props.** 2,422 inherit from another actor, up to five levels deep. There are no broken parents and no loops.

| Category | Actors | | Category | Actors |
|---|---:|---|---|---:|
| terrain | 5,358 | | equipment | 88 |
| object | 1,047 | | cutscene | 78 |
| effect or sound | 419 | | animal | 58 |
| npc | 382 | | projectile | 50 |
| item | 277 | | boss | 29 |
| other | 262 | | mid-boss | 14 |
| compendium | 173 | | link | 4 |
| enemy | 134 | | | |

**The category is ours, not the game's.** It comes from the actor's name; the files give every actor the same class, `GameActor`. A boss's extra parts (arms, eggs, dummies) are separate actors, so 29 is not a count of fights.

## What is in the file

- `actors`: all 8,373, one line each: direct parent, category, how often it is placed in the scene files, and which gameplay components it ends up with after inheritance.
- `details`: the 1,278 with life, a weapon, a shield, armour, a projectile, an attack, item data or something to ride. For each: all parents, max life, side (`affiliation`), item category and attack file.

Use the actor name as the key when linking other tables. It is unique.

In `details`, each component names its file. Two fields say where it came from:

| Field | Meaning |
|---|---|
| `from` | inherited: the parent that states it |
| `replaces` | this actor (or the one in `from`) states it over an older one, which this names |
| neither | the actor states it itself, and no parent did |

`switchedOff` lists components set to an empty value. That means "none", even when the parent has one; it is not the same as never mentioned. The files do this 1,346 times over all components.

## Max life

697 actors have a life component.

| Where the number comes from | Actors |
|---|---:|
| `life-file`: the actor's own life parameters | 272 |
| `resource-database`: only the game's summary table has one | 425 |

All 425 of the second kind say exactly 100. **Treat that 100 as a default, not as measured health**: most are villagers and targets nobody can kill. Where both sources exist they agree every time.

## Compared with the public 472 entries

[tustin2121/OoT26-docs](https://github.com/tustin2121/OoT26-docs/blob/4466f1a18c955d4e9af4e2b178c8b798f6464495/src/data/1.0.0/actor_stats.json) `actor_stats.json` (game version 1.0.0) has 472 entries: 106 enemies, 32 bosses, 48 weapons and items, 3 Link, 283 other. That is a selection, not the number of actors.

- 471 are actors, and all 471 are here with details. The other one, `_Global`, is the game-wide drop settings.
- By the rule that table uses, 14 more belong in it: `Animal_SuperCucco`, seven `Animal_Cucco` and six `Animal_Dog` actors. Their life parameters sit in the shared pack, which [its generator](https://github.com/mrissaoussama/oot26-save-editor/blob/fe630bb3539c88c5525d3e37bc36bd0c203e2815/tools/build_actor_stats.py) does not read.

## What is not known

- **Whether an actor is really used.** `placed` counts scene files only. 916 actors are placed nowhere; events, other actors or code may still create them, or they may be leftovers.
- 13 base actors are missing from the game's resource database (`notInDatabase`). They look like templates that only exist to be inherited from.
- `Item_Wallet_Small` is a parent of two wallets but has no pack of its own; its data sits inside theirs.
- Some component files are not in the actor packs (`componentFilesNotInPacks`), mostly system settings every actor shares. Their contents were not read.
- What the actor code does with these values.

## Run it on your own copy

```
python tools/build_actor_registry.py --romfs DIR --baseline actor_stats.json
```

`DIR` is an extracted romfs folder of your own 1.1.1 game; see [remake-extract.md](remake-extract.md). Without `--baseline` the comparison is left empty. Master Quest files are not read.
