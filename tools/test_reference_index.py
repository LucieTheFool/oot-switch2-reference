"""Tests for the reference index, lookup and export: small made-up datasets, then the committed files."""
import csv, io, json, re, shutil, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_reference_index as B
import export_reference as X
import lookup as L
from reference import ROOT, IndexProblem, read_json, table, withhold

BIG = 2**63 + 5
CONFIG = """
[category]
things = "Things"
[project.friend]
name = "friend/tool"
commit = "abcdef12"
terms = "Keep the credit"
url = "https://github.com/friend/tool"
[dataset.chests]
title = "Chests"
category = "things"
about = "Made-up chests"
tables = { rows = "one chest", scenes = "one scene", "scenes.*.objects" = "one object" }
keyFields = ["id", "flag"]
origin = ["community", "own-static"]
sources = ["friend: names"]
community = "The names."
own = "The flags."
withhold = [{ field = "player", why = "private" }, { field = "list", when_null = "license", why = "no licence" }]
doc = "docs/chests.md"
updated = "2026-01-01"
[page."docs/reference-index.md"]
title = "Index"
category = "things"
about = "All"
[[field]]
name = "id"
means = "The placement ID."
"""
CHESTS = {'build': '1.1.1', 'confidence': 'likely', 'source': {'project': 'friend/tool', 'commit': 'abcdef1234'},
          'rows': [{'id': str(BIG), 'actor': 'Box_A', 'flag': '0x00000001', 'player': 'secret'}, {'id': '7', 'actor': 'Box_AB', 'flag': None, 'confidence': 'guess', 'lists': [{'license': None, 'list': [1]}, {'license': 'MIT', 'list': [2]}]}],
          'scenes': [{'scene': 'Cave', 'objects': [{'id': '9', 'note': 'near Box_A'}]}]}
MARKS = '{}\n<!-- generated: {} -->\n<!-- end of generated part -->\n'


