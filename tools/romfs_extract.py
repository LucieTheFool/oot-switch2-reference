"""Extract facts from your own local copy of the game's data files, and compare them with a
published 1.0.0 baseline.

    python tools/romfs_extract.py manifest --romfs DIR [--json]
    python tools/romfs_extract.py extract  --romfs DIR --out DIR [--only scenes,events] [--dry-run]
    python tools/romfs_extract.py compare  --extract DIR --baseline DIR [--write FILE] [--publish --romfs DIR]

extract writes full tables to a private folder: never into this repository, except under the
ignored local/. compare --publish writes only counts, digests, identifiers and parameter names
(data/remake-extract.json). The romfs folder is only ever read. See docs/remake-extract.md.
"""
import argparse, hashlib, json, math, re, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evfl
from romfs import SHARED_PACK, FormatError, Params, file_path, romfs_from

REPO = Path(__file__).resolve().parent.parent
BUILD, PRODUCT = '1.1.1', '111'
TABLES = ('actors', 'scenes', 'spawns', 'drops', 'interactions', 'events')
FOLDERS = ('AI', 'AISchedule', 'Banc', 'Component', 'Event/EventFlow', 'GameBalance', 'GameParameter', 'Logic', 'Pack/Actor', 'RSDB', 'Scene', 'Sequence')
STAT_DIRS = ('Life/', 'GameBalance/', 'GameParameter/', 'Player/', 'BSA/MovementParam/', 'Drop/', 'Component/LifeParam/', 'Component/WeaponParam/',
             'Component/DropParam/', 'Component/ShooterParam/', 'Component/GameBalanceClientParam/', 'Component/PouchContentParam/', 'Component/BulletParam/')
FOLIAGE_PACK = 'Pack/FoliageDropParam.pack.zs'
PLACED_DROP = ('Drop__DropTable', 'Drop__DropActor', 'Drop__DropActor_Substitute', 'Drop__CheckActor', 'DropViewActor',
               'ScrubDeku_ItemDropGameDataFlag', 'GetEventName', 'IsEnableRepeatOpen')


# ---- which game version is this?

def product(romfs):
    """The version in the resource database's file names, e.g. '111'. Mixed versions are refused."""
    found = {m.group(1) for f in romfs.files('RSDB') if (m := re.search(r'\.Product\.(\d+)\.', f))}
    if len(found) != 1:
        raise SystemExit(f'cannot tell the game version: RSDB names {sorted(found) or "no version"}')
    return found.pop()


def require_build(romfs):
    got = product(romfs)
    if got != PRODUCT:
        raise SystemExit(f'this folder is Product.{got}, but these tools and tables are for {BUILD} (Product.{PRODUCT})')


def manifest(romfs):
    """Counts, sizes and one digest per folder: enough to tell two copies apart, no file content."""
    out = {}
    for folder in FOLDERS:
        h, n, size = hashlib.sha256(), 0, 0
        for f in romfs.files(folder) if (romfs.root / folder).is_dir() else []:
            data = romfs.raw(f)
            h.update(f'{f}\0{hashlib.sha256(data).hexdigest()}\n'.encode()); n += 1; size += len(data)
        out[folder] = {'files': n, 'bytes': size, 'sha256': h.hexdigest()}
    return out


# ---- extractors: each returns {'rows' or named tables, 'failed': [...]}

def stem(path): return path.rsplit('/', 1)[-1].split('.')[0]


def scene_files(romfs):
    """(scene name, root) of every placement file, failures collected in the caller's list."""
    for f in romfs.files('Banc', '.bcett.byml.zs'):
        yield stem(f), romfs.byml(f)


def logic_users(root):
    """{placement id: [logic module names]} of one placement file."""
    out = {}
    for g in root.get('AiGroups') or []:
        for r in g.get('References') or []:
            out.setdefault(r.get('Reference'), []).append(g.get('Logic', '').rsplit('/', 1)[-1].replace('.ain', ''))
    return out


