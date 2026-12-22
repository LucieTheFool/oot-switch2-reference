"""Build data/reference-index.json, docs/reference-index.md and the tables in README.md.

    python tools/build_reference_index.py            write them
    python tools/build_reference_index.py --check    only say whether they are up to date

What a person has to say about a dataset is in tools/reference_index.toml; the rest is counted from the
data. The build stops when a dataset, schema or page has no entry, or an entry no longer fits its data.
"""
import argparse, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reference import CONFIG, INDEX, LEVELS, ROOT, IndexProblem, confidence_levels, config, fields_in, files_of, load, read_json, table

BUILD = '1.1.1'
SELF = 'LucieTheFool/'
ORIGINS = {'community': 'community', 'own-static': 'our own reading of the game files or code', 'saves': 'save files', 'in-game': 'seen in the running game'}
PIN = re.compile(r'(?:github\.com|git\.magicbean\.dev)/([\w.-]+/[\w.-]+?)/(?:blob|tree|src/commit|raw|commit)/([0-9a-f]{7,40})')
MARK = '<!-- generated: {} -->', '<!-- end of generated part -->'
OURS = 'MIT for our own work; facts from others keep their credit and terms'


def projects_of(cfg, root):
    """Every project with its revision, licence and terms; the source registry wins where it has the project."""
    registry = read_json(Path(root) / 'data/source-registry.json') if (Path(root) / 'data/source-registry.json').exists() else {'projects': {}, 'rows': []}
    out = {}
    for short, p in cfg.get('project', {}).items():
        known, rows = registry['projects'].get(p['name'], {}), [r for r in registry['rows'] if r['project'] == p['name']]
        url = p.get('url') or (re.match(r'https://[^/]+/[^/]+/[^/]+', rows[0]['permalink'])[0] if rows else None)
        commit = p['commit'] or None if 'commit' in p else rows[0]['commit'] if rows else None  # "" = the revision was not noted
        terms = p.get('terms') or known.get('useRestriction')
        if not terms: raise IndexProblem(f'project {short}: no terms. Add license and terms to [project.{short}] in {CONFIG}.')
        out[short] = {'project': p['name'], 'commit': commit, 'license': p.get('license') or known.get('license'), 'terms': terms, 'url': url}
    return out


def pins_in(data):
    """(project, revision) pairs the data itself names."""
    out, todo = set(), [data]
    while todo:
        v = todo.pop()
        if isinstance(v, dict):
            p, c = v.get('project') or v.get('repo') or v.get('repository'), v.get('commit') or v.get('revision')
            if isinstance(p, str) and isinstance(c, str) and re.fullmatch('[0-9a-f]{7,40}', c): out.add((re.sub(r'https://[^/]+/', '', p), c))
            todo += v.values()
        elif isinstance(v, list): todo += v
        elif isinstance(v, str): out |= set(PIN.findall(v))
    return {(p, c) for p, c in out if not p.startswith(SELF)}


def build_of(data):
    top = data if isinstance(data, dict) else {}
    meta = top.get('meta') if isinstance(top.get('meta'), dict) else {}
    text = ' '.join(str(d.get(k)) for d in (top, meta) for k in ('build', 'gameVersion', 'gameBuild') if d.get(k))
    found = re.search(r'\d+\.\d+\.\d+', text)
    return found[0] if found else BUILD


def sources_of(name, entry, projects):
    out = []
    for s in entry.get('sources', []):
        short, _, use = s.partition(': ')
        if short not in projects: raise IndexProblem(f'{name}: unknown project "{short}". Add [project.{short}] to {CONFIG}.')
        out.append({**projects[short], 'use': use})
    return out


# These two list every project there is; naming one is not using its findings.
SOURCE_LISTS = ('source-registry', 'coverage-audit')


