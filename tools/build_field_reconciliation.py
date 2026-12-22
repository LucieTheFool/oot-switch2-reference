#!/usr/bin/env python3
"""Reconcile this reference's save-field names and metadata with the game's own key list and three public sources.

  python tools/build_field_reconciliation.py --romfs DIR --extract DIR --sources DIR [--out FILE]

--romfs    your own extracted 1.1.1 data files
--extract  the private tables from tools/romfs_extract.py (events.json and scenes.json are read)
--sources  pinned copies of the public files, as <owner>__<repo>/<path>

A hash match alone can be chance, so every label also has to pass the checks the key list allows:
  order    each type's list is sorted by upper-cased name, so a name must fit between its neighbours
  member   a struct member stores the hash of its own short name and belongs to one struct
  (a wide gap proves little: above TIGHT_GAP a fit does not count as support)
  formula  a step formula (BoolExp) names the step field and step value it compares
Nothing here was seen in the running game, so no result is better than `likely`.
"""
import argparse, bisect, collections, csv, glob, hashlib, json, re, struct, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mmh3
import romfs as romfs_tools
from romfs_extract import require_build

REPO = Path(__file__).resolve().parents[1]
KEY_LIST = 'GameData/GameDataList.Product.110.byml.zs'
PASSES = ('data/key-name-recovery.json', 'data/key-name-recovery-2.json', 'data/key-name-recovery-3.json')
SOURCES = {
    'sloperina': ('PracticeROM/sloperina', '0459b7a2bff5e0aa4fe44173436730cfab6d11b6', 'data/gamedata_fields.json'),
    'ootrr': ('ootrando/ootrr', 'ac51690817cffe63d3fb201b8ed88cdb935753e0', 'data/flag_names.tsv'),
    'save-editor': ('mrissaoussama/oot26-save-editor', 'fe630bb3539c88c5525d3e37bc36bd0c203e2815', 'oot_flags_db.json'),
}
WEALTHY_ONE = 0x0B7F5726
TIGHT_GAP = 0.05  # above this share of all names fitting, a passed order check says too little


def h32(name): return mmh3.hash(name.encode('utf-8'), 0, signed=False)
def hx(n): return f'0x{n:08X}'


# ---- the game's key list

class Keys:
    """The 32-bit keys in file order, with struct membership."""

    def __init__(self, data):
        self.lists = {t: rows for t, rows in data.items() if t != 'Bool64bitKey'}
        self.keys64 = {int(r['Hash']): r for r in data.get('Bool64bitKey', [])}
        self.type, self.row, self.at, self.parent = {}, {}, {}, {}
        for t, rows in self.lists.items():
            for i, r in enumerate(rows):
                k = int(r['Hash'])
                self.type[k], self.row[k], self.at[k] = t, r, i
        for r in self.lists.get('Struct', []):
            for m in r['DefaultValue']: self.parent[int(m['Value'])] = (int(r['Hash']), int(m['Hash']))

    def field(self, k, name): return self.row[k].get(name)


def longest_in_order(values):
    """Indexes of one longest non-decreasing run through `values`."""
    tails, last, before = [], [], []
    for i, v in enumerate(values):
        j = bisect.bisect_right(tails, v)
        tails[j:j + 1], last[j:j + 1] = [v], [i]
        before.append(last[j - 1] if j else -1)
    out, i = set(), last[-1] if last else -1
    while i >= 0: out.add(i); i = before[i]
    return out


def out_of_order(keys, names):
    """Named keys whose name does not fit the sorted order of their type's list."""
    bad = []
    for rows in keys.lists.values():
        ks = [int(r['Hash']) for r in rows if int(r['Hash']) in names]
        keep = longest_in_order([names[k].upper() for k in ks])
        bad += [k for i, k in enumerate(ks) if i not in keep]
    return bad


