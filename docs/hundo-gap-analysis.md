# 100% save gap analysis (build 1.1.1)

Machine-readable: [../data/hundo-gap-analysis.json](../data/hundo-gap-analysis.json) · schema [../schemas/hundo-gap-analysis.schema.json](../schemas/hundo-gap-analysis.schema.json).

One save that claims 100% (six identical slots) was compared with the maintainer's own late-game progress file. Placement data from the area files was read locally and is not stored: only counts, key hashes, categories and area names are published. Everything here is **likely** at most (one foreign save, static analysis); nothing was reproduced in game.

## Result in five lines

- The 87 extra 64-bit flags are world-object states (rupees, rocks, hearts, grotto covers, 3 chests), not collectibles of the checklist.
- The 100% save meets 304 of our 305 counted checklist entries (ours: 305). The missing one is the Giant's Knife.
- By other measures it is not a full completion: Defeat_Ganon step open, 6 of 15 known medals below master, 8 real chests unopened, fishing barely started.
- `fasttravel.sav` is `FTVR`, version 1, count 2, then destination hashes; its reader/writer is not in any 1.1.1 module, so it comes from another build or port.
- Giant's Knife key `IsGet.Weapon_Sword_Giant` is correct for the item, but the knife is a Medigoron purchase that the 100% save skipped, so the entry should not count until the in-game counter says so.

## 1. The 64-bit flags

