# Live-memory cross-check: Ocarina Atlas backends

Machine-readable: [data/live-memory-emulators.json](../data/live-memory-emulators.json). This is a source audit of [antonioalvromero/Ocarina-Atlas](https://github.com/antonioalvromero/Ocarina-Atlas) v3.0.0 at `4ae9f3c985741be118a130aef1be7a85804070cd`. Atlas identifies title `0400486024DEC000`; its offsets below are not a claim about every revision. Its telemetry code is AGPL-3.0 (package metadata: `AGPL-3.0-or-later`). This page records facts and describes techniques without copying code.[11][12][13]

Every Atlas-derived observation is **likely** at most: we inspected the published implementation, not a running game. The [main live-memory reference](live-memory.md) remains the record of the maintainer's observed builds. Process names below are matching keys (Windows bridge omits `.exe`); a match alone does not prove that a process contains the loaded game.

## Which process supplies memory?

Atlas has one TypeScript reader. It first asks a Lichii-compatible TCP JSON-RPC endpoint for `status`, then uses `read_memory` and `search_memory`. The default target is `127.0.0.1:6545`. For ports without a built-in endpoint, its launcher can supply the same API through a read-only process bridge. The Windows launcher starts the bridge only for a local target when the port is free; the Windows bridge checks for mapped readable code before accepting a process.[1][2][6]

| Backend | Process matching names in Atlas | How the reader reaches memory | Comparison with our reference |
| --- | --- | --- | --- |
| Lichii | `lichii` | Native debug RPC; guest virtual addresses; host translation not shown. | No separately verified Lichii build here. [1][5] — likely |
| Fritchii | `fritchii` in desktop detection | Native debug RPC; guest virtual addresses; host translation not shown. | Our v5.8.4 ran as `lichii.exe`; our tool sweeps mapped *host* regions. Different detection/transport, not a contradictory guest layout. [1][5][12] — likely |
| CheezyEmu | `cheezyemu` | Native debug RPC; guest virtual addresses; host translation not shown. | No local comparison. [1][5][12] — likely |
| Eden | `eden` | Native debug RPC; guest virtual addresses; host translation not shown. | Accepted RPC status label and desktop profile, not a local compatibility claim. [1][5][9] — likely |
| Hookshot | `hookshot` (bridge labels it `longshot`) | Offset bridge. | Same executable stem and translation as our Hookshot v2.1.0. [2][3][4] — likely |
| Longshot | `hookshot`, `longshot-game`, `longshot` | Offset bridge; a launcher without mapped game code does not qualify. | Matches our Longshot v1.0.0 `hookshot.exe` and translation. The other names are Atlas candidates, not verified binaries here. [2][3][4] — likely |
| Project ReLink | `relink-game`, `relink` | Offset bridge. Same GameData offsets as Longshot in the reader. | Matches our ReLink v0.7.7 `relink-game.exe` and translation. [2][3][4] — likely |
| HeyListen | `heylisten` | Offset bridge. Linux labels it `longshot`; Windows/macOS label it `heylisten`, which the telemetry server's explicit status-label list omits. | New candidate, no local comparison. The status-label omission does not prevent memory reads. [2][3][4][9] — likely |
| Triforce | `triforce` | Offset bridge, **not** identity mapping. | Matches our NX2navi v0.4.0 `Triforce.exe` build. [2][3][4] — likely |
| OOT-PC / NX2navi aliases | `ocarina`, `nx2navi` | Identity bridge, status `ootpc`. | Atlas separates these names from `triforce`; its identity route differs from our recorded NX2navi build, which ran as `Triforce.exe`. Do not select a mapping by project branding alone. [2][3][4] — likely |
| Rekarina | `rekarina` | Identity bridge. | Matches our 1.2.1 identity mapping and code base. [2][3][4] — likely |
| NX2Saria | `ocarina` (installed), `nx2saria` (developer) | Native RPC, using host VAs as guest addresses; process names are used to find the save profile. | Not the OOT-PC bridge route, despite the shared `ocarina` name. Atlas expects an already listening endpoint. No local comparison. [1][5][6] — likely |

**Offset bridge:** `host = 0x100000000000 + guest`; guest window `[0, 0x8000000000)`. The attach probe is guest `0x80000000` (host `0x100080000000`), not the exact NSO base. An empty heap-style search can retry `[0x1000000000, 0x2000000000)` in guest space; that is a search window, not the size of real committed memory. **Identity bridge:** `host = guest`; address window `[0x100000000, 0x8000000000)`, with the attach probe starting at `0x7000000000`. Windows uses `VirtualQueryEx`/`ReadProcessMemory`, Linux reads mapped regions with `process_vm_readv`, and macOS uses Mach task/VM reads. Unix bridges use the low end of the identity window for unbounded heap queries; Windows starts heap queries at `0x2000000000` and can retry the Longshot window even in identity mode. These are bridge policies, not per-game heap limits.[2][3][4]

**RPC address checks:** the reader's usual minimum accepted heap pointer is `0x1000000000` (pointer must be greater). `nx2saria`, `ootpc` and `rekarina` switch that minimum to `0x100000000`. Source notes place ordinary Lichii/Fritchii/Eden heaps at `0x2000000000` or above and report two NX2Saria heap starts (`0x1030000000` with the tracker API and near `0x130000000` in other builds). These are source notes, not measured addresses; Atlas provides no host offset for the native emulator RPCs.[1]

## Finding the GameData tables

1. **Find `main` in the backend's address space.** Atlas searches for a MOD0 header signature (`4d4f44305467030124fb0f016c342501`) or a module-name/MOD0 anchor (`4f776c2e6e7373004d4f4430`, match + `0x8`). It tries `[0x08000000, 0x200000000)` first, then asks the backend for all regions. Subtract `0x03C4705C` from the candidate MOD0 address and require the resulting header to begin with LE `u32` values `1`, `0x03C4705C`. The main base, not the host window or the attach probe, is what Atlas adds to its vtable offsets.[1]
2. **Find GameDataMgr (GDM).** Read the `u64` pointer at `main + 0x04E90CE8`; require a plausible heap pointer and object vtable `main + 0x04C58270`. Atlas uses the same offsets for all backends, not a separate offset set for Longshot, ReLink or HeyListen.[1][7]
3. **Resolve typed records.** Bool is at `GDM + 0x170`, Int/StockNum at `GDM + 0x230`. The LE container header holds `u32 count` at `+0x08`, `u64 entriesPtr` at `+0x10`, `u64 hashTablePtr` at `+0x18` and `u32 capacity` at `+0x24`. Atlas bounds count and capacity, scans `capacity` slots of `{u32 keyHash, u32 index}`, rejects indices `>= count`, and resolves `entriesPtr + index × stride`. Unlike our backward sweep and save-value scoring, Atlas follows the header and validates the individual records instead.[1][7][8]

| Record | Vtable relative to `main` | Layout Atlas reads | Confidence |
| --- | --- | --- | --- |
| Bool | `+0x04C20658` | stride `0x18`; `u8` at `+0x16`, nonzero is true | likely [8] |
| Int / StockNum | `+0x04C20718` | stride `0x28`; `i32` at `+0x1C` for general Int reads. The token-specific reader additionally checks `u32` tag `0x20` at `+0x08` and accepts a count of 0–100. | likely [8] |
| Token fallback object | `+0x04C20E98` | heap signature is the LE vtable followed by LE `u32` tag `8`; count `u32` at `+0x20`, limited to 0–100 | likely [7][8] |

The Bool and Int strides/primary value offsets match ours, as does the `{hash, index}` shape. Adding Atlas's Bool offset to Rekarina's `0x7000000000` gives our observed `0x7004C20658`. Atlas does not test the secondary value copies, the other typed containers or the Life/MaxLife engine-object pair documented here.[1][7][8]

### Master flags and SaveBuf

- **Master flags:** `GDM + 0xDC0` supplies a `u64 count` (accepted range 100–65,536) and `u64 tablePtr`. If that fails, Atlas searches for LE `e83898f7566e0000` in `[0x2160000000, 0x21C0000000)` and then queries the backend's heap region. In either case it requires the first two `u64` keys at `+0x0` and `+0x10` to be `0x00006E56F79838E8` and `0x00006E56F79838EA`. It reads `0x8000`-byte chunks and walks ascending `0x10`-byte rows (`u64 key`, `u64 flags`) until a zero/nonascending key. Reads are bounded to `0x60000` bytes with a metadata count or `0x30000` in scan mode; it rejects a parse without coverage of its known Skulltula locations. The `0x100000000` flag mask is bit 0 of the row byte at `+0x0C`, consistent with the reference's observed set byte; Atlas doesn't validate our `+0x08` class byte or permanent vs. respawning behavior. — likely [7][8]
- **Stock count:** Atlas reads `0x04735978` from GDM Int first, tries the vtable/tag object next, then looks up the same hash in RAM SaveBuf. When several heap candidates pass, it prefers one matching the master table's collected Skulltula count if available. The hash is the reference's known Gold Skulltula token stock counter. — likely [7][8]
- **Collectible and requirement Booleans:** The master table supplies the Skulltulas, boss heart containers and instance-ID heart pieces. GDM Bool supplies other heart pieces, planted beans, fairy rewards, bottle events, read notes and optional ownership/unlock requirements. GDM Int supplies `GhostShop_CouponNum` (`0xE3407CEE`): Atlas awards bottle credit at `>= 500`, a lead that the counter is in points, not proof of its unit. — likely [7][8][9]
- **RAM SaveBuf (not disk):** Atlas follows `u64` at `GDM + 0x1160`; `u32` at buffer `+0x08` is the data start. The `{u32 hash, u32 value-or-offset}` directory starts at `+0x28`; a zero hash switches to section `value + 1`. Atlas needs all 64 section-1 target Bool hashes and the section-3 coupon Int (65 required cells); it also looks for 34 optional prerequisite Bool hashes. It caches the smallest directory span covering these targets, reads it in chunks, checks each hash still matches, and rescans on mismatch. If master flags are unavailable, it uses the directory record `0xA3DB7114` to find a bounded ascending `u64` hash list in that RAM buffer. The hash also matches the progress-save kind/Bool64bitKey sentinel; Atlas's hash-list fallback does not establish the format of every disk payload. — likely [7][8][10]

## Player position, yaw, scene and age

- **Player pointer:** Try `u64` singletons at `main + 0x04E6C7A8` and `main + 0x04E6C938`; at singleton `+0x10` is a parent pointer. Validate parent vtable `main + 0x04BA27C8`; parent `+0x50` and `+0x58` give the count and pointer array containing slots 7, 23, 35 and 36. If the BSS route is unavailable, Atlas searches `[0x2140000000, 0x21C0000000)`, then the backend heap, for the pair of slot-36 vtables (`main + 0x04BA1818` and `main + 0x03EE4F8C`). It also tries a scene-resource prefix, checking a self-pointer in slot 7 before following its parent and validating slot 36 again. — likely [1][7]
- **Position/yaw:** Prefer slot 35 (vtable offsets `0x04BA0628`, `0x03EE4F8C`); use LE `f32` XYZ at `+0x28/+0x2C/+0x30` and forward X/Z at `+0x3C/+0x54`. Slot 36 is the fallback (XYZ `+0x1C/+0x20/+0x24`, forward X/Z `+0x28/+0x30`); Atlas notes it can stay at spawn. Yaw is `atan2(forwardX, -forwardZ)` in degrees wrapped to `[0,360)` (zero if horizontal direction is invalid or too small). This is an object transform, not the saved map position. — likely [1][7]
- **Scene/age:** Parse the scene resource name at slot 7 `+0x34`, or search the buffer at parent `+0x768`. Age is inferred from the normalized resource name or an adult/child suffix in slot 23 text at `+0x80`; the server can also default from the place mapping. It is not a verified dedicated age field. Our reference observes the GameData String64 `0x1D6189DA` change across a loading zone; Atlas's live scene path reads a different source. — likely [7][9]
- **If live position or scene is missing:** `caption.sav` supplies XYZ `0x8B26618E`, yaw `0xACCBDA17`, scene `0xF74E0E8E` and subscene `0x0CCCC6CD`. `progress.sav` can supply fallback XYZ from `0x960AD56A` or `0xC884818D` (first usable blob in offset order), yaw `0xA4AEE8CD` overrides the caption value, and `0x4A6BDB7D` supplies fallback scene text. Caption token count `0xDC941483` can be overridden by progress token stock; `0x72C4152B` supplies a save-only pickup hint. The server defaults to adult when a save is present and it has no better age hint. It avoids mixing disk collectible IDs with active RAM progress. — likely [9][10]

## Hash cross-check and what remains untested

| Compared with our data | Result (hash identity, not proof of behaviour) | Confidence |
| --- | --- | --- |
| [Placed-object keys](../data/keys64.json) | All 100 reference Skulltula hashes match exactly one member of each Atlas pair (200 distinct hashes; companions are `h XOR 0x2`). Atlas checks the collected bit for **either** member; the join does not tell us what the other member means. All 8 Atlas boss heart-container hashes and all 14 instance-ID heart-piece hashes are also present. | likely [8] |
| [Structured u32 key lists](../data/keys/): 64 required Bool targets | 40 present: 21/22 heart-piece flags, 10/10 bean flags, 6/6 fairy flags, 3/4 bottle flags, 0/22 read-note hashes. The bean hashes match even though the structured bean rows omit a `type`; the Kokiri match is `0xB55ACADD`. | likely [8] |
| Same key lists: 34 optional prerequisite Bool targets | 33 present; Atlas's Epona prerequisite `0x64DC5440` is not in those lists. This is a key-list comparison, not a claim that the hash is absent from the save or the rest of this repository. | likely [8] |
| 25 u32 leads outside those key lists | The JSON records the 22 read-note hashes plus Graveyard heart piece `0x8331E107`, Lake Hylia bottle `0x77DC0488` (Ruto's Letter step already in [Threads of Time](threads-of-time.md)) and Epona `0x64DC5440`. These stay leads, not new confirmed checklist bindings. | likely [8] |

Atlas calls the Bool section 1 and the Int section 3; [our save spec](save-format.md#record-table) uses zero-based type IDs 0 and 2. These are the same directory sections, not evidence of a different disk format. The reference's sorted disk Bool64bitKey list has bare `u64` keys rather than the live master table's key/flags rows.[7][8][10]

Next live checks: compare position and scene to the reference stage key through a loading transition, then watch both hashes of one Skulltula pair before pickup, after pickup and after save/reload. Verify whether the two NX2navi names expose different address models on the same release, and whether the master and SaveBuf paths survive a slot switch or update. No ports were run for this audit.

## Sources

[1] https://github.com/antonioalvromero/Ocarina-Atlas/blob/4ae9f3c985741be118a130aef1be7a85804070cd/src/lib/lichii/rpc-client.ts — src/lib/lichii/rpc-client.ts
[2] https://github.com/antonioalvromero/Ocarina-Atlas/blob/4ae9f3c985741be118a130aef1be7a85804070cd/launcher/win/LongshotRpcBridge.cs — launcher/win/LongshotRpcBridge.cs
[3] https://github.com/antonioalvromero/Ocarina-Atlas/blob/4ae9f3c985741be118a130aef1be7a85804070cd/launcher/linux/longshot_rpc_bridge.c — launcher/linux/longshot_rpc_bridge.c
[4] https://github.com/antonioalvromero/Ocarina-Atlas/blob/4ae9f3c985741be118a130aef1be7a85804070cd/launcher/macos/longshot_rpc_bridge.c — launcher/macos/longshot_rpc_bridge.c
[5] https://github.com/antonioalvromero/Ocarina-Atlas/blob/4ae9f3c985741be118a130aef1be7a85804070cd/launcher/desktop-electron/shared-core.cjs — launcher/desktop-electron/shared-core.cjs
[6] https://github.com/antonioalvromero/Ocarina-Atlas/blob/4ae9f3c985741be118a130aef1be7a85804070cd/launcher/win/MainForm.cs — launcher/win/MainForm.cs
[7] https://github.com/antonioalvromero/Ocarina-Atlas/blob/4ae9f3c985741be118a130aef1be7a85804070cd/src/lib/lichii/memory-reader.ts — src/lib/lichii/memory-reader.ts
[8] https://github.com/antonioalvromero/Ocarina-Atlas/blob/4ae9f3c985741be118a130aef1be7a85804070cd/src/lib/lichii/collectible-hashes.ts — src/lib/lichii/collectible-hashes.ts
[9] https://github.com/antonioalvromero/Ocarina-Atlas/blob/4ae9f3c985741be118a130aef1be7a85804070cd/src/lib/lichii-server.ts — src/lib/lichii-server.ts
[10] https://github.com/antonioalvromero/Ocarina-Atlas/blob/4ae9f3c985741be118a130aef1be7a85804070cd/src/lib/lichii/save-parser.ts — src/lib/lichii/save-parser.ts
[11] https://github.com/antonioalvromero/Ocarina-Atlas/blob/4ae9f3c985741be118a130aef1be7a85804070cd/LICENSE — LICENSE
[12] https://github.com/antonioalvromero/Ocarina-Atlas/blob/4ae9f3c985741be118a130aef1be7a85804070cd/README.md — README.md
[13] https://github.com/antonioalvromero/Ocarina-Atlas/blob/4ae9f3c985741be118a130aef1be7a85804070cd/package.json — package.json