class Judge:
    def __init__(self, keys, names):
        """`names` must already be free of out-of-order names: they are the neighbours."""
        self.keys, self.names = keys, names
        self.upper = sorted(n.upper() for n in names.values())

    def neighbours(self, k):
        rows, i = self.keys.lists[self.keys.type[k]], self.keys.at[k]
        def first(js): return next((self.names[int(rows[j]['Hash'])] for j in js if int(rows[j]['Hash']) in self.names), None)
        return first(range(i - 1, -1, -1)), first(range(i + 1, len(rows)))

    def order(self, k, name):
        a, b = self.neighbours(k)
        if a is None and b is None: return 'no named neighbour'
        n = name.upper()
        return 'fits' if (a is None or a.upper() <= n) and (b is None or n <= b.upper()) else 'does not fit'

    def gap_share(self, k):
        """Share of all known names that would also fit this gap: how weak the order check is here."""
        a, b = self.neighbours(k)
        lo = bisect.bisect_left(self.upper, a.upper()) if a else 0
        hi = bisect.bisect_right(self.upper, b.upper()) if b else len(self.upper)
        return round((hi - lo) / max(1, len(self.upper)), 4)

    def member(self, k, name):
        if k not in self.keys.parent: return 'not a member'
        owner, short = self.keys.parent[k]
        cuts = [i for i, c in enumerate(name) if c == '.']
        return 'matches' if any(h32(name[:i]) == owner and h32(name[i + 1:]) == short for i in cuts) else 'does not match'

    def formula(self, k, name):
        """Only names of the form X_IsCompleted_Exp / X_IsAfter_STEP_Exp say what the formula must hold."""
        m = re.fullmatch(r'(.+)_(?:IsCompleted|Is(?:After|Before)_(.+))_Exp', name)
        if self.keys.type[k] != 'BoolExp' or not m: return 'does not apply'
        used = {int(v[1]) for v in self.keys.field(k, 'Values') if len(v) > 1}
        return 'matches' if {h32('Step_' + m[1]), h32(m[2] or 'Complete')} <= used else 'does not match'

    def judge(self, k, name):
        c = {'hash': h32(name) == k, 'order': self.order(k, name), 'member': self.member(k, name), 'formula': self.formula(k, name)}
        if not c['hash'] or c['order'] == 'does not fit' or 'does not match' in (c['member'], c['formula']): v = 'collision'
        elif (c['order'] == 'fits' and self.gap_share(k) <= TIGHT_GAP) or 'matches' in (c['member'], c['formula']): v = 'holds'
        else: v = 'undecided'
        return v, c


# ---- the public sources

def load_sources(root):
    root, out = Path(root), {}
    paths = {k: root / repo.replace('/', '__') / path for k, (repo, _, path) in SOURCES.items()}
    out['sloperina'] = {int(x['h'], 16): {'type': x['t'], 'name': x['n'] or None, 'default': x['d'], 'reset': x.get('r'), 'save': x.get('s')}
                        for x in json.loads(paths['sloperina'].read_text(encoding='utf-8'))}
    db = json.loads(paths['save-editor'].read_text(encoding='utf-8'))
    ed = {int(k): {'type': t, 'name': None, 'default': d, 'reset': r, 'save': s} for k, (t, s, r, d) in db['meta'].items()}
    for k, n in db['names'].items(): ed.setdefault(int(k), {'type': None, 'default': None, 'reset': None, 'save': None})['name'] = n
    out['save-editor'] = ed
    with open(paths['ootrr'], encoding='utf-8', newline='') as f:
        out['ootrr'] = {int(r['hash'], 16): {'type': r.get('type'), 'name': r['name'], 'default': None, 'reset': None, 'save': None} for r in csv.DictReader(f, delimiter='\t')}
    return out


def default_state(keys, k, theirs):
    mine, t = keys.field(k, 'DefaultValue'), keys.type[k]
    if theirs is None: return 'notGiven'
    if t.startswith('Enum') and isinstance(theirs, str):
        mine = dict(zip(keys.field(k, 'Values'), keys.field(k, 'RawValues'))).get(mine)
    return 'same' if mine == theirs else 'different'


def compare_source(keys, names, src):
    known = {k: v for k, v in src.items() if k in keys.type}
    c = {'keys': len(src), 'keysNotInGameList': len(src) - len(known), 'gameKeysMissing': len(keys.type) - len(known)}
    for f, mine in (('type', lambda k: keys.type[k]), ('reset', lambda k: keys.field(k, 'ResetTypeValue')), ('save', lambda k: keys.field(k, 'SaveFileIndex'))):
        given = [(k, v[f]) for k, v in known.items() if v[f] is not None]
        c[f] = {'compared': len(given), 'different': sum(mine(k) != x for k, x in given)}
    d = collections.Counter(default_state(keys, k, v['default']) for k, v in known.items())
    c['default'] = {'compared': d['same'] + d['different'], 'different': d['different']}
    named = {k: v['name'] for k, v in known.items() if v['name']}
    c['names'] = {'given': len(named), 'hashWrong': sum(h32(n) != k for k, n in named.items()), 'sameAsReference': sum(names.get(k) == n for k, n in named.items()),
                  'different': sum(k in names and names[k] != n for k, n in named.items()), 'newLabels': sum(k not in names for k in named)}
    return c


