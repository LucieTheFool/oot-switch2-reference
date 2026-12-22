"""Build data/actor-registry.json: every actor pack with its parent, category and gameplay components.

    python tools/build_actor_registry.py --romfs DIR [--baseline FILE] [--out FILE]

DIR is your own extracted 1.1.1 romfs folder and is only read. --baseline is the public 1.0.0
actor_stats.json; with it the `comparison` block is filled in. See docs/actor-registry.md.
"""
import argparse, json, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from romfs import file_path, romfs_from
from romfs_extract import REPO, actor_files, actor_param, require_build, scene_files, stem

BUILD_ID = 'E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348'
# Components that make an actor take part in play. The rest (model, sound, streaming...) is scenery plumbing.
GAMEPLAY = ('LifeRef', 'WeaponRef', 'BowRef', 'HookshotRef', 'ShieldRef', 'ArmorRef', 'ShooterRef', 'ShootableRef', 'PlayerRef',
            'GameBalanceClientRef', 'DropRef', 'PouchContentRef', 'LiftableRef', 'RidableRef', 'HorseRef', 'ShopRef', 'NpcInfoParam',
            'AIInfoRef', 'ReactionRef', 'SensorHitRef', 'DeathRef', 'GameParameterTableRef')
# Having one of these earns an actor a detail record.
DETAIL = ('LifeRef', 'WeaponRef', 'BowRef', 'HookshotRef', 'ShieldRef', 'ArmorRef', 'ShooterRef', 'ShootableRef', 'PlayerRef',
          'GameBalanceClientRef', 'PouchContentRef', 'RidableRef', 'HorseRef')
# First match wins. The game has no category field (every actor's class is GameActor), so this is by name.
CATEGORIES = (
    ('compendium', lambda n: '_Dictionary' in n),
    ('link', lambda n: n.startswith('Player_')),
    ('boss', lambda n: n.startswith('Enemy_DungeonBoss')),
    ('mid-boss', lambda n: n.startswith('Enemy_MiddleBoss')),
    ('enemy', lambda n: n.startswith('Enemy_')),
    ('npc', lambda n: n.startswith(('Npc_', 'NPC_'))),
    ('animal', lambda n: n.startswith(('Animal_', 'EnvironmentalAnimal_'))),
    ('equipment', lambda n: n.startswith(('Weapon_', 'Armor_'))),
    ('item', lambda n: n.startswith(('Item_', 'Pouch_', 'Shop_'))),
    ('terrain', lambda n: n.startswith(('Land_', 'HrlField_', 'CmnTex_'))),
    ('object', lambda n: n.startswith(('Obj_', 'FldObj_', 'TBox_'))),
    ('cutscene', lambda n: n.startswith('Dm_')),
    ('effect-or-sound', lambda n: n.startswith(('EftLoc_', 'Eftloc_', 'BGM_', 'SoundLocator_'))),
)


def category(name, components=()):
    for c, test in CATEGORIES:
        if test(name): return c
    return 'projectile' if 'ShootableRef' in components else 'other'


def table(romfs, name):
    """{actor: row} of one resource database table."""
    files = [f for f in romfs.files('RSDB') if f.startswith(f'RSDB/{name}.Product.')]
    return {stem(r['__RowId']): r for r in romfs.byml(files[0])}


def component_origin(p, actor):
    """{component: {'file', 'from', 'replaces'}} plus the components an actor switched off.

    A parent's component counts until something nearer states it again. An empty reference means
    'explicitly none', which is not the same as never stated."""
    chain, seen = p.chain(actor_param(actor)), {}
    for depth, path in enumerate(chain):
        for k, v in ((p.own(path) or {}).get('Components') or {}).items():
            if isinstance(v, str): seen.setdefault(k, []).append((depth, stem(path), file_path(v) if v else ''))
    out, off = {}, []
    for k, stated in seen.items():
        _, by, f = stated[0]
        if not f: off.append(k); continue
        out[k] = {'file': f, 'from': None if by == actor else by, 'replaces': stated[1][1] if len(stated) > 1 else None}
    return out, sorted(off)


def max_life(p, life_file, info):
    """(value, where it is stated). Never invents a number: no source gives (None, None)."""
    life = p.resolved(life_file) or {}
    q = life.get('LifeParameters')
    own = (p.resolved(file_path(q)) or {}).get('MaxLife') if q else None
    if own is not None: return own, 'life-file'
    if info.get('MaxLife') is not None: return info['MaxLife'], 'resource-database'
    return None, None


def placements(romfs):
    n = Counter()
    for _, root in scene_files(romfs):
        for a in root.get('Actors') or []: n[a.get('Gyaml', '')] += 1
    return n


