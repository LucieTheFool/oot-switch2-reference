"""Tests for the dungeon route tools. All inputs are invented; no game data."""
import tempfile
import types
import unittest
from pathlib import Path

import dungeon_graph as dg
import dungeon_rules as dr
from build_dungeon_routes import compare_neighbours, compiled, neighbours, parts, used_flags, verdict


def at(h, x, y=0.0, z=0.0, **more): return {'Hash': h, 'Gyaml': 'Thing', 'Translate': [x, y, z], **more}
def door(i, plus, minus, lock=None, barred=(False, False)): return {'id': str(i), 'rooms': {'plus': plus, 'minus': minus}, 'lock': lock and {'key': lock}, 'barred': {'plus': barred[0], 'minus': barred[1]}}
def routes(doors, ways=(), world=None):
    edges, locks = dg.edges_of(doors, ways)
    return edges, locks, dg.orders(edges, [0], world)


class Rules(unittest.TestCase):
    def test_is_data(self):
        self.assertEqual(dr.parse('(Small_Key_Fire_Temple, 3) and (Bow or can_use(Hookshot))'), {'all': [{'keys': 3}, {'any': [{'item': 'Bow'}, {'item': 'Hookshot'}]}]})
        for bad in ("__import__('os').system('x')", 'a.b', 'x if y else z', '(Bow', 'Bow Bow', 'secret_setting == 3'):
            with self.assertRaises(dr.RuleError): dr.parse(bad)

    def test_tricks_and_shuffle_are_off(self):
        self.assertIs(dr.parse('logic_fire_climb or fire_temple_shortcuts'), False)
        self.assertEqual(dr.parse('logic_fire_climb or Bow'), {'item': 'Bow'})
        self.assertEqual(dr.parse('((Small_Key_Fire_Temple, 8) or not keysanity) and Bow'), {'item': 'Bow'})
        self.assertEqual(dr.parse("(Small_Key_Fire_Temple, 8) or fire_loop_door == 'open'"), {'keys': 8})

    def test_key_layout(self):
        self.assertEqual([dr.parse(f'{d}_keys(4)')['keys'] for d in ('fire', 'spirit', 'water', 'forest')], [3, 3, 4, 4])

    def test_comments_and_line_breaks(self):
        r = dr.ootrr_regions('[\n # note\n {"region_name": "A", "exits": {"B": "\n  Bow and\n  True"}}, {"region_name": "B"}]')
        self.assertEqual(dr.parse(r['A']['exits']['B']), {'item': 'Bow'})

    def test_overrides(self):
        base = {'region': [{'name': 'A', 'exits': {'B': 'True'}, 'locations': {'x': 'True', 'old': 'True'}}, {'name': 'B'}]}
        change = {'exits': {'A': {'B': {'rule': '(Small_Key_A, 2)'}}}, 'locations': {'x': {'region': 'B'}, 'old': {'n64_only': True}}}
        c = compiled(dr.clawshot_regions(base, [change]), {'x': ['7'], 'old': ['8']})
        self.assertEqual(c['checks'], {'7': 2})

    def test_impossible_region_has_no_number(self):
        c = compiled({'A': {'exits': {'B': 'False'}, 'locations': {}}, 'B': {'exits': {}, 'locations': {'x': 'True'}}}, {'x': ['7']})
        self.assertEqual(c['checks'], {}); self.assertIsNone(c['regions']['B'][0])


class Routes(unittest.TestCase):
    def test_line_of_locks(self):
        self.assertEqual(dg.key_needs(routes([door(1, 0, 1, 'small'), door(2, 1, 2, 'small')])[2]), {0: (0, 0), 1: (1, 1), 2: (2, 2)})

    def test_branch_needs_a_spare_key(self):
        self.assertEqual(dg.key_needs(routes([door(1, 0, 1, 'small'), door(2, 0, 2, 'small')])[2]), {0: (0, 0), 1: (1, 2), 2: (1, 2)})

    def test_way_round_a_lock(self):
        self.assertEqual(dg.key_needs(routes([door(1, 0, 1, 'small'), door(2, 0, 2), door(3, 2, 1)])[2])[1], (0, 0))

    def test_a_lock_is_paid_once(self):
        states = routes([door(1, 0, 1, 'small'), door(2, 0, 2), door(3, 1, 3)])[2]
        self.assertEqual([(sorted(o), n) for o, _, n in states], [([], [0]), ([0], [])])

    def test_one_way(self):
        self.assertEqual(sorted(dg.key_needs(routes([], [(0, 1, False), (2, 0, False)])[2])), [0, 1])

    def test_getting_stuck(self):
        fork = routes([door(1, 0, 1, 'small'), door(2, 0, 2, 'small')])[2]
        self.assertEqual(dg.collect(fork, 2, {0: 1, 1: 1}), (True, True))
        self.assertEqual(dg.collect(fork, 2, {0: 2}), (True, False))
        self.assertEqual(dg.collect(routes([door(1, 0, 1, 'small')])[2], 1, {1: 1}), (False, True))

    def test_switch_behind_its_own_door(self):
        shut = {'not': 'flag:F'}
        make = lambda room: dg.World({'F': [{'state': 'OnState', 'id': '9'}]}, {}, {'9': room})
        doors = [door(1, 0, 1, None, (shut, False))]
        self.assertEqual(sorted(dg.key_needs(routes(doors, (), make(1))[2])), [0])
        self.assertEqual(sorted(dg.key_needs(routes(doors, (), make(0))[2])), [0, 1])

    def test_flag_that_sets_itself(self):
        w = dg.World({'F': ['flag:F']})
        self.assertFalse(w.passes({'not': 'flag:F'}, {0}))
        self.assertFalse(w.passes(True, {0})); self.assertTrue(w.passes(False, {0}))

    def test_fire_temple_shape(self):
        """Two locks in a row, a shaft up, and a side lock at the entrance that can swallow a key."""
        doors = [door(1, 0, 1, 'small'), door(2, 1, 21, 'small'), door(3, 21, 4, 'small'), door(4, 0, 15, 'small')]
        need = dg.key_needs(routes(doors, [(5, 4, True)])[2])
        self.assertEqual((need[1], need[21], need[5], need[15]), ((1, 2), (2, 3), (3, 4), (1, 4)))

    def test_parts(self): self.assertEqual(parts([0, 1, 2], [(0, 1, None, False)]), [[0, 1], [2]])


