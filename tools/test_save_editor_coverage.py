"""Audit invariants for the checked-in coverage (stdlib; upstream clones not required)."""
from collections import Counter
import json
from pathlib import Path
import re
import unittest

from tools.save_editor_coverage import SENTINELS, fnv1a64, hex_key, murmur3


class CoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(Path('data/save-editor-coverage.json').read_text(encoding='utf-8'))
        cls.keys = {}
        for path in sorted(Path('data/keys').glob('*.json')):
            if path.stem != 'index':
                cls.keys[path.as_posix()] = json.loads(path.read_text(encoding='utf-8'))
        cls.refs32 = {r['hash'] for rows in cls.keys.values() for r in rows}
        cls.refs64 = {r['key'] for r in json.loads(Path('data/keys64.json').read_text(encoding='utf-8'))}
        cls.refs = cls.refs32 | cls.refs64

    def test_hash_vectors(self):
        for name, expected in [('', 0), ('hello', 0x248BFA47), ('foo', 0xF6A5C420),
                               ('PlayerStatus.CurrentRupee', 0xA77921D7), ('OptionData.VoiceLanguage', 0xA2DCDC9D)]:
            self.assertEqual(murmur3(name), expected, name)
        self.assertEqual(fnv1a64(''), 0xCBF29CE484222325)
        self.assertEqual(fnv1a64('hello'), 0xA430D84680AABD0B)
        self.assertEqual(fnv1a64('foobar'), 0x85944171F73967E8)

    def test_item_identity_not_counted_twice(self):
        items = json.loads(Path('data/items.json').read_text(encoding='utf-8'))
        ids = {r['hash'] for item in items['entries'] for r in item['keys'].values()}
        ids.update(group['capacityHash'] for group in items['capacityGroups'])
        ids.update(hex_key(murmur3(mask[k])) for mask in items['amiibo']['masks'] for k in ('ownedKey', 'countKey'))
        self.assertLessEqual(ids, self.refs32)
        self.assertEqual(self.data['referenceCounts'], {'u32': len(self.refs32), 'u64': len(self.refs64)})

    def test_numeric_coverage_partitions(self):
        union = set()
        for editor in self.data['editors']:
            with self.subTest(editor=editor['repository']):
                matched = [r['hash'] for r in editor['matched']]
                missing = [r['hash'] for r in editor['missing']]
                ids = set(matched + missing)
                counts = editor['counts']
                self.assertEqual(len(ids), len(matched) + len(missing))
                self.assertEqual(set(matched), ids & self.refs)
                self.assertEqual(set(missing), ids - self.refs)
                self.assertEqual(counts['editorFields'], len(ids))
                self.assertEqual(counts['matched'], len(matched))
                self.assertEqual(counts['missingFromReference'], len(missing))
                self.assertEqual(counts['referenceFieldsAbsentFromEditor'], len(self.refs - ids))
                self.assertEqual(counts['missingByScope'], dict(Counter(r['file'] or 'unspecified' for r in editor['missing'])))
                self.assertEqual(counts['missing64Bit'], sum(len(h) == 18 for h in missing))
                self.assertFalse(ids.intersection(hex_key(h) for h in SENTINELS))
                union.update(missing)
        self.assertEqual(self.data['distinctMissingCounts'], dict(u32=sum(len(h) == 10 for h in union), u64=sum(len(h) == 18 for h in union)))

    def test_spellings_and_placement_labels(self):
        for editor in self.data['editors']:
            rejected = 0
            for row in editor['matched'] + editor['missing']:
                h = row['hash']
                self.assertIsNotNone(re.fullmatch(r'0x(?:[0-9A-F]{8}|[0-9A-F]{16})', h))
                for name in row.get('verifiedNames', []):
                    self.assertEqual(hex_key(murmur3(name)), h)
                for alias in row.get('unverifiedNames', []):
                    self.assertEqual(hex_key(murmur3(alias['name'])), alias['computedHash'])
                    self.assertNotEqual(alias['computedHash'], h)
                    rejected += 1
                if 'labelFNV1a64' in row:
                    hint = row['placementHint']
                    label = '{actor} @ {scene} (+{relativeIndex})'.format(**hint)
                    self.assertEqual(hex_key(fnv1a64(label), 64), row['labelFNV1a64'])
                    self.assertNotEqual(row['labelFNV1a64'], h)
                    self.assertIsNone(row['name'])
            self.assertEqual(rejected, editor['counts']['unverifiedNames'])

    def test_every_lead_is_attached_to_an_existing_hash(self):
        actual = {(path, r['hash']): r['editorLead'] for path, rows in self.keys.items() for r in rows if 'editorLead' in r}
        expected = {(r['referenceFile'], r['hash']): {k: v for k, v in r.items() if k not in ('referenceFile', 'hash')}
                    for r in self.data['keyLeads']}
        self.assertEqual(actual, expected)
        conflicts = {r['hash'] for editor in self.data['editors'] for r in editor['referenceConflicts']}
        for (_, key), lead in actual.items():
            self.assertNotIn(key, conflicts)
            self.assertEqual(lead['confidence'], 'likely')
            if lead['kind'] == 'name':
                self.assertEqual(hex_key(murmur3(lead['candidateName'])), key)

    def test_priority_fields_and_mismatches(self):
        traiver, oot26, zhaow = ({r['hash']: r for r in source['missing']} for source in self.data['editors'])
        self.assertEqual(traiver['0xA2DCDC9D']['candidateName'], 'OptionData.VoiceLanguage')
        self.assertEqual(oot26['0xA2DCDC9D']['editorDefault'], 0x69B014CE)
        self.assertEqual(oot26['0x605E5DF8']['name'], 'IsLastSelectedMQMode')
        self.assertEqual(oot26['0x5526DB84']['type'], 'Bool')
        self.assertIsNone(oot26['0x5526DB84']['name'])
        self.assertEqual(traiver['0x5EE50BED']['type'], 'Int')
        self.assertEqual(zhaow['0x25F03CAA']['type'], 'u32')
        self.assertNotIn('0x5EE50BED', zhaow)
        self.assertEqual(zhaow['0x1DF11487']['unverifiedNames'][0]['computedHash'], '0xAFE8C509')
        self.assertEqual(traiver['0x1DF11487']['verifiedNames'], ['DungeonInfo.FireTemple.SmallKeyNum'])


if __name__ == '__main__':
    unittest.main()
