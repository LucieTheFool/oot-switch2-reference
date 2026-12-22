"""Build data/chest-evidence.json: the 138 dungeon chests with a room, checked by exact placement ID against
the key list and five earlier sources, and what the files say about the six trap chests.

  python tools/build_chest_evidence.py --romfs DIR --extract PRIVATE_DIR --sources DIR [--out data/chest-evidence.json]

DIR is your own extracted 1.1.1 romfs, PRIVATE_DIR the output of tools/romfs_extract.py extract, and --sources a
folder with the cited community files as <owner>__<repo>/<path>. All are only read. See docs/chest-evidence.md.
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

from build_scene_objects import BUILD_ID, ROOM_PARAM, load, logic_of, module, rooms_of, family_rooms, short, split_scene
from romfs_extract import BUILD, REPO, murmur3

CHESTS = re.compile(r'(Trap|MiniGameChoice)?TreasureBox$')
TRAP_ACTOR, TRAP_NODE, TRAP_MODULE = 'Obj_TBox_A_04', 'TrapTreasureBox', 'Gimmick_TrapTreasureBox_Set'
STATE_STRUCT, STATE_NODE = 'AutogenGameDataLogicNode', b'OperateGameDataAllocAutogenGameData'
DOCS, OOTRR = 'tustin2121__OoT26-docs/src/data/1.0.0', 'ootrando__ootrr'


def flag_of(i, keys):
    """The chest-open Bool of a placement ID, or None when the key list has no such struct member."""
    if 'IsTreasureBoxOpen' not in keys.members(i): return None
    return f"0x{murmur3(f'IsTreasureBoxOpen.{i}'):08X}"


def constants(data):
    """Every aligned signed 32-bit value of a file."""
    return {int.from_bytes(data[o:o + 4], 'little', signed=True) for o in range(0, len(data) - 3, 4)}


def trap_state(root, i, keys, read):
    """The Bool a trap's logic group owns: member '<group ID><path without slashes><constant of the module>'.
    Accepted only when member, struct and full name all hash to entries of the key list."""
    found = []
    members = keys.structs.get(murmur3(STATE_STRUCT), {})
    for g in root.get('AiGroups') or []:
        for r in g.get('References') or []:
            if r['Reference'] != i: continue
            prefix = r['Path'].rpartition('/')[0]
            names = [g['Logic']] if not prefix else [x['Logic'] for x in g['References'] if x.get('Logic') and x['Path'] == f'{prefix}/AiGroup']
            for logic in names:
                if not module(logic).startswith(TRAP_MODULE): continue
                data = read(f"Logic/{logic.rsplit('/', 1)[-1]}b")
                if STATE_NODE not in data: continue
                for c in sorted(constants(data)):
                    member = f"{g['Hash']}{prefix.replace('/', '')}{c}"
                    if members.get(murmur3(member)) == murmur3(f'{STATE_STRUCT}.{member}'):
                        found.append({'name': f'{STATE_STRUCT}.{member}', 'hash': f"0x{murmur3(f'{STATE_STRUCT}.{member}'):08X}", 'module': module(logic)})
    return found


def chests(scenes, actors, keys, read, map_param):
    """One row per chest object of every scene."""
    named, rows = family_rooms(scenes), []
    node = lambda a: actors.get(a, {}).get('ActorLogicNodeRef', '').rsplit('/', 1)[-1].split('.')[0].removeprefix('ActorLogic')
    policy = lambda a: actors.get(a, {}).get('ActorGameDataSetting', '').rsplit('/', 1)[-1].split('.')[0] or None
    for scene, root in scenes:
        stage, layer = split_scene(scene)
        everyone = root.get('Actors') or []
        boxes = {a['Hash']: a for a in everyone if CHESTS.match(node(a['Gyaml']))}
        if not boxes: continue
        logic, events = logic_of(root.get('AiGroups')), {}
        for a in everyone:
            for link in a.get('Links') or []:
                e = (a.get('Dynamic') or {}).get('RequestEventName')
                if link['Dst'] in boxes and e: events.setdefault(link['Dst'], set()).add(e)
        for i, a in boxes.items():
            p, trap = a.get('Dynamic') or {}, node(a['Gyaml']) == TRAP_NODE
            room, source, _ = rooms_of(p, logic.get(i, []), stage, named, len(map_param.get(stage, {}).get('Room') or []))
            rows.append({'id': str(i), 'stage': stage, 'layer': layer, 'room': room, 'roomFrom': source, 'actor': a['Gyaml'], 'class': 'trap' if trap else 'ordinary',
                         'pos': short(a.get('Translate') or []), 'respawnPolicy': policy(a['Gyaml']), 'openFlag': flag_of(i, keys),
                         'key': keys.key64.get(i), 'keyXor2': keys.key64.get(i ^ 2), 'item': p.get('Drop__DropActor'),
                         'onlyWith': p.get('Drop__CheckActor'), 'otherwise': p.get('Drop__DropActor_Substitute'), 'getEvent': p.get('GetEventName'),
                         'linkedEvents': sorted(events.get(i, ())), 'logic': ['>'.join(m) for m, _ in logic.get(i, [])],
                         **({'trapState': trap_state(root, i, keys, read)} if trap else {})})
    return rows


def compare(rows, areas, audit, scene_index, drops):
    """How many of the rows each earlier source confirms, and the IDs it does not."""
    known = {int(c['id'], 16): (d['id'], r['room'], c['model'], c.get('contents')) for d in areas['dungeons'] for r in d['rooms'] for c in r.get('chests') or []}
    flags = {p['placementId']: (p['dungeon'], p['room'], p['namedFlag']) for p in audit['roomPlacements']}
    public = {}
    for r in scene_index: public.setdefault(r['id'], []).append(r)
    placed = {r['id']: r for r in drops['placed']}
    tests = {
        'areas.json': lambda r: known.get(int(r['id'])) == (r['stage'], r['room'], r['actor'], r['item']),
        'randomizer-crossref.json': lambda r: flags.get(r['id']) == (r['stage'], r['room'], r['openFlag']),
        'scene_index.json': lambda r: any((split_scene(x['scene'])[0], x['params'].get(ROOM_PARAM), x['actor']) == (r['stage'], r['room'], r['actor']) for x in public.get(int(r['id']), [])),
        'drops.json': lambda r: (x := placed.get(int(r['id']))) is not None and x['actor'] == r['actor'] and x['params'].get('Drop__DropActor') == r['item'],
    }
    return [{'source': n, 'checked': len(rows), 'agrees': sum(map(t, rows)), 'differs': [r['id'] for r in rows if not t(r)]} for n, t in tests.items()], \
        {'areas.json': sorted(str(i) for i in set(known) - {int(r['id']) for r in rows}), 'randomizer-crossref.json': sorted(set(flags) - {r['id'] for r in rows})}


def trap_names(source, locations):
    """{placement ID: community name} for the trap list of the randomizer source, and the actor it names."""
    actor = re.search(r'ACTOR: &str = "([^"]+)"', source).group(1)
    names = re.findall(r'"([^"]+)"', re.search(r'NAMES: \[&str; \d+\] = \[(.*?)\]', source, re.S).group(1))
    found = {}
    def walk(v):
        if isinstance(v, dict):
            if v.get('name') in names:
                for r in v.get('refs') or []: found[r['hash']] = v['name']
            for x in v.values(): walk(x)
        elif isinstance(v, list):
            for x in v: walk(x)
    walk(locations)
    return actor, names, found


def trap_actor(files):
    """What the trap actor's own parameter files state. Numbers in them are name hashes; see NAMED."""
    one = lambda part: next((v for k, v in sorted(files.items()) if part in k), {})
    attack = (one(f'AttackParam/{TRAP_ACTOR}').get('AttackParams') or [{}])[0]
    sub = one('DropSubTable/DropTable_Enemy_Rupee_02').get('Items') or []
    named = lambda h: next((n for n in NAMED if murmur3(n) == h), None)
    return {'actor': TRAP_ACTOR, 'maxLife': one(f'LifeParameters/{TRAP_ACTOR}').get('MaxLife'),
            'attackPower': one(f'AttackParam/{TRAP_ACTOR}').get('BaseAttackPower'),
            'damageElements': [{'hash': f'0x{h:08X}', 'name': named(h)} for h in attack.get('DamageElements') or []],
            'dropTable': [{'actor': x['DropActorName'].rsplit('/', 1)[-1].split('.')[0], 'probability': x['DropProbability'], 'count': x['DropCreateCount']} for x in sub]}