class MadeUp(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, self.root)
        for f in ('data', 'docs', 'schemas', 'tools'): (self.root / f).mkdir()
        self.write('tools/reference_index.toml', CONFIG); self.write('data/chests.json', json.dumps(CHESTS)); self.write('schemas/chests.schema.json', '{}'); self.write('docs/chests.md', '# Chests\n')
        self.write('README.md', 'top\n' + MARKS.format('', 'tables') + 'end\n'); self.write('docs/reference-index.md', MARKS.format('', 'fields') + MARKS.format('', 'datasets'))
        self.write('CREDITS.md', 'credit: friend\n'); self.write('LICENSE', 'MIT\n')

    def write(self, name, text): (self.root / name).write_text(text, encoding='utf-8')
    def fails(self, part): self.assertRaisesRegex(IndexProblem, part, B.build, self.root)
    def change(self, a, b): self.assertIn(a, CONFIG); self.write('tools/reference_index.toml', CONFIG.replace(a, b))

    def test_counts_confidence_and_sources(self):
        d = B.build(self.root)['datasets'][0]
        self.assertEqual((d['records'], [t['id'] for t in d['tables']], d['confidence']['stated'], d['confidence']['levels']), (2, ['id', 'scene', 'id'], 'likely', {'guess': 1}))
        self.assertEqual((d['sources'][0]['project'], d['sources'][0]['license']), ('friend/tool', None))

    def test_a_dataset_without_entry_stops_the_build_and_one_entry_fixes_it(self):
        self.write('data/bosses.json', '{"confidence": "likely", "fights": [{"id": "a"}]}'); self.write('schemas/bosses.schema.json', '{}'); self.write('docs/bosses.md', '# Bosses\n')
        self.fails(r'data/bosses\.json has no entry\. Add \[dataset\.bosses\]')
        self.write('tools/reference_index.toml', CONFIG + '[dataset.bosses]\ntitle = "Bosses"\ncategory = "things"\nabout = "x"\ntables = { fights = "one fight" }\nkeyFields = ["id"]\norigin = ["own-static"]\nown = "x"\ndoc = "docs/bosses.md"\nupdated = "2026-01-01"\n')
        self.assertIn('docs/bosses.md', B.outputs(self.root)['README.md'])

    def test_what_does_not_fit_is_named(self):
        self.write('docs/stray.md', '# x\n'); self.fails(r'docs/stray\.md has no entry'); (self.root / 'docs/stray.md').unlink()
        for a, b, message in (('rows = "one chest"', 'gone = "one chest"', 'table "gone"'), ('"flag"]', '"nope"]', 'no field "nope"'), ('sources = ["friend: names"]', 'sources = []', 'does not credit'),
                              ('[dataset.chests]', '[project.other]\nname = "x/lists"\nterms = "t"\n[dataset.chests]', 'names x/lists'),
                              ('community = "The names."', '', 'what others found'), ('name = "id"\nmeans', 'name = "zzz"\nmeans', '"zzz" is not used'), ('own = "The flags."', '', 'lacks own')):
            self.change(a, b); self.fails(message)

    def test_check_mode_and_text_outside_the_marks(self):
        self.assertRaises(SystemExit, B.main, ['--root', str(self.root), '--check'])
        B.main(['--root', str(self.root)]); B.main(['--root', str(self.root), '--check'])
        text = (self.root / 'README.md').read_text('utf-8')
        self.assertTrue(text.startswith('top\n') and text.endswith('end\n'))

    def test_a_table_inside_another_is_not_listed_twice(self):
        self.assertEqual(table(CHESTS, 'scenes', ['scenes.*.objects'])[0], [('Cave', ['Cave'], {'scene': 'Cave'})])

    def test_ids_of_records_without_a_name(self):
        ids = lambda *rows: [i for i, _, _ in table({'a': list(rows)}, 'a')[0]]
        a, b, again = ids({'x': 1}, {'x': 2}, {'x': 1})
        self.assertEqual((again, ids({'x': 2}, {'x': 1})), (a + '#2', [b, a]))  # the order does not matter
        self.assertEqual(table({'a': [{'id': 1, 'scene': 'p'}, {'id': 1, 'scene': 'q'}, {'id': 2, 'scene': 'q'}]}, 'a')[1], 'id+scene')

    def test_withhold(self):
        clean, count = withhold(CHESTS, [{'field': 'player'}, {'field': 'list', 'when_null': 'license'}])
        self.assertEqual((count, clean['rows'][1]['lists']), ({'list': 1, 'player': 1}, [{'license': None}, {'license': 'MIT', 'list': [2]}]))

    def test_export_keeps_credit_and_leaves_out_private_fields(self):
        for form in ('jsonl', 'csv'):
            files = X.export(None, form, root=self.root)
            data = ''.join(t for f, t in files.items() if f.endswith(form))
            self.assertNotIn('secret', data); self.assertIn(str(BIG), data)
            self.assertIn('friend/tool', files['NOTICES.md']); self.assertIn('Keep the credit', files['NOTICES.md']); self.assertEqual(files['CREDITS.md'], 'credit: friend\n')
            self.assertEqual([(w['field'], w['times']) for w in json.loads(files['manifest.json'])['datasets'][0]['leftOut']], [('player', 1), ('list', 1)])
            rows = [json.loads(l) for l in data.splitlines()] if form == 'jsonl' else list(csv.DictReader(io.StringIO(files['chests.rows.csv'])))
            for r in rows: self.assertTrue(r['notice'] and r['licence'] and r['confidence'] and 'friend/tool@abcdef12' in r['sources'])
            self.assertEqual([r['confidence'] for r in rows[:2]], ['likely', 'guess'])
            self.assertEqual(files, X.export(None, form, root=self.root))

    def test_export_refuses_the_repository_and_local_paths(self):
        self.assertRaisesRegex(IndexProblem, 'outside', X.export, self.root / 'out', root=self.root)
        self.write('data/chests.json', json.dumps(CHESTS).replace('near Box_A', 'C:' + '\\\\Users\\\\me')); self.assertRaisesRegex(IndexProblem, 'local path', X.export, None, root=self.root)

    def test_lookup(self):
        B.main(['--root', str(self.root)])
        found = lambda q: [h['id'] for h in L.lookup(q, self.root)[1]]
        self.assertEqual(found('box_a'), [f'chests:rows:{BIG}', 'chests:scenes.*.objects:9'])  # not Box_AB
        self.assertEqual(found(f'0x{BIG:016x}'), [f'chests:rows:{BIG}']); self.assertEqual(found('0x1'), [f'chests:rows:{BIG}']); self.assertEqual(found('nothing'), [])
        hit = L.lookup('Box_A', self.root)[1][0]
        self.assertEqual((hit['confidence'], hit['sources']), ('likely', ['friend/tool@abcdef12']))


