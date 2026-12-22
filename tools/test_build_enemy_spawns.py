"""The enemy spawn table on small invented inputs; no game data needed."""
import json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_enemy_spawns as b, romfs
from romfs import UInt
from test_romfs_extract import make_byml, make_sarc

BIG = 2 ** 63 + 5  # does not survive a float
ACTOR = 'Work/Actor/{}.engine__actor__ActorParam.gyml'


def pack(name, components, files=None, parent=None):
    param = {'Components': components, **({'$parent': ACTOR.format(parent)} if parent else {})}
    out = {f'Actor/{name}.engine__actor__ActorParam.bgyml': make_byml(param), **{f: v if isinstance(v, bytes) else make_byml(v) for f, v in (files or {}).items()}}
    if parent: out[f'Actor/{parent}.engine__actor__ActorParam.bgyml'] = make_byml({'Components': {}})
    return make_sarc(out)


def setting(name): return {'ActorGameDataSetting': f'?Component/ActorGameDataSetting/{name}.game__component__ActorGameDataSetting.gyml'}


def make_romfs(where):
    field = {'Actors': [
        {'Gyaml': 'Enemy_Bat', 'Hash': UInt(BIG), 'Translate': [1.0, 2.0, 3.0], 'Dynamic': {'DefaultDungeonRoomIndex': 4, 'Range': 0},
         'Presence': {'FlagName': 'BatsGone', 'IsNegation': True, 'IsCheckLazy': False}},
        {'Gyaml': 'Enemy_Bat', 'Hash': UInt(40), 'Translate': [0.0, 0.0, 0.0]},
        {'Gyaml': 'Obj_EnemyCounter_A_01', 'Hash': UInt(50), 'Links': [{'Dst': UInt(BIG), 'Name': 'Reference'}, {'Dst': UInt(60), 'Name': 'Reference'}]},
        {'Gyaml': 'Obj_Rock', 'Hash': UInt(60), 'Links': [{'Dst': UInt(40), 'Name': 'Reference'}]},
        {'Gyaml': 'ForbidAutoPlacementAreaBox', 'Hash': UInt(70)}],
        'AiGroups': [{'Logic': 'Logic/Module/Room/Room_1.logic.module.ain', 'References': [{'Reference': UInt(BIG)}]}]}
    auto = {'ActorName': ACTOR.format('Enemy_Crow'), 'CreateType': UInt(3044358277), 'GuayFlockLocationType': UInt(7), 'IntervalToCreateFrame': 0.0, 'CreateActorCountMaxAtOnce': 3}
    files = {
        'Banc/Field/Field_Child_Static.bcett.byml.zs': make_byml(field),
        'Banc/Field/Field_Adult_Static.bcett.byml.zs': make_byml({'Actors': [{'Gyaml': 'Enemy_Bat', 'Hash': UInt(40), 'Translate': [0.0, 0.0, 0.0]}]}),
        'Banc/GameBancParam/Field_Child.game__banc__GameBancParam.bgyml': make_byml({'EnemyAutoPlacementParams': [f'Work/{b.AUTO_DIR}/Crow_Field.game__scene__AutoPlacementMgrParam.gyml']}),
        'Banc/GameBancParam/Empty.game__banc__GameBancParam.bgyml': make_byml({'EnemyAutoPlacementParams': []}),
        'Banc/GameBancParam/None.game__banc__GameBancParam.bgyml': make_byml({'Other': 1}),
        f'{b.AUTO_DIR}/Crow.game__scene__AutoPlacementMgrParam.bgyml': make_byml(auto),
        f'{b.AUTO_DIR}/Crow_Field.game__scene__AutoPlacementMgrParam.bgyml': make_byml({'$parent': f'Work/{b.AUTO_DIR}/Crow.game__scene__AutoPlacementMgrParam.gyml', 'CreateActorCountMaxAtOnce': 0}),
        'GameData/GameDataList.Product.110.byml.zs': make_byml({'Data': {'Bool64bitKey': [{'Hash': UInt(BIG), 'ResetTypeValue': 280}, {'Hash': UInt(BIG ^ 2), 'ResetTypeValue': 24}, {'Hash': UInt(60), 'ResetTypeValue': 24}]}}),
        'RSDB/GameActorInfo.Product.111.rstbl.byml.zs': make_byml([{'__RowId': 'Enemy_Bat', 'MaxLife': 2, 'IsRespawn': True}, {'__RowId': 'Enemy_Egg'}, {'__RowId': 'Obj_Rock'}]),
        'Event/EventFlow/Demo.110.bfevfl.zs': b'\x09\0Enemy_Lost\0', 'Event/EventFlow/Other.bfevfl.zs': b'My_Enemy_Lost\0Enemy_Lost_Not\0',
        'Logic/Room_1.logic.module.ainb': b'\0Enemy_Bat\0Enemy_Unheard\0',
        'Pack/ResidentCommon.pack.zs': make_sarc({'Nothing.bgyml': make_byml({'a': 1})}),
        'Pack/Actor/Enemy_Bat.pack.zs': pack('Enemy_Bat', {**setting('BancResetNoItemWarp'), 'ActorHolderRef': '?Component/H.gyml', 'ShooterRef': '?Component/S.gyml', 'GameParameterTableRef': '?GameParameter/T.gyml'}, {
            'Component/H.bgyml': {'ActorHoldSettings': {'Egg': {'Actor': ACTOR.format('Enemy_Egg'), 'MaxActors': 3}, 'Hat': {'Actor': ACTOR.format('Obj_Rock')}}},
            'Component/S.bgyml': {'ShootableActorSettings': [{'Actor': ACTOR.format('Enemy_Egg'), 'MaxActors': 1}]},
            'GameParameter/T.bgyml': {'Components': {'EnemyCommonParam': '?GameParameter/Own.gyml'}},
            'GameParameter/Own.bgyml': {'DefeatedNumActorName': ACTOR.format('Enemy_Bat'), 'IsIncrementDefeatedNumOnDeath': True},
            'GameParameter/Zother.bgyml': {'DefeatedNumActorName': ACTOR.format('Enemy_Egg'), 'IsIncrementDefeatedNumOnDeath': False}}),
        'Pack/Actor/Enemy_Egg.pack.zs': pack('Enemy_Egg', {}, parent='Enemy_Lost'),
        'Pack/Actor/Enemy_Crow.pack.zs': pack('Enemy_Crow', setting('AlwaysRespawn')),
        'Pack/Actor/Enemy_Lost.pack.zs': pack('Enemy_Lost', {}),
        'Pack/Actor/Obj_Rock.pack.zs': pack('Obj_Rock', setting('NoRespawn')),
        f'Pack/Actor/{b.TOMBSTONE}.pack.zs': pack(b.TOMBSTONE, {}, {f'GameParameter/X.game__object__{b.TOMBSTONE}Param.bgyml': {'DropActorTable': [
            {'DropActor': ACTOR.format('Enemy_Crow'), 'DropProbability': 30.0, 'MaxExistNum': 5}, {'DropActor': ACTOR.format('Obj_Rock'), 'DropProbability': 10.0}]}}),
    }
    root = Path(where)
    for f, v in files.items(): (root / f).parent.mkdir(parents=True, exist_ok=True); (root / f).write_bytes(v)
    r = romfs.Romfs(root); r.read = r.raw
    return r


