# Player movement, physics and input

[Machine-readable](../data/player-motion.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the parameter files, nothing was measured in game here.

**The files state Link's rolls, hops, swimming and gliding, but not his walking, running or climbing speed, and not gravity.** The community page that measured him reports that his animation drives his movement, which fits: no field for walking or running speed was found. The button layout is not in the files either.

| | Count |
|---|---:|
| Values listed | 97, in 10 groups |
| Different for adult and child | 16 |
| Stated for one age only (always the child) | 11 |
| Unit not stated by the field's name | see `unit: null` |

## Speeds

"Measured" is the [community page](https://github.com/tustin2121/OoT26-docs/blob/4466f1a18c955d4e9af4e2b178c8b798f6464495/docs/info/mechanics/links-speed.mdx), in m/s. It gives no game version or frame rate.

| Movement | File: adult | File: child | Measured: adult | Measured: child |
|---|---:|---:|---:|---:|
| Walking | not stated | not stated | 5.2 | 4.3 |
| Running | not stated | not stated | 6.3 | 5.3 |
| Rolling, maximum | 6.75 | 5.625 | 6.6 | 5.5 |
| Rolling with heavy boots, maximum | 3.375 | 2.8125 | | |
| Targeting hop, forward | 6.5 | 6.4 | 6.5 | 6.35 |
| Targeting hop, side | 6.6 | 6.6 | | |
| Back hop, backflip | 6.8 | 6.8 | | |
| Swimming, maximum | not stated | 3.3 | 3.6 | 3.2 |
| Swimming dash | 5.0 | 5.0 | 5.0 | 4.99 |
| Climbing | not stated | not stated | 1.3 | 1.0 |
| Cucco glide, maximum | 5.5 | 5.5 | | |
| Cucco glide, falling | 1.7 | 1.7 | | |

- Every measured speed that has a field is within 0.15 m/s of it. That also supports reading `RollingMaxSpeed` and `FrontStepSpeed` as m/s, which their names do not say. "Heavy" as the heavy boots is a reading of the name.
- The measured page also has -60 m/s terminal velocity and a 4.1 m/s jump impulse. No field states either.
- **Competing number:** a comment in Longshot's sprint code puts a run at 4.5 (child) to 5.3 m/s, lower than the page. Neither says at what frame rate, so the difference is not explained.

## Jumping, falling, gravity

| | Value |
|---|---|
| Jump height | 0.7, both ages |
| Gravity scale | 1.0 normally, 0.55 in a jump, 0.7 forward and side hop, 0.8 back hop and backflip, 0.25 Cucco glide |
| Hover Boots | 84, or 42 after a jump; the name says time, frames is likely (1.4 s and 0.7 s at 60) |
| Slope limit | 50 degrees before sliding; 74.9 steepest |
| Ledge grab height | 2.19 adult, 1.39 child |

**What the scales multiply is not in the files.** Do not fill it in with 9.8 or a number from another version of the game.

## Timing

- Fields use both m/s (`Mps`) and m per frame (`Mpf`). m/s = m per frame x frames per second.
- sloperina measured that the unmodified game moves physics by a fixed 1/60 s each frame. Below 60 frames per second everything runs in slow motion, so a speed timed with a stopwatch at 30 comes out half. Not checked here.
- A port that ties the step to real time does not behave like this. Say which one a measurement used.

## Input

| What | Value |
|---|---|
| Riding: speed up / slow down / back up | stick past 0.8 / -0.95 / 0.3 |
| Riding: turn | stick past 0.25 sideways |
| Riding: stop input | 10 frames |
| Failed lift | stick length 0.8 |
| Item press remembered before it can be used | 15, unit not stated |

- Link's behaviour graphs ask for "virtual keys" by number: 4, 5 and 18 appear, in the Hookshot and push/pull graphs. The files do not say which action or button they are.
- The dead zone and the stick position where a walk becomes a run were not found.
- The options screen has 16 rows; 7 have a name that matches exactly, including `OcarinaKeyAssign` (Game, Performance) and `ControllerRumble` (None, Weak, Normal). The rest are published as hashes.
- Shield and aim sensitivity have five steps each. One unnamed option also has five choices, from very slow to very fast. That they belong together is a guess.

## Actions

81 actions have their own behaviour graph, the same for adult and child, one of them for debugging. The list is in the data.

## Epona

The files have five sets of four speeds. Exactly one, set 2, fits all four measured ranges:

| | Walk | Trot | Gallop | Boost |
|---|---:|---:|---:|---:|
| Set 2 | 1.6 | 5.26 | 10.61 | 15.78 |
| Measured | 1.5-1.6 | 4.9-5.7 | 9.8-11.8 | 15.1-16.4 |

So Epona most likely uses set 2. Her own file names her power only as a hash (`0xA2E9BF66`), and the rule from that to a set was not found.

## Not the original game

- **Sprint** in Longshot is a modification. It holds down the game's own dash flag, which the game sets for the run after a roll. The speed is the game's; running like that all the time is not.
- **Dead zone, camera inversion, mouse camera and remapping** in a port are the port's.

## Not known

Gravity; walking, running and climbing speeds as numbers in the game; the walk/run stick threshold; which button each virtual key is; units where the name gives none; why 11 values exist only for the child (an adult without them uses a default inside the program).

Rebuild: `python tools/build_player_motion.py --romfs <your extracted 1.1.1 romfs>`.