def scenes(romfs):
    rows = []
    for scene, root in scene_files(romfs):
        logic = logic_users(root)
        for a in root.get('Actors') or []:
            rows.append({'scene': scene, 'actor': a.get('Gyaml', ''), 'name': a.get('Name', ''), 'id': a.get('Hash'), 'pos': a.get('Translate') or [],
                         'rot': a.get('Rotate') or [], 'scale': a.get('Scale') or [], 'params': a.get('Dynamic') or {}, 'logic': logic.get(a.get('Hash'), [])})
    return {'rows': rows}


def yaw(rot):
    """Heading in radians of an XYZ rotation; (pi, y, pi) faces the same way as (0, pi - y, 0)."""
    if not rot: return 0.0
    x, y, z = rot
    if abs(abs(x) - math.pi) < 0.01 and abs(abs(z) - math.pi) < 0.01: y = math.pi - y
    return math.atan2(math.sin(y), math.cos(y))


def spawns(romfs):
    maps = {stem(f) for f in romfs.files('Banc/GameBancParam')}
    rows = []
    for scene, root in scene_files(romfs):
        base, _, part = scene.rpartition('_')
        if base not in maps or part not in ('Static', 'Dynamic'): continue
        for a in root.get('Actors') or []:
            if a.get('Gyaml') == 'StartPos' and a.get('Translate'):
                rows.append({'map': base, 'file': part, 'name': a.get('Name') or '', 'id': a.get('Hash'), 'pos': a['Translate'], 'yaw': round(yaw(a.get('Rotate')), 4)})
    return {'rows': rows}


def actor_files(romfs, failed):
    """(actor, Params) of every actor pack."""
    shared = romfs.pack(SHARED_PACK)
    for f in romfs.files('Pack/Actor', '.pack.zs'):
        try: yield stem(f), Params(romfs.pack(f), shared)
        except FormatError as e: failed.append([f, str(e)])


def actor_param(actor): return f'Actor/{actor}.engine__actor__ActorParam.bgyml'


def actors(romfs):
    """Parent chain, components and every gameplay parameter file an actor's own pack holds."""
    out, failed = {}, []
    for name, p in actor_files(romfs, failed):
        try:
            chain, resolved = p.chain(actor_param(name)), p.resolved(actor_param(name))
            out[name] = {'parents': [stem(c) for c in chain[1:]], 'complete': resolved is not None,
                         'components': {k: file_path(v) for k, v in ((resolved or {}).get('Components') or {}).items() if isinstance(v, str)},
                         'files': {f: p.resolved(f) for f in sorted(p.files) if f.endswith('.bgyml') and f.startswith(STAT_DIRS)}}
        except FormatError as e: failed.append([name, str(e)])
    return {'actors': out, 'failed': failed}


def drops(romfs):
    tables, subs, users, failed = {}, {}, {}, []
    for name, p in actor_files(romfs, failed):
        ref = ((p.resolved(actor_param(name)) or {}).get('Components') or {}).get('DropRef')
        param = p.resolved(file_path(ref)) if ref else None
        listed = [file_path(t) for t in (param or {}).get('DropTableResourceList') or []]
        if listed: users[name] = [stem(t) for t in listed]
        for t in listed:
            table = p.resolved(t)
            if table is None: failed.append([name, f'missing drop table {stem(t)}']); continue
            tables[stem(t)] = {**{k: v for k, v in table.items() if k != 'SubTableList'}, 'subs': [stem(s) for s in table.get('SubTableList') or []]}
            for s in table.get('SubTableList') or []:
                sub = p.resolved(file_path(s))
                if sub is None: failed.append([name, f'missing drop subtable {stem(s)}'])
                else: subs[stem(s)] = sub
    p, foliage = Params(romfs.pack(FOLIAGE_PACK), romfs.pack(SHARED_PACK)), {}
    for f in sorted(p.files):
        if f.startswith('Drop/DropTable/'):
            table = p.resolved(f)
            tables.setdefault(stem(f), {**{k: v for k, v in table.items() if k != 'SubTableList'}, 'subs': [stem(s) for s in table.get('SubTableList') or []]})
        elif f.startswith('Drop/DropSubTable/'): subs.setdefault(stem(f), p.resolved(f))
        elif f.startswith('Game/FoliageDropParam/'): foliage[stem(f)] = p.resolved(f)
    placed = []
    for r in scenes(romfs)['rows']:
        params = {k: v for k, v in r['params'].items() if k in PLACED_DROP}
        if r['actor'] in users or any(k.startswith('Drop') or 'ItemDrop' in k for k in params):
            placed.append({'scene': r['scene'], 'actor': r['actor'], 'id': r['id'], 'params': params})
    return {'tables': tables, 'subs': subs, 'actors': users, 'foliage': foliage, 'placed': placed, 'failed': failed}


