# In-game confirmation runbook (build 1.1.1)

Ordered steps for one play session with a read-only watcher. Every location, offset and expected value below comes from the static-analysis docs and is **likely** or **guess** until a step confirms it; none of it was run in game. One-page version: [ingame-runbook-checklist.md](ingame-runbook-checklist.md). Results go into a copy of [../data/ingame-results-template.json](../data/ingame-results-template.json) (schema `schemas/ingame-results-template.schema.json`, field per step below).

Sources: [runtime-state-locations.md](runtime-state-locations.md) (clock, EventMgr, SceneMgr chains), [live-memory.md](live-memory.md) (tables, guest to host mapping, copies), [zelda-notes-medals.md](zelda-notes-medals.md) (medal keys, derived medals), [hundo-gap-analysis.md](hundo-gap-analysis.md) and [imhex-pattern.md](imhex-pattern.md) (`fasttravel.sav`), [grant-and-warp-paths.md](grant-and-warp-paths.md) and [editing.md](editing.md) (grants), [save-diff-tool.md](save-diff-tool.md).

> **Play these first: [verification-delta.md](verification-delta.md).** Its checks need only saves, no memory reader, and are sorted by value. They cover steps 4a (V06), 5a (V05), 5b (V20), 5c (V14) and 5e (V01); do those steps here only if you also want the live values. Steps 1 to 3 and 4b remain here.

## 0. Tools and rules

- **Watcher: [tools/live_probe.py](../tools/live_probe.py)**, pure standard library, Windows. It opens the process with `PROCESS_VM_READ | PROCESS_QUERY_LIMITED_INFORMATION` only and binds no write call; `python tools/test_live_probe.py` checks that against a synthetic address space. The tracker's live reader (read-only too) can read the same GameData values for steps 5 and 7; the probe is the tool written to print the clock, EventMgr and scene objects, so steps 1 to 4 use it.
- **Never** type a write, grant or edit during steps 1 to 6. Step 7 is the only step that changes the game and is not run until the trainer's grant module exists.
- Keep logs, screenshots and save copies in a session folder **outside the repo**; only the filled results JSON is shared. Table addresses in a `--tables-cache` file are valid for one process run only.
- **Memory layouts belong to one port version.** Rekarina's was confirmed on 1.2.1 only. On a newer one, such as 2.0.11, do step 0 first; if its values do not match the screen, stop, and use the save checks instead.
- Work on **one primary port** for the whole session (Hookshot is the best documented). Repeat only steps 0, 2 and 4a on a second port (Rekarina) as a cross-check.
- Use a slot you do not mind changing (steps 5 and 6 progress it). Copy its `progress.sav` first; the probe uses that copy to know every key of the save.

Probe options used below: `--pid`, `--port-profile`, `--save`, `--tables-cache`, `--label`, `--log FILE.jsonl`, `--watch SECONDS [--count N] [--changes-only] [--mark]`, `--raw`, `--dump TYPE[,TYPE]`, `--key NAME_OR_0xHASH:TYPE`, `--measure-clock SECONDS`, `--engine-hearts`, `--diff FILE.jsonl`. Short form used in the steps (replace `<PID>`, `<PROFILE>`, `<SAVECOPY>`, and keep one `session/` folder):

```
P = python tools/live_probe.py --pid <PID> --port-profile <PROFILE> --save <SAVECOPY> --tables-cache session/tables.json
```

`--mark` reads your typing while it watches: type a label and press Enter; the next sample carries it. `--diff session/x.jsonl` afterwards prints every field that changed between consecutive samples, with the labels.

### Per-port notes