def links(file):
    text = re.sub(r'```.*?```', '', (ROOT / file).read_text('utf-8'), flags=re.S)
    for link in re.findall(r'\]\(([^)\s]+)\)', text):
        if not re.match(r'[a-z]+:', link):
            path, _, anchor = link.partition('#')
            yield ((ROOT / file).parent / path).resolve() if path else (ROOT / file).resolve(), anchor


def anchors(file):
    text = re.sub(r'```.*?```', '', Path(file).read_text('utf-8'), flags=re.S)
    return {re.sub(r'[^\w\- ]', '', re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', h).lower()).strip().replace(' ', '-') for h in re.findall(r'^#+ (.+)$', text, re.M)}


class Committed(unittest.TestCase):
    PAGES = ('README.md', 'docs/reference-index.md', 'docs/contributing.md')

    def test_up_to_date(self):
        for f, text in B.outputs().items(): self.assertEqual((ROOT / f).read_text('utf-8') == text, True, f'{f} is out of date: run python tools/build_reference_index.py')

    def test_links_and_anchors_work(self):
        for page in self.PAGES:
            for path, anchor in links(page):
                self.assertTrue(path.exists(), f'{page}: {path}')
                if anchor: self.assertIn(anchor, anchors(path), f'{page}: {path.name}#{anchor}')

    def test_everything_can_be_reached(self):
        reached = {p for page in self.PAGES[:2] for p, _ in links(page)}
        reached |= {p for p, _ in links('docs/keys/index.md')}  # linked from the README
        for f in [*(ROOT / 'docs').rglob('*.md'), *(ROOT / 'data').rglob('*.json'), *(ROOT / 'schemas').glob('*.json')]:
            self.assertIn(f.resolve(), reached, f'{f.name} is not linked')

    def test_credits_come_before_the_first_table(self):
        text = (ROOT / 'README.md').read_text('utf-8')
        self.assertIn('combines our own research on the Ocarina of Time remake with findings from community repositories', text[:text.index('|---')])
        self.assertIn('](CREDITS.md)', text[:text.index('|---')])

    def test_the_rows_stay_short(self):
        for line in (ROOT / 'README.md').read_text('utf-8').splitlines():
            if line.startswith('|') and '](docs/' in line: self.assertLess(len(re.sub(r'\]\([^)]*\)', ']', line)), 200, line)

    def test_actor_to_location_to_reward(self):
        """The example in docs/reference-index.md."""
        hits = L.lookup('Obj_TBox_A_01_memo11')[1]
        place, = L.locations(hits)
        self.assertEqual((place['id'], place['reward'], place['flag'], place['checklist']), ('2967378296224661060', 'Obj_Heart_Piece', '0xDA9DFF2C', ['heart_pieces.035']))
        self.assertIn('hiKareeem/Clawshot@ae01d560', place['sources']); self.assertEqual(place['confidence'], 'likely')
        out, sys.stdout = sys.stdout, io.StringIO()
        try: L.show('Obj_TBox_A_01_memo11', {}, hits, 3, False); shown = sys.stdout.getvalue()
        finally: sys.stdout = out
        example = re.search(r'```\n(Location and reward\n.*?)```', (ROOT / 'docs/reference-index.md').read_text('utf-8'), re.S)[1]
        self.assertIn(example, shown)
        terms = L.terms_for(place['id'])
        self.assertIn(place['flag'], terms)  # the ID alone leads to the save flag
        self.assertIn('checklist', {h['dataset'] for h in L.lookup(place['flag'])[1]})

    def test_real_export_keeps_notices_and_restrictions(self):
        names = ['save-editor-coverage', 'time-of-day', 'hundo-gap-analysis', 'achievements', 'shop-stock']
        files = X.export(None, only=names)
        self.assertEqual(files, X.export(None, only=names))
        for w in (w for d in json.loads(files['manifest.json'])['datasets'] for w in d['leftOut']): self.assertNotIn(f'"{w["field"]}":' if w['onlyWhenMissing'] is None else '\0', ''.join(t for f, t in files.items() if f.endswith('.jsonl')))
        self.assertNotIn('oot_flags_db', files['save-editor-coverage.jsonl'])  # the editor without a licence
        self.assertIn('OOT-SW2SE', files['NOTICES.md']); self.assertEqual(files['CREDITS.md'], (ROOT / 'CREDITS.md').read_text('utf-8'))


if __name__ == '__main__':
    unittest.main()
