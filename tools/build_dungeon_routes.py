"""Build data/dungeon-routes.json: rooms, doors, locks, keys and puzzle conditions of the 12 dungeons, and how the
key counts compare with two community randomizer projects.

  python tools/build_dungeon_routes.py --romfs DIR --sources DIR [--out data/dungeon-routes.json]

--romfs is your own extracted 1.1.1 romfs. --sources holds hiKareeem__Clawshot and ootrando__ootrr at the commits in
COMMUNITY. Both are only read. Rules and limits: docs/dungeon-routes.md. The result is the same on every run.
"""
import argparse
import json
import math
import re
import sys
import tomllib
from collections import Counter, defaultdict
from pathlib import Path

import ainb
import dungeon_graph as dg
import dungeon_rules as dr
from build_event_graph import Graph, Keys, leaves
from romfs import romfs_from
from romfs_extract import BUILD, REPO, murmur3, require_build

BUILD_ID = 'E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348'
KEY_LIST = 'GameData/GameDataList.Product.110.byml.zs'
COMMUNITY = {'clawshot': {'repo': 'hiKareeem/Clawshot', 'commit': 'ae01d560dead9568befd1420af9fcf229ecf2361', 'path': 'src/clawshot/data/world'},
             'ootrr': {'repo': 'ootrando/ootrr', 'commit': 'ac51690817cffe63d3fb201b8ed88cdb935753e0', 'path': 'data/logic/World'}}
# stage: (region id in logic.json, Clawshot file, ootrr file)
DUNGEONS = {'InsideTheDekuTree': ('Great Deku Tree', 'deku_tree', 'Deku Tree'), 'DodongoCavern': ("Dodongo's Cavern", 'dodongos_cavern', 'Dodongos Cavern'),
            'InsideJabuJabuBelly': ("Lord Jabu-Jabu's Belly", 'jabu_jabus_belly', 'Jabu Jabus Belly'), 'ForestTemple': ('Forest Temple', 'forest_temple', 'Forest Temple'),
            'FireTemple': ('Fire Temple', 'fire_temple', 'Fire Temple'), 'WaterTemple': ('Water Temple', 'water_temple', 'Water Temple'),
            'ShadowTemple': ('Shadow Temple', 'shadow_temple', 'Shadow Temple'), 'SpiritTemple': ('Spirit Temple', 'spirit_temple', 'Spirit Temple'),
            'BottomOfTheWell': ('Bottom of the Well', 'bottom_of_the_well', 'Bottom of the Well'), 'IceCavern': ('Ice Cavern', 'ice_cavern', 'Ice Cavern'),
            'GerudoTrainingGround': ('Gerudo Training Ground', 'gerudo_training_ground', 'Gerudo Training Ground'), 'InsideGanonCastle': ("Ganon's Castle", 'ganons_castle', 'Ganons Castle')}
