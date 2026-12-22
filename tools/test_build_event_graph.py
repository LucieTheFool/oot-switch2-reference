"""Tests for build_event_graph.py on made-up charts, modules and expressions. No game data."""
import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_event_graph as B

FLAGS = {'A': 'Bool', 'B': 'Bool', 'Count': 'Int', 'Both': 'BoolExp', 'HavePlayedEvent.Demo': 'Bool', 'Step_Quest': 'Enum'}
B.murmur3 = {n: i + 1 for i, n in enumerate(FLAGS)}.get  # the tests need no mmh3


def keys():
    data = {}
    for n, t in FLAGS.items(): data.setdefault(t, []).append({'Hash': B.murmur3(n), 'Values': []})
    return B.Keys(data)


def graph(modules=None): return B.Graph(keys(), {'Demo': {}, 'Other': {}}, {'Quest': {'steps': ['Ready', 'Step01']}}, modules)


def edges(g):
    out = []
    for e in g.edges:
        s, k, t, v, more = json.loads(e)
        if 'when' in more: more['when'] = json.loads(list(g.conditions)[more['when']])
        out.append((s, k, t, more))
    return out


class Conditions(unittest.TestCase):
    def test_nested_negation(self):
        c = B.negate(B.every(['flag:A', B.negate(B.either(['flag:B', B.negate('flag:C')]))]))
        self.assertEqual(c, {'not': {'all': ['flag:A', {'not': {'any': ['flag:B', {'not': 'flag:C'}]}}]}})
        for a in (0, 1):
            for b in (0, 1):
                for d in (0, 1):
                    know = {'flag:A': bool(a), 'flag:B': bool(b), 'flag:C': bool(d)}.get
                    self.assertEqual(B.evaluate(c, know), not (a and not (b or not d)))

    def test_double_negation_is_the_condition_itself(self):
        self.assertEqual(B.negate(B.negate('flag:A')), 'flag:A')

    def test_unknown_stays_unknown(self):
        u = {'unknown': 'why'}
        know = {'flag:A': True, 'flag:B': False}.get
        self.assertIsNone(B.evaluate(u, know))
        self.assertIsNone(B.evaluate(B.negate(u), know))
        self.assertIsNone(B.evaluate(B.every(['flag:A', u]), know))
        self.assertIs(B.evaluate(B.every(['flag:B', u]), know), False)  # false whatever the unknown clause says
        self.assertIs(B.evaluate(B.either(['flag:A', u]), know), True)
        self.assertIsNone(B.evaluate('flag:never heard of', know))

    def test_nothing_needed(self):
        self.assertTrue(B.evaluate(B.every([]), {}.get))

    def test_filled_in_from_the_caller(self):
        self.assertEqual(B.replaced({'not': {'any': [{'input': 'X'}, 'flag:B']}}, lambda n: B.negate('flag:A')), {'not': {'any': [{'not': 'flag:A'}, 'flag:B']}})


class Guards(unittest.TestCase):
    def ways(self, table): return lambda i: table.get(i, [])

    def test_only_what_every_way_needs(self):
        t = {0: [(1, ('q', 1)), (2, ('q', 0))], 1: [(3, None)], 2: [(3, None)], 3: [(4, ('r', 1))]}
        known = B.guards(self.ways(t), 0)
        self.assertEqual(known[1], {'q': {1}})
        self.assertEqual(known[3], {'q': {0, 1}})
        self.assertEqual(known[4], {'q': {0, 1}, 'r': {1}})

    def test_loop(self):
        t = {0: [(1, None)], 1: [(0, ('q', 0)), (2, ('q', 1))], 2: []}
        self.assertEqual(B.guards(self.ways(t), 0)[2], {'q': {1}})
        self.assertEqual(B.guards(self.ways(t), 0)[1], {})  # the first pass has no answer yet

    def test_a_deciding_branch_that_no_single_answer_settles(self):
        t = {0: [(1, ('p', 1)), (2, ('p', 0))], 1: [(9, None)], 2: [(9, ('r', 1)), (3, ('r', 0))]}
        known = B.guards(self.ways(t), 0)
        self.assertEqual(B.open_branches(self.ways(t), known, 9), {'r'})
        self.assertEqual(B.open_branches(self.ways(t), known, 3), set())

    def test_call_loops_are_counted(self):
        self.assertEqual(B.loops([('a', 'b'), ('b', 'a'), ('b', 'c'), ('d', 'd')]), 3)