| Port | Game process | `--port-profile` | Chains (clock, EventMgr, scene) | Notes |
|---|---|---|---|---|
| Hookshot | `hookshot.exe` | `hookshot` | host = `0x1000_0000_0000` + guest; main module at guest `0x80020000` | main base is from a project note, not re-measured. If the probe warns that WorldMgr/EventMgr do not read as pointers, find the base (see "Main base" below) and pass `--main-base` |
| Longshot | `hookshot.exe` (the launcher `Longshot.exe` holds nothing) | `longshot` | as Hookshot | tell it from Hookshot by folder; table addresses differ |
| ReLink | `relink-game.exe` in `bin\` (not `ReLink.exe`) | `relink` | as Hookshot | |
| Rekarina | `Rekarina.exe` in `game\` (not the launcher, not `rekarina_xlate.exe`) | `rekarina` | identity mapping; main module at `0x70_0000_0000` | run the probe on the PC the game runs on; layout confirmed on 1.2.1 only; sweep window `[0x1_0000_0000, 0x70_0000_0000)` (about 10 GB, slow in Python: use `--tables-cache`) |
| Fritchii | `lichii.exe` | `fritchii` | **not available**: the guest base changes every run | the probe only reads GameData tables (steps 5, 7 and the GameData side of 4). Skip the clock/EventMgr/scene parts; time-of-day comes from the Hour/Minute keys |
| NX2navi | `Triforce.exe` | `nx2navi` | as Hookshot | not one of the five ports in the plan; included for completeness |

Two launchers share the exe name `hookshot.exe`: `--list-processes` prints path and a hint, pick the one whose folder matches the port.

**Main base.** The chains read `main_base + offset` pointer variables. Hookshot-family guest main base `0x80020000` and Rekarina `0x70_0000_0000` are used by default. If the probe warns, take the base from the engine vtable instead: the Life/MaxLife engine pair's vtable (`--engine-hearts` prints it on stderr, as the guest value) sits at main base + `0x4B63438`; vtable minus `0x4B63438` is the base (give it as `--main-base`). — guess for ports other than Hookshot and Rekarina.

## Step 0. Attach and sanity check (record the session)

1. Start the port, load the slot, stand in a field in daylight, no menu, no cutscene.
2. `python tools/live_probe.py --list-processes`; note the PID of the game process and its exe path.
3. `P --label s0-attach --log session/s0.jsonl` (first run sweeps for the tables: minutes on Hookshot-family and Rekarina; stderr shows progress and `table Bool: start=... count=...`). The Int64 table is first tried through the GameDataMgr header (fast).
4. Compare with the screen and record: `Life` (quarter hearts: 12 = 3 hearts), `MaxLife`, `CurrentRupee`, `CurrentStage`, the hour/minute keys, and which clock candidate (`clock.candidates.*`) matches the HUD hour.

Expected: tables Bool about 10,212 records (`count`), Int 1,144, Enum 101, Int64 28 (record counts as in a 1.1.1 save); CurrentRupee equals the wallet; both copies equal when idle; one clock candidate in `0..86399`; hour keys agree with the clock to within the hour. If tables are missing or the values do not match, stop and record what the probe printed: nothing later is trustworthy. — all likely

Record: `session.*`, `steps[S0]`.

## Step 1. Rooms and floors in one dungeon

Goal: find where the game keeps room and floor (not found statically). Use one dungeon with several floors (Inside the Deku Tree, Forest Temple).

1. `P --watch 0.5 --changes-only --raw --mark --log session/s1.jsonl --key WaterTemple_Room20_GetSmallKey:Bool` (swap in the dungeon's own room keys from [keys/room-door-puzzle.md](keys/room-door-puzzle.md); `*_GetSmallKey` and `DungeonRoomStep.*` are the proxies).
2. Walk into the dungeon. At every doorway or stair, just after the transition, type a label (`room-A`, `floor2-room-B`) and Enter.
3. Visit at least 3 rooms on one floor and 2 floors. Return to one room you were in before and label it again.
4. Ctrl+C; `python tools/live_probe.py --diff session/s1.jsonl > session/s1-diff.txt`.

Watch: `CurrentStage` (changes at a loading zone), `scene.scene` pointer, `raw.scene.+0x...` words, `raw.event_mgr.+0x...` words. A word that takes one value per room (and returns to it on revisit) is a room candidate; one that changes only between floors is a floor candidate. Expected: no known answer; stage name may stay constant inside a dungeon. Component 31 member `0x1AF87831` is the one static candidate and is not readable by key from the probe: note only whether any `+0x268`-area word follows the room. Screenshot the map screen for each label.

Record: `steps[S1]` (labels with the offsets that followed).

## Step 2. Cutscene start and end

1. Pick a cutscene you can trigger. If its `HavePlayedEvent.<name>` is still false (see [keys/cutscene-event-seen.md](keys/cutscene-event-seen.md)) pass it: `--key HavePlayedEvent.<name>:Bool`.
2. `P --watch 0.25 --changes-only --raw --mark --log session/s2.jsonl --key ...`
3. Label `pre` just before the trigger, `mid` while it plays (skip nothing), `end` the moment control returns, `post` 5 s later.

Watch: `event.flags@+0xB8` (bit 14 = event started, bit 11 = new requests refused), `event.index@+0x3C` / `+0x40`, `HavePlayedEvent.<name>`, raw EventMgr words. Expected: bit 14 set after the request succeeds; `+0x3C` is `-1` or a table index below the flowchart count and changes during the cutscene; `HavePlayedEvent.<name>` becomes true after it. Record whether bit 14 clears at the end (the docs do not say it does). Screenshot the first and last frame.

Record: `steps[S2]`.

## Step 3. Open and close a dialogue

1. Stand next to an NPC with 3 or more lines. `P --watch 0.25 --changes-only --raw --mark --log session/s3.jsonl`.
2. Labels: `idle`, `box-open` (first text visible), `last-line`, `box-closed`, `control-back`. Do it twice, once with a choice if the NPC has one.
3. Before and after, take `P --dump Int,Bool --label s3-dump-before` / `... after` once each (large; diff them: `--diff` on a log made with `--log`).

Expected: there is no dialogue-open flag and no global path to the window; "nothing changed in any watched field" is a valid result. A talk run through an event flow may move `+0xB8`/`+0x3C` like a cutscene. Record the field list that did change, if any.

Record: `steps[S3]`.

## Step 4. A game day: rate and speed scale

**4a Rate.** Stand in a field outside menus (no cutscene, no ocarina, not on a loading screen).
1. `P --measure-clock 120 --label s4a-run1 > session/s4a-run1.txt` then again for `run2`.
2. Repeat once in another kind of area (a dungeon or a fixed-time interior) as `run3`.

The probe samples every clock candidate once a second and prints `game s per real s` and `real s per game day` per candidate; the true clock is the one that is `monotonic=True`, in `0..86399` and whose hour matches the hour keys. Expected: wraps at 86400 (0x15180); the day length is not known statically. Speed scale = game seconds per real second of that candidate; a value of exactly 1.0 would mean the candidate counts real seconds, not game time. The clock must not be stopped (`IsWorldTimeStop`, `IsDisableTimeProgress` false: add `--key IsWorldTimeStop:Bool`). Record the rate per run and whether it is the same in the dungeon.

**4b Day boundary and Sun's Song.**
1. `P --watch 5 --changes-only --mark --log session/s4b.jsonl --raw`. Mark the moment the HUD shows dawn or dusk.
2. Take samples labelled `before-sun-song` and `after-sun-song` around one Sun's Song (play it outside any area where it does nothing).

Expected: Musician Int64 `0xD457EE3A` +1 per Sun's Song and no change at natural dusk/dawn (seen on Hookshot v2.1.0); the clock word wraps; the `+0x0C` day count rises by one per wrap (likely). Record the clock jump caused by the song.

Record: `steps[S4a]`, `steps[S4b]`.

## Step 5. Medal pass

Start with a photograph of every page of the Zelda Notes medal screen. Take `P --dump Int64 --label s5-start --log session/s5.jsonl` once. Every following sample uses `--dump Int64` so an unmapped counter shows up as `dump.Int64.#<index>[hash]` in `--diff`; the probe prints `derived.Traveler(...)` (IsVisitLocation true count of 36) and `derived.QuestChallenger(...)` (Step_ Enums equal to Complete, of 20) in every sample.

