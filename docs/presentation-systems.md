# Camera, animation, sound, effects and rendering

[Machine-readable](../data/presentation-systems.json) · build 1.1.1 (E0F3CCFA…) · confidence **likely**: read from the data files; nothing was watched or heard in the running game.

An index for looking up which name is used where: camera modes, animation commands, music, sound, voice and effect keys, light settings and the game's options. It holds names, counts and a few main numbers. It cannot say what a sound, effect or animation looks or sounds like, because those archives were not in the input.

## Counts

| System | Event call types | Uses in event charts | Logic nodes | Also indexed |
|---|---:|---:|---:|---|
| Camera | 29 | 4,130 | 2,268 | 50 modes, 103 parameter sets, 17 shake patterns, 280 placed area objects |
| Animation | 34 | 3,963 | 28,629 | 511 graphs named by actors, 845 commands started by events |
| Audio | 46 | 1,245 | 7,517 | 58 music names, 120 sound keys and 51 voice keys in events, 80 scene sound settings, 65 area objects |
| Effects | 15 | 1,172 | 4,523 | 418 effect keys, 42 rumble names |
| Rendering | 27 | 1,849 | 1,016 | 191 environment, 26 fixed and 1,347 cutscene palettes, 12 weathers, 32 time tables, 559 area objects |

Calls and nodes are sorted into a system by their name, each into one only. Controller rumble counts as an effect, camera shake as camera.

## Which layer a value belongs to

| Layer | Where in the data | Example |
|---|---|---|
| Engine default | `engineDefaults`, `cameraParameterSets`, `bgmSettings` | the follow camera's distance |
| Scene override | `scenes`, `areaActors`, `fogPresets` | a scene's rendering mode, a fog box |
| Event or logic, for a while | `eventCalls`, `eventKeys`, `logicNodes`, `events` and `logic` of a palette | a cutscene's light settings |
| Player's option | `gameOptions` | camera speed |
| Port option | not listed | upscaler, frame rate cap, HDR, field of view slider |

Port options belong to recompiled PC ports ([example](https://git.magicbean.dev/MagicBeanDev/Longshot/src/commit/a2dc5385901812d183c4b7f0f9d48b295f17a510/docs/user/graphics-and-controls.md)). They say nothing about the game itself. A port's camera speed is not the game's `CameraRotateSpeed`.

## Camera

The player camera has 42 play modes and 8 event modes. `cameraModes` gives the parameter set of each, with a child and a wide version where one exists. Only `Normal` has wide versions; 41 of the 80 scene files set `IsPlayerCameraWideMode`, which by its name selects them.

| Set | Distance (min to max) | Pitch value `Lat` | Field of view |
|---|---|---:|---:|
| Normal | 4 (1.1 to 10) | 5 | 50 |
| Normal, child | 3.5 (1.1 to 6.5) | 10 | 50 |
| Indoor | 3, child 2.5 (fixed) | 5 | 55 |
| Up a slope (variation) | 4.7, child 4.2 | 5 | 70 |
| Bow, hookshot (adult) | 1.7 to 4.1 | – | 40; bow on horseback 50 |
| Talking | 4 to 5 (over the shoulder: not listed) | – | 40; over the shoulder 37, or 35 with several people |

The camera aims 1.68 above adult Link's origin and 1.17 above child Link's. These numbers match the [community camera notes](https://github.com/Kabosune/oot-remake-modding/blob/df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498/docs/camera.md), with one addition: the 35 to 37 degrees given there for talking are the over-the-shoulder sets, and the plain talk sets have 40.

All 78 camera parameter files that also appear in the merged camera file agree with it. When the game picks a mode or a variation is decided in code.

## Animation

Event charts start 845 different commands on 283 actors (`animationCommands`). `animationGraphs` lists the 511 graphs actors name. The graphs were not in the input, so the states, blends and transitions inside them are not covered. The [community notes](https://github.com/Kabosune/oot-remake-modding/blob/df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498/docs/asb.md) count 919 graph files; that number could not be checked here.

## Sound and effects

- `eventKeys` lists each music, sound, voice, ducking, effect and rumble name with the charts that use it.
- `scenes` gives each scene's sound setting, music and ambient sound. 33 of the 80 scene files get no music name this way. That does not mean silence: areas, events and code start music too.
- 53 of the 58 music names in events have no entry in `bgmSettings`. That table only holds music with special fade or resume rules.

## Rendering

- `scenes` lists what each scene file sets: 40 use the rendering mode `MainField`, 38 `Dungeon`, 2 `Museum`. 27 have their own water fog.
- Palettes come with exposure, bloom and fog numbers, and with the events and logic files that select them. An empty list means no file selects it by name, not that it is unused.
- **Which palette a scene starts with is unknown.** All 80 scenes together name 49 world files and 43 light placement files, and none of them were in the input.
- What the rendering modes change is unknown too.

## The game's own options

`option.sav` holds 18 options, all named. Each name matches two hashes, the member and the full key.

| Option | Values | Default |
|---|---|---|
| CameraRotateSpeed | VerySlow, Slow, Normal, Fast, VeryFast | Normal |
| IsCameraUpDownReverse, IsCameraRightLeftReverse | yes or no | no |
| IsUseGyro | yes or no | yes |
| LockOnType | Hold, Switch | Hold |
| ControllerRumble | None, Weak, Normal | Normal |
| IsChangeJumpButton | yes or no | no |
| DisplayMode | Normal, Pro, ProMaster | Normal |
| VoiceLanguage | 9 languages | Japanese |
| VoiceSubtitle | yes or no | yes |
| VoiceSubtitleSpeakerName | yes or no | no |

The other seven cover the ocarina, amiibo, reading aids for Japanese text and Zelda Notes. None of the 18 names a resolution, frame rate or graphics quality choice. The defaults are those of the key list; the game may set others on first start, for example the language.

## Reference checks

| Names used | Found | Missing |
|---|---:|---:|
| Cutscene palettes in events | 310 | 0 |
| Environment palettes, weathers and listener presets in events | 16 | 0 |
| Palettes and weathers in logic | 81 | 0 |
| Scene sound settings | 57 | 0 |
| Camera parameter sets in modes | 78 | 1 (`Empty`) |
| World files of scenes | 0 | 49, not in the input |
| Light placement files of scenes | 0 | 43, not in the input |

Music, sound, voice, effect, rumble and camera animation names could not be checked: their archives were not in the input.

## Not covered

Models, textures, animation and camera animation files, animation graphs, effect and sound databases, audio, and the camera's layout in memory. `notCovered` gives the reason for each. Names of the form `#123` are hashes without a known name. `hashNames` says where a name was found; `game-part` means whole words out of a longer string, which is slightly weaker.

## Rebuild

```
python tools/romfs_extract.py extract --romfs DIR --out PRIVATE_DIR
python tools/build_presentation_systems.py --romfs DIR --extract PRIVATE_DIR
```