class Expressions(unittest.TestCase):
    def read(self, terms): return B.expression(terms, lambda h: f'flag:{h}', lambda h: f'step{h}')

    def test_postfix_order(self):
        self.assertEqual(self.read([[0, 1], [0, 2], [5], [3]]), {'all': ['flag:1', {'not': 'flag:2'}]})
        self.assertEqual(self.read([[12, 7], [2, 3], [5]]), {'not': {'node': 'flag:7', 'op': '>=', 'value': 'step3'}})
        self.assertEqual(self.read([[8, 7, 4]]), {'node': 'flag:7', 'op': '==', 'value': True, 'index': 4})

    def test_not_understood(self):
        for terms in ([[99, 1]], [[3]], [[0, 1], [0, 2]], [], [[15, 1]], [[15, 1], [2, 3]]):
            self.assertIn('unknown', self.read(terms))


def action(call, to=B.evfl.NONE, **params): return {'type': 'action', 'actor': 'X', 'call': call, 'params': params, 'next': to}
def switch(call, cases, **params): return {'type': 'switch', 'actor': 'EventSystemActor', 'call': call, 'params': params, 'cases': cases}
def call(flow, entry, to=B.evfl.NONE, **params): return {'type': 'subflow', 'flow': flow, 'entry': entry, 'params': params, 'next': to}


