"""Build data/enemy-spawns.json: where enemies come from and what makes them come back.

Reads your own extracted 1.1.1 romfs folder, then (optionally) compares the result with pinned
copies of community tables. Nothing is taken from those tables except the map name and age they
give a placement and the respawn word they give a kind.

  python tools/build_enemy_spawns.py --romfs <romfs> --community <folder with owner__repo copies> --out data/enemy-spawns.json

Output is deterministic: same inputs, same bytes.
"""
import argparse, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import romfs_extract as rx
from romfs import Params, file_path

BUILD_ID = 'E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348'
ENEMY = 'Enemy_'
GALLERY = ('EnemyMuseum_', 'BossRushIntervalRoom_')
AUTO_DIR = 'Scene/Component/AutoPlacementMgrParam'
TOMBSTONE = 'TombstoneDropManagementActor'
AREA = 'StalchildAutoPlacementArea'
FORBID = ('ForbidAutoPlacementAreaBox', 'ForbidAutoPlacementAreaCylinder', 'ForbidAutoPlacementAreaSphere')
ANCHORS = ('GuaySpawnPosAnchor', 'GuayBossSpawnPosAnchor')
GROUPS = ('Obj_EnemyCounter_', 'Scrub_ForestStage_Manager', 'Scrub_Deku_Brothers_Manager')
# 32-bit values whose name is known because the name hashes to them exactly (Murmur3 x86_32, seed 0).
NAMED = {3044358277: 'Guay', 4139896128: 'Leever', 1011721010: 'Stalchild', 730770619: 'LakeHylia'}
SOURCES = {'placements': ('ootrando__ootrr', 'data/enemy_placements.json'), 'kinds': ('ootrando__ootrr', 'data/enemy_kinds.json'),
           'scene_index': ('tustin2121__OoT26-docs', 'src/data/1.0.0/scene_index.json'),
           'actor_stats': ('tustin2121__OoT26-docs', 'src/data/1.0.0/actor_stats.json')}
AINB_NAME = re.compile(rb'(?<=\0)(Enemy_[A-Za-z0-9_]+)(?=\0)')
EVENT_NAME = re.compile(rb'(?<![A-Za-z0-9_])(Enemy_[A-Za-z0-9_]+)(?=\0)')


def is_enemy(name): return name.startswith(ENEMY)


def split_scene(scene):
    """'HyruleField_Child_Static' -> (map, part, age); age is None when one file serves the whole map."""
    base, _, part = scene.rpartition('_')
    age = next((a.lower() for a in ('Child', 'Adult') if a in base.split('_')), None)
    return base, part, age


def rounded(v, n): return [round(x, n) + 0.0 for x in v] if v else None


# ---- the game files

def read_scenes(romfs):
    """Everything this table needs from the placement files, in one pass."""
    out = {'enemies': [], 'areas': [], 'forbid': Counter(), 'anchors': [], 'groups': [], 'tombstones': [], 'placed': Counter(), 'otherLinks': 0, 'files': 0, 'ids': []}
    for scene, root in rx.scene_files(romfs):
        out['files'] += 1
        logic, actors = rx.logic_users(root), root.get('Actors') or []
        gyaml = {a.get('Hash'): a.get('Gyaml', '') for a in actors}
        base, part, age = split_scene(scene)
        for a in actors:
            name, params = a.get('Gyaml', ''), a.get('Dynamic') or {}
            out['placed'][name] += 1; out['ids'].append((name, a.get('Hash')))
            where = {'id': str(a.get('Hash')), 'scene': scene, 'pos': rounded(a.get('Translate'), 3)}
            links = sorted({l.get('Dst') for l in a.get('Links') or [] if is_enemy(gyaml.get(l.get('Dst'), ''))})
            if is_enemy(name):
                p = a.get('Presence')
                out['enemies'].append({
                    'id': where['id'], 'actor': name, 'scene': scene, 'map': base, 'age': age, 'room': params.get('DefaultDungeonRoomIndex'), 'pos': where['pos'],
                    'rot': rounded(a.get('Rotate'), 4), 'params': {k: v for k, v in sorted(params.items()) if k != 'DefaultDungeonRoomIndex'},
                    'logic': sorted(set(logic.get(a.get('Hash'), []))), 'presence': {'flag': p.get('FlagName'), 'negated': bool(p.get('IsNegation'))} if p else None})
            elif name == AREA:
                out['areas'].append({**where, 'params': {k: v for k, v in sorted(params.items()) if k != 'RigidBodyShapeType'}})
            elif name in FORBID: out['forbid'][scene] += 1
            elif name in ANCHORS:
                out['anchors'].append({**where, 'actor': name, 'initIntervalFrame': params.get('GuaySpawnPosAnchor_InitIntervalFrame')})
            elif name == TOMBSTONE: out['tombstones'].append(where)
            elif name.startswith(GROUPS):
                out['groups'].append({'id': where['id'], 'actor': name, 'scene': scene, 'room': params.get('DefaultDungeonRoomIndex'), 'enemies': [str(i) for i in links]})
            elif links: out['otherLinks'] += len(links)
    order = lambda r: (r['scene'], r.get('actor', ''), int(r['id']))
    for k in ('enemies', 'areas', 'anchors', 'groups', 'tombstones'): out[k].sort(key=order)
    return out


