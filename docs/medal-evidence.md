# Medal evidence: what raises the Zelda Notes counters, and when a Hall statue opens

[Machine-readable](../data/medal-evidence.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the data files, plus a comparison of 97 local saves. Nothing was tried in the running game.

**A threshold is not an unlock.** The tier numbers are what Zelda Notes shows. No saved flag for "medal awarded" is known, so a counter at or above the number does not prove the medal. `unlockFlag` is null for all 21.

Builds on [achievements](achievements.md), [the medals without a key](zelda-notes-medals.md) and [the recorder](zelda-notes-recorder.md). None of them was changed.

## New answers

| Question | Answer |
|---|---|
| Hero of Historic Battles | `0x9004BD5A` rose 2 → 3 between two saves in which the third Boss Rush course was first cleared. The two rival keys, `0xC0BE46BC` and `0xFD680ADA`, stayed at 2. This lifts the earlier guess to likely. |
| Explorer | `0x15EA6AA2` is not a constant. It reads 0, 1, 6, 15, 16, 21, 29, 43, 53, 55, 56, 83, 88 or 100, higher in later saves of a playthrough: it behaves like a percentage. Likely. |
| Is Monster's Bane the sum of the kill counters? | **No.** In the latest save the total is 808 and the counters add up to 866. |
| Still without a key | Hall Conqueror and amiibo Enthusiast. Quest Challenger and Traveler are worked out from other flags. |

## What Monster's Bane leaves out

| Enemy | Own counter | Total | Seen in |
|---|---|---|---|
| Flying Pot | +3 | +0 | two saves 91 seconds of play time apart |
| Deku Scrub | +1 | +0 | two saves 67 seconds apart |
| Business Scrub | +1 | +0 | a rise of 6 counters against 5 in the total |
| A full Boss Rush | +8 together | +17 | rematches count in the total even where the boss counter stays |

Counted one for one: Deku Baba, withered Deku Baba, Skulltula, Skullwalltula, Gold Skulltula, Field Poe, Dead Hand, Beamos, Wallmaster, ReDead, Keese, Gibdo.

The game's tag `IgnoreDefeatTotalInZeldaNotes` does not explain this. It sits on five actors only: the hands of Dead Hand, Barinade's jellyfish, the Flare Dancer's fire body and two Deku Baba versions that drop sticks. So there is a second rule in the game code that the data files do not show.

## What the event charts add

Only two medals are raised by named chart actions. The link from action to medal is a reading of the action's name.

| Medal | Where |
|---|---|
| Lover of Luxury | drinking from a bottle, drinking a Poe, opening the bottled letter, using a bottled fairy, and a fairy reviving Link. Each has its own `type` number (10 to 16). |
| Social Butterfly | five scenes that count a conversation without a normal talk, plus Talon at the castle and the Skull Kids. The Skull Kids and 16 Gerudo count by a separate flag. 25 actors never count: 14 soldiers, and Rauru, Nabooru, Impa, Sheik and the Deku Tree sprout among others. |

`AddUseScrubBusiness` runs in the seed-trading scrub's chart. Which statistic it raises is unknown. For every other medal no data file names the cause; the game code counts.

## Hall of the Fallen Foes

**A statue opens when that enemy's kill counter is above 0.** This is stored in the game as one condition per statue, `HaveDefeatedEnemy_<Enemy>`. The one exception is the Shadow Temple Stalfos, which also opens with `DreamWorld_DefeatStalfos`.

| | Count |
|---|---:|
| Unlock flags | 85 |
| Name plates | 84: the White and Black Iron Knuckle share one, shown by the Black flag |
| Shown as a preview once the game is cleared | 59 ordinary enemies; the 26 bosses and strong enemies never are |
| Battles | 26 flags lead to 25 own battles, 59 to one of ten common ones |

- The game's own total is 84. `DreamWorld_UnopendEnemyNum` (`0x45A18F7E`) holds how many are still closed, but it is only updated by visiting the Hall. It read 84 in every save before a first visit.
- `Enemy_IronKnuckle_Silver`'s statue starts a battle called `IronKnuckleWhite`, and White starts `IronKnuckleBlack`. Do not match statues to battles by name.
- Several models can hang on one flag: Koume, Kotake and Twinrova open together, and so do a Gohma Egg and a Gohma Larva.

### Compared with the list in achievements.md

| Row there | Problem |
|---|---|
| Stalfos (Warrior), Stalfos (Knight) | both name `Enemy_Stalfos`. The Hall uses `Enemy_Stalfos_Weak` for one, and the Shadow Temple rule above for the other. |
| Lizalfos | names `Enemy_Lizalfos`, which opens nothing. The Hall uses `Enemy_MiddleBoss_Lizalfos`. |
| Iron Knuckle (Castle) | has no key. The Hall has White and Black. |
| (missing) | Dinolfos has a statue and no row. |

## Labels that disagree

One save editor labels `0x0B7F5726` as `L.pvr`. The hash fits, but the live observation shows this key counting rupees earned (Wealthy One). The label is most likely a chance match; the observation stays.

## Counting twice

- A repeated scene can count again: the bottle actions have no "already counted" check in the chart.
- Kotake, Koume and Twinrova have a kill counter each, but one statue.
- Two Stalfos rows with one key count one kill as two statues.
- All counters found have reset value 8, or 32 for the token count. They survive area changes and days ([reset types](reset-types.md)).

## Still to be seen in game

`wanted` in the data file lists seven short observations for the open in-game session, each with the keys to watch and what it would settle. The two most useful: win **one single** Hall rematch while watching the three keys above, and stop one short of a tier to see when the medal appears.

**Versions read:** the save editor is [mrissaoussama/oot26-save-editor](https://github.com/mrissaoussama/oot26-save-editor/blob/fe630bb3539c88c5525d3e37bc36bd0c203e2815/oot_flags_db.json) at `fe630bb3`.
