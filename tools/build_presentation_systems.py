"""Build data/presentation-systems.json: an index of camera, animation, sound, effect and rendering metadata.

    python tools/build_presentation_systems.py --romfs DIR --extract DIR [--keys FILE] [--out FILE]

--romfs is your own extracted 1.1.1 romfs folder, --extract the folder written by `romfs_extract.py extract`
(actors, scenes and events are used); both are only read. Names, numbers and references are published, never
media, text or whole parameter files. See docs/presentation-systems.md.
"""
import argparse, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ainb
from build_actor_registry import BUILD_ID, dumps
from build_combat_damage import game_strings, name_hashes
from romfs import Params, SHARED_PACK, byml, file_path, romfs_from
from romfs_extract import REPO, require_build, stem
from save_diff import murmur3_32

SYSTEMS = ('camera', 'animation', 'audio', 'effects', 'rendering')
# First match wins. A call can only be in one system, so the counts add up.
CALL_RULES = (
    ('rendering', r'Palette|Weather|LocationalLight|ShadingParams|DynamicResolution|DoF|ModelLod|PixelScale|Culling|CutChangeForGraphics|RenderingCenter|ResetWind|SetWind'),
    ('camera', r'Camera'),
    ('audio', r'Sound|Bgm|BGM|Voice|Fanfare|Ducking'),
    ('effects', r'XLink|ELink|Effect|Rumble'),
    ('animation', r'AS(?![a-z])|Emotion|LookIK|ModelAlpha|ModelBind'),
)
# (group, call pattern, parameter names, what a name is looked up in; None = its archive is not in the input)
EVENT_KEYS = (
    ('demoPalette', r'DemoPalette', ('CurrDemoPaletteName', 'PrevDemoPaletteName'), 'WorldMgr/ResDemoPalette/'),
    ('envPalette', r'^Event_SetEnvPalette', ('EnvPaletteName',), 'WorldMgr/ResEnvPalette/'),
    ('weather', r'Weather', ('Weather',), 'WorldMgr/ResWeatherInfluenceParam/'),
    ('listener', r'ListenerPreset', ('ListenerPresetName',), 'Sound/Listener/'),
    ('bgm', r'.', ('BGMName', 'BgmName'), None),
    ('effect', r'.', ('ELinkKey', 'ELinkKeyName'), None),
    ('sound', r'.', ('SLinkKey',), None),
    ('voice', r'EmitNpcOrPlayerVoice', ('WordTypePlusVariation',), None),
    ('voiceMessage', r'StartVoice', ('MessageId',), None),
    ('ducking', r'Ducking', ('DuckingName', 'DuckingName2', 'DuckingName3'), None),
    ('rumble', r'Rumble', ('RumbleCall',), None),
    ('cameraAnimation', r'CameraAnimation', ('SceneName',), None),
)
CAMERA_NUMBERS = ('Radius', 'RadiusMin', 'RadiusMax', 'Lat', 'Fovy', 'FovyLookUp', 'FovyNear', 'FovyFar', 'FovyHigh', 'FovyFast', 'FovySlow')
PALETTE_NUMBERS = ('ExposureValue', 'BloomIntensity', 'BloomThreshold', 'FogStart', 'FogEnd')
SCENE_FIELDS = {'renderingMode': 'RenderingMode', 'envSet': 'EnvSetName', 'envEffect': 'EnvEffectType', 'cloudEnv': 'CloudEnvType', 'variableRateShading': 'VrsType', 'wideCamera': 'IsPlayerCameraWideMode'}
AREA_ACTORS = {
    'camera': ('CameraChangeAreaBox', 'CameraPassThroughUnderAreaBox', 'IndoorAreaOutCameraBox', 'ShowToCameraPoint', 'CameraAnchor', 'Obj_CameraShakeManager'),
    'audio': ('AreaBgmOverrideActor_BgmDungeon', 'AreaBgmOverrideActor_BgmGreatFairyFountain', 'AreaBgmOverrideActor_BgmSilence', 'AreaBgmOverrideActor_BgmSurfaceFair', 'SoundLocator_LostWoodBgm', 'SoundOcclusionArea'),
    'rendering': ('VolumeFogArea', 'EnvPaletteTimeTableChangeArea', 'FixedEnvPaletteChangeArea', 'WeatherPaletteChangeArea', 'AreaOverwriteEnvParam')}
