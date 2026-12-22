"""The enemy behaviour tables on small invented inputs; no game data needed."""
import sys, unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_enemy_behaviour as b
from build_combat_damage import murmur3_32
from romfs import Params, UInt
from test_romfs_extract import make_byml

H = lambda w: UInt(murmur3_32(w))
WORDS = ('Run', 'Bite', 'None', 'And', 'IsTrue', 'IsFalse', 'LessThanOrEqualTo', 'LandBattle', 'UseConditions', 'DoNextAction')
NAME = b.Names({murmur3_32(w): (w, 'built') for w in WORDS})
PICK, COND = 'game__bsa__ActionVerbPickCondition', 'game__bsa__Condition'


def node(name, inputs=(), params=(), links=()): return {'name': name, 'inputs': list(inputs), 'params': list(params), 'links': list(links)}
def value(name, v, **more): return {'name': name, 'type': 'float', 'value': v, **more}
def wire(name, n, output): return {'name': name, 'type': 'float', 'value': 0.0, 'from': [{'node': n, 'output': output}]}


def actor(files, table=None, blackboard=None):
    p = Params({k: make_byml(v) for k, v in files.items()})
    game = SimpleNamespace(params=lambda a: p)
    param = {'Components': {'GameParameterTableRef': '?T/T.x.bgyml', 'BlackboardRef': '?B/B.x.bgyml'}}
    p.files.update({'Actor/Enemy_X.engine__actor__ActorParam.bgyml': make_byml(param), 'T/T.x.bgyml': make_byml({'Components': table or {}}), 'B/B.x.bgyml': make_byml({'BlackboardParamTables': ['Work/B/T.x.gyml']}), 'B/T.x.bgyml': make_byml({'BlackboardParams': blackboard or []})})
    return b.Actor(game, 'Enemy_X')


class Conditions(unittest.TestCase):
    def test_operator_and_negation_are_named(self):
        c = {'$type': COND + 'LifePercent', 'CompareOperator': H('LessThanOrEqualTo'), 'Percent': 35.0, 'Logic': H('And'), 'LogicSuffix': H('IsFalse')}
        self.assertEqual(b.condition(c, NAME), {'if': 'LifePercent', 'compareOperator': '<=', 'percent': 35, 'negated': True})

    def test_false_answers_are_kept_and_switched_off_options_dropped(self):
        c = {'$type': PICK + 'BBBool', 'BBName': 'IsAngry', 'BBCondition': False, 'IsOverrideCharactorType': False}
        self.assertEqual(b.condition(c, NAME), {'if': 'BBBool', 'bBName': 'IsAngry', 'bBCondition': False})

    def test_unknown_hash_stays_a_number(self):
        self.assertEqual(b.Names()(UInt(123456789)), '#123456789')


class Attacks(unittest.TestCase):
    def test_steps_keep_order_limits_and_conditions(self):
        near = {'$type': PICK + 'Distance', 'Distance': 3.0}
        data = {'ActionVerbContainers': [{'ActionList': [
            {'ActionVerb': H('Run'), 'AltActionVerb': H('None'), 'EndCondition': [near], 'StartCondition': [near], 'IsInvertStartCondition': True, 'ExecModeOnStartFailed': H('DoNextAction'), 'TimeoutTime': 120.0},
            {'ActionVerb': H('Bite'), 'ActionVerbVariation': 'Low', 'AltActionVerb': H('None'), 'TimeoutTime': -1.0}],
            'PickConditions': [], 'RandomWeight': 5.0, 'AddWeightOnNotPicked': 0.5, 'IsFirstPick': True, 'IsNoChain': False}]}
        row = b.attack_list(data, NAME)[0]
        self.assertEqual([s['do'] for s in row['steps']], ['Run', 'Bite:Low'])
        self.assertEqual(row['steps'][0]['timeout'], 120)
        self.assertIn('startIfNot', row['steps'][0])
        self.assertNotIn('timeout', row['steps'][1])
        self.assertEqual((row['weight'], row['weightAddedWhenNotPicked']), (5, 0.5))

    def test_missing_condition_file_is_null_not_always(self):
        a = actor({})
        rows = b.sequence(a, {'ActionSeqs': [{'AinPath': 'Work/AI/Root/X.actionseq.root.ain', 'ConditionsRef': 'Work/C/Gone.x.gyml'}]}, NAME)
        self.assertIsNone(rows[0]['when'])
        self.assertEqual((rows[0]['graph'], a.missing), ('X.actionseq.root', ['C/Gone.x.bgyml']))


