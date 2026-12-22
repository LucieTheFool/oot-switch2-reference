"""Build data/world-state.json: the world clock, what sets, reads and stops it, weather, water levels and
harmful rooms, from the maintainer's own 1.1.1 data files.

    python tools/build_world_state.py --romfs DIR [--out data/world-state.json]

The data files do not hold how the clock runs. Those facts (CLOCK) were read once from the 1.1.1 program and
checked against 33 local saves; they are written down here with the address they come from.
"""
import argparse, collections, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_event_graph as eg
import evfl
from romfs import byml, file_path, romfs_from
from world_common import BUILD_ID, REPO, is_mq, r3, sources, write

LIQUID = re.compile(r'(?i)waterplane|_lava_|lavadirty|poisonbog')
PALETTES = 'Pack/EnvPalette.pack.zs'
DAY = 86400
CITED = {181: 'clock notes: the frozen early clock is reproduced, its open trigger is answered here',
         188: 'reads and sets the clock in seconds; labels 06:00 to 18:00 as day, which is not the game\'s own split'}
# Phase numbers as the event question about the moon answers them.
MOON = ['full', 'waning gibbous, first night', 'last quarter', 'waning crescent', 'new', 'waxing crescent', 'first quarter', 'waxing gibbous']

CLOCK = {
    'unit': 'whole seconds of game time, 0 to 86399',
    'dayStarts': '06:00', 'nightStarts': '20:00',
    'keys': [
        {'hash': '0xEF10B80F', 'type': 'UInt64', 'holds': 'low 32 bits: seconds since midnight; high 32 bits: moon phase 0 to 7, one step per midnight'},
        {'hash': '0x3F8D9D86', 'type': 'UInt', 'holds': 'game minutes passed since the start of the file, counted from 360 (06:00); skipped time is included'},
        {'hash': '0x46920F1B', 'type': 'Float', 'holds': 'the seconds that go with those minutes, 0 to 59'}],
    'gates': [
        {'order': 1, 'when': {'node': 'quest:Meet_DekuTree', 'op': '==', 'value': 'Ready'}, 'clock': 'runs', 'note': 'the first quest has not begun'},
        {'order': 2, 'when': {'not': 'flag:HyruleField_ArriveEntrance'}, 'clock': 'stands at 06:00'},
        {'order': 3, 'when': 'flag:HrlField_HasEnteredFirstTime_Adult', 'clock': 'stands at 20:00'},
        {'order': 4, 'when': {'not': 'seen:Dm_HrlField_0020'}, 'clock': 'runs, but not past 15:00'},
        {'order': 5, 'when': None, 'clock': 'runs'}],
    'step': 'each update adds 2 times the frame time, cut to whole seconds; the unit of that frame time was not settled',
    'openStop': 'one more check in the same function skips the step; what it asks was not identified',
    'evidence': [
        {'what': 'keys written on save', 'at': ['main+0xBA6C40', 'main+0xBA6EE0']},
        {'what': 'keys read on load', 'at': ['main+0x3425090', 'main+0x345DEE0', 'main+0x345DF40']},
        {'what': 'step, gates 4 and 5, day and night', 'at': ['main+0x3CDF70']},
        {'what': 'gates 1 to 3 and the standing times', 'at': ['main+0x345C020', 'main+0x345C450']}],
    'saves': {'files': 33, 'pairsCompared': 27, 'pairsWhereBothKeysRoseByTheSameSeconds': 27, 'standingAt0600BeforeGate2': 3, 'runningAfterGate2': 30,
              'longestStandstillSeconds': 1960}}


