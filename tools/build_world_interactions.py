"""Build data/world-interactions.json from your own extracted 1.1.1 files.

  python tools/build_world_interactions.py --romfs DIR --community DIR [--out FILE]

DIR for --community holds the pinned files the source registry cites, as <owner>__<repo>/<path>.
They are only counted and compared; no value in the tables comes from them.
"""
import argparse, json, math
from collections import Counter, defaultdict
from pathlib import Path

import mmh3

from romfs import file_path, romfs_from
from romfs_extract import actor_files, actor_param, interactions, require_build
from world_common import BUILD_ID, REPO, r3, sources, world, write

RESOURCE = 'Banc/BancBasedResource/'

# How each name was found. A name is used only when its hash is exactly the stored number.
NAMES = {
    'client name': 'ActionGuide AreaHint BlueFireTarget Check Crawl Default JumpRide LockOn LookOnly OpenDoor ReplaceEvent Ride',
    'text in the program': 'All Awake BlueFishTarget BringAlong DiggingHoleTour Enemy Grab GrabSword Lift NPC None OpenChainLock OpenForEvent OpenShutter OpenTreasureBox '
                           'PullOut PutIn Take Talk Touch UseBeansHole',
    'part of object names in the data files': 'Obj',
    'field name': 'Action ActionVerb Angle AreaBox AreaCylinderFan AreaFan AreaFanSelectPlayer AreaSphere AttackTarget BlackBoard CharacterOn GameData Line RideHorse RideSpace '
                  'Screen Sleep SubAction Tag Terror',
    'two words joined, then checked against what uses it': 'EnemyParts FilterHammer ObjHigh ObjLow ObjMiddle OnlyBottle OnlyHammer',
    'guessed from the field CheckTypeAreaEachOther, whose values only these checks set': 'EachOtherArea',
    'program text, one common word: could be chance': 'Swim'}
KNOWN = {mmh3.hash(n, 0, signed=False): (n, how) for how, words in NAMES.items() for n in words.split()}
TYPE_FIELDS = {'attention': 'AttentionType', 'action': 'ActionType', 'subAction': 'SubActionType', 'priority': 'PriorityType', 'target': 'AttackTargetType'}


def named(value):
    """The name for a stored hash, '0x...' when no known name has it, None when the file has no value."""
    return None if value is None else KNOWN[value][0] if value in KNOWN else f'0x{value:08X}'


def xyz(v): return [v['X'], v['Y'], v['Z']] if v else [0.0, 0.0, 0.0]


# ---- barriers

def shape(kind, s, box=None):
    """One primitive in the object's own axes, before its placement scale; meshes are only named.
    `box` is the file's own calculated extent, used for a cylinder that stores no radius."""
    shift = xyz(s.get('OffsetTranslation'))
    at = lambda k: r3([a + b for a, b in zip(xyz(s.get(k)), shift)])
    if kind in ('PhshMesh', 'Polytope'): return {'type': 'mesh' if kind == 'PhshMesh' else 'polytope', 'missing': 'mesh data, left out on purpose'}
    if any(abs(x) > 1e-6 for x in xyz(s.get('OffsetRotation'))): return {'type': kind.lower(), 'missing': 'the shape has its own rotation, which is not resolved here'}
    if kind == 'Box': return {'type': 'box', 'center': at('Center'), 'half': r3(xyz(s['HalfExtents']))}
    if kind == 'Cylinder':
        radius = s.get('Radius', box and (box['Max']['X'] - box['Min']['X']) / 2)
        return {'type': 'cylinder', 'a': at('CenterA'), 'b': at('CenterB'), 'radius': None if radius is None else r3(radius)}
    return {'type': kind.lower(), 'missing': 'the file does not give all its measurements'}