class Life(unittest.TestCase):
    def graph(self, against, board=()):
        return {'blackboard': list(board), 'nodes': [node('QueryActorLife'), node('SelectorMathLessOrEqualF32', [wire('F32', 0, 'RemainingPercent'), against])]}

    def test_constant_in_graph(self):
        r = b.life_checks(actor({}), 'g', self.graph(value('F32Base', 0.5)))
        self.assertEqual([(x['node'], x['is'], x['than'], x['thanFrom']) for x in r], [(1, '<=', 0.5, 'graph')])

    def test_named_value_comes_from_the_declared_parameter_file(self):
        board = [{'name': 'Low', 'file': 'Work/Gdyml/game__enemy__XParam.gdyml'}]
        a = actor({'P/P.game__enemy__XParam.bgyml': {'Low': 0.25}}, {'XParam': '?P/P.game__enemy__XParam.bgyml'})
        r = b.life_checks(a, 'g', self.graph(value('F32Base', 0.9, blackboard='Low'), board))[0]
        self.assertEqual((r['than'], r['thanFrom']), (0.25, 'Low'))

    def test_field_left_out_of_the_file_is_unknown_not_the_graph_default(self):
        board = [{'name': 'Low', 'file': 'Work/Gdyml/game__enemy__XParam.gdyml'}]
        a = actor({'P/P.game__enemy__XParam.bgyml': {'Other': 1}}, {'XParam': '?P/P.game__enemy__XParam.bgyml'})
        r = b.life_checks(a, 'g', self.graph(value('F32Base', 0.9, blackboard='Low'), board))[0]
        self.assertIsNone(r['than'])
        self.assertIn('no such field', r['unknownReason'])

    def test_life_on_the_right_turns_the_sign(self):
        g = {'blackboard': [], 'nodes': [node('QueryActorLife'), node('QueryMathLessS32', [value('S32', 3), wire('S32Base', 0, 'Now')])]}
        self.assertEqual(b.life_checks(actor({}), 'g', g)[0]['is'], '>')


class Verbs(unittest.TestCase):
    def rows(self, number, variation, actions, count):
        call = node('ExecuteBSASetActionVerb', [value('ActionVerb', number), value('ActionVerbVariation', variation)])
        g = {'action': ('own', {'nodes': [call], 'commands': [{'name': a} for a in actions]})}
        return [(f'E{number}{i}', g, 'action') for i in range(count)]

    def test_named_by_variation_and_only_with_three_uses(self):
        got = {v['number']: v['name'] for v in b.verb_numbers(None, self.rows(4, 'Home', ['Run:Home', 'Walk:Slow'], 3) + self.rows(7, 'Up', ['Hop:Up', 'Walk:Slow'], 2))}
        self.assertEqual(got, {4: 'Run', 7: None})

    def test_two_numbers_never_share_a_name(self):
        got = {v['number']: v['name'] for v in b.verb_numbers(None, self.rows(1, 'A', ['Walk:A', 'X'], 5) + self.rows(51, 'A', ['Walk:A', 'X'], 3))}
        self.assertEqual(got, {1: 'Walk', 51: None})


class Deaths(unittest.TestCase):
    def test_only_differences_and_missing_causes_are_kept(self):
        cell = lambda **f: {'$type': 'x', 'RowKey': 'r', 'ColumnKey': 'Data', **f}
        base = b.death_table({'CellList': {'Drowned___Data': cell(IsDropItem=True), 'Frozen___Data': cell(IsDropItem=True), 'AI___Data': cell(IsIgnoreThisDeathReason=True)}}, NAME)
        other = b.death_table({'CellList': {'Drowned___Data': cell(DeathProcedure=H('Run')), 'Frozen___Data': cell(IsDropItem=True)}}, NAME)
        self.assertEqual(b.differences(other, base), {'Drowned': {'deathProcedure': 'Run', 'isDropItem': None}, 'AI': None})
        self.assertEqual(b.differences(base, base), {})


class Graphs(unittest.TestCase):
    def test_reach_follows_calls_and_lists_what_no_pack_has(self):
        lib = {'a': ('own', {'modules': [{'file': 'b.ainb'}, {'file': 'gone.ainb'}]}), 'b': ('shared', {'modules': [{'file': 'a.ainb'}]})}
        a = SimpleNamespace(name='E', game=SimpleNamespace(graph=lambda actor, n: lib.get(n)))
        found, missing = b.reach(a, ['a'])
        self.assertEqual((sorted(found), missing), (['a', 'b'], ['gone']))

    def test_topic_needs_the_class(self):
        g = {'g': ('own', {'nodes': [node('OneShotDeathRequestDeath'), node('')]})}
        self.assertEqual(b.topics(g), {'asks for its own death': ['g']})


if __name__ == '__main__': unittest.main()