# ---- names written out in event charts and scenes

def strings_by_parameter(rows, fields):
    out = collections.defaultdict(set)
    def walk(v, where):
        if isinstance(v, str): out[where].add(v)
        elif isinstance(v, dict):
            for k, x in v.items():
                if k != 'argument': walk(x, k)  # an argument is the name of a caller's value, not a value
        elif isinstance(v, list):
            for x in v: walk(x, where)
    for r in rows:
        for f in fields: walk(r.get(f), f)
    return out


def written_names(keys, names, tables):
    """Which parameters hold key names, and whether any string names a key that has no name yet."""
    unnamed = [k for k in keys.type if k not in names]
    by_member = collections.defaultdict(list)
    for k in unnamed:
        if k in keys.parent: by_member[keys.parent[k][1]].append(k)
    out, everything = {}, set()
    for table, params in tables.items():
        every = set().union(*params.values()) if params else set()
        everything |= every
        used = []
        for p, vs in sorted(params.items()):
            hit = sorted(v for v in vs if h32(v) in keys.type)
            if len(hit) * 2 >= len(vs): used.append({'parameter': p, 'strings': len(vs), 'keyNames': len(hit), 'notKeys': sorted(vs - set(hit)) if len(vs) - len(hit) < 6 else []})
        hits = {v for v in every if h32(v) in keys.type}
        out[table] = {'strings': len(every), 'keyNames': len(hits), 'forUnnamedKeys': sorted(v for v in hits if h32(v) not in names),
                      'againstReference': [{'hash': hx(h32(v)), 'written': v, 'reference': names[h32(v)]} for v in sorted(hits) if names.get(h32(v), v) != v], 'keyParameters': used}
    members = [{'struct': hx(keys.parent[k][0]), 'member': v, 'hash': hx(k), 'type': keys.type[k]} for v in sorted(everything) for k in by_member.get(h32(v), [])]
    out['shortNamesOfUnnamedMembers'] = sorted(members, key=lambda m: (m['struct'], m['member']))
    out['chanceMatchesExpected'] = round(len(everything) * (len(unnamed) + sum(map(len, by_member.values()))) / 2 ** 32, 3)
    return out


# ---- what clears a field

def reset_calls(b):
    """The ResetType numbers a sequence logic file (AINB) passes to SeqExecuteResetGameData."""
    if b[:4] != b'AIB ': raise romfs_tools.FormatError('not an AINB file')
    u = lambda o: struct.unpack_from('<I', b, o)[0]
    pool = u(0x24)
    def text(o): s = pool + (o & 0x3fffff); return b[s:b.index(0, s)].decode('utf-8')
    commands, nodes, immediate = u(0x0c), u(0x10), u(0x34)
    found = []
    for i in range(nodes):
        node = 0x74 + 24 * commands + 60 * i
        if text(u(node + 8)) != 'SeqExecuteResetGameData': continue
        body = u(node + 0x14)
        for j in range(u(body + 4 * 13)):
            p = u(immediate) + 16 * (u(body + 4 * 12) + j)
            if text(u(p)) == 'ResetType': found.append(struct.unpack_from('<i', b, p + 12)[0])
    return found


def reset_facts(keys, calls):
    every = [r for rows in keys.lists.values() for r in rows]
    values = collections.Counter(int(r['ResetTypeValue']) for r in every)
    values64 = collections.Counter(int(r['ResetTypeValue']) for r in keys.keys64.values())
    top = max([*values, *values64, 1]).bit_length()
    return {'values': [{'value': v, 'bits': [i for i in range(top) if v >> i & 1], 'keys32': values[v], 'keys64': values64[v]} for v in sorted(set(values) | set(values64))],
            'bits': [{'bit': i, 'keys32': sum(n for v, n in values.items() if v >> i & 1), 'keys64': sum(n for v, n in values64.items() if v >> i & 1),
                      'resetBy': sorted(m for m, c in calls.items() if i in c)} for i in range(top)]}


# ---- this reference's own key files