class Story:
    """Charts and logic modules with the condition under which each step runs."""

    def __init__(self, romfs, key_names=()):
        keys = eg.Keys(romfs.byml('GameData/GameDataList.Product.110.byml.zs')['Data'])
        self.keys, self.events, self.quests = keys, eg.load_events(romfs), eg.load_quests(romfs)
        self.flows = eg.load_flows(romfs)[0]
        graphs, where, self.failed = eg.load_graphs(romfs)
        self.graphs, self.where = graphs, where
        modules = {n: d for n, d in graphs.items() if where[n] == 'Logic'}
        actors, groups = eg.placements(romfs)
        words = {s for f in self.flows.values() for e in f['events'] for s in eg.strings(e.get('params', {}))}
        words |= {p['value'] for d in graphs.values() for n in d['nodes'] for p in [*n['inputs'], *n['params']] if isinstance(p.get('value'), str)}
        keys.offer(sorted(words | set(key_names) | {'Step_' + q for q in self.quests} | {'HavePlayedEvent.' + e for e in self.events}), 'game file')
        self.graph = eg.Graph(keys, self.events, self.quests, modules)
        self.placed = eg.resolve_placements(actors, groups, modules)

    def steps(self, chart, wanted):
        """(entry, index, event, condition) of every step `wanted` accepts, once per entry point that leads to it."""
        flow = self.flows[chart]
        ways = eg.chart_ways(flow)
        for entry, start in sorted(flow['entries'].items()):
            if start == evfl.NONE: continue
            known = eg.guards(ways, start)
            for i in sorted(known):
                e = flow['events'][i]
                if not wanted(e): continue
                need = [eg.chart_question(self.graph, flow, q, a) for q, a in sorted(known[i].items()) if len(a) == 1 or a != {v for v, _ in flow['events'][q]['cases']}]
                loose = eg.open_branches(ways, known, i)
                if loose: need.append({'unknown': f'{len(loose)} more branches decide this, no single answer is needed'})
                yield entry, i, e, eg.every(need) if need else None

    def condition(self, name): return self.graph.flag(name)

    def nodes(self, wanted, only=None):
        for name in sorted(self.graphs):
            if only and self.where[name] != only: continue
            m = eg.Module(self.graph, name, self.graphs[name], self.placed.get(name))
            for i, n in enumerate(m.nodes):
                if wanted(n['name']): yield name, i, n, m


def clock_text(hour, minute=0): return f'{hour:02d}:{minute:02d}'
def is_night(seconds): return not 6 * 3600 <= seconds % DAY < 20 * 3600
def unpack(value):
    """(seconds since midnight, moon phase) of the saved clock."""
    return value & 0xffffffff, value >> 32


def value(n, name):
    p = eg.Module.given(n, name)
    return p.get('value') if p and 'from' not in p else None


def maps_of(romfs, graphs):
    """Which maps use a logic module, also through other modules."""
    out = collections.defaultdict(set)
    for f in romfs.files('Banc', '.bcett.byml.zs'):
        if is_mq(f): continue
        here = eg.stem(f).rpartition('_')[0]
        todo, seen = [eg.stem_logic(g.get('Logic', '')) for g in romfs.byml(f).get('AiGroups') or []], set()
        while todo:
            name = todo.pop()
            if name in seen or name not in graphs: continue
            seen.add(name); out[name].add(here)
            todo += [n['name'] for n in graphs[name]['nodes'] if n['module']]
    return {k: sorted(v) for k, v in out.items()}


def time_sets(story):
    calls = {'EventTrigger_SetTime': ('TimeHour', 'TimeMin', 'set'), 'Event_SetTimeForFlowchart': ('ToHour', 'ToMin', 'moves to'),
             'EventTrigger_RequestVisualOnlyTime': ('Hour', 'Min', 'looks only')}
    rows = []
    for chart in sorted(story.flows):
        for entry, i, e, when in story.steps(chart, lambda e: e.get('call') in calls):
            hour, minute, kind = calls[e['call']]
            p = e['params']
            row = {'chart': chart, 'entry': entry, 'step': i, 'kind': kind, 'time': clock_text(p[hour], p[minute]), 'when': when}
            if 'TransitionSec' in p: row['seconds'] = p['TransitionSec']
            if 'LerpTime' in p: row['seconds'] = p['LerpTime']
            rows.append(row)
    return rows


