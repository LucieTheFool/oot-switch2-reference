"""Build data/world-transitions.json from your own extracted 1.1.1 files.

  python tools/build_world_transitions.py --romfs DIR --community DIR [--out FILE]

DIR for --community holds the pinned files the source registry cites, as <owner>__<repo>/<path>.
They are only counted and compared; no value in the tables comes from them.
"""
import argparse, json
from collections import Counter, defaultdict
from pathlib import Path

import evfl
from romfs import romfs_from
from romfs_extract import require_build, yaw
from world_common import BUILD_ID, REPO, r3, sources, world, write

ENTRANCE = 'FieldAndDungeonEntranceEventRequestActor'
RESOURCE = 'Banc/BancBasedResource/'
ALT = '_Alternative'
CHANGE = 'EventReserveBancChange'
MAP_ARGS = ('NextBanc', 'ChildBanc', 'AdultBanc')


def era_of(m): return 'child' if m.endswith('_Child') else 'adult' if '_Adult' in m else 'any'


def floor_index(levels, y):
    """Index of the highest floor level at or below y; None below the lowest or without levels."""
    return max((i for i, level in enumerate(levels) if level <= y), default=None)


def start_positions(w, table, floors):
    rows = []
    for m, i, a in w.of('StartPos'):
        pos, name = a.get('Translate') or [0.0, 0.0, 0.0], a.get('Name', '')  # the files leave out a zero position
        stored = table.get(m, {}).get(name)
        lowest, levels = floors.get(m, (0, []))
        index = floor_index(levels, pos[1])
        rows.append({'map': m, 'name': name or None, 'id': str(i), 'pos': r3(pos), 'yaw': r3(yaw(a.get('Rotate'))),
                     'inTable': stored is not None and stored['Trans'] == pos, 'floor': None if index is None else lowest + index})
    return rows


def exits(w, table):
    """(exit objects with a destination, exit objects without one)."""
    groups = defaultdict(list)
    for m, logic, refs in w.groups:
        for i in refs: groups[m, i].append((logic, refs))
    rows, empty = [], []
    for m, i, a in w.of(ENTRANCE):
        p = a.get('Dynamic') or {}
        if 'NextStartPosName' not in p:
            empty.append({'map': m, 'id': str(i)}); continue
        areas, logics = set(), set()
        for logic, refs in groups[m, i]:
            logics.add(logic)
            entries = [x for x in refs if x in w.maps[m] and w.maps[m][x]['Gyaml'] == ENTRANCE]
            volumes = [x for x in refs if x in w.maps[m] and w.maps[m][x]['Gyaml'] == 'Area']
            if len(entries) == len(volumes) == 1: areas.update(volumes)
        to = {}
        for era, field in (('child', 'NextBancParamNameChild'), ('adult', 'NextBancParamNameAdult')):
            if era_of(m) not in (era, 'any'): continue
            dest = p[field]
            if dest not in table: raise ValueError(f'{m}/{i}: unknown destination map {dest}')
            to[era] = {'map': dest, 'startExists': p['NextStartPosName'] in table[dest]}
        flag = p.get('IsAlternativeGameDataBool')
        alt = to['adult']['map'] + ALT if 'adult' in to else None
        rows.append({'map': m, 'id': str(i), 'name': a.get('Name'), 'pos': r3(a['Translate']), 'yaw': r3(yaw(a.get('Rotate'))),
                     'start': p['NextStartPosName'], 'to': to,
                     'alternative': {'flag': flag, 'map': alt if alt in table else None, 'startExists': p['NextStartPosName'] in table[alt] if alt in table else None} if flag and alt else None,
                     'leaveEvent': p.get('FirstEventName'), 'arriveEvent': p.get('NextEventName'),
                     'firstVisit': {'flag': p['InitEventFlag'], 'event': p.get('InitEventName')} if p.get('InitEventFlag') else None,
                     'extra': {'flag': p['AddEventFlag'], 'event': p.get('AddEventName')} if p.get('AddEventFlag') else None,
                     'mayStartInAir': bool(p.get('IsChangableAirPos')), 'hiddenOnMap': bool(p.get('IsNoDisplayMapIcon')),
                     'triggerIds': [str(x) for x in sorted(areas)], 'logic': sorted(logics)})
    return rows, empty


