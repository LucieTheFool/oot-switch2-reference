"""Presentation index on made-up parameters; no game data needed."""
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_presentation_systems as ps
from romfs import Params, UInt
from save_diff import murmur3_32
from test_actor_registry import make_byml

H = lambda s: UInt(murmur3_32(s))


def row(call, flow='A', actor='X', **params): return {'call': call, 'flow': flow, 'actor': actor, 'params': params}


class Events(unittest.TestCase):
    def test_a_call_has_one_system(self):
        for call, system in (('EventTriggerRequestCameraShake', 'camera'), ('EventPlayAS', 'animation'), ('EventTriggerStartBgmSimple', 'audio'), ('EventTriggerEmitXLink', 'effects'),
                             ('EventTriggerSetDemoPaletteForFlowchart', 'rendering'), ('EventWait', None), ('EventAskPlayer', None)):
            self.assertEqual(ps.system_of(call), system)

    def test_calls_are_counted_per_chart(self):
        got = ps.event_calls([row('EventPlayAS', 'A'), row('EventPlayAS', 'A'), row('EventPlayAS', 'B', 'Y'), row('EventWait')])
        self.assertEqual(got, [{'system': 'animation', 'call': 'EventPlayAS', 'uses': 3, 'flows': 2, 'mainActor': 'X'}])

    def test_keys_and_missing_names(self):
        rows = [row('Event_SetWeatherForFlowchart', Weather='Rain'), row('Event_SetWeatherForFlowchart', 'B', Weather='Gone'), row('EventTriggerEmitXLink', ELinkKey='', SLinkKey={'argument': 'Key'})]
        keys, checks = ps.event_keys(rows, {'WorldMgr/ResWeatherInfluenceParam/Rain.x.bgyml'})
        by = {c['reference']: c for c in checks}
        self.assertEqual(keys['weather']['Rain'], {'uses': 1, 'flows': ['A']})
        self.assertEqual((by['events: weather']['found'], by['events: weather']['missing']), (1, ['Gone']))
        self.assertEqual((keys['effect'], by['events: effect']['found']), ({}, None))      # no archive: unknown, not missing
        self.assertEqual(by['events: sound']['setAtRunTime'], 1)

    def test_animation_commands(self):
        got = ps.animation_commands([row('EventPlayAS', ASName='Wait'), row('EventPlayAS', 'B', ASName='Wait'), row('EventPlayAS', ASName={'argument': 'n'})])
        self.assertEqual(got, {'X': {'uses': 2, 'flows': 2, 'commands': ['Wait']}})


class Files(unittest.TestCase):
    def test_parameter_node_behind_a_group(self):
        node = lambda name, links=(), **p: {'name': name, 'params': [], 'inputs': [{'name': k, 'value': v} for k, v in p.items()], 'links': [{'kind': 'child', 'node': i} for i in links]}
        nodes = [node('', [1, 2]), node('Update', [0]), node('Talk', Name='Close')]
        self.assertEqual(ps.parameter_node(nodes, 0)['name'], 'Talk')
        self.assertEqual(ps.parameter_node(nodes[:1] + [node('Update'), node('Other')], 0)['name'], '')

    def test_scene_inherits_and_keeps_unknown(self):
        G = 'Banc/GameBancParam/%s.x.bgyml'
        files = {G % 'Base': {'SoundSceneryName': 'Wood', 'RenderingMode': H('Dungeon')}, G % 'Child': {'$parent': 'Work/' + G.replace('.bgyml', '.gyml') % 'Base', 'WorldMgrName': 'Work/WorldMgr/WorldParam/W.x.gyml'},
                 'Sound/Scenery/Forest.x.bgyml': {'Label': 'Wood', 'BgmName': 'BGM_A'}}
        got, checks = ps.scenes(Params({k: make_byml(v) for k, v in files.items()}), [], lambda v: 'Dungeon' if v == H('Dungeon') else v)
        self.assertEqual((got['Child']['scenery'], got['Child']['bgm'], got['Child']['renderingMode'], got['Child']['worldParam']), ('Forest', 'BGM_A', 'Dungeon', 'W'))
        self.assertIsNone(got['Child']['wideCamera'])
        self.assertEqual([c['missing'] for c in checks], [[], ['W'], []])

    def test_options_need_both_hashes(self):
        class Fake:
            def files(self, folder): return ['GameData/GameDataList.x']
            def byml(self, f):
                option = lambda key, **k: {'Hash': H(key), 'SaveFileIndex': 1, **k}
                return {'Data': {'Struct': [{'Hash': H('OptionData'), 'DefaultValue': [{'Hash': H('Speed'), 'Value': H('OptionData.Speed')}, {'Hash': H('Wrong'), 'Value': H('OptionData.Gyro')}]}],
                                 'Enum': [option('OptionData.Speed', DefaultValue=H('Fast'), Values=[H('Slow'), H('Fast')], RawValues=['Slow', 'Fast'])], 'Bool': [option('OptionData.Gyro', DefaultValue=True)]}}
        speed, gyro = ps.options(Fake(), ['OptionData.Speed', 'OptionData.Gyro'], None)
        self.assertEqual((speed['name'], speed['default']), ('OptionData.Speed', 'Fast'))
        self.assertEqual((gyro['name'], gyro['default']), (None, True))


if __name__ == '__main__':
    unittest.main()
