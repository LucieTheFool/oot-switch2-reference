"""Synthetic tests for build_medal_evidence.py: no game data."""
import unittest
from build_medal_evidence import additions, condition, medals, statues, tagged
from romfs_extract import murmur3

NONE = 0xFFFF


def plate(flag, gyaml): return {'Gyaml': gyaml, 'Presence': {'FlagName': flag}}


class MedalEvidence(unittest.TestCase):
    def test_tags_are_read_across_byte_borders(self):
        # 3 actors x 5 tags = 15 bits; actor A has tag 1, actor C has tags 1 and 4
        bits = 1 << 1 | 1 << (10 + 1) | 1 << (10 + 4)
        table = {'TagList': list('vwxyz'), 'PathList': ['p/', 'A', '.s', 'p/', 'B', '.s', 'p/', 'C', '.s'], 'BitTable': bits.to_bytes(2, 'little')}
        self.assertEqual(tagged(table, 'w'), ['A', 'C'])
        self.assertEqual(tagged(table, 'z'), ['C'])
        self.assertEqual(tagged(table, 'missing'), [])

    def test_additions_keep_type_and_answer(self):
        flow = {'entries': {'Drink': 0}, 'events': [
            {'name': 'E0', 'type': 'switch', 'call': 'EventQueryGetBottleContent', 'params': {}, 'cases': [[3, 1], [4, 2]]},
            {'name': 'E1', 'type': 'action', 'call': 'EventTriggerZeldaNotesAddIntegratedValueItem', 'params': {'Type': 11}, 'next': NONE},
            {'name': 'E2', 'type': 'action', 'call': 'EventTriggerOther', 'params': {}, 'next': NONE}]}
        (row,) = additions([('Chart', flow)])
        self.assertEqual((row['type'], row['from'], row['when'], row['medal']), (11, ['Drink'], [{'asks': 'EventQueryGetBottleContent', 'answers': [3]}], 'Lover of Luxury'))

    def test_only_greater_than_zero_is_a_count(self):
        self.assertEqual(condition([[19, 7], [16, 0]])['kind'], 'count')
        self.assertEqual(condition([[19, 7], [16, 5]]), {'kind': 'other', 'keys': [7]})
        self.assertEqual(condition([[0, 1], [10, 2], [3]]), {'kind': 'other', 'keys': [1, 2]})

    def test_statues(self):
        key = murmur3('DefeatedEnemyNum.Enemy_A')
        actors = [plate('HaveDefeatedEnemy_Enemy_A', 'Enemy_A_Dictionary'), plate('HaveDefeatedEnemy_Enemy_A', 'Enemy_A_Part_Dictionary'),
                  plate('UndefeatedEnemyAfterGameClear_Enemy_A', 'Enemy_A_Dictionary_Undefeated'), plate('DreamWorldPlate_Enemy_A', 'Some_Plate_01'),
                  plate('HaveDefeatedEnemy_Enemy_B', 'Enemy_B_Dictionary')]
        rules = {murmur3('HaveDefeatedEnemy_Enemy_A'): [[19, key], [16, 0]], murmur3('HaveDefeatedEnemy_Enemy_B'): [[19, 1], [16, 0]]}
        a, b = statues(actors, rules, [{'statue': 'Row A', 'keyName': 'DefeatedEnemyNum.Enemy_A'}, {'statue': 'Row C', 'keyName': None}], {'Enemy_A': 'Battle'})
        self.assertEqual((a['key'], a['models'], a['plate'], a['previewAfterGameClear'], a['battle'], a['achievementsRows']), (f'0x{key:08X}', ['Enemy_A', 'Enemy_A_Part'], True, True, 'Battle', ['Row A']))
        self.assertEqual((b['opensWhen'], b['key'], b['plate'], b['battle']), (None, None, False, None))   # the stored rule names another counter

    def test_threshold_is_never_an_unlock(self):
        rows = [{'medal': 'M', 'key': None, 'tiers': [{'name': 'master', 'threshold': 'complete'}, {'name': 'gold', 'threshold': 50}]}, {'medal': 'N', 'key': '0x10', 'tiers': []}]
        tags = {t: [] for t in ('IgnoreDefeatTotalInZeldaNotes', 'IgnoreNPCTalkCountInZeldaNotes', 'NeedOtherNPCTalkFlagForZeldaNotes', 'OnlyUseNPCTalkFlagForZeldaNotes')}
        m, n = medals(rows, {16: {'type': 'Int64', 'reset': 8, 'saved': True}}, [], tags, [], {'N': 'stat'})
        self.assertEqual(m['thresholds'], [{'tier': 'master', 'value': None}, {'tier': 'gold', 'value': 50}])
        self.assertIsNone(m['unlockFlag']); self.assertIsNone(m['key']); self.assertTrue(m['unknown'])
        self.assertEqual((n['keyFrom'], n['type'], n['statistic']), ('achievements', 'Int64', 'stat'))


if __name__ == '__main__':
    unittest.main()
