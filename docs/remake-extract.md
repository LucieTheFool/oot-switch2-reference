# Reading a local 1.1.1 copy, and what changed since 1.0.0

[Machine-readable](../data/remake-extract.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the data files, not checked in the running game.

**The public 1.0.0 tables hold for 1.1.1, with one difference:** the boss rush reset now also clears the flag `Enemy_DungeonBossGanon_IsZeldaMagicChargeFinish`. Everything the tables list was compared with a full read of the 1.1.1 files.

| Table | 1.1.1 | Public 1.0.0 | Added | Removed | Changed |
|---|---:|---:|---:|---:|---:|
| Scene records with parameters or logic | 20,304 | 20,304 | 0 | 0 | 0 |
| Start positions | 516 | 516 | 0 | 0 | 0 |
| Drop tables / subtables | 102 / 80 | 102 / 80 | 0 | 0 | names only |
| Placed objects with drops | 2,667 | 2,666 | 1 | 0 | 0 |
| Actor parameter fields (4,992 files) | | 77,676 | | 0 | 0 |
| Quest steps and the 380 places that use them | 262 | 262 | 0 | 0 | 0 |
| Event entry points and their 8,096 callers | 3,194 | 3,194 | 0 | 0 | 0 |
| Flags and the 5,453 places in events that use them | 2,497 | 2,497 | not counted | 0 | **1** |

For drop tables only the names and links were compared, and for events which entry point uses which name, not every parameter. Flags used by events but absent from the baseline were not counted.

## The one change

Entry point `Ganon_GD_Reset` of the event chart `DreamBossStage` (the boss rush) sets `Enemy_DungeonBossGanon_IsZeldaMagicChargeFinish` to false in 1.1.1; the baseline has no such step there. That fits a fix for a flag left over from an earlier attempt; what a player would notice was not tested.

`DreamBossStage` is one of 13 event files that also exist under a second name with `.110` in it, byte for byte the same: `Dm_Awake_Fire_Get`, `Dm_Awake_Forest_Get`, `Dm_Awake_Shadow_Get`, `Dm_Awake_Spirit_Get`, `Dm_Awake_Water_Get`, `Dm_DodongoCave_0010`, `Dm_FinalBattle_BossOut`, `Dm_Goron_0040`, `Dm_HrlCastle_0020`, `Dm_InsideJabu_Jabu_0030`, `DreamBossStage`, `MiniGame_HorseRace`, `Npc_Hylia_Dampe_001`. The number matches game version 1.1.0, so these are likely the event files that update replaced. In the other 12 the comparison above shows no difference, so what changed there is something it does not cover.

Baseline: [tustin2121/OoT26-docs](https://github.com/tustin2121/OoT26-docs/tree/4466f1a18c955d4e9af4e2b178c8b798f6464495/src/data/1.0.0), `src/data/1.0.0` at `4466f1a1`. It states its own version as 1.0.0; no 1.0.0 files were available here to confirm that, but its single difference is in a file the 1.1.0 update replaced, which fits.

## Differences that are not game changes

- **Inherited fields are missing from the public actor stats.** Many parameter files inherit from a parent that is not in the actor's own pack but in `Pack/ResidentCommon.pack.zs`. The public tables skip those parents, so 159 files lack inherited fields there. A field missing in the baseline does not mean the game has no value.
- The one extra placed object, `GerudoThiefStage_Static/11360278373228496431`, is in the public scene list too; only the public drop list leaves it out.
- The public cutscene list has 335 names against 334 here. The extra one is the literal text `EventName`: an event that passes on its caller's value, read as if it were a name.
- `_Global` in the public actor stats is not an actor but the game-wide drop settings.

## What the copy holds

120,834 placed objects in 160 scene files (120,598 distinct placement IDs, so some IDs repeat), 8,373 actor packs, 640 event charts with 54,510 action and query calls, and 3,067 talk, lock-on and look settings on 968 actors. All files parsed; none were skipped.

Three separately made copies of the 1.1.1 files gave the same digest for every folder in `inputs`, so an unexpected digest means a different version or modified files.

## File formats

| Format | Used for | Note |
|---|---|---|
| Zstandard | nearly every file | dictionaries are in `Pack/ZsDic.pack.zs`, which needs none itself |
| SARC | `*.pack.zs` | little-endian |
| BYML 7 | `*.byml`, `*.bgyml` | also uses node type 0x20, a map keyed by 32-bit hash |
| BFEVFL 4 | `Event/EventFlow` | see below |

The event charts differ from the publicly documented older format in four ways: an event record is 0x30 bytes, not 0x28; a switch case is 8 bytes; **event type 5** calls another entry point and branches on its answer; **event type 6** ends an entry point with a 32-bit answer, which type 5's cases match. Parameter type 0 names a value the caller passes in. All 9,638 calls between charts lead to an existing entry point, which supports this reading.

## Run it on your own copy

```
python tools/romfs_extract.py manifest --romfs DIR
python tools/romfs_extract.py extract  --romfs DIR --out PRIVATE_DIR
python tools/romfs_extract.py compare  --extract PRIVATE_DIR --baseline BASELINE_DIR
```

- `DIR` is an extracted romfs folder from your own game. It is only read. Any version other than 1.1.1 is refused.
- The full tables hold game data, so `extract` refuses to write into this repository, except the ignored `local/`. `--dry-run` prints counts and digests and writes nothing.
- The same input gives the same bytes every time.
- Needs Python 3.14+, or an older one with `zstandard`; `compare` also needs `mmh3`.

The way the baseline was made was read in [mrissaoussama/oot26-save-editor](https://github.com/mrissaoussama/oot26-save-editor/tree/fe630bb3539c88c5525d3e37bc36bd0c203e2815/tools) (`build_actor_stats.py`, `build_scene_index.py`, `build_spawns.py`, `build_drops.py`, `build_event_index.py`) so the comparison covers the same records. The code here is our own.
