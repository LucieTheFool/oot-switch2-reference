# Runtime state locations (static, build 1.1.1)

Game version 1.1.1 (build E0F3CCFA...). Machine-readable: [../data/runtime-state-locations.json](../data/runtime-state-locations.json). Offsets are into `main`; per-build values do not carry across builds. **Static analysis only, nothing here was read from a running game: every row is *likely* at most.** Third-party symbol pack and notes (Kabosune, MIT) are cross-checked and credited where used.

## Global pointer variables (1.1.1)

| Name | main offset | GOT slot (holds the variable's address) | Use | Confidence |
|---|---|---|---|---|
| `WorldMgrPtr` | `0x4E7EAB0` | `0x4C7E898` | time of day, weather, wind | likely |
| `EventMgrPtr` | `0x4E94840` | `0x4C7E090` | event/cutscene manager | likely |
| `GameDataMgrPtr` | `0x4E842A8` | `0x4C7E180` | GameData store (stage name, medals, clock keys) | likely |
| `SceneMgrPtr` | `0x4E97648` | `0x4C7E178` | current scene = [mgr+0x1F0] | likely |
| `ZeldaNotesRecorderPtr` | `0x4E6B718` | - | play-log recorder | likely |
| `PlayerVtable` | `0x4B4C460` | - | validity check for the Player actor | likely |

A variable holds the object pointer (0 until created). Code reaches it either directly or through the GOT slot, which holds the variable's address. Always re-read after a stage change.

**Community projects have found more since** ([live-observations.md](live-observations.md)): an event is running when `[[main+0x4C7E090]]+0x68` is not 0, and the message window's state is at `+0x2F8` of the screen `MessageDialog_00`. They also contradict two rows here: sloperina walked an actor list at `main+0x4E90D90` in the running game, and `main+0x4B4C460` is a vtable other actors share, so it does not identify Link by itself. We have not checked these ourselves.

## Summary

| Need | Where | Status |
|---|---|---|
| Player position/rotation | Player actor `+0x31C` f32[3] / `+0x328` f32[3][4]; no static global to the actor | likely, chain open |
| Scene / stage | GameData `Sequence_CurrentBanc` String64 `0x1D6189DA` (called `CurrentStage` below), area Int `0x73736CDE`; scene object `[SceneMgr+0x1F0]` | likely |
| Room | GameData `DungeonRoom` Int `0x9B529F63`, -1 outside dungeons ([save-format.md](save-format.md)); not watched live | likely |
| Floor | not found | open |
| Cutscene / event | `EventMgr` (`+0xB8` flags, `+0x3C` index) | likely, needs live diff |
| Dialogue window | `WINDOW_SET_MESSAGE` buffers `+0x398/+0x428/+0x4B8`; open flag from sloperina: `+0x2F8` of screen `MessageDialog_00`, not checked by us | open |
| Game clock | `[[main+0x4E7EAB0]+0x578]+0x874` u32, seconds since midnight; the hour as f32 at `+0xA34` | likely, read live |
| Game day length | 86400 s of game time; real-time speed not derived | open |
| Medal counters | GameData Int64 table (`+0x850..`), record `+0x20` | likely |

## Player actor (Link) object

Status: **likely** (build 1.1.1, id `player-actor`)

Chain:
- No static global to the Player was found (the actor manager is not at the offset the third-party pack calls it; see actor-mgr-slot-correction).
- Reach Link by (a) the pack's Actor.MoveUpdate hook point, which hands the actor over each frame, or (b) a guest-memory sweep for objects whose first 8 bytes equal the Player vtable (main+0x4B4C460) then check the resource name.

| Offset | Type | Meaning |
|---|---|---|
| `+0x00` | ptr | vtable; Player vtable is main+0x4B4C460, base Actor vtable main+0x4B25E18 |
| `+0x270` | ptr | component block ('Actor.components') |
| `+0x270 -> +0x320` | ptr | movement component, embedded in the player object at actor+0x1D50 (pack: Player.movement) |
| `+0x10 (of the player object, then +0x58)` | ptr -> char[] | resource name; 'Player' for Link (pack) |

- Updated: Created by two constructors only (the Player vtable has exactly 2 code references in 1.1.1); lives while a stage with Link is loaded.
- **Read recipe:** Find candidate objects whose qword at +0 equals module_base+0x4B4C460 (the vtable is read per port; ports differ in guest base), then require [[obj+0x10]+0x58] == 'Player'. Re-validate the vtable every read; drop the cached pointer on any stage change (CurrentStage key).
- Validity check: vtable qword == base+0x4B4C460 and resource name 'Player'
- Evidence: Pack gives vtable and fields (build E0F3CCFA); our static check: Player vtable referenced from exactly 2 functions (constructors), Actor vtable from 1.
- Open:
  - Static global chain to the player: sloperina walks an actor list at `main+0x4E90D90`, not checked by us.
  - Whether a second Player-vtable object (e.g. child/adult swap or cutscene copy) can exist at once.

## Player position and rotation

Status: **likely** (build 1.1.1, id `player-position-rotation`)

Chain:
- Player actor (see player-actor).

| Offset | Type | Meaning |
|---|---|---|
| `+0x31C` | f32[3] | position x,y,z (metres-like units; pack Actor.position) |
| `+0x328` | f32[3][4] | rotation, 3x4 matrix of floats (pack Actor.rotation); yaw = atan2 of the matrix row, not an Euler triple |
| `[[[[actor+0x270]+0x50]+0x20]+0x10]+8 -> +0x20 -> +0xE0` | f32[3] | character-controller body velocity (read only) |

- Updated: Written by the actor's move update each frame. Copies of the position exist in several places and most are rewritten by the game, so only read.
- **Read recipe:** After the Player validity check read 12 bytes at +0x31C and 48 bytes at +0x328 in one read; reject non-finite values; use two reads 1 frame apart to confirm they changed while moving. Never write (copies are overwritten; use the game's own set-position function).
- Validity check: floats finite and |coordinate| < 1e6; Player validity check passed in the same read
- Evidence: Pack field table; ACTOR_SET_POSITION (main+0x944E70) takes (Actor*, float[3], bool). Not re-derived statically here.
- Open:
  - Units/axis convention (up axis) not measured live.
  - Rotation matrix layout (row vs column major) unverified.

## Current scene, room and floor id

Status: **likely** (build 1.1.1, id `scene-room-floor`)

Chain:
- Primary (save-store route, no pointers): GameData String64 `Sequence_CurrentBanc` key 0x1D6189DA (text at record+0x74), Int 'current area number' 0x73736CDE, previous area 0x37C3F735; resolved through the live GameData tables per live-memory.md.
- Object route: scene manager pointer variable main+0x4E97648 (GOT slot main+0x4C7E178 holds its address); current scene = [mgr+0x1F0]; component array at [scene+0x50]=count (>=0x20) and [scene+0x58]=array; component index 31 at +0xF8.

| Offset | Type | Meaning |
|---|---|---|
| `mgr+0x1F0` | ptr | current scene object; null while no scene (accessor returns 0 off the main thread when mgr+0x490 bit 5 is set) |
| `scene+0x50 / +0x58` | u32 / ptr | component count / component pointer array (pack: 41 named components) |
| `component[31]+0x268` | GameData struct handle | the component reads Int member 0x1AF87831 of that struct through GAMEDATA_GET_INT; meaning unknown (candidate for a room/floor counter) |

- Updated: Scene object replaced on every stage load; the stage-name String64 flips as soon as a loading zone is passed.
- **Read recipe:** Poll the GameData String64 CurrentStage (stage ids and areas: rooms.md/areas.md) once per second; treat a changed string as a scene switch and invalidate every cached actor pointer. Room and floor have NO confirmed live location: for dungeons use the room/door GameData keys (DungeonRoomStep.*, room-door-puzzle) as a proxy.
- Validity check: String64 text is one of the 80 known stage ids; area index in 0..~26
- Evidence: live-memory.md (CurrentStage confirmed live); rooms.md (area keys confirmed in saves). Static: scene-manager accessor reads +0x1F0 and component 31 at +0xF8 (decompiled, 1.1.1).
- Open:
  - Floor number: no live location found. Room index: GameData `DungeonRoom` (`0x9B529F63`), not watched live yet.
  - Meaning of member 0x1AF87831 and component 31.

## Cutscene / event flow running state

Status: **likely** (build 1.1.1, id `cutscene-event-running`)

Chain:
- EventMgr pointer variable main+0x4E94840 (GOT slot main+0x4C7E090 holds its address; pack name EVENTMGR_PTR). EVENT_REQUEST is main+0xD7A820 (EventMgr*, EventRequest*).

| Offset | Type | Meaning |
|---|---|---|
| `mgr+0xB8` | u32 flags | bit 11 set = new requests are refused; bit 14 is set by a successful EVENT_REQUEST (so it marks 'an event was started') |
| `mgr+0x3C / +0x40` | s32 | index of the running flowchart / entry in the flowchart table (table pointer reached through a global at main+0x4E982E0, +0x38) |
| `mgr+0x80` | ptr | timer/entry array (stride 12, 16 slots + 0x400 slots at +0xC0 floats); used by event timers |

- Updated: EVENT_REQUEST sets bit 14 on success; the EventMgr is created and destroyed with the framework (null before it exists).
- **Read recipe:** Read the pointer variable (module base + 0x4E94840); null => no manager. If non-null read u32 at +0xB8 and s32 at +0x3C. Treat 'event active' as (bit 14 of +0xB8) but only as a hint: confirm by watching +0x3C change while a cutscene runs (needs a live check, no live data yet).
- Validity check: EventMgr pointer in guest range; +0x3C either -1 or < flowchart count
- Evidence: EVENT_REQUEST decompiled: refuses when +0xB8 bit 11, sets +0xB8 bit 14 on success. Two small getters index a flowchart table with +0x3C / +0x40. GameData keys HavePlayedEvent.* record finished cutscenes (cutscene-event-seen).
- Open:
  - Is an event running: `[[main+0x4C7E090]]+0x68` is not 0 (Longshot and sloperina). It read 0 during normal play on 2026-12-22; not yet seen while an event ran. Bits 11/14 and +0x3C/+0x40 need a live diff.
  - SeqQueryIsEventRunning (a script query name) has no direct code reference, so its implementation was not found.

## Dialogue / talk window state (WINDOW_SET_MESSAGE)

Status: **likely** (build 1.1.1, id `dialogue-talk-window`)

Chain:
- WINDOW_SET_MESSAGE = main+0xA6C460, (window*, const char** file, const char** label). The window object is a UI object; no global to it was found. Reach it by hooking WINDOW_SET_MESSAGE (arg 1) or by sweeping.

| Offset | Type | Meaning |
|---|---|---|
| `window+0x318` | struct | passed to the message resolver as the lookup key |
| `window+0x398 (capacity u32 at +0x3A0)` | char[] | message file name copied from arg 2 |
| `window+0x428 (capacity at +0x430)` | char[] | message label copied from arg 3 |
| `window+0x4B8 (capacity at +0x4C0)` | char[] | combined 'file:label' text |

- Updated: Written when a message is set (before it is shown). It is NOT cleared by this function.
- **Read recipe:** Do not treat a non-empty string as 'dialogue open': the buffers persist. Use event running state (cutscene-event-running) plus a change of the +0x4B8 text between frames as the 'new line shown' signal; hooking WINDOW_SET_MESSAGE is the reliable trigger.
- Validity check: +0x4B8 text matches '<file>:<label>' with printable ASCII
- Evidence: WINDOW_SET_MESSAGE decompiled (1.1.1): bounded copies into those three buffers, sprintf-style '%s:%s' into +0x4B8; early exit when the resolver at [[[slot]+0x38]+200] is null.
- Open:
  - Not found here; sloperina reads the window state at `+0x2F8` of UI screen `MessageDialog_00` ([live-observations.md](live-observations.md)). Not checked by us.

## Running game clock (time of day, day counter)

Status: **likely** (build 1.1.1, id `game-clock`)

Chain:
- WorldMgr pointer variable main+0x4E7EAB0 (GOT slot main+0x4C7E898 holds its address); WorldMgr object is 0x40D8 bytes, built by main+0xF93A70.
- state = [WorldMgr+0x578] (object with a vtable).
- Seconds: virtual call state->vtable[+0x30]() returns world time in seconds (pack: the game takes it mod 86400); day pieces: vtable[+0x38] and (state qword[0x1A9]+0x40) as fallback.
- Clock helper object reached from the state at +0xD48 (read by main+0x3424ED0).

| Offset | Type | Meaning |
|---|---|---|
| `state vtable +0x30` | int fn(state) | world time in seconds; time of day = value mod 86400 |
| `state vtable +0xE8` | float fn(state) | float time-related value (used by lighting/sky code) |
| `state vtable +0xF0` | int fn(state) | current weather: 0 clear,1 rain,2 snow,3 thunderstorm,4 cloudy (pack) |
| `clock+0x08` | u32 | seconds-of-day state of a clock sub-object (wraps at 86400 = 0x15180); +0x0C day count accumulated, +0x10 days advanced by the last step |
| `clock+9 bit 1` | flag | selects the sub-clock at +0x20 (clear) or +0x50 (set); its seconds value is at sub+8 (so +0x28 / +0x58) |

- Updated: WmSetTime (main+0x34522D0, pack) queues a time set applied on the next WorldMgr update; the per-frame updater main+0x3CDF70 advances a clock object and carries over whole days.
- **Read recipe:** Read pointers without calling game code: base+0x4E7EAB0 -> WorldMgr -> +0x578 -> state, then read the vtable-called function's data via the clock object (+0xD48) seconds at the sub-clock +8. If layout checks fail, fall back to calling nothing and use the GameData Int keys Npc_TimeSignal.Hour/.Minute (0x20DE11CA/0xB704A9B1) and SimpleHourForMessage (0x4D22AE4A), which the game updates live (time-of-day.md).
- Validity check: seconds value in 0..86399 after mod; hour*3600 within one frame of the GameData hour key
- Evidence: Decompiled 1.1.1: many callers use [[WorldMgr+0x578]->vtable+0x30]; clock code uses the constant 0x15180 (86400) throughout; sunrise/sunset hours come from tables (time-of-day.md).
- Open:
  - Exact object layout of the clock (offsets inside 'clock' are from decompiler arithmetic, not live).
  - Answered 2026-12-22: the pointers alone are enough, state +0x874 u32 is the seconds since midnight and +0xA34 f32 the hour (Rekarina 2.0.11).

## Length of a game day and clock speed

Status: **likely** (build 1.1.1, id `game-day-length`)

Chain:
- Same objects as game-clock.

| Offset | Type | Meaning |
|---|---|---|
| `86400` | constant | seconds in a game day in the clock code (0x15180); wrap/carry constant, also 54000 (15:00) appears as a literal default time |
| `per-frame step` | float scale | the updater multiplies the frame delta by a speed value; string 'TimeScale' is referenced by main+0xCA3E80 and flag key IsWorldTimeStop / IsDisableTimeProgress stop the clock |

- Updated: Advanced every frame by main+0x3CDF70 (delta time x scale), carried into the day counter at clock+0xC.
- **Measured 2026-12-22** on Rekarina 2.0.11: the seconds value rose from 77362 to 80248 in 24 s of play in the child Market, and a second reading over 3 minutes agreed. That is 120 game seconds per real second, so **a game day lasts 12 real minutes**.
- Validity check: two samples at least 10 s apart; clock must not be stopped (IsWorldTimeStop false)
- Evidence: 86400 is the only modulus in all clock helpers (4 functions at main+0x3420940..0x3425180); step scale not isolated.
- Open:
  - A second measurement in another place and port.
  - Whether speed differs by area (FixedField vs MainField) or sleep/ocarina.

## Zelda Notes medal counters (Int64 stats)

Status: **likely** (build 1.1.1, id `medal-counters`)

Chain:
- GameDataMgr pointer variable main+0x4E842A8 (GOT slot main+0x4C7E180) -> manager.
- Int64 table (GameData type 22) inside the manager: count at +0x850, records pointer at +0x858, hash map at +0x860, map size at +0x86C (pack docs, code at main+0xB9AC3C).

| Offset | Type | Meaning |
|---|---|---|
| `record (stride 0x30)` | s64 | value at +0x20, copy at +0x28; first qword = Int64 table vtable |
| `key hashes` | u32 | Monster's Bane 0xF7CB0EE2, Wealthy One 0x0B7F5726, Distance Trekker 0x3EEAFADD, Lover of Luxury 0x1957B8C5, Economizer 0x55EEF6BB, Magic User 0xF5F1954D, Treasure Hunter 0x4766A777, Social Butterfly 0x64B98A4E, Game Player 0x3F31AD53, Angler 0xCAA00E60, Grass Slasher 0x2A24450A, Crusher 0xCB183657, Musician 0xD457EE3A; UInt Citizen of Hyrule 0xE573F564 (seconds); Int Token Collector 0x04735978 |

- Updated: Raised by the game on each qualifying action; also fed by the Zelda Notes recorder (next entry). Values are saved.
- **Read recipe:** mgr = [base+0x4E842A8]; if mgr==0 stop. records=[mgr+0x858], n=u32[mgr+0x850]; look up the hash in the map ([mgr+0x860], size u32 at +0x86C, probe from hash % size, entry {u32 hash,u32 index}) or sweep records for the table vtable; read s64 at record+0x20. Validate: first qword equals the Int64 vtable seen at the sweep, and value >= 0 and equals the +0x28 copy.
- Validity check: record qword0 == Int64 table vtable; value == copy; value monotonic non-decreasing between reads
- Evidence: live-memory.md (Int64 stride 0x30, value +0x20 confirmed live via Musician; +0x28 copy likely); achievements.json; pack docs for +0x850..+0x86C (not re-verified statically; GameDataMgr variable has 1,044 code references in 1.1.1).
- Open:
  - +0x850.. offsets are from the third-party doc, not re-derived by us.
  - Distance Trekker counts metres; whether the live value lags the save is untested.

## Zelda Notes play-log recorder (event feed)

Status: **likely** (build 1.1.1, id `zelda-notes-recorder`)

Chain:
- Pointer variable main+0x4E6B718 holds the recorder (0 until created); 65 code references / ~50 functions in 1.1.1 (adders call it with (recorder, entry*)).

| Offset | Type | Meaning |
|---|---|---|
| `recorder+0x0000` | 24-byte entries x1024 | {u32 time,u32 kind,u32 name1,u32 name2,s32 value1,s32 value2} |
| `recorder+0x6000` | u32 next slot; u32 count (+0x6004) | ring buffer index, count <= 1024 |
| `recorder+0xB420` | queue | second queue the adder also writes (flags byte updated here) |

- Updated: Adder main+0xE46590 writes the slot, advances, wraps at 1024.
- **Read recipe:** Read count at +0x6004 and next at +0x6000; new entries since last poll are slots (last_next .. next) modulo 1024; stop on count==0.
- Validity check: count <= 1024 and next < 1024
- Evidence: Third-party zelda-notes doc; our check: the variable exists with 65 references and the decompiled adder writes the +0xB420 queue.
- Open:
  - Entry 'kind' codes are only partly mapped (third-party doc).

## Correction: the 'actor manager' slot at main+0x4E90D90

Status: **likely** (build 1.1.1, id `actor-mgr-slot-correction`)

Chain:
- Third-party notes call pack address 0x84EB0D90 (main+0x4E90D90) the actor manager slot.

| Offset | Type | Meaning |
|---|---|---|
| `main+0x4E90D90` | ptr var | holds a 0x490-byte singleton made at main+0xD14240 (embedded sead-style singleton node at +0x470) |
| `obj+0x440 / +0x44C / +0x450 / +0x80` | int/int/int/ptr | compared with the current thread id and used with mutexes in the callers |

- Updated: -
- **Read recipe:** Disputed. sloperina walks a tree at `+0x38` of this object and found 140 to 1,000 actors in the running game, which is stronger than our static reading ([live-observations.md](live-observations.md)). Check it before relying on either.
- Validity check: -
- Evidence: 960 functions reference it; decompiled constructor and users show mutex/thread-id checks, no actor list.
- Open:
  - Real role; real ActorMgr location.

## Cross-checks

- `live-memory.md`: GameData tables, CurrentStage String64 and Int64 layout agree with the medal and scene rows; it states the Float/UInt/Vector3 stores are not located, so a position key is not available there.
- `time-of-day.md`: said the running clock was open; this adds the WorldMgr state and the 86400 constant. Sunrise/sunset hours stay in that doc.
- `rooms.md` / `areas.md`: stage ids and the area index keys are the safe scene signal; they give no live room or floor.
- Third-party notes call main+0x4E90D90 the actor manager slot; our decompile of its constructor and users shows a 0x490-byte mutex/thread-id object instead, so the label is disputed: sloperina found 140 to 1,000 actors through it in game.

## Not determined

- Our own check of the actor list, the message window and the running event; and the floor number. Next step: one live session with a cutscene and a talk.

**Versions read:** [Kabosune/oot-remake-modding](https://github.com/Kabosune/oot-remake-modding/blob/df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498/symbols/e0f3ccfa.toml) at `df9c4268`; [PracticeROM/sloperina](https://github.com/PracticeROM/sloperina/blob/0459b7a2bff5e0aa4fe44173436730cfab6d11b6/docs/FINDINGS.md) at `0459b7a2`.
