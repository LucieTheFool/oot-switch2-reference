# Save fields: names and metadata checked against the game's own list

[Machine-readable](../data/field-reconciliation.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the data files, not checked in the running game.

**The public sources agree with the game on every type, default, save file and reset value they give. Names are the only real differences, and the game's list can settle nearly all of them:** within each type it is sorted by upper-cased name. Of the 13,520 names this reference had recovered, 13,512 are in that order. The other eight are wrong: another string happened to have the same hash.

**Applied 2026-12-22:** the eight corrections, the 15 names that hold and the missing fields below are now in the data files. The counts on this page describe the state before that.

## Agreement

| Source | Keys | Types | Defaults | Save file and reset | Names given | Same name | Other name | For an unnamed key |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [Sloperina](https://github.com/PracticeROM/sloperina/blob/0459b7a2bff5e0aa4fe44173436730cfab6d11b6/data/gamedata_fields.json) | 14,997 | 14,997 | 13,213 | 12,947 | 7,161 | 7,148 | 10 | 3 |
| [oot26-save-editor](https://github.com/mrissaoussama/oot26-save-editor/blob/fe630bb3539c88c5525d3e37bc36bd0c203e2815/oot_flags_db.json) | 14,954 | 14,123 | 13,213 | 14,123 | 11,267 | 11,235 | 14 | 18 |
| [OOTRR](https://github.com/ootrando/ootrr/blob/ac51690817cffe63d3fb201b8ed88cdb935753e0/data/flag_names.tsv) | 4,061 | 4,061 | not given | not given | 4,061 | 4,061 | 0 | 0 |

The type, default, save and reset columns count the keys compared; none differed. These sources read the same kind of game file, so their agreement is not independent proof of what a field does.

## How a name is tested

| Check | Passes when |
|---|---|
| Hash | Murmur3 (32-bit, seed 0) of the name is the key |
| Order | the name fits between its nearest named neighbours in the game's list |
| Member | a struct member's short name and its struct's name match the two hashes the struct stores |
| Formula | an `X_IsCompleted_Exp` or `X_IsAfter_STEP_Exp` field really compares `Step_X` with that step |

A failed check means the label is a chance match. A label needs a passed check besides the hash; order counts only if at most 5% of all known names would fit the same gap.

## The 21 labels for unnamed keys

**15 hold, 5 are chance matches, 1 is undecided.**

| Key | Type | Label | Source | Result |
|---|---|---|---|---|
| `0x03A043C7`, `0x84BCF463`, `0x20966457` | Bool | `HaveReadHrlField_Note03`, `…05`, `…27` | save editor | hold |
| `0x0B8EC25D`, `0x45319E0A`, `0x2053FB6E`, `0x6EA19B14` | Bool | `Npc_Hylia_Zelda_Adult_ExecuteInterruptSpecialAction06`, `…08`, `…09`, `…10` | save editor | hold |
| `0x44CBB37D` | Bool | `HavePlayedEvent.Npc_GuidePoe_Child_D_T` | save editor | holds, also as member |
| `0x6359F582` | Bool | `HavePlayedEvent.NaviHelpEventBase` | save editor | holds, also as member |
| `0xB7B11284` | Bool | `HavePlayedEvent.Dm_FinalBattle_0002_outside_C06-C07` | Sloperina | holds, also as member |
| `0x3615E379` | String64 | `PlayerStatus.EquipArrow` | save editor | holds, also as member |
| `0x606C3207` | Enum | `Step_SageOfLight` | save editor | holds |
| `0x44063C4E` | Enum | `Step_SubEvent_GetMelodySun` | save editor | holds |
| `0x3F2F8B0C` | BoolExp | `SubEvent_GetMelodySun_IsCompleted_Exp` | save editor | holds, also as formula |
| `0x92D92E37` | Enum | `SensorMode` | save editor | holds, weakest: 2.9% of names would fit |
| `0x3E8BF898` | Vector3 | `Horse_Pos` | save editor | **undecided**: it fits, but so would 58% of names |
| `0x0B7F5726` | Int64 | `L.pvr` | save editor | chance match |
| `0xE9AA348F` | Int | `wv4z` | save editor | chance match |
| `0x96AA0977` | Bool | `SecurityGuard_Center` | save editor | chance match: its neighbours all start with `InsideTheDekuTree_` |
| `0xF0AAD6FA` | Bool | `mooona` | Sloperina | chance match; Sloperina's notes already suspect it |
| `0xB2793EEB` | Bool | `HavePlayedEvent.EUes_EventFlowMsg-_Dm_SpiritTemple_0010--…_001_b.bwav` | Sloperina | chance match: the struct stores another short name |

**`0x0B7F5726` stays the Wealthy One counter.** It was watched rising once per rupee picked up. It sits in struct `0xE7162146` with 11 other medal counters and has the short-name hash `0xD0C2A1AA`; `L` and `pvr` match neither. Its real name is unknown.

## Conflicting names

26 keys had more than one name on offer, or a reference name that was out of order. 18 reference names hold and the other label is a chance match. That includes the three open conflicts `0x2BB74CC4`, `0x7A5B9537` and `0x7BA3C368`. **Eight reference names are wrong:**

| Key | Reference has | Should be | Extra support |
|---|---|---|---|
| `0x4C4F4541` | `3rrv` | `GoronCity_Goron006_BombHits_WrongArea` | written in an event chart |
| `0x60E9C6E3` | ` si mesmo` | `KokiriForest_Npc_Kokiri_008_Child_TalkedInFront` | written in an event chart |
| `0xADCF1430` | `24AX` | `SageOfFire_IsAfter_GetBossKey_Exp` | formula |
| `0xEF5D1652` | `Demo_SageOfFire_ClearEvent_Adult_After` | `SageOfForest_IsAfter_Step06_Exp` | formula |
| `0xEAC06E44` | `Land_Gerudo_FortressPrisonOilLamp_A_01_Unlocked_02` | `SageOfWater_IsAfter_Step06_Exp` | formula |
| `0x876FAA3A` | `Ohlx` | `DreamWorldPlate_Enemy_IronKnuckle_Silver` | built from the two fields its formula combines |
| `0xB2538DCB` | `ForestTemple_StaffCredit_InBack` | `InsideJabuJabuBelly_TentacleRed_Obj01` | sits between `…Obj00` and `…Obj02` |
| `0xE00D05A4` | `ZoraDomain_Shop_Enemy_DungeonBoss_Barinade_EUru` | unknown | |

They are in `data/key-name-recovery.json` and `-3.json`, not in `data/keys`. Every name in `data/keys` is in order.

## Names written in events and scenes

Event charts and scene parameters spell out 2,480 and 151 key names. **None belongs to a key that was still unnamed**, so this source is used up. It did settle the first two corrections above.

32 of the strings also match the short name of an unnamed struct member: 31 item names in struct `0xF5AB6461` and `Bomb` in `0xF80F8077`. The structs' own names are unknown, so these are not full key names.

## What clears a field

The reset value is a set of bits. The game's sequence files call a reset with a number, and that number fits the bit position: the only fields with bit 2 are the 17 `OptionData` settings, cleared by the options reset; 104 of the 105 fields with only bit 1 are shop sold counts, cleared on a new day. That the number is the bit position is inferred from this fit.

| Bit | Value | 32-bit keys | 64-bit keys | Reset called in |
|---:|---:|---:|---:|---|
| 0 | 1 | 953 | 575 | `ChangeBanc` (area change), `OnLoadGameSaveData` |
| 1 | 2 | 131 | 0 | `ResetGameDataOnDayChange` |
| 2 | 4 | 17 | 0 | `ConfirmationResetOption` |
| 3 | 8 | 12,637 | 11,657 | `NormalTitle`, `OnLoadGameSaveData` |
| 4 | 16 | 578 | 11,657 | `BeforeInitializeCommon` |
| 5 | 32 | 582 | 0 | `NormalTitle` |
| 6 | 64 | 0 | 2,444 | no call found |
| 7 | 128 | 16 | 0 | no call found |
| 8 | 256 | 155 | 1,911 | `ChangeBanc`, `OnLoadGameSaveData` |

So 24 means bits 3 and 4, neither of which the area change clears: 24 does not mean "per scene"; saves agree ([reset-types.md](reset-types.md)). The conditions around each call were not read, and no reset was tested in game.

## Gaps

- 1,463 of the 14,997 keys would still have no name: 851 in `HavePlayedEvent`, 267 outside any struct, the rest in smaller groups.
- `Int64` has no named key at all, so the order check cannot help there.
- 88 rows in `data/keys` lack `saveFile`, 11 lack `type`, 14 store a number default as text, and 4 unnamed rows have a name in the recovery files. The values to fill in are under `proposedChanges`.

## Rebuild

```
python tools/build_field_reconciliation.py --romfs DIR --extract DIR --sources DIR
```

`--romfs` is your own extracted 1.1.1 copy, `--extract` the output of `tools/romfs_extract.py`, and `--sources` holds the three pinned files as `<owner>__<repo>/<path>`. Needs `mmh3`. The key list is a big-endian BYML file, which `tools/romfs.py` now reads too.