NAMED = ('Frozen', 'Freeze', 'Ice', 'Cold', 'Fire', 'Electric', 'Shock', 'Light', 'Water', 'Wind', 'None', 'Normal')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--romfs'); ap.add_argument('--extract', required=True); ap.add_argument('--sources', required=True)
    ap.add_argument('--out', default=str(REPO / 'data' / 'chest-evidence.json'))
    o = ap.parse_args()
    romfs, scenes, actors, keys, _ = load(o.romfs, o.extract)
    scenes = [s for s in scenes if '_MQ' not in s[0]]
    js = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))
    src = Path(o.sources)
    every = chests(scenes, actors, keys, romfs.read, romfs.byml('Banc/BancBasedResource/MapParam.byml.zs'))
    areas, audit = js(REPO / 'data' / 'areas.json'), js(REPO / 'data' / 'randomizer-crossref.json')['chestAudit']
    rows = sorted((r for r in every if r['roomFrom'] == 'parameter'), key=lambda r: (r['stage'], r['room'], int(r['id'])))
    dungeons = {d['id'] for d in areas['dungeons']}
    checks, missing = compare(rows, areas, audit, js(src / DOCS / 'scene_index.json'), js(src / DOCS / 'drops.json'))
    actor, names, found = trap_names((src / OOTRR / 'randomizer/core/src/slice/trap_chests.rs').read_text(encoding='utf-8'), js(src / OOTRR / 'data/locations.json'))
    traps = {r['id'] for r in every if r['class'] == 'trap'}
    checks.append({'source': 'trap_chests.rs', 'checked': len(names), 'agrees': len(traps & set(found)) if actor == TRAP_ACTOR else 0, 'differs': sorted(traps ^ set(found))})
    rules = [r for r in js(src / DOCS / 'logic_rules.json') if str(r.get('module', '')).startswith(TRAP_MODULE)]
    raw = {str(int(c['id'], 16)) for d in areas['dungeons'] for r in d['rooms'] for c in r.get('chests') or [] if c.get('flagInFullSave')}
    for r in rows:
        r['rawIdInFinishedSave'] = r['id'] in raw
        if r['id'] in found: r['communityName'] = found[r['id']]
    ids = lambda c: len({r['id'] for r in every if r['class'] == c})
    data = {'build': BUILD, 'buildId': BUILD_ID, 'confidence': 'likely',
            'method': 'Every chest object of the 1.1.1 scene files, joined by exact placement ID to the key list and to earlier sources with tools/build_chest_evidence.py. Static files only: no chest was opened.',
            'totals': {'withRoom': len(rows), 'ordinary': sum(r['class'] == 'ordinary' for r in rows), 'trap': sum(r['class'] == 'trap' for r in rows),
                       'ordinaryWithOpenFlag': sum(r['class'] == 'ordinary' and bool(r['openFlag']) for r in rows), 'trapWithOpenFlag': sum(r['class'] == 'trap' and bool(r['openFlag']) for r in rows),
                       'allObjects': len(every), 'allOrdinaryIds': ids('ordinary'), 'allTrapIds': ids('trap'), 'openFlagsInKeyList': len(keys.structs.get(murmur3('IsTreasureBoxOpen'), {}))},
            'checks': checks, 'onlyInSource': missing,
            'trapLogicRulesInSource': {'source': 'logic_rules.json', 'rows': len(rules)},
            'trapActor': trap_actor(js(Path(o.extract) / 'actors.json')['actors'][TRAP_ACTOR]['files']),
            'dungeonChestsWithoutRoomParameter': [r for r in every if r['stage'] in dungeons and r['roomFrom'] != 'parameter'],
            'actors': [{'actor': a, 'class': c, 'objects': n} for (a, c), n in sorted(Counter((r['actor'], r['class']) for r in rows).items())],
            'chests': rows}
    body = ',\n'.join(f' {json.dumps(k)}: ' + ('[\n' + ',\n'.join('  ' + json.dumps(x, ensure_ascii=False) for x in v) + '\n ]' if isinstance(v, list) and v else json.dumps(v, ensure_ascii=False)) for k, v in data.items())
    Path(o.out).write_text('{\n' + body + '\n}\n', encoding='utf-8', newline='\n')
    print(json.dumps({**data['totals'], 'checks': [(c['source'], c['agrees'], c['checked']) for c in checks]}))


if __name__ == '__main__':
    main()