def body(p, actor):
    """(shapes, layer rows) of an actor's physics files; None when a file is missing."""
    ref = ((p.resolved(actor_param(actor)) or {}).get('Components') or {}).get('PhysicsRef')
    physics = p.resolved(file_path(ref)) if ref else None
    sets = p.resolved(file_path(physics['ControllerSetPath'])) if physics and physics.get('ControllerSetPath') else None
    if sets is None: return None
    shapes, layers = [], []
    for e in sets.get('ShapeNamePathAry') or []:
        params = p.resolved(file_path(e['FilePath']))
        if params is None: return None
        found = [(kind, s) for kind, items in sorted(params.items()) if isinstance(items, list) for s in items]
        shapes += [shape(kind, s, params.get('AutoCalc') if len(found) == 1 else None) for kind, s in found]
    for kind, e in [(k, e) for k in ('Entity', 'Sensor') for e in sets.get(f'RigidBody{k}NamePathAry') or []]:
        b = p.resolved(file_path(e['FilePath'])) or {}
        row = {'body': kind.lower(), 'layer': b.get(f'Layer{kind}'), 'subLayer': b.get(f'SubLayer{kind}'), 'hits': b.get('EnableLayerHitMask'), 'subHits': b.get('EnableSubLayerHitMask')}
        if row not in layers: layers.append(row)
    return shapes, layers


def barriers(romfs, w):
    placed = defaultdict(Counter); params = defaultdict(set); flagged = []
    grouped = {(m, i) for m, _, refs in w.groups for i in refs}
    linked = {(m, l['Dst']) for m, objects in w.maps.items() for a in objects.values() for l in a.get('Links') or []}
    control = Counter(); logic, link = Counter(), Counter()
    for m, objects in sorted(w.maps.items()):
        for i, a in sorted(objects.items()):
            name = a['Gyaml']
            if 'AirWall' not in name: continue
            placed[name][m] += 1; params[name] |= set(a.get('Dynamic') or {})
            by = [k for k, on in (('flag', 'Presence' in a), ('logic', (m, i) in grouped), ('link', (m, i) in linked)) if on]
            control['+'.join(by) or 'none stated'] += 1; logic[name] += 'logic' in by; link[name] += 'link' in by
            if 'Presence' in a:
                f = a['Presence']
                flagged.append({'map': m, 'id': str(i), 'actor': name, 'pos': r3(a.get('Translate') or [0, 0, 0]), 'rot': r3(a.get('Rotate') or [0, 0, 0]), 'scale': r3(a.get('Scale') or [1, 1, 1]),
                                'flag': f.get('FlagName'), 'negated': f.get('IsNegation')})
    bodies = {n: body(p, n) for n, p in actor_files(romfs, []) if n in placed}
    rows = []
    for n in sorted(placed):
        b = bodies.get(n)
        rows.append({'actor': n, 'placed': sum(placed[n].values()), 'inLogic': logic[n], 'linkedTo': link[n], 'params': sorted(params[n]),
                     'shapes': b and b[0], 'layers': b and b[1], 'reason': None if b else 'no physics file set found for this actor', 'maps': dict(sorted(placed[n].items()))})
    return rows, flagged, dict(sorted(control.items()))


# ---- volumes

VOLUMES = {'Gimmick_AreaContact_FallDown_0a27': 'fall', 'Gimmick_AreaContact_FallDownMountian_3b16': 'fall', 'Gimmick_AreaContact_FallDown_GanonCastle_b627': 'fall',
           'SwapRestartPos_d8f4': 'set-restart', 'InvalidateRestartArea_0016': 'no-restart', 'Gimmick_AreaContact_FallDown_Item_d715': 'fall-item'}
LISTED = ('fall', 'set-restart')
SHAPE_DEFAULT = 1  # start value of RigidBodyShapeType in the parameter table of the actor Area


def volumes(w):
    rows, counts = [], defaultdict(Counter)
    for m, logic, refs in w.groups:
        role = VOLUMES.get(logic)
        if role is None: continue
        objects = [(i, w.maps[m][i]) for i in refs if i in w.maps[m]]
        anchors = [a for _, a in objects if a['Gyaml'] == 'DestinationAnchor']
        for i, a in objects:
            if a['Gyaml'] != 'Area': continue
            counts[role][m] += 1
            if role in LISTED:
                rows.append({'role': role, 'map': m, 'id': str(i), 'logic': logic, 'pos': r3(a.get('Translate') or [0, 0, 0]), 'rot': r3(a.get('Rotate') or [0, 0, 0]),
                             'scale': r3(a.get('Scale') or [1, 1, 1]), 'shapeType': (a.get('Dynamic') or {}).get('RigidBodyShapeType', SHAPE_DEFAULT),
                             'restartPos': r3(anchors[0]['Translate']) if role == 'set-restart' and len(anchors) == 1 else None})
    rows.sort(key=lambda r: (r['role'], r['map'], int(r['id'])))
    return rows, [{'role': k, 'volumes': sum(c.values()), 'listed': k in LISTED, 'maps': dict(sorted(c.items()))} for k, c in sorted(counts.items())]