# Settled by hand, each with its reason. `up` is a shaft that is also a way up.
DOOR_BY_HAND = {'FireTemple': {'plus': 4, 'minus': 21, 'why': 'No entrance volume within 20 units. Room 21 has one other door, to room 1; the nearest volume on the far side is of room 4, and both community projects put two locks in a row between those rooms.'}}
# A cage right behind a door, so that the door leads only to the front of the room: door, side it bars, cage.
CAGE_BY_HAND = {'FireTemple': {'door': '5923354705395834169', 'side': 'plus', 'cage': '7686643401242953219', 'flag': 'Npc_Goron_010_ShutterisOpen', 'why': 'The cage stands across room 17, 8.6 units behind this door. Its hammer switch and the Boss Key chest are on the far side.'}}
# Why the community asks for more keys than the files show for a room. Checked one by one; none of it was tried in game.
CAUSES = {('ForestTemple', 14): 'The projects differ (1 and 5). The files show an unbarred door from room 2; how high it lies was not read.',
          ('ForestTemple', 24): 'The files show unbarred doors from room 2 through 14 to 24; how high they lie was not read.',
          ('FireTemple', 11): 'Fire walls and one lock divide room 10, which is a single room in the files.', ('FireTemple', 13): 'Fire walls and one lock divide room 10, which is a single room in the files.',
          ('WaterTemple', 4): 'Open to room 0 in the files. The water level, which is not read as a barrier, may explain it.', ('WaterTemple', 20): 'Open to room 0 in the files. The water level, which is not read as a barrier, may explain it.',
          **{('ShadowTemple', r): 'Shaft room 27 joins rooms 6 and 17 past three locks. The projects come from the other side; whether the shaft can be used from room 6 is not known. Without that opening the files give exactly 4 keys.' for r in (17, 20, 21)},
          **{('SpiritTemple', r): 'The files open the way behind the first lock by a switch in room 7. Which half of the temple reaches it, and with what, was not read.' for r in (7, 33)},
          **{('SpiritTemple', r): 'Rests on an opening between rooms 7 and 30 that is 4.6 units high and not in the neighbour list, so it may not be a way. Without it the files give 2 to 5 keys, which fits.' for r in (29, 31)},
          ('BottomOfTheWell', 4): 'Next to its locked door the room also has an open way from room 9 below. Whether one can climb it is not known. Without that opening the files give 1 to 2 keys, which fits.',
          ('GerudoTrainingGround', 8): 'The maze with all its locks is one room in the files, so rooms cannot show the count.'}
UP = {('FireTemple', 5, 4): 'both community projects go from the elevator room up to the boulder maze',
      ('FireTemple', 12, 24): 'both community projects go up from the Flare Dancer room'}


def scene(romfs, stage):
    actors, groups = {}, []
    for f in romfs.files('Banc', '.bcett.byml.zs'):
        if f.rsplit('/', 1)[-1].split('.')[0] in (stage + '_Static', stage + '_Dynamic'):
            root = romfs.byml(f)
            actors.update({a['Hash']: a for a in root.get('Actors') or []})
            groups += root.get('AiGroups') or []
    return actors, groups


def room_of(a, by_node): return dg.dynamic(a).get('DefaultDungeonRoomIndex', by_node.get(a['Hash']))


def parts(rooms, edges):
    left, out = set(rooms), []
    while left:
        got = dg.reach([e for a, b, *_ in edges for e in ((a, b, None, False), (b, a, None, False))], {min(left)}, ())
        out.append(sorted(got)); left -= got
    return out


# ---- community side

def community(sources):
    """{project: {stage: {'checks': {placement id: keys}, 'regions': {name: (keys, ids)}, 'exits': [(from, to)]}}}"""
    claw, oot = sources / 'hiKareeem__Clawshot/src/clawshot/data', sources / 'ootrando__ootrr/data'
    toml = lambda p: tomllib.loads(p.read_text(encoding='utf-8'))
    changes = [toml(p) for p in [claw / 'world/remake.toml', *sorted((claw / 'world/remake').glob('*.toml'))]]
    counts = {k: v['count'] for c in changes for k, v in (c.get('key_counts') or {}).items()}
    ids = {'clawshot': {x['name']: [x['id']] for x in toml(claw / 'locations.toml')['location']},
           'ootrr': {x['name']: [r['hash'] for r in x.get('refs') or []] for x in json.loads((oot / 'locations.json').read_text(encoding='utf-8'))['locations']}}
    out = {'clawshot': {}, 'ootrr': {}}
    for stage, (_, c, o) in DUNGEONS.items():
        cap = counts.get(f'Small Key ({o})', 99)
        for project, regions in (('clawshot', dr.clawshot_regions(toml(claw / f'world/{c}.toml'), changes)), ('ootrr', dr.ootrr_regions((oot / f'logic/World/{o}.json').read_text(encoding='utf-8')))):
            out[project][stage] = compiled(regions, ids[project], cap if project == 'clawshot' else 99)
    return out