class Places(unittest.TestCase):
    def test_sides(self):
        self.assertEqual(dg.sides(at(1, 0), [(3, at(2, 0, 0, 1.0)), (4, at(3, 0, 0, -1.0))])[0], {'plus': 3, 'minus': 4})
        turned = at(1, 0, Rotate=[0.0, 3.14159265, 0.0])
        self.assertEqual(dg.sides(turned, [(3, at(2, 0, 0, 1.0)), (4, at(3, 0, 0, -1.0))])[0], {'plus': 4, 'minus': 3})

    def test_unknown_side_stays_open(self):
        self.assertEqual(dg.sides(at(1, 0), [(3, at(2, 0, 0, 1.0))]), ({'plus': 3, 'minus': None}, 'one entrance volume'))
        self.assertEqual(dg.sides(at(1, 0), [(3, at(2, 0, 0, 90.0))]), ({'plus': None, 'minus': None}, None))

    def test_own_room_fills_a_side(self):
        self.assertEqual(dg.sides(at(1, 0, Dynamic={'DefaultDungeonRoomIndex': 8}), [(3, at(2, 0, 0, 1.0))])[0], {'plus': 3, 'minus': 8})

    def test_passages(self):
        out, alone = dg.passages([(1, at(1, 0)), (2, at(2, 2)), (3, at(3, 50)), (4, at(4, 50, 10)), (5, at(5, 99))], set())
        self.assertEqual([(k, a[0], b[0]) for k, a, b in out], [('open', 1, 2), ('shaft', 4, 3)])
        self.assertEqual([r for r, _ in alone], [5])

    def test_room_zero_is_left_out(self):
        actors = {1: {'Hash': 1, 'Gyaml': 'DungeonRoomCenterAnchor'}, 2: at(2, 0)}
        g = [{'Logic': 'a.ain', 'References': [{'Reference': 1}]}, {'Logic': 'b.ain', 'Dynamic': {'DungeonRoomID': 4}}, {'Logic': 'c.ain', 'References': [{'Reference': 2}]}]
        self.assertEqual(dg.group_rooms(g, actors), {0: (0, 'left out, so 0'), 1: (4, 'stated')})


class Neighbours(unittest.TestCase):
    def compare(self, pairs, doors, ways=()):
        edges = dg.edges_of(doors, [(a, b, True) for a, b in ways])[0]
        both = {q for a, b in pairs for q in ((a, b), (b, a))}
        return compare_neighbours((both, {}), doors, [{'from': a, 'to': b} for a, b in ways], [0, 1, 2], edges, None)[0]

    def test_absent_folder(self):
        with tempfile.TemporaryDirectory() as d: self.assertIsNone(neighbours(types.SimpleNamespace(root=Path(d)), 'FireTemple'))
        self.assertEqual(compare_neighbours(None, [], [], [], [], None), (None, []))

    def test_list_never_bypasses_a_lock(self):
        r = self.compare([(0, 1)], [door(1, 0, 1, 'small')])
        self.assertEqual((r['onlyListed'], r['alsoDoor'][0]['doors'], r['roomKeys'][1]), ([], ['1'], {'room': 1, 'fewest': 1, 'enough': 1}))

    def test_joins_and_differences(self):
        r = self.compare([(1, 2)], [], [(0, 1)])
        self.assertEqual((r['onlyListed'], r['waysNotListed'], r['parts']), ([[1, 2]], [[0, 1]], [[0, 1, 2]]))


class Conditions(unittest.TestCase):
    def test_tidy(self):
        self.assertEqual(dg.tidy({'any': [False, 'flag:A', 'flag:A']}), 'flag:A')
        self.assertIs(dg.tidy({'all': ['flag:A', {'not': True}]}), False)
        self.assertEqual(dg.tidy({'not': {'any': ['flag:A', {'any': ['flag:B', False]}]}}), {'not': {'any': ['flag:A', 'flag:B']}})

    def test_flags_behind_flags(self): self.assertEqual(sorted(used_flags(['flag:A'], {'A': [{'when': 'flag:B'}]})), ['A', 'B'])

    def test_verdict(self):
        row = lambda files, a, b: verdict({'files': files, 'x': a, 'y': b}, ('x', 'y'))
        self.assertEqual([row([1, 2], 1, 2), row([1, 2], 3, None), row([1, 2], 0, 2), row(None, 1, 1), row([1, 2], None, None)], ['agree', 'community more', 'community fewer', 'room not joined', 'no number'])


if __name__ == '__main__': unittest.main()
