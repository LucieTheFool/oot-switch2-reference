# In-game session checklist (build 1.1.1)

One-page version of [ingame-runbook.md](ingame-runbook.md); the runbook has the reasons, the expected values and the per-port notes. Results: a copy of [../data/ingame-results-template.json](../data/ingame-results-template.json). Everything listed as expected is likely or guess until you read it.

**First do the save checks in [verification-delta.md](verification-delta.md)** (first sitting: five checks, 45 minutes). They replace 4a, 5a, 5b, 5c and 5e below unless you want live values too.

`P` = `python tools/live_probe.py --pid <PID> --port-profile <PROFILE> --save <SAVECOPY> --tables-cache session/tables.json`

**Before:** [ ] copy `progress.sav` of the slot  [ ] session folder outside the repo  [ ] `--list-processes`, note the game PID (not the launcher)  [ ] one primary port; Rekarina: layout confirmed on 1.2.1 only, so step 0 decides  [ ] no writes in steps 0 to 6

| # | Do | Run | Watch / save | Expected |
|---|---|---|---|---|
| 0 | field, daylight, no menu | `P --label s0 --log session/s0.jsonl` (first run sweeps, minutes) | Life, MaxLife, CurrentRupee vs HUD; stage; which clock candidate matches the HUD hour | tables found; values equal the HUD; a clock value in 0..86399 |
| 1 | one multi-floor dungeon, 3 rooms + 2 floors, revisit one room | `P --watch 0.5 --changes-only --raw --mark --log session/s1.jsonl` | type a label + Enter at every doorway; then `--diff` | no known answer: raw scene/event words that follow room or floor |
| 2 | one cutscene (key false before) | `P --watch 0.25 --changes-only --raw --mark --log session/s2.jsonl --key HavePlayedEvent.<name>:Bool` | labels pre, mid, end, post | `+0xB8` bit 14 set; `+0x3C` -1 or an index; HavePlayedEvent true after |
| 3 | talk to an NPC (twice, once with a choice) | `P --watch 0.25 --changes-only --raw --mark --log session/s3.jsonl` | labels idle, box-open, last-line, box-closed | possibly no change at all (valid) |
| 4a | field, outside menus | `P --measure-clock 120` twice; once in a dungeon | game s per real s, real s per day, `monotonic=True` candidate | wraps at 86400; rate unknown |
| 4b | through dawn/dusk; one Sun's Song | `P --watch 5 --changes-only --mark --raw --log session/s4b.jsonl` | clock wrap, day count, Musician `0xD457EE3A` | +1 per song, none at natural dusk |
| 5 | photograph all medal pages first | `P --dump Int64 --label s5-start --log session/s5.jsonl`, add `--dump Int64` below | `--diff` after each sub-step; screenshots | derived Traveler / Quest Challenger printed each sample |
| 5a | Hall fight: abandon, win, win again | `... --key DefeatedEnemyNum.<Enemy>:Int` | `0x9004BD5A`, `0xC0BE46BC`, `0xFD680ADA` | kills +1; abandon changes nothing |
| 5b | one new place | sample before / on arrival / on the notes screen | one `IsVisitLocation.<Place>` false to true; `0x15EA6AA2` | Traveler +1; Explorer unknown |
| 5c | one amiibo scan (skip if impossible) | `--dump Int64,Int` before/after | changed keys; amiibo masks | no known key |
| 5d | one challenge | before/after | `Step_<Challenge>` and Quest Challenger count | Step becomes `0x4C0A63F4`, count +1 |
| 5e | Training Ground room 10: open the ordinary chest, then the trap, then reload | copy `progress.sav` at each stage; `tools/save_diff.py` | `0x8602C326` (ordinary), `0x43C7D0D9` (trap), the four 64-bit keys | ordinary true and stays; trap unknown |
| 6 | one fast-travel unlock (if the build has it) | copy save folder before/after; `python -c` one-liner from the runbook; `tools/save_diff.py` on progress.sav | `fasttravel.sav` count and hashes | `FTVR`, v1, n, hashes; or not written |
| 7a | LATER, trainer grant module | `P --engine-hearts --watch 0.5 --mark` | engine Life/MaxLife, HUD | +4 quarter hearts, holds 10 s |
| 7b | LATER, trainer grant module | label before/after/pickup | both copies of `CurrentRupee`, HUD | HUD shows value; pickup continues |

**After:** [ ] fill the results JSON (status, verdict, before/during/after per step)  [ ] screenshots and `--diff` outputs next to it  [ ] nothing from `session/` committed