def compiled(regions, ids, cap=99):
    n = 0
    for r in regions.values():
        for kind in ('exits', 'locations'):
            r[kind] = {k: dr.parse(v) for k, v in r[kind].items()}; n += len(r[kind])
    need = dr.spread(regions, [next(iter(regions))], cap)
    checks = {}
    for name, r in regions.items():
        for k, rule in r['locations'].items():
            keys = max(need.get(name, 10 ** 6), dr.keys_needed(rule, need, cap))
            if keys < 10 ** 6:
                for i in ids.get(k, []): checks[i] = min(keys, checks.get(i, keys))
    return {'rules': n, 'checks': checks, 'regions': {k: (need.get(k), sorted({i for x in r['locations'] for i in ids.get(x, [])})) for k, r in regions.items()},
            'exits': [(a, b) for a, r in regions.items() for b, rule in r['exits'].items() if b in regions and rule is not False]}


# ---- the game's own list of neighbouring rooms

NEIGHBOURS = 'Game/AdjacentRoomsInfo'


def neighbours(romfs, stage):
    """(pairs of rooms, groups as stated) from the neighbour list, or None when this copy has no such file."""
    name = f'{NEIGHBOURS}/{stage}.game__AdjacentRoomsInfo.bgyml'
    if not (romfs.root / name).is_file(): return None
    d = romfs.byml(name)
    return ({(int(r['From']), int(q)) for r in d['AdjacentRoomsInfo'] for q in r['To']}, {int(r['From']): {int(q) for q in r['To']} for r in d['ConnectedRoomInfo']})


def compare_neighbours(listed, doors, ways, rooms, edges, world):
    """The list against the doors and ways found here. Being on the list is not taken as proof of a passable way:
    `roomKeys` here is a second answer that assumes it, both ways, for pairs with neither a door nor a way."""
    if listed is None: return None, []
    directed, groups = listed
    pairs = {tuple(sorted(p)) for p in directed}
    door, way = defaultdict(list), {tuple(sorted((w['from'], w['to']))) for w in ways}
    for d in doors:
        a, b = d['rooms'].values()
        if None not in (a, b) and a != b: door[min(a, b), max(a, b)].append(d['id'])
    extra = sorted(p for p in pairs if p not in way and p not in door)
    more = edges + [e for a, b in extra for e in ((a, b, None, False), (b, a, None, False))]
    states = dg.orders(more, [0], world)
    closed = {r: set(p) for p in parts({r for q in pairs for r in q}, [(a, b, None, False) for a, b in pairs]) for r in p}
    return {'pairs': len(pairs), 'sameAsWay': len(pairs & way), 'alsoDoor': [{'rooms': list(p), 'doors': door[p]} for p in sorted(pairs & set(door))],
            'onlyListed': [list(p) for p in extra], 'waysNotListed': [list(p) for p in sorted(way - pairs)], 'bothDirections': all((b, a) in directed for a, b in directed),
            'groupsDiffer': [{'room': r, 'stated': sorted(g), 'fromPairs': sorted(closed.get(r, ()))} for r, g in sorted(groups.items()) if g != closed.get(r)],
            'parts': parts({*rooms, *(r for p in extra for r in p)}, more), 'roomKeys': [{'room': r, 'fewest': a, 'enough': b} for r, (a, b) in dg.key_needs(states).items()]}, states


# ---- one dungeon

def used_flags(conditions, setters):
    """Every save flag the conditions name, and the flags behind those."""
    todo, out = [n for c in conditions for n in flags_in(c)], {}
    while todo:
        f = todo.pop()
        if f in out: continue
        out[f] = setters.get(f, [])
        todo += [n for s in out[f] for n in flags_in(s['when'])]
    return out


def flags_in(c): return [str(x['node'])[5:] for x in leaves(c) if str(x.get('node', '')).startswith('flag:')]