class Charts(unittest.TestCase):
    def run_flows(self, **flows):
        g = graph()
        B.charts(g, {n: {'name': n, 'entries': e, 'events': v} for n, (e, v) in flows.items()})
        return edges(g)

    def test_set_behind_a_check(self):
        got = self.run_flows(F=({'Go': 0}, [switch('EventQueryIsGameDataBool', [[1, 1]], GameDataName='A', Index=-1), action('EventTriggerSetGameDataBool', GameDataName='B', Index=-1, Value=True)]))
        self.assertIn(('entry:F/Go', 'checks', 'flag:A', {}), got)
        # The chart lists one answer only: with the other one it goes nowhere.
        self.assertIn(('entry:F/Go', 'sets', 'flag:B', {'value': True, 'when': {'not': 'flag:A'}}), got)

    def test_both_answers_listed(self):
        got = self.run_flows(F=({'Go': 0}, [switch('EventQueryIsGameDataBool', [[1, 1], [0, B.evfl.NONE]], GameDataName='A'), action('EventTriggerSetGameDataBool', GameDataName='B', Value=True)]))
        self.assertIn(('entry:F/Go', 'sets', 'flag:B', {'value': True, 'when': {'not': 'flag:A'}}), got)

    def test_seen_is_not_playing(self):
        got = self.run_flows(F=({'Go': 0}, [switch('EventQueryHavePlayedEvent', [[1, 1], [0, 2]], EventName='Demo'), action('EventTransition', EventName='Demo'), action('EventTriggerSetGameDataBool', GameDataName='HavePlayedEvent.Demo', Value=False)]))
        self.assertIn(('entry:F/Go', 'checks', 'seen:Demo', {}), got)
        self.assertIn(('entry:F/Go', 'plays', 'event:Demo', {'when': {'not': 'seen:Demo'}}), got)
        self.assertIn(('entry:F/Go', 'sets', 'seen:Demo', {'value': False, 'when': 'seen:Demo'}), got)

    def test_name_from_the_caller(self):
        inner = ({'In': 0}, [action('EventTriggerSetGameDataBool', GameDataName={'argument': 'Which'}, Value=True)])
        got = self.run_flows(F=({'Go': 0}, [call('M', 'In', Which={'argument': 'Pass'})]), G=({'Go': 0}, [call('F', 'Go', Pass='A')]), M=inner)
        self.assertIn(('entry:M/In', 'sets', 'flag:A', {'argument': 'Which', 'value': True}), got)
        alone = self.run_flows(M=inner)
        self.assertEqual(alone[0][:3], ('entry:M/In', 'sets', None))
        self.assertEqual(alone[0][3]['unresolved'], 'no caller gives a fixed name')

    def test_number_answers(self):
        got = self.run_flows(F=({'Go': 0}, [switch('EventQueryIsGameDataInt', [[0, B.evfl.NONE], [1, 1], [2, 1]], GameDataName='Count', Index=-1, Value=3), action('EventTriggerSetGameDataBool', GameDataName='B', Value=True)]))
        self.assertIn(('entry:F/Go', 'sets', 'flag:B', {'value': True, 'when': {'node': 'flag:Count', 'op': '>=', 'value': 3}}), got)

    def test_unknown_question_is_kept(self):
        got = self.run_flows(F=({'Go': 0}, [switch('EventQueryMystery', [[2, 1], [3, B.evfl.NONE]]), action('EventExecuteProgressChallengeStep', ChallengeName='Quest', StepName='Step01')]))
        self.assertEqual(got, [('entry:F/Go', 'sets', 'quest:Quest/Step01', {'how': 'forward', 'when': {'query': 'EventQueryMystery', 'is': [2]}})])

    def test_charts_that_call_each_other(self):
        got = self.run_flows(F=({'Go': 0}, [call('G', 'Go')]), G=({'Go': 0}, [call('F', 'Go')]))
        self.assertEqual({e[:3] for e in got}, {('entry:F/Go', 'calls', 'entry:G/Go'), ('entry:G/Go', 'calls', 'entry:F/Go')})


def node(name, inputs=(), params=(), kind='class', module=False, outputs=()):
    def one(k, v):
        p = {'name': k, 'type': 'string' if isinstance(v, str) else 'int' if type(v) is int else 'bool', 'value': v}
        if isinstance(v, list): p.update(value=False, **{'from': [{'node': a, 'output': b} for a, b in v]})
        return p
    return {'type': kind, 'name': name, 'module': module, 'inputs': [one(*i) for i in dict(inputs).items()], 'params': [one(*i) for i in dict(params).items()], 'links': [], 'outputs': [], 'queries': []}


def module(*nodes): return {'nodes': list(nodes), 'commands': []}


GET = lambda n: node('HoldGameDataGetBoolSimple', {'GameDataNameBool': n})
SET = lambda n, *source: node('TriggerGameDataSetBoolTrue', {'IsDrive': list(source), 'GameDataNameBool': n})