def read_actors(romfs):
    """Per actor: parents, respawn setting, defeat counter; and every enemy another actor's files can create."""
    failed, actors, summons, named = [], {}, [], []
    for name, p in rx.actor_files(romfs, failed):
        path = rx.actor_param(name)
        comp = (p.resolved(path) or {}).get('Components') or {}
        ref = lambda key: file_path(comp[key]) if isinstance(comp.get(key), str) else None
        info = {'parents': [rx.stem(c) for c in p.chain(path)[1:]], 'setting': rx.stem(ref('ActorGameDataSetting')) if ref('ActorGameDataSetting') else None}
        actors[name] = info
        holder = (p.resolved(ref('ActorHolderRef')) or {}) if ref('ActorHolderRef') else {}
        for slot, v in sorted((holder.get('ActorHoldSettings') or {}).items()):
            child = rx.stem(v.get('Actor') or '')
            if is_enemy(child): summons.append({'parent': name, 'via': 'holder', 'slot': slot, 'child': child, 'maxActors': v.get('MaxActors'), 'createFirstWithParent': v.get('IsCreateFirstWithHolder')})
        shooter = (p.resolved(ref('ShooterRef')) or {}) if ref('ShooterRef') else {}
        for v in shooter.get('ShootableActorSettings') or []:
            child = rx.stem(v.get('Actor') or '')
            if is_enemy(child): summons.append({'parent': name, 'via': 'shooter', 'slot': None, 'child': child, 'maxActors': v.get('MaxActors'), 'createFirstWithParent': None})
        for f in sorted(p.files):
            if f.endswith('.ainb'):
                named += [(m.decode(), name) for m in set(AINB_NAME.findall(p.files[f])) if m.decode() != name]
        if is_enemy(name) and ref('GameParameterTableRef'):
            table = ((p.resolved(ref('GameParameterTableRef')) or {}).get('Components') or {}).get('EnemyCommonParam')
            c = (p.resolved(file_path(table)) or {}) if table else {}
            info['defeat'] = (rx.stem(c.get('DefeatedNumActorName') or '') or None, c.get('IsIncrementDefeatedNumOnDeath'))
    for f in romfs.files('Logic', '.ainb'):
        named += [(m.decode(), f.rsplit('/', 1)[-1][:-len('.ainb')]) for m in set(AINB_NAME.findall(romfs.read(f)))]
    by_name = defaultdict(set)
    for child, source in named:
        if child in actors: by_name[child].add(source)
    return actors, sorted(summons, key=lambda s: (s['parent'], s['slot'] or '', s['child'])), {k: sorted(v) for k, v in sorted(by_name.items())}, failed


def plain(v):
    """Spawner settings with actor paths cut to actor names and known hashes named."""
    if isinstance(v, dict): return {k: plain(x) for k, x in sorted(v.items())}
    if isinstance(v, list): return [plain(x) for x in v]
    if isinstance(v, str) and v.startswith('Work/'): return rx.stem(v)
    if isinstance(v, float): return round(v, 4)
    return v


def read_spawners(romfs):
    files = {f: romfs.read(f) for f in romfs.files(AUTO_DIR)}
    p, scenes = Params(files), []
    for f in romfs.files('Banc/GameBancParam'):
        listed = romfs.byml(f).get('EnemyAutoPlacementParams')
        if listed is not None: scenes.append({'map': rx.stem(f), 'settings': [rx.stem(x) for x in listed]})
    used, settings = {s for r in scenes for s in r['settings']}, []
    for f in sorted(files):
        v = plain(p.resolved(f))
        for key in ('CreateType', 'GuayFlockLocationType'):
            if key in v: v[key] = {'hash': int(v[key]), 'name': NAMED.get(v[key])}
        settings.append({'name': rx.stem(f), 'parents': [rx.stem(c) for c in p.chain(f)[1:]], 'listedByAMap': rx.stem(f) in used,
                         'actor': v.pop('ActorName', None), 'strongActor': v.pop('StrongActorName', None), 'values': v})
    return scenes, settings


