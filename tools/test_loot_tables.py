"""Synthetic tests for build_loot_tables.py: no game data."""
import json, unittest
from build_loot_tables import Names, build, dump
from romfs_extract import murmur3

A = 'Work/Actor/{}.engine__actor__ActorParam.gyml'.format


def item(kind, actor='', weight=100, count=1, **more):
    return {'Type': murmur3(kind), 'DropActorName': A(actor) if actor else '', 'DropCreateCount': count, 'DropProbability': weight,
            'BadLuckValueRate': 1.0, 'IsReplace': True, 'MostDepletedResource': [], **more}


GLOBAL = {'DropLotteryMasterData': {
    'ReplaceSetting': [{'Condition': murmur3('MpMax'), 'TargetActor': A('Jar'), 'ReplaceActor': [{'ReplaceActor': A('Coin'), 'Probability': 100}]},
                       {'TargetActor': A('Heart'), 'ReplaceActor': [{'ReplaceActor': A('Coin'), 'Probability': 100}]},
                       {'Condition': 12345, 'ReplaceActor': [{'ReplaceActor': A('Coin'), 'Probability': 100}]}],
    'DropUnlockCondition': [{'Actor': A('Jar'), 'GameDataName': 'SomeFlag'}],
    'DepletedInfoData1': {str(murmur3('Hp')): {'AddProbability': 30, 'BadLuckValueMedian': 1, 'BadLuckValueUpperAndLowerLimit': 2, 'DepletedValueList': [{'MaxNum': 9, 'NowNum': 3}]}},
    'DepletedInfoData2': {str(murmur3('Hp')): {'BadLuckValueMedian': 1, 'BadLuckValueUpperAndLowerLimit': 2, 'DepletedValueList': []}},
    'AreaUniqueRatio': {str(murmur3('Low')): 0.800000011920929, str(murmur3('High')): 1.2000000476837158},
    'BottleContentsAndCoefficients': [{'BottleItemType': murmur3('Fairy'), 'Coefficients': 12.0}],
    'MpActor': A('Jar'), 'HpActor': A('Heart'), 'FoliageDropInterval': 120.0, 'FoliageProbability': 8.0}}


def drops(**more):
    d = {'tables': {'T_Main': {'DropTableName': 'Pick', 'subs': ['S_Jar']}, 'T_Plain': {'subs': ['S_Mix']}, 'T_Plain2': {'subs': ['S_None']}, 'T_Empty': {'subs': []}},
         'subs': {'S_Jar': {'Items': [item('Mp')]}, 'S_Mix': {'Items': [item('Hp', weight=30), item('Other', 'Coin', 80)]}, 'S_None': {},
                  'S_Zero': {'Items': [item('Hp', weight=0)]}, 'S_Low': {'Items': [item('Hp', weight=10)]}, 'S_Keep': {'Items': [item('Mp', IsReplace=False)]},
                  'S_Unknown': {'Items': [item('ArrowOrDekuSeed')]},
                  'S_Max': {'LotteryType': murmur3('Max'), 'Items_Max_FirstCandidate': {'Type': murmur3('Hp')}, 'Items_Max_SecondCandidate': [{'Type': murmur3('Mp')}, {'Type': 777}]},
                  'S_Left': {'LotteryType': murmur3('Probability'), 'Items': [item('Rupee', 'Coin')], 'Items_Max_FirstCandidate': {'Type': murmur3('Rupee')}}},
         'actors': {'Pot': ['T_Main', 'T_Plain', 'T_Plain2']},
         'placed': [{'scene': 'B', 'id': 2**64 - 1, 'actor': 'Pot', 'params': {'Drop__DropTable': 'Pick'}},
                    {'scene': 'A', 'id': 2**53 + 1, 'actor': 'Pot', 'params': {'Drop__CheckActor': 'Shield', 'Drop__DropActor': 'Shield', 'Drop__DropActor_Substitute': 'Coin'}},
                    {'scene': 'A', 'id': 5, 'actor': 'Pot', 'params': {}}]}
    return {**d, **more}