def base(m): return m.removesuffix(ALT)


def pair(rows):
    """Adds `return` to each destination: how the other side leads back, judged by names only."""
    by_map = defaultdict(list)
    for r in rows: by_map[r['map']].append(r)
    for r in rows:
        for era, d in r['to'].items():
            back = [x for x in by_map[d['map']] if base(x['to'].get(era, {}).get('map', '')) == base(r['map'])]
            exact = [x for x in back if x['name'] == r['start'] and x['start'] == r['name']]
            if not d['startExists']: d['return'], d['returnId'] = 'start-missing', None
            elif exact: d['return'], d['returnId'] = 'pair', exact[0]['id']
            elif back: d['return'], d['returnId'] = 'other-name', None
            else: d['return'], d['returnId'] = 'one-way', None


def literal(v): return None if isinstance(v, dict) else v


def charts(romfs):
    """(file stem, flow) of every event chart, without the byte-identical update copies."""
    for f in romfs.files('Event/EventFlow', '.bfevfl.zs'):
        name = f.rsplit('/', 1)[-1][:-len('.bfevfl.zs')]
        if name.endswith('.110'): continue
        for flow in evfl.flows(romfs.read(f)): yield name, flow


def event_moves(flows, table):
    """Map changes asked for by event charts, and calls that pass a literal map to such a chart."""
    rows, warps = Counter(), Counter()
    for name, flow in flows:
        reach = evfl.reach(flow)
        for i, e in enumerate(flow['events']):
            p = e.get('params') or {}
            if e['type'] in ('action', 'query', 'switch') and e.get('actor') == 'Player_Event' and 'Warp' in e['call']: warps[e['call']] += 1
            direct = e['type'] == 'action' and e['call'] == CHANGE
            if not direct and not (e['type'] in ('subflow', 'callswitch') and any(isinstance(p.get(k), str) and p[k] for k in MAP_ARGS)): continue
            start = p.get('NextStartPos')
            for field in MAP_ARGS:
                if field not in p: continue
                dest, moved = literal(p[field]), any(x for x in p.get('NextPosition') or [] if not isinstance(x, dict))
                if dest is not None and dest not in table: raise ValueError(f'{name}: unknown destination map {dest}')
                s = literal(start) or None
                rows[json.dumps({
                    'flow': name, 'entries': sorted(reach.get(i, [])), 'kind': 'direct' if direct else 'passes-map',
                    'calls': None if direct else f'{e["flow"] or name}/{e["entry"]}', 'era': {'ChildBanc': 'child', 'AdultBanc': 'adult'}.get(field),
                    'map': dest, 'mapFrom': p[field]['argument'] if dest is None else None,
                    'start': s, 'startFrom': start['argument'] if isinstance(start, dict) else None,
                    'startExists': None if dest is None or s is None else s in table[dest],
                    'pos': r3(p['NextPosition']) if moved else None,
                    'arriveEvent': literal(p.get('BootEventName')) or None, 'itemWarp': literal(p.get('IsItemWarp'))})] += 1
    return [{**json.loads(k), 'steps': n} for k, n in sorted(rows.items())], dict(sorted(warps.items()))


def distance(a, b): return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


def holes(w):
    """Grotto entries and exits inside one map. The two halves are matched by distance (inferred)."""
    halves = defaultdict(lambda: {'Entry': [], 'Exit': []})
    for m, i, a in w.of('EventRequestActor'):
        event = (a.get('Dynamic') or {}).get('RequestEventName', '')
        if not event.startswith(('HidingHole_Entry_', 'HidingHole_Exit_')): continue
        side = event.split('_')[1]
        target = 'HidingHole_HoleEntrance' if side == 'Entry' else 'HidingHole_HoleExit'
        anchors = [x['Translate'] for x in w.linked(m, a)[0] if x['Gyaml'] == 'DestinationAnchor' and x.get('Name') == target]
        if len(anchors) != 1: raise ValueError(f'{m}/{i}: {len(anchors)} arrival anchors')
        halves[m][side].append((i, a['Translate'], anchors[0], event))
    rows = []
    for m, h in sorted(halves.items()):
        left = dict((x[0], x) for x in h['Exit'])
        for i, pos, arrive, event in h['Entry']:
            gap, j = min((distance(x[1], arrive) + distance(x[2], pos), k) for k, x in left.items())
            out = left.pop(j)
            rows.append({'map': m, 'entryId': str(i), 'exitId': str(j), 'entryPos': r3(pos), 'arriveInside': r3(arrive), 'exitPos': r3(out[1]),
                         'arriveOutside': r3(out[2]), 'exitEvent': out[3], 'pairGap': round(gap, 1)})
        if left: raise ValueError(f'{m}: grotto exits without an entry')
    return rows