def boss_ranges(romfs):
    table = romfs.byml(RESOURCE + 'NoEscapeRangeArea.byml.zs')
    return [{'map': m, 'name': n, 'pos': r3(a['Trans']), 'rot': r3(a['Rot']), 'scale': r3(a['Scale']), 'shapeType': a['Shape']} for m, v in sorted(table.items()) for n, a in sorted(v.items())]


# ---- rails

def rails(w):
    """(one row per path, IDs of rail links that lead nowhere)."""
    owners, known, orphans = defaultdict(list), {x['Hash'] for _, x in w.rails}, []
    for m, objects in sorted(w.maps.items()):
        for i, a in sorted(objects.items()):
            for l in a.get('Rails') or []:
                if l['Dst'] in known: owners[l['Dst']].append({'id': str(i), 'actor': a['Gyaml']})
                else: orphans.append(f'{m}/{i}')
    rows = []
    for m, x in sorted(w.rails, key=lambda r: (r[0], r[1]['Hash'])):
        points = x['Points']; places = [p['Translate'] for p in points]
        segments = len(points) if x['IsClosed'] else len(points) - 1
        curved = any('Control1' in p for p in points)
        straight = sum(math.dist(places[k], places[(k + 1) % len(places)]) for k in range(segments))
        stored = [p.get('NextDistance') for p in points[:segments]]
        extra = x.get('Dynamic') or {}
        rows.append({'map': m, 'id': str(x['Hash']), 'type': x.get('Gyaml'), 'closed': x['IsClosed'], 'points': len(points), 'curved': curved,
                     'length': r3(sum(stored)) if None not in stored else r3(straight) if not curved else None,
                     'start': r3(places[0]), 'end': r3(places[-1]), 'flag': extra.get('ConditionGameDataPath'),
                     'pointFlags': sorted({v for p in points for k, v in (p.get('Dynamic') or {}).items() if k in ('OnFlagName', 'OffFlagName')}), 'owners': owners[x['Hash']]})
    return rows, orphans


# ---- talk, lock-on, look

AREAS = {'AreaFan': ('CheckTypeAreaFan', {'radius': 'AttentionFanRadius', 'angle': 'AttentionFanAngle', 'top': 'AttentionFanTop', 'bottom': 'AttentionFanBottom'}),
         'AreaBox': ('CheckTypeAreaBox', {'min': 'AttentionMin', 'max': 'AttentionMax'}),
         'AreaSphere': ('CheckTypeAreaSphere', {'radius': 'AttentionRadius'}),
         'AreaCylinderFan': ('CheckTypeAreaCylinderFan', {'cylinderRadius': 'AttentionCylinderRadius', 'radius': 'AttentionFanRadius', 'angle': 'AttentionFanAngle', 'top': 'AttentionTop', 'bottom': 'AttentionBottom'}),
         'AreaFanSelectPlayer': ('CheckTypeAreaFanSelectPlayer', {f'{k}{e}': f'AttentionFan{f}{e}' for e in ('Child', 'Adult') for k, f in (('radius', 'Radius'), ('angle', 'Angle'), ('top', 'Top'), ('bottom', 'Bottom'))}),
         'EachOtherArea': ('CheckTypeAreaEachOther', {'radius': 'AttentionRadius', 'top': 'AttentionTop', 'bottom': 'AttentionBottom'})}


def number(v): return r3(xyz(v)) if isinstance(v, dict) else r3(v)