All 107 keys (87 only in the 100% save, 20 only in the maintainer's) equal a placement id of an actor in an area file (no id xor 2 partner form was needed); each resolved to one actor. — likely

| Category (only in 100% save) | Flags | | Category (only in maintainer's) | Flags |
|---|---|---|---|---|
| Rupee pickup | 25 | | Rupee pickup | 9 |
| Liftable rock | 21 | | Spider-web part (Deku Tree) | 6 |
| Bombable rock / cracked wall | 15 | | Pot | 3 |
| Recovery heart | 7 | | Recovery heart | 1 |
| Grotto cover | 6 | | Respawn-supply actor | 1 |
| Hammer pillar (Fire Temple type) | 4 | | | |
| Chest (Spirit Temple, Gerudo Training Ground, Ganon's Castle) | 3 | | | |
| Red ice block | 3 | | | |
| Spider-web part (Deku Tree) | 2 | | | |
| Enemy counter (Shadow Temple room) | 1 | | | |

Areas of the 87: Goron City 24, Hyrule Field 13, Zora's Fountain 13, Gerudo Valley 9, Kokiri Forest 6, Gerudo Training Ground 5, Deku Tree 4, Death Mountain Crater 3, Ice Cavern 3, one each Spirit Temple, Ganon's Castle, Sacred Forest Meadow, Graveyard, Kakariko, Zora River, Shadow Temple. Areas of the 20: Hyrule Field 7, Market 4, Zora's Domain 3, Death Mountain Trail 2, Deku Tree 2, Zora River 1, Kokiri Forest 1. Per-flag hash, category and area are in the JSON (`bool64.flags`); actor-type counts are in `bool64.actorTypeCounts`.

Reading: none of the 87 is a Gold Skulltula, heart piece, scrub or shop item, which matches the checklist already being at 100% for those. The flags record consumed or opened world objects, so they are a progress trace that the maintainer's save simply has not made. The 20 the maintainer has are respawning objects the 100% save has probably regrown. The 3 chests are dungeon chests whose link to the `IsTreasureBoxOpen` keys was not checked. — likely

## 2. Is the save a true 100%?

Checklist (data/checklist.json, 305 counted entries): 100% save 304, maintainer 305. Only `equipment.giants_knife` differs.

| Evidence | 100% save | Maintainer | Note |
|---|---|---|---|
| Medals at master (15 keyed) | 9 | not computed | not master: Citizen of Hyrule 97,880 of 216,000 s, Monster's Bane 808 of 1,000, Social Butterfly 128 of 150, Game Player 35 of 50, Angler 3 of 50, Treasure Hunter 175 (complete threshold unknown) |
| Hall of the Fallen Foes statues (77 keyed of 82) | 77 | 68 | five statues have no known key |
| DefeatedEnemyNum keys > 0 | 93 of 134 | 83 | 41 never-killed keys are variants or scripted copies (see JSON) |
| Real chests open (`IsTreasureBoxOpen`, 184) | 176 | 164 | 8 unopened: 2 Kakariko, Graveyard, Kokiri Forest, Gerudo Valley, Goron City, plus Gerudo Fortress and Hyrule Field which the maintainer has opened |
| Threads of Time complete | 19 of 20 | 19 of 20 | Defeat_Ganon open in both |
| `ChallengeMenu_State` | all 20 `None` | `New` and sage steps | |
| Records | boss rush x3, horse race, horseback archery set | unset | fishing tutorial not cleared in the 100% save |
| `HavePlayedEvent` true | 1,404 of 2,611 | 1,182 | |

Verdict: item-complete, not verified complete. Treat the claim as "all checklist items but the knife". — likely

### Proposed checklist additions (likely)

| Proposed category | Entries | Rule | 100% save / maintainer |
|---|---|---|---|
| Treasure chests | 184 | `IsTreasureBoxOpen.<placement id>` per real chest; exclude 12 Market chest-game and 10 Dream World keys | 176 / 164 |
| Hall of the Fallen Foes | 77 | `DefeatedEnemyNum.<enemy>` >= 1 | 77 / 68 |
| Threads of Time | 20 | step key equals its Complete value | 19 / 19 |
| Zelda Notes medals at master | 15 | Int64 counter >= master threshold | 9 / n.a. |
| Minigame records | 6 | boss rush cleared x3, horse race record, horseback archery score, fishing tutorial cleared | 5 / 0 |
| Giant's Knife alternative | 1 | `IsGet.Weapon_Sword_Giant` or `IsGet.Weapon_Sword_BrokenGiant`; not counted | 0 / 1 |

Not proposed: the 87 world-object flags (they are consumed or respawning objects, not completion items).

## 3. Giant's Knife

`IsGet.Weapon_Sword_Giant` (0x1E824EFA) is the right key for the item: it names the knife actor, and the Medigoron adult event flow references the knife, its shop item, Biggoron's Sword and the broken knife. The knife is therefore bought at Medigoron and is separate from Biggoron's Sword (`IsGet.Weapon_Sword_Biggoron`, true in every save). The 100% save has Biggoron's Sword but `IsGet.Weapon_Sword_Giant`, `HavePlayedGetEvent.Weapon_Sword_Giant` and `IsGet.Weapon_Sword_BrokenGiant` are all false. The maintainer's saves have the knife and broken-knife flags true and a knife stock of 0: bought, then broke. A used-up knife keeps the flag true, so the key is stable. — likely

Fix proposed for the checklist: keep the key, add `IsGet.Weapon_Sword_BrokenGiant` as an any-of alternative and mark the entry not counted until the in-game completion count is read with and without the knife.

## 4. fasttravel.sav

Present in two of the six 100% slots (identical bytes), absent from the maintainer's slots.

| Offset | Type | Value | Meaning | Confidence |
|---|---|---|---|---|
| 0x00 | u32 | 0x52565446 (`FTVR`) | magic | confirmed |
| 0x04 | u32 | 1 | format version | confirmed |
| 0x08 | u32 | 2 | number of hashes in use | likely |
| 0x0C | u32[] | 0xFE7A4B10, 0x89C8217D, zeros to byte 1024 | destination hashes (unlocked fast-travel points) | guess |

Not the 0x01020304 container of the other save files; no checksum field seen; room for at most 253 hashes.

- Code search of all four 1.1.1 modules: no `FTVR`/`RVTF` bytes, no `fasttravel` string (ASCII or UTF-16), no instruction pair building the magic, neither hash as a constant. The file names `progress`/`caption`/`option`/`account` exist only inside the format strings of the game data list metadata, so a fifth name must come from elsewhere. The Rekarina 2.0.0-rc.24 executables and tools contain none of these either. — likely
- Conclusion: the code that reads or writes this file is not in build 1.1.1; the save most likely comes from a newer build or another port with a fast-travel feature (container version number is identical). When it is written is unknown.
- Hashes: not game-data keys, not murmur3 (seed 0) of about 8 million candidate strings (area files, key names, file names, our tables, with common prefixes), not a half of any placement id. Unresolved.

## Not determined

- Which build or port wrote the 100% save; the two hashes; whether the game's own counter requires the knife; whether `Defeat_Ganon` completes only after the credits.
- Next step: a before/after capture of `fasttravel.sav` around one unlock, and a version string from the 100% save's account or caption file.