class Logic(unittest.TestCase):
    def test_nested_condition(self):
        g = graph()
        B.logic(g, 'M', module(GET('A'), GET('HavePlayedEvent.Demo'), node('OperateOR', {'BoolMulti': [(0, 'Bool'), (1, 'Bool')]}), node('OperateInvertBool', {'Bool': [(2, 'True')]}), SET('B', (3, 'Bool'))), {})
        self.assertIn(('logic:M', 'sets', 'flag:B', {'value': True, 'when': {'not': {'any': ['flag:A', 'seen:Demo']}}}), edges(g))

    def test_loop_in_the_data(self):
        g = graph()
        B.logic(g, 'M', module(node('OperateAND', {'BoolMulti': [(0, 'True'), (1, 'Bool')]}), GET('A'), SET('B', (0, 'True'))), {})
        self.assertIn({'all': [{'unknown': 'depends on itself'}, 'flag:A']}, [e[3].get('when') for e in edges(g)])

    def test_event_named_by_the_placed_actor(self):
        g = graph()
        m = module(GET('A'), node('ActorLogicEventRequestActor', {'EventRequestTrigger': [(0, 'Bool')]}, {'InstanceName': 'E1'}), SET('B', (1, 'EventFinish')))
        B.logic(g, 'M', m, {'E1': {'actors': {'EventRequestActor'}, 'events': {'Demo'}}})
        self.assertIn(('logic:M', 'plays', 'event:Demo', {'when': 'flag:A'}), edges(g))
        self.assertIn({'state': 'EventFinish', 'of': 'ActorLogicEventRequestActor', 'instance': 'E1', 'events': ['event:Demo']}, [e[3].get('when') for e in edges(g)])
        g = graph()
        B.logic(g, 'M', m, {})
        self.assertIn('no placed actor found for this name', [e[3].get('unresolved') for e in edges(g)])

    def test_answer_of_a_small_module(self):
        inv = module(node('', params={'Name': 'In'}, kind='module-input-bool'), node('OperateInvertBool', {'Bool': [(0, 'In')]}), node('', {'Out': [(1, 'Bool')]}, {'Name': 'Out'}, 'module-output-bool'))
        g = graph({'Inv.module': inv})
        B.logic(g, 'M', module(GET('A'), node('Inv.module', {'In': [(0, 'Bool')]}, module=True), SET('B', (1, 'Out'))), {})
        self.assertIn(('logic:M', 'sets', 'flag:B', {'value': True, 'when': {'not': 'flag:A'}}), edges(g))
        g = graph()  # without the module's file its answer stays a named state
        B.logic(g, 'M', module(GET('A'), node('Inv.module', {'In': [(0, 'Bool')]}, module=True), SET('B', (1, 'Out'))), {})
        self.assertIn({'state': 'Out', 'of': 'logic:Inv.module'}, [e[3].get('when') for e in edges(g)])

    def test_name_from_another_node(self):
        g = graph()
        B.logic(g, 'M', module(node('Name'), SET([(0, 'Text')], (0, 'x'))), {})
        # a name that another node supplies is reported, not guessed
        n = node('OneShotSetNonStructGameDataBool', {'GameDataFullName': ''})
        n['inputs'][0]['from'] = [{'node': 0, 'output': 'Text'}]
        g = graph()
        B.logic(g, 'M', module(node('Name'), n), {})
        self.assertEqual(edges(g), [('logic:M', 'sets', None, {'unresolved': 'the name comes from another node'})])


class Output(unittest.TestCase):
    def test_calls_to_nothing_are_left_out_and_counted(self):
        g = graph()
        g.add('entry:F/A', 'calls', 'entry:F/B', 'subflow')
        g.add('entry:F/B', 'sets', 'flag:A', 'x', B.negate('flag:B'), value=True)
        g.add('entry:F/A', 'calls', 'entry:F/Empty', 'subflow')
        g.add('entry:F/A', 'plays', 'event:Missing', 'x')
        x = {'flows': {'F': {'entries': {'A': 0, 'B': 1, 'Empty': 2}}}, 'timelines': [], 'copies': [], 'graphs': {}, 'failed': [], 'expressions': {}, 'left_out': 0}
        out = B.publish(g, x)
        self.assertEqual(out['event-graph']['counts']['callsLeftOut'], 1)
        self.assertEqual(out['event-graph']['references']['eventsPlayedButNotDefined'], ['Missing'])
        self.assertEqual(out['event-graph-conditions']['conditions'], [{'not': 'flag:B'}])
        with tempfile.TemporaryDirectory() as d:
            for name, value in out.items():
                B.write(Path(d) / f'{name}.json', value)
                self.assertEqual(json.loads((Path(d) / f'{name}.json').read_text('utf-8')), json.loads(json.dumps(value)))


if __name__ == '__main__':
    unittest.main()