def interactions(romfs):
    """The attention clients (talk, lock-on, look...) of every actor. Types are 32-bit name hashes."""
    out, failed = {}, []
    for name, p in actor_files(romfs, failed):
        ref = ((p.resolved(actor_param(name)) or {}).get('Components') or {}).get('AttentionSenderRef')
        param = p.resolved(file_path(ref)) if ref else None
        rows = []
        for c in (param or {}).get('ClientList') or []:
            client = p.resolved(file_path(c))
            if client is None: failed.append([name, f'missing client {stem(c)}'])
            else: rows.append({'client': stem(c), **client})
        if rows: out[name] = rows
    return {'actors': out, 'failed': failed}


def events(romfs):
    """Which event entry point calls what, with which parameters."""
    rows, calls, flows, copies, failed = [], [], {}, [], []
    for f in romfs.files('Event/EventFlow', '.bfevfl.zs'):
        base = f.rsplit('/', 1)[-1][:-len('.bfevfl.zs')]  # some names contain dots
        plain = re.sub(r'\.\d{3}\.bfevfl\.zs$', '.bfevfl.zs', f)  # an update's file, also stored under its plain name
        if plain != f and (romfs.root / plain).is_file() and romfs.read(plain) == romfs.read(f): copies.append(base); continue
        try: charts = evfl.flows(romfs.read(f))
        except FormatError as e: failed.append([base, str(e)]); continue
        for c in charts:
            flows[base] = {'entries': sorted(c['entries']), 'events': len(c['events'])}
            reach = evfl.reach(c)
            for i, e in enumerate(c['events']):
                where = reach.get(i, [])
                if e['type'] in ('subflow', 'callswitch'): calls.append({'flow': base, 'from': where, 'to': [e['flow'] or base, e['entry']]})
                elif 'call' in e: rows.append({'flow': base, 'from': where, 'kind': e['type'], 'actor': e['actor'], 'call': e['call'], 'params': e['params']})
    return {'flows': flows, 'rows': rows, 'calls': calls, 'updateCopies': copies, 'failed': failed}


EXTRACTORS = {'actors': actors, 'scenes': scenes, 'spawns': spawns, 'drops': drops, 'interactions': interactions, 'events': events}


def private_folder(path):
    """Where full tables may go: outside the repository, or under its ignored local/."""
    p = Path(path).resolve()
    if p == REPO or (REPO in p.parents and REPO / 'local' not in [p, *p.parents]):
        raise SystemExit('full tables are private: choose a folder outside this repository, or under local/')
    return p


def dump(value): return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), default=lambda b: b.hex()) + '\n'


def run_extract(romfs, out, only, dry):
    require_build(romfs)
    for name in only:
        table = {'build': BUILD, 'table': name, **EXTRACTORS[name](romfs)}
        text = dump(table)
        sizes = ', '.join(f'{k} {len(v)}' for k, v in table.items() if isinstance(v, (list, dict)))
        print(f'{name}: {sizes}; sha256 {hashlib.sha256(text.encode()).hexdigest()[:16]}' + (' (dry run)' if dry else ''))
        if not dry:
            out.mkdir(parents=True, exist_ok=True)
            (out / f'{name}.json').write_text(text, encoding='utf-8', newline='\n')


# ---- comparison with the public 1.0.0 tables

_hashes = {}


def murmur3(text):
    if text not in _hashes:
        import mmh3
        _hashes[text] = mmh3.hash(text.encode(), 0, signed=False)
    return _hashes[text]


