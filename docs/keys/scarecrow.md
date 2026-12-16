# Scarecrow's Song

Part of the OoT Switch 2 GameData reference. [Key index](index.md) · [JSON](../../data/keys/scarecrow.json) · [repo README](../../README.md)

| Name or label | Hash | Type | Meaning | Confidence |
|---|---|---|---|---|
| `IsGet.Item_Melody_ScarecrowSong` | `0x5E86FB4D` | Bool | Scarecrow's Song songbook flag | confirmed |
| `AskBonooru_listentothesong` | `0xFDF0F4B8` | Bool | Bonooru conversation step, not the songbook flag | confirmed |
| *Scarecrow's Song notes* | `0xCC535536` | `UIntArray[8]` | Eight button values: A=11, Y=13, X=16, L=4, R=7 | likely |
| *Scarecrow's Song timing data* | `0x3339DF55` | Binary (376 bytes) | Likely note timing; byte layout is unknown | likely |

On 2026-11-17, the maintainer observed the song appear in the songbook immediately when `IsGet.Item_Melody_ScarecrowSong` was set. Other learned songs in the same save followed the `IsGet.Item_Melody_<song>` pattern. `AskBonooru_listentothesong` changed from `false` to `true` after the Bonooru interaction. With only that flag and the notes present, the song did not appear in the songbook.

In a before-and-after save comparison, the note array filled and the binary record appeared after learning the song in normal gameplay. That links both records to the song but does not establish what playback needs. One attempt to play it as a child froze the game; the cause is unknown, and adult playback was not tested.

Both named flags match their listed hashes under MurmurHash3 x86_32 (seed 0). The note array and binary record have no verified names.
