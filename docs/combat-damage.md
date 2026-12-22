# Damage: weapons, resistances and hit rules

[Machine-readable](../data/combat-damage.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the data files; no hit was measured in the running game.

**Damage = weapon base × attack multiplier × the target's rate for that damage type. Then the target's exception rules apply, and then its own code, if it has any.** The files hold everything except that last step, and 489 of the 603 targets with resistances name such code (some share a general class). For those, the numbers here are what the hit starts from, not a promise.

Life is counted in quarter hearts: a heart pickup gives 4 and Link starts with 12.

## What Link deals

Before the target's resistances:

| Weapon | Hit | Jump attack | Full spin | Damage type |
|---|---:|---:|---:|---|
| Kokiri Sword | 1 | 2 | 2 | SmallWeapon |
| Master Sword | 2 | 4 | 4 | SmallWeapon |
| Biggoron's Sword | 4 | 8 | 8 | LargeWeapon |
| Giant's Knife (8 durability) | 4 | 8 | 8 | LargeWeapon |
| Broken Giant's Knife | 1 | 2 | 2 | LargeWeapon |
| Deku Stick (1 durability) | 2 | 4 | – | SmallWeapon |
| Megaton Hammer | 3 | 6 | – | Hammer |

| Other | Damage | Damage type |
|---|---:|---|
| Slingshot | 1 | SlingshotBullet |
| Arrow, fire arrow, light arrow | 2 | Arrow |
| Ice arrow | 4 | Arrow |
| Boomerang | 1 | Boomerang |
| Hookshot, Longshot | 2 | Hookshot |
| Bomb, Bombchu, bomb flower | 2 | Bomb |
| Din's Fire | 6 | Fire |
| Mirror Shield charged beam | 4 | Beam |
| Deku Nut, bottle | 0 | Body, Bottle |

Zero damage can still stun. Bow and slingshot also state a critical rate of ×2; when a hit counts as critical is not in the files. The hammer's shockwave has no base of its own: each target says what it does (see below).

Which attack belongs to which weapon is not written down. It was read off the equipment slot and the damage type; the Deku Stick is the weakest case, matched because its attacks come in a plain and a burning version. The [public table](https://github.com/tustin2121/OoT26-docs/blob/4466f1a18c955d4e9af4e2b178c8b798f6464495/docs/data/damage-tables.mdx) has the same numbers.

**What enemies deal to Link** is in `attackSets`, by attack. Link's rates are all 1, so it starts as base × multiplier; he has damage code too. The tunics state a defense of 0; what the double defense upgrade does was not found in these files.

In `attackSets`, `damage` is null when the attack's own base is 0: the weapon, bow or code supplies the base. It does not mean harmless.

## What targets take

`targets` has 697 actors, `damageProfiles` the 116 sets of resistances they share. A rate of 0 is immune, 1 is normal. A damage type that is not listed is unknown, not normal. 94 targets name no resistances at all (`profile` is null).

| Boss | Life | Immune to (rate 0) |
|---|---:|---|
| Gohma | 21 | Arrow, Body, Shield, Undefined |
| King Dodongo | 24 | Fire |
| Barinade | 15 | – |
| Phantom Ganon | 42 | – |
| Volvagia | 60 | Body, Fire, Hookshot, Shockwave |
| Morpha | 48 | Hookshot |
| Bongo Bongo | 56 | Hookshot |
| Kotake, Koume (12 each) | 12 | nearly everything; see the rules below |
| Twinrova | 48 | Hookshot |
| Ganondorf | 70 | Hookshot |
| Ganon, first / second half | 36 / 18 | – |

Every boss in this table names damage code. No immunity listed does not mean every weapon works.

Rates other than 0 and 1 are rare: arrows do ×3 to Keese, bombs ×2 to Cuccos and dogs, and ×99 or ×100 stands for "destroyed at once" (Freezard: bomb, fire, hammer; Torch Slug: hammer; pots, crates, boulders, icicles).

## Exception rules

27 rules on 25 profiles change the result for certain hits. The main ones:

| Target | Hit | Result |
|---|---|---|
| Stalfos | light arrow | +99 |
| ReDead, Gibdo, Floormaster | light arrow | +12 |
| Wallmaster | light arrow | +4 |
| Stalchild | light arrow | ×100 |
| Bubbles | light | ×2 |
| White Wolfos | ice arrow | none |
| Freezard | ice | none |
| Kotake | anything but a fire beam | none |
| Koume | anything but an ice beam | none |
| Anubis | anything but fire | none |
| Grass | blunt weapons such as the Deku Stick; fire (it only ignites) | none |
| Crate (`BrokenBox`) | Link's roll | +10,000 |

**What the rules do is inferred.** Each has only a number, and none of the four could be named. The developers' notes stored next to them say things like "instant kill" or "no ice damage". The best check: the Bubble note says a light arrow does 4, and 2 × 1 × 2 is 4.

The public tables do not list these rules under their targets, though their summary mentions light arrows on Stalfos. 24 actors shown there are affected (`actorsWithRulesNotShownThere`).

## Weak points, guards, shields

- **Weak points:** 10 profiles name a bone and a radius. Only two change the damage: the Peahat's tail (×1.2, and only hits there count) and the Cucco's head (×10,000). In the others the factor is 1, so any extra effect comes from code.
- **Hammer shockwave:** on for 11 profiles. It does 1 damage (0 to the Flare Dancer), or destroys the target at once: Baby Dodongo, the Flare Dancer's fireball, pots, ice pillars, liftable rocks.
- **Guarding:** `guardBreakPower` is 2 for the Kokiri Sword and bottles, 40 for the Master Sword, 10 for the others that state one. How it is weighed against a guard is not in the files. 52 profiles name guard code. Link's own profile is the only one marked as affected by strong guard breaks alone (`guardOnlyBrokenByStrong`).
- **Shields** have no life or durability value. `effectSettings` holds one yes/no per effect. The Deku Shield differs from the others in two: `Burning` and `Frozen` are off. That fits a shield that burns, but the meaning is inferred.

## Invulnerability and stun

- 429 targets start with an invincibility setting. For most, its name is unknown. Which ones lose it later is up to code.
- 45 targets can be damaged while invincible (`damagedWhileInvincible`).
- `timers` has the 30 fields that state such a time. The game does not give the unit; names ending in `Frame` suggest frames.
- **How long an enemy or boss stays stunned is not in these files.** It sits in behaviour files that are not decoded here. The [reported](https://github.com/tustin2121/OoT26-docs/blob/4466f1a18c955d4e9af4e2b178c8b798f6464495/docs/info/mechanics/boss-ai.mdx) Twinrova times, 385 frames if not hit and 130 from the first hit, are kept as a claim (`reportedNotReproduced`).

## What the files cannot settle

- **Code can change or cancel damage.** `damageCode` and `guardCode` name the class; what it does is only in the program. The [save editor's analysis](https://github.com/mrissaoussama/oot26-save-editor/blob/fe630bb3539c88c5525d3e37bc36bd0c203e2815/tools/build_damage_ext.py) (of version 1.0) gives an example: Bongo Bongo ignores bombs that go off far from the eye. For the Freezard, the public tables report that some sword hits do nothing.
- How fractions are rounded (multipliers of 0.5 and 0.75, the ×1.2 weak point).
- Whether rules stack, and in what order.
- What each use costs in durability.

These need a test in the game: hit a target of known life and count the hits.

## Names behind the numbers

Damage types, elements and attacks are stored as hashes. A name is given only when an existing string hashes to exactly that number:

| `source` | Names | Where the string was found |
|---|---:|---|
| `game` | 144 | a complete string in the game files |
| `game-part` | 36 | whole words inside a longer string there |
| `community` | 13 | only in the public sources, which found some by trying word combinations |
| none | 72 | unnamed: shown as `#number` |

One of the 27 damage types is unnamed (`#3085222935`), and so are 39 attacks and 26 attack attributes. A chance match is possible but unlikely: under 0.1 expected over all names.

## Compared with the public tables

Read by script, for the 180 actors listed there: 139 health values, 2,548 rates, 20 weapon bases and 149 attack lists. **No differences**, although those tables were made from version 1.0.0. The attack lists were compared by length only. Both come from the same game files, so this confirms the reading, not what happens in play.

## Run it on your own copy

```
python tools/build_combat_damage.py --romfs DIR --community SOURCES_DIR
```

`SOURCES_DIR` holds copies of the public sources as `owner__repo/...`. Without it there is no comparison and 13 fewer names. `outcome()` in the same file works out one hit and answers `normal`, `immune`, `exception` or `unresolved`. The seven Master Quest files are left out.