def flat(v, path=()):
    """{path: leaf} the way the baseline flattens files: lists of plain values stay whole."""
    if isinstance(v, dict): return {p: x for k, y in v.items() for p, x in flat(y, (*path, str(k))).items()}
    if isinstance(v, list) and v and all(isinstance(x, (dict, list)) for x in v):
        return {p: x for i, y in enumerate(v) for p, x in flat(y, (*path[:-1], f'{path[-1]}[{i}]')).items()}
    return {path: v}


def hashed(path):
    """A field path with every part as a 32-bit hash: game files hold some keys only as hashes, and
    the baseline writes those as the name they stand for, or as '#123'."""
    out = []
    for part in path:
        name, bracket, index = part.partition('[')
        number = name.lstrip('#')
        out.append((int(number) if number.isdigit() else murmur3(name), bracket + index))
    return tuple(out)


def differences(new, old):
    """(baseline fields that differ or are gone, fields only in new, fields compared). `old` is already flat."""
    a = {hashed(p): ('.'.join(p), v) for p, v in flat(new).items()}
    b = {hashed(k.split('.')): (k, v) for k, v in old.items()}
    return [k for h, (k, v) in b.items() if h not in a or not same(a[h][1], v)], [k for h, (k, _) in a.items() if h not in b], len(b)


def same(a, b):
    """Equal values; the baseline writes some 32-bit hashes as the name they stand for."""
    if a == b: return True
    if isinstance(b, str) and isinstance(a, int) and not isinstance(a, bool): return murmur3(b) == a & 0xffffffff
    if isinstance(a, float) and isinstance(b, (int, float)): return math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-9)
    if isinstance(a, list) and isinstance(b, list): return len(a) == len(b) and all(map(same, a, b))
    return isinstance(a, str) and isinstance(b, str) and a.rsplit('/', 1)[-1].split('.')[0] == b


def canon(row_params):
    """Parameter keys of a baseline row may be hash spellings ('#123'); make both sides comparable."""
    return {str(k).lstrip('#'): v for k, v in row_params.items()}


def compare_rows(new, old, key, fields):
    """Rows matched by key: ids only on one side, and which fields differ. Duplicates are compared as sets."""
    a, b = {}, {}
    for side, rows in ((a, new), (b, old)):
        for r in rows: side.setdefault(key(r), []).append(r)
    changed = []
    for k in sorted(set(a) & set(b), key=str):
        diff = sorted({f for f, get in fields.items() if sorted(map(dump, map(get, a[k]))) != sorted(map(dump, map(get, b[k])))})
        if diff: changed.append((k, diff))
    return {'new': len(new), 'baseline': len(old), 'newKeys': len(a), 'baselineKeys': len(b),
            'added': sorted(set(a) - set(b), key=str), 'removed': sorted(set(b) - set(a), key=str), 'changed': changed}


def rounded(v, n): return [round(x, n) + 0.0 for x in v]