**5a One Hall of the Fallen Foes battle.**
1. Sample `s5a-before`. Start one Hall fight and abandon it; sample `s5a-abandon`.
2. Start the same fight and win it; sample `s5a-win`. Repeat the same win; sample `s5a-repeat`.
3. Pass the enemy key: `--key DefeatedEnemyNum.<Enemy>:Int` (names in [zelda-notes-medals.md](zelda-notes-medals.md), for example `Enemy_Dodongo`). Do not kill a Baby or King Dodongo in the same sample.

Expected: `DefeatedEnemyNum.<Enemy>` +1 per kill (statue opens at 1 or more); Int64 `0x9004BD5A` (Hero of Historic Battles, **guess**) and the unmapped Hall-pattern Int64s `0xC0BE46BC`, `0xFD680ADA` may move; abandon changes nothing (baseline). A monotonic change on the win and the repeat, none on abandon, supports the guess. Screenshot the medal screen and the Hall result.

**5b One new location.**
1. Sample `s5b-before` and list the `IsVisitLocation.*` that are `False` (36 flags, [zelda-notes-medals.md](zelda-notes-medals.md)).
2. Go to one place not yet visited; sample `s5b-arrive` right after the area loads, and `s5b-notes` after opening the Zelda Notes medal screen.

Expected: exactly one `IsVisitLocation.<Place>` false to true; derived Traveler +1 (tiers 10/20/30/complete); Int64 `0x15EA6AA2` (Explorer, **guess**) may move; `0x73736CDE` is the current area, not a visit count. Record which of Explorer's candidate keys moved.