class LootTables(unittest.TestCase):
    def setUp(self):
        self.d = build(drops(), GLOBAL); self.sub = {s['name']: s for s in self.d['subtables']}

    def test_kinds(self):
        self.assertEqual({k: s['kind'] for k, s in self.sub.items()},
                         {'S_Jar': 'one entry at 100', 'S_Mix': 'several weights', 'S_None': 'nothing listed', 'S_Zero': 'zero weights', 'S_Low': 'one entry below 100',
                          'S_Keep': 'one entry at 100', 'S_Unknown': 'one entry at 100', 'S_Max': 'ordered candidates', 'S_Left': 'one entry at 100'})

    def test_single_entry_names_actor_and_replacements(self):
        self.assertEqual((self.sub['S_Jar']['onlyResult'], self.sub['S_Jar']['replaceConditions']), ('Jar', ['MpMax']))
        self.assertEqual(self.sub['S_Keep']['replaceConditions'], [])
        self.assertEqual((self.sub['S_Unknown']['onlyResult'], self.sub['S_Unknown']['replaceConditions']), (None, None))

    def test_no_odds_from_weights(self):
        self.assertIsNone(self.sub['S_Mix']['onlyResult'])
        self.assertEqual(self.d['checks']['weightSumsNot100'], {'S_Mix': 110, 'S_Zero': 0, 'S_Low': 10})
        self.assertIsNone(self.sub['S_None']['weightSum'])

    def test_missing_condition_and_target_stay_null(self):
        r = self.d['globalRules']['replace']
        self.assertIsNone(r[1]['condition']); self.assertIsNone(r[2]['target']); self.assertEqual(r[2]['condition'], 'hash:12345')
        self.assertIsNone(self.d['globalRules']['depletedMild'][0]['addProbability'])

    def test_ids_exact_and_sorted(self):
        self.assertEqual([p['id'] for p in self.d['placed']], ['5', str(2**53 + 1), str(2**64 - 1)])
        self.assertEqual(json.loads(dump(self.d))['placed'][2]['id'], str(2**64 - 1))

    def test_override_resolves_by_selector(self):
        self.assertEqual(self.d['placed'][2]['tables'], ['T_Main']); self.assertEqual(self.d['checks']['selectorsNotResolved'], [])
        x = drops(); x['placed'][0]['params']['Drop__DropTable'] = 'Nope'
        self.assertEqual(build(x, GLOBAL)['checks']['selectorsNotResolved'], [f'B/{2**64 - 1}'])

    def test_missing_references_reported(self):
        x = drops(); x['tables']['T_Main']['subs'] = ['Gone']; x['actors']['Pot'].append('T_Gone')
        self.assertEqual(build(x, GLOBAL)['checks']['missingReferences'], ['Gone', 'T_Gone'])

    def test_plain_tables_and_counts(self):
        self.assertEqual(self.d['checks']['actorsWithSeveralPlainTables'], ['Pot']); self.assertEqual(self.d['checks']['tablesWithoutSubtable'], ['T_Empty'])
        self.assertEqual((self.d['counts']['placed'], self.d['counts']['placedWithoutOverride'], self.d['counts']['placedWithCheckItem']), (3, 1, 1))

    def test_unknown_hash_is_not_named(self):
        n = Names({'Hp': 'test'})
        self.assertEqual((n(murmur3('Hp'), 'a'), n(777, 'a'), n(None, 'a')), ('Hp', 'hash:777', None))
        self.assertEqual([r['name'] for r in n.rows()], [None, 'Hp'] if murmur3('Hp') > 777 else ['Hp', None])

    def test_same_bytes_twice(self):
        self.assertEqual(dump(build(drops(), GLOBAL)), dump(build(drops(), GLOBAL)))


if __name__ == '__main__':
    unittest.main()