def community(**change):
    row = {'source': 'vanilla', 'hash': f'{BIG:016x}', 'kind': 'Enemy_Bat', 'map': 'OtherName', 'age': 'child', 'room': 4, 'pos': [1.0, 2.0, 3.0]}
    return {'placements': [row, {**row, 'hash': f'{40:016x}', 'map': 'Field', 'room': None, 'pos': [0, 0, 0]}, {**row, 'hash': f'{99:016x}'}, {**row, 'source': 'extra'}],
            'kinds': {'Enemy_Bat': {'source': 'vanilla', 'dies': 'always_respawns'}, 'Enemy_Crow': {'source': 'custom', 'dies': 'splits'}},
            'scene_index': [{'id': BIG}], 'actor_stats': {}, **change}


class Table(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.romfs = make_romfs(cls.dir.name)
        cls.data = b.build(cls.romfs, community())
        cls.kinds = {k['actor']: k for k in cls.data['kinds']}

    @classmethod
    def tearDownClass(cls): cls.dir.cleanup()

    def row(self, i): return next(r for r in self.data['placements'] if r['id'] == str(i))

    def test_ids_stay_exact_and_missing_is_not_zero(self):
        r = self.row(BIG)
        self.assertEqual((r['map'], r['age'], r['room'], r['params']), ('Field_Child', 'child', 4, {'Range': 0}))
        self.assertEqual(r['presence'], {'flag': 'BatsGone', 'negated': True})
        self.assertEqual(r['logic'], ['Room_1.logic.module'])
        self.assertIsNone(self.row(40)['room']); self.assertIsNone(self.row(40)['rot'])

    def test_the_two_save_keys_are_looked_up_by_exact_id(self):
        self.assertEqual(self.row(BIG)['reset'], {'setting': 'BancResetNoItemWarp', 'idKey': 280, 'idXor2Key': 24})
        self.assertEqual(self.row(40)['reset'], {'setting': 'BancResetNoItemWarp', 'idKey': None, 'idXor2Key': None})
        self.assertEqual(self.data['resetTypesAllObjects'], [{'setting': 'BancResetNoItemWarp', 'resetType': 280, 'placements': 1}, {'setting': 'NoRespawn', 'resetType': 24, 'placements': 1}])

    def test_origins_are_separate_and_unknown_has_a_reason(self):
        self.assertEqual(self.kinds['Enemy_Bat']['origins'], ['placed'])
        self.assertEqual((self.kinds['Enemy_Egg']['origins'], self.kinds['Enemy_Egg']['summonedBy']), (['summoned'], ['Enemy_Bat']))
        self.assertEqual((self.kinds['Enemy_Crow']['origins'], self.kinds['Enemy_Crow']['spawnedBy']), (['manager'], ['Crow_Field', b.TOMBSTONE]))
        lost = self.kinds['Enemy_Lost']
        self.assertEqual((lost['origins'], lost['namedInEvents']), ([], ['Demo']))
        self.assertIn('1 other actors inherit', lost['unknownReason'])

    def test_only_the_referenced_defeat_counter_is_used(self):
        self.assertEqual((self.kinds['Enemy_Bat']['defeatCounter'], self.kinds['Enemy_Bat']['countsOnDeath']), ('Enemy_Bat', True))
        self.assertEqual((self.kinds['Enemy_Crow']['defeatCounter'], self.kinds['Enemy_Crow']['countsOnDeath']), (None, None))

    def test_summons_hold_enemies_only(self):
        self.assertEqual([(s['via'], s['slot'], s['child'], s['maxActors']) for s in self.data['summons']], [('shooter', None, 'Enemy_Egg', 1), ('holder', 'Egg', 'Enemy_Egg', 3)])

    def test_spawner_inheritance_keeps_zero_and_names_only_known_hashes(self):
        s = {x['name']: x for x in self.data['spawners']['settings']}
        self.assertEqual((s['Crow_Field']['actor'], s['Crow_Field']['parents']), ('Enemy_Crow', ['Crow']))
        self.assertEqual((s['Crow_Field']['values']['CreateActorCountMaxAtOnce'], s['Crow_Field']['values']['IntervalToCreateFrame']), (0, 0.0))
        self.assertEqual(s['Crow_Field']['values']['CreateType'], {'hash': 3044358277, 'name': 'Guay'})
        self.assertEqual(s['Crow_Field']['values']['GuayFlockLocationType'], {'hash': 7, 'name': None})
        self.assertFalse(s['Crow']['listedByAMap'])
        self.assertEqual(self.data['spawners']['maps'], [{'map': 'Empty', 'settings': []}, {'map': 'Field_Child', 'settings': ['Crow_Field']}])
        self.assertEqual(self.data['spawners']['forbidAreas'], [{'scene': 'Field_Child_Static', 'areas': 1}])

    def test_counters_list_linked_enemies_only(self):
        self.assertEqual(self.data['groups'], [{'id': '50', 'actor': 'Obj_EnemyCounter_A_01', 'scene': 'Field_Child_Static', 'room': None, 'enemies': [str(BIG)]}])
        self.assertEqual(self.data['counts']['otherObjectLinksToEnemies'], 1)

    def test_logic_files_give_names_not_conditions(self):
        self.assertEqual(self.kinds['Enemy_Bat']['namedInLogicOf'], ['Room_1.logic.module'])
        self.assertNotIn('Enemy_Unheard', self.kinds)

    def test_comparison_explains_every_vanilla_row(self):
        c = self.data['comparison']
        self.assertEqual((c['vanillaPlacements'], c['excludedExtraPlacements'], c['excludedCustomKinds']), (3, 1, 1))
        self.assertEqual((c['inPublicSceneList'], c['missingFromPublicSceneList'], c['missingButInGameFiles'], c['missingWithoutParamsOrLogic']), (1, 2, 1, 1))
        self.assertEqual(c['unmatched'], [{'id': '99', 'actor': 'Enemy_Bat', 'map': 'OtherName'}])
        self.assertEqual(c['mapNameDifferences'], [{'community': 'OtherName', 'gameFile': 'Field_Child', 'placements': 1}])
        self.assertEqual(c['kindsWithoutPublicStats'], [{'actor': 'Enemy_Bat', 'maxLife': 2}])
        self.assertEqual(c['respawnDisagreements'], [{'actor': 'Enemy_Bat', 'community': 'always_respawns', 'setting': 'BancResetNoItemWarp'}])
        self.assertIsNone(self.kinds['Enemy_Crow']['communityRespawn'])  # a custom record is never used

    def test_an_id_used_by_two_scene_files_is_reported_once(self):
        self.assertEqual(self.data['sharedIds'], [{'id': '40', 'scenes': ['Field_Adult_Static', 'Field_Child_Static']}])

    def test_output_is_deterministic_and_works_without_community_files(self):
        self.assertEqual(b.dump(self.data), b.dump(b.build(self.romfs, community())))
        self.assertEqual(json.loads(b.dump(self.data)), json.loads(json.dumps(self.data)))
        alone = b.build(self.romfs)
        self.assertIsNone(alone['comparison']); self.assertIsNone(alone['placements'][0]['community'])

    def test_another_build_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'RSDB').mkdir(); (Path(d) / 'RSDB' / 'ActorInfo.Product.110.rstbl.byml.zs').write_bytes(b'x')
            with mock.patch.object(sys, 'argv', ['x', '--romfs', d, '--out', str(Path(d) / 'o.json')]), self.assertRaises(SystemExit) as e: b.main()
        self.assertIn('110', str(e.exception))


class Published(unittest.TestCase):
    def test_counts_agree_with_the_rows(self):
        text = (Path(__file__).resolve().parents[1] / 'data' / 'enemy-spawns.json').read_text(encoding='utf-8')
        d = json.loads(text)
        self.assertEqual(d['counts']['placements'], len(d['placements']))
        self.assertEqual(d['comparison']['unmatched'], [])
        self.assertEqual(sum(r['community'] is not None for r in d['placements']), d['comparison']['matchedInGameFiles'])
        self.assertEqual(sum(s['placements'] for s in d['resetSettings']), len(d['placements']))
        self.assertNotRegex(text, r'[A-Z]:[\\/]|Users|_MQ')


if __name__ == '__main__': unittest.main()
