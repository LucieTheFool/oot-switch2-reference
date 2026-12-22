"""Combat damage reader and the damage sum, on made-up numbers; no game data needed."""
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_combat_damage as cd
from romfs import UInt
from save_diff import murmur3_32
from test_actor_registry import ACTOR, FakeRomfs, actor

H = lambda s: UInt(murmur3_32(s))


def target(rates=None, exceptions=(), code=None): return {'rates': rates if rates is not None else {'Arrow': 1, 'Bomb': 0}, 'exceptions': list(exceptions), 'damageCode': code}


class Sum(unittest.TestCase):
    def check(self, got, status, damage): self.assertEqual((got['status'], got['damage']), (status, damage))

    def test_normal_and_immune(self):
        self.check(cd.outcome(2, 2, 'Arrow', target()), 'normal', 4)
        self.check(cd.outcome(2, 2, 'Bomb', target()), 'immune', 0)
        self.check(cd.outcome(0, 1, 'Arrow', target()), 'normal', 0)   # a base of zero is not an immunity

    def test_unknown_stays_unknown(self):
        for args in ((None, 1, 'Arrow', target()), (2, None, 'Arrow', target()), (2, 1, 'Gust', target()), (2, 1, 'Arrow', {'rates': None})):
            self.check(cd.outcome(*args), 'unresolved', None)

    def test_rules(self):
        light = [{'damageTypes': ['Arrow'], 'elements': ['Light']}]
        self.check(cd.outcome(2, 1, 'Arrow', target(exceptions=[{'rule': 'add', 'add': 12, 'when': light}]), ['Light']), 'exception', 14)
        self.check(cd.outcome(2, 1, 'Arrow', target(exceptions=[{'rule': 'multiply', 'rate': 100, 'when': light}]), ['Light']), 'exception', 200)
        self.check(cd.outcome(2, 1, 'Arrow', target(exceptions=[{'rule': 'no-damage', 'when': light}]), ['Light']), 'exception', 0)
        self.check(cd.outcome(2, 1, 'Arrow', target(exceptions=[{'rule': 'no-damage', 'when': light}]), ['Fire']), 'normal', 2)

    def test_only_these_damage_needs_one_whole_condition(self):
        t = target({'Beam': 1, 'Bomb': 1}, [{'rule': 'only-these-damage', 'when': [{'damageTypes': ['Beam'], 'elements': ['Fire']}, {'damageTypes': ['Bomb']}]}])
        self.check(cd.outcome(4, 1, 'Beam', t, ['Fire']), 'normal', 4)
        self.check(cd.outcome(4, 1, 'Beam', t, ['Frozen']), 'exception', 0)
        self.check(cd.outcome(4, 1, 'Bomb', t), 'normal', 4)

    def test_damage_code_and_unknown_rules_are_unresolved(self):
        self.check(cd.outcome(2, 1, 'Arrow', target(code='Boss')), 'unresolved', 2)
        self.check(cd.outcome(2, 1, 'Arrow', target(exceptions=[{'rule': 'unknown', 'when': [{'elements': ['Fire']}]}]), ['Fire']), 'unresolved', 2)
        self.check(cd.outcome(2, 1, 'Arrow', target(exceptions=[{'rule': 'no-damage', 'when': [{'lastUserAffiliations': ['None']}]}])), 'unresolved', 2)


class Hashes(unittest.TestCase):
    def test_sources_in_order(self):
        wanted = {murmur3_32(s) for s in ('Arrow', 'Sweep', 'SubPunch', 'Nowhere')}
        got = cd.name_hashes(wanted, {'Arrow', 'ExecuteSweepOut'}, {'SubPunch', 'Arrow'})
        self.assertEqual({n: s for n, s in got.values()}, {'Arrow': 'game', 'Sweep': 'game-part', 'SubPunch': 'community'})
        self.assertNotIn(murmur3_32('Nowhere'), got)

    def test_no_invented_combinations(self):
        self.assertEqual(cd.name_hashes({murmur3_32('FireArrow')}, {'Fire', 'Arrow'}), {})