COMPONENTS = {
    'camera': ('GameCameraRef', 'PlayerCameraRef', 'PlayerCameraTargetRef', 'ActiveCameraAlphaRef'),
    'animation': ('ASRef', 'ASInfoRef', 'AnimationRef', 'AnimeDrivenMoveRef', 'EmotionRef', 'RagdollReactionControllerRef'),
    'audio': ('SLinkRef', 'VoiceRef', 'SoundFootStepRef', 'SoundFlapRef', 'GameListenerRef', 'BgmAnimationSyncInfoRef'),
    'effects': ('XLinkRef', 'ELinkRef'), 'rendering': ('ModelInfoRef', 'LODRef')}
DEFAULT_FOLDERS = {'Camera': 'camera', 'Sound': 'audio', 'System/GameGraphics': 'rendering', 'System/GameEffect': 'effects', 'gsys': 'effects', 'WorldMgr': 'rendering'}
NOT_COVERED = {
    'animation graphs (AS/*.asb)': 'not in the input; actors and events name them, so states, blends and transitions inside a graph are unknown here',
    'models, textures, skeletal animation and camera animation files': 'not in the input; only the names used by parameters and events are indexed',
    'effect and sound link databases (ELink, SLink)': 'not in the input; what a key plays or shows is unknown',
    'music and voice audio, BGM graphs': 'not in the input; a name does not prove that the file exists',
    'per-scene WorldParam and LocationalLightScenePlacement files': 'referenced by the scenes but not in the input, so which palette a scene starts with is unknown',
    'camera view and camera manager in memory': 'community offsets only (docs/structures.md in the cited project); nothing in the data files can confirm them'}


def system_of(call):
    return next((s for s, rule in CALL_RULES if re.search(rule, call)), None)


def number(v): return round(v, 4) if isinstance(v, float) else v


def pick(d, names): return {k: number(d[k]) for k in names if isinstance((d or {}).get(k), (int, float)) and not isinstance(d[k], bool)}


def ranked(counter): return dict(sorted(counter.items(), key=lambda kv: (-kv[1], str(kv[0]))))


# ---- inputs

def shared_files(romfs):
    """{path: bytes} of the parameter files outside the actor packs: shared packs and loose scene files."""
    out = {}
    for f in romfs.files('Pack', '.pack.zs'):
        if not f.startswith('Pack/Actor/'): out.update(romfs.pack(f))
    for folder in ('Banc/GameBancParam', 'Scene/Component'):
        for f in romfs.files(folder, '.bgyml'): out[f] = romfs.read(f)
    return out


def logic_nodes(romfs):
    """(file, node) of every named logic, AI and sequence node outside the Master Quest data."""
    for f, data in ainb.files(romfs):
        if f.startswith('AoC1/') or '_MQ' in f: continue
        for n in ainb.parse(data)['nodes']:
            if n['name']: yield f, n


# ---- sections

def event_calls(rows):
    uses, flows, actors = Counter(), defaultdict(set), defaultdict(Counter)
    for r in rows:
        uses[r['call']] += 1; flows[r['call']].add(r['flow']); actors[r['call']][r['actor']] += 1
    return [{'system': s, 'call': c, 'uses': n, 'flows': len(flows[c]), 'mainActor': min(actors[c], key=lambda a: (-actors[c][a], a))}
            for s in SYSTEMS for c, n in ranked(uses).items() if system_of(c) == s]


def event_keys(rows, paths):
    """What event charts name: {group: {key: {uses, flows}}} and one reference check per group."""
    out, checks = {}, []
    for group, call, params, folder in EVENT_KEYS:
        keys, dynamic = {}, 0
        for r in rows:
            if not re.search(call, r['call']): continue
            for p in params:
                v = (r.get('params') or {}).get(p)
                if isinstance(v, dict): dynamic += 1
                if not isinstance(v, str) or not v: continue
                k = keys.setdefault(v, {'uses': 0, 'flows': set()}); k['uses'] += 1; k['flows'].add(r['flow'])
        out[group] = {k: {'uses': v['uses'], 'flows': sorted(v['flows'])} for k, v in sorted(keys.items())}
        have = None if folder is None else {stem(p) for p in paths if p.startswith(folder)}
        checks.append(check(f'events: {group}', keys, have, 'archive not in the input'))
        checks[-1]['setAtRunTime'] = dynamic
    return out, checks


def check(what, names, have, reason=None):
    names = set(names)
    if have is None: return {'reference': what, 'names': len(names), 'found': None, 'missing': None, 'reason': reason}
    missing = sorted(names - set(have))
    return {'reference': what, 'names': len(names), 'found': len(names) - len(missing), 'missing': missing[:20], 'reason': reason if missing else None}