def check(c):
    """One check of a setting: its type and the values that type uses. Automatic margins are left out."""
    kind = named(c['CheckType'])
    out = {'type': kind}
    if kind in AREAS:
        block, fields = AREAS[kind]; b = c[block]
        out |= {k: number(b[f]) for k, f in fields.items()}
        out['fromPlayer'] = b.get('IsAreaExpandFromPlayer')
        out['addsObjectSize'] = None if 'IsIgnoreClientSize' not in b else not b['IsIgnoreClientSize']
        offset = number(b.get('Offset')) if b.get('Offset') else [0.0, 0.0, 0.0]
        if any(offset): out['offset'] = offset
        margin = {k[6:]: number(v) for k, v in b.items() if k.startswith('Margin')} if b.get('ForceEditMargin') else None
        if margin: out['margin'] = margin
    elif kind == 'GameData': out |= {'flag': c['CheckGameData']['GameDataPath'], 'reversed': c['CheckGameData']['IsReverseCondition']}
    elif kind == 'BlackBoard': out |= {'value': c['CheckBlackBoard']['BlackBloardName'], 'reversed': c['CheckBlackBoard']['IsReverseCondition']}
    elif kind == 'Tag': out |= {'tag': c['CheckTag']['TagName'], 'reversed': c['CheckTag']['IsReverseCondition']}
    elif kind == 'Angle': out |= {'angle': r3(c['CheckTypeAngle']['Angle'])}
    elif kind == 'Sleep': out |= {'canAwake': c['CheckSleep']['CheckCanAwake']}
    elif kind == 'Screen' and c['CheckScreen']['InsideRadius']: out |= {'insideRadius': r3(c['CheckScreen']['InsideRadius'])}
    return out


def settings(table):
    """(distinct settings, {actor: [setting numbers]})."""
    known, rows, actors = {}, [], {}
    for actor, clients in sorted(table.items()):
        for c in clients:
            row = {'client': c['client'], **{k: named(c.get(f)) for k, f in TYPE_FIELDS.items()}, 'lockOnOnly': c.get('IsLockOnOnly'),
                   'distanceLimit': r3(c['DistanceThresholdForCheck']) if 'DistanceThresholdForCheck' in c else None, 'checks': [check(x) for x in c['CheckList']]}
            key = json.dumps(row)
            if key not in known: known[key] = len(rows); rows.append({'n': len(rows), **row})
            actors.setdefault(actor, []).append(known[key])
    return rows, actors


def name_table(table):
    """Every type hash in use, with its name, where it is used and how the name was found."""
    seen = defaultdict(Counter)
    for clients in table.values():
        for c in clients:
            for f in TYPE_FIELDS.values():
                if c.get(f) is not None: seen[c[f]][f] += 1
            for x in c['CheckList']: seen[x['CheckType']]['CheckType'] += 1
    return [{'hash': f'0x{h:08X}', 'name': KNOWN[h][0] if h in KNOWN else None, 'found': KNOWN[h][1] if h in KNOWN else None, 'uses': dict(sorted(u.items()))} for h, u in sorted(seen.items())]


# ---- community comparison

def compare(folder, w, barrier_rows, volume_rows, rail_rows, setting_rows, actors):
    load = lambda name: json.loads((Path(folder) / 'PracticeROM__sloperina' / 'data' / f'{name}.json').read_text(encoding='utf-8'))
    walls = [(m, x) for m, v in load('airwalls')['maps'].items() for x in v]
    mine = {(m, i): a['Gyaml'] for m, o in w.maps.items() for i, a in o.items() if 'AirWall' in a['Gyaml']}
    listed = {(m, x['hash']) for m, x in walls}
    falls = {(r['map'], int(r['id'])) for r in volume_rows if r['role'] == 'fall'}
    masks = {r['actor']: {l['hits'] for l in r['layers'] or []} for r in barrier_rows}
    shapes = {r['actor']: json.dumps(r['shapes']) for r in barrier_rows}
    clean = lambda s: {k: r3(v) if k != 'type' else v for k, v in s.items()}
    same_shape = sum(json.dumps([clean(s) for s in x['shapes']]) == shapes.get(x['actor']) for _, x in walls if x['actor'] != 'Area')
    paths = {m: len(v) for m, v in load('rails')['maps'].items()}
    guides = Counter(r['map'] for r in rail_rows if r['type'] == 'Guide')
    theirs = load('interactions')['actors']
    ours = {a: Counter(setting_rows[n]['action'] for n in v if setting_rows[n]['action'] not in (None, 'None')) for a, v in actors.items()}
    left, wrong = Counter(), []
    for a, c in ours.items():
        t = Counter(x['action'] for x in theirs.get(a, []))
        left += c - t
        if t - c: wrong.append(a)
    return {
        'barriers': {'community': len(walls), 'airWallsHere': len(mine), 'airWallsMatched': len(listed & set(mine)), 'fallVolumesHere': len(falls), 'fallVolumesMatched': len(listed & falls),
                     'communityOnly': len(listed - set(mine) - falls), 'hereOnly': dict(sorted(Counter(a for k, a in mine.items() if k not in listed).items())),
                     'sameShape': same_shape, 'sameHitMask': sum(x['mask'] in masks[x['actor']] for _, x in walls if x['actor'] != 'Area')},
        'rails': {'community': sum(paths.values()), 'guideRailsHere': sum(guides.values()), 'sameCountPerMap': paths == dict(guides), 'railsHere': len(rail_rows)},
        'interactions': {'community': sum(map(len, theirs.values())), 'communityActors': len(theirs), 'settingsHere': sum(map(len, actors.values())), 'actorsHere': len(actors),
                         'withAnAction': sum(sum(c.values()) for c in ours.values()), 'actionsOnlyHere': dict(sorted(left.items())), 'actorsWithActionsOnlyThere': wrong + sorted(set(theirs) - set(actors))}}