def preloads(romfs, table):
    """Neighbour maps each map loads early, and the flag that swaps in another version."""
    out = {}
    for m in table:
        units = romfs.byml(f'Banc/GameBancParam/{m}.game__banc__GameBancParam.bgyml').get('OptimizeChangeBancUnits') or []
        out[m] = [{'map': u['BancParamName'], 'radius': r3(u['LoadRadius']) if 'LoadRadius' in u else None, 'alternativeFlag': u.get('AlternativeGameData') or None} for u in units]
    return out


def compare(folder, w, starts, exit_rows, rooms, hole_rows, table):
    """Counts only: how the community lists relate to the tables above."""
    load = lambda rel: json.loads((Path(folder) / rel).read_text(encoding='utf-8'))
    slop = 'PracticeROM__sloperina/data/'
    old = [(m, x['name'], tuple(x['pos'])) for m, v in load('tustin2121__OoT26-docs/src/data/1.0.0/spawns.json').items() for x in v]
    old = {(m, None if n == '(unnamed)' else n, p) for m, n, p in old}
    unique = {(s['map'], s['name'], tuple(s['pos'])) for s in starts}
    named = {(m, n) for m, v in table.items() for n in v}
    listed_exits = {str(x['hash']): x['to'] for v in load(slop + 'exits.json')['maps'].values() for x in v}
    areas = set(listed_exits)
    adult = [(r['to']['adult']['map'], listed_exits[i]) for r in exit_rows if list(r['to']) == ['adult'] for i in r['triggerIds'] if i in areas]
    used = {i for r in exit_rows for i in r['triggerIds']}
    warp = load(slop + 'warps.json')['spawns']
    listed = {(m, x[0]) for m, v in warp.items() for x in v}
    places = [(m, x) for m, v in load(slop + 'places.json')['maps'].items() for x in v]
    centre = lambda m, x: dict(enumerate(rooms.get(m) or [])).get(x['n'])
    same = sum(1 for m, x in places if x['kind'] == 'room' and centre(m, x) and distance(centre(m, x), x['pos']) < 0.02)
    inside = defaultdict(list)
    for h in hole_rows: inside[h['map']] += [h['entryPos'], h['arriveInside'], h['exitPos'], h['arriveOutside']]
    grottos = [(m, x) for m, x in places if x['kind'] == 'grotto']
    kinds = Counter(x['kind'] for _, x in places)
    return {
        'startRecords': {'community': len(old), 'placed': len(starts), 'distinctNameAndPosition': len(unique), 'same': len(old & unique), 'communityOnly': len(old - unique),
                         'placedOnly': sorted(f'{m}/{n}' for m, n, _ in unique - old), 'tableNames': len(named)},
        'exits': {'community': len(areas), 'exitObjects': len(exit_rows), 'triggersMatched': len(areas & used), 'communityOnly': len(areas - used),
                  'adultMapExitsListed': len(adult), 'ofThoseListedWithAnotherMap': sum(a != b for a, b in adult),
                  'withoutSingleTrigger': [f'{r["map"]}/{r["id"]}' for r in exit_rows if not r['triggerIds']]},
        'warpNames': {'community': len(listed), 'inTable': len(listed & named), 'notInTable': sorted(f'{m}/{n}' for m, n in listed - named)},
        'places': {'community': len(places), 'rooms': kinds['room'], 'roomsSameCentre': same, 'roomsInMapData': sum(map(len, rooms.values())),
                   'roomsInMapDataWithCentre': sum(1 for v in rooms.values() for x in v if x),
                   'grottos': kinds['grotto'], 'grottosNearAHole': sum(any(distance(p, x['pos']) < 15 for p in inside[m]) for m, x in grottos),
                   'interiors': kinds['interior']}}


