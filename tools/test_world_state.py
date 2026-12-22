"""Tests for build_world_state.py with small made-up inputs; no game data."""
import types, unittest
import tools.build_event_graph  # noqa: F401  (puts tools/ on the path)
import build_event_graph as eg
import build_world_state as ws


class Fake:
    def __init__(self, files): self.data = files
    def files(self, folder, suffix=''): return sorted(f for f in self.data if f.startswith(folder) and f.endswith(suffix))
    def byml(self, f): return self.data[f]


def ask(call, cases, actor='W', **params): return {'type': 'switch', 'actor': actor, 'call': call, 'params': params, 'cases': cases}
def do(call, to=0xffff, **params): return {'type': 'action', 'actor': 'W', 'call': call, 'params': params, 'next': to}


class Clock(unittest.TestCase):
    def test_saved_value_holds_seconds_and_moon(self):
        self.assertEqual(ws.unpack(5 << 32 | 3), (3, 5))
        self.assertEqual(ws.unpack(21600), (21600, 0))

    def test_day_starts_at_six_and_night_at_twenty(self):
        self.assertTrue(ws.is_night(6 * 3600 - 1))
        self.assertFalse(ws.is_night(6 * 3600))
        self.assertFalse(ws.is_night(20 * 3600 - 1))
        self.assertTrue(ws.is_night(20 * 3600))
        self.assertTrue(ws.is_night(86400))

    def test_gates_are_ordered_and_end_open(self):
        gates = ws.CLOCK['gates']
        self.assertEqual([g['order'] for g in gates], sorted(g['order'] for g in gates))
        self.assertIsNone(gates[-1]['when'])
        self.assertEqual(len(ws.MOON), 8)


class Charts(unittest.TestCase):
    def story(self, events):
        s = object.__new__(ws.Story)
        s.flows = {'C': {'name': 'C', 'entries': {'E': 0}, 'events': events, 'actors': []}}
        s.graph, s.graphs = types.SimpleNamespace(flag=lambda n: 'flag:' + n), {}
        s.nodes = lambda *a: []
        return s

    def test_each_time_change_keeps_its_own_answer(self):
        s = self.story([ask('EventQueryIsGameDataBool', [[0, 1], [1, 2]], GameDataName='F'), do('EventTrigger_SetTime', TimeHour=20, TimeMin=0), do('EventTrigger_SetTime', TimeHour=6, TimeMin=5)])
        rows = {r['time']: r['when'] for r in ws.time_sets(s)}
        self.assertEqual(rows, {'20:00': 'flag:F', '06:05': {'not': 'flag:F'}})

    def test_a_look_only_change_is_not_a_clock_change(self):
        s = self.story([do('EventTrigger_RequestVisualOnlyTime', Hour=19, Min=30, Sec=0, LerpTime=3.0)])
        self.assertEqual([(r['kind'], r['seconds']) for r in ws.time_sets(s)], [('looks only', 3.0)])

    def test_equal_ranges_are_counted_not_repeated(self):
        e = ask('EventQueryIsCurrentTimeInSpecifiedTimeRange', [], StartTime=18, EndTme=6)
        rows = ws.time_checks(self.story([e, e]), {})
        self.assertEqual([(r['from'], r['to'], r['count']) for r in rows], [('18:00', '06:00', 2)])


