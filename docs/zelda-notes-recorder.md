# Zelda Notes recorder, statistics enum and milestone ladders (build 1.1.1)

Machine-readable: [../data/zelda-notes-recorder.json](../data/zelda-notes-recorder.json). Static analysis only: every row is at most **likely**. Offsets are main offsets.

## Summary

- The recorder pointer is at main+0x4E6B718, the entry adder at main+0xE46590; entries are 24 bytes (time, kind, two name hashes or values, two ints).
- 23 functions call the adder. They emit 28 distinct kinds, more than the earlier list: 0x01, 0x02, 0x05, 0x06, 0x07, 0x12-0x15, 0x1F and 0x20 were missing.
- The game has a separate 27-entry statistics enum (names like `defeat_total`) that matches 13 of the keyed medals by name (plus amiibo and one Hall medal as weaker candidates; Lover of Luxury, Economizer, Quest Challenger, Traveler, Explorer have no stat); it feeds a milestone/telemetry reporter at main+0xCF7AF0, not a medal tier check.
- No bronze/silver/gold/master table exists in main. The numeric ladders found are telemetry milestones.

## Recorder kinds

| Writer | Kind | Event | Medal fed | Conf. | Evidence |
|---|---|---|---|---|---|
| `0xE462F0` | `0x1C` | Life depleted: two actor names (victim and cause/weapon) plus two ints | none known | guess | Only caller handles LifeDepleted_%s, Weapon, Reason, Suspect and the player/ally damage reports. (callers 0x488750) |
| `0xE468E0` | `0x01` | Damage/life event for one named actor | none known | guess | Same caller as 0x1C. (callers 0x488750) |
| `0xE45E90` | `0x21` | Enemy death/defeat record (actor name + killer/cause name) | Monster's Bane (counted separately by stat 1) | likely | Caller is the actor death handler (strings death, Enemy_Octorok, Enemy_DungeonBoss_Ganon, LifeDepleted_%s); the same function also bumps stat 1 defeat_total and stat 5 death_times. (callers 0x3A8BB0) |
| `0xE469A0` | `0x03` | Enemy death/defeat record, variant of 0x21 | Monster's Bane (counted separately by stat 1) | likely | Same caller as 0x21. (callers 0x3A8BB0) |
| `0x323EFE0` | `0x02` | Enemy death/defeat record, variant of 0x21 | Monster's Bane (counted separately by stat 1) | likely | Same caller as 0x21. (callers 0x3A8BB0) |
| `0x323EF20` | `0x25` | Life depleted record for one actor (internal reason) | none known | guess | Caller handles LifeDepleted_%s, Reason, Suspect, internal. (callers 0x49A3D0) |
| `0x323F5D0` | `0x20` | Unidentified named event with one int | unknown | guess | Callers have no strings and no named calls. (callers 0x8D7AB0 (9 callers), 0x292CD60, 0x2DDF540) |
| `0x323F420` | `0x1E` | Ocarina song event (one of the 13 songs) | Musician (stat 15 ocarina_play_total) | likely | Entry name is built from the string Item_Melody_%s with the song-name table; index must be below 13. (callers 0x3296E20, 0x32978A0) |
| `0xE461E0` | `0x26` | Actor event with two names and a flag (name read from the actor's definition) | unknown | guess | Name taken from actor+0x260 of the object. (callers 0x11F78C0 (22 KB actor update)) |
| `0xE46AB0` | `0x1D` | Pouch content gained (item/rupee amount) | Wealthy One / Lover of Luxury inputs (likely, not tied to a stat) | likely | Called from the pouch add function and the pouch expansion/rupee code. (callers POUCH_ADD_CONTENT, 0x33A4FA0, 0x33A6D70) |
| `0x323F170` | `0x07` | Item used | none directly (stat 2 has no medal) | likely | Caller is the item-use report (porter/aly_integrated_value_item) and also raises stat 2 used_item_total. (callers 0x32293A0) |
| `0x323F0F0` | `0x06` | Magic power used (Din's Fire, Farore's Wind, Nayru's Love, arrows, Lens) | Magic User (stat 4) | likely | Caller reports integrated_value_magic with the spell names and raises stat 4 used_magic_power_total. (callers 0x3228A70) |
| `0xE46400` | `0x19` | Position/area sample from the player update (travel) | Distance Trekker (guess) | guess | Called from the player update with two strings and float vectors. (callers 0x587E80) |
| `0xE46680` | `0x22` | Controller stick state sample (two 2D axes, offset by 0x80) | none | guess | Packed as (byte<<8 ^ 0x8000) | (signed + 0x80). (callers 0x587E80) |
| `0xE46870` | `0x1A` | Unidentified state change (one int) | unknown | guess | Caller has no strings. (callers 0x11D4910) |
| `0x323F790` | `0x24` | Unidentified actor/player state change (values 2, 4, 6 seen) | unknown | guess | One caller maps internal modes 0x12/0x14/0x15 to 2/4/6. (callers 0x27F66D0, 0x27FED40, 0x27FF670, 0x2E7F7A0) |
| `0x323F540` | `0x1F` | Pick-up event (silver rupee counter lines) | none known | likely | Caller uses IsPickUp and SilverRupeeCounter_Get_%02d. (callers 0x28355C0) |
| `0x323F2B0` | `0x17` | Named event from a JSON-style report | unknown | guess | Caller formats a JSON object with a name field. (callers 0x2F96DD0) |
| `0x323F360` | `0x18` | Named value event from a JSON-style report | unknown | guess | Callers format a JSON object with a name field. (callers 0x2F95260, 0x2F99230, 0x2F9A2D0) |
| `0x323F1F0` | `0x0C` | Item assigned to a pouch slot (equip/slot change) | none known | likely | Caller sets pouch slot state with the Empty name and GameData enum writes. (callers 0x33A45A0) |
| `0x323F6C0` | `0x23` | Equipment toggled (slots 0xE-0x11 and 0x32) | none known | likely | Caller returns early unless the slot is in that set. (callers 0x33A7280) |
| `0x587E80` | `0x12-0x15 (inline)` | Four change-detection records inside the player update (value compared with a cached copy, entry written on change) | unknown | guess | Four inline adders, each guarded by a not-equal compare against a cached word. (callers itself) |
| `0x92DA90` | `0x05 (inline)` | Counter increment; written to the log only for counter ids 5, 6 and 12 (stats 0x12 cucco flight, 0x13 z-targeting, 0x1A Navi talk) | stats 0x12/0x13/0x1A have no medal | likely | Guarded by id>=5 and not 7..11; also forwards every id <13 to the milestone function through a table. (callers 15 callers incl. POUCH_ADD_CONTENT) |

The recorder is mostly an event feed for the app. It does not hold the medal counts: counts live in the save Int64 keys.

## Statistics enum (main+0x3F0C050)

| Index | Name | Medal | Save key | Conf. |
|---|---|---|---|---|
| 0 | `playtime_total` | Citizen of Hyrule | 0xE573F564 (UInt, seconds) | likely |
| 1 | `defeat_total` | Monster's Bane | 0xF7CB0EE2 | likely |
| 2 | `used_item_total` | - | - | - |
| 3 | `used_special_item_total` | - | - | - |
| 4 | `used_magic_power_total` | Magic User | 0xF5F1954D | likely |
| 5 | `death_times` | - | - | - |
| 6 | `rupee_total` | Wealthy One | 0x0B7F5726 | likely |
| 7 | `travel_distance_total` | Distance Trekker | 0x3EEAFADD | likely |
| 8 | `treasure_box_count` | Treasure Hunter | 0x4766A777 | likely |
| 9 | `gold_skulltula_count` | Token Collector | 0x04735978 | likely |
| 10 | `npc_talked_count` | Social Butterfly | 0x64B98A4E | likely |
| 11 | `virtual_amiibo_used_total` | amiibo Enthusiast | - | likely (stat exists; its save key is not identified) |
| 12 | `pandemonium_play_total` | Hall Conqueror or Hero of Historic Battles (one of them) | - | guess |
| 13 | `fishing_total` | Angler | 0xCAA00E60 | likely |
| 14 | `mini_game_play_total` | Game Player | 0x3F31AD53 | likely |
| 15 | `ocarina_play_total` | Musician | 0xD457EE3A | likely |
| 16 | `grass_cut_count_total` | Grass Slasher | 0x2A24450A | likely |
| 17 | `pots_broken_total` | Crusher | 0xCB183657 | likely |
| 18 | `cucco_flight_distance_total` | - | - | - |
| 19 | `z_targeting_total` | - | - | - |
| 20 | `jump_count_total` | - | - | - |
| 21 | `roll_count_total` | - | - | - |
| 22 | `gossip_stone_access_total` | - | - | - |
| 23 | `underwater_time_total` | - | - | - |
| 24 | `stones_lifted_total` | - | - | - |
| 25 | `sword_swing_count_total` | - | - | - |
| 26 | `navi_talk_count_total` | - | - | - |

Recorder counter ids 0..12 map to stat indices 6, 7, 15, 16, 17, 18, 19, 20, 21, 23, 24, 25, 26 through a table at main+0x3F0B8E0. Stat raisers: defeats/deaths in 0x3A8BB0, item use 0x32293A0, magic 0x3228A70, treasure chest 0x28CD1C0, NPC talk 0x7C6DF10 and 0x28B3DB0, fishing 0x27DCE30. `pandemonium` is the internal name of the Dream World (Hall of the Fallen Foes) scene.

## Milestone ladders (not the medal tiers)

| Ladder | Values | Stats |
|---|---|---|
| A (`0x3F0BA18`) | 10..100 step 10, 150, 200, 300, 400, 500, 999 | 0 |
| B (`0x3F0BAA0`) | 100..1000 step 100, 1500, 2000, 3000, 4000, 5000, 9999 | 1, 2, 3 |
| C (`0x3F0BB28`) | 500, 1000..9000 step 1000, 9999 | 6 |
| D (`0x3F0BBB0`) | 20, 40, 60, 80, 100, 150, 200..500 step 50, 999 | 7 |
| E (`0x3F0BC38`) | 10..100 step 10, 120, 140, 160, 179 | 8 |
| F (`0x3F0BCC0`) | 10..100 step 10 | 9 |
| G (`0x3F0BD48`) | 10..150 step 10 | 10 |
| H (`0x3F0BDD0`) | 100..1000 step 100, 2000..5000 step 1000, 9999 | 16, 19, 20, 21, 25 |
| I (`0x3F0BE58`) | 10, 50, 100, 200..500 step 100, 999 | 18 |
| J (`0x3F0BEE0`) | 10..100 step 10, 200, 300, 400, 500, 999 | 4, 5, 11, 12, 13, 14, 15, 17, 22, 23, 24, 26 |

The ladder caps match Token Collector's master value (100 Gold Skulltulas) and Social Butterfly's (150 talks). The treasure chest ladder ends at 179; a 100% save holds 175 in the Treasure Hunter key with 176 chests open, so 179 is a ceiling, not proven as the Complete value (earlier guess 184 stays a guess).

## What was not found

- Medal tier arrays: searched all of main for each tier set as i32/i64/float arrays at strides 4, 8 and 16; only coincidental matches, none referenced by medal code.
- Medal key hashes: still absent from main as constants; hashing every module string (and prefix combinations) matched none of the unmapped Int64 keys, so the keys are not named in main.
- Hall statue unlock threshold (DefeatedEnemyNum >= 1): no code found.
- Save keys for amiibo Enthusiast, Hero of Historic Battles, Explorer, Hall Conqueror: only stats 11 and 12 are candidates (guess); Explorer has no stat.