def run_compare(ex, base):
    load = lambda p: json.loads(p.read_text(encoding='utf-8'))
    out = {}
    for t in TABLES:
        if load(ex / f'{t}.json')['build'] != BUILD: raise SystemExit(f'{t}.json is not from {BUILD}')
    if load(base / 'data_info.json')['game_version'] != '1.0.0': raise SystemExit('the baseline is not 1.0.0')

    rows = [r for r in load(ex / 'scenes.json')['rows']]
    listed = [r for r in rows if r['params'] or r['logic']]  # the baseline lists only these
    params = lambda r: canon(r['params'])
    c = compare_rows(listed, load(base / 'scene_index.json'), lambda r: (r['scene'], r['id']),
                     {'actor': lambda r: r['actor'], 'name': lambda r: r['name'], 'position': lambda r: rounded(r['pos'], 1), 'params': params, 'logic': lambda r: sorted(r['logic'])})
    out['scenes'] = {**c, 'allPlacements': len(rows), 'distinctIds': len({r['id'] for r in rows})}

    old = [{'map': m, **r} for m, v in load(base / 'spawns.json').items() for r in v]
    seen, new = set(), []
    for r in load(ex / 'spawns.json')['rows']:  # the baseline drops repeats of name + position within a map
        k = (r['map'], r['name'], tuple(rounded(r['pos'], 3)))
        if k not in seen: seen.add(k); new.append(r)
    out['spawns'] = compare_rows(new, old, lambda r: (r['map'], r['name'] if r['name'] != '(unnamed)' else ''), {'position': lambda r: rounded(r['pos'], 3), 'heading': lambda r: round(r['yaw'], 2) + 0.0})

    d, o = load(ex / 'drops.json'), load(base / 'drops.json')
    out['drops'] = {'tables': names(d['tables'], o['tables']), 'subtables': names(d['subs'], o['subs']), 'actors': names(d['actors'], o['actors']),
                    'placed': compare_rows(d['placed'], o['placed'], lambda r: (r['scene'], r['id']), {'actor': lambda r: r['actor'], 'params': params})}

    a, o = load(ex / 'actors.json')['actors'], load(base / 'actor_stats.json')
    changed, only_here, missing, files, fields = {}, {}, [], 0, 0
    note = lambda to, f, name, found: (e := to.setdefault(f, [set(), set()]), e[0].add(name), e[1].update(found)) if found else None
    for name, entry in sorted(o.items()):
        if name not in a: missing.append([name, '']); continue
        for f, old_file in entry['files'].items():
            new_file = a[name]['files'].get(f)
            if new_file is None: missing.append([name, f]); continue
            differs, extra, n = differences(new_file, old_file); files += 1; fields += n
            note(changed, f, name, differs); note(only_here, f, name, extra)
    listing = lambda d: [[f, sorted(v[0]), sorted(v[1])] for f, v in sorted(d.items())]
    out['actors'] = {'all': len(a), 'baseline': len(o), 'filesCompared': files, 'fieldsCompared': fields, 'missing': missing,
                     'changed': listing(changed), 'onlyInThisBuildOrInherited': listing(only_here)}

    e, o = load(ex / 'events.json'), load(base / 'event_index.json')
    steps, cuts, subs, flags = {}, {}, {}, {}
    use = lambda to, name, r: to.setdefault(name, set()).update(f"{r['flow']}<{w}>" for w in r['from'] or ['?'])
    for r in e['rows']:
        p = r['params']
        if isinstance(p.get('ChallengeName'), str): use(steps, f"{p['ChallengeName']}.{p.get('StepName', '')}", r)
        if r['call'] == 'EventTransition' and isinstance(p.get('EventName'), str): use(cuts, p['EventName'], r)
        for k, v in p.items():
            if isinstance(v, str): use(flags, 'HavePlayedEvent.' + v if k == 'EventName' and 'HavePlayed' in r['call'] else v, r)
    for r in e['calls']: use(subs, f"{r['to'][0]}<{r['to'][1]}>", r)
    old_flags = {f: {x.split('  [')[0] for uses in v.values() for x in uses} for f, v in o['flags'].items()}
    out['events'] = {'flows': len(e['flows']), 'calls': len(e['rows']), 'flowCalls': len(e['calls']), 'updateCopies': e['updateCopies'], 'challengeSteps': users(steps, o['challenge_steps']),
                     'cutscenes': users(cuts, o['cutscenes']), 'calledEntries': users(subs, o['subflow_callers']),
                     'flags': users({f: v for f, v in flags.items() if f in old_flags}, old_flags)}
    i = load(ex / 'interactions.json')['actors']
    out['interactions'] = {'actors': len(i), 'clients': sum(map(len, i.values())), 'clientFiles': len({c['client'] for v in i.values() for c in v})}
    return out


def users(new, old):
    """names() plus every name whose users differ: [name, users only here, users only in the baseline]."""
    diff = [[k, sorted(new[k] - set(old[k])), sorted(set(old[k]) - new[k])] for k in sorted(set(new) & set(old)) if new[k] != set(old[k])]
    return {**names(new, old), 'uses': sum(map(len, new.values())), 'usersDiffer': diff}