def time_checks(story, maps):
    rows = collections.Counter()
    for chart, flow in sorted(story.flows.items()):
        for e in flow['events']:
            p = e.get('params') or {}
            if e.get('call') == 'EventQueryIsCurrentTimeInSpecifiedTimeRange': rows['chart', chart, 'range', clock_text(p['StartTime']), clock_text(p['EndTme'])] += 1
            elif e.get('call') == 'EventQueryCheckTime': rows['chart', chart, f"compare-{p['CompareOparator']}", clock_text(p['Hour'], p['Minute']), None] += 1
            elif e.get('call') == 'EventQueryTimeDivision': rows['chart', chart, 'day-or-night', None, None] += 1
            elif e.get('call') == 'EventQueryGreetingTimeDivision': rows['chart', chart, 'greeting', None, None] += 1
    for name, i, n, m in story.nodes(lambda c: c in ('OperateIsInTimeRange', 'QueryIsCurrentTimeInSpecifiedTimeRange', 'HoldWmGetTimeDiv', 'QueryTimeDivision')):
        if name.startswith('EventWorldManagerController'): continue
        kind = 'logic' if story.where[name] == 'Logic' else 'ai'
        if n['name'] == 'OperateIsInTimeRange': key = ('range', clock_text(value(n, 'HourA'), value(n, 'MinA')), clock_text(value(n, 'HourC'), value(n, 'MinC')))
        elif n['name'].startswith('QueryIsCurrent'): key = ('range', clock_text(value(n, 'StartTime')), clock_text(value(n, 'EndTme')))
        else: key = ('day-or-night', None, None)
        rows[(kind, name, *key)] += 1
    return [{'by': by, 'name': name, 'kind': kind, 'from': a, 'to': b, 'count': c, **({'maps': maps.get(name, [])} if by == 'logic' else {})}
            for (by, name, kind, a, b), c in sorted(rows.items(), key=lambda x: str(x[0]))]


def time_stops(romfs, story):
    folder, running = 'Event/EventSetting/EventSettingComponentList/', []
    settings = {eg.stem(f): romfs.byml(f) for f in romfs.files(folder)}
    def function(name, depth=0):
        own = settings.get(name) or {}
        found = (own.get('Components') or {}).get('GameFunctionSetting')
        return found or (function(eg.stem(own['$parent']), depth + 1) if own.get('$parent') and depth < 8 else None)
    for name in sorted(settings):
        f = function(name)
        while f:
            data = romfs.byml(file_path(f))
            if 'IsWorldTimeStop' in data:
                if data['IsWorldTimeStop'] is False: running.append(name)
                break
            f = data.get('$parent')
    used = collections.Counter(e['setting'] for e in story.events.values())
    safety = {r['NameHash'] for r in romfs.byml(eg.table(romfs, 'GameSafetySetting')) if r.get('IsDisableTimeProgress')}
    quests = sorted(eg.stem(q['__RowId']) for q in romfs.byml(eg.table(romfs, 'Challenge')) if q.get('GameSafetySetting') and eg.murmur3(eg.stem(q['GameSafetySetting'])) in safety)
    return {'eventKindsThatKeepTheClockRunning': [{'setting': n, 'events': used[n]} for n in running], 'questsThatStopTheClock': quests}


def weather(romfs, story, maps):
    pack = {k: v for k, v in romfs.pack(PALETTES).items() if '/ResWeatherInfluenceParam/' in k}
    own = {k.rsplit('/', 1)[-1].split('.')[0]: byml(v) for k, v in pack.items()}
    names = {eg.murmur3(w): w for w in ('Invalid', 'Rain', 'Snow', 'Thunderstorm', 'Bluesky', 'Cloudy', 'Unique')}
    def full(n): return {**(full(eg.stem(own[n]['$parent'])) if own[n].get('$parent') else {}), **own[n]}
    text = lambda v: None if v is None else names.get(int(v), f'0x{int(v):08x}')
    kinds = []
    for n in sorted(own):
        d = full(n)
        kinds.append({'name': n, 'countsAsRain': d.get('IsRain'), 'effect': text(d.get('WeatherEffect')), 'palette': text(d.get('SelectTimePaletteType')),
                      'ownTimeTable': eg.stem(d.get('EnvPaletteTimeTable')) or None, 'fogDensity': d.get('FogDensity') and r3(d['FogDensity'])})
    changes = []
    for name, i, n, m in story.nodes(lambda c: c in ('HoldWmSetWeather', 'HoldWmSetWeatherDefault', 'ActorLogicWeatherPaletteChangeArea'), 'Logic'):
        area = n['name'].startswith('ActorLogic')
        when = eg.either(m.inputs(n, 'Logic_Delete' if area else 'BootUp'))
        if area: when = eg.negate(when) if when is not False else None
        row = {'by': 'area' if area else 'logic', 'name': name, 'maps': maps.get(name, []), 'weather': eg.stem(value(n, 'ResName' if area else 'WeatherResName')) or 'back to the map\'s own', 'when': when}
        if area: row['fullWithin'] = r3(value(n, 'RadiusForFullPower'))
        if when is False: row['note'] = 'never switched on in the files'
        changes.append(row)
    for chart in sorted(story.flows):
        for entry, i, e, when in story.steps(chart, lambda e: e.get('call') in ('Event_SetWeatherForFlowchart', 'Event_ResetWeatherForFlowchart')):
            changes.append({'by': 'chart', 'name': f'{chart}/{entry}', 'maps': [], 'weather': e['params'].get('Weather') or 'back to the map\'s own', 'when': when})
    changes = [json.loads(x) for x in dict.fromkeys(json.dumps(c) for c in changes)]
    used = {c['weather'] for c in changes}
    return {'numbers': ['clear', 'rain', 'snow', 'thunderstorm', 'cloudy'], 'kinds': [{**k, 'setByAFileHere': k['name'] in used} for k in kinds], 'changes': changes}


