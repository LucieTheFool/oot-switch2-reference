"""Synthetic tests for build_item_acquisition.py: no game data."""
import unittest
from build_item_acquisition import AGE_CHART, GRANT, age_change, build, chart_grants, compare, held, save_rows
from romfs_extract import murmur3

A = 'Work/Actor/{}.engine__actor__ActorParam.gyml'.format


def actor(**comp):
    return {'components': {'PouchContentRef': 'own'}, 'files': {'own': comp, 'parent': {'PouchActor': A('Wrong')}}}


POUCH = [
    {'__RowId': 'Item_A', 'BundleActorNum': 1, 'PouchCategory': 'Material', 'PouchSpecialDeal': 'None'},
    {'__RowId': 'Obj_A', 'BundleActorNum': 1},
    {'__RowId': 'Bundle_A', 'BundleActorNum': 5, 'BundleActor': A('Obj_A'), 'IsAutoSaveAfterGet': False},
    {'__RowId': 'Item_Boot', 'ChildEquipment': 'None', 'AdultEquipment': A('Armor_Boot')},
    {'__RowId': 'Armor_Boot'},
    {'__RowId': 'Item_Loop', 'BundleActor': A('Item_Loop')},
    {'__RowId': 'Pouch_A'}, {'__RowId': 'Pouch_Loop'},
    {'__RowId': 'Bag', 'AfterExpansionMaxNum': 20, 'ExpansionMaxNumActor': A('Item_A') + ',' + A('Obj_A')}]
ACTORS = {'Obj_A': actor(PouchActor=A('Item_A'), DefaultAutoGet=True), 'Bundle_A': actor()}
KEYS = {murmur3('IsGet.Item_A'), murmur3('PouchData.Item_A.StockNum'), murmur3('IsGet.Armor_Boot'), murmur3('IsGet.Bag')}
ROWS = [
    {'call': GRANT, 'flow': 'B', 'from': ['Take'], 'params': {'Actor': 'Item_A', 'Num': -1, 'IsEquipDIrect': False}},
    {'call': GRANT, 'flow': 'A', 'from': ['Give'], 'params': {'Actor': {'argument': 'Which'}, 'Num': 1}},
    {'call': 'EventTriggerHealLifeMax', 'flow': 'Bed', 'from': ['Sleep'], 'params': {}},
    {'call': 'EventTalk', 'flow': 'A', 'from': ['Give'], 'params': {}}]


class Items(unittest.TestCase):
    def setUp(self):
        self.data = build(POUCH, ACTORS, ROWS, KEYS)
        self.by = {i['item']: i for i in self.data['items']}

    def rows(self, name):
        return [(r['row'], r['via']) for r in self.by[name]['ownership']['rows']]

    def test_own_key_ends_the_search(self):
        self.assertEqual(self.rows('Item_A'), [('Item_A', [])])

    def test_links_are_followed_through_the_resolved_component_only(self):
        self.assertEqual(self.rows('Obj_A'), [('Item_A', ['PouchActor'])])
        self.assertEqual(self.rows('Bundle_A'), [('Item_A', ['BundleActor', 'PouchActor'])])

    def test_equipment_link_is_not_proof_of_ownership_by_the_other_age(self):
        self.assertEqual(self.rows('Item_Boot'), [('Armor_Boot', ['AdultEquipment'])])
        self.assertEqual(self.by['Item_Boot']['usable']['equipmentNamedFor'], ['adult'])

    def test_self_link_terminates_and_stays_unknown(self):
        self.assertEqual(self.rows('Item_Loop'), [])

    def test_two_ages_give_two_rows(self):
        table = {'I': {'ChildEquipment': A('C'), 'AdultEquipment': A('D')}, 'C': {}, 'D': {}}
        self.assertEqual([t for t, _ in save_rows('I', table, {}, {'C', 'D'})], ['C', 'D'])

    def test_same_name_is_a_guess_kept_apart(self):
        self.assertEqual(self.by['Pouch_A']['ownership'], {'keyed': False, 'counted': False, 'rows': [], 'sameNameGuess': 'Item_A'})
        self.assertIsNone(self.by['Pouch_Loop']['ownership']['sameNameGuess'])

    def test_missing_is_null_and_false_stays_false(self):
        self.assertIsNone(self.by['Item_A']['pickup']['autosave'])
        self.assertIs(self.by['Bundle_A']['pickup']['autosave'], False)
        self.assertIsNone(self.by['Item_A']['specialDeal'])

    def test_a_bag_can_raise_two_items(self):
        self.assertEqual(self.by['Bag']['capacity']['raises'], ['Item_A', 'Obj_A'])

    def test_grants_keep_sign_and_unknown_item(self):
        self.assertEqual([(g['chart'], g['item'], g['argument'], g['count']) for g in chart_grants(ROWS)], [('A', None, 'Which', 1), ('B', 'Item_A', None, -1)])
        c = self.data['counts']
        self.assertEqual((c['chartGives'], c['chartTakes'], c['chartItemFromCaller']), (1, 1, 1))

    def test_heal_is_an_effect_not_a_grant(self):
        self.assertEqual(self.data['chartEffects'][0]['charts'], [{'chart': 'Bed', 'steps': 1}])


class Checks(unittest.TestCase):
    def test_age_change_reads_only_its_own_chart_and_drops_repeats(self):
        copy = {'call': 'EventTriggerCopyGameDataString64', 'flow': AGE_CHART, 'params': {'SrcGameDataName': 'Other', 'DstGameDataName': 'Now'}}
        off = {'call': 'EventTriggerSetGameDataBool', 'flow': AGE_CHART, 'params': {'GameDataName': 'Mask', 'Value': False}}
        need = {'call': 'EventQueryIsExistInPouch', 'flow': AGE_CHART, 'params': {'Actor': 'Shield', 'Num': 1}}
        got = age_change([copy, copy, off, need, {**copy, 'flow': 'Else', 'params': {}}])
        self.assertEqual((got['copies'], got['sets'], got['needsHeld']), ([{'from': 'Other', 'to': 'Now'}], [{'key': 'Mask', 'value': 'false'}], ['Shield']))

    def test_owned_is_not_held(self):
        o, k = murmur3('IsGet.X'), murmur3('PouchData.X.StockNum')
        got = held([{'true32': [o], 'num': {str(k): 2}}, {'true32': [o], 'num': {}}, {'true32': [], 'num': {}}], {'X'}, {'X'})
        self.assertEqual((got['ownedAndHeld'], got['heldNotOwned'], got['ownedNoneHeld']), (1, 0, [{'item': 'X', 'saves': 1}]))

    def test_comparison_reports_names_keys_and_amounts(self):
        items = build(POUCH, ACTORS, [], KEYS)['items']
        got = compare(items, [('s', [('five', 'Bundle_A', 5), ('one', 'Bundle_A', 1), ('?', 'Nope', 3), ('', 'Item_A', None)])])[0]
        self.assertEqual(got['notInTable'], ['Nope'])
        self.assertEqual([d['item'] for d in got['noKeyOfItsOwn']], ['Bundle_A'])
        self.assertEqual((got['amounts'], [d['label'] for d in got['amountDiffers']]), (3, ['one']))


if __name__ == '__main__':
    unittest.main()
