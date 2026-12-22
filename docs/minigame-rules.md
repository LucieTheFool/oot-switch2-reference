# Minigames and fishing: prices, scores, prizes

[Table](../data/minigame-rules.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the data files, not played.

16 games with their price, timer, score limits, prizes and saved records. Each row in the table names its chart, step and condition. What was not found is listed per game (`notFound`) and [below](#not-known).

**Timers count 60 per second.** Local saves hold the same time twice, raw and as minutes and seconds: 7814.1 is 2:10.23. All 6 different times agree.

## Games

| Game | Price | Goal | Prize, first | Prize, later |
|---|---:|---|---|---|
| Bombchu Bowling, child | 10 | hit the third target | Bombchu bundle, then bomb bag, then Piece of Heart | 20 rupees |
| Shooting gallery, child | 10 | 10 hits | bullet bag | 20 rupees, hard mode 30 |
| Shooting gallery, adult | 30 | 10 hits | quiver | 50 rupees, hard mode 70 |
| Treasure chest shop, child | 10 | right chest 5 times | Piece of Heart | 20 rupees |
| Horseback archery, adult | 30 | 750 points | Piece of Heart | |
| | | 1,400 points | quiver, plus the Piece of Heart if still missing | 50 rupees |
| Malon's hurdle race, adult | | under 40 s, then beat your record | none in this chart | 20 rupees |
| Ingo's race, adult | 20 | reach the goal before him | see `Get_Epona` | |
| Talon's Cucco game, child | 10, retry 5 | find them within 30 s | milk in a bottle | milk, needs an empty bottle; 30 rupees to buy it |
| Cucco gathering, child | | all 7 in the pen | empty bottle | 20 rupees, after 72 game hours |
| Dampé's race, adult | | reach the end | Hookshot | see below |
| Grave digging, child | 10 | luck | Piece of Heart | rupees |
| Diving, child | 10 | first 5 rupees in 40 s, later 10 in 80 s | Silver Scale | 20 rupees |
| Frogs, child | | see below | | |
| Skull Kid, child | | see below | | |
| Running race, adult | | reach the goal | 50 rupees | 20 rupees |
| Find Richard, child | | bring the dog back | Piece of Heart | 5 rupees, after 72 game hours |

- **Bags and quivers:** you get the medium or the large one, depending on whether the medium one is already in your pouch.
- **Archery points:** ring 30, 60 or 100, pot 100.
- **Hurdle race:** the timer stops at 3 minutes. Each missed hurdle adds a penalty with a base of 5.
- **Dampé's race:** the first win gives the Hookshot. After that a time of 1:00 or less gives the Piece of Heart. Slower gives the 5 rupee chest. Once you have the Piece of Heart, the better chest has 20 rupees.
- **Chest shop:** in each pair a draw with chance 0.5 swaps the two chests. A wrong chest has 1 rupee in three rooms and 5 in two. The keeper asks for the hour first and only offers the game between 20:00 and 06:00. After a win he checks whether 12 game hours have passed.
- **Digging:** rates in the chart are for rupees only. The second draw gives a rupee in 95 of 100, split 18 green, 38 blue, 32 red, 12 purple. A richer spot can be offered for 5, 10 or 20 rupees more.
- **Running race:** the runner's own record starts at 2:18. The chart seems to give the prize for any finish; five branches lead there and none is required.
- **Frogs:** the first five songs give 5, 10, 15, 20 and 30 rupees, in the order you play them. The Song of Storms gives a Piece of Heart. The bug game after that gives a Piece of Heart, then 5 rupees.
- **Skull Kid:** 5 notes give 5 rupees, 6 notes give 20, 8 notes give a Piece of Heart, later 5 rupees.

## Fishing

10 rupees as a child, 30 as an adult. The prize depends on the fish you keep:

| Size kept | Child | Adult |
|---|---|---|
| under 40 cm | 5 rupees | 5 rupees |
| 40 to 49 cm | 20 rupees | 20 rupees |
| 50 cm and more | **Piece of Heart**, later 20 rupees | 50 rupees |
| 60 cm and more | | **Golden Scale**, later 50 rupees |
| Hylian Loach | Piece of Heart if still missing, else 50 rupees | Golden Scale if still missing, else 50 rupees |

A bass caught with the Sinking Lure gives **no prize**: every size branch ends in a remark. A Loach caught with it gives 50 rupees, never the Piece of Heart or the scale.

**The pond** has 18 bass and 1 Loach for each age:

| | Child | Adult |
|---|---|---|
| Small | 9 of 26 to 32 cm | 9 of 30 to 45 cm |
| Medium | 6 of 40 to 45 cm | 5 of 50 to 55 cm, 2 with the limits reversed (50, 45) |
| Large | 3 of 55 to 59 cm | 1 of 60 to 75 cm, 1 of 65 to 75 cm |
| Loach | 76 to 99 cm | 76 to 99 cm |

The records to beat start at 40 cm (child) and 45 cm (adult).

**What helps:** the fish have own values for rain, dawn or dusk, and the Sinking Lure. Interest at the start and bite distance:

| | Big fish | Small fish | Bite distance |
|---|---:|---:|---:|
| Normal | 50 | 70 | 0.7 |
| Dawn or dusk | 70 | 80 | 1.5 |
| Rain | 70 | 80 | 1.5 |
| Sinking Lure | 90 | 95 | 1.5 |

- **Rain** at the pond comes after 3 to 5 games. The logic draws the number: 4 in half of the draws, 5 in a quarter. In the last quarter it writes both 3 and 4. As an adult it also rains until you have left the Water Temple.
- **Sinking Lure:** it lies in one of 5 places, 20 % each. It appears only after you have won the Piece of Heart or the scale.
- **Jumping:** a hooked big bass or Loach throws the lure in 45 % of its jumps, by the name of the value.

## Compared with other sources

The easy-fishing mod names the original values it changes: 45 % jumps, bite distance 0.7, 180 and 60 frames to hook. All match the files here. The community list of catchable things is about bottles, not about the pond.

## Not known

- **Good fishing hours.** The program decides them; no file has them.
- Shots, arrows and Bombchus per game.
- The chance of the Piece of Heart when digging.
- How a fish gets its size inside its range, and what the reversed limits do.
- How long you have for each note with the frogs and Skull Kid.
- Whether the frame values of the fish also count 60 per second.

**Without rules here:** the bottle lesson in the Market, the boss rush and the mask trade. The first two are marked as minigames in the quest table.

Good in-game checks: pond at 05:00 and 18:00, one digging series, and a slow finish in the running race.

## Rebuild

`python tools/build_minigame_rules.py --romfs DIR`. Source: citation 125 in the [source registry](source-registry.md), used to find where the values are.
