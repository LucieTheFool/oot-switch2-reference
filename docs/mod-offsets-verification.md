# Mod-published 1.1.1 offsets checked against our module

Machine-readable copy: [data/mod-offsets-verification.json](../data/mod-offsets-verification.json) (schema: [schemas/mod-offsets-verification.schema.json](../schemas/mod-offsets-verification.schema.json)).

Build 1.1.1 (main build id `E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348`). Offsets are offsets into `main` (our analysed module address minus `0x7100000000`). IPS offsets are NSO offsets + `0x100`. Method: static reading of our own module only (references, callers, function shapes); nothing was run on a game. **confirmed** = two independent sources and our code agree; **likely** = static reading or a single source; **guess** = unverified.

Sources: the Cheat GUI config (GameBanana mod 747391) and the Wayfarer-derived notes and headers inside mod 743877. Related docs: [gamedata-functions.md](gamedata-functions.md), [runtime-state-locations.md](runtime-state-locations.md), [grant-and-warp-paths.md](grant-and-warp-paths.md), [gamebanana-mods-survey.md](gamebanana-mods-survey.md), [key-name-leads-mods.md](key-name-leads-mods.md).

## Result in short

- The GameData store chain is confirmed: slot `0x4C7E180` -> variable `0x4E842A8` -> manager. The config's 'second save object' `0x4E842A8` is the same manager reached with one dereference fewer.
- All three typed tables in the config (bool stride 24, int stride 40, second table stride 56) are real fields of that manager and are read by the getters at `0x20D9C0`/`0x20FD90`, `0x17B3B0` and `0x17BF90`.
- Wayfarer's 'magic' getters `0xA676A0`/`0xA67C30` are the rupee capacity and current-rupee getters, as the notes themselves concede.
- `0x4B63438` is a real constructed vtable (likely the health record); `0x4E371D0` and `0x4C7DF00` are real singleton pointers but their player/physics roles stay unverified.
- Atlas's GameDataMgr offset does not point at the GameDataMgr in 1.1.1 (see the end).

## Offsets from the Cheat GUI and Wayfarer notes