def entry_of(name, entry, projects, cfg, root):
    need = [k for k in ('title', 'category', 'about', 'tables', 'keyFields', 'origin', 'own', 'doc', 'updated') if k not in entry]
    if need: raise IndexProblem(f'{name}: its entry in {CONFIG} lacks {", ".join(need)}.')
    if entry['category'] not in cfg['category']: raise IndexProblem(f'{name}: unknown category "{entry["category"]}".')
    if set(entry['origin']) - set(ORIGINS): raise IndexProblem(f'{name}: origin must be one of {", ".join(ORIGINS)}.')
    if 'community' in entry['origin'] and not entry.get('community'): raise IndexProblem(f'{name}: origin says community, so `community` must say what others found.')
    schema = entry.get('schema', f'schemas/{name}.schema.json')
    for f in [schema, entry['doc'], *entry.get('docs', []), *([entry['generator']] if 'generator' in entry else [])]:
        if not (Path(root) / f).exists(): raise IndexProblem(f'{name}: {f} does not exist.')
    data, sources = load(name, entry, root), sources_of(name, entry, projects)
    for project, commit in sorted(pins_in(data)) if name not in SOURCE_LISTS else ():
        if not any(s['project'] == project and s['commit'] and (s['commit'].startswith(commit) or commit.startswith(s['commit'])) for s in sources):
            raise IndexProblem(f'{name}: the data cites {project} at {commit[:8]}, but the entry does not credit that revision.')
    text = json.dumps(data, ensure_ascii=False)
    lower, credited = text.lower(), {s['project'].split('/')[-1] for s in sources}
    for short, p in cfg.get('project', {}).items() if name not in SOURCE_LISTS else ():
        tail = p['name'].split('/')[-1]
        if p.get('called', tail).lower() not in lower: continue
        if tail not in credited and short not in entry.get('mentions', {}) and re.search(rf'(?<!\w)(?:{re.escape(p.get("called", tail))}|{re.escape(p["name"])})(?!\w)', text, re.I):
            if not any(cfg['project'][m]['name'].split('/')[-1] == tail for m in entry.get('mentions', {})): raise IndexProblem(f'{name}: the data names {p["name"]}, but the entry does not credit it. Add it to `sources`, or to `mentions` with the reason.')
    fields = fields_in(data)
    for f in [*entry['keyFields'], *(r['field'] for r in entry.get('withhold', []))]:
        if f not in fields: raise IndexProblem(f'{name}: no field "{f}" in the data.')
    tables, levels = [], {}
    for path, record in entry['tables'].items():
        rows, made_of = table(data, path, entry['tables'])
        if not rows: raise IndexProblem(f'{name}: table "{path}" is empty or missing.')
        for _, _, r in rows:
            c = r.get('confidence') if isinstance(r, dict) else None
            if c in LEVELS: levels[c] = levels.get(c, 0) + 1
        tables.append({'path': path, 'record': record, 'records': len(rows), 'id': made_of})
    stated = data.get('confidence') if isinstance(data, dict) and isinstance(data.get('confidence'), str) else None
    levels = {k: levels[k] for k in LEVELS if k in levels} or confidence_levels(data)  # records first; parts of records only when no record has a level
    if not stated and not levels and 'rating' not in entry: raise IndexProblem(f'{name}: the data has no confidence; add `rating` to its entry.')
    return {'id': name, 'title': entry['title'], 'category': entry['category'], 'about': entry['about'], 'detail': entry.get('detail'),
            'files': files_of(name, entry, root), 'schema': schema, 'doc': entry['doc'], 'moreDocs': entry.get('docs', []), 'generator': entry.get('generator'),
            'updated': entry['updated'], 'build': build_of(data), 'record': tables[0]['record'], 'records': tables[0]['records'], 'tables': tables, 'keyFields': entry['keyFields'],
            'confidence': {'stated': stated, 'levels': levels, 'note': entry.get('rating')},
            'origin': entry['origin'], 'sources': sources, 'community': entry.get('community'), 'own': entry['own'], 'licence': OURS,
            'withheld': [{'field': r['field'], 'onlyWhenMissing': r.get('when_null'), 'why': r['why']} for r in entry.get('withhold', [])]}, fields