def starting_weather(romfs, story):
    """The weather each map's world file names, and the story conditions that replace it. $parent is followed."""
    worlds = {eg.stem(k): byml(v) for k, v in romfs.pack('Pack/Bootup.Nin_Ounce_NVN2.pack.zs').items() if 'WorldMgr/WorldParam/' in k}
    worlds.update({eg.stem(f): romfs.byml(f) for f in romfs.files('WorldMgr/WorldParam')})
    def full(n):
        if n not in worlds: return {}
        own = worlds[n]
        return {**(full(eg.stem(own['$parent'])) if own.get('$parent') else {}), **own}
    def world_of(own, depth=0):
        if own.get('WorldMgrName'): return eg.stem(own['WorldMgrName'])
        return world_of(romfs.byml(file_path(own['$parent'])), depth + 1) if own.get('$parent') and depth < 8 else None
    rows = []
    for f in romfs.files('Banc/GameBancParam'):
        if is_mq(f): continue
        world = world_of(romfs.byml(f))
        if not world: continue
        d = full(world).get('WeatherData') or {}
        rows.append({'map': eg.stem(f), 'world': world, 'weather': eg.stem(d.get('WeatherFileName')) or None,
                     'replacedBy': [{'when': story.condition(c['GameDataCondition']), 'weather': eg.stem(c['WeatherFileName'])} for c in d.get('WeatherWorldSetting') or []]})
    return sorted(rows, key=lambda r: r['map'])


def water(romfs):
    moving, shown = [], collections.defaultdict(list)
    for f in romfs.files('Banc', '.bcett.byml.zs'):
        if is_mq(f): continue
        name, root = eg.stem(f), romfs.byml(f)
        keys, members = {}, collections.defaultdict(list)
        for r in root.get('PlgGdTable') or []: keys[r['PlgGuid']] = (r['GameDataPath'].split('?')[-1], r['GameDataType'])
        for a in root.get('Actors') or []:
            if not LIQUID.search(a['Gyaml']): continue
            group = ((a.get('Phive') or {}).get('Placement') or {}).get('GroupGUID')
            if group: members[group].append(a)
            p = a.get('Presence')
            if p: shown[name, p['FlagName'], not p.get('IsNegation')].append(a)
        for g in (root.get('PhiveHeader') or {}).get('PlacementGroups') or []:
            if not members.get(g['GroupGUID']): continue
            d, key = g['TypeData'], keys.get(g['GroupGUID'], (None, None))
            heights = [r3(t['Trans'][1]) for t in d.get('Transforms') or []]
            speed = [r3(d['MoveSpeed'])] * len(heights) if 'MoveSpeed' in d else [r3(d[f'MoveSpeedTo{i}']) for i in range(len(heights))]
            moving.append({'map': name, 'key': key[0], 'keyType': key[1], 'heights': heights, 'speedTo': speed,
                           'objects': [{'id': str(a['Hash']), 'actor': a['Gyaml'], 'y': r3(a['Translate'][1])} for a in sorted(members[g['GroupGUID']], key=lambda a: a['Hash'])]})
    return (sorted(moving, key=lambda r: (r['map'], r['objects'][0]['id'])),
            [{'map': m, 'key': k, 'shownWhen': on, 'objects': len(v), 'heights': sorted({r3(a['Translate'][1]) for a in v}), 'actors': sorted({a['Gyaml'] for a in v})} for (m, k, on), v in sorted(shown.items())])