def animation_commands(rows):
    """{actor: {uses, flows, commands}} for the calls that start an animation command from an event chart."""
    out = {}
    for r in rows:
        if system_of(r['call']) != 'animation': continue
        for p in ('ASName', 'ASCommand'):
            v = (r.get('params') or {}).get(p)
            if isinstance(v, str) and v:
                a = out.setdefault(r['actor'], {'uses': 0, 'flows': set(), 'commands': set()})
                a['uses'] += 1; a['flows'].add(r['flow']); a['commands'].add(v)
    return {k: {'uses': v['uses'], 'flows': len(v['flows']), 'commands': sorted(v['commands'])} for k, v in sorted(out.items())}


def parameter_node(nodes, i):
    """The first node from i on, through nameless group nodes, that names a camera parameter set."""
    first, queue, seen = i, [i], set()
    while queue:
        i = queue.pop(0)
        if i in seen: continue
        seen.add(i)
        if any(p['name'] == 'Name' and p.get('value') for p in nodes[i]['params'] + nodes[i]['inputs']): return nodes[i]
        queue += [link['node'] for link in nodes[i]['links'] if link['kind'] == 'child']
    return nodes[first]


def camera_targets(romfs, actors, shared):
    """How high the camera looks at the actors it can follow."""
    out = {}
    for a, v in sorted(actors.items()):
        ref = v['components'].get('PlayerCameraTargetRef')
        if ref: out[a] = number((Params(romfs.actor_pack(a), shared).resolved(ref) or {}).get('TargetHeight'))
    return out


def camera(files, name):
    """The player camera: which mode uses which parameter set, and the main numbers of each set."""
    graph = ainb.parse(files['AI/PlayerCamera.root.ainb'])
    ai = byml(files['Camera/PlayerCamera.game__camera__PlayerCameraAIParam.bgyml'])
    params, sets = Params(files), {**ai.get('Params', {}), **ai.get('ParamsEvent', {})}
    own = {stem(f): f for f in files if f.startswith('GameParameter/PlayerCameraParam')}
    modes = []
    for n in graph['nodes']:
        if n['name'] not in ('ExecutePlayerCameraSwitcher', 'ExecutePlayerCameraEventSwitcher'): continue
        for link in n['links']:
            if link['kind'] != 'child': continue
            node = parameter_node(graph['nodes'], link['node'])
            used = {i['name']: i.get('value') for i in node['params'] + node['inputs'] if i['name'].startswith('Name') and i.get('value')}
            modes.append({'switch': 'event' if 'Event' in n['name'] else 'play', 'mode': link['label'], 'node': node['name'],
                          'base': used.get('Name'), 'child': used.get('Name_Child'), 'baseWide': used.get('Name_Wide'), 'childWide': used.get('Name_Child_Wide')})
    same = [k for k in own if k in sets and all(sets[k].get(a) == b for a, b in (params.resolved(own[k]) or {}).items())]
    variations = {group: {name(k): pick(v, CAMERA_NUMBERS) for k, v in ai[group].items()} for group in sorted(ai) if group.endswith(('Variation_Adult', 'Variation_Child'))}
    named = {m[k] for m in modes for k in ('base', 'child', 'baseWide', 'childWide') if m[k]}
    return {'modes': modes, 'parameterSets': {k: {'type': v.get('$type', '').replace('game__camera__PlayerCameraParam', '') or None, 'ownFile': k in own, **pick(v, CAMERA_NUMBERS)} for k, v in sorted(sets.items())},
            'variations': variations}, [
        check('camera modes: parameter set', named, sets, 'set by code or not a parameter set'),
        {'reference': 'camera parameter files repeated in the merged camera file', 'names': len([k for k in own if k in sets]), 'found': len(same), 'missing': sorted(k for k in own if k in sets and k not in same), 'reason': None}]


