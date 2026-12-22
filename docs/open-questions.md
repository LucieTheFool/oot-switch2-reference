# Open questions

[Machine-readable index](../data/open-questions.json) · Switch 2 remake, 1.1.1 (build E0F3CCFA…) · reference snapshot `119be6bef75d`.

**51 research topics: 6 answered, 15 partly, 30 open.** What to play first is in [verification-delta.md](verification-delta.md). Since this page was written the files gave: the clock in the save, the bits behind reset values, the rule for every Hall statue, counters for two more medals, and how the six trap chests differ. Of **138** chests with a room, **132** are ordinary with a flag each and **6** are traps. Two medals, Hall Conqueror and amiibo Enthusiast, still have no key. Small-key counts, the length of a day and most live values still need the game.

[First live checks](#first-live-checks) · [Zelda Notes and the Hall](#zelda-notes-and-the-hall) · [Third-party audit follow-ups](#third-party-audit-follow-ups) · [Checklist, rooms and progression](#checklist-rooms-and-progression) · [Equipment, enums and live object details](#equipment-enums-and-live-object-details) · [Save format, key identities and placement encoding](#save-format-key-identities-and-placement-encoding)

Confidence refers to the current lead, not to the unresolved claim: **likely** has supporting observations, reference analysis or a pinned source; **guess** is tentative or unmapped. Only a result the maintainer observes in game is **confirmed**. No new game runs or saves were used to assemble this page.

For a pickup or event, capture a baseline, perform one action, read again, use the in-game save and check after reload. Use a neighboring object, second slot or idle run as a control. Record the build, port, typed key/value changes, and what happened on screen; share those facts, not saves or dumps. See the [save diff tool](save-diff-tool.md) and [live-memory notes](live-memory.md).

The JSON also gives each question a `status`, the `answer` so far, and the `checks` that would settle the rest. It indexes all **10,889** existing `not found yet` or `guess` markers (10,693 are per-editor rows, not unique IDs), plus the five Hall `keyName: null` rows. `sourceRows` selects the exact records by root-relative file and path: `*` expands an array, numeric strings select zero-based indices, and the final value must equal `equals`. Grouped rows keep their original evidence and identifiers in the linked data.

## First live checks

### Small-key count and accounting

- **Open:** The save key and owning struct for each dungeon's current count, total acquired, and first-key flag are not mapped.
- **Check in the game:** V22 in [verification-delta.md](verification-delta.md)
- **Evidence (likely):** The 1.1.1 reference has member candidates `SmallKeyNum` (`0x1AF87831`), `SmallKeyTotalNum` (`0x642F7364`), and `IsGetSmallKeyOnce` (`0x251D4C2A`). These are not full per-dungeon save hashes. Map/Compass/Boss Key Bools and small-key pickup placements are separate; no pickup/spend diff verifies the count.
- **What would settle it:** In a dungeon with zero keys, capture before the first pickup, after that pickup, after opening a locked door, and after save/reload. Seek a +1/−1 current count, a +1-only total, and a first-pickup Bool. Repeat in another dungeon and keep the chest/door flags separate.
- **Reference:** [grant-and-warp-paths.md](grant-and-warp-paths.md#3-dungeon-items) · [data/grant-and-warp-paths.json](../data/grant-and-warp-paths.json) · [rooms.md](rooms.md) · [data/areas.json](../data/areas.json) · [data/keys/dungeon-map-compass-keys.json](../data/keys/dungeon-map-compass-keys.json)

### Ordinary chest open state

- **Answer (part):** Ordinary chests: every one has its own `IsTreasureBoxOpen` flag with reset value 24, and saves with up to 176 set from 42 areas show that it survives an area change. The six placements without one are trap chests, a different actor; each has a flag of its own in its logic group. [chest-evidence.md](chest-evidence.md) · [reset-types.md](reset-types.md)
- **Open:** Does an opened trap chest stay open after a reload, and what do the two 64-bit keys of a chest record?
- **Check in the game:** V01, V04 in [verification-delta.md](verification-delta.md)
- **Evidence (likely):** The room census saw 3/138 raw u64 placement IDs in one finished save; that is not three resolved open flags. The later OOTRR schema joins 132/138 placements to likely `IsTreasureBoxOpen.<decimal placement ID>` u32 Bools (all six unmatched IDs are in `chestAudit.roomPlacements`, including the three raw hits). One local Gerudo Valley chest diff saw `0x7001F17C` flip; Clawshot's tests are independent leads, not local vanilla confirmation.
- **What would settle it:** Open one overworld and one ordinary dungeon chest on an unmodified build, then save/reload. Read the named Bool, raw u64 list and an unopened neighbor at every step. Repeat for the six unmatched placements separately; do not use event rewards as native open-state controls.
- **Reference:** [randomizer-crossref.md](randomizer-crossref.md#chest-opened-flags) · [rooms.md](rooms.md#placed-objects-and-save-flags) · [data/randomizer-crossref.json](../data/randomizer-crossref.json) · [data/areas.json](../data/areas.json)

| Case | Check |
|---|---|
| SpiritTemple, room 18 (`876108895472176682`) | No named candidate; raw ID not seen in the finished-save sample. |
| GerudoTrainingGround, room 10 (`7881496104962067240`) | No named candidate; raw ID not seen in the finished-save sample. |
| InsideGanonCastle, room 5 (`3253191540272036329`) | No named candidate; raw ID not seen in the finished-save sample. |
| InsideGanonCastle, room 12 (`11406545451127340703`) | No named candidate; raw ID present in the finished-save sample. |
| InsideGanonCastle, room 12 (`17726220643880970879`) | No named candidate; raw ID present in the finished-save sample. |
| InsideGanonCastle, room 12 (`5732331492537302993`) | No named candidate; raw ID present in the finished-save sample. |

### Running clock and real-time day length

- **Answer (part):** The save holds the clock: `0xEF10B80F` has the seconds since midnight and the moon phase. `0x3F8D9D86` counts the game minutes passed in the file, skipped time included. [world-state.md](world-state.md)
- **Open:** How many real minutes a game day lasts, whether the clock runs in menus, houses and dungeons, and what `0xCE97845E` is for (it runs like play time).
- **Check in the game:** V06, V24 in [verification-delta.md](verification-delta.md)
- **Evidence (likely):** The running clock was read live on 2026-12-22 (Rekarina 2.0.11) at WorldMgr state +0x874: 120 game seconds per real second, a day of 12 minutes. The save keeps a copy in `0xEF10B80F`. Not measured: menus, houses, dungeons and other ports. `Npc_TimeSignal.*` and `SimpleHourForMessage*` are leads, not clocks.
- **What would settle it:** Poll the candidate clock, live hour/minute keys and a monotonic timer across midnight, first outdoors in the same area with no menus. Repeat in interiors, dungeons, the Temple of Time, menus, and before/after a time skip. Compare the saved UInts against idle, movement, pause and time-skip controls.
- **Reference:** [time-of-day.md](time-of-day.md#open-questions-need-the-running-game) · [data/time-of-day.json](../data/time-of-day.json) · [data/keys/time-of-day.json](../data/keys/time-of-day.json) · [runtime-state-locations.md](runtime-state-locations.md#running-game-clock-time-of-day-day-counter) · [data/runtime-state-locations.json](../data/runtime-state-locations.json)

### Dawn, dusk, and day-sensitive flags

- **Open:** The clock times of the 41 observed Bool transitions, the meaning of four night-only candidates, and the reason for differing lighting and schedule boundaries are unknown.
- **Evidence (guess):** Saves group the flags by day/night. Hyrule Field overrides sunrise to 04:00 while the palette's Sunrise slot starts at 05:00; transition correlation does not identify an actor or scheduled effect.
- **What would settle it:** While standing in one area, log the clock, flags, sky and NPC/enemy availability across dawn and dusk; repeat after an area change and after a time skip to separate clock thresholds from load-time updates.
- **Reference:** [time-of-day.md](time-of-day.md) · [data/time-of-day.json](../data/time-of-day.json) · [data/keys/time-of-day.json](../data/keys/time-of-day.json)

### Current room and floor

- **Answer (part):** The save key `DungeonRoom` (`0x9B529F63`) is named as the current room, -1 outside a dungeon. No source has a floor. [live-observations.md](live-observations.md)
- **Open:** Whether `DungeonRoom` matches the room Link stands in and when it changes at a door. No floor value is known.
- **Check in the game:** V10, V26 in [verification-delta.md](verification-delta.md)
- **Evidence (guess):** `CurrentStage` works live and the current/previous area Ints are backed by save evidence; none is a room or floor. Per-room keys are progress proxies. The same member hash in the dungeon audit is a small-key-count lead, not proof of a room index.
- **What would settle it:** Walk A→B→A on one floor, go up and back down, then pick up or spend a key while staying in one room. Correlate candidate cells with map tabs and room IDs while the stage stays fixed; use a stage transition as a separate control.
- **Reference:** [rooms.md](rooms.md#open-questions) · [data/areas.json](../data/areas.json) · [data/keys/room-door-puzzle.json](../data/keys/room-door-puzzle.json) · [runtime-state-locations.md](runtime-state-locations.md#current-scene-room-and-floor-id) · [data/runtime-state-locations.json](../data/runtime-state-locations.json)

### Cutscene running flag and active event ID

- **Answer (part):** Two community projects agree on a live value that is not 0 while an event runs. It is also set in conversations and map changes, so it does not single out cutscenes. [live-observations.md](live-observations.md)
- **Open:** A value for cutscenes alone, the event index, and the behavior of `SeqQueryIsEventRunning`.
- **Check in the game:** V26 in [verification-delta.md](verification-delta.md)
- **Evidence (likely):** The 1.1.1 `EventMgr` fields `+0xB8` (bits 11 and 14) and `+0x3C/+0x40` are leads. `HavePlayedEvent.*` marks past events, not a currently running cutscene.
- **What would settle it:** Poll before, during, and after a skippable cutscene, then compare a normal NPC conversation and an idle loading transition. Repeat skipping and watching to completion; separate request acceptance from active duration and teardown.
- **Reference:** [runtime-state-locations.md](runtime-state-locations.md#cutscene--event-flow-running-state) · [data/runtime-state-locations.json](../data/runtime-state-locations.json) · [grant-and-warp-paths.md](grant-and-warp-paths.md) · [data/keys/cutscene-event-seen.json](../data/keys/cutscene-event-seen.json)

### Dialogue window open/closed state

- **Answer (part):** One community project reads the message window's state live (`MessageDialog_00`: 2 to 6 while text or a choice is up, 12 closed). [live-observations.md](live-observations.md)
- **Open:** Whether that window state holds on our side, through a conversation, a cutscene without text and a map change.
- **Evidence (likely):** The 1.1.1 candidate window has message file/label buffers; they are not cleared by the setter, so a nonempty buffer is not an open flag.
- **What would settle it:** Compare read-only samples at window open, line advance, close and idle, including reopening the same line. Include a cutscene without a text box; require the candidate to clear at close even when the message buffers remain populated.
- **Reference:** [runtime-state-locations.md](runtime-state-locations.md#dialogue--talk-window-state-window_set_message) · [data/runtime-state-locations.json](../data/runtime-state-locations.json)

## Zelda Notes and the Hall

### Quest Challenger medal

- **Answer (part):** Worked out, not stored: the number of the 20 main challenges whose `Step_` value is Complete (likely). [zelda-notes-medals.md](zelda-notes-medals.md)
- **Open:** Whether the medal page shows exactly that number (runbook step S5d).
- **Evidence (guess):** The visible tiers are 5/10/15/complete. Story and side-quest flags exist, but neither a counter nor the link to Threads of Time is established.
- **What would settle it:** Record the medal before and after one completed side quest, such as frog choir, and a separate Threads of Time completion. Diff saves and read live counters; test repeat completion to distinguish a sum of flags from an incrementing total.
- **Reference:** [achievements.md](achievements.md) · [data/achievements.json](../data/achievements.json) · [threads-of-time.md](threads-of-time.md) · [data/threads-of-time.json](../data/threads-of-time.json)

### Traveler medal

- **Answer (part):** Worked out, not stored: the number of true `IsVisitLocation` flags, 36 in all (likely). [zelda-notes-medals.md](zelda-notes-medals.md)
- **Open:** Whether the medal page shows exactly that number, and when it changes.
- **Check in the game:** V20 in [verification-delta.md](verification-delta.md)
- **Evidence (guess):** `0x73736CDE` reverted on returning to Kokiri Forest; it is the current area number, not visits. `0x37C3F735` is the previous area.
- **What would settle it:** Enter a new location, return to an old one and re-enter the new one, then save/reload. Compare the displayed total to candidate counts and first-visit Bools, not just area numbers.
- **Reference:** [achievements.md](achievements.md) · [data/achievements.json](../data/achievements.json) · [rooms.md](rooms.md)

### Hero of Historic Battles medal

- **Answer (part):** The counter is `0x9004BD5A` (likely): it rose from 2 to 3 when a third Boss Rush course was first cleared. [medal-evidence.md](medal-evidence.md)
- **Open:** Whether a single battle or a repeated course raises `0x9004BD5A`.
- **Check in the game:** V05 in [verification-delta.md](verification-delta.md)
- **Evidence (guess):** The medal counts battles and Hall timer/statue fields exist; none is identified as this total.
- **What would settle it:** Record the medal and diff live/save values after starting and abandoning one Hall fight, then finishing it and repeating the same fight. Compare any monotonic delta against changes in timer or statue state.
- **Reference:** [achievements.md](achievements.md) · [data/achievements.json](../data/achievements.json)

### Explorer medal

- **Answer (part):** The counter is `0x15EA6AA2` (likely): it reads 0 to 100 and rises through a playthrough, like a percentage. [medal-evidence.md](medal-evidence.md)
- **Open:** Whether `0x15EA6AA2` equals the percentage on the medal page, and whether entering or map reveal raises it.
- **Check in the game:** V20 in [verification-delta.md](verification-delta.md)
- **Evidence (guess):** Zelda Notes shows a percentage; neither a matching field nor the area-versus-map-reveal interpretation is verified.
- **What would settle it:** Compare first entry into a new area, revealing a room or map segment within an existing area, and revisiting both. Compare the display to live candidates and save diffs; allow for a value derived from flags.
- **Reference:** [achievements.md](achievements.md) · [data/achievements.json](../data/achievements.json) · [data/areas.json](../data/areas.json)

### amiibo Enthusiast medal

- **Answer (part):** Each figure has its own use count in `AmiiboData.TouchLog`; no total is known. A figure with a daily limit works once per calendar date (likely). [amiibo-rules.md](amiibo-rules.md) · [medal-evidence.md](medal-evidence.md)
- **Open:** Where the medal's total comes from, and whether a refused scan counts.
- **Check in the game:** V14 in [verification-delta.md](verification-delta.md)
- **Evidence (guess):** Two reward-mask flags and the amiibo pouch stock key are known; an owned mask or stock change is not a use counter.
- **What would settle it:** Record successful scans across sessions and unsuccessful repeat attempts separately; compare medal progress and live/save deltas. Include a successful scan that does not grant a new mask.
- **Reference:** [achievements.md](achievements.md) · [data/achievements.json](../data/achievements.json) · [items.md](items.md)

### Hall Conqueror medal

- **Answer (part):** Still without a key. Two unnamed counters are left as candidates: `0xC0BE46BC` and `0xFD680ADA`. [medal-evidence.md](medal-evidence.md)
- **Open:** The total or underlying set of earned Hall medals is unmapped.
- **Check in the game:** V05 in [verification-delta.md](verification-delta.md)
- **Evidence (guess):** The displayed tiers are 20/40/60/complete; related DreamWorld timer and statue keys do not identify the medal count.
- **What would settle it:** Earn one new medal, then repeat the same result without earning another one. Check Zelda Notes, the Hall result screen and live/save diffs across both runs.
- **Reference:** [achievements.md](achievements.md) · [data/achievements.json](../data/achievements.json)

### Dodongo statue (answered)

- **Answer (settled by the files, not seen in play):** A statue opens when that enemy's own kill counter is above 0 (likely; the game stores one such condition per statue). Here `DefeatedEnemyNum.Enemy_Dodongo` (`0x5E838E7D`). [medal-evidence.md](medal-evidence.md)
- **Was open:** No defeat counter/key is bound to the ordinary Dodongo statue.
- **Check in the game:** V21 in [verification-delta.md](verification-delta.md)
- **Evidence (guess):** Baby Dodongo and King Dodongo have separate mappings; neither supplies evidence for the ordinary statue.
- **What would settle it:** Defeat one ordinary Dodongo with the statue still locked and compare before/after counters, save/reload and Hall display. Do not kill a Baby or King Dodongo in the same sample.
- **Reference:** [achievements.md](achievements.md) · [data/achievements.json](../data/achievements.json) · [data/keys/enemies-defeated-count.json](../data/keys/enemies-defeated-count.json)

### Flying Tile statue (answered)

- **Answer (settled by the files, not seen in play):** A statue opens when that enemy's own kill counter is above 0 (likely; the game stores one such condition per statue). Here `DefeatedEnemyNum.Enemy_CrazyFloorTile` (`0x7C087199`). [medal-evidence.md](medal-evidence.md)
- **Was open:** The statue trigger and its key are not mapped.
- **Check in the game:** V21 in [verification-delta.md](verification-delta.md)
- **Evidence (guess):** There is no key for it in the Hall table; the table does not distinguish intercepting a tile from one breaking on its own.
- **What would settle it:** Compare deliberately destroying one tile with letting one break without intervention; diff saves and live counters and check which action unlocks the statue.
- **Reference:** [achievements.md](achievements.md) · [data/achievements.json](../data/achievements.json) · [data/keys/enemies-defeated-count.json](../data/keys/enemies-defeated-count.json)

### Tailpasaran statue (answered)

- **Answer (settled by the files, not seen in play):** A statue opens when that enemy's own kill counter is above 0 (likely; the game stores one such condition per statue). Here `DefeatedEnemyNum.Enemy_Tailpasaran` (`0x122414F6`). [medal-evidence.md](medal-evidence.md)
- **Was open:** The defeat key for this statue is unmapped.
- **Check in the game:** V21 in [verification-delta.md](verification-delta.md)
- **Evidence (guess):** The Hall table has a separate unmapped Tailpasaran row; it does not tie it to another enemy's count.
- **What would settle it:** Defeat one Tailpasaran without fighting another enemy, watch changed counters and save, then verify the statue after reload.
- **Reference:** [achievements.md](achievements.md) · [data/achievements.json](../data/achievements.json) · [data/keys/enemies-defeated-count.json](../data/keys/enemies-defeated-count.json)

### Iron Knuckle statue (answered)

- **Answer (settled by the files, not seen in play):** A statue opens when that enemy's own kill counter is above 0 (likely; the game stores one such condition per statue). Here `DefeatedEnemyNum.Enemy_IronKnuckle_Silver` (`0xBABAA2D1`). [medal-evidence.md](medal-evidence.md)
- **Was open:** The non-Castle Iron Knuckle statue has no bound key.
- **Check in the game:** V21 in [verification-delta.md](verification-delta.md)
- **Evidence (guess):** The Nabooru variant is already mapped as `0xA3490368`; that is not proof for either unmapped variant.
- **What would settle it:** Defeat one standard Iron Knuckle outside the Castle, compare the counters and save, then check the ordinary and Castle statues separately.
- **Reference:** [achievements.md](achievements.md) · [data/achievements.json](../data/achievements.json) · [data/keys/enemies-defeated-count.json](../data/keys/enemies-defeated-count.json)

### Iron Knuckle (Castle) statue (answered)

- **Answer (settled by the files, not seen in play):** A statue opens when that enemy's own kill counter is above 0 (likely; the game stores one such condition per statue). Two counters, `Enemy_IronKnuckle_White` (`0x7E07F076`) and `Enemy_IronKnuckle_Black` (`0x41670C47`), with one name plate that follows Black. [medal-evidence.md](medal-evidence.md)
- **Was open:** The Castle statue and whether it has a separate counter remain unmapped.
- **Check in the game:** V21 in [verification-delta.md](verification-delta.md)
- **Evidence (guess):** The Hall table lists it apart from the standard and Nabooru Iron Knuckles, but contains no bound key.
- **What would settle it:** Defeat just the Castle version, diff the counters and save, and check both Iron Knuckle statues against the standard-fight control.
- **Reference:** [achievements.md](achievements.md) · [data/achievements.json](../data/achievements.json) · [data/keys/enemies-defeated-count.json](../data/keys/enemies-defeated-count.json)

### False Door (Fire Temple) statue (answered)

- **Answer (settled by the files, not seen in play):** A statue opens when that enemy's own kill counter is above 0 (likely; the game stores one such condition per statue). `0xDCB9F374` opens the Fire Temple one; the Spirit Temple one has its own counter, `0xA6CB460A`. [medal-evidence.md](medal-evidence.md)
- **Was open:** Does `0xDCB9F374` unlock this specific statue, or does a variant-specific key do it?
- **Check in the game:** V21 in [verification-delta.md](verification-delta.md)
- **Evidence (guess):** `DefeatedEnemyNum.Enemy_TrickyDoor` is the candidate Int and was seen at zero; the assumed threshold of one has not been witnessed.
- **What would settle it:** On a slot with the statue locked, destroy one false door in the Fire Temple, verify the +1 and statue appearing, and use a different door variant as a control if available.
- **Reference:** [achievements.md](achievements.md) · [data/achievements.json](../data/achievements.json) · [data/keys/enemies-defeated-count.json](../data/keys/enemies-defeated-count.json)

### Medal table and Zelda Notes event feed

- **Open:** The Int64 map offsets, Distance Trekker live-vs-save lag, and the full recorder kind-code map are unverified.
- **Evidence (likely):** The reference watched Musician live at the documented Int64 stride and value offset; the full manager lookup and recorder ring have only reference leads.
- **What would settle it:** Log one song, one short walk and one unrelated action with timestamps. Check the Int64 map against the known hashes, compare Distance Trekker before/after save, and correlate each action with a recorder entry using an idle control.
- **Reference:** [runtime-state-locations.md](runtime-state-locations.md#zelda-notes-medal-counters-int64-stats) · [data/runtime-state-locations.json](../data/runtime-state-locations.json) · [live-memory.md](live-memory.md) · [data/keys/zelda-notes-stats.json](../data/keys/zelda-notes-stats.json)

## Third-party audit follow-ups

### Save-editor IDs, aliases and storage

- **Open:** Most unbound editor rows need a name, section, storage location or behavior; several existing matches also carry guesses. The 14 small-key aliases with hash mismatches and the four conflict records cannot substitute for a verified field.
- **Evidence (guess):** The three pinned editors contribute 11,889 distinct u32 and 4,872 distinct u64 IDs absent from the comparison baseline and 66 leads on existing entries. Per-editor rows can repeat IDs. Some metadata leaves persistence unspecified; 4,994 printable placement labels did not reproduce their IDs under FNV-1a64.
- **What would settle it:** Start with a named lead and one isolated in-game action, diff the correct save sections and live cells, then reload. Require repeatable behavior and exact hashing before assigning a name. The four `referenceConflicts` are settled: the reference names of `0x2BB74CC4`, `0x7A5B9537` and `0x7BA3C368` fit the key list's order, and `0x0B7F5726` stays the Wealthy One counter, name unknown (see field-reconciliation).
- **Reference:** [save-editor-coverage.md](save-editor-coverage.md#method-and-limits) · [data/save-editor-coverage.json](../data/save-editor-coverage.json)

### Account Bool, option IDs and large option blocks

- **Open:** The meaning of `0x5526DB84`, hash-only option fields, and the layout of the two large `option.sav` Binaries (`0x5392E233`, `0x3C99C416`) are unresolved.
- **Evidence (guess):** The account Bool differed across two sets; the editor audit lists 31 hash-only option records and a likely voice-language mapping. Several Enum value sets suggest settings without proving them.
- **What would settle it:** Toggle one option at a time (targeting, performance, ocarina input, speed, vibration and dialogue language) and revert it; diff `option.sav`. Separately change profile or quest-mode selection and check `account.sav`. Look for repeatable per-setting byte changes in the Binaries.
- **Reference:** [save-editor-coverage.md](save-editor-coverage.md#account-options-and-slot-captions) · [data/save-editor-coverage.json](../data/save-editor-coverage.json) · [save-format.md](save-format.md) · [data/save-format.json](../data/save-format.json) · [enums.md](enums.md) · [data/enums.json](../data/enums.json)

### Health, magic and caption interpretation

- **Open:** Raw health units disagree among editors; 480 raw for double magic still needs a game-written example. Caption Int/Bool widths and types should not be conflated.
- **Evidence (likely):** Two editors agree with four health units per heart; one displays raw health divided by 16. The reference has seen 240 raw magic. Caption clock and autosave fields have likely typed sections even when an editor reads them as u32.
- **What would settle it:** Take one quarter-heart of damage, save, then gain double magic at the Great Fairy and save again. Compare displayed health/magic and raw progress/caption fields; compare an autosave caption with a manual one while recording the section markers.
- **Reference:** [save-editor-coverage.md](save-editor-coverage.md#differences-worth-checking-in-game) · [data/save-editor-coverage.json](../data/save-editor-coverage.json) · [save-format.md](save-format.md)

### Editor-only progress fields

- **Open:** The suggested dive depth, equipped hand armor, wallet ID, and final-castle barrier Bools need local confirmation.
- **Evidence (likely):** The editor uses `0x61466C21`, `0x7CE1CB81`, `0x3E42AFFA`, and `0x36AADC2D` respectively; spelling and source use are evidence, not a gameplay observation.
- **What would settle it:** Get a scale, change hand equipment, upgrade the wallet, and clear a castle barrier in separate trials. Compare typed save diffs and live values, then reload; distinguish capacity/equip state from ever owning a reward.
- **Reference:** [save-editor-coverage.md](save-editor-coverage.md#account-options-and-slot-captions) · [data/save-editor-coverage.json](../data/save-editor-coverage.json)

### Scripted or repeatable chest events

- **Answer (part):** 742 community records were compared with the files and sorted into checks, repeats and doubles. Dampé's two race chests stay undecided. [location-checks.md](location-checks.md)
- **Open:** Native per-box state, reward flags and event dependencies must be separated for minigames and scripted chests. Dampé's named Heart Piece placement `7277816997830770001` is not reconciled with goal chest `5534919361313859554`.
- **Check in the game:** V04 in [verification-delta.md](verification-delta.md)
- **Evidence (guess):** The audit has 54 chest placements in 36 events (one supposedly strippable placement untested). The Treasure Chest Game clear flag, Dampé variant/reward flags, Jabu-Jabu story steps and the Ice Cavern song sequence are separate from ordinary open-state evidence.
- **What would settle it:** On vanilla, record first clear and repeat attempts for the Treasure Chest Game and Dampé, then diff after spawning a box, opening it, granting the item and reloading. For Jabu-Jabu and Ice Cavern, compare story state immediately before and after each event without changing other checks.
- **Reference:** [randomizer-crossref.md](randomizer-crossref.md#chest-opened-flags) · [data/randomizer-crossref.json](../data/randomizer-crossref.json) · [data/keys/minigame.json](../data/keys/minigame.json)

### Skulltula labels and the paired key

- **Open:** Eight OOTRR Skulltula label bindings remain uncertain. The role of the second u64 key and whether enemy defeat, token pickup and persistence use different state are unknown.
- **Evidence (guess):** Clawshot has 100 placement joins. Atlas also joins all 100, using either member of a pair (`X XOR 2`); that does not explain which member changes or whether a pair indicates reward collection in a shuffled seed.
- **What would settle it:** Use the eight disputed/provisional rows in the cross-reference. Record actual placement, both keys and token stock before defeat, after defeat but before pickup, after pickup and after save/reload. Compare a deliberately uncollected token and one verified baseline placement.
- **Reference:** [randomizer-crossref.md](randomizer-crossref.md#coverage) · [data/randomizer-crossref.json](../data/randomizer-crossref.json) · [live-memory-emulators.md](live-memory-emulators.md#hash-cross-check-and-what-remains-untested) · [data/live-memory-emulators.json](../data/live-memory-emulators.json) · [data/keys64.json](../data/keys64.json) · [placement-flag-derivation.md](placement-flag-derivation.md#open)

| Case | Check |
|---|---|
| LH GS Lab Wall (`LH GS Lab Wall`) | Verify the exact location and keys with the defeat/pickup/reload control above. |
| LH GS Tree (`LH GS Tree`) | Verify the exact location and keys with the defeat/pickup/reload control above. |
| Shadow Temple GS Invisible Blades Room (`Shadow Temple GS Invisible Blades Room`) | Verify the exact location and keys with the defeat/pickup/reload control above. |
| Shadow Temple GS Triple Giant Pot (`Shadow Temple GS Triple Giant Pot`) | Verify the exact location and keys with the defeat/pickup/reload control above. |
| Water Temple GS Ceiling Central Structure (`Water Temple GS Ceiling Central Structure`) | Verify the exact location and keys with the defeat/pickup/reload control above. |
| ZR GS Tree (`12370559827741970774`) | Verify the exact location and keys with the defeat/pickup/reload control above. |
| Colossus GS Tree (`15057756765324812936`) | Verify the exact location and keys with the defeat/pickup/reload control above. |
| LW GS Above Theater (`4335656213162247230`) | Verify the exact location and keys with the defeat/pickup/reload control above. |

### Other catalog gaps: containers, entrances, shelves and rewards

- **Answer (part):** Shelves: what counts is the sold counter, probably cleared each new day. Pots and other refilling objects have reset value 88. 109 loose rupees stay gone once taken. [shop-stock.md](shop-stock.md) · [reset-types.md](reset-types.md) · [location-checks.md](location-checks.md)
- **Open:** Unmatched scans and retired rows, six unclassified entrance actors, 13 broken age fields, per-shelf persistence, and usefully persistent pot/rock/grass/loose-rupee flags remain open. The missing census binding for the Goron City spinning-pot Heart Piece does not establish another vanilla reward.
- **Check in the game:** V02, V03 in [verification-delta.md](verification-delta.md)
- **Evidence (guess):** Catalogs provide placement and route candidates (including 96 shelf-counter names); the source placement/label joins are not proof of permanent completion. OOTRR accounts for the 36 existing Heart Piece IDs.
- **What would settle it:** Buy twice from one shelf, leave/reload and compare its candidate counter to a neighbor; break or collect one object per class and test respawn and save persistence. Walk unresolved entrances at both ages and compare actual destinations; isolate the spinning-pot reward and match by grant rather than label.
- **Reference:** [randomizer-crossref.md](randomizer-crossref.md#tracker-checklist-gaps) · [data/randomizer-crossref.json](../data/randomizer-crossref.json) · [data/keys64.json](../data/keys64.json)

### Randomizer rules that need vanilla controls

- **Open:** Unverified leads include Jabu-Jabu's Stinger trigger and Ruto requirement, the Death Mountain Trail roof and Colossus routes, three silver-rupee puzzle flags, and the reward bindings of the two frog events.
- **Evidence (likely):** Clawshot's Kokiri bean key `0xE7BB7F2F` differs from the watched `0xB55ACADD`; 13/16 named silver-rupee bindings join room flags. Randomizer rules can describe reachability or restocking, not necessarily items held now.
- **What would settle it:** Isolate the Stinger kills and Carry Ruto states; plant Kokiri and watch both Bools through reload. Solve the GTG lava, Shadow scythe shortcut and Shadow invisible-spikes puzzles one at a time, then compare clear flags separately from coins. Play the rain song and frog choir separately, matching `Event384` vs `Event161`/`Event75` by reward. Check route claims under vanilla age and inventory controls.
- **Reference:** [randomizer-crossref.md](randomizer-crossref.md#logic-cross-reference) · [data/randomizer-crossref.json](../data/randomizer-crossref.json) · [data/checklist.json](../data/checklist.json) · [data/logic.json](../data/logic.json) · [data/areas.json](../data/areas.json)

### Atlas u32 leads and Poe coupon semantics

- **Open:** The 25 Atlas u32 leads need event bindings or persistence checks; whether `GhostShop_CouponNum` is points and what grants the fifth-Poe bottle remain open.
- **Evidence (likely):** The leads comprise 22 read-note Bools and candidates for the Graveyard Heart Piece, Lake Hylia bottle and Epona. The checklist currently uses a 500-point threshold; the Ruto's Letter step exists elsewhere but is not confirmation of the bottle binding.
- **What would settle it:** Read one note, gain each proposed reward and compare the candidates with live/save values before and after reload. Sell a Poe and a Big Poe separately and compare raw coupon value, displayed points, count, and when the bottle is granted.
- **Reference:** [live-memory-emulators.md](live-memory-emulators.md#hash-cross-check-and-what-remains-untested) · [data/live-memory-emulators.json](../data/live-memory-emulators.json) · [data/checklist.json](../data/checklist.json) · [data/keys/minigame.json](../data/keys/minigame.json)

### Atlas backends, address models and slot switches

- **Open:** The two NX2navi naming/address families (including which package build uses `Triforce.exe`), native RPC mappings, GameDataMgr/container offset discrepancy, Master/SaveBuf stability, and slot-35 scene/position are not reconciled.
- **Evidence (likely):** Atlas reports telemetry and GameData paths but does not pin the game revision; its manager offset differs from Kabosune's published offsets. Some processes share names across port releases and address models.
- **What would settle it:** Record exact package and game build IDs. On a matching build, validate both candidate roots against known hashes and compare slot-35 telemetry to `CurrentStage` through a load, then switch slot and restart. Repeat read-only on the named backends; do not assume equal process names imply equal bases.
- **Reference:** [live-memory-emulators.md](live-memory-emulators.md) · [data/live-memory-emulators.json](../data/live-memory-emulators.json) · [live-memory.md](live-memory.md) · [data/live-memory.json](../data/live-memory.json) · [gamedata-functions.md](gamedata-functions.md)

## Checklist, rooms and progression

### Checklist mappings not directly watched

- **Open:** Four chest Heart Piece rows, two Lost Woods bean patches and the Desert Colossus patch still need watched flips. The adult-trade sequence (egg hatch and ten hand-ins) and Bunny Hood sale also need their own observed transitions.
- **Check in the game:** V19 in [verification-delta.md](verification-delta.md)
- **Evidence (likely):** The checklist reports 11 mappings by area elimination and 101 by third-party ID; the child trade supports owned-and-gone, but it does not prove every adult hand-in. The Gerudo Valley road Heart Piece logic binding is still flagged as a guess despite a local chest-open diff.
- **What would settle it:** Save before and after each single action and check ownership, lost-item, location and reward state separately. For each elimination or ID candidate use one unopened neighbor or unused patch as a control; compare Heart Piece 35's pickup and chest-open flags independently.
- **Reference:** [checklist.md](checklist.md#open-questions) · [data/checklist.json](../data/checklist.json) · [logic.md](logic.md#open-questions-need-the-game) · [data/logic.json](../data/logic.json)

### What counts toward 100% and mask progress

- **Open:** Whether the completion display counts the Zora and Gerudo masks, Echo Gem and the two amiibo masks like original checks is unknown. The mask quest-complete fallback is not distinguished from each mask being held.
- **Evidence (guess):** The relevant keys exist, but no save demonstrates the shop mask ownership differing from the quest flag in the required way.
- **What would settle it:** Record the in-game completion display and diff saves after each extra reward. Sample opening the shop reward access and each first mask pickup separately; compare ownership flags with the overall quest-complete flag.
- **Reference:** [checklist.md](checklist.md#open-questions) · [data/checklist.json](../data/checklist.json)

### Vanilla route requirements and bean predicates

- **Open:** Several requirements in the vanilla model are assumptions: Bombchu Bowling entry, Gohma stun, the spinning pot, the child rooftop route and three Skulltula routes. Known per-patch bean state is used only by the Graveyard Heart Piece predicate.
- **Evidence (guess):** The model requires Bombs/Ruby for bowling, Slingshot for Gohma, Bombs or Bracelet for the pot, and gives conservative routes for the child rooftop behind Impa's house, the ranch rain-shed, the Colossus tree and Dodongo's Cavern alcove above the stairs.
- **What would settle it:** Try the alley before and after Bombs/Ruby; use Deku Nuts on Gohma and a bomb flower on the pot; compare the daytime climb with the post-Din's Fire owl route. Try a child daytime roll at the ranch, Hookshot vs Longshot at Colossus, and explosives for the child's alcove. For bean routes, compare child planting with adult access before and after reload.
- **Reference:** [logic.md](logic.md#open-questions-need-the-game) · [data/logic.json](../data/logic.json) · [randomizer-crossref.md](randomizer-crossref.md#logic-cross-reference)

### Dungeon maps, compasses and child-side routes

- **Open:** Which of the eight tentative map/compass routes actually require more than entry, whether the Spirit Temple map's child route fits the region model, and whether six extra Map/Compass names are used.
- **Evidence (guess):** The extra Gerudo Fortress, Ganon's Castle and Final Battle Field keys stayed false in the sampled slots; the Spirit Temple model currently uses an adult-only graph. The proposed Water Temple Compass route (1F bombable wall, switch and Hookshot) is also untested.
- **What would settle it:** Reach the eight marked chests from fresh dungeon entry, recording age and minimal prerequisites; verify the Water Temple Compass and the child-side Spirit Temple routes specifically. Treat the extra fields as vestigial leads until a controlled pickup or map-screen change flips them.
- **Reference:** [logic.md](logic.md) · [data/logic.json](../data/logic.json) · [rooms.md](rooms.md) · [data/areas.json](../data/areas.json)

### Dungeon letter keys, map-pattern types and stage aliases

- **Open:** The Deku Tree letter-key-to-room mapping and `FieldMapPattern`/`FieldMiniMapPattern` value tables are unknown. Three raw area spellings also need live stage-to-region checks.
- **Evidence (guess):** Room census IDs and map-floor tabs are indexed; the letter keys cannot be joined to a room by number. `underthegrave`, `undetthegrave` and `icecaven` have Banc-name evidence, not equivalent live controls for each spelling.
- **What would settle it:** Clear one Deku Tree room per diff, watch the map pattern across areas and floors, and log the live stage and caption when entering the Well and Ice Cavern via distinct transitions.
- **Reference:** [rooms.md](rooms.md#open-questions) · [area-names.md](area-names.md#gaps-found-aliases-to-add-in-srccoreareasts-aliases) · [data/areas.json](../data/areas.json) · [data/keys/room-door-puzzle.json](../data/keys/room-door-puzzle.json)

### Threads of Time display, order and silent steps

- **Answer (part):** The Quest Challenger medal is read from the 20 main challenges, not from this list (likely). [zelda-notes-medals.md](zelda-notes-medals.md)
- **Open:** The pause-menu ordering/grouping of entries and the meaning of step values without log text are unknown. Their relation to Quest Challenger is not proved.
- **Evidence (guess):** The archive has 20 entry files; public guides list 13 headings. The reference records `hasText`, but event-flow string-table order is not execution order.
- **What would settle it:** Record the pause menu before and after individual quests at different progression points. Compare step Enum transitions and medal progress and use episodes with no visible update to isolate silent hand-offs.
- **Reference:** [threads-of-time.md](threads-of-time.md#open-questions) · [data/threads-of-time.json](../data/threads-of-time.json)

### Threads of Time completion events and step branches

- **Open:** Fourteen entries have event-order, completion, or step-value questions in the per-entry data. Seven completion-event leads and one Complete Enum value are marked guess.
- **Evidence (guess):** The candidate step keys and flags narrow the windows, but not all events are observed; some guesses tie a step to a nearby cutscene rather than the exact writer.
- **What would settle it:** Poll the step key and event flags immediately before and after each candidate cutscene or action below and compare the pause-menu step. Use save diffs where saving is possible; vary completion order for branch tests.
- **Reference:** [threads-of-time.md](threads-of-time.md#per-entry) · [data/threads-of-time.json](../data/threads-of-time.json) · [data/keys/cutscene-event-seen.json](../data/keys/cutscene-event-seen.json)

| Case | Check |
|---|---|
| Link Wakes Up (`Meet_DekuTree`) | Bracket `Dm_Kokiri_0070` and `Dm_Kokiri_0075` separately to find which step completes the entry. |
| The Great Deku Tree (`Get_StoneOfForest`) | Read the final step after the boss defeat, at the warp point and through each exit cutscene. |
| Princess of Hyrule Castle (`Goto_HyruleCastle`) | Watch the entry across the initial approach and each part of meeting Zelda. |
| Spiritual Stone of Fire (`Get_StoneOfFire`) | Separate escaping the dungeon from the stone hand-over and observe the Complete write. |
| Spiritual Stone of Water (`Get_StoneOfWater`) | Track `Step13`, `Step13_01` and `Step14` through the ending; note what changes without a log update. |
| Three Spiritual Stones (`DoorOfTime`) | Collect the stones in different valid orders and compare `Step2_1`, `Srep2_1_1` and `Step2_2`. |
| Forest Temple Mysteries (`SageOfForest`) | Follow the Forest Temple sequence and map `Step06_1_x` and `Step07`–`Step09` to observed actions. |
| Creature of Darkness (`SageOfShadow`) | Sample after the boss exit, before/after the medallion scene and at the Complete write. |
| Awakening the Five Sages (`AllSage`) | Bracket `Step01_00`–`Step01_00_03` and `Step01_02` with distinct sage completions; record when and which `Step02` value appears. |
| Light and Darkness (`Defeat_Ganon`) | Sample `Step05`–`Step09` and Complete during each `Dm_FinalBattle_*` and `Dm_Ending_0000` transition. |
| Malon's Friend (`Get_Epona`) | Record the step before the races, after the wins and after the ranch escape to find the finishing cutscene. |
| A Song of the Royal Family (`SubEvent_GetMelodySun`) | Check Complete after opening the tomb and separately after learning the song. |
| Stir the Scarecrow's Soul! (`SubEvent_GetScarecrow`) | Check Complete after recording the song, adult replay with Bonooru and summoning; do not infer it from the songbook. |
| Broken Windmill, Dry Well (`SubEvent_GetStormSong`) | Separate the song from the Well sequence and Lens pickup to identify `BeforeBossRoom`, `step04`, `step05` and Complete. |

### Scarecrow's Song playback and names

- **Open:** What the 376-byte layout encodes, what extra state playback needs, and the internal names of the note and timing records are unverified. Child playback froze once; adult playback was not tested in the correction.
- **Evidence (likely):** The maintainer confirmed `0x5E86FB4D` for songbook visibility and `0xFDF0F4B8` for a conversation step. `0xCC535536` (eight notes) and `0x3339DF55` (Binary) appeared after learning the song in a save comparison; that is not a playback recipe.
- **What would settle it:** Use unmodified gameplay on disposable slots: record two same-note songs with different timing and then one different-note song. Compare the array, Binary and other changed records; use normal child replay, adult recognition and a valid summon as separate positive controls. Confirm a proposed internal name independently of byte behavior.
- **Reference:** [keys/scarecrow.md](keys/scarecrow.md) · [data/keys/scarecrow.json](../data/keys/scarecrow.json) · [editing.md](editing.md) · [data/write-recipes.json](../data/write-recipes.json) · [threads-of-time.md](threads-of-time.md#stir-the-scarecrows-soul)

## Equipment, enums and live object details

### Worn mask ID, wardrobe refresh and amiibo identifiers

- **Open:** It is unknown how a worn mask is chosen, whether `IsActiveHeadArmor` and `0x59D9C7B3` are sufficient, why a second amiibo mask can require reload, or whether clearing the other owned Bool changes the menu. The origin of 101/102/103 and existence of a third mask are not established.
- **Evidence (guess):** No Enum or String key has been identified for the worn mask; a pouch entry with active head armor is a candidate. The two known amiibo masks have game-table entries; the three proposed numbers do not identify them there.
- **What would settle it:** Equip, swap and remove masks individually while reading live state and diffing a normal save. Acquire the second amiibo mask before and after a reload and compare inventory and menu state; compare a documented external index or another build for the proposed numeric IDs. Normal gameplay cannot isolate a manual flag clear, so leave that claim unverified without an approved disposable-slot test.
- **Reference:** [items.md](items.md#open-questions) · [data/items.json](../data/items.json) · [enums.md](enums.md#open-questions) · [data/enums.json](../data/enums.json) · [editing.md](editing.md#open-questions) · [data/write-recipes.json](../data/write-recipes.json)

### Starting capacity, upgrades and actor variants

- **Open:** The pre-bag capacities, several bag steps/fixed maxima, and the `Shop_*`/`Obj_*`/`TBox_*` actor-to-pouch bindings have not been tested one by one.
- **Evidence (likely):** The item tables identify bag steps and variant actor names; they do not prove starting caps or the item granted by every variant.
- **What would settle it:** On a fresh slot, try to exceed each initial cap, then acquire steps 1 and 2 separately. Test the fixed bean, token and business-scrub-seed limits. Acquire one variant at a time and diff pouch stock, capacity and ownership.
- **Reference:** [items.md](items.md#open-questions) · [data/items.json](../data/items.json) · [grant-and-warp-paths.md](grant-and-warp-paths.md) · [data/grant-and-warp-paths.json](../data/grant-and-warp-paths.json)

### Unnamed enums, shortcut slots and equipment vocabulary

- **Open:** The identities and inferred meanings of 78 enum keys and eight guessed text-vocabulary values need proof, including four unnamed shortcut/assignment keys, new/update markers, color slots, horse appearance and large index groups.
- **Evidence (guess):** The value pools and sampled assignments narrow the possible roles (Longshot, Boomerang, Bow and Empty for shortcut slots). A vocabulary hash alone does not establish which field uses it.
- **What would settle it:** Move one item through each assignable button or shortcut; toggle settings individually; change horse appearance or trigger one fresh update marker where possible. Compare typed before/after values against the exact candidate rows and test clear/reload.
- **Reference:** [enums.md](enums.md#open-questions) · [data/enums.json](../data/enums.json) · [save-format.md](save-format.md) · [data/save-format.json](../data/save-format.json)

### Live/edit behavior not established by normal gameplay

- **Open:** Which backing copy the game consumes for store Ints/Bools, whether `MaxLife`, `MP` and `MPMax` edits hold, whether medal Int64 records are editable live/on disk, and whether Rekarina accepts writes to idle regions are open.
- **Evidence (guess):** The reference sees copies, different engine/store behavior for Life, and successful reads of Musician. Agreement under normal updates does not prove what happens when copies disagree or a writer attempts a change.
- **What would settle it:** First log normal damage, capacity grants, magic use/refill and one medal increment through read-only samples and game-written saves. Edit acceptance and single-copy precedence cannot be settled by those observations alone; leave them open without a separate authorized disposable-slot validation.
- **Reference:** [editing.md](editing.md#open-questions) · [data/write-recipes.json](../data/write-recipes.json) · [live-memory.md](live-memory.md#open-questions-need-the-running-game) · [data/live-memory.json](../data/live-memory.json)

### Float/UInt/Vector3 stores and port-specific layout

- **Open:** Where the Float, UInt and Vector3 stores/copies live, whether Fritchii's Life/MaxLife vtable survives restarts, whether Longshot/NX2navi/ReLink share Hookshot's value, and whether other game versions share table strides are unverified. The three ports' save paths were not rechecked.
- **Evidence (guess):** Hookshot's restart and Rekarina are the available vtable controls; most layouts were observed on 1.1.1. The save-path claims are reader-derived.
- **What would settle it:** Track one known Float, UInt and Vector3 while changing the corresponding state; confirm stride, key and copy on repeat. On each port and revision record the vtable before/after restart and identify which slot files a normal in-game save actually updates.
- **Reference:** [live-memory.md](live-memory.md#open-questions-need-the-running-game) · [data/live-memory.json](../data/live-memory.json) · [save-format.md](save-format.md#open-questions) · [data/save-format.json](../data/save-format.json)

### Player actor identity, position and rotation

- **Open:** No stable ActorMgr-to-Player chain is known; whether simultaneous Player objects exist and which slot is the real ActorMgr is unknown. The coordinate units/up-axis and matrix ordering are unmeasured.
- **Evidence (likely):** The Player vtable, resource name, location and matrix are 1.1.1 leads. The purported actor-manager slot `main+0x4E90D90` resembles a thread/job object, not a demonstrated actor list.
- **What would settle it:** Sweep read-only for Player-vtable candidates during normal control, a cutscene and an age/stage change. Walk straight, turn 90°, climb and fall to distinguish axes, matrix layout and active Player identity; seek a pointer chain that resolves across reload.
- **Reference:** [runtime-state-locations.md](runtime-state-locations.md#player-actor-link-object) · [data/runtime-state-locations.json](../data/runtime-state-locations.json) · [live-memory-emulators.md](live-memory-emulators.md) · [data/live-memory-emulators.json](../data/live-memory-emulators.json)

### Pouch arguments, event requests and warp state

- **Open:** Pouch arguments 5–8, equipment path, grant differences, PouchMgr fields, struct `0x543E7CB4`, deferred setter behavior, full EventRequest layout and area-change argument types remain unknown. No single warp with a time-of-day argument was established, and threading guidance is unverified.
- **Evidence (guess):** The reference lists likely call/argument layouts and Farore's Wind fields, while labeling the uncertain PouchMgr and request slots. No live run proved those roles or call safety.
- **What would settle it:** Compare read-only observations during a normal pickup, re-pickup, buy and equip, then when using Farore's Wind, a loading boundary and a time-changing warp event. Correlate fields by frame and test for immediate vs queued state changes. Runtime call/thread safety is outside what these observations alone establish.
- **Reference:** [grant-and-warp-paths.md](grant-and-warp-paths.md#not-determined) · [data/grant-and-warp-paths.json](../data/grant-and-warp-paths.json)

## Save format, key identities and placement encoding

### Save parser limits and recovery

- **Open:** The game's response to rejected parses, extra/missing records or bad ordering, its repair triggers and maximum accepted size are unknown. The ordering rule within each typed section is not mapped.
- **Evidence (guess):** Reference saves round-tripped byte-for-byte and some value/size edits re-parsed in offline readers; that does not establish game acceptance. The newer container notes distinguish sorted Bool64 keys from other section records.
- **What would settle it:** First compare repeated game-written saves (including a growing variable-length field) for ordering and size. Parser acceptance and recovery require a separately approved set of disposable-slot load cases, one layout change per case with an untouched control; never use a main slot.
- **Reference:** [save-format.md](save-format.md#open-questions) · [data/save-format.json](../data/save-format.json) · [gamedata-container-path.md](gamedata-container-path.md#not-determined) · [data/gamedata-container-path.json](../data/gamedata-container-path.json) · [editing.md](editing.md#open-questions) · [data/write-recipes.json](../data/write-recipes.json)

### Header revision and save dispatch

- **Answer (part):** After a save the timed autosave waits 1,800 updates (30 s at 60 updates a second). The header word is the version number the game passes when it creates the save. `0x0179EC2D` marks a list of 64-bit flags that fits every save file. [save-format.md](save-format.md)
- **Open:** Whether 1.0.0 saves use another header word, and how the slot folder is chosen.
- **Evidence (guess):** The header has a stable value in 1.1.1 samples. The reference has a rough autosave observation and candidate entry points, not the exact timer, slot-selection implementation or all header checks.
- **What would settle it:** Generate clean manual and automatic saves across matching stages and two slots, on 1.0.0 and 1.1.1 where available. Log timestamps and the actual output folder, compare headers and changed records, and check that any timing result repeats with activity and idle controls.
- **Reference:** [save-format.md](save-format.md#open-questions) · [data/save-format.json](../data/save-format.json) · [gamedata-container-path.md](gamedata-container-path.md#not-determined) · [data/gamedata-container-path.json](../data/gamedata-container-path.json)

### Unseen types, counters and object-list candidates

- **Answer (part):** All five UInt64 values have a role from the code: `0xEF10B80F` is the clock, `0x5CE8221A` the last wild horse, `0xB6CFD0D2` the visited area sections, `0xEE8002A0` probably the dungeon of the saved room, `0x5E776346` the last autosave trigger. [save-format.md](save-format.md) · [world-state.md](world-state.md)
- **Open:** The layouts of 11 unsampled type entries, the unnamed Int64 values, and the Binary records `0x70D7C5CB` and `0x3339DF55`.
- **Evidence (guess):** The record types with no save examples remain provisional. The object-list candidate has 8-byte entries and grows with play; the Scarecrow correction saw `0x3339DF55` appear when learning the song.
- **What would settle it:** Find game-written examples of each missing type and check the section boundaries, length and encoding. Repeat one isolated counter action or object pickup at a time, test current vs historical effects, and use the separate song/timing tests for `0x3339DF55`.
- **Reference:** [save-format.md](save-format.md#open-questions) · [data/save-format.json](../data/save-format.json) · [keys/scarecrow.md](keys/scarecrow.md) · [data/keys/scarecrow.json](../data/keys/scarecrow.json)

### GameDataList names, reset codes, ExtraByte and BoolExp

- **Answer (part):** Reset values are sets of bits, one per event that clears a key. 24 survives an area change (confirmed from saves), 280 does not (likely). On 64-bit keys with value 88 the extra byte is the area number. [reset-types.md](reset-types.md) · [scene-objects.md](scene-objects.md)
- **Open:** What clears 88, what bits 4, 6 and 7 react to, whether dying, a warp or a reload clears 280, and the BoolExp opcode table.
- **Check in the game:** V02, V03 in [verification-delta.md](verification-delta.md)
- **Evidence (guess):** The build 1.1.1 list enumerates 26,654 typed entries and 19 observed reset values; what each bit reacts to is likely known for most bits, and 24 survives an area change (reset-types.md). OOTRR name leads are candidate preimages, not verified behavior.
- **What would settle it:** For representative keys of each code, observe room exit, stage load, death, reload and new slot. Compare matched/unmatched Bool64 examples under the same pickup conditions. Change one known gate condition at a time for BoolExp; verify name candidates by exact hash plus an in-game flip.
- **Reference:** [gamedatalist-facts.md](gamedatalist-facts.md#not-determined) · [data/gamedatalist-facts.json](../data/gamedatalist-facts.json) · [reset-types.md](reset-types.md#still-to-test-in-game) · [data/flag-groups.json](../data/flag-groups.json) · [key-name-leads.md](key-name-leads.md) · [data/key-name-leads.json](../data/key-name-leads.json)

### Instanced bits, 64-bit IDs and placement field mapping

- **Open:** The three instanced-store bit mappings, derivation of Bool64 IDs, meaning of three Banc fields, actor-class-to-key-family mapping, and whether `ActorInit+0x88` holds the original or a derived ID are unresolved. The origin of 2,895 unpaired keys and the absence of bean/IsGoBackHome IDs in the 64-bit table are unexplained.
- **Evidence (guess):** The reference can reproduce named u32 placement hashes from decimal IDs; this is not a u64 derivation. Paired IDs, named heart-piece keys and different actor families have separate evidence. No named per-ID family was established for pots, grass or loose rupees.
- **What would settle it:** Compare two same-type placements in one room and corresponding entries across room loads. Isolate a chest open, pot break, grass cut, rupee pickup, bean planting and heart-piece pickup in different samples; record the actor/record IDs, instance bits and named/u64 deltas, then repeat after respawn or reload.
- **Reference:** [gamedata-key-tables.md](gamedata-key-tables.md#open) · [data/gamedata-key-tables.json](../data/gamedata-key-tables.json) · [placement-flag-derivation.md](placement-flag-derivation.md#open) · [data/placement-flag-derivation.json](../data/placement-flag-derivation.json) · [data/keys64.json](../data/keys64.json)

### N64 flag-to-remake semantic matches

- **Open:** Guessed semantic links and 311 unmatched original flags are not an established remake map.
- **Evidence (guess):** The table scans 364 original flags and links 53 by meaning or identity evidence. The old bit position is not a remake save location; guesses include the Bombchu Bowling reward order and Gold Skulltula bit versus count.
- **What would settle it:** For a named original event or item, perform only its remake equivalent and compare the proposed Bool and neighboring/related keys. Test each bowling round and a token pickup separately; leave numbered placeholders unmapped without evidence.
- **Reference:** [oot-original-flag-crosswalk.md](oot-original-flag-crosswalk.md) · [data/oot-original-flag-crosswalk.json](../data/oot-original-flag-crosswalk.json)

## Pinned sources

The linked audits contain the individual evidence and scope. A third-party mapping is not local in-game confirmation.

| Project | Revision | Licence | Reference audit |
|---|---|---|---|
| Traiver/OOT-SW2SE | [`738bd1dd1736`](https://github.com/Traiver/OOT-SW2SE/tree/738bd1dd1736e7754ae3358301f67bb88bf1f448) | MIT | [Source and method](save-editor-coverage.md) |
| mrissaoussama/oot26-save-editor | [`fe630bb3539c`](https://github.com/mrissaoussama/oot26-save-editor/tree/fe630bb3539c88c5525d3e37bc36bd0c203e2815) | no licence declared at this revision | [Source and method](save-editor-coverage.md) |
| ZhaowTao/oot-sw2-save | [`34f453c37968`](https://github.com/ZhaowTao/oot-sw2-save/tree/34f453c37968f88354eec5c3340cfe646c5398e8) | MIT | [Source and method](save-editor-coverage.md) |
| REALAZK/ootrr | [`1e9248f5dd60`](https://github.com/REALAZK/ootrr/tree/1e9248f5dd603374b5c87fa4083cedf6d0e87263) | GPL-3.0-or-later | [Source and method](randomizer-crossref.md#sources-and-method) |
| hiKareeem/Clawshot | [`fd03e78b53b9`](https://github.com/hiKareeem/Clawshot/tree/fd03e78b53b9551232503e2f7afe4f94764240a9) | MIT | [Source and method](randomizer-crossref.md#sources-and-method) |
| antonioalvromero/Ocarina-Atlas | [`4ae9f3c98574`](https://github.com/antonioalvromero/Ocarina-Atlas/tree/4ae9f3c985741be118a130aef1be7a85804070cd) | AGPL-3.0-or-later (package metadata) | [Source and method](live-memory-emulators.md#sources) |
| Kabosune/oot-remake-modding | [`df9c4268eb29`](https://github.com/Kabosune/oot-remake-modding/tree/df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498) | MIT | [Source and method](gamedata-functions.md) |
| zeldaret/oot | [`9c488d1fc73b`](https://github.com/zeldaret/oot/tree/9c488d1fc73b1706eeabaf6cda76798161ca1ede) | no licence declared at this revision | [Source and method](oot-original-flag-crosswalk.md) |
