"""Tests for build_chest_evidence.py with made-up scenes (no game data)."""
import unittest

from build_chest_evidence import STATE_NODE, chests, compare, trap_names
from romfs_extract import murmur3
from test_build_scene_objects import actor, key_list, struct

NODES = {'Box': {'ActorLogicNodeRef': 'x/ActorLogicTreasureBox.aidefn', 'ActorGameDataSetting': 'x/AlwaysRespawn.a'}, 'Trap': {'ActorLogicNodeRef': 'x/ActorLogicTrapTreasureBox.aidefn'}}
MODULE = 'Logic/Module/T/Gimmick_TrapTreasureBox_Set_1234.logic.module.ain'
ID, TRAP, NESTED = 2 ** 63 + 11, 2 ** 63 + 22, 2 ** 63 + 33
GUID = -123456789


def read(path):
    assert path == 'Logic/Gimmick_TrapTreasureBox_Set_1234.logic.module.ainb'
    return (5).to_bytes(4, 'little') + GUID.to_bytes(4, 'little', signed=True) + STATE_NODE


def scene():
    event = {**actor(9, 'EventRequestActor', RequestEventName='TrapOpens'), 'Links': [{'Dst': TRAP, 'Src': 9, 'Name': 'Reference'}]}
    return [('Cave_Static', {'Actors': [actor(ID, 'Box', room=1, Drop__DropActor='Item_X'), actor(TRAP, 'Trap', room=2), actor(NESTED, 'Trap', room=2), actor(4, 'Obj_Pot'), event],
                             'AiGroups': [{'Hash': 77, 'Logic': MODULE, 'References': [{'Id': 'a', 'Path': 'a', 'Reference': TRAP}]},
                                          {'Hash': 88, 'Logic': 'Logic/Room.logic.module.ain', 'References': [
                                              {'Id': 'a', 'Path': '_1f/a', 'Reference': NESTED}, {'Id': 'AiGroup', 'Path': '_1f/AiGroup', 'Reference': 5, 'Logic': MODULE}]}]})]


def rows(structs): return {r['id']: r for r in chests(scene(), NODES, key_list([(TRAP, 24)], structs=structs), read, {'Cave': {'Room': [{}] * 3}})}


OPEN = struct('IsTreasureBoxOpen', str(ID))
STATE = struct('AutogenGameDataLogicNode', f'77{GUID}', f'88_1f{GUID}')


class Tests(unittest.TestCase):
    def test_no_ordinary_flag_is_inferred_for_a_trap(self):
        got = rows([OPEN, STATE])
        self.assertEqual(got[str(ID)]['openFlag'], f"0x{murmur3(f'IsTreasureBoxOpen.{ID}'):08X}")
        self.assertEqual((got[str(TRAP)]['class'], got[str(TRAP)]['openFlag'], got[str(TRAP)]['key']), ('trap', None, 24))
        self.assertEqual(got[str(TRAP)]['linkedEvents'], ['TrapOpens'])
        self.assertNotIn('trapState', got[str(ID)])

    def test_class_comes_from_the_actor_not_from_a_missing_flag(self):
        got = rows([])
        self.assertEqual((got[str(ID)]['class'], got[str(ID)]['openFlag']), ('ordinary', None))

    def test_trap_state_direct_and_nested(self):
        got = rows([OPEN, STATE])
        self.assertEqual([x['name'] for x in got[str(TRAP)]['trapState']], [f'AutogenGameDataLogicNode.77{GUID}'])
        self.assertEqual([x['name'] for x in got[str(NESTED)]['trapState']], [f'AutogenGameDataLogicNode.88_1f{GUID}'])

    def test_trap_state_needs_a_matching_key(self):
        self.assertEqual(rows([OPEN])[str(TRAP)]['trapState'], [])

    def test_compare_reports_what_differs(self):
        r = {'id': str(ID), 'stage': 'Cave', 'room': 1, 'actor': 'Box', 'item': 'Item_X', 'openFlag': '0x1'}
        areas = {'dungeons': [{'id': 'Cave', 'rooms': [{'room': 1, 'chests': [{'id': hex(ID), 'model': 'Box', 'contents': 'Item_X'}, {'id': '0x5', 'model': 'Box'}]}]}]}
        audit = {'roomPlacements': [{'placementId': str(ID), 'dungeon': 'Cave', 'room': 1, 'namedFlag': None}]}
        index = [{'scene': 'Cave_Static', 'id': ID, 'actor': 'Box', 'params': {'DefaultDungeonRoomIndex': 1}}]
        checks, only = compare([r], areas, audit, index, {'placed': []})
        self.assertEqual([(c['source'], c['agrees']) for c in checks], [('areas.json', 1), ('randomizer-crossref.json', 0), ('scene_index.json', 1), ('drops.json', 0)])
        self.assertEqual(only, {'areas.json': ['5'], 'randomizer-crossref.json': []})

    def test_trap_names(self):
        source = 'pub const ACTOR: &str = "Trap";\npub const NAMES: [&str; 2] = [\n "One",\n "Two",\n];'
        self.assertEqual(trap_names(source, {'x': [{'name': 'One', 'refs': [{'hash': '5'}]}, {'name': 'Three', 'refs': [{'hash': '6'}]}]}), ('Trap', ['One', 'Two'], {'5': 'One'}))


if __name__ == '__main__':
    unittest.main()