| Item | Offset | Our module | Confidence |
|---|---|---|---|
| GameDataMgr holder slot | `0x4C7E180` | Pointer-typed data slot whose stored value is the address 0x4E842A8 (the GameDataMgr pointer variable); about 1,228 references. It is a GOT-style slot, not the manager. Dereferencing twice (slot, then variable) gives the manager object. (claimed by 747391; 743877 (OFF_GD_HOLDER)) | confirmed |
| Second save object / top-level save_data object | `0x4E842A8` | 8-byte pointer variable (2,243 references) that holds the GameDataMgr. Written only by the singleton factory at 0x11FCF90 (allocates 0xD38 bytes, stores the secondary base at +0xD18 with vtable 0x4C1F100 into 0x4E842A0) and cleared by the destructor 0x37420A0. It is the SAME manager the 0x4C7E180 chain reaches, not a second object; the survey's 'second save object' wording is a naming artefact of the config having two ways in. (claimed by 747391 (save_data.object, chain [0x0])) | confirmed |
| GameData bool record table (array +0x18, table +0x20, capacity +0x2C, count +0x10, stride 24, value +0x16) | `mgr+0x10..0x2C` | Read by the bool getters 0x20D9C0 and 0x20FD90: count at +0x10, record array at +0x18 (24-byte records, bool byte at +0x16), open-addressing hash table at +0x20 of {u32 hash, u32 index} pairs with capacity at +0x2C; probe starts at hash mod capacity, stops on an empty slot or after one lap, out-of-range index falls back to 0. Bool container sits at mgr+0x08 (its element vtable constructor at 0x11A3AB0 builds 24-byte elements). (claimed by 747391 (save_data with count 0x10)) | confirmed |
| GameData int record table (count +0xD0, array +0xD8, table +0xE0, capacity +0xEC, stride 40, value +0x1C) | `mgr+0xD0..0xEC` | Read by GAMEDATA_GET_INT 0x17B3B0 and the pouch-side variant 0x5960B0: count +0xD0, array +0xD8 (40-byte records, value at +0x1C), hash table +0xE0, capacity +0xEC. Int container sits at mgr+0xC8; element constructor 0x11A3B40 builds 40-byte elements. Atlas's Bool-to-Int distance 0xC0 equals ours (0xC8 minus 0x08). (claimed by 747391 (top-level save_data)) | confirmed |
| GameData second typed table (count +0x250, array +0x258, table +0x260, capacity +0x26C, stride 56, value +0x1C) | `mgr+0x250..0x26C` | Read by GAMEDATA_GET_ENUM 0x17BF90 (Kabosune's GameDataGetEnum): count +0x250, array +0x258 with 0x38-byte records (u32 value at +0x1C), hash table +0x260, capacity +0x26C. So the 'second table' is the enum/typed container of the same manager. (claimed by 747391 (5 cheats use it)) | confirmed |
| Player health record vtable | `0x4B63438` | Data array of code pointers (first entry 0x2E48330) with exactly two references, both inside one large function at 0x2E43210 (5,096 bytes) that stores the pointer. Neighbouring earlier vtables hold methods at 0x2F8E7A0-0x2F8E810, the same code cluster as the damage hook function 0x2F8E760 and the magic-meter refill caller 0x2E80F80. docs/live-memory.md independently reports this vtable found live in two ports as a Life/MaxLife pair. Not a pack symbol (our gamedata-functions note 'no overlap' is superseded: it exists in code as a constructed vtable). (claimed by 747391 (signature '8055ab31 {main+0x4b63438}')) | likely |
| Player global pointer (Link actor at +0x480) | `0x4E371D0` | 8-byte pointer variable with 4 references: set to an object address at the end of the constructor 0x3076BF0 (object at least 0x1AA8 bytes; vtables stored at +0x1250 and +0x1A78), zeroed at its start, and cleared in 0xD0F8D0; also read (as non-null guard) by 0xE97240, which then zeroes a u32 at object+0x1A98. It is a singleton pointer to a player-related manager object; the chain step +0x480 to the Link actor and the deeper steps were not verified statically. (claimed by 747391 (moon-jump resolver, chain 0x480,0x270,0x50,0x20,0x190,0x78,0x8)) | likely |
| Physics world pointer chain base | `0x4C7DF00` | GOT-style slot whose stored value is 0x4E87FF0 (about 1,264 references to the slot). The variable at 0x4E87FF0 holds a 0x170-byte singleton built by 0xF91B50 (secondary base at +0x150 with vtable 0x4C2FEA0), destroyed by 0x3848A00. The singleton exists; that it is a physics world, and the pose-page and rigid-body layout behind +0xC0, were not verified. (claimed by 747391 (moon-jump resolver, chain 0x0,0xC0,0xC8,0xE0,0x48,0 / 0x0,0xC0,0xC8,0xE0,0x30,0x10,0)) | guess |
| GameData bool getter | `0x20D9C0` | Signature (mgr, u8* out, u32 hash): returns 0 for hash 0; looks in the 24-byte-record table at +0x20, else the second table at +0x80/+0x8C (64-byte entries whose bool is read through a virtual call and value pointer +0x28); stores one byte and returns 1, else 0. A sibling 0x20FD90 (520 bytes, 34 callers, Wayfarer FN_BOOLGET) first tries an overlay ring at +0x30..+0x40 and a virtual hook at +0x08, then the same tables; Wayfarer uses 0x20FD90 for the loading flag and 0x20D9C0 for the age flag. Neither is a Kabosune symbol (the pack's bool getter with a key handle is 0x179F70). (claimed by 743877 (FN_BOOL2: (gd, u8 *out, hash) -> found)) | confirmed |
| Pouch count by name | `0x5963E0` | Kabosune label PouchGetContentNum at the same address; shape (pouch manager, name pointer, ...) matches the call convention. (claimed by 743877 (FN_POUCH_COUNT: (pm, &name, 0, 0) -> count, negative if unknown)) | confirmed |
| Pouch capacity of current pouch | `0x595CF0` | Unlabelled function immediately before the count function; called from the same pouch code. Role taken from the note; our decompile was not read. (claimed by 743877 (FN_POUCH_MAX)) | likely |
| Pouch add | `0x110D570` | Kabosune label PouchAddContent at the same address; very large function with 13 callers, consistent with a central add path. (claimed by 743877 (FN_POUCH_ADD: (pm,&name,0,delta,...))) | confirmed |
| Rupee wallet maximum and current getters (notes call them FN_MAGIC_MAX / FN_MAGIC_CUR) | `0xA676A0 / 0xA67C30` | 0xA67C30 reads the PlayerStatus key held at pouch manager +0x3BC0 with member hash 0xC995BBB8 (CurrentRupee in our key leads); 0xA676A0 looks up struct PouchContentMaxNum (0xF80F8077) with member 0x3B58CA14 through the pouch-side int reader 0x5960B0, i.e. the wallet capacity. The 'magic' names in the header are misnomers. (claimed by 743877 (FN_MAGIC_MAX 0xA676A0, FN_MAGIC_CUR 0xA67C30)) | confirmed |
| Rupee setter | `0x9B39E0` | Kabosune GameDataSetInt; takes (mgr, value, key handle, member hash). Per docs/grant-and-warp-paths.md it appends a 12-byte {value, key index, op} entry to a ring at mgr+0xF8 rather than writing the table directly. Rupees = this setter with key at pouch manager +0x3BC0 and member 0xC995BBB8. (claimed by 743877 (setter with ctx pouch manager +0x3BC0, hash 0xC995BBB8)) | confirmed |
| Magic meter path (no single setter) | `0x944E50 / 0x2E80F80 / 0x4B4DFC0` | 0x944E50(actor) returns [[actor+0x270]+0x358] (the component, 0 if +0x270 is null). 0x2E80F80(component) reads a value from the game data (via 0x163D20 using the field at component+0x1BB4), passes it to 0x2F8E730 on the sub-record at component+0x1B78 and sets bit 0x2000 at component+0x1C34. 0x4B4DFC0 is referenced only by constructor 0x11A69B0. The hash pair 0x39E8A20D/0xCBCA2F4D are PlayerStatus.MPMax/MP (confirmed-by-reproduction in our key leads). (claimed by 743877 (FN_MAGIC_COMP, FN_MAGIC_FILL, MAGIC_COMP_VT; hashes 0x39E8A20D max, 0xCBCA2F4D current)) | likely |
| Event-request path | `0xBCC100 / 0xD79F10 / 0xD7A820 / 0x2BC440 / 0x20B6F0` | 0xD7A820 = EVENT_REQUEST (Kabosune), refuses when EventMgr flag bit 11 at +0xB8 is set; 0xD79F10 = EVENT_REQUEST_INIT (zero-initialises a request buffer with 0x80-byte inline string slots). 0xBCC100(mgr, flag): reads the object at mgr+0x68; with flag bit 0 clear it returns 1 whenever that pointer is non-null, with the bit set it also checks the current slot; 51 callers. 0x2BC440(link, actor, id) stores actor+0x1B0 into link+8 and the actor id at link+0x10 (a weak actor reference); 0x20B6F0 is the release of such a link. Starter-actor link offset +0x1950 inside the request buffer is taken from the notes. (claimed by 743877 (FN_EVENT, FN_MAKE_ARG, FN_REQUEST, FN_SET_LINK, FN_REL_LINK)) | confirmed |
| Age check bool (Sequence_IsChildhood) | `hash 0xCEA220D3 via 0x20D9C0` | Same getter as above; hash is our Sequence_IsChildhood. The function FN_AGE 0x4B6DB0 reads a flag in Link's component (+0x1C5D bit 8) and otherwise looks up PlayerGameParam. (claimed by 743877) | likely |
| PouchMgr pointer variable (OFF_PM) | `0x4E78E28` | Kabosune label POUCHMGR_PTR at the same address. (claimed by 743877) | confirmed |

Evidence per row (docs relation): 
- `gdm-slot` (agrees): Both mods use it as a double-dereference chain; our module slot contents = 0x4E842A8; matches docs/grant-and-warp-paths.md and gamedata-functions.md.
- `gdm-var` (agrees): Kabosune symbol pack, cheat config and our code agree. Matches our GameDataMgrPtr entry.
- `gdm-bool-table` (agrees): Cheat config, Wayfarer getter use and our decompile of 0x20D9C0/0x20FD90 agree field for field.
- `gdm-int-table` (agrees): Cheat config, Kabosune GameDataGetInt at 0x17B3B0 and our decompile agree.
- `gdm-enum-table` (agrees): Cheat config, Kabosune function list and our decompile agree.
- `health-vtable` (agrees): Existence as a constructed vtable is confirmed by our code and live-memory.md; the 'player health record' role and the 16-byte hp/max layout rest on live watchpoints from the cheat config and the live-memory doc, not on our static reading.
- `player-global` (unrelated (no earlier doc)): Single source for the chain; our code confirms only the singleton variable and its lifetime. Survey called it 'guess'.
- `physics-base` (unrelated (no earlier doc)): Slot and singleton factory are real in our module; role unverified.
- `bool-getter-20d9c0` (agrees): Notes, cheat-config layout and our decompile agree; both getters read the same record layout.
- `pouch-count` (agrees): Kabosune pack, Wayfarer notes and our module agree on address and role (decompile not read in full).
- `pouch-max` (extends): Single source; not in the Kabosune list.
- `pouch-add` (agrees): Kabosune pack, Wayfarer notes and our module agree on address.
- `rupee-getters` (agrees): Matches docs/key-name-leads-mods.md (labels swapped) and docs/grant-and-warp-paths.md.
- `rupee-setter` (agrees): Notes, Kabosune pack and our grant-path doc agree.
- `magic-path` (agrees): Static reading only; chain agrees with the notes, but the effect on the HUD meter was not verified.
- `event-path` (agrees): Labels from Kabosune plus matching call shapes; 0xBCC100 semantics 'event is playing' is the notes' wording, not proven by us.
- `age-bool` (agrees): Hash matches docs/enums.md; 0x4B6DB0 not decompiled to the end.
- `pm-var` (agrees): Kabosune pack, notes and our module agree.

## Field layouts the notes use

| Structure | Layout (1.1.1) | Confidence |
|---|---|---|
| GameDataMgr bool table | count `+0x10`, records `+0x18` (24 bytes, bool at `+0x16`), hash table `+0x20` ({u32 hash, u32 index}), capacity `+0x2C` | confirmed |
| GameDataMgr int table | count `+0xD0`, records `+0xD8` (40 bytes, i32 at `+0x1C`), hash table `+0xE0`, capacity `+0xEC` | confirmed |
| GameDataMgr second typed table | count `+0x250`, records `+0x258` (56 bytes, u32 at `+0x1C`), hash table `+0x260`, capacity `+0x26C` | confirmed |
| GameDataMgr second bool-style table | count `+0x70`, entries `+0x78` (64 bytes, value read through a virtual call and pointer at `+0x28`), hash table `+0x80`, capacity `+0x8C` | likely |
| Pouch manager player key | PlayerStatus key handle at `+0x3BC0` (rupee current hash `0xC995BBB8`; magic `0x39E8A20D`/`0xCBCA2F4D`) | confirmed |
| Link actor (notes) | owner+0x18 vtable `0x4B25E18`, `+0x270` -> `+0x320` back pointer (vtable `0x4B4C460` at -0x1D50), life word `[owner+0x1C10]+8`, max `[owner+0x1C18]+8` (quarter hearts); static check: `0x49DCF8` loads `[x19+0x1C10]` then its `+8` | likely |
| Magic component (notes) | `0x944E50(actor)` = `[[actor+0x270]+0x358]`; shown value `+0x1BBC`, busy counter `+0x1B90`, sub-record `+0x1B78`, flag word `+0x1C34` bit `0x2000` after refill | likely |
| Health record (config) | `{u32 hp}{hash 8055ab31}{vtable 0x4B63438}{u32 max}{hash a11de0fb}`; hp at +0, max at +16, quarter hearts | likely (live-watchpoint source) |

## The 17 hook sites

The IPS in mod 743877 patches 17 sites in `main`; each becomes a branch to a code-cave trampoline that calls a function pointer from a bridge table (8-byte slots) when non-null, otherwise runs the original instruction. Our module offset is the IPS offset minus `0x100`. Purposes are plain readings of the instructions and callees at each site plus the notes' slot labels; none is confirmed by running the mod.

| # | IPS | main | What is at the site in our module | What it is (notes / our reading) | Confidence |
|---|---|---|---|---|---|
| 1 | `0x49D9C0` | `0x49D8C0` | Entry of FUN 0x49D8C0 (5,556 bytes, no direct callers); original instruction pacibsp | Per-frame Player actor update per notes (slot 0x848); Link found by owner+0x18 vtable 0x4B25E18 and name Player | likely |
| 2 | `0x49DDF8` | `0x49DCF8` | cas w11,w12,[x13] inside the same function; followed by a load of [x19+0x1C10] and its +8 field | Life compare-and-swap; the notes' life word = [owner+0x1C10]+8 matches the instructions that follow (slot 0x870) | likely |
| 3 | `0x934A90` | `0x934990` | bl 0x9352F0 inside FUN 0x934390 (3,320 bytes); the callee has 81 callers | Movement speed hook per notes (slot 0x858); the call is followed by a chain of loads from [x20+0x18]+0x270 | likely |
| 4 | `0x27CD040` | `0x27CCF40` | bl 0x320B1E0 inside FUN 0x27CCB90 (1,744 bytes) | Movement-speed hook per notes (slot 0x868); the callee copies a parameter block into an object at +0x2048..+0x2128 | likely |
| 5 | `0x27D08E4` | `0x27D07E4` | bl 0x320B1E0 inside FUN 0x27D0310 (1,612 bytes) | Second call site of the same callee as above (slot 0x868) | likely |
| 6 | `0x280FC44` | `0x280FB44` | bl 0x3019C50 inside FUN 0x280FA80 (416 bytes); callee 1,188 bytes with 3 callers | Movement-speed hook per notes (slot 0x860) | likely |
| 7 | `0x2F8E860` | `0x2F8E760` | Entry of FUN 0x2F8E760 (52 bytes, 2 callers); original ldp w9,w8,[x1] | If bits 0 and 1 of [obj+0x10] are clear: sets bit (param2[1] and 0x1F) in [obj+0x14] and subtracts param2[0] from [obj+0x18]. A decrement-with-flag on a meter-like record, called from 0x279AA80 and 0x2E80FF0 (next to the magic refill). Notes call it the damage hook (slot 0x850) | likely |
| 8 | `0x32BBDE0` | `0x32BBCE0` | Entry of FUN 0x32BBCE0 (128 bytes); referenced from a data table at 0x4BA4B10 | Reads GameData bool 0x7C138E1F into [obj+0x20], calls a helper on a global, then sets the top two bits of [obj+0x18] to 01. Notes: scene reset (slot 0x840) | likely |
| 9 | `0x32C1EB0` | `0x32C1DB0` | Function entry bytes (pacibsp) that Ghidra did not create a function for; no references; reads the global slot 0x4C7E178 | Same shape as the two neighbours; notes: scene reset (slot 0x838) | likely |
| 10 | `0x32D8600` | `0x32D8500` | Entry of FUN 0x32D8500 (72 bytes); referenced from a data table at 0x4BB4540 | Calls a helper via slot 0x4C7E178 and sets the top two bits of [obj+0x18] to 10. Notes: scene reset (slot 0x830) | likely |
| 11 | `0x34695F8` | `0x34694F8` | bl 0x3C427F0 inside FUN 0x34693D0 (1,780 bytes) | Controller reader: call to an nn::hid pad-state function (slot 0x800); the notes' wf_npad_fn list matches 0x3C427F0, 0x3C42810, 0x3C42820, 0x3C42800, 0x3C42830 | likely |
| 12 | `0x3469624` | `0x3469524` | bl 0x3C42810 inside the same function | Controller reader (slot 0x808) | likely |
| 13 | `0x3469650` | `0x3469550` | bl 0x3C42820 inside the same function | Controller reader (slot 0x810) | likely |
| 14 | `0x346976C` | `0x346966C` | bl 0x3C42800 inside the same function | Controller reader (slot 0x818) | likely |
| 15 | `0x3469798` | `0x3469698` | bl 0x3C42830 inside the same function | Controller reader (slot 0x820) | likely |
| 16 | `0x346C0F0` | `0x346BFF0` | bl 0x129E290 inside FUN 0x346BE50 (1,776 bytes) | Graphics init: call of 0x129E290 (the NVN loader per the notes' NVN_LOADER) just before NVN function-table use via slot 0x4C8D000+0xBE8 (slot 0x828) | likely |
| 17 | `0x346C1D4` | `0x346C0D4` | bl 0x129E290 inside the same function | Second call of the same loader on another path (slot 0x828) | likely |

All 17 sites land on a valid instruction boundary: 5 are function entries, 11 are `bl` instructions, 1 is the life CAS the notes name, and the five controller sites call exactly the five pad-state functions listed in the notes. One site (`0x32C1DB0`) is a valid function start that our analysis has not turned into a function.

## Atlas versus Kabosune GameDataMgr offset

- **atlasPair**: pointer at main+0x4E90CE8, object vtable main+0x4C58270; Bool/Int at GDM+0x170/+0x230
- **ours111**: Both offsets are a consistent pair in 1.1.1, but for a different singleton: pointer variable 0x4E90CE8 holds the secondary base (+0xAC8) of a 0xAE8-byte object built by 0xEA4660 and destroyed by 0x3AA9860/0x3AA9900; its vtable is 0x4C58270. That object's constructor (0xEA46E0) sets floats, matrices, two mutexes and a system tick; it holds no hash tables. The GameDataMgr is 0x4E842A8 (vtable 0x4C1F100, bool container at +0x08, int container at +0xC8).
- **recordVtables**: Atlas's record vtables +0x4C20658 (Bool), +0x4C20718 (Int), +0x4C20E98 (token) are each referenced by exactly one element-array constructor in our module (0x11A3AB0 24-byte elements, 0x11A3B40 40-byte, 0xE00F50 48-byte elements), so they match 1.1.1 element classes.
- **verdict**: Atlas's record layouts and record vtable offsets agree with 1.1.1; its GDM pointer offset does not point to the GameDataMgr in 1.1.1 (Kabosune's 0x4E842A8 does, backed by the cheat config and our decompiles). Atlas's Bool+0x170 / Int+0x230 would put the containers at GDM+0x170, which does not fit the 0xAE8-byte object either, so the Atlas GDM offset is probably for another build or mislabelled. Not resolved further.

Result: **likely** that Atlas's GDM pointer offset is not the GameDataMgr in 1.1.1. Kabosune's `0x4E842A8` is confirmed as the GameDataMgr variable (factory `0x11FCF90`, tables at the offsets above). What the Atlas pair `0x4E90CE8`/`0x4C58270` would be on a live process is not determined.

## Not determined

- Whether `0x4E371D0` is the player manager the moon-jump chain expects, and the deeper chain steps (`+0x480 ... +0x8`).
- Whether `0x4C7DF00` leads to a physics world; the pose-page and rigid-body counts.
- The exact meaning of `0xBCC100` beyond its code shape, and `0x595CF0`'s decompile.
- The Atlas GameDataMgr offset's real target.
- Slot assignments of the three movement sites beyond the notes' wording.

**Versions read:** the Kabosune labels are from [Kabosune/oot-remake-modding](https://github.com/Kabosune/oot-remake-modding/blob/df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498/symbols/e0f3ccfa.toml) at `df9c4268`.
