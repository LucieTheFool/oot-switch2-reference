"""Synthetic tests for build_amiibo_rules.py: no game data, no figure data."""
import unittest
from build_amiibo_rules import build, charts, check_rewards, decide, key_rows, log_slot, rewards, same_figure, used_today
from romfs_extract import murmur3

ONES = 2**64 - 1


def entry(h, date=(2026, 1, 1, 0, 0), number=1, character=1, family=1):
    return {'hash': h, 'date': date, 'number': number, 'character': character, 'family': family}


class Decision(unittest.TestCase):
    def test_no_row_is_unsupported_whatever_the_date(self):
        self.assertEqual({decide([], u, c) for u in (True, False) for c in (True, False)}, {'unsupported'})

    def test_limited_figure(self):
        self.assertEqual([decide([True], False), decide([True], True), decide([True], False, clock_ok=False)], ['accepted', 'refused', 'refused'])

    def test_one_unlimited_match_is_enough(self):
        self.assertEqual({decide(m, True, False) for m in ([False], [True, False], [False, True])}, {'accepted'})


class Dates(unittest.TestCase):
    def test_date_not_duration(self):
        log = [entry(5, (2026, 12, 31, 23, 59))]
        self.assertTrue(used_today(log, entry(5), (2026, 12, 31)))
        self.assertFalse(used_today(log, entry(5), (2027, 1, 1)))

    def test_same_day_of_another_month_or_year(self):
        log = [entry(5, (2026, 3, 9, 12, 0))]
        self.assertFalse(used_today(log, entry(5), (2026, 4, 9)))
        self.assertFalse(used_today(log, entry(5), (2027, 3, 9)))

    def test_other_figure_of_the_same_product(self):
        self.assertFalse(used_today([entry(5)], entry(6), (2026, 1, 1)))


class Log(unittest.TestCase):
    def test_all_ones_hash_compares_the_ids(self):
        self.assertTrue(same_figure(entry(ONES), entry(ONES)))
        self.assertFalse(same_figure(entry(ONES), entry(ONES, number=2)))
        self.assertTrue(same_figure(entry(7), entry(7, number=2)))

    def test_slot_order_known_then_empty_then_oldest(self):
        old, new = entry(1, (2025, 12, 31, 23, 59)), entry(2, (2026, 1, 1, 0, 0))
        self.assertEqual(log_slot([new, old], entry(1)), 1)
        self.assertEqual(log_slot([new, entry(0), old], entry(9)), 1)
        self.assertEqual(log_slot([new, old], entry(9)), 1)


class Build(unittest.TestCase):
    KEYS = {'EnumArray': [{'Hash': murmur3('AmiiboData.TouchLog.NumberingID'), 'ResetTypeValue': 8, 'SaveFileIndex': 0, 'TotalSize': 4, 'Values': [murmur3('Unknown'), murmur3('NumberingID_12'), 7]}]}
    ITEMS = {'amiibo': {'dropTable': {'genericPickups': ['Obj_X (weight x2)'], 'rows': [
        {'numbering': 'NumberingID_12', 'drops': ['Obj_M'], 'dailyLimit': False}, {'series': 'S', 'drops': 'generic pickups', 'rolls': '3-5'}]}}}

    def test_unnamed_value_stays_a_hash_and_missing_key_is_null(self):
        log, single = key_rows(self.KEYS)
        self.assertEqual(next(f for f in log if f['key'].endswith('NumberingID'))['values'], ['Unknown', 'NumberingID_12', '0x00000007'])
        self.assertIsNone(single[0]['type'])

    def test_unknown_daily_limit_is_not_filled_in(self):
        self.assertEqual([r['dailyLimit'] for r in rewards(self.ITEMS)['rows']], [False, None])

    def test_grant_from_caller_is_ignored(self):
        call = 'EventTriggerAddOrRemovePouchContent'
        rows = [{'call': call, 'flow': 'F', 'from': ['E'], 'params': {'Actor': a, 'Num': 1}} for a in ('Pouch_Amiibo', {'argument': 'X'}, 'Item_Y')]
        self.assertEqual([g['item'] for g in charts(rows)['grants']], ['Pouch_Amiibo'])

    @staticmethod
    def setting(numbers=(3, 5), weight=2.0):
        drops = lambda name, lo, hi, **x: {'DropActorInfo': [{'ActorNameShort': name, 'Probability': 1, **x}], 'MinNumberOfDropChance': lo, 'MaxNumberOfDropChance': hi}
        return {'AmiiboDropActorSettingSet': [{'NumberingID': murmur3('NumberingID_12'), 'EnableDailyLimit': False, 'DropActorInfoList': drops('Obj_M', 1, 1)},
                                              {'SeriesIDType': murmur3('S'), 'DropActorInfoList': drops('Obj_X', *numbers, BoostProbabilityRatio=weight)}]}

    def test_reward_file_must_agree(self):
        rows = check_rewards(rewards(self.ITEMS), self.setting())['rows']
        self.assertEqual([(r['dailyLimit'], r['dailyLimitStated'], r['rolls']) for r in rows], [(False, True, '1-1'), (True, False, '3-5')])
        for bad in (self.setting(numbers=(2, 5)), self.setting(weight=3.0), {'AmiiboDropActorSettingSet': []}):
            with self.assertRaises(SystemExit): check_rewards(rewards(self.ITEMS), bad)

    def test_build(self):
        d = build(self.KEYS, [], self.ITEMS, self.setting())
        self.assertEqual((d['counts']['rewardRows'], d['counts']['maskRewards'], d['confidence']), (2, 1, 'likely'))


if __name__ == '__main__':
    unittest.main()