def names(new, old): return {'new': len(new), 'baseline': len(old), 'added': sorted(set(new) - set(old)), 'removed': sorted(set(old) - set(new))}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('command', choices=('manifest', 'extract', 'compare'))
    ap.add_argument('--romfs'); ap.add_argument('--out'); ap.add_argument('--extract'); ap.add_argument('--baseline')
    ap.add_argument('--only', default=','.join(TABLES)); ap.add_argument('--dry-run', action='store_true'); ap.add_argument('--json', action='store_true')
    ap.add_argument('--write', help='compare: write the raw comparison to this private file')
    ap.add_argument('--publish', action='store_true', help='compare: also rewrite data/remake-extract.json')
    o = ap.parse_args()
    if o.command == 'manifest':
        r = romfs_from(o.romfs); m = {'product': product(r), 'folders': manifest(r)}
        if o.json: print(json.dumps(m, indent=2))
        else:
            print(f"Product.{m['product']}" + ('' if m['product'] == PRODUCT else f'  (these tools are for Product.{PRODUCT})'))
            for k, v in m['folders'].items(): print(f"  {k}: {v['files']} files, {v['bytes']} bytes, {v['sha256'][:16]}")
    elif o.command == 'extract':
        only = o.only.split(',')
        if bad := [t for t in only if t not in EXTRACTORS]: raise SystemExit(f'unknown table {bad[0]}; choose from {", ".join(TABLES)}')
        if not o.out and not o.dry_run: raise SystemExit('name a private output folder with --out')
        run_extract(romfs_from(o.romfs), private_folder(o.out) if o.out else None, only, o.dry_run)
    else:
        if not o.extract or not o.baseline: raise SystemExit('compare needs --extract and --baseline')
        c = run_compare(Path(o.extract), Path(o.baseline))
        if o.write: private_folder(o.write).write_text(json.dumps(c, indent=1, ensure_ascii=False), encoding='utf-8', newline='\n')
        if o.publish:
            r = romfs_from(o.romfs); require_build(r)
            (REPO / 'data' / 'remake-extract.json').write_text(json.dumps(published(c, manifest(r)), indent=2, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')
        print(json.dumps(brief(c), indent=1))


BASELINE = {'project': 'tustin2121/OoT26-docs', 'commit': '4466f1a18c955d4e9af4e2b178c8b798f6464495', 'path': 'src/data/1.0.0', 'gameVersion': '1.0.0'}


def published(c, folders):
    """The public summary: no values and no game text."""
    inherited = {}
    for f, who, fields in c['actors']['onlyInThisBuildOrInherited']:
        e = inherited.setdefault('/'.join(f.split('/')[:2]), {'files': 0, 'actors': set(), 'fields': set()})
        e['files'] += 1; e['actors'].update(who); e['fields'].update(fields)
    text = lambda k: '/'.join(map(str, k)) if isinstance(k, (list, tuple)) else k
    def side(v):
        if isinstance(v, dict): return {k: side(x) for k, x in v.items()}
        return [text(x) for x in v] if isinstance(v, list) else v
    a = c['actors']
    return {'build': BUILD, 'buildId': 'E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348', 'confidence': 'likely',
            'method': 'Every file of a local copy was read with tools/romfs_extract.py and compared with public tables of the older version. Static files only: nothing here was checked in the running game.',
            'baseline': BASELINE, 'inputs': folders,
            'comparison': {**{k: side(c[k]) for k in ('scenes', 'spawns', 'drops', 'events', 'interactions')},
                           'actors': {**{k: side(a[k]) for k in ('all', 'baseline', 'filesCompared', 'fieldsCompared', 'missing', 'changed')},
                                      'baselineLacksInherited': [{'folder': k, 'files': v['files'], 'actors': len(v['actors']), 'fields': sorted(v['fields'])} for k, v in sorted(inherited.items())]}}}


def brief(v):
    """Lists as their length, for reading on screen."""
    if isinstance(v, dict): return {k: brief(x) for k, x in v.items()}
    return len(v) if isinstance(v, list) else v


if __name__ == '__main__':
    main()
