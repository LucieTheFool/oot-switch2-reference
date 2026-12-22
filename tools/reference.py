"""Shared by build_reference_index.py, lookup.py and export_reference.py: read the datasets as records.

A table path such as "scenes.*.objects.*.*" says where the records are; * means every entry.
Record ids are "<dataset>:<table>:<id>". They stay the same as long as the record's own id does. Tables
marked "content" have nothing to name a record by: the id is a checksum and changes only with the record.
"""
import hashlib, json, re, tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = 'tools/reference_index.toml'
INDEX = 'reference-index'
LEVELS = ('confirmed', 'confirmed-by-reproduction', 'likely', 'guess')
ID_FIELDS = ('id', 'hash', 'key', 'keyHash', 'citation', 'name', 'internalName', 'scene', 'stage', 'actor', 'item', 'medal', 'statue', 'field', 'mode', 'kind', 'event', 'quest', 'weapon', 'row',
             'repository', 'struct', 'port', 'flag', 'world', 'map', 'mainOffset', 'room', 'n')
SECOND = ('scene', 'category', 'catalog', 'negated', 'opensWhen', 'item', 'exitId', 'map', 'age', 'type')  # told apart by two fields together


class IndexProblem(Exception):
    """The entries and the repository do not fit together; the text says what to do."""


def read_json(path):
    return json.loads(Path(path).read_text('utf-8'))


def config(root=ROOT):
    return tomllib.loads((Path(root) / CONFIG).read_text('utf-8'))


def files_of(name, entry, root=ROOT):
    """Data files of one dataset, as paths from the repository root."""
    if 'files' not in entry: return [f'data/{name}.json']
    return sorted(p.relative_to(root).as_posix() for p in Path(root).glob(entry['files']) if p.name != 'index.json')


def named_rows(data, columns):
    """Give plain rows their column names."""
    for path, names in (columns or {}).items():
        parent, last = data, path.split('.')
        for step in last[:-1]: parent = parent[step]
        parent[last[-1]] = [dict(zip(names, row)) for row in parent[last[-1]]]


def resolve_places(name, data, root):
    """Some files store a place in a list instead of the thing itself. Put the thing back, so a record can be read alone."""
    if name == 'event-graph-edges':
        file = Path(root) / 'data/event-graph-conditions.json'
        conditions = read_json(file)['conditions'] if file.exists() else None
        node = lambda i: None if i is None else data['nodes'][i]
        condition = lambda i: i if conditions is None or i is None else conditions[i]
        for e in data['edges']:
            details = dict(e.get('details') or {})
            if 'inputs' in details: details['inputs'] = {k: condition(v) for k, v in details['inputs'].items()}
            e.update({'from': node(e['from']), 'kind': data['kinds'][e['kind']], 'to': node(e['to']), 'via': data['vias'][e['via']], 'when': condition(e['when']), 'details': details})
    if name == 'scene-objects':
        modules, scenes = data.get('logicModules') or [], [s.get('scene') for s in data.get('scenes') or []]
        for s in data.get('scenes') or []:
            for actors in s['objects'].values():
                for rows in actors.values():
                    for r in rows:
                        if isinstance(r.get('logic'), list): r['logic'] = [modules[i] if isinstance(i, int) else i for i in r['logic']]
        for f in data.get('existenceFlags') or []:
            f['scenes'] = [scenes[i] if isinstance(i, int) else i for i in f['scenes']]
    if name == 'world-interactions':
        settings = {s['n']: {k: v for k, v in s.items() if k != 'n' and v is not None} for s in data.get('settings') or []}
        for a in data.get('actors') or []: a['settings'] = [settings.get(i, i) for i in a['settings']]


def load(name, entry, root=ROOT):
    """The dataset with named columns and resolved places. Datasets of several files become one list."""
    parts = [read_json(Path(root) / f) for f in files_of(name, entry, root)]
    data = parts[0] if 'files' not in entry else [row for part in parts for row in part]
    named_rows(data, entry.get('columns'))
    resolve_places(name, data, root)
    return data


def withhold(data, rules):
    """Remove the fields an entry marks as private or restricted. Returns how many were removed per field."""
    count = {}
    def clean(v):
        if isinstance(v, list): return [clean(x) for x in v]
        if not isinstance(v, dict): return v
        out = {}
        for k, x in v.items():
            if any(r['field'] == k and ('when_null' not in r or v.get(r['when_null']) is None) for r in rules): count[k] = count.get(k, 0) + 1
            else: out[k] = clean(x)
        return out
    return clean(data), dict(sorted(count.items()))


