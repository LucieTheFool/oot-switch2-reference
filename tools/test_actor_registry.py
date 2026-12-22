"""Actor registry on made-up actors; no game data needed."""
import json, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_actor_registry as ar
from romfs import SHARED_PACK
from test_romfs_extract import make_byml

ACTOR = 'Actor/%s.engine__actor__ActorParam.bgyml'
LIFE, STATS = '?Component/LifeParam/%s.x.bgyml', '?Life/LifeParameters/%s.x.bgyml'


def actor(parent=None, **components):
    return {**({'$parent': f'Work/Actor/{parent}.engine__actor__ActorParam.gyml'} if parent else {}), 'Components': components}


class FakeRomfs:
    """Packs given as {actor: {path: parsed file}}; enough of romfs.Romfs for the builders."""
    def __init__(self, packs, shared=None, info=(), pouch=(), placed=()):
        enc = lambda files: {p: make_byml(v) for p, v in files.items()}
        self.packs = {f'Pack/Actor/{n}.pack.zs': enc(f) for n, f in packs.items()} | {SHARED_PACK: enc(shared or {})}
        self.tables = {'RSDB/GameActorInfo.Product.111.x': list(info), 'RSDB/PouchActorInfo.Product.111.x': list(pouch),
                       'Banc/Map_Static.bcett.byml.zs': {'Actors': [{'Gyaml': a} for a in placed]}}

    def files(self, folder, suffix=''):
        return sorted(f for f in [*self.packs, *self.tables] if f.startswith(folder) and f.endswith(suffix))

    def pack(self, f): return self.packs[f]
    def byml(self, f): return self.tables[f]


def sample():
    base = {ACTOR % 'Enemy_Base': actor(LifeRef=LIFE % 'Base', DropRef='?Drop/A.x.bgyml'), 'Component/LifeParam/Base.x.bgyml': {'LifeParameters': STATS % 'Base'},
            'Life/LifeParameters/Base.x.bgyml': {'MaxLife': 0}}
    child = {**base, ACTOR % 'Enemy_Child': actor('Enemy_Base', LifeRef=LIFE % 'Child', DropRef=''), 'Component/LifeParam/Child.x.bgyml': {}}
    info = [{'__RowId': f'Work/Actor/{n}.engine__actor__ActorParam.gyml', **r} for n, r in (('Enemy_Base', {'MaxLife': 0}), ('Enemy_Child', {'MaxLife': 100}), ('Land_Rock', {}))]
    return FakeRomfs({'Enemy_Base': base, 'Enemy_Child': child, 'Land_Rock': {ACTOR % 'Land_Rock': actor(ModelInfoRef='?M/A.x.bgyml')},
                      'Enemy_Bare': {ACTOR % 'Enemy_Bare': actor(LifeRef=LIFE % 'Gone')}}, info=info, placed=['Land_Rock', 'Land_Rock', 'Nobody'])


class Registry(unittest.TestCase):
    def setUp(self): self.actors, self.details, self.summary = ar.build(sample())

    def test_scenery_is_listed_without_detail(self):
        self.assertEqual(self.actors['Land_Rock'], {'parent': None, 'category': 'terrain', 'placed': 2, 'gameplay': []})
        self.assertNotIn('Land_Rock', self.details)

    def test_component_origin_and_override(self):
        d = self.details['Enemy_Child']
        self.assertEqual(d['parents'], ['Enemy_Base'])
        self.assertEqual(d['components'], {'LifeRef': {'file': 'Child', 'replaces': 'Enemy_Base'}})
        self.assertEqual(d['switchedOff'], ['DropRef'])   # an empty reference is "none", not "inherited"

    def test_zero_is_a_value_and_missing_is_not(self):
        self.assertEqual((self.details['Enemy_Base']['maxLife'], self.details['Enemy_Base']['maxLifeFrom']), (0, 'life-file'))
        self.assertEqual((self.details['Enemy_Child']['maxLife'], self.details['Enemy_Child']['maxLifeFrom']), (100, 'resource-database'))
        self.assertEqual((self.details['Enemy_Bare']['maxLife'], self.details['Enemy_Bare']['maxLifeFrom']), (None, None))

    def test_placed_actor_without_pack_is_reported(self):
        self.assertEqual(self.summary['placedWithoutPack'], ['Nobody'])

    def test_missing_parent_and_cycle_are_reported(self):
        packs = {'A': {ACTOR % 'A': actor('Gone')}, 'B': {ACTOR % 'B': actor('C'), ACTOR % 'C': actor('B')}}
        actors, _, s = ar.build(FakeRomfs(packs))
        self.assertEqual(actors, {})
        self.assertEqual([p['actor'] for p in s['problems']], ['A', 'B'])
        self.assertIn('cycle', s['problems'][1]['problem'])

    def test_parent_only_in_the_shared_pack(self):
        actors, d, _ = ar.build(FakeRomfs({'Item_X': {ACTOR % 'Item_X': actor('Shared')}}, {ACTOR % 'Shared': actor(PouchContentRef='?P/A.x.bgyml')}))
        self.assertEqual(d['Item_X']['components']['PouchContentRef'], {'file': 'A', 'from': 'Shared'})

    def test_comparison_counts_actors_not_entries(self):
        c = ar.compare(self.actors, self.details, {'_Global': {'category': 'Other'}, 'Enemy_Base': {'category': 'Enemies'}, 'Lost': {'category': 'Other'}})
        self.assertEqual((c['baselineEntries'], c['actorEntries'], c['inPacks'], c['missingHere'], c['notAnActor']), (3, 2, 1, ['Lost'], ['_Global']))

    def test_output_is_valid_json(self):
        self.assertEqual(json.loads(ar.dumps({'a': 1, 'big': {'x': {'y': 1}}, 'list': [{'z': 2}]}, ('big', 'list'))), {'a': 1, 'big': {'x': {'y': 1}}, 'list': [{'z': 2}]})


class Categories(unittest.TestCase):
    def test_by_name(self):
        for name, want in (('Enemy_DungeonBoss_X', 'boss'), ('Enemy_MiddleBoss_X', 'mid-boss'), ('Enemy_X', 'enemy'), ('Enemy_X_Dictionary', 'compendium'), ('Weapon_X', 'equipment'), ('Zed', 'other')):
            self.assertEqual(ar.category(name), want)
        self.assertEqual(ar.category('Zed', ['ShootableRef']), 'projectile')


if __name__ == '__main__': unittest.main()
