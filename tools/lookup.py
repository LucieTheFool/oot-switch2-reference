"""Ask every dataset about one thing. Works offline on the files in this repository.

    python tools/lookup.py Obj_TBox_A_01_memo11          an actor, item, scene, flag or key name
    python tools/lookup.py 2967378296224661060           a placement ID (decimal, or 0x and 16 digits)
    python tools/lookup.py 0x1D1793E9                    a key hash
    python tools/lookup.py Obj_TBox_A_01_memo11 --follow also look up the location, its flag and its reward

Options: --all shows every record (3 per table otherwise), --full prints whole records, --json for programs,
--dataset NAME limits the search. Every record comes with its source and confidence.
"""
import argparse, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reference import INDEX, ROOT, config, credit, load, read_json, record_confidence, table

NAMES = ('key-name-recovery', 'key-name-recovery-2', 'key-name-recovery-3')


def murmur3(text):
    import mmh3
    return mmh3.hash(text, signed=False)


def hex32(n): return f'0x{n:08X}'
def hex64(n): return f'0x{n:016X}'


def known_names(root):
    """{hash: name} from the key lists and the recovered names."""
    out = {}
    for n in NAMES:
        f = Path(root) / f'data/{n}.json'
        if f.exists(): out.update({row[0].lower(): row[1] for row in read_json(f)['leads']})
    for f in (Path(root) / 'data/keys').glob('*.json'):
        rows = read_json(f)
        if isinstance(rows, list): out.update({r['hash'].lower(): r['name'] for r in rows if r.get('name')})
    return out


def flag_rules(root):
    """How the name of an object's save key is built from its placement ID."""
    f = Path(root) / 'data/placement-flag-derivation.json'
    return [(r['struct'], r['memberRule']) for r in read_json(f)['families']] if f.exists() else []


def terms_for(query, root=ROOT):
    """{what to search for: why}. A hash also finds its name, a name its hash, a placement ID its save keys."""
    query = query.strip()
    if re.fullmatch(r'0[xX][0-9a-fA-F]{1,8}', query): number, wide = int(query, 16), False
    elif re.fullmatch(r'0[xX][0-9a-fA-F]{9,16}', query): number, wide = int(query, 16), True
    elif re.fullmatch(r'[0-9]+', query) and int(query) < 1 << 64: number, wide = int(query), int(query) > 0xFFFFFFFF
    else: number, wide = None, False
    if number is None:
        out = {query: 'as given', hex32(murmur3(query)): f'the hash of {query}'}
        tail = re.search(r'[._]([0-9]{10,20})$', query)
        if tail: out[tail[1]] = 'the placement ID in the name'
        return out
    if not wide:
        out, name = {hex32(number): 'as given'}, known_names(root).get(hex32(number).lower())
        if number > 0xFFFF: out[str(number)] = 'the same number in decimal'  # small numbers are everywhere
        if name: out[name] = f'the name of {hex32(number)}'
        return out
    out = {str(number): 'as given', hex64(number): 'the same ID as a 64-bit flag'}
    for struct, rule in flag_rules(root):
        name = f'{struct}.{rule.replace("<decimal id>", str(number))}'
        out[hex32(murmur3(name))] = f'the save key {name}'
    out[hex64(number ^ 2)] = 'the second 64-bit flag of the same object (id xor 2)'
    return out


def matcher(terms):
    """A test for one value: returns the term it holds, or None. A term never matches inside a longer name."""
    exact = {t.lower(): t for t in terms}
    long = sorted((re.escape(t) for t in terms if len(t) > 3), key=len, reverse=True)
    inside = re.compile(r'(?<!\w)(' + '|'.join(long) + r')(?!\w)', re.I) if long else None
    def test(v):
        if v is None or isinstance(v, (bool, float)): return None
        if str(v).lower() in exact: return exact[str(v).lower()]
        hit = inside.search(v) if inside and isinstance(v, str) else None
        return exact[hit[1].lower()] if hit else None
    return test


def find_in(record, test):
    """[(field, term)] for every place in a record that holds a term."""
    out = []
    def visit(path, v):
        if isinstance(v, dict):
            for k, x in v.items():
                here = f'{path}.{k}'.strip('.')
                if test(k): out.append((here, test(k)))
                visit(here, x)
        elif isinstance(v, list):
            for x in v: visit(path, x)
        elif test(v): out.append((path, test(v)))
    visit('', record)
    return out


