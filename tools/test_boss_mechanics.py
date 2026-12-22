"""The boss table's rules on small invented inputs; no game data needed."""
import sys, unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_boss_mechanics as b
from test_enemy_behaviour import NAME, actor, node, value, wire


def graphs(**named): return {k: ('own', {'nodes': v, 'blackboard': []}) for k, v in named.items()}


class Windows(unittest.TestCase):
    def boss(self, sets):
        path = 'G/X.game__enemy__DungeonBossCommonParam.bgyml'
        return actor({path: {'ChanceTimeParameters': sets, 'EventStartParameters': {'Die': {'EventName': 'E'}}}}, {'Common': '?' + path})

    def test_numbers_keys_and_the_graph_that_counts(self):
        run = [node('QueryBossCommonGetChanceTimeParam', [value('Key', 'Default', blackboard='ChanceTimeParamKey')]),
               node('ExecuteGenericCounter', [], [value('BaseFrameTime', 30.0, blackboard='ChanceTimeBeforeFirstDamage')])]
        call = [node('stun.module', [], [value('ChanceTimeParamKey', 'Ice')])]
        a = self.boss({'Ice': {'ChanceTimeBeforeFirstDamage': 300.0, 'AdditionalChanceTimeUnuseDamage': 12}, 'Default': {'ChanceTimeBeforeFirstDamage': 90.0}})
        w, events = b.windows(a, graphs(stun=run, hit=call), NAME)
        rows = {x['key']: x for x in w['windows']}
        self.assertEqual((rows['Ice']['beforeFirstHit'], rows['Ice']['extraIfDamageBelow'], rows['Ice']['calledIn']), (300, 12, ['hit']))
        self.assertEqual(rows['Default']['calledIn'], [])
        self.assertIsNone(rows['Default']['afterFirstHit'], 'left out of the file is unknown, not zero')
        self.assertEqual((w['countedIn'], list(events)), ({'stun': ['beforeFirstHit']}, ['Die']))

    def test_no_parameter_file_is_none(self):
        self.assertEqual(b.windows(actor({}), {}, NAME), (None, {}))


class Evidence(unittest.TestCase):
    def test_wrong_class_stops_the_build(self):
        g = {'A': graphs(g=[node('Other')])}
        with self.assertRaises(SystemExit): b.prove(b.node('g', 0, 'Wanted'), 'A', {'A': None}, g, {})
        self.assertEqual(b.prove(b.node('g', 0, 'Other'), 'A', {'A': None}, g, {})['class'], 'Other')

    def test_life_comparison_is_read_not_typed(self):
        g = {'A': graphs(g=[node('QueryActorLife'), node('SelectorMathLessOrEqualF32', [wire('F32', 0, 'RemainingPercent'), value('F32Base', 0.5)])])}
        r = b.prove(b.life('g', 1), 'A', {'A': actor({})}, g, {})
        self.assertEqual((r['reads'], r['is'], r['than']), ('RemainingPercent', '<=', 0.5))
        with self.assertRaises(SystemExit): b.prove(b.life('g', 0), 'A', {'A': actor({})}, g, {})

    def test_start_value_and_missing_field(self):
        a = actor({'P/P.game__enemy__XParam.bgyml': {'A': 1}, 'B/T2.x.bgyml': {'BlackboardParamS32Array': [{'BBKey': 'Arms', 'InitVal': 3}]}, 'B/B2.x.bgyml': {'BlackboardParamTables': ['Work/B/T2.x.gyml']}}, {'X': '?P/P.game__enemy__XParam.bgyml'})
        a.components['BlackboardRef'] = '?B/B2.x.bgyml'
        self.assertEqual(b.prove(b.start('Arms'), 'E', {'E': a}, {}, {})['value'], 3)
        r = b.prove(b.param('XParam', 'Gone'), 'E', {'E': a}, {}, {})
        self.assertEqual((r['value'], 'unknownReason' in r), (None, True))


class EventGraph(unittest.TestCase):
    def test_follows_calls_but_not_the_shared_rematch_helpers(self):
        nodes = ['event:Win', 'entry:Chart/Win', 'flag:Done', 'entry:SubEvent_AllBossBattle/Exit', 'flag:Rush']
        e = b.Events({'nodes': nodes, 'kinds': ['calls', 'sets'], 'edges': [[0, 0, 1, 0, None], [1, 1, 2, 0, None, {'value': True}], [1, 0, 3, 0, None], [3, 1, 4, 0, None]]})
        self.assertEqual(e.sets('Win'), ['flag:Done = true'])


class FightList(unittest.TestCase):
    def test_ids_and_main_actors_are_unique_and_two_part_fights_stay_one(self):
        ids = [f['id'] for f in b.FIGHTS]
        main = [a for f in b.FIGHTS for a in f['main']]
        self.assertEqual((len(ids), len(main)), (len(set(ids)), len(set(main))))
        by = {f['id']: f for f in b.FIGHTS}
        self.assertEqual((len(by['twinrova']['main']), len(by['ganon']['main'])), (3, 2))

    def test_a_fight_without_phases_says_why(self):
        for f in b.FIGHTS: self.assertTrue(f['phases'] or f['gaps'], f['id'])


if __name__ == '__main__': unittest.main()
