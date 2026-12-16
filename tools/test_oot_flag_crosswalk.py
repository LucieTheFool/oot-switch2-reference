"""Invariants for the original-flag crosswalk."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load(p):
    return json.loads((ROOT / p).read_text(encoding='utf-8'))


class CrosswalkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = load('data/oot-original-flag-crosswalk.json')
        cls.rows = cls.doc['rows']
        cls.keys = {r['hash']: r['name'] for f in (ROOT / 'data/keys').glob('*.json') if f.name != 'index.json'
                    for r in load(f'data/keys/{f.name}') if r.get('name')}

    def test_counts_add_up(self):
        c = self.doc['counts']
        self.assertEqual(c['scanned'], len(self.rows))
        self.assertEqual(c['matched'] + c['unmatched'], c['scanned'])
        self.assertEqual(c['matched'], sum(1 for r in self.rows if r['ourKeys']))

    def test_unique_rows(self):
        ids = [(r['category'], r['name']) for r in self.rows]
        self.assertEqual(len(ids), len(set(ids)))

    def test_matches_point_at_real_keys_with_confidence_and_evidence(self):
        for r in self.rows:
            if r['ourKeys']:
                self.assertIn(r['confidence'], ('likely', 'guess'))
                self.assertTrue(r['evidence'] and r['basis'])
                for h, n in zip(r['ourKeys'], r['ourKeyNames']):
                    self.assertEqual(self.keys.get(h), n, r['name'])
            else:
                self.assertIsNone(r['confidence'])

    def test_bit_positions(self):
        by = {(r['category'], r['name']): r for r in self.rows}
        r = by['eventChkInf', 'EVENTCHKINF_OBTAINED_MASTER_SWORD']
        self.assertEqual((r['index'], r['bit']), (4, 5))
        r = by['eventChkInf', 'EVENTCHKINF_SONGS_FOR_FROGS_STORMS']
        self.assertEqual((r['index'], r['bit']), (13, 6))
        self.assertEqual(by['questItems', 'QUEST_SONG_TIME']['bit'], 0x10)

    def test_no_private_text(self):
        text = (ROOT / 'docs/oot-original-flag-crosswalk.md').read_text(encoding='utf-8') + json.dumps(self.doc)
        for bad in ('C:\\Users', 'C:/Users', '/Users/'):
            self.assertNotIn(bad, text)


if __name__ == '__main__':
    unittest.main()