def scenes(params, placed, name):
    """Per scene parameter file: what it sets on top of the engine defaults."""
    out, refs = {}, defaultdict(set)
    scenery = {(params.own(f) or {}).get('Label'): f for f in params.files if f.startswith('Sound/Scenery/')}
    for f in sorted(p for p in params.files if p.startswith('Banc/GameBancParam/')):
        d = params.resolved(f) or {}
        sound = scenery.get(d.get('SoundSceneryName'))
        s = (params.resolved(sound) or {}) if sound else {}
        if d.get('SoundSceneryName'): refs['scenery'].add(d['SoundSceneryName'])
        for k in ('WorldMgrName', 'LocationalLightScenePlacement'):
            if d.get(k): refs[k].add(file_path(d[k]))
        row = {'scenery': stem(sound) if sound else None, 'bgm': s.get('BgmName'), 'ambient': s.get('BaseAmbientSound'), 'worldParam': stem(d['WorldMgrName']) if d.get('WorldMgrName') else None}
        row |= {k: name(d[v]) if isinstance(d.get(v), int) and not isinstance(d[v], bool) else d.get(v) for k, v in SCENE_FIELDS.items()}
        row['ownWaterFog'], row['ownShadowSettings'] = bool(d.get('OverwriteWaterFogParam')), sorted(d.get('SceneShadowSetting') or {})
        out[stem(f)] = row
    checks = [check('scenes: sound scenery', refs['scenery'], scenery), *(check(f'scenes: {k}', {stem(p) for p in refs[k]}, {stem(p) for p in params.files if p in refs[k]}, 'file not in the input') for k in ('WorldMgrName', 'LocationalLightScenePlacement'))]
    return out, checks


def areas(rows):
    out = []
    for s, actors in AREA_ACTORS.items():
        for a in actors:
            mine = [r for r in rows if r['actor'] == a]
            out.append({'system': s, 'actor': a, 'placed': len(mine), 'sceneFiles': len({r['scene'] for r in mine}), 'parameters': ranked(Counter(k for r in mine for k in r['params']))})
    return out


def palettes(params, keys, logic):
    """Named light and weather settings, their main numbers, and what selects them."""
    out = {}
    for kind, folder in (('environment', 'ResEnvPalette'), ('fixed', 'ResFixedEnvPalette'), ('weather', 'ResWeatherInfluenceParam'), ('timeTable', 'ResEnvPaletteTimeTable')):
        rows = {}
        for f in sorted(p for p in params.files if p.startswith(f'WorldMgr/{folder}/')):
            d = params.resolved(f)
            row = {} if kind == 'weather' else {'numbers': None if d is None else pick(d, PALETTE_NUMBERS)}
            if kind == 'timeTable':
                row = {'hours': None if d is None else [[t.get('Hour', 0), stem(t['EnvPalette'])] for t in d.get('TimeTableArray') or [] if t.get('EnvPalette')]}
            row['events'] = {'environment': keys['envPalette'], 'weather': keys['weather']}.get(kind, {}).get(stem(f), {}).get('flows', [])
            row['logic'] = sorted(logic.get(f'WorldMgr/{folder}/{stem(f)}', ()))
            rows[stem(f)] = row
        out[kind] = rows
    return out


def options(romfs, recovered, name):
    """The game's own options: the members of OptionData in the save key list. Named only when both hashes match."""
    data = romfs.byml(next(f for f in romfs.files('GameData') if 'GameDataList' in f))['Data']
    entries = {x['Hash']: (t, x) for t, rows in data.items() for x in rows}
    members = {n.split('.', 1)[1] for n in recovered}
    out = []
    for m in entries[murmur3_32('OptionData')][1]['DefaultValue']:
        kind, x = entries[m['Value']]
        key = next((k for k in sorted(members) if murmur3_32(k) == m['Hash'] and murmur3_32(f'OptionData.{k}') == m['Value']), None)
        values, default = x.get('RawValues'), x['DefaultValue']
        if values: default = dict(zip(x['Values'], values)).get(default)
        out.append({'key': f'0x{m["Value"]:08X}', 'name': key and f'OptionData.{key}', 'type': kind, 'values': values, 'default': default, 'inOptionSave': x['SaveFileIndex'] == 1})
    return sorted(out, key=lambda o: (o['name'] or '~', o['key']))


def defaults(shared):
    """Engine-wide default files: how many files and settings each folder has, not their contents."""
    groups = defaultdict(list)
    for f, data in shared.items():
        s = next((v for k, v in DEFAULT_FOLDERS.items() if f.startswith(k + '/')), None)
        if s and f.endswith('.bgyml') and '/Res' not in f: groups[s, f.rsplit('/', 1)[0]].append(len(byml(data)))
    return [{'system': s, 'folder': d, 'files': len(n), 'topLevelSettings': sum(n)} for (s, d), n in sorted(groups.items())]


