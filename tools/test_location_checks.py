"""Synthetic tests for build_location_checks.py: no game data."""
import unittest
from build_location_checks import ages, checklist_keys, classify, deltas, flag_of, grant, saved, twins
from romfs_extract import murmur3

BIG = 2**64 - 3
END = 0xFFFF


def ask(name, cases): return {'name': 'Q', 'type': 'switch', 'call': 'EventQueryIsGameDataBool', 'params': {'GameDataName': name}, 'cases': cases}
def put(name, nxt=END, value=True): return {'name': 'S', 'type': 'action', 'call': 'EventTriggerSetGameDataBool', 'params': {'GameDataName': name, 'Value': value}, 'next': nxt}
def give(name, nxt=END, **p): return {'name': name, 'type': 'subflow', 'params': p, 'next': nxt}


class Grants(unittest.TestCase):
    def test_no_side_is_first_prize_and_yes_side_is_repeat(self):
        flow = {'events': [ask('Won', [[0, 2], [1, 1]]), give('First', ReveiveItem='Heart'), give('Again', ActorName='Rupee')]}
        first, again = grant(flow, 'First'), grant(flow, 'Again')
        self.assertEqual((first['reward'], first['ifClear'], first['ifSet']), ('Heart', ['Won'], []))
        self.assertEqual((again['ifClear'], again['ifSet']), ([], ['Won']))
        self.assertEqual(classify('npc_gift', None, {}, None, first)[0], 'check')
        self.assertEqual(classify('npc_gift', None, {}, None, again)[0], 'repeatable')

    def test_flags_set_after_until_a_branch(self):
        flow = {'events': [give('G', 1, Actor='Bag'), put('Got', 2), put('Cleared', 3, False), ask('Other', [[0, 4]]), put('Later')]}
        self.assertEqual(grant(flow, 'G')['sets'], ['Got'])

    def test_unsaved_flags_do_not_count(self):
        flow = {'events': [give('G', 1, Actor='Bag'), put('Temporary')]}
        g = grant(flow, 'G', lambda n: n != 'Temporary')
        self.assertEqual(g['sets'], [])
        self.assertEqual(classify('npc_gift', None, {}, None, g)[0], 'unsettled')

    def test_loop_ends_and_missing_event_is_none(self):
        self.assertEqual(grant({'events': [give('G', 1, Actor='Bag'), put('Got', 1)]}, 'G')['sets'], ['Got'])
        self.assertIsNone(grant({'events': []}, 'G'))

    def test_already_taken_and_set_again_is_repeatable(self):
        g = {'reward': 'Rupee', 'sets': ['Done'], 'ifClear': [], 'ifSet': ['Done']}
        self.assertEqual(classify('npc_gift', None, {}, None, g)[0], 'repeatable')


class Placed(unittest.TestCase):
    def test_flag_forms_keep_full_ids(self):
        k = murmur3(f'IsTreasureBoxOpen.{BIG}')
        self.assertEqual(flag_of('chest', BIG, {k: 24}, {})['key'], f'0x{k:08X}')
        self.assertEqual(flag_of('rupee', BIG, {}, {BIG: 24}), {'key': '0xFFFFFFFFFFFFFFFD', 'form': 'id', 'reset': 24, 'survives': True})
        self.assertFalse(flag_of('rupee', BIG, {}, {BIG: 88})['survives'])
        self.assertIsNone(flag_of('rupee', BIG, {}, {}))

    def test_scrub_uses_the_flag_that_stays(self):
        self.assertEqual(flag_of('scrub', BIG, {}, {BIG: 280, BIG ^ 2: 24})['form'], 'id xor 2')
        self.assertIsNone(flag_of('scrub', BIG, {}, {BIG: 280}))

    def test_classes(self):
        self.assertEqual(classify('chest', 'Obj_TBox_A_04', {}, None, None)[0], 'trap')
        self.assertEqual(classify('shop_slot', 'S', {}, {'item': 'Shop_Mask_X', 'stock': -1}, None)[0], 'loan')
        self.assertEqual(classify('shop_slot', 'S', {}, {'item': 'Shop_X', 'stock': 1}, None)[0], 'repeatable')
        self.assertEqual(classify('shop_slot', 'S', {}, None, None)[0], 'unsettled')
        self.assertEqual(classify('scrub', 'S', {'TalkEventName': 'E_Heart_01'}, None, None)[0], 'check')
        self.assertEqual(classify('scrub', 'S', {'TalkEventName': 'E_Potion'}, None, None)[0], 'repeatable')

    def test_twins_need_two_versions_of_one_area(self):
        r = lambda i, scene, pos=(0, 0, 0), reward='A': {'id': i, 'scene': scene, 'actor': 'Box', 'reward': reward, 'pos': pos}
        self.assertEqual(twins([r('1', 'Town_Adult'), r('2', 'Town_Child')]), {'2': '1'})
        self.assertEqual(twins([r('1', 'Town_Adult'), r('2', 'Town_Adult')]), {})
        self.assertEqual(twins([r('1', 'Town_Adult'), r('2', 'Town_Child', (2, 0, 0)), r('3', 'Cave_Child'), r('4', 'Town_Child', reward='B')]), {})

    def test_ages(self):
        self.assertEqual(ages(['Town_Adult_Static', 'Town_Child_Static']), ['Adult', 'Child'])
        self.assertIsNone(ages(['Cave_Static']))


class Links(unittest.TestCase):
    def test_checklist_keys_and_saves(self):
        rows = {'entries': [{'id': 'a', 'keys': [{'hash': '0x10'}, {'hash': '0x10'}]}, {'id': 'b', 'keys': [{'hash': '0x10'}, {'name': 'none'}]}]}
        self.assertEqual(checklist_keys(rows), {16: ['a', 'b']})
        self.assertEqual(saved([{'true32': ['0x10', 5], 'b64': [str(BIG)]}]), [({16, 5}, {BIG})])

    def test_deltas_never_count_toward_completion(self):
        rec = lambda i, kind, cls, cover, reward='X': {'id': i, 'kind': kind, 'class': cls, 'covered': cover, 'reward': reward}
        got = deltas([rec('1', 'chest', 'check', 'none', 'Item_Dungeon_Map'), rec('2', 'chest', 'check', 'row'), rec('3', 'rupee', 'check', 'none'), rec('4', 'chest', 'unsettled', 'none')],
                     [{'id': '9'}], {'entries': [{'id': 'equipment.giants_knife', 'countsToward100': False}]})
        self.assertEqual({d['id']: d['records'] for d in got}, {'chests-dungeon-items': ['1'], 'loose-rupees': ['3'], 'chests-in-dispute': ['4'], 'traps': ['9'], 'giants-knife': []})
        self.assertFalse(any(d['countsTowardCompletion'] for d in got))


if __name__ == '__main__':
    unittest.main()
