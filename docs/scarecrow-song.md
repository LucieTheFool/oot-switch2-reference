# Scarecrow's Song: what makes it playable

Game build 1.1.1 (main build id `E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348`). Machine-readable: [../data/scarecrow-song.json](../data/scarecrow-song.json). Key rows: [keys/scarecrow.md](keys/scarecrow.md).

Sources: 19 of the maintainer's own save files (14 with the song: 6 live slots, 2 copies, 6 full-completion slots; 5 without) parsed with `tools/save_diff.py`, plus a static Ghidra pass. Nothing here was tested in game, so the recipe is **likely** at best.

## Keys

| Key | Hash | Type | No song | With song | Confidence |
|---|---|---|---|---|---|
| `IsGet.Item_Melody_ScarecrowSong` | `0x5E86FB4D` | Bool | false | true | confirmed (songbook visibility) |
| `AskBonooru_listentothesong` | `0xFDF0F4B8` | Bool | false | true | confirmed (Bonooru step only) |
| Scarecrow's Song notes | `0xCC535536` | UIntArray, always 8 slots | `[0,0,0,0,0,0,0,0]` | 8 note ids | likely |
| Scarecrow's Song timing data | `0x3339DF55` | Binary, declared 376 bytes | 0 bytes (empty) | 376 bytes | likely |

All four change together in every save. The song is learned either with all four set, or with none.

## Note array

- Fixed length 8 (the key's array size); 0 means empty. The cap is 8 notes. Whether fewer are accepted is unknown.
- Ids seen, each tied to one bit in the blob's tag (below):

| Button | Id | Blob mask bit | Confidence |
|---|---|---|---|
| L | 4 | `0x02` | likely |
| R | 7 | `0x04` | likely |
| A | 11 | `0x08` | likely |
| Y | 13 | `0x10` | likely |
| X | 16 | `0x20` | guess (id from the key page; no save has X) |

- Songs seen: live saves `[7,4,7,4,7,4,7,4]` (R, L); full-completion saves `[11,13,11,13,11,13,11,13]` (A, Y).

## Timing blob (376 bytes)

Records of 8 bytes, little endian, up to 47, then zero padding. A record is all-zero at the end. — likely

| Offset | Size | Field | Meaning | Confidence |
|---|---|---|---|---|
| 0 | 4 | tag | Low byte: bit 0 always set, bits 1-4 are the held-button mask above. Byte 3: `02` = button held, `01` = rest. Bytes 1-2: `80 80`. | likely |
| 4 | 4 | duration | Length of the segment; unit unknown (frames are the likely guess). | guess |

Live song, 15 records (8 notes, 7 rests between them), tag then duration:

| # | Tag | Value |
|---|---|---|
| 1-15 | `02808005` `01808001` `02808003` `01808001` `02808005` `01808001` `02808003` `01808001` `02808005` `01808001` `02808003` `01808001` `02808005` `01808001` `02808003` | 30, 6, 22, 10, 32, 2, 20, 140, 26, 4, 20, 22, 24, 2, 16 |

The full-completion song has 12 records (`02808009`/`02808011`/`02808019` plus rests), so the blob is a timeline of held buttons, not a strict note-rest-note list. One record there has byte 3 = 0 (`00808011`), unexplained. Full values: [../data/scarecrow-song.json](../data/scarecrow-song.json).

## How the game validates the song

**Not determined.** What the saves show:

- No save has the song with only some of the four values.
- Only two distinct songs exist across the 14 saves. Any other combination is untested.
- The array ids match the blob's button masks in both songs, so the two records agree with each other.

What the Ghidra pass found (negative):

- No code builds the hashes `0xCC535536`, `0x3339DF55` or `0xFDF0F4B8` as constants. `0x5E86FB4D` appears once in read-only data (a table entry).
- The two unnamed keys match no `Struct.Member` candidate among about 6.6 million tried (module strings, key-name tokens, known struct and member names).
- The event-flow names (`OneShotSetPierrePerformanceGameData`, `QueryCheckForRecordingPierre`, `OneShotPlayScarecrowSongForEnding`) have no direct code references, so the Bonooru flow and recording could not be followed from the code. The Bonooru flow text lives in game data, not in the executable.
- Pointers for later work: `OcarinaCreationMgr`, `OcarinaMgr`, `OcarinaKeyAssign`, `game::npc::PierreCallOcarinaParam`, `ScarecrowType`. The map serialiser's `scarecrow` and `ocarina_score` fields are map records, not the song.

## Related progress keys seen set in every save with the song

| Key | Hash | Note |
|---|---|---|
| `Step_SubEvent_GetScarecrow` | `0x9472302B` | Enum: `0x17BFAA46` without the song, `0x4C0A63F4` with it |
| `HavePlayedGetEvent.Item_Melody_ScarecrowSong` | `0x23E7E426` | Bool true |
| `HaveTalked.Npc_Bonooru` | `0xE184AE19` | Bool true |
| `Bonooru_ThatsIt`, `Bonooru_Talked_Adult`, `Bonooru_Talked_Child` | `0x4E2C4DF8`, `0xD84AB9A9`, `0xE3507CB7` | Bool true |
| `HavePlayedEvent.Npc_Bonooru_BlewOcarinaByPlayer` | `0xEDAF48AC` | Bool true |
| `Askpierre_listentothesong` | `0x8C1DA521` | true only in full-completion saves |

## Save-edit recipe (likely, untested)

1. `IsGet.Item_Melody_ScarecrowSong` = true. Confirmed to show the song in the songbook.
2. `AskBonooru_listentothesong` = true.
3. `0xCC535536` = `[7,4,7,4,7,4,7,4]`.
4. `0x3339DF55` = the 15 live-song records above (8 bytes each: tag, then duration), then zeros to 376 bytes. The key is zero-length in a save without the song, so the container must be rewritten with the data area re-laid out (see [save-format.md](save-format.md)); `tools/save_diff.py` only reads.
5. Optional, to match a normal save: `Step_SubEvent_GetScarecrow` = `0x4C0A63F4`, `HavePlayedGetEvent.Item_Melody_ScarecrowSong` = true.

Why step 4 matters: the maintainer's earlier flag-and-notes-only attempt (no blob) froze the game on a child playback test, so the blob is the likely missing piece. That is a hypothesis; the cause is unproven. Test on a copy of a save, child and adult.

A different song: choose ids from the table, write one record per held-button segment, keep array and blob in agreement. Untested.

## Open questions

- Are fewer than 8 notes accepted? What is the duration unit, and does playback use it?
- What is the record with byte 3 = 0?
- Which code reads the song: the Bonooru flow, ocarina input code or the field scarecrow actors?