def dungeon(stage, actors, groups, reader, keys, reset, listed, room_list, charts, theirs, listed_rooms=None):
    x = dg.read(actors, groups, reader, lambda n: keys.kind(n) is not None)
    by_node = {a['Hash']: r for a, _, _, _, r in x['nodes']}
    objects = [(dg.dynamic(a)['DefaultDungeonRoomIndex'], dg.place(a)) for a in actors.values() if 'DefaultDungeonRoomIndex' in dg.dynamic(a) and not re.search('Door|Shutter', a['Gyaml'])]
    hand = DOOR_BY_HAND.get(stage)
    for d in x['doors']:
        if hand and d['lock'] and d['how'] is None:
            d.update(rooms={'plus': hand['plus'], 'minus': hand['minus']}, how='by hand', why=hand['why'])
        if d['lock']: d['lock']['reset'] = reset.get(murmur3(d['lock']['openFlag']))
        if d['how'] is None and d['ownRoom'] is not None:
            seen = [dg.side_objects(actors[int(d['id'])], objects, s) for s in ('plus', 'minus')]
            if d['ownRoom'] in seen and not set(seen) - {d['ownRoom'], None}: d.update(rooms={'plus': d['ownRoom'], 'minus': d['ownRoom']}, how='inside one room')
    if stage in CAGE_BY_HAND:
        h = CAGE_BY_HAND[stage]
        for d in x['doors']:
            if d['id'] == h['door']: d['barred'][h['side']] = {'not': 'flag:' + h['flag']}; d['cage'] = {k: h[k] for k in ('side', 'cage', 'why')}
    ways = []
    for kind, (a, va), (b, vb) in x['passages']:
        up = UP.get((stage, a, b)) if kind == 'shaft' else None
        ways.append({'kind': kind, 'from': a, 'to': b, 'bothWays': kind == 'open' or bool(up), 'rise': round(dg.place(vb)[1] - dg.place(va)[1], 1), 'volumes': [str(va['Hash']), str(vb['Hash'])], **({'why': up} if up else {})})
    edges, locks = dg.edges_of(x['doors'], [(w['from'], w['to'], w['bothWays']) for w in ways])
    items = {'small': [], 'boss': []}
    chests = []
    for a in sorted(actors.values(), key=lambda a: a['Hash']):
        kind = dg.KEY_ITEMS.get(a['Gyaml']) or dg.KEY_ITEMS.get((dg.dynamic(a).get('Drop__DropActor')))
        if kind: items[kind].append({'id': str(a['Hash']), 'actor': a['Gyaml'], 'room': room_of(a, by_node)})
    for a, n, i, f, room in x['nodes']:
        if n['name'] != 'ActorLogicTreasureBox': continue
        c = {out: dg.limited(f.asked(i, key)) for out, key in (('appears', 'isSpawnAct'), ('exists', 'Logic_Create'), ('unlocked', 'Unlock')) if f.given(n, key) and 'from' in f.given(n, key)}
        c = {k: v for k, v in c.items() if not isinstance(v, bool)}
        if c: chests.append({'id': str(a['Hash']), 'room': room_of(a, by_node), **c})
    chests.sort(key=lambda c: int(c['id']))
    everything = [c for d in x['doors'] for c in d['barred'].values()] + [g['open'] for g in x['gates']] + [v for c in chests for k, v in c.items() if k not in ('id', 'room')]
    flags, events = {}, {}
    todo = list(everything)
    while todo:  # event starters behind the conditions, and the flags behind those
        found = used_flags(todo, x['setters'])
        todo = []
        for l in leaves({'all': [*everything, *(r['when'] for rows in found.values() for r in rows), *(e['when'] for e in events.values())]}):
            if l.get('id') in x['starters'] and l['id'] not in events: events[l['id']] = x['starters'][l['id']]; todo.append(events[l['id']]['when'])
        everything = [*everything, *todo]
    for name, rows in sorted(used_flags(everything, x['setters']).items()):
        flags[name] = {'setWhen': rows, **({'charts': charts[name]} if not rows and charts.get(name) else {})}
    drives = defaultdict(set)
    def note(c, what):
        for l in leaves(c):
            if 'id' in l: drives[l['id']].add(what)
    for d in x['doors']:
        for c in d['barred'].values(): note(c, 'door:' + d['id'])
    for g in x['gates']: note(g['open'], 'gate:' + g['id'])
    for c in chests:
        for k, v in c.items():
            if k not in ('id', 'room'): note(v, 'chest:' + c['id'])
    for name, rows in x['setters'].items():
        for r in rows: note(r['when'], 'flag:' + name)
    for i, e in x['starters'].items(): note(e['when'], f"event:{e['event']}" if e['event'] else 'starter:' + i)
    special = {d['id'] for d in x['doors']} | {g['id'] for g in x['gates']} | {c['id'] for c in chests}
    for a, conditions in x['moves']:
        if str(a['Hash']) not in special:
            for c in conditions: note(c, 'object:' + a['Gyaml'])
    noded = {str(a['Hash']) for a, *_ in x['nodes']}
    switches = [{'id': i, 'actor': actors[int(i)]['Gyaml'], 'room': room_of(actors[int(i)], by_node), 'drives': sorted(drives.get(i, ())), **({} if i in noded else {'why': 'no logic node'})} for i in sorted(listed, key=int)]
    # routes
    small = [d for d in x['doors'] if d['lock'] and d['lock']['key'] == 'small']
    joined = parts([r for r, _ in x['volumes']], edges)
    where = {str(h): r for h, a in actors.items() if (r := room_of(a, by_node)) is not None}
    world = dg.World({n: [r['when'] for r in f['setWhen']] for n, f in flags.items() if f['setWhen']}, {i: e['when'] for i, e in events.items()}, where)
    states = dg.orders(edges, [0], world)
    need = dg.key_needs(states)
    placed = [k['room'] for k in items['small']]
    can = stuck = why = None
    if not small: why = 'no small-key lock'
    elif len(locks) < len(small): why = 'locks inside one room are not on the map of rooms'
    elif any(r not in need for r in placed): why = 'a key lies in a room that is not joined to the entrance'
    else: can, stuck = dg.collect(states, len(locks), Counter(placed))
    near, near_states = compare_neighbours(listed_rooms, x['doors'], ways, [r for r, _ in x['volumes']], edges, world)
    near_need = {r['room']: (r['fewest'], r['enough']) for r in near['roomKeys']} if near else {}
    if near:
        full = small and len(locks) == len(small) and all(r in near_need for r in placed)
        near['lockOrder'] = dict(zip(('allCanBeOpened', 'canGetStuck'), dg.collect(near_states, len(locks), Counter(placed)) if full else (None, None)))
        near['newlyJoined'] = sorted(set(near_need) - set(need))
    checks, joins = [], []
    ids = sorted({i for p in theirs.values() for i in p['checks'] if i in where}, key=int)
    for i in ids:
        r = where[i]; low, high = need.get(r, (None, None))
        row = {'id': i, 'room': r, 'files': [low, high] if low is not None else None, **{p: v['checks'].get(i) for p, v in theirs.items()}}
        row['result'] = verdict(row, theirs)
        if near:
            row['filesWithNeighbours'] = list(near_need[r]) if r in near_need else None
            row['resultWithNeighbours'] = verdict({**row, 'files': row['filesWithNeighbours']}, theirs)
        if row['result'].startswith('community '): row['cause'] = CAUSES.get((stage, r))
        checks.append(row)
    part = {r: n for n, p in enumerate(joined) for r in p}
    for p, v in theirs.items():
        for a, b in v['exits']:
            ra, rb = ([sorted({where[i] for i in v['regions'][q][1] if i in where}) for q in (a, b)])
            pa, pb = ({part[r] for r in q if r in part} for q in (ra, rb))
            if len(pa) == len(pb) == 1 and pa != pb: joins.append({'project': p, 'parts': [min(pa), min(pb)], 'rooms': [ra, rb]})
    entrances = {}
    for a in sorted(actors.values(), key=lambda a: a['Hash']):
        name = str(a.get('Name') or '')
        if a['Gyaml'] == 'StartPos' and (name == stage or re.search('Entrance|_From|Side$', name)):
            d, r = min((math.dist(dg.place(v), dg.place(a)), r) for r, v in x['volumes'])
            if d <= 10: entrances.setdefault(r, set()).add(name)
    entrances = [{'room': r, 'startNames': sorted(n)} for r, n in sorted(entrances.items())]
    known = {r for r, _ in x['volumes']}
    values = {k: f'DungeonInfo.{stage}.{k}' for k in ('SmallKeyNum', 'SmallKeyTotalNum', 'IsGetSmallKeyOnce', 'IsGetBossKey') if keys.kind(f'DungeonInfo.{stage}.{k}')}
    both = [d for d in x['doors'] if None not in d['rooms'].values()]
    read = lambda c: not any('unknown' in l for l in leaves(c))
    coverage = {'rooms': len(room_list), 'roomsWithEntrance': len(known), 'roomsJoinedToEntrance': len(need), 'parts': len(joined), 'doors': len(x['doors']), 'doorsBothSides': len(both),
                'doorsConditionRead': sum(all(read(c) for c in d['barred'].values()) for d in x['doors']), 'smallKeys': len(items['small']), 'smallLocks': len(small), 'smallLocksPlaced': len(locks),
                'bossKeys': len(items['boss']), 'bossLocks': sum(bool(d['lock'] and d['lock']['key'] == 'boss') for d in x['doors']), 'gates': len(x['gates']), 'locksInsideOneRoom': sum(bool(d['lock'] and d['how'] == 'inside one room') for d in x['doors']),
                'switches': len(switches), 'switchesWithEffect': sum(bool(s['drives']) for s in switches), 'flags': len(flags), 'flagsWithSetter': sum(bool(f['setWhen'] or f.get('charts')) for f in flags.values()),
                'rulesRead': {p: v['rules'] for p, v in theirs.items()}, 'checksCompared': sum(c['result'] not in ('room not joined', 'no number') for c in checks), 'checks': len(checks), 'results': dict(sorted(Counter(c['result'] for c in checks).items()))}
    if near: coverage.update(roomsJoinedWithNeighbours=len(near_need), partsWithNeighbours=len(near['parts']), resultsWithNeighbours=dict(sorted(Counter(c['resultWithNeighbours'] for c in checks).items())))
    for d in x['doors']: d.pop('moduleRoom')
    return {'stage': stage, 'logicRegion': DUNGEONS[stage][0], 'coverage': coverage, 'entrances': entrances, 'saveValues': values, 'parts': joined, 'keys': items,
            'lockOrder': {'allCanBeOpened': can, 'canGetStuck': stuck, **({'why': why} if why else {})},
            'roomKeys': [{'room': r, 'fewest': a, 'enough': b} for r, (a, b) in need.items()],
            'doors': x['doors'], 'ways': sorted(ways, key=lambda w: (w['from'], w['to'], w['volumes'])), 'gates': x['gates'], 'switches': switches, 'chests': chests, 'flags': flags, 'events': dict(sorted(events.items())), 'checks': checks, 'neighbours': near,
            'communityJoins': sorted({json.dumps(j): j for j in joins}.values(), key=lambda j: (j['parts'], j['project'], j['rooms']))}, x


