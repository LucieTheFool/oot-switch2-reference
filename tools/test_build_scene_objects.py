"""Tests for build_scene_objects.py with made-up scenes (no game data)."""
import json
import unittest

from build_scene_objects import Keys, build, family, kind_of, logic_of, rooms_of, text_of
from romfs_extract import murmur3

BIG = 2 ** 64 - 3  # a float would round this
GROUP = 'Component/ActorGameDataSetting/{}.game__component__ActorGameDataSetting.bgyml'


def struct(name, *members):
    return {'Hash': murmur3(name), 'DefaultValue': [{'Hash': murmur3(m), 'Value': murmur3(f'{name}.{m}')} for m in members]}


def key_list(ids=(), flags=(), structs=(), extra=None):
    return Keys({'Data': {'Bool64bitKey': [{'Hash': i, 'ResetTypeValue': t, **({'ExtraByte': extra[i]} if extra and i in extra else {})} for i, t in ids],
                          'Bool': [{'Hash': murmur3(f)} for f in flags], 'Struct': list(structs)}})


def actor(i, name, room=None, **params):
    if room is not None: params['DefaultDungeonRoomIndex'] = room
    return {'Hash': i, 'Gyaml': name, 'Translate': [1.23456, 0.0, -0.001], **({'Dynamic': params} if params else {})}


def group(name, *refs, room=None):
    return {'Hash': 1, 'Logic': f'Logic/Module/{name}/{name}_aaaa.logic.module.ain', **({'Dynamic': {'DungeonRoomID': room}} if room is not None else {}),
            'References': [{'Id': str(i), 'Path': path, 'Reference': i, **({'Logic': f'Logic/{logic}.logic.module.ain'} if logic else {})} for i, path, logic in refs]}


STAGES = {'Cave': {'era': 'any', 'areaIndex': 6}}
MAPS = {'Cave': {'Room': [{}, {}, {}]}}
NODES = {'Obj_TBox_A_01': {'ActorLogicNodeRef': 'x/ActorLogicTreasureBox.aidefn', 'ActorGameDataSetting': GROUP.format('AlwaysRespawn')}}


def run(scenes, keys): return build(scenes, NODES, keys, STAGES, MAPS)


def objects(tables, scene=0): return {r['id']: r for by in tables['scenes'][scene]['objects'].values() for v in by.values() for r in v}


