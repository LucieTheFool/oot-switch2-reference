"""Tests for build_minigame_rules.py with small made-up inputs; no game data."""
import types, unittest
from unittest import mock
import tools.build_event_graph  # noqa: F401  (puts tools/ on the path)
import build_minigame_rules as mr
import build_world_state as ws


def ask(call, cases, **params): return {'type': 'switch', 'actor': 'A', 'call': call, 'params': params, 'cases': cases}
def do(call, to=0xffff, **params): return {'type': 'action', 'actor': 'A', 'call': call, 'params': params, 'next': to}
def sub(entry, to=0xffff, flow='', **params): return {'type': 'subflow', 'flow': flow, 'entry': entry, 'params': params, 'next': to}


def story(events, **entries):
    s = object.__new__(ws.Story)
    s.flows = {'C': {'name': 'C', 'entries': entries, 'events': events, 'actors': []}}
    s.graph, s.graphs = types.SimpleNamespace(flag=lambda n: 'flag:' + n), {}
    return s


class Steps(unittest.TestCase):
    def test_rupees_by_colour(self):
        self.assertEqual([mr.rupees(a) for a in ('Obj_Rupee_Red', 'TBox_Rupee_Blue', 'Obj_Heart_Piece', None)], [20, 5, None, None])

    def test_payment_and_gift_are_told_apart(self):
        self.assertEqual(mr.pays(sub('Pay', PaidRupee=-10)), -10)
        self.assertEqual(mr.pays(do('EventTriggerIncreaseRupee', Value=5)), 5)
        self.assertIsNone(mr.pays(do('EventTriggerIncreaseRupee', Value={'argument': 'GetRupee'})))
        self.assertTrue(mr.is_gift(sub('GetInEvent', ActorName='Obj_Heart_Piece')))
        self.assertFalse(mr.is_gift(sub('GetInEvent', ActorName='Npc_X')))
        self.assertFalse(mr.is_gift(sub('LookAt', ActorName='Obj_Heart_Piece')))


class Chart(unittest.TestCase):
    def test_prices_prizes_and_timer(self):
        s = story([ask('EventQueryIsGameDataBool', [[0, 1], [1, 2]], GameDataName='Done'),
                   sub('GetInEvent', 3, 'Common', ActorName='Obj_Rupee_Red'), sub('GetInEvent', 3, 'Common', ActorName='Obj_Heart_Piece'),
                   do('EventTriggerMiniGameTimerSetting', 4, TimerLimit=2400, IsCountDown=True), sub('Pay', PaidRupee=-10, flow='Common')], Start=0, Again=0)
        r = mr.chart_rules(s, 'C')
        self.assertEqual({p['item']: (p['rupees'], p['when']) for p in r['prizes']}, {'Obj_Rupee_Red': (20, 'flag:Done'), 'Obj_Heart_Piece': (None, {'not': 'flag:Done'})})
        self.assertEqual([(t['seconds'], t['countsDown']) for t in r['timers']], [(40.0, True)])
        self.assertEqual([(p['rupees'], p['entries']) for p in r['prices']], [(10, ['Again', 'Start'])])

    def test_the_score_that_leads_to_a_prize(self):
        s = story([ask('EventQueryIsGameDataInt', [[0, 3], [1, 1], [2, 1]], GameDataName='MiniGame_Score', Value=750), sub('Give'), sub('GetInEvent', flow='Common', ActorName='Obj_Heart_Piece'), do('EventTalk')], End=0, Give=2)
        steps = mr.chart_rules(s, 'C')['prizeSteps']
        self.assertEqual([(p['gives'], p['when']) for p in steps], [('Give', {'node': 'flag:MiniGame_Score', 'op': '>=', 'value': 750})])

    def test_a_chart_without_numbers_gives_empty_lists(self):
        r = mr.chart_rules(story([do('EventTalk')], Start=0), 'C')
        self.assertEqual((r['prices'], r['prizes'], r['timers'], r['draws']), ([], [], [], []))


class Keys(unittest.TestCase):
    def test_default_zero_is_kept_and_unknown_names_are_left_out(self):
        rows = {'Int': [{'Hash': 1, 'DefaultValue': 0, 'ResetTypeValue': 8, 'SaveFileIndex': 0}], 'Bool': [{'Hash': 2, 'DefaultValue': False, 'ResetTypeValue': 9, 'SaveFileIndex': -1}]}
        # Other tests replace the hash module, so this one brings its own numbers.
        with mock.patch.object(mr.eg, 'murmur3', {'Best': 1, 'Temp': 2, 'Nope': 3}.get):
            out = mr.saved_keys(None, {'Best', 'Temp', 'Nope'}, rows)
        self.assertEqual([(k['key'], k['default'], k['inSaveFile']) for k in out], [('Best', 0, True), ('Temp', False, False)])


if __name__ == '__main__': unittest.main()