def build(root=ROOT):
    root, cfg = Path(root), config(root)
    entries, pages = cfg.get('dataset', {}), cfg.get('page', {})
    covered = {f for n, e in entries.items() for f in files_of(n, e, root)}
    for f in sorted(p.relative_to(root).as_posix() for p in (root / 'data').rglob('*.json')):
        if f not in covered and f not in (f'data/{INDEX}.json', 'data/keys/index.json'):
            raise IndexProblem(f'{f} has no entry. Add [dataset.{Path(f).stem}] to {CONFIG}; copy a similar block and fill it in.')
    for n, e in entries.items():
        for f in files_of(n, e, root) or [f'data/{n}.json']:
            if not (root / f).exists(): raise IndexProblem(f'[dataset.{n}] in {CONFIG} describes {f}, which does not exist.')
    projects, datasets, fields = projects_of(cfg, root), [], {}
    for category in cfg['category']:
        for n, e in entries.items():
            if e.get('category', '') == category or (e.get('category') not in cfg['category'] and category == next(iter(cfg['category']))):
                row, fields[n] = entry_of(n, e, projects, cfg, root)
                datasets.append(row)
    described = {f for d in datasets for f in [d['doc'], *d['moreDocs']]} | set(pages)
    for f in sorted(p.relative_to(root).as_posix() for p in (root / 'docs').glob('*.md')):
        if f not in described: raise IndexProblem(f'{f} has no entry. Name it in a dataset, or add [page."{f}"] to {CONFIG}.')
    for f in pages:
        if not (root / f).exists() and f != f'docs/{INDEX}.md': raise IndexProblem(f'[page."{f}"] in {CONFIG}: the page does not exist.')
    words = []
    for w in cfg.get('field', []):
        for other in w.get('where', []):
            for n in other['in']:
                if n not in fields: raise IndexProblem(f'field "{w["name"]}": unknown dataset {n}.')
                if w['name'] not in fields[n]: raise IndexProblem(f'field "{w["name"]}": {n} has no such field.')
        used = sorted(n for n in fields if w['name'] in fields[n])
        if not used: raise IndexProblem(f'field "{w["name"]}" is not used by any dataset.')
        words.append({'name': w['name'], 'means': w['means'], 'differs': [{'datasets': o['in'], 'means': o['means']} for o in w.get('where', [])], 'usedBy': used})
    index = {'build': BUILD, 'generator': 'tools/build_reference_index.py', 'credits': 'CREDITS.md', 'license': 'LICENSE',
             'notice': 'This reference mixes our own research with community findings. Keep the credit and terms of each source; see CREDITS.md.',
             'counts': {'datasets': len(datasets), 'records': sum(d['records'] for d in datasets), 'pages': len(described)},
             'categories': [{'id': k, 'title': v} for k, v in cfg['category'].items()], 'origins': [{'id': k, 'means': v} for k, v in ORIGINS.items()],
             'datasets': datasets, 'pages': [{'path': p, **v} for p, v in pages.items()], 'fields': words}
    return index


# ---- pages

def data_links(d, up):
    files = ['data/keys/index.json'] if len(d['files']) > 1 else d['files']
    return ' · '.join(f'[JSON]({up}{f})' for f in files)


def readme_tables(index):
    out = []
    for c in index['categories']:
        out += [f'### {c["title"]}', '', '| Page | What it tells you | Data |', '|---|---|---|']
        rows = {}
        for d in index['datasets']:
            if d['category'] == c['id']: out.append(f'| [{d["title"]}]({d["doc"]}) | {d["about"]} | {data_links(d, "")} |')
        out += [f'| [{p["title"]}]({p["path"]}) | {p["about"]} | |' for p in index['pages'] if p['category'] == c['id']] + ['']
    return '\n'.join(out).rstrip()


def confidence_text(c):
    levels = ', '.join(f'{n:,} {k}' for k, n in c['levels'].items())
    return ' · '.join(x for x in ((c['stated'] or '') + (' for the whole file' if c['stated'] else ''), levels, c['note'] or '') if x)


def source_text(s):
    where = s['url'] and (f'{s["url"]}/tree/{s["commit"]}' if s['commit'] and 'github.com' in s['url'] else f'{s["url"]}/src/commit/{s["commit"]}' if s['commit'] else s['url'])
    return f'[{s["project"]}]({where})' + (f' `{s["commit"][:8]}`' if s['commit'] else '') + f' ({s["license"] or "no licence declared"}): {s["use"]}'