def key_changes(story, names):
    """Every step that writes one of these keys."""
    rows = []
    for chart in sorted(story.flows):
        for entry, i, e, when in story.steps(chart, lambda e: re.match('EventTriggerSetGameData(Bool|Int)$', e.get('call', '')) and str(e['params'].get('GameDataName')) in names):
            rows.append({'key': e['params']['GameDataName'], 'by': f'{chart}/{entry}', 'value': e['params'].get('Value'), 'when': when})
    for name, i, n, m in story.nodes(lambda c: c.startswith('TriggerGameDataSetBool')):
        key = value(n, 'GameDataNameBool')
        if key in names: rows.append({'key': key, 'by': name, 'value': n['name'].endswith('True'), 'when': eg.either(m.inputs(n, 'IsDrive'))})
    return sorted(rows, key=lambda r: (r['key'], r['by'], str(r['value'])))


def rooms(romfs):
    kinds = {k.rsplit('/', 1)[-1].split('.')[0]: byml(v) for k, v in romfs.pack('Pack/DungeonRoomEnvParam.pack.zs').items()}
    flags = {k: sorted(f for f, v in d.items() if f.startswith('Is') and v) for k, d in kinds.items()}
    out = []
    for f in romfs.files('Scene/Component/DungeonParam'):
        by = collections.defaultdict(list)
        if is_mq(f): continue
        for i, r in enumerate(romfs.byml(f).get('RoomParam') or []):
            if r.get('EnvParamFile'): by[eg.stem(r['EnvParamFile']), json.dumps(r.get('EnvConditionParam') or [])].append(i)
        for (kind, when), numbers in sorted(by.items()):
            out.append({'map': eg.stem(f), 'kind': kind, 'marks': flags.get(kind, []), 'rooms': numbers, 'condition': [c.get('GameDataCondition') for c in json.loads(when)]})
    return sorted(out, key=lambda r: (r['map'], r['kind']))


def player(romfs):
    pack = romfs.pack('Pack/Actor/Player_Adult.pack.zs')
    c = byml(pack['Component/ConditionParam/Player.game__component__ConditionParam.bgyml'])
    d = byml(pack['Life/DamageParameters/Player.game__life__DamageParameters.bgyml'])['InternalDamageParameters']
    return {'heat': {'startsAfterFrames': c['ScorchingEnvStartDelayFrame'], 'everyFrames': c['ScorchingEnvDamageInterval'], 'damage': d['ScorchingEnvDamageParameters']['Damage']},
            'underWater': {'startsAfterFrames': c['UnderWaterStartDelayFrame'], 'everyFrames': c['UnderWaterDamageInterval'], 'damage': None, 'reason': 'no damage value found next to the times'},
            'lava': {'safeFramesAfterHit': c['LavaInvincibleFrame'], 'damage': d['LavaDamageParameters']['Damage']},
            'poisonBog': {'safeFramesAfterHit': c['PoisonBogInvincibleFrame'], 'damage': None, 'reason': 'no damage value found next to the time'},
            'file': 'Player.game__component__ConditionParam (Player_Adult pack; the child pack holds no other one)'}


UNKNOWN = [
    {'what': 'Real length of a game day', 'why': 'The step is 2 x frame time. If one unit is 1/30 s a day lasts 24 minutes, if it is 1/60 s it lasts 12. Saves do not settle it: 9 of 27 pairs rose faster than 60 game seconds per second, which a song or a night in bed also does.', 'needs': 'timing in the game'},
    {'what': 'Whether the clock runs in menus, houses and dungeons', 'why': 'One check in the step function is not identified.', 'needs': 'the running game'},
    {'what': 'Which replacement wins when several conditions are true', 'why': 'The world files give a list. For Kakariko Village the story order only fits if the last one wins; that is inferred.', 'needs': 'reading the program or a test'},
    {'what': 'Random weather', 'why': 'No file here rolls dice for weather outside the fishing pond. The program was not searched for it.', 'needs': 'a search of the program'},
    {'what': 'Whether a time range includes its last hour', 'why': 'The comparison is in the program.', 'needs': 'reading the program or a test'},
    {'what': 'What CompareOparator 3 and 5 mean in time checks', 'why': 'The files hold the number only.', 'needs': 'reading the program'},
    {'what': 'Unit of the water speeds', 'why': 'The files give a number only; units per second is the likely reading.', 'needs': 'a test'},
    {'what': 'Who may ignore heat, and how long breath lasts with each item', 'why': 'Depends on what is worn; belongs to the equipment data.', 'needs': 'the equipment tables'}]