def read_tombstone(romfs):
    p = Params(romfs.actor_pack(TOMBSTONE), romfs.pack(rx.SHARED_PACK))
    f = next(f for f in sorted(p.files) if f.endswith('.game__object__TombstoneDropManagementActorParam.bgyml'))
    return [{'actor': rx.stem(r['DropActor']), 'probability': r.get('DropProbability'), 'maxExist': r.get('MaxExistNum')} for r in p.resolved(f)['DropActorTable']]


def read_reset_keys(romfs):
    """{64-bit key: ResetTypeValue} from the game's own save-data list."""
    f = next(f for f in romfs.files('GameData') if f.endswith('.byml.zs'))
    return {k['Hash']: k['ResetTypeValue'] for k in romfs.byml(f)['Data']['Bool64bitKey']}


def read_event_names(romfs):
    """{enemy: [event charts that name it]}; an update's second copy ('X.110') counts as X."""
    out = defaultdict(set)
    for f in romfs.files('Event/EventFlow', '.bfevfl.zs'):
        for m in set(EVENT_NAME.findall(romfs.read(f))): out[m.decode()].add(re.sub(r'\.\d{3}$', '', f.rsplit('/', 1)[-1][:-len('.bfevfl.zs')]))
    return {k: sorted(v) for k, v in out.items()}


def read_actor_info(romfs):
    f = next(f for f in romfs.files('RSDB') if '/GameActorInfo.' in f)
    return {r['__RowId']: r for r in romfs.byml(f)}


# ---- joining

def add_resets(enemies, actors, keys):
    for r in enemies:
        i = int(r['id'])
        r['reset'] = {'setting': (actors.get(r['actor']) or {}).get('setting'), 'idKey': keys.get(i), 'idXor2Key': keys.get(i ^ 2)}


def reset_check(ids, actors, keys):
    """Which reset type goes with which setting, over every placed object of the game, not only enemies."""
    tally = Counter((actors[a]['setting'] or 'none', keys[i]) for a, i in ids if a in actors and i in keys)
    return [{'setting': s, 'resetType': t, 'placements': n} for (s, t), n in sorted(tally.items())]


def reset_table(enemies, actors, info):
    out = []
    for s in sorted({a['setting'] for n, a in actors.items() if is_enemy(n)}, key=lambda x: x or '~'):
        kinds, rows = [n for n, a in actors.items() if is_enemy(n) and a['setting'] == s], [r for r in enemies if r['reset']['setting'] == s]
        tally = lambda key: [{'resetType': k, 'placements': n} for k, n in sorted(Counter(r['reset'][key] for r in rows).items(), key=lambda x: (x[0] is None, x[0] or 0))]
        out.append({'setting': s, 'kinds': len(kinds), 'kindsWithIsRespawn': sum(bool(info.get(k, {}).get('IsRespawn')) for k in kinds),
                    'placements': len(rows), 'idKey': tally('idKey'), 'idXor2Key': tally('idXor2Key')})
    return out


def kind_table(enemies, actors, info, summons, settings, tomb, named, events, community_kinds):
    placed = Counter(r['actor'] for r in enemies)
    outside = Counter(r['actor'] for r in enemies if not r['scene'].startswith(GALLERY))
    by_parent, by_manager, heirs = defaultdict(set), defaultdict(set), Counter()
    for s in summons: by_parent[s['child']].add(s['parent'])
    for s in settings:
        if s['listedByAMap']:
            for a in (s['actor'], s['strongActor']):
                if a: by_manager[a].add(s['name'])
    for t in tomb:
        if is_enemy(t['actor']): by_manager[t['actor']].add(TOMBSTONE)
    for a in actors.values(): heirs.update(a['parents'])
    out = []
    for name in sorted(n for n in actors if is_enemy(n)):
        a = actors[name]
        origins = [o for o, yes in (('placed', placed[name]), ('summoned', by_parent[name]), ('manager', by_manager[name])) if yes]
        reason = None
        if not origins:
            reason = 'not placed, and no holder, shooter or spawner setting names it'
            if heirs[name]: reason += f'; {heirs[name]} other actors inherit from it'
        counter, counts = a.get('defeat', (None, None))
        out.append({'actor': name, 'origins': origins, 'unknownReason': reason, 'placed': placed[name], 'placedOutsideGallery': outside[name],
                    'summonedBy': sorted(by_parent[name]), 'spawnedBy': sorted(by_manager[name]), 'namedInLogicOf': named.get(name, []),
                    'namedInEvents': events.get(name, []) if not origins else None,
                    'respawnSetting': a['setting'], 'isRespawn': info.get(name, {}).get('IsRespawn'), 'maxLife': info.get(name, {}).get('MaxLife'),
                    'defeatCounter': counter, 'countsOnDeath': counts,
                    'communityRespawn': (community_kinds.get(name) or {}).get('dies') if (community_kinds.get(name) or {}).get('source') == 'vanilla' else None})
    return out