CITED = {166: 'barriers and fall volumes: compared by placement ID, shape and hit mask', 172: 'interaction settings: compared by actor and action', 175: 'rails: compared by count per map',
         180: 'describes the collision mesh files; not used, no mesh is published here'}


def orphans(w):
    """How many references inside the scene files lead to nothing in the same map."""
    links = [(m, l['Dst']) for m, o in w.maps.items() for a in o.values() for l in a.get('Links') or []]
    refs = [(m, i) for m, _, r in w.groups for i in r]
    return {'links': len(links), 'linksWithoutTarget': sum(i not in w.maps[m] for m, i in links), 'logicReferences': len(refs), 'logicReferencesWithoutObject': sum(i not in w.maps[m] for m, i in refs)}


def build(romfs, community):
    w = world(romfs)
    barrier_rows, flagged, control = barriers(romfs, w)
    volume_rows, volume_counts = volumes(w)
    rail_rows, lost = rails(w)
    raw = interactions(romfs)
    if raw['failed']: raise ValueError(f'{len(raw["failed"])} interaction files failed')
    setting_rows, actors = settings(raw['actors'])
    names, ranges = name_table(raw['actors']), boss_ranges(romfs)
    return {
        'build': '1.1.1', 'buildId': BUILD_ID, 'confidence': 'likely', 'doc': 'docs/world-interactions.md',
        'method': "Read from the maintainer's own 1.1.1 data files with tools/build_world_interactions.py. Static only: no barrier, trigger or range was tried in the game.",
        'units': 'pos, lengths: game units, y up; rot: radians, [x, y, z] as stored; angle: degrees as stored; shapes: before the placement scale; id: unsigned 64-bit placement ID as decimal text',
        'sources': sources(sorted(CITED), CITED),
        'counts': {'barrierTypes': len(barrier_rows), 'barriers': sum(r['placed'] for r in barrier_rows), 'barriersByControl': control, 'volumes': sum(v['volumes'] for v in volume_counts),
                   'bossRanges': len(ranges), 'rails': len(rail_rows), 'railsByType': dict(sorted(Counter(r['type'] or 'no type' for r in rail_rows).items())), 'railsWithoutOwner': sum(not r['owners'] for r in rail_rows),
                   'railLinksWithoutRail': len(lost), 'settings': sum(map(len, actors.values())), 'distinctSettings': len(setting_rows), 'actors': len(actors), 'typeHashes': len(names),
                   'typeHashesUnnamed': sum(n['name'] is None for n in names), 'references': orphans(w), 'masterQuestFilesExcluded': len(w.excluded)},
        'comparison': compare(community, w, barrier_rows, volume_rows, rail_rows, setting_rows, actors),
        'names': names, 'barriers': barrier_rows, 'flaggedBarriers': flagged, 'volumeCounts': volume_counts, 'volumes': volume_rows, 'bossRanges': ranges, 'rails': rail_rows,
        'settings': setting_rows, 'actors': [{'actor': a, 'settings': n} for a, n in actors.items()]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--romfs'); ap.add_argument('--community', required=True); ap.add_argument('--out', default=str(REPO / 'data' / 'world-interactions.json'))
    o = ap.parse_args(argv)
    romfs = romfs_from(o.romfs); require_build(romfs)
    data = build(romfs, o.community); write(o.out, data)
    print(json.dumps({'counts': data['counts'], 'comparison': data['comparison']}, indent=1))


if __name__ == '__main__': main()