def index_page(index):
    out = [f'{index["counts"]["datasets"]} datasets with {index["counts"]["records"]:,} main records. All are for build {index["build"]} unless a row says otherwise.', '']
    for c in index['categories']:
        out += [f'### {c["title"]}', '']
        for d in (d for d in index['datasets'] if d['category'] == c['id']):
            main, *more = d['tables']
            files = ' · '.join(f'[{Path(f).name}](../{f})' for f in d['files'])
            docs = ' · '.join(f'[{f.removeprefix("docs/")}]({f.removeprefix("docs/")})' for f in [d['doc'], *d['moreDocs']])
            out += [f'#### {d["title"]}', '', f'`{d["id"]}` · {d["about"]}.' + (f' {d["detail"]}' if d['detail'] else ''), '',
                    f'- **Records:** {main["records"]:,}; each is {main["record"]}.' + (' Also: ' + '; '.join(f'{t["record"]} ({t["records"]:,})' for t in more) + '.' if more else ''),
                    f'- **Key fields:** {", ".join(f"`{f}`" for f in d["keyFields"])}',
                    f'- **Confidence:** {confidence_text(d["confidence"])}',
                    f'- **Read:** {docs} · {files} · [schema](../{d["schema"]})' + (f' · [`{d["generator"]}`](../{d["generator"]})' if d['generator'] else ' · kept by hand'),
                    f'- **Build and date:** {d["build"]}, updated {d["updated"]}',
                    f'- **Comes from:** {", ".join(ORIGINS[o] for o in d["origin"])}']
            if d['community']: out.append(f'- **Found by others:** {d["community"]}' + (' Sources: ' + '; '.join(map(source_text, d['sources'])) + '.' if d['sources'] else ''))
            out.append(f'- **Added or tested here:** {d["own"]}')
            if d['withheld']: out.append('- **Left out of exports:** ' + '; '.join(f'`{w["field"]}` ({w["why"]})' for w in d['withheld']) + '.')
            out.append('')
    return '\n'.join(out).rstrip()


def field_page(index):
    title = {d['id']: d['title'] for d in index['datasets']}
    out = ['| Field | What it means | Where the same name means something else |', '|---|---|---|']
    for f in index['fields']:
        differs = '<br>'.join(f'**{", ".join(title[n] for n in o["datasets"])}:** {o["means"]}' for o in f['differs'])
        out.append(f'| `{f["name"]}` | {f["means"]} | {differs} |')
    return '\n'.join(out)


def put(text, name, content, file):
    begin, end = MARK[0].format(name), MARK[1]
    if begin not in text or end not in text.split(begin, 1)[1]: raise IndexProblem(f'{file}: the marks {begin} and {end} are missing.')
    head, rest = text.split(begin, 1)
    return f'{head}{begin}\n{content}\n{end}{rest.split(end, 1)[1]}'


def outputs(root=ROOT):
    """{path: text} of everything this tool writes."""
    root, index = Path(root), build(root)
    readme, page = 'README.md', f'docs/{INDEX}.md'
    text = {f: (root / f).read_text('utf-8') for f in (readme, page)}
    return {f'data/{INDEX}.json': json.dumps(index, ensure_ascii=False, indent=1) + '\n',
            readme: put(text[readme], 'tables', readme_tables(index), readme),
            page: put(put(text[page], 'datasets', index_page(index), page), 'fields', field_page(index), page)}


def main(argv=None):
    p = argparse.ArgumentParser(description='Build the reference index, its page and the README tables.')
    p.add_argument('--root', default=str(ROOT))
    p.add_argument('--check', action='store_true', help='write nothing; exit 1 when something is out of date')
    a = p.parse_args(argv)
    try: made = outputs(a.root)
    except IndexProblem as e: raise SystemExit(f'reference index: {e}')
    old = [f for f, t in made.items() if not (Path(a.root) / f).exists() or (Path(a.root) / f).read_text('utf-8') != t]
    if a.check:
        if old: raise SystemExit(f'out of date: {", ".join(old)}. Run python tools/build_reference_index.py')
        print('up to date'); return
    for f in old: (Path(a.root) / f).write_text(made[f], encoding='utf-8', newline='\n')
    counts = json.loads(made[f'data/{INDEX}.json'])['counts']
    print(f'{counts["datasets"]} datasets, {counts["records"]:,} main records, {counts["pages"]} pages; ' + (f'wrote {", ".join(old)}' if old else 'nothing changed'))


if __name__ == '__main__':
    main()