class Read(unittest.TestCase):
    def setUp(self):
        rule = {'Rule': UInt(3355902107), 'Rule_AddDamageAmount': 5, 'Elements': [{'DamageTypes': [H('Arrow')], 'DamageElements': [], 'Affiliations': []}]}
        profile = {'DamageCalculatorExtensionType': H('None'), 'GuardCalculatorExtensionType': H('Mystery'),
                   'ExternalDamageParameters': {'DamageRates': {H('Arrow'): 1.0, H('Bomb'): 0.0}, 'ExternalDamageExceptionDefines': [rule]}}
        attack = {'BaseAttackPower': 2, 'AttackParams': [{'AttackType': H('Default'), 'DamageType': H('Arrow'), 'DamageMultiplier': 1.5, 'AttackIdentifierHash': UInt(3911192473)}]}
        dart = {'BaseAttackPower': 0, 'AttackParams': [{'DamageType': H('Arrow'), 'DamageMultiplier': 2.0}]}
        gpt = lambda ref: {'Components': {'gamebalance_AttackParam': ref}}
        self.romfs = FakeRomfs({
            'Enemy_A': {ACTOR % 'Enemy_A': actor(LifeRef='?L/A.x.bgyml', GameParameterTableRef='?G/A.x.bgyml'), 'L/A.x.bgyml': {'DamageParameters': '?D/A.x.bgyml', 'LifeParameters': '?S/A.x.bgyml'},
                        'S/A.x.bgyml': {'MaxLife': 7}, 'D/A.x.bgyml': profile, 'G/A.x.bgyml': gpt('?T/A.x.bgyml'), 'T/A.x.bgyml': attack},
            'Dart': {ACTOR % 'Dart': actor(GameParameterTableRef='?G/D.x.bgyml'), 'G/D.x.bgyml': gpt('?T/D.x.bgyml'), 'T/D.x.bgyml': dart},
            'Bow': {ACTOR % 'Bow': actor(BowRef='?B/B.x.bgyml'), 'B/B.x.bgyml': {'BaseAttack': 2, 'ShootableActor': '?Actor/Dart.engine__actor__ActorParam.bgyml'}},
            'Npc_B': {ACTOR % 'Npc_B': actor(LifeRef='?L/B.x.bgyml'), 'L/B.x.bgyml': {}}})
        name = cd.Names()
        name.known = {murmur3_32(s): (s, 'game') for s in ('Arrow', 'Bomb', 'None', 'Default')}
        self.data, self.problems = cd.read(self.romfs, name)

    def test_target_and_profile(self):
        self.assertEqual(self.data['targets']['Enemy_A'], {'maxLife': 7, 'maxLifeFrom': 'life-file', 'profile': 'A', 'startsInvincible': None, 'damagedWhileInvincible': None})
        p = self.data['damageProfiles']['A']
        self.assertEqual(p['rates'], {'Arrow': 1, 'Bomb': 0})
        self.assertIsNone(p['damageCode'])
        self.assertEqual(p['guardCode'], f"#{murmur3_32('Mystery')}")
        self.assertEqual(p['exceptions'], [{'rule': 'add', 'ruleHash': 3355902107, 'when': [{'damageTypes': ['Arrow']}], 'add': 5}])

    def test_no_profile_is_null_not_normal(self):
        t = self.data['targets']['Npc_B']
        self.assertEqual((t['maxLife'], t['profile']), (None, None))

    def test_attack_with_and_without_its_own_base(self):
        a = self.data['attackSets']['A']
        self.assertEqual((a['usedBy'], a['base'], a['attacks'][0]['damage'], a['attacks'][0]['label']), (['Enemy_A'], 2, 3, 'jump attack'))
        self.assertIsNone(self.data['attackSets']['D']['attacks'][0]['damage'])   # the bow supplies the base

    def test_public_table_comparison(self):
        text = '== Enemy_A, Gone\n\nHEALTH: 7\n\nDAMAGE IT TAKES (multiplier):\n  immune (x0): Bomb\n  normal (x1): Arrow\n\nITS ATTACKS (x):\n  attack   type\n  - Default    Arrow   2\n'
        c = cd.compare(cd.parse_tables(text), {**self.data, 'publicSpelling': {}})
        self.assertEqual((c['notHere'], c['healthCompared'], c['healthDifferent'], c['ratesCompared'], c['ratesDifferent'], c['attackListsCompared'], c['attackListsDifferent']), (['Gone'], 1, [], 2, [], 1, []))
        self.assertEqual(c['actorsWithRulesNotShownThere'], ['Enemy_A'])


class Link(unittest.TestCase):
    def test_link_damage_uses_slot_type_and_projectile(self):
        att = lambda slot, kind, m, label=None, attack=None: {'attack': attack, 'slot': slot, 'damageType': kind, 'multiplier': m, 'label': label, 'elements': []}
        sets = {'P': {'usedBy': ['Player_Child'], 'attacks': [att('Weapon', 'SmallWeapon', 1), att('Weapon', 'SmallWeapon', 2, 'jump attack'), att('Weapon', 'LargeWeapon', 9)]},
                'N': {'usedBy': ['Dart'], 'attacks': [att('Weapon', 'Arrow', 2, attack='IceArrow')]}}
        w = {'Weapon_Sword_Kokiri': {'type': 'SmallSword', 'baseAttack': 3, 'shoots': None}, 'Weapon_Range_Bow': {'type': None, 'baseAttack': 2, 'shoots': 'Dart'}}
        self.assertEqual([(r['weapon'], r['use'], r['damage']) for r in cd.link_damage(w, sets)], [('Weapon_Sword_Kokiri', 'hit', 3), ('Weapon_Sword_Kokiri', 'jump attack', 6), ('Weapon_Range_Bow', 'IceArrow', 4)])


if __name__ == '__main__': unittest.main()