**5c One amiibo scan.** Only if the port can scan or emulate one; otherwise mark the step `skipped`.
Sample `s5c-before`, scan once, sample `s5c-after` (plus `--dump Int`). Expected: no key is known for amiibo Enthusiast (tiers 5/10/20/50); the changed key list is the result. `IsGet.Armor_Child_Mask_Amiibo0/1` may flip depending on the figure (add them with `--key`).

**5d One challenge completed.**
1. Choose a challenge close to done (for example `Get_StoneOfWater`, `Meet_GreatFairy`; the 20 `Step_*` keys are in the probe's default list).
2. Sample `s5d-before`, complete it, sample `s5d-after`; photograph Quest Challenger.

Expected: that `Step_<Challenge>` Enum becomes `0x4C0A63F4` (Complete); derived Quest Challenger +1 (master 20, likely). If the on-screen count differs from the derived count, the app counts a different set.

After each sub-step run `python tools/live_probe.py --diff session/s5.jsonl`, and write the changed Int64 keys into the template. Anything that changed and is not in the key tables is a new lead; keep its hash and value before/after.

**5e One ordinary and one trap chest.** Gerudo Training Ground, room 10; both chests closed at the start ([chest-evidence.md](chest-evidence.md)). On a finished file, where they are usually open, do V01 instead.
1. Copy `progress.sav` to `session/chest-before/`. Open the ordinary chest `3750231902048775592` at (-39.5, 103.5, -130.8), save, copy to `chest-ordinary/`.
2. Open the trap `7881496104962067240` at (-45.6, 104.7, -145.9), save, copy to `chest-trap/`. Note what it does and whether it gives anything.
3. Load the save again and return: is each chest open or closed, and can the trap be opened again? Save, copy to `chest-reload/`.
4. `python tools/save_diff.py` on each copy and the one before it.

Watch: Bool `0x8602C326` (ordinary), Bool `0x43C7D0D9` (trap), and the 64-bit keys `3750231902048775592`, `3750231902048775594`, `7881496104962067240`, `7881496104962067242`. Expected: `0x8602C326` becomes true and stays; `0x43C7D0D9` may become true; the traps' 64-bit keys probably stay unset (local saves hold them apart from the flag; they may mean destroyed).

Record: `steps[S5a]` to `steps[S5e]` (medal screen values go next to the memory values).

## Step 6. fasttravel.sav before and after one unlock

Only if this build has fast travel (the code that writes the file is not in build 1.1.1, so the answer may be "not written").

1. Find the folder with `progress.sav` for this port; look for `fasttravel.sav` beside it. Copy the whole folder to `session/ft-before/`. Note the file list, sizes and times.
2. Unlock one fast-travel point, wait for the autosave (or save manually), copy the folder to `session/ft-after/`.
3. Print the file, before and after:
   ```
   python -c "import struct,sys;b=open(sys.argv[1],'rb').read();m,v,c=struct.unpack_from('<4sII',b);print(len(b),m,v,c,[hex(x) for x in struct.unpack_from('<%dI'%c,b,12)])" ft-after/fasttravel.sav
   ```
   Or open it in ImHex with `tools/imhex/oot_gamedata.hexpat` ([imhex-pattern.md](imhex-pattern.md)).
4. `python tools/save_diff.py ft-before/progress.sav ft-after/progress.sav --action "unlocked one fast-travel point"` for the progress keys that changed.

Expected: magic `FTVR`, version 1, count `n`, then `n` u32 hashes, zero to byte 1024; known samples hold `0xFE7A4B10` and `0x89C8217D`. After one unlock the count should rise by one and one hash appear (guess). Record the new hash, the place you unlocked, and whether the file existed before.

Record: `steps[S6]`.

## Step 7. Trainer grant tests (run later, after the grant module exists)

Not run in this session. Protocol so the first run is comparable. Always read back after writing, with the probe running (`--engine-hearts` for hearts) and the HUD in view.

**7a Hearts by keys.** Heart values are written through the engine object (16 bytes `{vtable, i32, murmur3}`, Life followed by MaxLife); a store write snaps back within one 0.5 s tick (confirmed for Life).
1. `P --engine-hearts --watch 0.5 --mark --log session/s7a.jsonl`; label `before`.
2. Trainer grants one heart container: MaxLife +4 (quarter hearts), Life = MaxLife. Label `after`; wait 10 s; take damage once; label `after-damage`.
3. Optional heart-piece recipe (likely): `PouchData.Obj_Heart_Piece.StockNum` +1 (3 wraps to 0), unnamed Int `0x0E34C167` +1, MaxLife +4 on the completing piece, plus the piece's flag.

Expected: HUD shows one more heart; the engine value holds after 10 s; the store copy matches. Record any snap-back.

**7b Rupees.**
1. Note wallet capacity (HUD). Label `before`.
2. Trainer writes both copies of `PlayerStatus.CurrentRupee` (Int `+0x1C` and `+0x20`) to an amount under capacity; label `after`; wait 10 s; pick up one rupee; label `pickup`.

Expected: HUD shows the value; the pickup continues from it (one port: 37 written showed 99, a pickup then showed 100); both copies read equal. Never exceed capacity (the game's own add clamps it).

Record: `steps[S7a]`, `steps[S7b]` (leave `pending` until run).

## After the session

1. Fill `data/ingame-results-template.json` (copy it; `status`, `verdict`, before/during/after per step; `verdict` against `expected_from_docs`). `python tools/validate.py` accepts the filled copy if it is dropped into `data/`.
2. Hand the copy, the `--diff` outputs and the screenshots to an agent: each confirmed row moves from likely or guess to confirmed in the matching doc and JSON, with one evidence line (what was done, what was read, port and version).
3. Do not commit logs, memory dumps, save copies or table caches.

## Open (this runbook does not settle them)

- Whether `main + 0x80020000` is right for ReLink, Longshot and NX2navi (only the Hookshot value is from a project note).
- Whether the clock layout in [runtime-state-locations.md](runtime-state-locations.md) (state vs helper at `+0xD48`, sub-clock at `+0x28`/`+0x58`) is right: the probe prints every candidate precisely so step 0 and 4a decide it.
- The sweep is pure Python and slow on 7 to 10 GB windows; if it is too slow on a port, take the table addresses from the tracker's reader instead (`--tables-cache` accepts the JSON written by the probe only).
