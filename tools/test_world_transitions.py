"""Transition tables on tiny made-up maps; no game data needed."""
import json, math, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_world_transitions as bt
from world_common import World, r3, write

BIG = 2 ** 64 - 3
ENTRANCE = bt.ENTRANCE


def door(i, name, start, child, adult, **more):
    return {'Gyaml': ENTRANCE, 'Hash': i, 'Name': name, 'Translate': [1.0, 2.0, 3.0],
            'Dynamic': {'NextStartPosName': start, 'NextBancParamNameChild': child, 'NextBancParamNameAdult': adult, **more}}


def area(i): return {'Gyaml': 'Area', 'Hash': i, 'Translate': [0.0, 0.0, 0.0]}


def group(*ids): return {'Hash': 1, 'Logic': 'Logic/Door_1.logic.module.ain', 'References': [{'Reference': i} for i in ids]}


def scene(actors, groups=()): return {'Actors': actors, 'AiGroups': list(groups)}


TABLE = {'Town_Child': {'FromField': {}}, 'Town_Adult': {}, 'Town_Adult_Alternative': {'FromField': {}}, 'Field_Child': {'FromTown': {}}, 'Field_Adult': {'FromTown': {}}, 'Cave': {'In': {}}}


def rows(scenes):
    out, empty = bt.exits(World(scenes), TABLE); bt.pair(out)
    return {r['id']: r for r in out}, empty


class Exits(unittest.TestCase):
    def test_pair_and_exact_ids(self):
        got, _ = rows([('Town_Child_Static', scene([door(BIG, 'FromField', 'FromTown', 'Field_Child', 'Field_Adult'), area(5)], [group(BIG, 5)])),
                       ('Field_Child_Static', scene([door(7, 'FromTown', 'FromField', 'Town_Child', 'Town_Adult')]))])
        a = got[str(BIG)]
        self.assertEqual(list(a['to']), ['child'])  # a child map does not use the adult field
        self.assertEqual((a['to']['child']['return'], a['to']['child']['returnId'], a['triggerIds']), ('pair', '7', ['5']))

    def test_missing_start_and_one_way(self):
        got, _ = rows([('Field_Adult_Static', scene([door(1, 'FromTown', 'FromField', 'Town_Child', 'Town_Adult', IsAlternativeGameDataBool='Flag')])),
                       ('Town_Child_Static', scene([door(2, 'X', 'In', 'Cave', 'Cave')])), ('Cave_Static', scene([]))])
        self.assertEqual(got['1']['to']['adult']['return'], 'start-missing')
        self.assertEqual(got['1']['alternative'], {'flag': 'Flag', 'map': 'Town_Adult_Alternative', 'startExists': True})
        self.assertEqual(got['2']['to']['child']['return'], 'one-way')

    def test_other_name_is_not_called_a_pair(self):
        got, _ = rows([('Town_Child_Static', scene([door(1, None, 'FromTown', 'Field_Child', 'Field_Adult')])),
                       ('Field_Child_Static', scene([door(2, 'FromTown', 'FromField', 'Town_Child', 'Town_Adult')]))])
        self.assertEqual(got['1']['to']['child']['return'], 'other-name')

    def test_unknown_destination_is_refused(self):
        with self.assertRaises(ValueError): rows([('Town_Child_Static', scene([door(1, 'a', 'b', 'Nowhere', 'Nowhere')]))])

    def test_shared_logic_gives_no_trigger(self):
        got, _ = rows([('Cave_Static', scene([door(1, 'a', 'In', 'Cave', 'Cave'), door(2, 'b', 'In', 'Cave', 'Cave'), area(3), area(4)], [group(1, 2, 3, 4)]))])
        self.assertEqual(got['1']['triggerIds'], [])

    def test_exit_without_destination(self):
        got, empty = rows([('Cave_Static', scene([{'Gyaml': ENTRANCE, 'Hash': 9}]))])
        self.assertEqual((got, empty), ({}, [{'map': 'Cave', 'id': '9'}]))