def verdict(row, theirs):
    n = [row[p] for p in theirs if row[p] is not None]
    if not n: return 'no number'
    if row['files'] is None: return 'room not joined'
    low, high = row['files']
    if min(n) < low: return 'community fewer'
    if max(n) > high: return 'community more'
    return 'agree'


# ---- everything

def flat(v): return json.dumps(v, ensure_ascii=False, separators=(',', ':'))
def lines(items, a, b): return a + '\n' + ',\n'.join(items) + '\n' + b if items else a + b


def text_of(data):
    def one(d):
        def field(v):
            if isinstance(v, list) and v and isinstance(v[0], dict): return lines([flat(x) for x in v], '[', ']')
            if isinstance(v, dict) and len(v) > 8: return lines([f'{flat(a)}:{flat(b)}' for a, b in v.items()], '{', '}')
            return flat(v)
        return lines([f'{flat(k)}:{field(v)}' for k, v in d.items()], '{', '}')
    return lines([f'{flat(k)}:' + (lines([one(d) for d in v], '[', ']') if k == 'dungeons' else flat(v)) for k, v in data.items()], '{', '}') + '\n'


def chart_setters():
    """{flag: [event chart entries that set it true]} from the event graph."""
    d = json.loads((REPO / 'data/event-graph-edges.json').read_text(encoding='utf-8'))
    out = defaultdict(set)
    for a, kind, b, _, _, more in d['edges']:
        if d['kinds'][kind] == 'sets' and b is not None and d['nodes'][a].startswith('entry:') and d['nodes'][b].startswith('flag:') and more.get('value') is True: out[d['nodes'][b][5:]].add(d['nodes'][a])
    return {k: sorted(v) for k, v in out.items()}