def build(romfs, key_names=()):
    story = Story(romfs, key_names)
    maps = maps_of(romfs, story.graphs)
    moving, shown = water(romfs)
    keys = {r['key'] for r in moving + shown if r['key']} | {'HyruleField_ArriveEntrance', 'HrlField_HasEnteredFirstTime_Adult'}
    start = starting_weather(romfs, story)
    keys |= {str(c['when']).split(':', 1)[-1] for r in start for c in r['replacedBy']}
    expressions = {}
    for k in sorted(keys):
        h = eg.murmur3(k)
        if h in story.keys.expressions:
            expressions[k] = eg.expression(story.keys.expressions[h], lambda x: story.graph.flag(story.keys.ref(int(x))), lambda x: story.keys.members.get(int(x), f'0x{int(x):08x}'))
    params = {eg.stem(f): romfs.byml(f) for f in romfs.files('Banc/GameBancParam') if not is_mq(f)}
    sets, checks, changes, hazards, sky = time_sets(story), time_checks(story, maps), key_changes(story, keys), rooms(romfs), weather(romfs, story, maps)
    named = {r['weather'] for r in start} | {c['weather'] for r in start for c in r['replacedBy']}
    for k in sky['kinds']: k['setByAFileHere'] = k['setByAFileHere'] or k['name'] in named
    return {
        'build': '1.1.1', 'buildId': BUILD_ID, 'confidence': 'likely', 'doc': 'docs/world-state.md',
        'method': "Read from the maintainer's own 1.1.1 data files with tools/build_world_state.py; `clock` was read from the program and checked against local saves. Nothing was tried in the running game.",
        'units': 'time: hh:mm of the game clock; heights and radii: game units, a height is that of the moving group, so use the difference between two of them; ids: unsigned 64-bit placement IDs as decimal text',
        'sources': sources(sorted(CITED), CITED),
        'counts': {'timeSets': len(sets), 'timeChecks': len(checks), 'weatherKinds': len(sky['kinds']), 'weatherChanges': len(sky['changes']), 'mapsWithWorldFile': len(start), 'mapsWithStartingWeather': sum(bool(r['weather']) for r in start), 'movingWater': len(moving), 'switchedWater': len(shown),
                   'switchedWaterObjects': sum(r['objects'] for r in shown), 'markedRooms': sum(len(r['rooms']) for r in hazards if r['marks']), 'keyChanges': len(changes)},
        'clock': {**CLOCK, 'moonPhases': MOON, 'songSkipsToNoonOrMidnight': sorted(k for k, v in params.items() if v.get('IsSunSongMakesMiddleTime'))},
        'timeStops': time_stops(romfs, story),
        'weatherNumbers': sky['numbers'], 'playerLimits': player(romfs), 'expressions': expressions,
        'timeSets': sets, 'timeChecks': checks, 'startingWeather': start, 'weatherKinds': sky['kinds'], 'weatherChanges': sky['changes'],
        'movingWater': moving, 'switchedWater': shown, 'keyChanges': changes, 'rooms': hazards, 'unknown': UNKNOWN}


def key_names():
    """Names the reference already knows for saved keys."""
    out = set()
    for f in sorted((REPO / 'data' / 'keys').glob('*.json')):
        data = json.loads(f.read_text(encoding='utf-8'))
        if isinstance(data, list): out |= {r['name'] for r in data if r.get('name')}
    return sorted(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--romfs'); ap.add_argument('--out', default=str(REPO / 'data' / 'world-state.json'))
    o = ap.parse_args(argv)
    data = build(romfs_from(o.romfs), key_names()); write(o.out, data)
    print(json.dumps(data['counts'], indent=1))


if __name__ == '__main__': main()