def reference_keys(keys, names, repo):
    rows = []
    for f in sorted(glob.glob(str(repo / 'data/keys/*.json'))):
        d = json.loads(Path(f).read_text(encoding='utf-8'))
        if isinstance(d, list): rows += [('data/keys/' + Path(f).name, r) for r in d]
    fields = (('type', lambda k: keys.type[k]), ('default', lambda k: keys.field(k, 'DefaultValue')), ('resetType', lambda k: keys.field(k, 'ResetTypeValue')), ('saveFile', lambda k: keys.field(k, 'SaveFileIndex')))
    c = {f: {'same': 0, 'different': 0, 'absent': 0} for f, _ in fields}
    fill = collections.defaultdict(dict)
    text_default, no_name = [], 0
    for f, r in rows:
        k = int(r['hash'], 16)
        for field, mine in fields:
            if field not in r: c[field]['absent'] += 1; fill[f, field][r['hash']] = mine(k)
            elif r[field] == mine(k): c[field]['same'] += 1
            else:
                c[field]['different'] += 1
                if field == 'default' and str(mine(k)) == r[field]: text_default.append(r['hash'])
        if not r.get('name'):
            no_name += 1
            if k in names: fill[f, 'name'][r['hash']] = names[k]
    k64 = json.loads((repo / 'data/keys64.json').read_text(encoding='utf-8'))
    return {'rows': len(rows), 'distinctKeys': len({r['hash'] for _, r in rows}), 'notInGameList': sum(int(r['hash'], 16) not in keys.type for _, r in rows), **c,
            'defaultNumberStoredAsText': text_default, 'withoutName': no_name,
            'namesOutOfOrder': sum(bool(r.get('name')) and names.get(int(r['hash'], 16)) != r['name'] for _, r in rows),
            'keys64': {'rows': len(k64), 'notInGameList': sum(int(x['key'], 16) not in keys.keys64 for x in k64)}}, [{'file': f, 'field': field, 'values': v} for (f, field), v in sorted(fill.items())]


# ---- put together

def editor_conflicts(repo):
    out = collections.defaultdict(set)
    def walk(v):
        if isinstance(v, dict):
            for r in v.get('referenceConflicts') or []: out[int(r['hash'], 16)].update(r.get('editorNames') or [])
            for x in v.values(): walk(x)
        elif isinstance(v, list):
            for x in v: walk(x)
    walk(json.loads((repo / 'data/save-editor-coverage.json').read_text(encoding='utf-8')))
    return out


