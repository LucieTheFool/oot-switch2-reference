# Live process memory: attaching to a port

Game version 1.1.1. Machine-readable: [../data/live-memory.json](../data/live-memory.json).
For a separate source-based comparison of RPC backends, GameDataMgr pointers and player telemetry, see [the Ocarina Atlas audit](live-memory-emulators.md).
Key hashing and the save container: [save-format.md](save-format.md). What is safe to write: [editing.md](editing.md).
Step-by-step recovery after a port update moves the tables: the [re-derive guide](https://github.com/LucieTheFool/boomerang-tracker/blob/main/docs/rederive-layout.md) (also summarised in section 8).

Every fact carries a confidence (**confirmed** / **likely** / **guess**) and a line of evidence. Everything comes from read-only observation of running ports (`PROCESS_VM_READ` plus `PROCESS_QUERY_LIMITED_INFORMATION`), saves and the data tables; nothing was decompiled.

The live tables are a copy of the same GameData store that saves are written from. Trust them only after they agree with the latest save, and re-check the vtable before every access: records can move.

## 1. Processes

Attach to the **game** process (or the emulator). Launchers hold no game memory.

| Port | Game process | Launcher / helper | Role | Confidence | Evidence |
|---|---|---|---|---|---|
| Hookshot | `hookshot.exe` | none | game | confirmed | tables found and matched a save |
| Longshot | `hookshot.exe` | `Longshot.exe` (starts the game, holds nothing) | game | confirmed | same exe name as Hookshot; tables found at a different address |
| NX2navi | `Triforce.exe` | none | game | confirmed | tables found and matched a save |
| ReLink | `relink-game.exe` (in `bin\`) | `ReLink.exe` | game | confirmed | tables found and matched a save |
| Fritchii | `lichii.exe` | none | emulator (the game lives inside it) | confirmed | tables found by sweeping mapped blocks |
| Rekarina | `Rekarina.exe` (in `game\`) | `Rekarina-Launcher.exe`; helper `rekarina_xlate.exe` is not the game | game | confirmed | live process checked; Life/MaxLife pair found and the tables matched a save |

Hookshot and Longshot share the exe name, so tell them apart by folder or by the Bool table's address (section 4). Do not attach to launchers or helpers: nothing useful is in them. — likely (the port notes say they hold no game memory; not swept)

## 2. Guest address to host address

| Port | Mapping | Vtable range | Confidence | Evidence |
|---|---|---|---|---|
| Hookshot, Longshot, NX2navi, ReLink | host = `0x1000_0000_0000` + guest | small guest pointers, `1` to `0x1_0000_0000` | confirmed | the Life/MaxLife engine pair and the tables read at host `0x1010_xxxx_xxxx`; guest heap starts at `0x10_0000_0000` (about 7 GB) |
| Rekarina | identity: host = guest (guest base 0) | `0x70_xxxx_xxxx` (game code at `0x70_0000_0000`) | confirmed | engine vtable `0x7004B63438` found exactly once as a Life/MaxLife pair on a live 1.2.1 process |
| Fritchii (`lichii.exe`) | no fixed offset; memory is placed anew every run in `MEM_MAPPED` blocks | small guest pointers | confirmed | tables found in the ~7 GB physical-memory block; a second kind of block is many smaller linear views at one fixed offset |

- Fritchii: two kinds of mapped block hold game memory. The big physical-memory block changes its guest-to-host mapping from one chunk to the next, so guest pointers inside records cannot be turned into host addresses with one offset. Records themselves (strides, copies, vtable) are unchanged. — confirmed
- A pointer found inside a record (for example the location list's element pointer) is a guest address. Add the port's guest base; on Fritchii find the base from the elements' own self-pointers (each element starts with a pointer to its own text) and re-verify them on every read. — confirmed (Hookshot-family and Fritchii logic); the self-pointer route on a recomp build is not yet confirmed
- The engine vtable is the same offset into the program in two ports: Hookshot `0x84B83438` minus its program base `0x80020000`, and Rekarina `0x7004B63438` minus `0x7000000000`, are both `+0x4B63438`. The two ports run the same game code. — confirmed (both found live; the Hookshot program base is taken from a project note, not re-measured here)

## 3. Finding the tables

The store keeps typed record arrays. Each array is a run of equally spaced records that all start with the **same 8-byte vtable pointer**, preceded by a **hash map** of `{u32 key hash, u32 record index}`.

1. Choose the memory to search: the heap window for the port (section 4), or every readable `MEM_MAPPED` block (`VirtualQueryEx`) for Fritchii, biggest first. Rekarina: committed readable blocks in `[0x1_0000_0000, 0x70_0000_0000)` (about 5,600 blocks, 9.9 GB). — confirmed
2. For each type, find runs of at least `minRecords` records at the type's stride that share one vtable inside the port's vtable range. The vtable is read from the run, never hard-coded. — confirmed
3. Read the hash map before the run: walk backward from the array start in 8-byte steps (maps seen use about 50 to 65 bytes per record, so allow 128 per record), keep `{hash, index}` pairs where `index < count`; on a hash seen twice the entry nearest the array wins. — confirmed (reproduces the save's values)
4. Resolve a key through the map to a record index, then read the value at the type's value offset. Never guess an address from a name. — confirmed
5. Score each run against the latest save: share of the save's keys whose live value agrees. Keep the best run per type. Use the tables only while at least 90% of the save's true flags are still true and at most 3 permanent 64-bit keys are missing; at the title screen or in another file this fails. — confirmed (the numbers are a project choice that separated real tables from look-alikes)
6. The map is also documented, from a host-side view of the game, as a linear-probe table over `hash % size` with an empty slot marked by hash 0, in a `{count, entries, table, size}` container header. A backward scan finds the same pairs without knowing the container offset. — likely (a port's published host code; consistent with the scan)

Cross-check that the right run was chosen: record counts match the data list (section 4's counts are what a save of the same version holds, e.g. 10,212 Bool, 1,144 Int, 101 Enum). — confirmed

## 4. Tables: strides, value offsets, copies

| Table | Stride | Value | Copies | Keys in a 1.1.1 progress save | Hash-map keys? | minRecords used |
|---|---|---|---|---|---|---|
| Bool | `0x18` | u8 at `+0x16` | `+0x16`, `+0x17` | 10,212 | yes | 2000 |
| Int | `0x28` | i32 at `+0x1C` | `+0x1C`, `+0x20` | 1,144 | yes | 200 |
| Enum | `0x38` | u32 at `+0x1C` (murmur3 of the value name, as in saves) | `+0x1C`, `+0x20`; `+0x18` is the default and is never written | 101 | yes | 30 |
| String64 | `0x108` | text at `+0x74` | one (`+0x74`) | 30 | yes | 5 |
| Int64 | `0x30` | i64 at `+0x20` | `+0x20`, `+0x28` | 28 | yes | 10 |
| 64-bit keys (placed objects) | `0x10` | u8 at `+0x0C` (1 = set) | none | 1 key of type Bool64bitKey; 11,658 entries in the table on Hookshot v2.1.0 | no, sorted by key | 1000 ascending keys |
| String64Array (location list) | `0x90` | element count u32 at `+0x80`; guest pointer at `+0x88` to elements (`0x50` bytes each, text at `+0x0C`) | second copy at `+0x70` / `+0x78`, updates at the same moment | 3 | yes | 2 |

Confidence: Bool, Int, Enum, String64, 64-bit table **confirmed** (values matched saves: 10,205 of 10,212 Bool, 1,138 of 1,144 Int, 101 of 101 Enum and every permanent 64-bit key; the rest changed after the save). Int64 **confirmed** for the stride and value offset (the Musician counter), the `+0x28` copy **likely**. String64Array **confirmed** (stage and place names read live).

Not located (open): the Float, UInt, Vector3, IntArray/EnumArray and Binary stores. A port's host code lists Float and UInt containers next to the others, so they exist. — likely

### String64 detail
Three 64-byte text buffers, each following a pointer and a capacity. The one at `+0x74` is the current value; the stage name key `0x1D6189DA` changes as soon as a loading zone is passed. — confirmed

### 64-bit key entry
`u64 key at +0x0`, class byte at `+0x8` (`0x18` permanent: Skulltulas, heart pieces; `0x58` respawning, cleared again later with a counter in the last byte), set byte at `+0xC`. The entries are sorted ascending. To find the table: take the ascending-key run that holds most of the save's set keys; on a new file with none set, prefer the longest run. — confirmed

### Engine value objects (not part of the table)
16 bytes, 8-byte aligned: u64 vtable at `+0x0`, i32 value at `+0x8`, u32 murmur3(key) at `+0xC`. `PlayerStatus.Life` (`0x31AB5580`) is directly followed by `PlayerStatus.MaxLife` (`0xFBE01DA1`) with the same vtable; that vtable occurs exactly twice in all guest memory on Hookshot. Two other Life/MaxLife pairs are per-frame copies. The address changes every run; find by hash scan, re-check vtable and hash before every access. — confirmed (writing the object healed Link and the HUD followed; the layout survived a restart on Hookshot; on Rekarina the pair was found with 12 of 12 reads agreeing)

## 5. Copies: which one the game reads back

| Observation | Confidence | Evidence |
|---|---|---|
| Both value copies hold the same value when the game is idle. | likely | both-copy writes read back equal and the idle read-back after the rupee test showed no split; no full-table comparison was made |
| For a value the game recomputes from its own state each frame (hearts), the game rewrites the **first** copy (`+0x1C`) every frame and the **second** (`+0x20`) trails as the previous or committed value. | confirmed | after a write of 20 the read-back was `[16, 20]` six times: the first copy was already overwritten, the second was not |
| For a value the store owns (rupees), writing **both** copies took effect in the HUD, and a pickup then continued from the new value. | confirmed | 37 written live showed 99; a rupee pickup then showed 100 |
| Whether the game reads the first or the second copy for a store-owned value is not known: only both-copies writes were tried. | guess | no single-copy write test |
| So: always write every copy, read all copies back, and treat the first copy as the one the game refreshes. | likely | follows from the two tests above |
| A store write to a value that has an engine object (hearts) lands and then snaps back; write the engine object instead. | confirmed | store writes reverted within one 0.5 s tick |

String64 has a single copy; the 64-bit table has none.

## 6. Per port and version

Only game version 1.1.1 was available; 1.0.0 is untested (guess).

| Port | Version tested | What the tables looked like | Confidence |
|---|---|---|---|
| Hookshot | v2.1.0 | Bool array at host `0x1010_99F4_F418`; strides and offsets as in section 4 | confirmed |
| Longshot (a fork of Hookshot v2.0.5) | v1.0.0 | Same strides, offsets and even the same distances between tables; Bool array at host `0x1010_7EEA_F418` | confirmed |
| NX2navi | game exe `Triforce.exe`, checked on v0.4.0 | Same layout and keys; Bool array at host `0x1010_8BDA_F418` | confirmed |
| ReLink | v0.7.7 | Same layout; tables at the same address as NX2navi v0.4.0 | confirmed |
| Fritchii | v5.8.4 | Same tables; address differs every run; sweep took about 30 s | confirmed |
| Rekarina | 1.2.1, 2.0.11 | Same strides, offsets and 64-bit table on both, same vtables; guest base 0; vtables `0x70xxxxxxxx` (Bool table vtable `0x7004C20658`); sweep about 7.5 s; no stable table address, remember where it was found | confirmed |

- Across Hookshot, Longshot and NX2navi/ReLink **only the start address moved**; nothing in a record changed. The three Bool addresses share their low 16 bits (`0xF418`). — confirmed (three builds measured); the shared low bits are likely an allocation-alignment effect (guess)
- A build update that keeps the record layout is found again by a plain sweep; a build that changes strides, value offsets or vtable range needs the re-derive method (section 8). No update so far has changed the layout. — confirmed for the builds above
- The NX2navi launcher package version differs from the game exe version used above (the tracker also lists a 0.12.0 package); which version number belongs to which build is not settled. Open question.
- No difference in the save container between ports (see [save-format.md](save-format.md)). — confirmed

## 7. Writing safely

1. Resolve the key through the hash map to a record, and confirm the record's first 8 bytes still equal the table's vtable.
2. Write every copy (Bool `+0x16` and `+0x17`; Int and Enum `+0x1C` and `+0x20`; Int64 `+0x20` and `+0x28`), then read all of them back. — confirmed for Bool and Int (writes held); Enum and Int64 are the same rule, **likely**
3. Hearts go through the engine object; the store record snaps back. — confirmed
4. A possession flag does not equip wearables or grant abilities by itself; keys with reset bit 0 or 8 are cleared at a load zone ([reset-types.md](reset-types.md)). See [editing.md](editing.md). — confirmed
5. A live write reaches disk only when the game saves. — confirmed

## 8. Re-deriving after an update (summary)

When a port update moves the tables and a sweep with the known strides finds nothing:

1. Run the read-only sweep (section 3) over the port's window and note whether runs appear at all. Strides are the same if runs at `0x18`, `0x28`, `0x38` exist.
2. Do one isolated in-game action that sets one known Bool (a unique heart piece, a Gold Skulltula), wait for the save, and diff two reads of the Bool array: exactly one value byte at `+0x16` should flip. Repeat with a second flag. The record stride and value offset follow from the flipped byte positions.
3. If the flipped bytes do not sit at `+0x16` or the run spacing is not `0x18`, take the new stride from the spacing of the vtable run and the new value offset from the diff; re-derive the other types the same way.
4. Update the vtable range if the guest layout changed (small pointers, or `0x70xxxxxxxx` for Rekarina), and keep memory snapshots out of version control.

Full walkthrough, including testing with a known save: the [re-derive guide](https://github.com/LucieTheFool/boomerang-tracker/blob/main/docs/rederive-layout.md).

## Open questions (need the running game)

- Which copy the game reads for store-owned Ints and Bools: test writing only the first, then only the second, and see which the game shows. (needs the game and a deliberately non-both write)
- Does the Fritchii Life/MaxLife engine vtable match across runs, and do Longshot, NX2navi and ReLink share Hookshot's vtable value? Only Hookshot (across a restart) and Rekarina were checked.
- Where do the Float, UInt and Vector3 stores live, and do they use the same copy pattern?
- Do game versions other than 1.1.1 use the same strides?
- The store and the save keep a copy of the clock in `0xEF10B80F` that did not move during a minute of live play. The running clock is in the WorldMgr ([runtime-state-locations.md](runtime-state-locations.md)).

**Versions read:** Atlas is [antonioalvromero/Ocarina-Atlas](https://github.com/antonioalvromero/Ocarina-Atlas/blob/4ae9f3c985741be118a130aef1be7a85804070cd/src/lib/lichii/memory-reader.ts) at `4ae9f3c9`.