def build(romfs):
    info, pouch, placed = table(romfs, 'GameActorInfo'), table(romfs, 'PouchActorInfo'), placements(romfs)
    actors, details, failed, problems, deepest = {}, {}, [], [], 0
    not_in_pack, disagree, life_from, switched_off = Counter(), [], Counter(), 0
    for name, p in actor_files(romfs, failed):
        try: chain = p.chain(actor_param(name))
        except ValueError as e: problems.append({'actor': name, 'problem': str(e)}); continue
        if any(p.own(c) is None for c in chain):
            problems.append({'actor': name, 'problem': 'a parent file is in neither pack'}); continue
        comp, off = component_origin(p, name)
        switched_off += len(off)
        parents = [stem(c) for c in chain[1:]]
        deepest = max(deepest, len(parents))
        actors[name] = {'parent': parents[0] if parents else None, 'category': category(name, comp), 'placed': placed.get(name, 0),
                        'gameplay': [k for k in GAMEPLAY if k in comp]}
        for k, c in comp.items():
            if c['file'].endswith('.bgyml') and p.own(c['file']) is None: not_in_pack[k] += 1
        gpt = p.resolved(comp['GameParameterTableRef']['file']) if 'GameParameterTableRef' in comp else None
        attack = ((gpt or {}).get('Components') or {}).get('gamebalance_AttackParam')
        if not (attack or any(k in comp for k in DETAIL)): continue
        row = info.get(name, {})
        life, src = max_life(p, comp['LifeRef']['file'], row) if 'LifeRef' in comp else (None, None)
        if 'LifeRef' in comp:
            life_from[str(src)] += 1
            if row.get('MaxLife') is not None and row['MaxLife'] != life: disagree.append(name)
        details[name] = {
            'parents': parents, 'maxLife': life, 'maxLifeFrom': src, 'affiliation': row.get('DefaultAffiliation'),
            'pouchCategory': pouch.get(name, {}).get('PouchCategory'), 'attackFile': stem(file_path(attack)) if attack else None,
            'components': {k: {'file': stem(comp[k]['file']), **{q: comp[k][q] for q in ('from', 'replaces') if comp[k][q]}} for k in GAMEPLAY if k in comp},
            'switchedOff': [k for k in off if k in GAMEPLAY]}
    summary = {
        'actorPacks': len(actors), 'withParent': sum(a['parent'] is not None for a in actors.values()),
        'parentWithoutOwnPack': sorted({a['parent'] for a in actors.values() if a['parent'] and a['parent'] not in actors}),
        'problems': problems, 'unreadablePacks': [f[0] for f in failed],
        'deepestChain': deepest,
        'placedActors': sum(a['placed'] > 0 for a in actors.values()), 'placements': sum(placed.values()),
        'placedWithoutPack': sorted(set(placed) - set(actors)),
        'notInDatabase': sorted(set(actors) - set(info)),
        'categories': dict(sorted(Counter(a['category'] for a in actors.values()).items())),
        'details': len(details), 'switchedOffComponents': switched_off, 'maxLifeFrom': dict(sorted(life_from.items())), 'maxLifeDisagreements': disagree,
        'componentFilesNotInPacks': dict(sorted(not_in_pack.items()))}
    return actors, details, summary


BASE_SKIP = ('Land_', 'EftLoc_', 'Eftloc_', 'BGM_', 'SoundLocator_', 'CmnTex_', 'HrlField_')


def compare(actors, details, baseline):
    """How the public table's keys relate to the actor packs. It is a selection, not an actor list."""
    names = {k for k in baseline if k != '_Global'}
    same_rule = {n for n, d in details.items() if not n.startswith(BASE_SKIP) and '_Dictionary' not in n
                 and (d['attackFile'] or 'WeaponRef' in d['components'] or 'PlayerRef' in d['components'] or d['maxLifeFrom'] == 'life-file')}
    return {'baselineEntries': len(baseline), 'notAnActor': sorted(set(baseline) - names), 'actorEntries': len(names),
            'inPacks': len(names & set(actors)), 'missingHere': sorted(names - set(actors)), 'withDetailHere': len(names & set(details)),
            'baselineCategories': dict(sorted(Counter(v.get('category') for k, v in baseline.items()).items())),
            'combatActorsNotInBaseline': sorted(same_rule - names),
            'detailActorsNotInBaseline': len(set(details) - names)}


def dumps(doc, rows=()):
    """Readable JSON with one record per line for the big tables."""
    enc = lambda v: json.dumps(v, ensure_ascii=False, separators=(', ', ': '))
    parts = []
    for k, v in doc.items():
        if k in rows and isinstance(v, dict): body = '{\n' + ',\n'.join(f'  {enc(a)}: {enc(b)}' for a, b in v.items()) + '\n }'
        elif k in rows: body = '[\n' + ',\n'.join('  ' + enc(b) for b in v) + '\n ]'
        else: body = json.dumps(v, ensure_ascii=False, indent=1).replace('\n', '\n ')
        parts.append(f' {enc(k)}: {body}')
    return '{\n' + ',\n'.join(parts) + '\n}\n'


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--romfs'); ap.add_argument('--baseline'); ap.add_argument('--out', default=str(REPO / 'data/actor-registry.json'))
    a = ap.parse_args(argv)
    romfs = romfs_from(a.romfs)
    require_build(romfs)
    actors, details, summary = build(romfs)
    base = json.loads(Path(a.baseline).read_text(encoding='utf8')) if a.baseline else None
    doc = {
        'build': '1.1.1', 'buildId': BUILD_ID, 'confidence': 'likely',
        'method': 'Read from the actor packs of a local 1.1.1 copy with tools/build_actor_registry.py. Static files only: nothing here was checked in the running game.',
        'sources': [{'project': 'tustin2121/OoT26-docs', 'commit': '4466f1a18c955d4e9af4e2b178c8b798f6464495', 'path': 'src/data/1.0.0/actor_stats.json', 'gameVersion': '1.0.0', 'usedFor': 'comparison only'},
                    {'project': 'mrissaoussama/oot26-save-editor', 'commit': 'fe630bb3539c88c5525d3e37bc36bd0c203e2815', 'path': 'tools/build_actor_stats.py', 'gameVersion': None, 'usedFor': 'how the public table picks its actors'}],
        'categoryBasis': 'inferred from the actor name; the game files have no category field',
        'summary': summary, 'comparison': compare(actors, details, base) if base else None, 'actors': actors, 'details': details}
    Path(a.out).write_text(dumps(doc, ('actors', 'details')), encoding='utf8', newline='\n')
    print(json.dumps({k: v if not isinstance(v, (list, dict)) or len(v) < 25 else len(v) for k, v in {**summary, **(doc['comparison'] or {})}.items()}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