def compare(enemies, kinds, community):
    """Join the community placements by exact 64-bit id and explain every number."""
    vanilla = [p for p in community['placements'] if p['source'] == 'vanilla']
    ours, listed = defaultdict(list), {r['id'] for r in community['scene_index']}
    for r in enemies: ours[int(r['id'])].append(r)
    stats, used = community['actor_stats'], sorted({p['kind'] for p in vanilla})
    life = {k['actor']: k['maxLife'] for k in kinds}
    c, maps, unlisted, unmatched, joined = Counter(), Counter(), Counter(), [], set()
    for p in vanilla:
        i = int(p['hash'], 16); rows = ours.get(i)
        c['listed' if i in listed else 'unlisted'] += 1
        if not rows: unmatched.append({'id': str(i), 'actor': p['kind'], 'map': p['map']}); continue
        joined.add(i)
        c['matched'] += 1
        c['sameActor'] += all(r['actor'] == p['kind'] for r in rows)
        c['sameRoom'] += all(r['room'] == p['room'] for r in rows)
        c['samePosition'] += any(max(abs(x - y) for x, y in zip(r['pos'], p['pos'])) < 0.01 for r in rows)
        c['sameAge'] += all((r['age'] or 'both') == p['age'] for r in rows)
        if i not in listed:
            unlisted[rows[0]['scene']] += 1
            c['unlistedBare'] += all(not r['params'] and r['room'] is None and not r['logic'] for r in rows)
        if not any(r['map'] == p['map'] or r['map'].startswith(p['map'] + '_') for r in rows): maps[(p['map'], rows[0]['map'])] += 1
        for r in rows: r['community'] = {'map': p['map'], 'age': p['age']}
    for r in enemies: r.setdefault('community', None)
    extra = Counter(r['actor'] for r in enemies if int(r['id']) not in joined and not r['scene'].startswith(GALLERY))
    missing = [k for k in used if k not in stats]
    differ = [{'actor': k['actor'], 'community': k['communityRespawn'], 'setting': k['respawnSetting']} for k in kinds
              if k['communityRespawn'] in ('respawns_on_load', 'always_respawns') and (k['communityRespawn'] == 'always_respawns') != (k['respawnSetting'] == 'AlwaysRespawn')]
    return {
        'vanillaPlacements': len(vanilla), 'excludedExtraPlacements': len(community['placements']) - len(vanilla),
        'excludedCustomKinds': sum(k['source'] != 'vanilla' for k in community['kinds'].values()),
        'inPublicSceneList': c['listed'], 'missingFromPublicSceneList': c['unlisted'],
        'missingButInGameFiles': c['unlisted'] - len(unmatched), 'missingWithoutParamsOrLogic': c['unlistedBare'],
        'missingByScene': [{'scene': s, 'placements': n} for s, n in sorted(unlisted.items())],
        'matchedInGameFiles': c['matched'], 'sameActor': c['sameActor'], 'sameRoom': c['sameRoom'], 'samePosition': c['samePosition'], 'sameAge': c['sameAge'],
        'unmatched': unmatched,
        'mapNameDifferences': [{'community': a, 'gameFile': b, 'placements': n} for (a, b), n in sorted(maps.items())],
        'kindsUsed': len(used), 'kindsWithPublicStats': len(used) - len(missing), 'kindsWithMaxLifeInGameFiles': sum(life.get(k) is not None for k in used),
        'kindsWithoutPublicStats': [{'actor': k, 'maxLife': life.get(k)} for k in missing],
        'placementsNotInCommunityList': sum(extra.values()), 'placementsNotInCommunityListByActor': [{'actor': a, 'placements': n} for a, n in sorted(extra.items(), key=lambda x: (-x[1], x[0]))],
        'respawnDisagreements': differ}


