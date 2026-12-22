"""Barrier, volume, rail and interaction tables on tiny made-up data; no game data needed."""
import sys, unittest
from pathlib import Path

import mmh3

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_world_interactions as bi
from world_common import World

BIG = 2 ** 64 - 5
H = lambda s: mmh3.hash(s, 0, signed=False)
V = lambda x, y, z: {'X': x, 'Y': y, 'Z': z}


def group(logic, *ids): return {'Hash': 1, 'Logic': f'Logic/{logic}.logic.module.ain', 'References': [{'Reference': i} for i in ids]}


class Shapes(unittest.TestCase):
    def test_offset_moves_the_centre(self):
        self.assertEqual(bi.shape('Box', {'Center': V(0, 1, 0), 'OffsetTranslation': V(0, 1, 2), 'HalfExtents': V(1, 2, 3)}), {'type': 'box', 'center': [0.0, 2.0, 2.0], 'half': [1.0, 2.0, 3.0]})

    def test_radius_from_the_files_extent(self):
        s = {'CenterA': V(0, 2, 0), 'CenterB': V(0, 0, 0)}
        self.assertEqual(bi.shape('Cylinder', s, {'Max': V(1.5, 0, 0), 'Min': V(-1.5, 0, 0)})['radius'], 1.5)
        self.assertIsNone(bi.shape('Cylinder', s)['radius'])

    def test_mesh_is_named_not_copied(self):
        got = bi.shape('Polytope', {'Vertices': [1, 2, 3]})
        self.assertEqual((got['type'], 'Vertices' in str(got), bool(got['missing'])), ('polytope', False, True))
        self.assertIn('rotation', bi.shape('Box', {'OffsetRotation': V(0, 0.5, 0), 'HalfExtents': V(1, 1, 1)})['missing'])


class Volumes(unittest.TestCase):
    def test_roles_and_restart_point(self):
        w = World([('Cave_Static', {'Actors': [{'Gyaml': 'Area', 'Hash': BIG, 'Translate': [1.0, 2.0, 3.0]}, {'Gyaml': 'DestinationAnchor', 'Hash': 2, 'Translate': [4.0, 5.0, 6.0]},
                                               {'Gyaml': 'Area', 'Hash': 3, 'Dynamic': {'RigidBodyShapeType': 3}}, {'Gyaml': 'Area', 'Hash': 4}],
                                    'AiGroups': [group('SwapRestartPos_d8f4', BIG, 2), group('Gimmick_AreaContact_FallDown_0a27', 3), group('InvalidateRestartArea_0016', 4), group('Other', 4)]})])
        rows, counts = bi.volumes(w)
        self.assertEqual([(r['role'], r['id'], r['shapeType'], r['restartPos']) for r in rows], [('fall', '3', 3, None), ('set-restart', str(BIG), 1, [4.0, 5.0, 6.0])])
        self.assertEqual({c['role']: (c['volumes'], c['listed']) for c in counts}, {'fall': (1, True), 'no-restart': (1, False), 'set-restart': (1, True)})


class Rails(unittest.TestCase):
    def rail(self, points, **more): return {'Hash': BIG, 'IsClosed': False, 'Points': points, **more}

    def test_length_owner_and_orphan(self):
        points = [{'Translate': [0.0, 0.0, 0.0], 'NextDistance': 5.0}, {'Translate': [3.0, 4.0, 0.0], 'Dynamic': {'OnFlagName': 'F', 'WaitTime': 1}}]
        rows, lost = bi.rails(World([('Cave_Static', {'Rails': [self.rail(points)], 'Actors': [{'Gyaml': 'Rock', 'Hash': 1, 'Rails': [{'Dst': BIG}]}, {'Gyaml': 'Rock', 'Hash': 2, 'Rails': [{'Dst': 99}]}]})]))
        self.assertEqual((rows[0]['length'], rows[0]['id'], rows[0]['owners'], rows[0]['pointFlags'], lost), (5.0, str(BIG), [{'id': '1', 'actor': 'Rock'}], ['F'], ['Cave/2']))

    def test_missing_distance(self):
        flat = [{'Translate': [0.0, 0.0, 0.0]}, {'Translate': [3.0, 4.0, 0.0]}]
        run = lambda x: bi.rails(World([('Cave_Static', {'Rails': [x]})]))[0][0]['length']
        self.assertEqual(run(self.rail(flat)), 5.0)
        self.assertEqual(run({**self.rail(flat), 'IsClosed': True}), 10.0)
        self.assertIsNone(run(self.rail([{**p, 'Control1': [0, 0, 0]} for p in flat])))  # a curve is longer than its chord


class Settings(unittest.TestCase):
    FAN = {'CheckType': H('AreaFan'), 'CheckTypeAreaFan': {'AttentionFanRadius': 2.0, 'AttentionFanAngle': 60.0, 'AttentionFanTop': 1.0, 'AttentionFanBottom': 3.0, 'IsAreaExpandFromPlayer': True,
                                                          'IsIgnoreClientSize': False, 'ForceEditMargin': True, 'MarginFanRadius': 0.5}}

    def test_same_setting_is_stored_once(self):
        c = {'client': 'Npc_Talk', 'ActionType': H('Talk'), 'AttentionType': 123, 'CheckList': [self.FAN]}
        rows, actors = bi.settings({'A': [c], 'B': [c, {**c, 'client': 'Other'}]})
        self.assertEqual((len(rows), actors), (2, {'A': [0], 'B': [0, 1]}))
        self.assertEqual((rows[0]['action'], rows[0]['attention'], rows[0]['priority']), ('Talk', '0x0000007B', None))
        self.assertEqual(rows[0]['checks'][0], {'type': 'AreaFan', 'radius': 2.0, 'angle': 60.0, 'top': 1.0, 'bottom': 3.0, 'fromPlayer': True, 'addsObjectSize': True, 'margin': {'FanRadius': 0.5}})

    def test_names_are_exact_hashes(self):
        for h, (name, how) in bi.KNOWN.items(): self.assertEqual((h, bool(how)), (H(name), True))
        got = bi.name_table({'A': [{'ActionType': 5, 'CheckList': [self.FAN]}]})
        self.assertEqual([(n['hash'], n['name']) for n in got][0], ('0x00000005', None))


class References(unittest.TestCase):
    def test_orphans_are_counted(self):
        w = World([('Cave_Static', {'Actors': [{'Gyaml': 'X', 'Hash': 1, 'Links': [{'Dst': 1}, {'Dst': 7}]}], 'AiGroups': [group('L', 1, 8, 9)]})])
        self.assertEqual(bi.orphans(w), {'links': 2, 'linksWithoutTarget': 1, 'logicReferences': 3, 'logicReferencesWithoutObject': 2})


if __name__ == '__main__': unittest.main()
