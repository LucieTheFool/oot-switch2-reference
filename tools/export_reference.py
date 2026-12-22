"""Export the datasets as JSON Lines or CSV, with source, confidence and notices on every record.

    python tools/export_reference.py --out DIR                          everything, as JSON Lines
    python tools/export_reference.py --out DIR --format csv --dataset shop-stock --dataset items

DIR must be outside this repository: exports are never committed. It also gets NOTICES.md, CREDITS.md,
LICENSE and manifest.json. Fields marked private or restricted are left out and listed in the manifest.
The same data always gives the same files, byte for byte.
"""
import argparse, csv, hashlib, io, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_reference_index import build, source_text
from reference import ROOT, IndexProblem, config, credit, load, record_confidence, table, withhold

NOTICE = 'Mixed origins: keep the credit and terms of each source. See NOTICES.md and CREDITS.md.'
LEAD = ['id', 'dataset', 'table', 'build', 'confidence', 'origin', 'sources', 'licence', 'notice', 'within']
PRIVATE = re.compile(r'[A-Za-z]:[\\/]+Users[\\/]|/home/\w|/Users/\w', re.I)


def records(d, entry, root):
    """The dataset's records with everything needed to credit them, and what was left out."""
    data, removed = withhold(load(d['id'], entry, root), entry.get('withhold', []))
    licence = 'MIT (own work)' + ''.join(f'; {s["project"]}: {s["license"] or "no licence declared, facts only"}' for s in d['sources'])
    out = []
    for t in d['tables']:
        for rid, within, record in table(data, t['path'], [x['path'] for x in d['tables']])[0]:
            out.append({'id': f'{d["id"]}:{t["path"]}:{rid}', 'dataset': d['id'], 'table': t['path'], 'build': d['build'], 'confidence': record_confidence(record, d), 'origin': d['origin'],
                        'sources': credit(d), 'licence': licence, 'notice': NOTICE, 'within': within, 'record': record})
    return out, removed


def as_jsonl(rows):
    return ''.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n' for r in rows)


def as_csv(rows):
    """One column per field of the record; lists and objects are written as JSON. Large numbers stay text."""
    cell = lambda v: '' if v is None else v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    fields = list(dict.fromkeys(k for r in rows for k in (r['record'] if isinstance(r['record'], dict) else {'value': 0})))
    text = io.StringIO()
    w = csv.writer(text, lineterminator='\n')
    w.writerow(LEAD + [f'record.{f}' for f in fields])
    for r in rows:
        record = r['record'] if isinstance(r['record'], dict) else {'value': r['record']}
        w.writerow([cell(' | '.join(r[k]) if isinstance(r[k], list) else r[k]) for k in LEAD] + [cell(record.get(f)) for f in fields])
    return text.getvalue()


def notices(chosen):
    out = ['# Notices', '', 'This export combines the maintainer\'s own research with community findings. Our own work is MIT; see LICENSE.',
           'Facts from other projects stay under their credit and terms. They are not relicensed by this export. Full credits: CREDITS.md.', '']
    for d in chosen:
        out += [f'## {d["title"]} (`{d["id"]}`)', '']
        if d['community']: out.append(f'- Found by others: {d["community"]}')
        out += [f'- {source_text(s)}. Terms: {s["terms"]}' for s in d['sources']]
        out.append(f'- Added or tested here: {d["own"]}')
        out += [f'- Left out: `{w["field"]}`, {w["why"]}' for w in d['withheld']] + ['']
    return '\n'.join(out)


def export(out, form='jsonl', only=None, root=ROOT):
    """{file name: text} of a whole export; written to `out` when it is given."""
    root, cfg = Path(root), config(root)['dataset']
    if out is not None and (root.resolve() == Path(out).resolve() or root.resolve() in Path(out).resolve().parents): raise IndexProblem('choose a folder outside this repository; exports are never committed')
    index = build(root)
    missing = set(only or []) - {d['id'] for d in index['datasets']}
    if missing: raise IndexProblem(f'no dataset {", ".join(sorted(missing))}; the ids are in docs/reference-index.md')
    chosen, files, listed = [d for d in index['datasets'] if not only or d['id'] in only], {}, []
    for d in chosen:
        rows, removed = records(d, cfg[d['id']], root)
        made = {f'{d["id"]}.jsonl': as_jsonl(rows)} if form == 'jsonl' else {f'{d["id"]}.{t["path"].replace(".*", "").replace("*", "all").strip(".")}.csv': as_csv([r for r in rows if r['table'] == t['path']]) for t in d['tables']}
        for f, text in made.items():
            if PRIVATE.search(text): raise IndexProblem(f'{d["id"]}: a local path is in the data; nothing was written')
        files.update(made)
        listed.append({'dataset': d['id'], 'files': {f: hashlib.sha256(t.encode()).hexdigest() for f, t in made.items()}, 'records': len(rows), 'leftOut': [{**w, 'times': removed.get(w['field'], 0)} for w in d['withheld']], 'entry': d})
    files['NOTICES.md'] = notices(chosen)
    for f in ('CREDITS.md', 'LICENSE'): files[f] = (root / f).read_text('utf-8')
    files['manifest.json'] = json.dumps({'format': form, 'build': index['build'], 'notice': index['notice'], 'datasets': listed}, ensure_ascii=False, indent=1) + '\n'
    if out is not None:
        Path(out).mkdir(parents=True, exist_ok=True)
        for f, t in files.items(): (Path(out) / f).write_text(t, encoding='utf-8', newline='\n')
    return files


def main(argv=None):
    p = argparse.ArgumentParser(description='Export the datasets with their sources, confidence and notices.')
    p.add_argument('--out', required=True, help='a folder outside this repository')
    p.add_argument('--format', choices=('jsonl', 'csv'), default='jsonl')
    p.add_argument('--dataset', action='append', help='only this dataset; can be repeated')
    p.add_argument('--root', default=str(ROOT))
    a = p.parse_args(argv)
    try: files = export(a.out, a.format, a.dataset, a.root)
    except IndexProblem as e: raise SystemExit(f'export: {e}')
    m = json.loads(files['manifest.json'])
    print(f'{len(m["datasets"])} datasets, {sum(d["records"] for d in m["datasets"]):,} records, {len(files)} files in {a.out}')


if __name__ == '__main__':
    main()
