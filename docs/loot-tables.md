# Loot tables: what drops, and what decides it

[Machine-readable](../data/loot-tables.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the data files, no drop was watched in the running game.

**The files give the ingredients of a drop, not its odds.** They hold every table, weight, replacement rule and placed override, but not the code that draws. So no percentages are given here. What can be said is which tables have only one possible entry (45 of 80 subtables) and which rules can still change it.

| Part | Count | Note |
|---|---:|---|
| Tables / subtables | 102 / 80 | same names, links and values as the public 1.0.0 table |
| Actors with a table list | 194 | no missing references, no loops: tables only point to subtables |
| Placed objects | 2,667 | the public list has 2,666; it leaves out `GerudoThiefStage_Static/11360278373228496431` |
| … without an override | 1,664 | use their actor's own list |
| … naming a table | 535 | every name leads to exactly one table in that actor's list |
| … naming an item | 467 | 5 of them name a table as well; which wins is not stated |
| … with a check item | 9 | chests, see below |
| … naming a flag | 5 | Deku Scrubs in the Deku Tree; what the flag changes is not stated |

No Master Quest file is included: the placed-object folder has none, and the 7 files of `AoC1` were not read.

## How a drop is put together

The settings make sense in this order. The order itself is **inferred from their names**; no file states it.

1. **Which table.** An actor has a list of tables. A placed object can pick one by its `selector` name. Some tables also have a `reason`: `LightArrow`, `Lifted`, `UseAI`, `Normal`, or one unnamed value used only by the `…_Ice` table. So the way something is defeated can switch the table.
2. **Which entry.** Each entry has a weight. Low supplies and earlier bad luck can add to it (next section).
3. **Which object.** An entry with a resource type but no object uses the global default, for example `Hp` → `Obj_Heart`.
4. **Replacement.** If you cannot use the object, it becomes something else, nearly always a green rupee. Entries marked `replaceable: false` seem to skip this.

Two enemies pick a table in their own AI: Like Like (`LikeLike_DekuShield`, `_HyliaShield`, `_GoronArmor`, `_ZoraArmor`, `_TwoDekuHylia`) and Stalchild (`forAdult`).

**51 actors list two or more tables with neither a selector nor a reason**, mostly a normal table plus the all-zero `Drop_Enemy_None`. The files do not say when the second is used.

## Why a weight is not a chance

| Subtable kind | Count | What can be said |
|---|---:|---|
| One entry at 100 | 45 | the only thing it can pick; `replaceConditions` lists what can still swap it |
| Several weights | 18 | not determined; `DropTable_LowLevelEnemy_04` even adds up to 110 |
| Ordered candidates | 9 | lottery type `Max`: a first, second and third choice instead of weights |
| All weights zero | 5 | can only give something if another rule raises a weight |
| Nothing listed | 2 | drops nothing by itself |
| One entry at 10 | 1 | `Obj_TBox`: the resource you lack most, out of magic, arrows or seeds, nuts and bombs |

11 more *tables* have no subtable at all, all of them Like Like tables for tunics and shield combinations.

The global rules that move the weights:

- **Low supplies.** Two levels per resource. `addProbability` is 30 at the severe level (10 for bugs, fairies and Bombchu) and 10 at the mild level (blank for one unnamed resource). Example: hearts with a capacity of 12 count as severe at 8 and mild at 10. Whether these are quarter hearts or something else is not stated.
- **Bad luck.** Each resource has a median and a limit, and each entry a rate (5 for some Ganon and Bongo Bongo entries, 10 for Bongo Bongo's magic). How they combine is code.
- **Area ratio.** `None` 0, `VeryLow` 0.2, `Low` 0.8, `Normal` 1, `High` 1.2, `VeryHigh` 1.4. No other setting that uses these for drops was found, so which area has which ratio is unknown.
- **Bottles.** Carried potions, fairies and milk have coefficients of 4 to 12. The effect is not stated; it plausibly makes the game treat you as better supplied.
- **Grass.** Its own settings: probability 8, interval 120, no units given.

## Replacement rules

| Condition | What it does |
|---|---|
| Full magic, arrows, seeds, bombs, Bombchu, nuts or sticks | that pickup becomes a green rupee |
| Full on fairies (`FairyMax`) | a fairy becomes a heart |
| No condition in the file | a heart becomes a green rupee. It cannot be always, or hearts would never drop; full health is the obvious reading, but the file leaves it blank |
| Not unlocked (`Unlock`) | the pickup becomes a green rupee until its flag is true |
| Two unnamed conditions | one turns bugs into a green rupee; the other gives a green rupee but names no target |

| Pickup | Unlocked by |
|---|---|
| Magic jar (small) | `ScrubBusinessSeed_IsSellingMagicJar` |
| Arrows (all sizes) | `ScrubBusinessSeed_IsSellingArrow` |
| Deku Seeds | `ScrubBusinessSeed_IsSellingDekuSeed` |
| Bombs | `ScrubBusinessSeed_IsSellingBomb` |
| Bombchu | `ScrubBusinessSeed_IsSellingBombchu` |
| Bugs | `ScrubBusinessSeed_IsSellingBug` |
| Deku Nuts | `Get_StoneOfForest_IsAfter_GoInside_Exp` |
| Deku Sticks | `Sequence_IsChildhood` |

Drops and the business scrubs' stock share these flags. One table, for bugs under lifted rocks and grass, has `keepOnUnlock` and so seems to skip this rule.

## Chests with a check item

9 chests name an item to check and a substitute. Community notes report that you get the substitute once you own the checked item (for example rupees instead of a second Deku Shield). The files fit that but do not state the direction.

## Randomness

- Lottery types: `Max` (9 subtables), `Probability` (2), not set (69).
- No seed, generator or fixed sequence was found in the drop files. The draw is a call into the game code (`QueryDropGetLotteryActorName`), so seeds and manipulation cannot be judged from here.

## Unnamed numbers

Four of the 41 numbers have no name yet; they are written `hash:<number>`. `hash:798871343` is a resource type whose thresholds (capacity 30, 40, 50) match quiver sizes, so it is probably arrows only. `ArrowOrDekuSeed`, `VeryHigh` and `VeryLow` were found by trying word combinations; `hashes` in the data says how each name was found.

## Needs a check in the game

- Which entry wins when weights do not add up to 100.
- Whether hearts turn into rupees at full health.
- The ratio of each area, and how fast bad luck builds up.
- What wins when a placed object names both a table and an item.

## Run it on your own copy

```
python tools/romfs_extract.py extract --romfs DIR --out PRIVATE_DIR
python tools/build_loot_tables.py --romfs DIR --extract PRIVATE_DIR
```

Sources: [tustin2121/OoT26-docs](https://github.com/tustin2121/OoT26-docs/blob/4466f1a18c955d4e9af4e2b178c8b798f6464495/src/data/1.0.0/drops.json) for the comparison; [mrissaoussama/oot26-save-editor](https://github.com/mrissaoussama/oot26-save-editor/blob/fe630bb3539c88c5525d3e37bc36bd0c203e2815/tools/build_drops.py) for candidate names, each checked here by hashing. Its label `ArrowOrSeed` is not the hashed name; `ArrowOrDekuSeed` is. Chest behaviour: [PracticeROM/sloperina](https://github.com/PracticeROM/sloperina) `docs/FINDINGS.md`.

**Versions read:** sloperina is [PracticeROM/sloperina](https://github.com/PracticeROM/sloperina/blob/0459b7a2bff5e0aa4fe44173436730cfab6d11b6/docs/FINDINGS.md) at `0459b7a2`.
