# Location checks: 742 community records against the game files

[Machine-readable](../data/location-checks.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the data files and compared with local saves, nothing was collected in the running game.

**All 742 of Clawshot's records exist in build 1.1.1: 533 are real one-time checks, the rest are repeats, second copies, shop goods or undecided.** 255 checks already lead to a row of the [checklist](checklist.md). 278 do not, and most of those are chests and loose rupees.

Nothing in the checklist or in [randomizer-crossref](randomizer-crossref.md) was changed. Proposals are listed under `deltas` for the maintainer to decide, and none of them counts toward completion.

| Class | Records | Meaning |
|---|---:|---|
| check | 533 | one reward that can be taken once |
| repeatable | 140 | shop goods, ordinary scrub sales, prizes paid again |
| unsettled | 29 | the files do not decide it |
| same-check | 22 | another record of a check already listed (`sameAs`) |
| session | 10 | boxes of the chest game |
| loan | 8 | mask shop shelves |

## Checks a tracker does not have yet

"Not yet" means no row in this repository's checklist, neither for the place nor for the item.

| Group (`deltas` id) | Records | What they are |
|---|---:|---|
| `chests-other` | 89 | rupees, ammunition, seeds and other goods |
| `chests-dungeon-items` | 63 | small keys, boss keys, maps, compasses |
| `loose-rupees` | 109 | single rupees that stay gone once taken: Hyrule Field 26, Zora's River 20, Kokiri Forest 17, Zora's Fountain 16, Death Mountain Crater 10, graveyard 8, Death Mountain Trail 6, Zora's Domain 6 |
| `keys-lying-around` | 10 | 8 in the Gerudo Fortress (four key types, placed twice each), 1 in the Bottom of the Well, 1 in the Shadow Temple |
| `gifts-with-a-flag` | 7 | Market Bombchu Bowling Bombchus, ZR Frogs Zeldas Lullaby, ZR Frogs Eponas Song, ZR Frogs Sarias Song, ZR Frogs Suns Song, ZR Frogs Song of Time, Npc_Hylia_RunningMan_Adult Event125 (Obj_Rupee_Purple) |

20 more chests give an item that has a row, while the chest has none (`chests-with-an-item-row`). A tracker that already lists all 184 chests by name still has to settle the disputed chests and second copies below.

## Not a plain chest

| Chest | What the files and saves show | Proposal |
|---|---|---|
| Six trap chests (`Obj_TBox_A_04`) | placed in the Gerudo Training Ground, Ganon's Castle and the Spirit Temple; **not** among the 742, but in OOTRR | leave out of a chest total |
| Gerudo Valley, red rupee | the same spot in the child and adult map, two IDs | one check |
| Kakariko, purple rupee | the same spot in two adult versions of the map, two IDs | one check |
| Graveyard, two race chests | opened through the event of Dampé's race; the blue rupee one is set in 6 saves, the red one in none | decide in game |
| Goron City, green rupee | Clawshot calls it the prize for failing | decide in game |
| Kokiri Forest, purple rupee | Clawshot calls it a duplicate; no twin was found at the same spot | decide in game |

The local saves with the most chests have 176 of the 184 open. The eight others are the six disputed or doubled chests above except the blue rupee one, plus two that no source questions: Gerudo Fortress (red rupee) and Hyrule Field (red rupee, #3).

## How a check is remembered

| Kind | Saved flag |
|---|---|
| Chest | 32-bit `IsTreasureBoxOpen.<placement ID>` |
| Gold Skulltula, heart, rupee | 64-bit key equal to the placement ID |
| One-time scrub sale | placement ID xor 2; the plain ID is the "beaten" state, which an area change clears |
| Shop shelf | half have a 64-bit key, half have none; what counts is the sold counter in [shop-stock](shop-stock.md) |
| Key lying around | none of its own in the key list |
| Gift | a named flag in the event chart (`chartFlags`) |

448 placed records have a flag with reset value 24, which survives an area change ([reset types](reset-types.md)). `savesSet` is how many of 33 local saves hold the flag. For gifts, `ifClear` means the reward is on the "not yet" side of a question about that flag, `ifSet` on the "already" side, and `sets` that the flag is set right after. Flags the game never saves are left out.

## The two community lists

- **Clawshot**: every reward it names equals the one in the files. 10 records name none; the files fill most of them.
- **Songs**: 26 records for 13 songs. The second copy of each is in the practice screen's chart, `Dm_SY_Ocarina`.
- **OOTRR**: 328 of its 394 locations share an ID with Clawshot. 66 do not (`ootrrOnly`): pots, crates, cows, recovery hearts, the six traps, and two single finds (the race heart in the graveyard and Ruto's letter). One of its IDs is not placed in 1.1.1. It also lists 581 original locations and 260 remake objects it could not pair. Those are open questions, not missing checks.
- OOTRR's pairs carry a grade. `pool` means it guessed within a group of equal size, so its name for that object is weak.

## Not known

- 24 gifts show no saved flag next to the reward (`gifts-without-a-flag`), mostly mini-game and small rupee prizes. Only straight lines in the chart are followed, so a flag further away is missed.
- The chest game's second prize has an open flag that stays set, but Clawshot calls it a repeat. It is left unsettled.
- Whether the two unquestioned chests can be opened in normal play, and what the race chests do on a second race.
- Heart Piece 10 (Goron City) has no Clawshot record. OOTRR has it as an event, not as a placed object.
- `age` comes from the scene file's name, or from OOTRR. Null means the file does not say. It is not an access rule.
- Master Quest has no placements in these files, so none are included.

**Giant's Knife:** untouched. It is not required for completion.