def lookup(query, root=ROOT, only=None):
    """(terms, hits): every record that knows the query, with its source and confidence."""
    root = Path(root)
    entries, index = config(root)['dataset'], read_json(root / f'data/{INDEX}.json')
    terms = terms_for(query, root)
    test, out = matcher(terms), []
    for d in index['datasets']:
        if only and d['id'] != only: continue
        files = d['files'] + (['data/event-graph-conditions.json'] if d['id'] == 'event-graph-edges' else [])
        raw = '\n'.join((root / f).read_text('utf-8') for f in files).lower()
        if not any(t.lower() in raw for t in terms): continue  # quick no, before the slow walk
        data = load(d['id'], entries[d['id']], root)
        for t in d['tables']:
            for rid, within, record in table(data, t['path'], [x['path'] for x in d['tables']])[0]:
                found = list(dict.fromkeys([('path', test(w)) for w in within if test(w)] + find_in(record, test)))
                if found:
                    out.append({'id': f'{d["id"]}:{t["path"]}:{rid}', 'dataset': d['id'], 'title': d['title'], 'table': t['path'], 'is': t['record'], 'confidence': record_confidence(record, d), 'origin': d['origin'],
                                'sources': credit(d), 'doc': d['doc'], 'found': [{'field': f, 'term': x, 'why': terms[x]} for f, x in found], 'within': within, 'record': record})
    return terms, out


def locations(hits):
    """Actor, place, reward and flag of every location record that was found."""
    return [{'id': r['id'], 'name': r['name'], 'actor': r['actor'], 'scenes': r['scenes'], 'reward': r['reward'], 'flag': (r['flag'] or {}).get('key'), 'checklist': r['checklist'], 'confidence': h['confidence'], 'sources': h['sources']}
            for h in hits if h['dataset'] == 'location-checks' and h['table'] == 'records' for r in [h['record']]]


def short(record, width=260):
    if isinstance(record, dict): record = {k: v for k, v in record.items() if v not in (None, [], {}, '')}
    text = json.dumps(record, ensure_ascii=False)
    return text if len(text) <= width else text[:width] + ' …'


def show(query, terms, hits, limit, full):
    print(f'# {query}')
    for t, why in terms.items():
        if why != 'as given' and any(f['term'] == t for h in hits for f in h['found']): print(f'  also found as {t} ({why})')
    if not hits: print('  nothing found. Give the complete name; upper and lower case do not matter.'); return
    places = locations(hits)
    if places: print('\nLocation and reward')
    for p in places[:limit]:
        print(f'  {p["actor"]} -> {p["name"]} ({", ".join(p["scenes"])}, ID {p["id"]}) -> {p["reward"] or "reward unknown"}')
        print(f'    save flag {p["flag"] or "unknown"} · checklist {", ".join(p["checklist"]) or "no row"} · {p["confidence"]} · {", ".join(p["sources"])}')
    if len(places) > limit: print(f'  … {len(places) - limit} more; use --all')
    groups = {}
    for h in hits: groups.setdefault((h['dataset'], h['table']), []).append(h)
    for rows in groups.values():
        h = rows[0]
        print(f'\n{h["title"]} [{h["dataset"]}] · {len(rows)} × {h["is"]}\n  source: {", ".join(h["origin"])}' + (f' · {", ".join(h["sources"])}' if h['sources'] else '') + f' · {h["doc"]}')
        for h in rows[:limit]:
            print(f'  - {h["id"]} · {h["confidence"]} · found in {", ".join(dict.fromkeys(f["field"] for f in h["found"]))[:80]}')
            print('    ' + (json.dumps(h['record'], ensure_ascii=False) if full else short(h['record'])))
        if len(rows) > limit: print(f'  … {len(rows) - limit} more; use --all')


def main(argv=None):
    p = argparse.ArgumentParser(description='Ask every dataset about an actor, item, scene, flag, key name, key hash or placement ID.')
    p.add_argument('query')
    p.add_argument('--root', default=str(ROOT))
    p.add_argument('--dataset')
    p.add_argument('--follow', action='store_true', help='also look up the ID, flag and reward of the first 3 locations found')
    p.add_argument('--all', action='store_true')
    p.add_argument('--full', action='store_true')
    p.add_argument('--json', action='store_true')
    a = p.parse_args(argv)
    if a.dataset and a.dataset not in {d['id'] for d in read_json(Path(a.root) / f'data/{INDEX}.json')['datasets']}: raise SystemExit(f'no dataset {a.dataset}; the ids are in docs/reference-index.md')
    done, todo = [], [a.query]
    while todo:
        q = todo.pop(0)
        terms, hits = lookup(q, a.root, a.dataset)
        done.append({'query': q, 'searched': terms, 'locations': locations(hits), 'hits': hits})
        if a.follow and len(done) == 1: todo = list(dict.fromkeys(x for l in done[0]['locations'][:3] for x in (l['id'], l['flag'], l['reward']) if x and x != q))
    if a.json: print(json.dumps(done, ensure_ascii=False, indent=1)); return
    for n, d in enumerate(done):
        if n: print()
        show(d['query'], d['searched'], d['hits'], 10**9 if a.all else 3, a.full)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