def map_check(romfs, raw):
    """The same facts in the map table: which room an entrance volume belongs to, and which doors have a chain lock."""
    table, c = romfs.byml('Banc/BancBasedResource/MapParam.byml.zs'), Counter()
    absent = []
    for stage, x in raw.items():
        theirs = {int(e['InstanceID']): i for i, r in enumerate(table[stage]['Room']) for e in r.get('Entrance') or []}
        for r, v in x['volumes']: c['volumesNotListed' if v['Hash'] not in theirs else 'volumesSameRoom' if theirs[v['Hash']] == r else 'volumesOtherRoom'] += 1
        doors = {int(d['InstanceID']): d for f in table[stage]['Floor'] for d in f.get('Door') or []}
        for d in x['doors']:
            q = doors.get(int(d['id']))
            if q is None: c['doorsNotListed'] += 1; absent += [d['id']] if d['lock'] else []
            else: c['doorsSameLock' if bool(d['lock']) == q['IsChainLocked'] and (not d['lock'] or (d['lock']['key'] == 'boss') == q['IsBossRoom']) else 'doorsOtherLock'] += 1
    return {**dict(sorted(c.items())), 'locksNotListed': absent}


def side_tests(raw, actors):
    """Two rules checked on doors whose sides are known: the vote of the objects near a side, and that `barred.plus` stops
    whoever stands on the plus side (an enemy that must die first is in the room on that side)."""
    vote, bar = Counter(), Counter()
    for stage, x in raw.items():
        objects = [(dg.dynamic(a)['DefaultDungeonRoomIndex'], dg.place(a)) for a in actors[stage].values() if 'DefaultDungeonRoomIndex' in dg.dynamic(a) and not re.search('Door|Shutter', a['Gyaml'])]
        for d in x['doors']:
            if d['how'] != 'entrance volumes': continue
            for side, other in (('plus', 'minus'), ('minus', 'plus')):
                r = dg.side_objects(actors[stage][int(d['id'])], objects, side, d['rooms'][other])
                vote['none' if r is None else 'right' if r == d['rooms'][side] else 'wrong'] += 1
                for l in leaves(d['barred'][side]):
                    if l.get('state') == 'Dead':
                        r = dg.dynamic(actors[stage][int(l['id'])]).get('DefaultDungeonRoomIndex')
                        bar['noRoom' if r is None else 'sameSide' if r == d['rooms'][side] else 'otherSide' if r == d['rooms'][other] else 'elsewhere'] += 1
    return {'objectVote': dict(sorted(vote.items())), 'barredSide': dict(sorted(bar.items()))}