class Rest(unittest.TestCase):
    def test_starts(self):
        w = World([('Cave_Dynamic', scene([{'Gyaml': 'StartPos', 'Hash': 1, 'Name': 'In', 'Translate': [0.0, 5.0, 0.0], 'Rotate': [math.pi, 0.0, math.pi]},
                                           {'Gyaml': 'StartPos', 'Hash': 2, 'Name': 'In', 'Translate': [0.0, 15.0, 0.0]}, {'Gyaml': 'StartPos', 'Hash': 3}]))])
        a, b, c = bt.start_positions(w, {'Cave': {'In': {'Trans': [0.0, 15.0, 0.0]}, '': {'Trans': [0.0, 0.0, 0.0]}}}, {'Cave': (-1, [4.0, 10.0])})
        self.assertEqual((a['inTable'], b['inTable'], a['floor'], b['floor']), (False, True, -1, 0))
        self.assertAlmostEqual(abs(a['yaw']), 3.142)
        self.assertEqual((c['name'], c['pos'], c['inTable'], c['floor']), (None, [0.0, 0.0, 0.0], True, None))

    def test_event_moves(self):
        ev = [{'type': 'action', 'actor': 'GameSystemActor', 'call': bt.CHANGE, 'params': {'NextBanc': 'Cave', 'NextStartPos': '', 'NextPosition': [1.0, 0.0, 0.0], 'BootEventName': 'E'}},
              {'type': 'action', 'actor': 'GameSystemActor', 'call': bt.CHANGE, 'params': {'NextBanc': {'argument': 'NextBanc'}, 'NextStartPos': {'argument': 'S'}}},
              {'type': 'subflow', 'flow': 'Song', 'entry': 'Warp', 'params': {'ChildBanc': 'Cave', 'AdultBanc': 'Cave', 'NextStartPos': 'Gone'}}]
        got, _ = bt.event_moves([('F', {'name': 'F', 'actors': [], 'entries': {'A': 0, 'B': 1, 'C': 2}, 'events': ev})], TABLE)
        by = {(r['entries'][0], r['era']): r for r in got}
        self.assertEqual((by['A', None]['start'], by['A', None]['pos'], by['A', None]['startExists']), (None, [1.0, 0.0, 0.0], None))
        self.assertEqual((by['B', None]['map'], by['B', None]['mapFrom'], by['B', None]['startFrom']), (None, 'NextBanc', 'S'))
        self.assertEqual((by['C', 'child']['calls'], by['C', 'adult']['startExists']), ('Song/Warp', False))

    def test_grottos_pair_by_distance(self):
        def half(i, event, pos, anchor, at, a): return [{'Gyaml': 'EventRequestActor', 'Hash': i, 'Translate': pos, 'Dynamic': {'RequestEventName': event}, 'Links': [{'Dst': a}]},
                                                        {'Gyaml': 'DestinationAnchor', 'Hash': a, 'Name': anchor, 'Translate': at}]
        far = lambda x: [x, 0.0, 0.0]; deep = lambda x: [x, -50.0, 0.0]
        acts = half(1, 'HidingHole_Entry_01', far(0.0), 'HidingHole_HoleEntrance', deep(0.0), 11) + half(2, 'HidingHole_Entry_01', far(90.0), 'HidingHole_HoleEntrance', deep(90.0), 12) \
            + half(3, 'HidingHole_Exit_01', deep(91.0), 'HidingHole_HoleExit', far(90.0), 13) + half(4, 'HidingHole_Exit_02', deep(1.0), 'HidingHole_HoleExit', far(0.0), 14)
        got = bt.holes(World([('Cave_Static', scene(acts))]))
        self.assertEqual([(r['entryId'], r['exitId'], r['pairGap']) for r in got], [('1', '4', 1.0), ('2', '3', 1.0)])

    def test_common(self):
        self.assertEqual(str(r3(-0.0001)), '0.0')
        w = World([('Cave_MQ_Static', scene([area(1)])), ('Cave_Static', scene([]))])
        self.assertEqual((w.excluded, w.maps), (['Cave_MQ_Static'], {'Cave': {}}))
        with self.assertRaises(ValueError): World([('Cave_Static', scene([area(1)])), ('Cave_Dynamic', scene([area(1)]))])
        with tempfile.TemporaryDirectory() as t:
            write(Path(t) / 'x.json', {'a': [{'id': str(BIG)}], 'b': {'c': []}, 'd': []})
            self.assertEqual(json.loads((Path(t) / 'x.json').read_text(encoding='utf-8')), {'a': [{'id': str(BIG)}], 'b': {'c': []}, 'd': []})


if __name__ == '__main__': unittest.main()