def reconcile(keys, passes, sources, tables, calls, editor_extra, repo):
    names = {k: n for p in passes.values() for k, n in p.items()}
    where = {k: f for f, p in passes.items() for k in p}
    wrong = out_of_order(keys, names)
    good = {k: n for k, n in names.items() if k not in wrong}
    judge = Judge(keys, good)

    def row(k, labels):
        out = {'hash': hx(k), 'type': keys.type[k], 'saveFile': keys.field(k, 'SaveFileIndex'), 'resetType': keys.field(k, 'ResetTypeValue'), 'between': list(judge.neighbours(k)), 'gapShare': judge.gap_share(k), 'labels': []}
        for n, who in sorted(labels.items()):
            v, c = judge.judge(k, n)
            out['labels'].append({'name': n, 'from': sorted(who), 'verdict': v, 'checks': c})
        held = [x['name'] for x in out['labels'] if x['verdict'] == 'holds']
        out['name'] = held[0] if len(held) == 1 else None
        return out

    offered = collections.defaultdict(lambda: collections.defaultdict(set))
    for s, src in sources.items():
        for k, v in src.items():
            if v['name'] and names.get(k) != v['name'] and k in keys.type: offered[k][v['name']].add(s)
    for k, ns in editor_extra.items():
        for n in ns:
            if names.get(k) != n: offered[k][n].add('save-editor-coverage')
    candidates = [row(k, offered[k]) for k in sorted(offered) if k not in names]
    for c in candidates:
        if int(c['hash'], 16) == WEALTHY_ONE:
            c['liveEvidence'] = 'Wealthy One counter: watched rising once per rupee picked up (data/keys/zelda-notes-stats.json). The live meaning stays; the label does not replace it.'

    # A formula field that broke the order can be named from the fields it combines.
    for k in wrong:
        for v in keys.field(k, 'Values') or [] if keys.type[k] == 'BoolExp' else []:
            m = re.fullmatch(r'UndefeatedEnemyAfterGameClear_(.+)', good.get(int(v[1]), '')) if len(v) > 1 else None
            if m and h32('DreamWorldPlate_' + m[1]) == k: offered[k]['DreamWorldPlate_' + m[1]].add('formula operands')
    for t, params in tables.items():
        for v in set().union(*params.values()) if params else ():
            if h32(v) in names and names[h32(v)] != v: offered[h32(v)][v].add(t)
    conflicts = []
    for k in sorted(set(offered) & set(names) | set(wrong)):
        offered[k][names[k]].add('reference')
        conflicts.append(row(k, offered[k]))

    final = dict(good)
    for r in candidates + conflicts:
        if r['name']: final[int(r['hash'], 16)] = r['name']
    coverage, fill = reference_keys(keys, good, repo)
    edits = [{'hash': r['hash'], 'file': where[int(r['hash'], 16)], 'from': names[int(r['hash'], 16)], 'to': r['name']} for r in conflicts if int(r['hash'], 16) in wrong]
    left = [k for k in keys.type if k not in final]
    owner = collections.Counter((final.get(keys.parent[k][0]) or hx(keys.parent[k][0])) if k in keys.parent else 'top level' for k in left)
    return {
        'inventory': {'keys32': len(keys.type), 'keys64': len(keys.keys64), 'types': {t: len(r) for t, r in sorted(keys.lists.items())}, 'saveFile': {str(s): n for s, n in sorted(collections.Counter(keys.field(k, 'SaveFileIndex') for k in keys.type).items())}},
        'sources': {s: {'project': SOURCES[s][0], 'commit': SOURCES[s][1], 'path': SOURCES[s][2], **compare_source(keys, names, src)} for s, src in sources.items()},
        'nameOrder': {'rule': 'Within each type the game lists its keys sorted by upper-cased name.', 'namesTested': len(names), 'inOrder': len(good), 'outOfOrder': [hx(k) for k in sorted(wrong)]},
        'candidates': candidates, 'conflicts': conflicts, 'writtenNames': written_names(keys, names, tables), 'reset': reset_facts(keys, calls), 'referenceKeys': coverage,
        'proposedChanges': {'correctNames': edits, 'addNames': [{'hash': r['hash'], 'type': r['type'], 'name': r['name']} for r in candidates if r['name']], 'fillFields': fill},
        'remaining': {'namedBefore': len(names), 'namedAfter': len(final), 'unnamed': len(left), 'byType': dict(sorted(collections.Counter(keys.type[k] for k in left).items())),
                      'byStruct': [{'struct': s, 'keys': n} for s, n in sorted(owner.items(), key=lambda x: (-x[1], x[0])) if n > 4], 'smallerStructs': sum(n <= 4 for n in owner.values())}}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--romfs', required=True); ap.add_argument('--extract', required=True); ap.add_argument('--sources', required=True)
    ap.add_argument('--out', default=str(REPO / 'data' / 'field-reconciliation.json'))
    o = ap.parse_args()
    csv.field_size_limit(10 ** 9)
    r = romfs_tools.Romfs(o.romfs); require_build(r)
    keys = Keys(r.byml(KEY_LIST)['Data'])
    passes = {f: {int(x[0], 16): x[1] for x in json.loads((REPO / f).read_text(encoding='utf-8'))['leads']} for f in PASSES}
    def rows(t): return json.loads((Path(o.extract) / f'{t}.json').read_text(encoding='utf-8'))['rows']
    tables = {'event charts': strings_by_parameter(rows('events'), ('params',)), 'scenes': strings_by_parameter(rows('scenes'), ('params', 'logic'))}
    calls = {Path(f).name.replace('.module.ainb', ''): reset_calls(r.raw(f)) for f in r.files('Sequence', '.ainb')}
    data = {'build': '1.1.1', 'buildId': 'E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348', 'confidence': 'likely',
            'method': 'The 1.1.1 key list was read with tools/romfs.py and compared with three public files and this reference. Labels had to pass the hash, order, member and formula checks. Static files only: nothing here was checked in the running game.',
            'input': {'path': KEY_LIST, 'sha256': hashlib.sha256(r.raw(KEY_LIST)).hexdigest()},
            **reconcile(keys, passes, load_sources(o.sources), tables, {m: c for m, c in calls.items() if c}, editor_conflicts(REPO), REPO)}
    Path(o.out).write_text(json.dumps(data, indent=1, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')
    hold = sum(bool(c['name']) for c in data['candidates'])
    print(f"candidates {len(data['candidates'])}: {hold} hold; conflicts {len(data['conflicts'])}; out of order {len(data['nameOrder']['outOfOrder'])}; unnamed {data['remaining']['unnamed']}")


if __name__ == '__main__':
    main()
