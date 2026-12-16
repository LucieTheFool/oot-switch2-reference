"""Invariants and spot checks for the published randomizer cross-reference."""
from collections import Counter
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


class CrossrefTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = 'data/randomizer-crossref.json'
        if not (ROOT / path).exists():
            raise AssertionError(f'Missing deliverable: {path}')
        cls.audit = read(path)
        cls.rows = cls.audit['locations']

    def row(self, source, catalog, location_id):
        return next(r for r in self.rows if (r['source'], r['catalog'], r['id']) == (source, catalog, location_id))

    def test_pinned_primary_catalog_rows_are_all_present(self):
        actual = Counter((r['source'], r['catalog']) for r in self.rows)
        self.assertEqual(actual['ootrr', 'data/locations.json'], 392)
        self.assertEqual(actual['clawshot', 'src/clawshot/data/locations.toml'], 742)
        self.assertEqual(actual['ootrr', 'data/shops.json'], 64)
        self.assertEqual(actual['ootrr', 'data/entrances.json'], 167)
        self.assertEqual(actual['ootrr', 'data/pots_catalog.json'], 284)
        self.assertEqual(actual['ootrr', 'data/pots_remake.json'], 196)
        self.assertEqual(actual['ootrr', 'data/rocks_catalog.json'], 242)

    def test_location_identity_and_counts(self):
        identities = {(r['source'], r['catalog'], r['id']) for r in self.rows}
        self.assertEqual(len(self.rows), len(identities))
        for source, summary in self.audit['coverage'].items():
            subset = [r for r in self.rows if r['source'] == source]
            self.assertEqual(summary['rows'], len(subset))
            for category, count in summary['categories'].items():
                rows = [r for r in subset if category in r['categories']]
                self.assertEqual(count['rows'], len(rows))
                self.assertEqual(count['withOurKey'], sum(isinstance(r['ourKeys'], list) for r in rows))
                self.assertEqual(count['withCompletionKey'], sum(any(
                    isinstance(f['ourKey'], dict) and f['role'] in {'opened', 'pickup', 'check'} for f in r['flags']
                ) for r in rows))
        self.assertEqual(len(self.audit['sharedPlacementIds']['chests']), 193)

    def test_native_chest_flag_is_not_the_raw_actor_hash(self):
        row = self.row('clawshot', 'src/clawshot/data/locations.toml', '15856256242099990922')
        self.assertEqual(row['flags'][0]['name'], 'IsTreasureBoxOpen.15856256242099990922')
        self.assertEqual(row['flags'][0]['hash'], '0x7001F17C')
        self.assertEqual(row['flags'][0]['saveFile'], 'progress.sav')
        self.assertEqual(row['ourKeys'][0]['hash'], '0x7001F17C')
        self.assertIn('heart_pieces.004', row['checklist'])
        self.assertTrue(all(f['role'] != 'pickup' for f in row['flags']))

    def test_missing_named_flag_remains_unresolved_even_with_external_metadata(self):
        row = self.row('clawshot', 'src/clawshot/data/locations.toml', '1171460703078800858')
        self.assertEqual(row['flags'][0]['hash'], '0x8B9A3D0F')
        self.assertEqual(row['ourKeys'], 'no key in our list')
        audit = self.audit['chestAudit']
        self.assertEqual(len(audit['namedFlags']), 206)
        self.assertEqual(len(audit['roomPlacements']), 138)
        self.assertEqual(sum(bool(r['namedFlag']) for r in audit['roomPlacements']), 132)
        self.assertEqual(sum(r['rawIdSeenInFullSave'] for r in audit['roomPlacements']), 3)

    def test_minigame_reward_not_applied_to_repeat_chest(self):
        cat = 'src/clawshot/data/locations.toml'
        first = self.row('clawshot', cat, '16881481538337649070')
        repeat = self.row('clawshot', cat, '6781536951709667179')
        self.assertIn('heart_pieces.029', first['checklist'])
        self.assertNotIn('heart_pieces.029', repeat['checklist'])
        self.assertFalse(any(f.get('name') == 'MiniGame_ChoiceTreasure_IsClear' and f['role'] == 'check' for f in repeat['flags']))

    def test_skulltula_direct_join_and_remake_rule_link(self):
        cat = 'src/clawshot/data/locations.toml'
        skull = self.row('clawshot', cat, '186694424287048567')
        self.assertEqual(skull['ourKeys'][0]['hash'], '0x02974596F92CF377')
        self.assertIn('gold_skulltulas.071', skull['checklist'])
        heart = self.row('clawshot', cat, '715147239509454487')
        self.assertTrue(any(x['file'].endswith('adult_death_mountain_trail.toml') for x in heart['logic']))
        self.assertIn('heart_pieces#23', heart['referenceLogic'])

    def test_frog_names_are_joined_by_grant_event(self):
        row = self.row('ootrr', 'data/flow_locations.json', 'ZR Frogs Ocarina Game')
        self.assertEqual(row['grantIds'], ['MiniGame_FrogTenors/Event384'])
        self.assertEqual(row['checklist'], ['heart_pieces.027'])
        self.assertEqual({p['name'] for p in row['logic']}, {'ZR Frogs in the Rain'})
        retry = self.row('clawshot', 'src/clawshot/data/locations.toml', 'MiniGame_FrogTenors/Event75')
        self.assertEqual(retry['checklist'], ['heart_pieces.028'])
        self.assertIn('ZR Frogs Bug Game', {p['name'] for p in retry['logic'] if p['source'] == 'ootrr'})

    def test_kokiri_bean_hash_disagreement_is_not_resolved_by_region_name(self):
        binding = next(r for r in self.audit['logicAudit']['trackerBindings']
                       if (r['group'], r['name']) == ('bean_spots', 'Kokiri Forest'))
        self.assertEqual(binding['flag']['hash'], '0xE7BB7F2F')
        self.assertEqual(binding['flag']['ourKey'], 'no key in our list')
        self.assertEqual(binding['conflictsWith']['hash'], '0xB55ACADD')
        self.assertEqual(binding['checklist'], [])

    def test_shop_counters_are_not_checklist_flags(self):
        row = self.row('ootrr', 'data/shops.json', 'shop:Npc_Kokiri_001_Shop_Child.0')
        self.assertEqual({f['role'] for f in row['flags']}, {'sale_counter'})
        self.assertIn('0x151A0FA7', [f['hash'] for f in row['flags']])
        self.assertEqual(row['ourKeys'], 'no key in our list')
        self.assertEqual(row['checklist'], [])

    def test_all_links_resolve_to_reference_records(self):
        checklist = {r['id'] for r in read('data/checklist.json')['entries']}
        logic = {r['id'] for r in read('data/logic.json')['locations']}
        refs = {p.relative_to(ROOT).as_posix(): {r.get('hash', r.get('key')) for r in read(p)}
                for p in [*ROOT.glob('data/keys/*.json'), ROOT / 'data/keys64.json'] if p.stem != 'index'}
        for row in self.rows:
            self.assertIn(row['confidence'], {'likely', 'guess'})
            self.assertTrue(row['evidence'])
            self.assertTrue(set(row['checklist']) <= checklist)
            self.assertTrue(set(row['referenceLogic']) <= logic)
            for key in row['ourKeys'] if isinstance(row['ourKeys'], list) else []:
                self.assertIn(key['hash'], refs[key['file']])


if __name__ == '__main__':
    unittest.main()