class Water(unittest.TestCase):
    def scene(self):
        big = 2 ** 63 + 5
        place = lambda i, actor, y, group=0, **more: {'Hash': i, 'Gyaml': actor, 'Translate': [0.0, y, 0.0], 'Phive': {'Placement': {'GroupGUID': group}}, **more}
        return {'Actors': [place(big, 'Obj_WaterPlane_A_01', 10.0, 7), place(2, 'Rock', 1.0, 7), place(3, 'Obj_WaterPlane_A_02', 4.0, Presence={'FlagName': 'Low', 'IsNegation': True})],
                'PlgGdTable': [{'PlgGuid': 7, 'GameDataPath': 'x.json?Level', 'GameDataType': 'Int'}],
                'PhiveHeader': {'PlacementGroups': [
                    {'GroupGUID': 7, 'TypeData': {'MoveSpeedTo0': 2.0, 'MoveSpeedTo1': 3.0, 'MoveSpeedTo2': 9.0, 'Transforms': [{'Trans': [0, 1.0, 0]}, {'Trans': [0, 5.0, 0]}]}},
                    {'GroupGUID': 8, 'TypeData': {'MoveSpeed': 1.0, 'Transforms': []}}]}}

    def test_moving_and_switched_water(self):
        moving, shown = ws.water(Fake({'Banc/A/A_Static.bcett.byml.zs': self.scene(), 'Banc/A/A_MQ_Static.bcett.byml.zs': self.scene()}))
        self.assertEqual(len(moving), 1)
        self.assertEqual((moving[0]['key'], moving[0]['heights'], moving[0]['speedTo']), ('Level', [1.0, 5.0], [2.0, 3.0]))
        self.assertEqual([o['id'] for o in moving[0]['objects']], [str(2 ** 63 + 5)])
        self.assertEqual([(r['key'], r['shownWhen'], r['heights']) for r in shown], [('Low', False, [4.0])])

    def test_a_group_without_a_key_stays_open(self):
        scene = self.scene(); scene['PlgGdTable'] = []
        self.assertIsNone(ws.water(Fake({'Banc/A/A_Static.bcett.byml.zs': scene}))[0][0]['key'])


class StartingWeather(unittest.TestCase):
    def test_parents_are_followed_and_missing_stays_unknown(self):
        weather = lambda n, *c: {'WeatherData': {'WeatherFileName': f'Work/W/{n}.x.gyml', 'WeatherWorldSetting': [{'GameDataCondition': k, 'WeatherFileName': f'Work/W/{v}.x.gyml'} for k, v in c]}}
        files = {'WorldMgr/WorldParam/Base.p.bgyml': weather('Cloudy', ('Done', 'Default')), 'WorldMgr/WorldParam/Town.p.bgyml': {'$parent': 'Work/WorldMgr/WorldParam/Base.p.gyml'}, 'WorldMgr/WorldParam/Cave.p.bgyml': {},
                 'Banc/GameBancParam/Town.g.bgyml': {'WorldMgrName': 'Work/WorldMgr/WorldParam/Town.p.gyml', 'VolumeStatsWorldName': 'Work/V/WorldParam/None.v.gyml'},
                 'Banc/GameBancParam/TownStage.g.bgyml': {'$parent': 'Work/Banc/GameBancParam/Town.g.gyml'}, 'Banc/GameBancParam/Cave.g.bgyml': {'WorldMgrName': 'Work/WorldMgr/WorldParam/Cave.p.gyml'},
                 'Banc/GameBancParam/Cave_MQ.g.bgyml': {'WorldMgrName': 'Work/WorldMgr/WorldParam/Cave.p.gyml'}}
        fake = Fake(files); fake.pack = lambda name: {}
        rows = {r['map']: r for r in ws.starting_weather(fake, types.SimpleNamespace(condition=lambda k: 'flag:' + k))}
        self.assertEqual(sorted(rows), ['Cave', 'Town', 'TownStage'])
        self.assertIsNone(rows['Cave']['weather'])
        self.assertEqual((rows['TownStage']['world'], rows['TownStage']['weather'], rows['TownStage']['replacedBy']), ('Town', 'Cloudy', [{'when': 'flag:Done', 'weather': 'Default'}]))


class Maps(unittest.TestCase):
    def test_modules_inside_modules_are_followed(self):
        node = lambda n, m: {'name': n, 'module': m}
        graphs = {'Outer.logic.module': {'nodes': [node('Inner.logic.module', True), node('X', False)]}, 'Inner.logic.module': {'nodes': [node('Outer.logic.module', True)]}}
        scene = {'AiGroups': [{'Logic': 'Work/Logic/Outer.logic.module.ain'}]}
        self.assertEqual(ws.maps_of(Fake({'Banc/A/A_Static.bcett.byml.zs': scene}), graphs), {'Outer.logic.module': ['A'], 'Inner.logic.module': ['A']})


if __name__ == '__main__': unittest.main()