def label(record, position):
    if isinstance(record, dict):
        for f in ID_FIELDS:
            if isinstance(record.get(f), (str, int)) and not isinstance(record[f], bool): return str(record[f])
    return str(position)


def walk(data, path):
    """Yield (labels, record): the labels say through which entries the path went."""
    def step(v, steps, labels):
        if not steps: yield labels, v; return
        if steps[0] != '*':
            if isinstance(v, dict) and v.get(steps[0]) is not None: yield from step(v[steps[0]], steps[1:], labels)
            return
        for k, x in (v.items() if isinstance(v, dict) else enumerate(v)):
            yield from step(x, steps[1:], labels + [str(k) if isinstance(v, dict) else label(x, k)])
    # "medals" is short for "medals.*"
    steps = path.split('.')
    yield from step(data, steps if steps[-1] == '*' else steps + ['*'], [])


def numbered(ids, rows):
    seen, out = {}, []
    for i, (l, r) in zip(map(str, ids), rows):
        seen[i] = seen.get(i, 0) + 1
        out.append((i if seen[i] == 1 else f'{i}#{seen[i]}', l, r))
    return out


def table(data, path, others=()):
    """All records of a table as (id, labels, record), and what the id is made of.

    Parts of a record that are a table of their own (`others`) are left out, so nothing is listed twice."""
    rows = list(walk(data, path))
    inner = {o[len(path) + 3:].split('.')[0] for o in others if o.startswith(path + '.*.')}
    if inner: rows = [(l, {k: v for k, v in r.items() if k not in inner}) for l, r in rows]
    if not rows: return [], 'content'
    for f in ID_FIELDS:
        ids = [r.get(f) if isinstance(r, dict) else None for _, r in rows]
        if all(isinstance(i, (str, int)) and not isinstance(i, bool) for i in ids) and len(set(map(str, ids))) == len(ids):
            return [(str(i), l, r) for i, (l, r) in zip(ids, rows)], f
    ids = ['/'.join(l) for l, _ in rows]
    positions = any(re.fullmatch(r'\d+', l[-1]) and not (isinstance(r, dict) and label(r, None) == l[-1]) for l, r in rows)
    if len(set(ids)) == len(ids) and not positions: return [(i, l, r) for i, (l, r) in zip(ids, rows)], 'path'
    if all(isinstance(r, dict) for _, r in rows):
        for f in ID_FIELDS:
            for g in SECOND:
                ids = [f'{r[f]}+{r[g]}' if isinstance(r.get(f), (str, int)) and isinstance(r.get(g), (str, int)) else None for _, r in rows]
                if None not in ids and len(set(ids)) == len(ids): return [(i, l, r) for i, (l, r) in zip(ids, rows)], f'{f}+{g}'
    for f in ('hash', 'id'):  # a few repeats: the second one gets #2
        ids = [r.get(f) if isinstance(r, dict) else None for _, r in rows]
        if None not in ids and len(set(ids)) > 0.98 * len(ids): return numbered(ids, rows), f'{f}, #2 when it repeats'
    return numbered([hashlib.sha256(json.dumps([l[:-1], r], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12] for l, r in rows], rows), 'content'


def fields_in(data):
    """Names used as fields. Big maps with names of game things as keys are not fields."""
    out, todo = set(), [data]
    while todo:
        v = todo.pop()
        if isinstance(v, dict): out |= {k for k in v if re.fullmatch(r'[a-z][A-Za-z0-9]*', k)}; todo += v.values()
        elif isinstance(v, list): todo += v
    return out


def confidence_levels(data):
    """How many rows carry each level. The value at the top of the file is not counted."""
    count, todo = {}, list(data.values()) if isinstance(data, dict) else [data]
    while todo:
        v = todo.pop()
        if isinstance(v, dict):
            c = v.get('confidence')
            if c in LEVELS: count[c] = count.get(c, 0) + 1
            todo += v.values()
        elif isinstance(v, list): todo += v
    return {k: count[k] for k in LEVELS if k in count}


def record_confidence(record, indexed):
    """The record's own confidence, else the dataset's; never better than what is written down."""
    own = record.get('confidence') if isinstance(record, dict) else None
    if isinstance(own, str) and own: return own
    if indexed['confidence']['stated']: return indexed['confidence']['stated']
    if isinstance(record, dict) and isinstance(record.get('status'), str) and indexed['confidence']['note']: return record['status']
    return indexed['confidence']['note'] or 'not stated for this record'


def credit(indexed):
    """Short credit for one dataset: ["owner/project@revision", ...]"""
    return [s['project'] + (f"@{s['commit'][:8]}" if s['commit'] else '') for s in indexed['sources']]