def build(romfs, community=None):
    s = read_scenes(romfs)
    actors, summons, named, failed = read_actors(romfs)
    maps, settings = read_spawners(romfs)
    tomb, info, enemies = read_tombstone(romfs), read_actor_info(romfs), s['enemies']
    keys = read_reset_keys(romfs); add_resets(enemies, actors, keys)
    for m in summons: m['parentPlaced'], m['childPlaced'] = s['placed'][m['parent']], s['placed'][m['child']]
    kinds = kind_table(enemies, actors, info, summons, settings, tomb, named, read_event_names(romfs), (community or {}).get('kinds', {}))
    comparison = compare(enemies, kinds, community) if community else None
    if not community:
        for r in enemies: r['community'] = None
    ids = defaultdict(list)
    for r in enemies: ids[r['id']].append(r['scene'])
    has = lambda key: sum(key in r['params'] for r in enemies)
    counts = {
        'sceneFiles': s['files'], 'placements': len(enemies), 'distinctIds': len(ids), 'placedKinds': len({r['actor'] for r in enemies}), 'kinds': len(kinds),
        'galleryPlacements': sum(r['scene'].startswith(GALLERY) for r in enemies),
        'byAgeOfSceneFile': {str(k).lower() if k else 'oneFileForTheMap': n for k, n in sorted(Counter(r['age'] for r in enemies).items(), key=lambda x: str(x[0]))},
        'withLogicModule': sum(bool(r['logic']) for r in enemies), 'logicModules': len({l for r in enemies for l in r['logic']}),
        'withPresenceFlag': sum(r['presence'] is not None for r in enemies), 'intendedForEvent': has('IsIntendedForEventAppear'),
        'nocturnal': has('Enemy_Skulltula_Gold_Nocturnal') + has('Enemy_Guay_Nocturnal'),
        'kindsByOrigin': {'+'.join(k) or 'unknown': n for k, n in sorted(Counter(tuple(k['origins']) for k in kinds).items())},
        'actorsNeverPlaced': sum(not s['placed'][a] for a in info), 'actorsInGameActorInfo': len(info),
        'otherObjectLinksToEnemies': s['otherLinks'], 'unreadActorPacks': len(failed), 'masterQuestFilesExcluded': len(romfs.files('AoC1')) if (romfs.root / 'AoC1').is_dir() else 0}
    return {
        'build': '1.1.1', 'buildId': BUILD_ID, 'confidence': 'likely',
        'method': 'Read from a local copy of the 1.1.1 data files with tools/build_enemy_spawns.py, then compared with community tables by exact 64-bit placement id. Static files only: nothing here was checked in the running game.',
        'counts': counts, 'comparison': comparison, 'resetSettings': reset_table(enemies, actors, info),
        'resetTypesAllObjects': reset_check(s['ids'], actors, keys),
        'spawners': {'maps': maps, 'settings': settings, 'stalchildAreas': s['areas'], 'guayAnchors': s['anchors'],
                     'forbidAreas': [{'scene': k, 'areas': n} for k, n in sorted(s['forbid'].items())],
                     'tombstones': {'actor': TOMBSTONE, 'placements': s['tombstones'], 'table': tomb}},
        'summons': summons, 'groups': s['groups'],
        'sharedIds': [{'id': i, 'scenes': v} for i, v in sorted(ids.items(), key=lambda x: int(x[0])) if len(v) > 1],
        'kinds': kinds, 'placements': enemies}


def dump(data):
    """Two-space JSON, but each row of a list of objects on one line: readable diffs, small file."""
    one = lambda v: json.dumps(v, ensure_ascii=False, separators=(', ', ': '))
    def put(v, pad):
        if isinstance(v, dict) and v and any(isinstance(x, (dict, list)) for x in v.values()):
            return '{\n' + ',\n'.join(f'{pad}  {one(k)}: {put(x, pad + "  ")}' for k, x in v.items()) + f'\n{pad}}}'
        if isinstance(v, list) and v and isinstance(v[0], dict): return '[\n' + ',\n'.join(f'{pad}  {one(x)}' for x in v) + f'\n{pad}]'
        return one(v)
    return put(data, '') + '\n'


def load_community(folder):
    read = lambda key: json.loads((Path(folder) / SOURCES[key][0] / SOURCES[key][1]).read_text(encoding='utf-8'))
    return {k: read(k) for k in SOURCES}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--romfs', required=True); ap.add_argument('--community'); ap.add_argument('--out', required=True)
    o = ap.parse_args()
    r = rx.romfs_from(o.romfs); rx.require_build(r)
    data = build(r, load_community(o.community) if o.community else None)
    Path(o.out).write_text(dump(data), encoding='utf-8', newline='\n')
    print(json.dumps(data['counts'], indent=1))
    if data['comparison']: print(json.dumps({k: v for k, v in data['comparison'].items() if not isinstance(v, list)}, indent=1))


if __name__ == '__main__': main()