CITED = {76: 'scene index of 1.0.0: already compared in data/remake-extract.json, no difference in the exit objects', 77: 'start records of 1.0.0: compared by map, name and position',
         98: 'reads a places file made at build time; it holds no place data itself, so nothing could be compared', 168: 'exit volumes: compared by placement ID', 174: 'places: counted by kind, rooms compared by centre',
         179: 'warp names: compared with the start table'}


def build(romfs, community):
    table = romfs.byml(RESOURCE + 'StartPos.byml.zs')
    w = world(romfs)
    if set(table) != set(w.maps): raise ValueError('start table and placement files name different maps')
    params = romfs.byml(RESOURCE + 'MapParam.byml.zs')
    floors = {m: (v['MinFloor'], [f['TransY'] for f in v['Floor']]) for m, v in params.items() if v.get('Floor')}
    rooms = {m: [x.get('CenterTrans') for x in v['Room']] for m, v in params.items() if v.get('Room')}
    starts = start_positions(w, table, floors)
    exit_rows, empty = exits(w, table); pair(exit_rows)
    moves, warps = event_moves(charts(romfs), table)
    hole_rows, near = holes(w), preloads(romfs, table)
    areas = {b['id']: b['areaIndex'] for b in json.loads((REPO / 'data' / 'areas.json').read_text(encoding='utf-8'))['bancStages']}
    edges = [(r, e, d) for r in exit_rows for e, d in r['to'].items()]
    return {
        'build': '1.1.1', 'buildId': BUILD_ID, 'confidence': 'likely', 'doc': 'docs/world-transitions.md',
        'method': "Read from the maintainer's own 1.1.1 data files with tools/build_world_transitions.py. Static only: no exit, start or warp was tried in the game.",
        'units': 'pos: game units, [x, y, z] with y up; yaw: radians around y; id: unsigned 64-bit placement ID as decimal text',
        'sources': sources(sorted(CITED), CITED),
        'counts': {'maps': len(table), 'startPositions': len(starts), 'exits': len(exit_rows), 'exitsWithoutDestination': len(empty), 'edges': len(edges),
                   'edgesByReturn': dict(sorted(Counter(d['return'] for _, _, d in edges).items())), 'eventMoves': len(moves),
                   'grottoPairs': len(hole_rows), 'placedWarpObjects': {k: sum(1 for _ in w.of(k)) for k in ('ForbidSetWarpPointArea', 'Obj_DeathMtCrater_WarpPoint_A_01', 'Obj_WarpPoint_A_01', 'WarpSafePosAnchor')}, 'playerWarpSteps': warps, 'masterQuestFilesExcluded': len(w.excluded)},
        'comparison': compare(community, w, starts, exit_rows, rooms, hole_rows, table),
        'unresolved': [{'map': r['map'], 'id': r['id'], 'era': e, 'toMap': d['map'], 'start': r['start'], 'reason': 'the destination map has no start position with this name'}
                       for r, e, d in edges if not d['startExists']],
        'maps': [{'id': m, 'era': era_of(m), 'areaIndex': areas.get(m), 'preloads': near[m]} for m in sorted(table)],
        'exits': exit_rows, 'exitsWithoutDestination': empty, 'eventMoves': moves, 'grottos': hole_rows, 'startPositions': starts}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--romfs'); ap.add_argument('--community', required=True); ap.add_argument('--out', default=str(REPO / 'data' / 'world-transitions.json'))
    o = ap.parse_args(argv)
    romfs = romfs_from(o.romfs); require_build(romfs)
    data = build(romfs, o.community); write(o.out, data)
    print(json.dumps({'counts': data['counts'], 'comparison': data['comparison'], 'unresolved': len(data['unresolved'])}, indent=1))


if __name__ == '__main__': main()