def build(romfs, extract, recovered):
    actors, placed, rows = (json.loads((Path(extract) / f).read_text(encoding='utf8'))[k] for f, k in (('actors.json', 'actors'), ('scenes.json', 'rows'), ('events.json', 'rows')))
    shared = shared_files(romfs)
    params = Params(shared)
    paths = set(shared)
    listeners = {}
    for a in ('PlayerCamera', 'EventCamera'): listeners.update({p: b for p, b in romfs.actor_pack(a).items() if p.startswith('Sound/Listener/')})
    paths |= set(listeners)
    cam_files = {**romfs.pack(SHARED_PACK), **romfs.actor_pack('PlayerCamera')}

    wanted, strings = set(), game_strings(romfs)
    def collect(v):
        if isinstance(v, int) and not isinstance(v, bool) and v > 0xFFFF: wanted.add(int(v))
        return v
    camera(cam_files, collect); scenes(params, placed, collect)
    names = name_hashes(wanted, strings)
    def name(v): return names[v][0] if v in names else f'#{v}' if v > 0xFFFF else v

    nodes, node_files, selected = Counter(), defaultdict(set), defaultdict(set)
    for f, n in logic_nodes(romfs):
        if n['module'] or system_of(n['name']) is None: continue
        nodes[n['name']] += 1; node_files[n['name']].add(f)
        for i in n['params'] + n['inputs']:
            v = i.get('value')
            if isinstance(v, str) and v.startswith('Work/WorldMgr/'): selected[file_path(v).rsplit('/', 1)[0] + '/' + stem(v)].add(stem(f.split('//')[-1]))

    keys, checks = event_keys(rows, paths)
    cam, cam_checks = camera(cam_files, name)
    scene_rows, scene_checks = scenes(params, placed, name)
    pal = palettes(params, keys, selected)
    checks += cam_checks + scene_checks + [check('logic: palettes and weather', selected, {p.rsplit('/', 1)[0] + '/' + stem(p) for p in paths})]
    calls, area_rows, opts = event_calls(rows), areas(placed), options(romfs, recovered, name)
    components = []
    for s, refs in COMPONENTS.items():
        for ref in refs:
            used = [a['components'][ref] for a in actors.values() if ref in a['components']]
            components.append({'system': s, 'component': ref, 'actors': len(used), 'files': len(set(filter(None, used))), 'emptyReference': sum(not u for u in used)})
    graphs = Counter(stem(a['components']['ASRef']) for a in actors.values() if a['components'].get('ASRef'))
    commands = animation_commands(rows)
    bgm = byml(next(b for p, b in shared.items() if 'BGMGeneralParam' in p))
    shake = byml(next(b for p, b in shared.items() if p.startswith('Camera/CameraShakePatternList/')))
    summary = {s: {'eventCalls': sum(c['system'] == s for c in calls), 'eventUses': sum(c['uses'] for c in calls if c['system'] == s),
                   'logicNodeTypes': sum(system_of(n) == s for n in nodes), 'logicNodes': sum(v for n, v in nodes.items() if system_of(n) == s),
                   'placedAreaActors': sum(a['placed'] for a in area_rows if a['system'] == s)} for s in SYSTEMS}
    summary['camera'] |= {'playModes': sum(m['switch'] == 'play' for m in cam['modes']), 'eventModes': sum(m['switch'] == 'event' for m in cam['modes']), 'parameterSets': len(cam['parameterSets']), 'shakePatterns': len(next(iter(shake.values())))}
    summary['animation'] |= {'graphsNamedByActors': len(graphs), 'actorsWithEventCommands': len(commands), 'eventCommands': len({c for a in commands.values() for c in a['commands']})}
    summary['audio'] |= {'bgmNamedByEvents': len(keys['bgm']), 'bgmWithOwnSettings': len(bgm['BgmParams']), 'sceneries': sum(p.startswith('Sound/Scenery/') for p in shared), 'soundKeysNamedByEvents': len(keys['sound']), 'voiceKeysNamedByEvents': len(keys['voice'])}
    summary['effects'] |= {'effectKeysNamedByEvents': len(keys['effect']), 'rumbleNamesInEvents': len(keys['rumble'])}
    summary['rendering'] |= {'environmentPalettes': len(pal['environment']), 'fixedPalettes': len(pal['fixed']), 'weathers': len(pal['weather']), 'timeTables': len(pal['timeTable']), 'demoPalettes': sum(p.startswith('WorldMgr/ResDemoPalette/') for p in shared), 'demoPalettesNamedByEvents': len(keys['demoPalette'])}
    summary['options'] = {'gameOptions': len(opts), 'named': sum(o['name'] is not None for o in opts)}
    summary['excludedMasterQuest'] = {'files': len(romfs.files('AoC1'))}
    fog = Counter(r['params'].get('FogParams') for r in placed if r['actor'] == 'VolumeFogArea')
    return {
        'summary': summary, 'referenceChecks': checks,
        'cameraModes': cam['modes'], 'cameraParameterSets': cam['parameterSets'], 'cameraVariations': cam['variations'], 'cameraTargetHeights': camera_targets(romfs, actors, romfs.pack(SHARED_PACK)),
        'bgmSettings': {k: stem(v) for k, v in sorted(bgm['BgmParams'].items())},
        'gameOptions': opts, 'engineDefaults': defaults(shared), 'components': components, 'areaActors': area_rows,
        'fogPresets': ranked(Counter({k: v for k, v in fog.items() if k})), 'scenes': scene_rows,
        'environmentPalettes': pal['environment'], 'fixedPalettes': pal['fixed'], 'weathers': pal['weather'], 'timeTables': pal['timeTable'],
        'eventCalls': calls, 'eventKeys': keys, 'animationCommands': commands, 'animationGraphs': dict(sorted(graphs.items())),
        'logicNodes': [{'system': s, 'node': n, 'uses': c, 'files': len(node_files[n])} for s in SYSTEMS for n, c in ranked(nodes).items() if system_of(n) == s and c >= 20],
        'hashNames': {str(h): {'name': n, 'source': src} for h, (n, src) in sorted(names.items())}}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--romfs'); ap.add_argument('--extract', required=True)
    ap.add_argument('--keys', default=str(REPO / 'data/key-name-recovery.json')); ap.add_argument('--out', default=str(REPO / 'data/presentation-systems.json'))
    a = ap.parse_args(argv)
    romfs = romfs_from(a.romfs)
    require_build(romfs)
    recovered = sorted(set(re.findall(r'"(OptionData\.\w+)"', Path(a.keys).read_text(encoding='utf8'))))
    data = build(romfs, a.extract, recovered)
    kabosune = ('Kabosune/oot-remake-modding', 'df9c4268eb29b29ef2f9cfd42ee64fdb73a7d498')
    source = lambda s, path, use: {'project': s[0], 'commit': s[1], 'path': path, 'usedFor': use}
    doc = {
        'build': '1.1.1', 'buildId': BUILD_ID, 'confidence': 'likely',
        'method': 'Read from a local 1.1.1 copy with tools/build_presentation_systems.py. Static files only: nothing was watched or heard in the running game.',
        'sources': [source(kabosune, 'docs/camera.md', 'camera numbers to compare with'), source(kabosune, 'docs/asb.md', 'what animation graphs contain; not reproduced'),
                    source(kabosune, 'docs/ragdoll-and-animation.md', 'ragdoll and voice calls in code; not reproduced'), source(kabosune, 'docs/structures.md', 'camera view in memory; not reproduced'),
                    source(('MagicBeanDev/Longshot', 'a2dc5385901812d183c4b7f0f9d48b295f17a510'), 'docs/user/graphics-and-controls.md', 'example of options that belong to a port, not to the game')],
        'layers': {
            'engineDefaults': 'files that apply everywhere (engineDefaults, cameraParameterSets, bgmSettings)',
            'sceneOverrides': 'what one scene or an area placed in it changes (scenes, areaActors, fogPresets)',
            'eventAndLogic': 'what event charts and logic switch for a while (eventCalls, eventKeys, logicNodes, the events and logic lists of the palettes)',
            'gameOptions': 'the player\'s own options, stored in option.sav',
            'portOptions': 'settings of recompiled PC ports, such as render resolution, upscaler, frame rate cap, HDR, field of view and camera speed. They are not in the game files and are not listed as game facts here'},
        'notCovered': NOT_COVERED, **data}
    text = dumps(doc, ('referenceChecks', 'cameraModes', 'cameraParameterSets', 'gameOptions', 'engineDefaults', 'components', 'areaActors', 'scenes', 'environmentPalettes', 'fixedPalettes',
                       'weathers', 'timeTables', 'eventCalls', 'animationCommands', 'logicNodes', 'hashNames'))
    Path(a.out).write_text(text, encoding='utf8', newline='\n')
    print(json.dumps({'summary': data['summary'], 'referenceChecks': data['referenceChecks'], 'bytes': len(text.encode())}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