class Tests(unittest.TestCase):
    def test_kinds(self):
        for a, node, want in (('Obj_TBox_A_04', 'TrapTreasureBox', 'chest'), ('Enemy_Skulltula_Gold', 'EnemySkulltulaGold', 'gold_skulltula'), ('Enemy_Keese_Dictionary', '', 'display_only'),
                              ('Enemy_Keese', '', 'enemy'), ('Npc_A', 'Npc', 'npc'), ('Obj_SwitchShutter_A_02', 'Shutter', 'door'), ('Obj_StepSwitch_A_01', 'BootUpActorIsFirstOn', 'switch'),
                              ('FieldAndDungeonEntranceEventRequestActor', 'EventRequestActor', 'warp'), ('EventRequestActor', 'EventRequestActor', 'trigger'), ('Land_Cave_DoorFrame_A_01', 'SimpleActor', None)):
            self.assertEqual(kind_of(a, node), want, a)

    def test_ids_stay_exact_and_links_are_told_apart(self):
        keys = key_list([(BIG, 24), (BIG ^ 2, 24)], ['SomeFlag', 'HavePlayedEvent.Show'], [struct('IsTreasureBoxOpen', str(BIG))])
        t, _ = run([('Cave_Static', {'Actors': [
            actor(BIG, 'Obj_TBox_A_01', Drop__DropActor='Item_X'), {**actor(20, 'Npc_A'), 'Presence': {'FlagName': 'SomeFlag', 'IsNegation': True}},
            actor(30, 'EventRequestActor', RequestEventName='Show'), actor(40, 'Enemy_Keese', Something=5), actor(50, 'Npc_B', EnableGameData='SomeFlag', Other='NotAFlag')]})], keys)
        got = objects(t)
        self.assertEqual({k: v['link'] for k, v in got.items()}, {str(BIG): 'derived', '20': 'direct', '30': 'event', '40': 'unknown', '50': 'direct'})
        chest = got[str(BIG)]
        self.assertEqual((chest['key'], chest['keyXor2'], chest['structs'], chest['params']), (24, 24, ['IsTreasureBoxOpen'], {'Drop__DropActor': 'Item_X'}))
        self.assertEqual(chest['pos'], [1.23, 0.0, 0.0])
        self.assertEqual(got['20']['existsIf'], 'not SomeFlag')
        self.assertEqual((got['50']['flags'], got['50']['otherParams']), ({'EnableGameData': 'SomeFlag'}, 1))
        self.assertEqual(got['40']['otherParams'], 1)

    def test_a_struct_member_needs_the_full_name_to_match(self):
        wrong = {'Hash': murmur3('IsTreasureBoxOpen'), 'DefaultValue': [{'Hash': murmur3('7'), 'Value': 123}]}
        self.assertEqual(key_list(structs=[wrong]).members(7), [])

    def test_nothing_is_lost(self):
        t, rest = run([('Cave_Static', {'Actors': [actor(1, 'Land_Rock'), actor(2, 'Land_Rock'), actor(3, 'Enemy_Keese'), actor(4, 'Enemy_Keese_Dictionary'), actor(5, 'Obj_Pot')]}),
                       ('Cave_Dynamic', {})], key_list([(5 ^ 2, 24)]))
        self.assertEqual((t['totals']['objects'], t['totals']['published'], t['totals']['countedOnly'], t['totals']['museumDisplays']), (5, 2, 3, 1))
        self.assertEqual({k: dict(v) for k, v in rest.items()}, {'Land_Rock': {'Cave_Static': 2}, 'Enemy_Keese_Dictionary': {'Cave_Static': 1}})
        self.assertEqual(objects(t)['5']['keyXor2'], 24)  # published only because it has a save key

    def test_repeats_and_the_public_row_count(self):
        t, _ = run([('Cave_Static', {'Actors': [actor(1, 'Enemy_A', X=1), actor(2, 'Land_B')]}), ('Cave_Dynamic', {'Actors': [actor(1, 'Enemy_A', X=1), actor(3, 'Enemy_A', X=1)]})], key_list())
        self.assertEqual(t['baseline'], {'rows': 3, 'distinctIds': 2, 'idsTwice': 1, 'idsThreeTimes': 0})
        self.assertEqual(t['repeatedIds'], [{'id': '1', 'actor': 'Enemy_A', 'sameActor': True, 'samePosition': True, 'scenes': ['Cave_Static', 'Cave_Dynamic']}])

    def test_room_sources_in_order(self):
        named = {('Cave', 'Cave_Level_Room_09'): 2}
        mods = lambda room: [(['Cave_Level_Room_09_Prefab_aaaa'], room)]
        self.assertEqual(rooms_of({'DefaultDungeonRoomIndex': 1}, mods(0), 'Cave', named, 3), (1, 'parameter', 0))
        self.assertEqual(rooms_of({'DefaultDungeonRoomIndex': 63}, [], 'Cave', named, 3), (63, 'parameterOutsideList', None))
        self.assertEqual(rooms_of({}, mods(0), 'Cave', named, 3), (0, 'logicGroup', None))
        self.assertEqual(rooms_of({}, mods(None), 'Cave', named, 3), (2, 'moduleName', None))  # the learned room, not the 09 in the name
        self.assertEqual(rooms_of({}, mods(None), 'Cave', {}, 3), (None, None, None))
        self.assertEqual(rooms_of({}, mods(0), 'Cave', named, 3, door=True), (None, None, 0))
        self.assertEqual(rooms_of({}, mods(0) + mods(1), 'Cave', named, 3), (None, None, None))

    def test_a_name_used_for_two_rooms_is_not_learned(self):
        groups = [group('Cave_Level_Room_01_Prefab', room=1), group('Cave_Level_Room_01_Prefab', room=2), group('Cave_Level_Room_01_Prefab', (7, 'x', None))]
        t, _ = run([('Cave_Static', {'Actors': [actor(7, 'Enemy_A')], 'AiGroups': groups})], key_list())
        self.assertNotIn('room', objects(t)['7'])
        self.assertEqual(t['roomSources'], {'noRoomFound': 1})

    def test_nested_logic_keeps_the_module_an_object_sits_in(self):
        g = group('Outer', (1, 'a', None), (2, '_1f/b', None), (99, '_1f/AiGroup', 'Inner_bbbb'))
        got = logic_of([g])
        self.assertEqual((got[1], got[2]), ([(['Outer_aaaa'], None)], [(['Outer_aaaa', 'Inner_bbbb'], None)]))
        self.assertNotIn(99, got)

    def test_module_family(self):
        self.assertEqual(family('Cave_Level_Room_19_Prefab_c32c'), 'Cave_Level_Room_19')
        self.assertIsNone(family('Gimmick_Something_1234'))

    def test_text_is_valid_json_and_stable(self):
        scenes = [('Cave_Static', {'Actors': [actor(2, 'Enemy_A'), actor(1, 'Enemy_A'), actor(3, 'Land_B')]})]
        t, rest = run(scenes, key_list())
        data = {**t, 'countedOnly': {a: dict(c) for a, c in rest.items()}}
        self.assertEqual(json.loads(text_of(data)), json.loads(json.dumps(data)))
        self.assertEqual(text_of(data), text_of({**run(scenes, key_list())[0], 'countedOnly': data['countedOnly']}))
        self.assertEqual([r['id'] for r in t['scenes'][0]['objects']['enemy']['Enemy_A']], ['1', '2'])


if __name__ == '__main__':
    unittest.main()
