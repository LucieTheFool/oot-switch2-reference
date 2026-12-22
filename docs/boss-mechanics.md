# Boss fights: phases, stun windows and what ends them

[Machine-readable](../data/boss-mechanics.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the files, not checked in the running game.

**18 fights: 10 bosses and 8 mini-bosses, with 42 phases or steps.** 36 are stated by the files, 6 are partly our reading; the data marks each one and names the graph and node, the condition or the parameter it comes from. Two fights have no phase in the files and say so.

## How long a boss stays down

Times are in frames, as stored.

| Boss | 1: until the first hit | 2: after that | 3: extra | Extra only below this damage |
|---|---:|---:|---:|---:|
| Queen Gohma | 180 | 130 | 120 | not stated |
| King Dodongo | 180 | 130 | 120 | not stated |
| Barinade | 180 | 30 | 120 | 2 |
| Phantom Ganon | 150 | 130 | 120 | 12 |
| Volvagia | 120 | 130 | 150 | 10 |
| Volvagia, frozen | 300 | 130 | 60 | 12 |
| Morpha | 180 | 10 | 120 | 8 |
| Bongo Bongo | 105 | 196 | 180 | 12 |
| Twinrova | 385 | 130 | 120 | 12 |
| Ganondorf | 300 | 130 | 120 | 12 |
| Ganondorf, final part | 720 | 130 | 120 | 12 |
| Ganon, light arrow | 180 | 65 | 65 | 9 |
| Ganon, tail | 0 | 120 | 0 | 8 |
| Big Octo | 150 | 150 | 0 | 3 |
| Flare Dancer | 90 | 35 | 25 | 2 |
| Meg | 180 | 60 | 0 | 6 |

- The windows run **one after another**. Window 2 comes even when nobody hit during window 1. Window 3 comes only while the damage done in this stun is below the last column.
- Gohma (Deku Nut), Barinade and Big Octo (boomerang) have a further 30 frames tied to the last 40. From the field names: such a hit near the end keeps them down a little longer.
- Ganon also has a set for the finish (12,000 frames each) and one named `SecondHalfBattle` that no graph we reach calls by name. His second actor has 600 / 248 / 240 there instead of 300 / 124 / 120.
- Dark Link has a set (120, damage 8) that none of his graphs uses. Iron Knuckle (Nabooru) has an empty one.

### The reported stun times

[OoT26-docs](https://github.com/tustin2121/OoT26-docs/blob/4466f1a18c955d4e9af4e2b178c8b798f6464495/docs/info/mechanics/boss-ai.mdx) gives two sets that [combat-damage](combat-damage.md) could not find. Both are in the game files, in `Game/DungeonBossCommonParam` inside each boss's pack, a folder the first extract did not cover.

| Reported | Result |
|---|---|
| Twinrova: 385 if not hit, 130 from the first hit | **Reproduced.** But the 130, and the extra 120, also follow without a hit: 635 in all if she is never hit |
| A boss, not named there: 105, 196, then 180 under 12 damage | **Reproduced. It is Bongo Bongo**, the only boss with these numbers |

## Phases

| Fight | Life | What changes, and when |
|---|---|---|
| Queen Gohma | 21 | Back to the ceiling after losing 3 life on the ground. Repeats; no step depends on the life left |
| King Dodongo | 24 | Small Dodongos after a roll: rows for 100%, 70% (2) and 40% (3) of life |
| Barinade | 15 | Four forms: 3 arms gone, then the first jellyfish group, then the second |
| Phantom Ganon | 42 | Off the horse when a counter reaches 4 (three hits, as it starts the attack round at 1). Second attack list at 30% |
| Volvagia | 60 | More holes give a sign: values 36 and 24. Last attack at 18 or less |
| Morpha | 48 | Second half at 50% |
| Bongo Bongo | 56 | No life step. A hit hand waits 720 frames |
| Twinrova | 12 each, then 48 | See below |
| Ganondorf | 70 | 60% (stronger return), 40% (second list), 20% (two attacks change). The final part starts in a stun with 14 life or less |
| Ganon | 36, then 18 | Hands (12 each), then the head (4), then a timer; second actor; a scripted hold; the finish |
| Big Octo | 9 | At 3 or less, more bubbles when it lands |
| Dark Link | 12 | Berserk at 60%, one way |
| Flare Dancer | 42 | Back into the fire each time a third of its life is gone |
| Meg | 24 | Steps by life lost; their number is not stated |
| Gerudo Thieves | 18 each | A low-life attack; the life value is not stated |
| Dead Hand | 18 | Only "unhurt or not" |
| Iron Knuckle (Nabooru) | 40 | Not in the files. When the armour breaks is a value the file leaves out |
| Lizalfos pair | 9 each | None; they take turns |

### Twinrova

1. **Two witches**, 12 life each. Each is hurt only by a beam of the other element. The movement list changes with the life ranges 0-4, 4-8 and 8-12.
2. **The change is a scripted scene**, asked for when a witch has been beaten.
3. **Twinrova**, 48 life: plain shots at full life; below 100% feints, flying and rushes; at 60% warps; at 35% double feints.

The attack lists also reproduce these reports: the first shot after the first hit is always a feint, the first move is a rush (above 60%) or a warp (below), and she never rushes twice in a row. Not found: that she avoids places within 7 m of Link. A class of the program picks the place, and the graph gives it no such distance.

## Rematches, scenes and flags

- Every fight has a second arena (`…Stage`) and an entry `Rematch_…` in the event chart `DreamBossStage`. It uses the **same actor**, so the same life, phases and windows. Only one Flare Dancer and one Gerudo Thief are placed there.
- `events` names the scene each boss asks for on death (or when it appears), with the flags and quest steps it sets on any branch. `doneWhen` lists what the room sets for mini-bosses, and `deathFlag` the flag of each Gerudo Thief.
- 7 more arenas hold ordinary enemies: Dinolfos, Stalfos (2), Wolfos (2), Iron Knuckle (2). They have no record here; see [enemy-behaviour](enemy-behaviour.md).

## 32 records are not 32 fights

The public actor table has 32 records in its boss category. All 32 belong to 17 of these fights: hands, eggs, jellyfish, tentacles and copies are parts, the two witches and Twinrova are one fight, Ganon's two actors are one, and the four thieves are one. Dead Hand is our addition; the game calls it an ordinary enemy.

## Not known

- Values the files leave out: the life at which Gerudo Thieves change, Meg's number of steps, the armour break, and the damage limit for Gohma's and King Dodongo's extra window.
- What the program decides: how many holes Volvagia uses at which life, the colour of the Flare Dancer, the exact edges of King Dodongo's rows, whether Dark Link's life follows Link's (a class name suggests it), and whether bombs far from Bongo Bongo's eye are cancelled.
- How many frames make a second. The community reads 105 frames as 1.75 s, so 60.

Worth checking in the game: Twinrova never hit (635 or 385 frames), Phantom Ganon's three hits, Dark Link's life with different hearts.

## Run it

```
python tools/build_boss_mechanics.py --romfs DIR --community DIR --out data/boss-mechanics.json
```