def build(romfs, sources):
    keylist = romfs.byml(KEY_LIST)['Data']
    keys = Keys(keylist)
    reset = {int(r['Hash']): int(r['ResetTypeValue']) for rows in keylist.values() for r in rows if 'ResetTypeValue' in r}
    have = set(romfs.files('Logic'))
    reader = dg.Reader(Graph(keys, {}, {}), lambda n: ainb.parse(romfs.read(f'Logic/{n}.ainb')) if f'Logic/{n}.ainb' in have else None)
    listed = defaultdict(list)
    for s in json.loads((REPO / 'data/scene-objects.json').read_text(encoding='utf-8'))['scenes']:
        for rows in s['objects'].get('switch', {}).values(): listed[s['stage']] += [r['id'] for r in rows]
    rooms = {d['id']: d['rooms'] for d in json.loads((REPO / 'data/areas.json').read_text(encoding='utf-8'))['dungeons']}
    charts, theirs = chart_setters(), community(sources)
    out, raw, placed = [], {}, {}
    for stage in DUNGEONS:
        actors, groups = scene(romfs, stage)
        d, raw[stage] = dungeon(stage, actors, groups, reader, keys, reset, listed[stage], rooms[stage], charts, {p: v[stage] for p, v in theirs.items()}, neighbours(romfs, stage))
        out.append(d); placed[stage] = actors
    total = Counter()
    for d in out:
        for k, v in d['coverage'].items():
            if isinstance(v, int): total[k] += v
        for k, v in d['coverage']['results'].items(): total['result: ' + k] += v
        for k, v in d['coverage'].get('resultsWithNeighbours', {}).items(): total['resultWithNeighbours: ' + k] += v
        if d['neighbours']:
            for k in ('alsoDoor', 'onlyListed', 'waysNotListed'): total['neighbours: ' + k] += len(d['neighbours'][k])
            for k in ('pairs', 'sameAsWay'): total['neighbours: ' + k] += d['neighbours'][k]
    mq = sum('_MQ' in f for f in romfs.files('Banc', '.bcett.byml.zs')) + sum('_MQ' in f for f in romfs.files('Logic'))
    return {'build': BUILD, 'buildId': BUILD_ID, 'confidence': 'likely',
            'method': 'Read from the scene files, logic modules, map table and key list of a local 1.1.1 copy with tools/build_dungeon_routes.py. Static files only: no door was opened and no route was walked.',
            'community': COMMUNITY, 'excluded': {'masterQuestFiles': mq, 'addOnFiles': len(romfs.files('AoC1')), 'switchesOutsideDungeons': sum(len(v) for k, v in listed.items() if k not in DUNGEONS)},
            'totals': dict(total), 'tests': {'mapTable': map_check(romfs, raw), **side_tests(raw, placed)}, 'dungeons': out}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--romfs'); ap.add_argument('--sources', required=True); ap.add_argument('--out', default=str(REPO / 'data' / 'dungeon-routes.json'))
    o = ap.parse_args()
    romfs = romfs_from(o.romfs)
    require_build(romfs)
    absent = [s for s in DUNGEONS if not (romfs.root / f'{NEIGHBOURS}/{s}.game__AdjacentRoomsInfo.bgyml').is_file()]
    if absent: print(f'note: {NEIGHBOURS} is missing for {len(absent)} of {len(DUNGEONS)} dungeons ({", ".join(absent)}); their `neighbours` stay null, everything else is built as usual', file=sys.stderr)
    data = build(romfs, Path(o.sources))
    Path(o.out).write_text(text_of(data), encoding='utf-8', newline='\n')
    print(json.dumps({'totals': data['totals'], 'tests': data['tests'], 'excluded': data['excluded'], 'bytes': Path(o.out).stat().st_size}, indent=1))


if __name__ == '__main__':
    main()
