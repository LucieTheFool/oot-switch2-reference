"""Build data/boss-mechanics.json: one record per boss fight of 1.1.1, with phases, stun windows and completion.

Reads your own extracted 1.1.1 romfs folder and this reference's event graph and damage table. The list of fights and the
short descriptions below are ours; every number is read from the files, and every graph node named as evidence must exist
and be of the class we say, or the build stops.

  python tools/build_boss_mechanics.py --romfs <romfs> --community <folder with owner__repo copies> --out data/boss-mechanics.json

Output is deterministic: same inputs, same bytes.
"""
import argparse, json, re, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_combat_damage import game_strings, murmur3_32, name_hashes
from build_enemy_behaviour import BUILT, Actor, Game, Names, constant, enemy, life_checks, plain, stem
from build_enemy_spawns import BUILD_ID, dump, read_scenes
from romfs import romfs_from

E, D, M = 'Enemy_', 'Enemy_DungeonBoss_', 'Enemy_MiddleBoss_'
WINDOW = (('beforeFirstHit', 'ChanceTimeBeforeFirstDamage'), ('afterFirstHit', 'ChanceTimeAfterFirstDamage'),
          ('extra', 'AdditionalChanceTime'), ('extraIfDamageBelow', 'AdditionalChanceTimeUnuseDamage'), ('lateHitExtra', 'ConditionalAdditionalChanceTime'), ('lateHitWithin', 'ConditionalAddCTRemainTime'))
TIMERS = ('ChanceTimeBeforeFirstDamage', 'ChanceTimeAfterFirstDamage', 'AdditionalChanceTime', 'ConditionalAdditionalChanceTime')


def node(graph, i, cls, actor=None): return {'kind': 'node', 'graph': graph, 'node': i, 'class': cls, 'actor': actor}
def life(graph, i, actor=None): return {'kind': 'life', 'graph': graph, 'node': i, 'actor': actor}
def param(kind, field, actor=None): return {'kind': 'param', 'file': kind, 'field': field, 'actor': actor}
def start(field, actor=None): return {'kind': 'start', 'field': field, 'actor': actor}
def row(sequence, n, actor=None): return {'kind': 'row', 'sequence': sequence, 'row': n, 'actor': actor}
def picks(name, actor=None): return {'kind': 'list', 'attackList': name, 'actor': actor}
def phase(name, begins, basis, *evidence, does=None): return {'phase': name, 'begins': begins, 'basis': basis, 'does': does, 'evidence': evidence}


# basis: stated = condition and effect are both in the files; inferred = what the numbers or names mean is our reading.
FIGHTS = [
    {'id': 'gohma', 'name': 'Queen Gohma', 'kind': 'boss', 'main': [D + 'Gohma'], 'parts': {D + 'Gohma_Egg': 'egg, up to 3 held'}, 'rematch': 'Rematch_Gohma', 'phases': [
        phase('ground', 'start of the ground state', 'stated', node('DungeonBossGohma.brain.landbattle.module', 11, 'ExecuteBlackboardSetS32'), does='remembers its life on entering'),
        phase('back to the ceiling', 'life lost since it came down is not below CeilingModeChangeDamageAmount', 'stated', node('DungeonBossGohma.brain.landbattle.module', 27, 'SelectorMathLessS32'), param('DungeonBossGohmaParam', 'CeilingModeChangeDamageAmount'), does='sets the flag that makes it leave for the wall'),
    ], 'gaps': ['No phase depends on the life that is left; the cycle repeats.']},
    {'id': 'king-dodongo', 'name': 'King Dodongo', 'kind': 'boss', 'main': [D + 'Dodongo'], 'parts': {D + 'Dodongo_SpawnBabyDodongo': 'small Dodongo, up to 10 held'}, 'rematch': 'Rematch_Dodongo', 'phases': [
        phase('small Dodongos', 'life share against the HPRate rows of SpawnBabyDodongoParams', 'inferred', param('DungeonBossDodongoParam', 'SpawnBabyDodongoParams'), node('ExecuteDungeonBossDodongoSpawnBaby.module', 30, 'QueryDungeonBossDodongoGetBabySpawnNumFromLife'), does='number of small Dodongos after a roll, none in the first row'),
    ], 'gaps': ['Whether a row starts at or below its HPRate is decided by the program.']},
    {'id': 'barinade', 'name': 'Barinade', 'kind': 'boss', 'main': [D + 'Barinade'], 'parts': {D + 'Barinade_Jellyfish': 'jellyfish, two groups of up to 5', D + 'Barinade_Beam': 'beam'}, 'rematch': 'Rematch_Barinade', 'phases': [
        phase('first form', 'start', 'stated', row(D + 'Barinade_LandBattle', 3), start('RemainArmCount')),
        phase('second form', 'no arms left (RemainArmCount <= 0) and its action has ended or is not busy', 'inferred', node(D + 'Barinade.brain.root', 14, 'SelectorMathLessOrEqualS32'), node(D + 'Barinade.brain.root', 10, 'ExecuteBlackboardSetS32'), row(D + 'Barinade_LandBattle', 2)),
        phase('third form', 'no jellyfish of the first group left alive', 'stated', node(D + 'Barinade.brain.root', 19, 'SelectorMathLessOrEqualS32'), node(D + 'Barinade.brain.root', 11, 'ExecuteBlackboardSetS32'), row(D + 'Barinade_LandBattle', 1)),
        phase('final form', 'no jellyfish of the second group left alive', 'stated', node(D + 'Barinade.brain.root', 21, 'SelectorMathLessOrEqualS32'), node(D + 'Barinade.brain.root', 12, 'ExecuteBlackboardSetS32'), row(D + 'Barinade_LandBattle', 0)),
    ], 'gaps': ['Only the arms are weak points of the body before the final form; how the body is protected until then is in the damage code DungeonBossBarinade.']},
    {'id': 'phantom-ganon', 'name': 'Phantom Ganon', 'kind': 'boss', 'main': [D + 'PhantomGanon'], 'parts': {'Enemy_PhantomGanonHorse': 'horse'}, 'rematch': 'Rematch_PhantomGanon', 'phases': [
        phase('on the horse', 'counter DamageCountInLandBattle below 4; each hit in this part adds one', 'stated', node('PhantomGanon.action.interruptsmalldamage.module', 6, 'ExecuteBlackboardSetS32'), node(D + 'PhantomGanon_LandBattle.actionseq.root', 18, 'ExecuteBlackboardSetS32'), does='the first attack round sets the counter to at least 1, so three hits should reach 4'),
        phase('on foot, flying', 'counter is 4', 'stated', node('PhantomGanon.action.interruptsmalldamage.module', 10, 'SelectorMathLessOrEqualS32'), node('PhantomGanon.action.interruptsmalldamage.module', 9, 'OneShotRiderGetOff'), does='gets off the horse and starts the flying battle'),
        phase('second half', 'life share at or below SpecialAttackStartHealthRate', 'stated', life(D + 'PhantomGanon.utility.root', 35), life(D + 'Ganondorf_FlyingBattle.actionseq.root', 18), row(D + 'PhantomGanon_FlyingBattle', 0), does='the second attack list takes over'),
    ], 'gaps': ['EndLandBattleDamageCount is 3 but no graph reads it; the graphs use the fixed number 4.', 'The graph for the return of the light ball also asks for two life shares that this boss does not state.']},
    {'id': 'volvagia', 'name': 'Volvagia', 'kind': 'boss', 'main': [D + 'Volvagia'], 'parts': {}, 'rematch': 'Rematch_Volvagia', 'phases': [
        phase('holes', 'life against TwoSignLife and ThreeSignLife', 'inferred', param('DungeonBossVolvagiaParam', 'TwoSignLife'), param('DungeonBossVolvagiaParam', 'ThreeSignLife'), param('DungeonBossVolvagiaParam', 'FourSignLife'), node('DungeonBossVolvagia.action.appear.module', 19, 'QueryVolvagiaGetAppearSignNumFromCurrentLife'), does='number of holes that give a sign before it comes out'),
        phase('falling rocks', 'life against MinLifeBeforeFallRock', 'inferred', param('DungeonBossVolvagiaParam', 'MinLifeBeforeFallRock')),
        phase('final attack', 'life at or below FinalAttackLife', 'stated', life(D + 'Volvagia_LandBattle.actionseq.root', 34), param('DungeonBossVolvagiaParam', 'FinalAttackNum'), does='takes the branch of the last attack'),
    ], 'gaps': ['Which side of TwoSignLife and ThreeSignLife gives which number is decided by the program.', 'No graph we reach reads MinLifeBeforeFallRock.']},
    {'id': 'morpha', 'name': 'Morpha', 'kind': 'boss', 'main': [D + 'Morpha'], 'parts': {D + 'Morpha_Tentacle': 'tentacle, one main and up to 8 more'}, 'rematch': 'Rematch_Morpha', 'phases': [
        phase('first half', 'start', 'stated', param('MorphaParam', 'SubSummonNum')),
        phase('second half', 'life share at or below one half', 'stated', life(D + 'Morpha.utility.root', 3), node(D + 'Morpha.utility.root', 5, 'ExecuteBlackboardSetBool'), param('MorphaParam', 'HalfPhaseSubSummonNum'), does='sets the half phase, which many of its graphs read'),
    ], 'gaps': []},
    {'id': 'bongo-bongo', 'name': 'Bongo Bongo', 'kind': 'boss', 'main': [D + 'BongoBongo'], 'parts': {D + 'BongoBongo_LeftHand': 'left hand', D + 'BongoBongo_RightHand': 'right hand'}, 'rematch': 'Rematch_Bongobongo', 'phases': [
        phase('hand stunned', 'a hand is hit', 'inferred', node(D + 'BongoBongoHand.action.smallDamage.module', 16, 'ExecuteGenericCounter', D + 'BongoBongo_RightHand'), param('BongoBongoHandParam', 'DamageWaitTime', D + 'BongoBongo_RightHand'), does='the hand waits this many frames'),
        phase('body stunned', 'the stun action starts', 'stated', node(D + 'BongoBongo.action.smallDamage.module', 4, 'DungeonBossCommon.action.interruptchancetime.module'), does='runs the stun windows'),
    ], 'gaps': ['No life threshold is compared in its graphs, only full life (for a camera move) and the life of the body read by three hand attacks, whose use is in the program.', 'A public tool says bombs far from the eye are cancelled by code. The files name the damage code DungeonBossBongoBongo or none; this cannot be read here.']},
    {'id': 'twinrova', 'name': 'Twinrova', 'kind': 'boss', 'main': [D + 'Kotake', D + 'Koume', D + 'Twinrova'], 'parts': {}, 'helpers': {'Enemy_KotakeKoumeBattleManager': 'takes no damage; runs the turns of the two witches'}, 'rematch': 'Rematch_Twinrova', 'phases': [
        phase('two witches', 'start', 'stated', node('Enemy_KotakeKoumeBattleManager.root', 0, 'ExecuteKotakeKoumeBattleManagerAI', 'Enemy_KotakeKoumeBattleManager'), param('KotakeKoumeBattleManagerParam', 'IntervalFrame', 'Enemy_KotakeKoumeBattleManager'), does='each witch is hurt only by the beam of the other element'),
        phase('witches: movement lists', 'the life of the witch in the ranges 0-4, 4-8 and 8-12', 'stated', node('_LocalModule_6e286a07d782.module', 80, 'select-float', D + 'Kotake'), does='chooses the last, middle or first movement list'),
        phase('change', 'a witch has been beaten (DungeonBossKotake_IsDamagedDie)', 'stated', node(D + 'Kotake.utility.root', 8, 'BossCommon.StartEvent.module', D + 'Kotake'), does='plays the change scene once: a scripted change, not a second life bar of the same actor'),
        phase('Twinrova, full life', 'no condition: the row left when life is 100%', 'stated', row(D + 'Twinrova_LandBattle', 3, D + 'Twinrova'), picks(D + 'Twinrova_LandBattle', D + 'Twinrova'), param('DungeonBossTwinrovaParam', 'InverseElementAttackNum', D + 'Twinrova'), does='plain fire or ice shots from one place'),
        phase('Twinrova, hurt', 'life below 100%', 'stated', row(D + 'Twinrova_LandBattle', 2, D + 'Twinrova'), picks(D + 'Twinrova_LandBattle_Middle', D + 'Twinrova'), picks(D + 'Twinrova_LandBattle_Middle_FirstHalf_Move', D + 'Twinrova'), does='feints, flying to another place, rush attack'),
        phase('Twinrova, warping', 'life at or below 60%', 'stated', row(D + 'Twinrova_LandBattle', 1, D + 'Twinrova'), picks(D + 'Twinrova_LandBattle_Middle_SecondHalf_Move', D + 'Twinrova'), does='the movement list with warps'),
        phase('Twinrova, last part', 'life at or below 35%', 'stated', row(D + 'Twinrova_LandBattle', 0, D + 'Twinrova'), picks(D + 'Twinrova_LandBattle_Climax', D + 'Twinrova'), param('DungeonBossTwinrovaParam', 'ClimaxInverseElementAttackNum', D + 'Twinrova'), does='double feints; keeps the warps'),
    ], 'gaps': ['Which end of each witch range belongs to which list.', 'Inside two graphs a life share of one half chooses between flying and warping. We do not know when that branch is used.']},
    {'id': 'ganondorf', 'name': 'Ganondorf', 'kind': 'boss', 'main': [D + 'Ganondorf'], 'parts': {}, 'rematch': 'Rematch_Ganondorf', 'phases': [
        phase('first part', 'start', 'stated', row(D + 'Ganondorf_FlyingBattle', 1), picks(D + 'Ganondorf_FlyingBattle')),
        phase('strong return', 'life share at or below StrongParrySecondStartHpRate', 'inferred', life(D + 'Ganondorf.action.parry.module', 84), does='second stage of hitting the light ball back hard'),
        phase('second half', 'life share at or below SpecialAttackStartHealthRate', 'stated', life(D + 'Ganondorf.utility.root', 5), life(D + 'Ganondorf_FlyingBattle.actionseq.root', 18), picks(D + 'Ganondorf_FlyingBattle_SecoundHalf'), does='the second attack list takes over'),
        phase('attack variants', 'life share at or below 0.2', 'stated', life(D + 'Ganondorf.action.chargeattack.module', 75), life(D + 'Ganondorf.action.shockwavepunchattackall.module', 58), does='two attacks take another branch'),
        phase('final part', 'during a stun, life at or below the extra-window damage of that stun plus 2', 'stated', node(D + 'Ganondorf.action.chancetime.module', 3, 'SelectorMathLessOrEqualS32'), node(D + 'Ganondorf.action.chancetime.module', 4, 'QueryMathAddS32'), node(D + 'Ganondorf.action.chancetime.module', 6, 'ExecuteBlackboardSetBool'), does='marks the final phase; a stun after that uses the Final windows'),
    ], 'gaps': ['A third stage of the strong return is asked for, but its life share and its switch are not in the file.']},
    {'id': 'ganon', 'name': 'Ganon', 'kind': 'boss', 'main': [D + 'Ganon', D + 'Ganon_SecondHalfBattle'], 'parts': {}, 'rematch': 'Rematch_Ganon', 'phases': [
        phase('1: hands', 'start', 'stated', node(D + 'Ganon.brain.root', 75, 'select-int'), start('DungeonBossGanon_RightHandWeakPointLife'), start('DungeonBossGanon_LeftHandWeakPointLife'), does='sequence 0; ends when both hand weak points are broken'),
        phase('2: after the hands', 'both hands broken', 'stated', node(D + 'Ganon.brain.root', 84, 'QueryLogicalConjunction'), node(D + 'Ganon.brain.root', 83, 'ExecuteBlackboardSetS32'), start('DungeonBossGanon_ThirdEyeWeakPointLife'), does='sequence 1; the head weak point gets its own life'),
        phase('3: timed change', 'a counter of ForceSeqProgressCounter frames ends in sequence 1', 'stated', node(D + 'Ganon.brain.root', 81, 'select-bool'), node(D + 'Ganon.brain.root', 82, 'ExecuteBlackboardSetS32'), param('DungeonBossGanon', 'ForceSeqProgressCounter'), does='sequence 2'),
        phase('second actor', 'the first actor is beaten and the sword scene has played', 'stated', param('DungeonBossGanon', 'ForceSeqProgressCounter', D + 'Ganon_SecondHalfBattle'), does='the same fight goes on with another actor that has its own life'),
        phase('4: scripted hold', 'end of the steps of sequence 2', 'stated', node(D + 'Ganon.brain.root', 88, 'ExecuteBlackboardSetS32'), node(D + 'Ganon.brain.root', 33, 'BossCommon.StartEvent.module'), row(D + 'Ganon_LandBattle_SecondHalfBattle', 1), does='sequence 3: plays the scene in which he is held; not a life threshold'),
        phase('5: finish', 'he comes back from the scene in sequence 3', 'stated', node(D + 'Ganon.brain.root', 60, 'select-bool'), node(D + 'Ganon.brain.root', 90, 'ExecuteBlackboardSetS32'), does='sequence 4'),
    ], 'gaps': ['The largest life of the three weak points is read from fields the file leaves out. The start values of the blackboard are given instead.', 'Which sequence each of the two actors starts in.']},
    {'id': 'big-octo', 'name': 'Big Octo', 'kind': 'mini-boss', 'main': [M + 'BigOcto'], 'parts': {}, 'rematch': 'Rematch_BigOcto', 'done': ['flag:Get_StoneOfWater_BigOctoDefeat'], 'phases': [
        phase('more bubbles', 'life at or below HalfLifeDamageLand, checked when it lands after a hit', 'stated', life(M + 'BigOcto.action.interrupt_weakpoint.module', 69), param('BigOctoParam', 'DamageLandFrontNum'), param('BigOctoParam', 'DamageLandBackNum'), param('BigOctoParam', 'DamageLandFrontNumHalf'), param('BigOctoParam', 'DamageLandBackNumHalf'), does='bubbles in front and behind: the Half numbers replace the first two'),
    ], 'gaps': []},
    {'id': 'dark-link', 'name': 'Dark Link', 'kind': 'mini-boss', 'main': [M + 'DarkLink'], 'parts': {}, 'rematch': 'Rematch_DarkLink', 'done': ['flag:WaterTemple_DarkLink_Death', 'event:WaterTempleRoom22Clear'], 'phases': [
        phase('berserk', 'life share at or below BerserkModeStartLifeRate', 'stated', life(M + 'DarkLink.action.root', 93), node(M + 'DarkLink.action.root', 96, 'OneShotBSAChangeForm'), does='changes to the form Berserk with its own sequence; one way'),
    ], 'gaps': ["A class named OneShotDarkLinkSyncBattleTargetMaxLife runs in his graphs, so his life may follow Link's. The stored 12 is then only the start."]},
    {'id': 'flare-dancer', 'name': 'Flare Dancer', 'kind': 'mini-boss', 'main': [M + 'FlareDancer'], 'parts': {M + 'FlareDancer_FireBody': 'burning body it rides'}, 'rematch': 'Rematch_Flamedancer', 'done': ['flag:FireTemple_Room03_FlareDancerisDead', 'flag:FireTemple_Room24_FlareDancerisDead'], 'phases': [
        phase('inside the body', 'rides the burning body', 'stated', row('FlareDancer_RideFireBody_LandBattle', 0)),
        phase('core, until a third is lost', 'one third of the largest life is not more than the life lost since it left the body', 'stated', node('FlareDancer_Escape.actionseq.root', 15, 'QueryMathDivF32'), node('FlareDancer_Escape.actionseq.root', 17, 'QueryMathLessOrEqualF32'), node('FlareDancer.action.interruptsmallhit.module', 7, 'QueryMathLessOrEqualF32'), does='blocks more damage and goes back, so one round takes about a third'),
    ], 'gaps': ['Colour and phase number of the body come from the program (QueryFlareDancerCalcColorTypeAndPhase).']},
    {'id': 'poe-sisters', 'name': 'Meg and the Poe sisters', 'kind': 'mini-boss', 'main': [M + 'Poe_Meg'], 'parts': {M + 'Poe_Meg_Dummy': 'copy of Meg, up to 3'}, 'helpers': {'Enemy_Poe_Amy': 'sister, own fight', 'Enemy_Poe_Beth': 'sister, own fight', 'Enemy_Poe_Joelle': 'sister, own fight'}, 'rematch': 'Rematch_Meg', 'done': ['event:ForestTemple_SageOfForest_StartingElevator', 'flag:ForestTemple_DefeatMeg'], 'phases': [
        phase('steps by life', 'PhaseMaxNum times the share of life lost', 'stated', node(M + 'Poe_Meg_LandBattle.actionseq.root', 39, 'QueryMathSubF32'), node(M + 'Poe_Meg_LandBattle.actionseq.root', 35, 'QueryMathClampS32'), param('PoeSistersMegParam', 'PhaseMaxNum'), does='chooses the hint that gives the real Meg away and when she taunts'),
    ], 'gaps': ['PhaseMaxNum is left out of the file, so the number of steps is not known.']},
    {'id': 'gerudo-thieves', 'name': 'Gerudo Thieves', 'kind': 'mini-boss', 'main': [M + 'GerudoThief', M + 'GerudoThief_02', M + 'GerudoThief_03', M + 'GerudoThief_04'], 'parts': {}, 'rematch': 'Rematch_GerudoThief', 'done': [], 'phases': [
        phase('low life', 'life at or below RemainLifeToChangeAction', 'stated', life(M + 'GerudoThief.utility.root', 2), picks(M + 'GerudoThief_LandBattle_LowLifeStart'), does='uses the low-life list: runs in and does one large attack, or two in a row when the save number Enemy_MiddleBoss_GerudoThief_DefeatNum is 3'),
    ], 'gaps': ['RemainLifeToChangeAction is left out of the file.', 'Thief 03 has the setting that records its death switched off, and drops no key.']},
    {'id': 'iron-knuckle-nabooru', 'name': 'Iron Knuckle (Nabooru)', 'kind': 'mini-boss', 'main': [M + 'IronKnuckle_Nabooru'], 'parts': {}, 'rematch': 'Rematch_Naboru', 'done': ['flag:Enemy_MiddleBoss_IronKnuckle_Nabooru_BossDefeat'], 'phases': [],
     'gaps': ['No graph compares its life. A parameter ArmorBreakLife exists for Iron Knuckles but has no value in the file, so when the armour breaks is not known.']},
    {'id': 'lizalfos-pair', 'name': 'Lizalfos pair', 'kind': 'mini-boss', 'main': [M + 'Lizalfos'], 'parts': {}, 'rematch': 'Rematch_Lizalfos', 'done': ['flag:Gimmick_DefeatEnemy_Open_DodongoCave_01'], 'phases': [],
     'gaps': ['No phase by life. The two take turns by messages and attack permission.', 'The flag belongs to the reward of the first room (Gimmick_DodongoCavern_MiddleBoss01). We found none for the second.']},
    {'id': 'dead-hand', 'name': 'Dead Hand', 'kind': 'mini-boss', 'main': ['Enemy_DeadHand'], 'parts': {}, 'helpers': {'Enemy_DeadHand_Hand': 'hand, up to 6 held'}, 'rematch': 'Rematch_DeadHand', 'done': ['flag:ShadowTemple_Level_Room_B1F_D_Defeat_DeadHand', 'flag:BottomOfTheWell_Level_Room_06_Boss_Defeat'], 'phases': [
        phase('unhurt or hurt', 'life at 100% or below', 'stated', picks('Enemy_DeadHand_LandBattle_Crouch'), does='two choices with the same steps but other conditions'),
    ], 'gaps': ['The file calls it an ordinary enemy. We list it because it has a room of its own, hands and a rematch.']},
]
# Rematch arenas whose enemy is an ordinary one: no fight record, listed so nothing is lost.
ORDINARY_ARENAS = ('Dinolfos', 'IronKnuckleBlack', 'IronKnuckleWhite', 'Stalfos', 'StalfosWeak', 'Wolfos', 'WolfosWhite')

CLAIMS = [
    {'claim': 'Twinrova: 385 frames if not hit, 130 from the first hit', 'fight': 'twinrova', 'check': (D + 'Twinrova', 'Default', {'beforeFirstHit': 385, 'afterFirstHit': 130}), 'note': 'Both are in the files. But 385 is only the first window: by the graph the 130 frames follow without a hit too, and then 120 more when less than 12 damage was done, so 635 in all if she is never hit.'},
    {'claim': 'unnamed boss: 105, then 196, then 180 more under 12 damage', 'fight': 'bongo-bongo', 'check': (D + 'BongoBongo', 'Default', {'beforeFirstHit': 105, 'afterFirstHit': 196, 'extra': 180, 'extraIfDamageBelow': 12}), 'note': 'The four numbers together fit Bongo Bongo and no other boss.'},
]
RULES = [
    ('Twinrova changes behaviour at 60% and 35% life', 'reproduced', 'Also at less than 100%. Conditions of the sequence, rows 0 to 2.'),
    ('full life: throws the opposite element after the absorbed one', 'partly', 'The graph reads the shield state and allows one attack of the other element (InverseElementAttackNum 1). The meaning of the shield states is not named.'),
    ('from the first hit on, the first shot is always a feint', 'reproduced', 'Only the feint choices may be first. Later both kinds are possible, and a feint that was not picked gains weight 2.'),
    ('60%: warps instead of flying, first move is a warp', 'reproduced', 'In the movement list only one warp choice has a weight when the list starts.'),
    ('first move above 60% is a rush', 'reproduced', 'The rush choice is the only one with a weight at the start. It also needs fewer than 2 attacks in a row and Link not under the field.'),
    ('never rushes twice in a row', 'reproduced', 'The choice is marked as not twice in a row.'),
    ('35%: up to two extra feints, the first shot always feints', 'partly', 'The first choice is always from the 2Feint entries, later 1Feint or 2Feint, and plain shots start at weight 0. How often 2Feint feints is in the animation.'),
    ('will not move to a spot within 7 m of Link', 'not reproduced', 'The place is chosen by a program class (QueryTwinrovaSelectMoveTargetPos) that gets no distance from the graph.'),
]


# ---- evidence

def table_value(actor, kind, field):
    for ref in actor.table.values():
        if re.search(rf'game__enemy__{kind}\.', ref or ''):
            got = actor.file(ref)
            if got is not None: return (plain(got[field]), None) if field in got else (None, 'the file leaves it out')
    raise SystemExit(f'{actor.name} has no parameter file {kind}')


def blackboard_start(actor, field):
    """The value a blackboard entry has when the actor is made. The game may change it at any time after that."""
    for ref in (actor.get('BlackboardRef') or {}).get('BlackboardParamTables') or []:
        for kind, rows in sorted((actor.file(ref) or {}).items()):
            if not re.match(r'BlackboardParam\w+Array$', kind): continue
            for p in rows or []:
                if p.get('BBKey') == field: return plain(p.get('InitVal'))
    raise SystemExit(f'{actor.name} has no blackboard value {field}')


def prove(e, default, actors, graphs, tables):
    a = e.get('actor') or default
    out = {'actor': a, **{k: v for k, v in e.items() if k not in ('actor', 'kind') and v is not None}}
    if e['kind'] in ('node', 'life'):
        if e['graph'] not in graphs[a]: raise SystemExit(f"{a} does not reach {e['graph']}")
        nodes = graphs[a][e['graph']][1]['nodes']
        n = nodes[e['node']]
        cls = n['name'] or n['type']
        if e['kind'] == 'node' and cls != e['class']: raise SystemExit(f"{e['graph']} node {e['node']} is {cls}, not {e['class']}")
        out['class'] = cls
        if e['kind'] == 'life':
            hit = next((c for c in life_checks(actors[a], e['graph'], graphs[a][e['graph']][1]) if c['node'] == e['node']), None)
            if hit is None: raise SystemExit(f"{e['graph']} node {e['node']} does not compare life")
            out.update({k: hit[k] for k in ('reads', 'is', 'than', 'thanFrom', 'unknownReason') if k in hit})
    elif e['kind'] == 'param':
        value, why = table_value(actors[a], e['file'], e['field'])
        out['value'] = value
        if why: out['unknownReason'] = why
    elif e['kind'] == 'start': out = {'actor': a, 'startValueOf': e['field'], 'value': blackboard_start(actors[a], e['field'])}
    elif e['kind'] == 'row':
        rows = tables['sequences'][e['sequence']]['rows']
        out.update(graph=rows[e['row']]['graph'], when=rows[e['row']]['when'])
    elif e['kind'] == 'list' and e['attackList'] not in tables['attackLists']: raise SystemExit(f"no attack list {e['attackList']}")
    return out


def check_rules(tables):
    """The attack lists behind the Twinrova rules marked as reproduced; the build stops when one no longer holds."""
    first = lambda key: [r['steps'][0]['do'] if len(r['steps']) == 1 else [s['do'] for s in r['steps']] for r in tables['attackLists'][D + 'Twinrova_LandBattle_' + key] if r['canBeFirst'] and r['weight']]
    rush = next(r for r in tables['attackLists'][D + 'Twinrova_LandBattle_Middle_FirstHalf_Move'] if r['weight'])
    ok = (first('Middle') == ['RangedAttack:1FeintFire', 'RangedAttack:1FeintIce'] and first('Climax') == ['RangedAttack:2FeintFire', 'RangedAttack:2FeintIce']
          and first('Middle_FirstHalf_Move') == [['RushAttack', 'Stop:AfterRush']] and rush['notTwiceInARow'] and first('Middle_SecondHalf_Move') == ['Warp'])
    if not ok: raise SystemExit('the Twinrova attack lists no longer support the rules')


# ---- stun windows

def windows(actor, graphs, name):
    """The stun windows of a boss: numbers from its common parameter file, and which graphs run them.

    readIn: graphs that ask for a key and count down one of its times. Without that the numbers exist but we saw no use."""
    ref = next((r for r in actor.table.values() if 'DungeonBossCommonParam.' in (r or '')), None)
    data = actor.file(ref) if ref else None
    if not data: return None, {}
    timers, callers = {}, defaultdict(set)
    for g in sorted(graphs):
        nodes = graphs[g][1]['nodes']
        if not any(n['name'] == 'QueryBossCommonGetChanceTimeParam' for n in nodes): continue
        used = {c['blackboard'] for n in nodes if n['name'] == 'ExecuteGenericCounter' for c in [constant(n, 'BaseFrameTime')] if c and c.get('blackboard') in TIMERS}
        timers[g] = [k for k, f in WINDOW if f in used]
        for n in nodes:
            k = constant(n, 'Key') if n['name'] == 'QueryBossCommonGetChanceTimeParam' else None
            if k and not k.get('blackboard') and k.get('value'): callers[k['value']].add(g)
    for g in sorted(graphs):
        for n in graphs[g][1]['nodes']:
            k = constant(n, 'ChanceTimeParamKey')
            if k and not k.get('blackboard'): callers[k.get('value') or 'Default'].add(g)
    out = []
    for key, v in sorted((data.get('ChanceTimeParameters') or {}).items()):
        w = {'key': key, **{k: plain(v.get(f)) for k, f in WINDOW}}
        kinds = [name(v[f]) for f in ('ConditionalAdditionalDamageType', 'ConditionalAddDamageElement') if v.get(f)]
        w['lateHitBy'] = sorted(set(map(str, kinds)))
        w['calledIn'] = sorted(callers.get(key, ()))
        out.append(w)
    return {'windows': out, 'countedIn': {g: t for g, t in timers.items() if t}}, data.get('EventStartParameters') or {}


# ---- events, flags and places

def load(name): return json.loads((Path(__file__).resolve().parent.parent / 'data' / name).read_text(encoding='utf-8'))


class Events:
    def __init__(self, edges):
        self.nodes, self.kinds = edges['nodes'], edges['kinds']
        self.out, self.into = defaultdict(list), set()
        for r in edges['edges']:
            if r[2] is None: continue
            self.out[self.nodes[r[0]]].append((self.kinds[r[1]], self.nodes[r[2]], (r[5] or {}).get('value') if len(r) > 5 else None))
            self.into.add((self.kinds[r[1]], self.nodes[r[2]]))

    def sets(self, event):
        """Flags and quest steps an event sets on any of its branches, following its own charts but not the shared rematch and camera helpers."""
        todo, seen, got = ['event:' + event], set(), set()
        while todo:
            n = todo.pop()
            if n in seen: continue
            seen.add(n)
            for kind, to, value in self.out.get(n, ()):
                if kind == 'sets': got.add(to if value is None else f'{to} = {json.dumps(value)}')
                elif kind == 'calls' and not re.match(r'entry:(SubEvent_AllBossBattle|Common_|DreamBossStage)', to): todo.append(to)
        return sorted(got)


def build(romfs, community=None):
    game, edges, damage = Game(romfs), Events(load('event-graph-edges.json')), load('combat-damage.json')
    wanted = sorted({a for f in FIGHTS for a in [*f['main'], *f['parts'], *f.get('helpers', {})]})
    actors = {a: Actor(game, a) for a in wanted}
    probe = Names()
    for a in wanted:
        _, g = enemy(actors[a], probe, {'sequences': {}, 'attackLists': {}, 'deathTables': {}})
        windows(actors[a], g, probe)
    known = {murmur3_32(w): (w, 'built') for w in BUILT}
    known.update(name_hashes(probe.wanted, game_strings(romfs)))
    name, tables, graphs, rows = Names(known), {'sequences': {}, 'attackLists': {}, 'deathTables': {}}, {}, {}
    for a in wanted: rows[a], graphs[a] = enemy(actors[a], name, tables)
    places = defaultdict(list)
    for p in read_scenes(romfs)['enemies']:
        if p['actor'] in actors: places[p['actor']].append(p)
    fights, all_windows = [], {}
    for f in FIGHTS:
        who, events = [], []
        for a in f['main']:
            target = damage['targets'].get(a) or {}
            profile = damage['damageProfiles'].get(target.get('profile') or '') or {}
            w, ev = windows(actors[a], graphs[a], name)
            all_windows[a] = w
            for k, v in sorted(ev.items()):
                if v.get('EventName'): events.append({'actor': a, 'when': k, 'event': stem(v['EventName']), **({'rematchEvent': stem(v['EventNameInDreamWorld'])} if v.get('EventNameInDreamWorld') else {}), 'sets': edges.sets(stem(v['EventName']))})
            who.append({'actor': a, 'class': rows[a].get('class'), 'maxLife': target.get('maxLife'), 'defeatCounter': (rows[a].get('death') or {}).get('counter'),
                        'weakPoints': sorted({p['bone'] for p in profile.get('weakPoints', [])}), 'damageProfile': target.get('profile'), 'damageExceptions': len(profile.get('exceptions', [])),
                        'damageCode': profile.get('damageCode'), 'stun': w})
        spots = [{'actor': p['actor'], 'scene': p['scene'], 'id': str(p['id']), **({'deathFlag': p['params']['BoolGameDataRecordingDeath']} if p['params'].get('BoolGameDataRecordingDeath') else {})} for a in f['main'] for p in places[a]]
        story = [s for s in spots if not s['scene'].endswith('Stage_Static')]
        rematch = [s for s in spots if s['scene'].endswith('Stage_Static')]
        for d in f.get('done', []):
            if not {('sets', d), ('plays', d)} & edges.into: raise SystemExit(f'nothing in the event graph sets or plays {d}')
        entry = 'entry:DreamBossStage/' + f['rematch']
        if entry not in edges.nodes: raise SystemExit(f'no {entry}')
        fights.append({'id': f['id'], 'name': f['name'], 'kind': f['kind'], 'actors': who,
                       'parts': [{'actor': a, 'role': r, 'maxLife': (damage['targets'].get(a) or {}).get('maxLife')} for a, r in f['parts'].items()],
                       'helpers': [{'actor': a, 'role': r, 'maxLife': (damage['targets'].get(a) or {}).get('maxLife')} for a, r in f.get('helpers', {}).items()],
                       'story': story, 'rematch': {'entry': entry[6:], 'placed': rematch}, 'events': events, 'doneWhen': f.get('done', []),
                       'phases': [{**{k: v for k, v in p.items() if k != 'evidence'}, 'evidence': [prove(e, f['main'][0], actors, graphs, tables) for e in p['evidence']]} for p in f['phases']],
                       'gaps': f['gaps']})
    claims = []
    for c in CLAIMS:
        a, key, want = c['check']
        same = lambda w: all(w[k] == v for k, v in want.items())
        fits = sorted(b for b, x in all_windows.items() if x and any(same(w) for w in x['windows']))
        got = next(w for w in all_windows[a]['windows'] if w['key'] == key)
        claims.append({'claim': c['claim'], 'result': 'reproduced' if same(got) else 'not reproduced', 'fight': c['fight'], 'actorsWithTheseNumbers': fits, 'note': c['note']})
    check_rules(tables)
    claims += [{'claim': c, 'result': r, 'fight': 'twinrova', 'actorsWithTheseNumbers': None, 'note': n} for c, r, n in RULES]
    covered = {a: f['id'] for f in FIGHTS for a in [*f['main'], *f['parts']]}
    listed = None
    if community:
        stats = json.loads((Path(community) / 'tustin2121__OoT26-docs/src/data/1.0.0/actor_stats.json').read_text(encoding='utf-8'))
        bosses = sorted(a for a, v in stats.get('actors', stats).items() if v.get('category') == 'Bosses')
        listed = {'bossRecords': len(bosses), 'inAFight': {a: covered[a] for a in bosses if a in covered}, 'withoutFight': [a for a in bosses if a not in covered], 'fightActorsNotListedThere': sorted(set(covered) - set(bosses))}
    counts = {'fights': len(fights), 'bosses': sum(f['kind'] == 'boss' for f in fights), 'miniBosses': sum(f['kind'] == 'mini-boss' for f in fights), 'mainActors': sum(len(f['actors']) for f in fights),
              'phases': sum(len(f['phases']) for f in fights), 'phasesStated': sum(p['basis'] == 'stated' for f in fights for p in f['phases']), 'fightsWithoutPhases': [f['id'] for f in fights if not f['phases']],
              'stunSets': sum(len(a['stun']['windows']) for f in fights for a in f['actors'] if a['stun']), 'ordinaryEnemyArenas': len(ORDINARY_ARENAS)}
    return {'build': '1.1.1', 'buildId': BUILD_ID, 'confidence': 'likely',
            'method': 'Numbers, conditions and events read from a local 1.1.1 romfs; the list of fights and the descriptions are ours. Not checked in the running game.',
            'sources': [{'project': 'tustin2121/OoT26-docs', 'commit': '4466f1a18c955d4e9af4e2b178c8b798f6464495', 'path': p, 'usedFor': u} for p, u in (('docs/info/mechanics/boss-ai.mdx', 'claims that were checked'), ('src/data/1.0.0/actor_stats.json', 'the 32 records in its boss category'))],
            'stunRule': 'The graphs run the windows one after another: window 1 until the first hit or its end, then window 2 in either case. Window 3 follows only while the damage done in this stun is below extraIfDamageBelow. No graph restarts a window on later hits. lateHitExtra: by the field names, a hit by lateHitBy in the last lateHitWithin frames adds that many more. null: the file leaves the value out.',
            'counts': counts, 'claims': claims, 'communityBossRecords': listed, 'ordinaryEnemyArenas': [a + 'Stage' for a in ORDINARY_ARENAS], 'fights': fights}


def main(argv=None):
    ap = argparse.ArgumentParser(description='Build data/boss-mechanics.json from your own romfs.')
    ap.add_argument('--romfs'); ap.add_argument('--community', help='folder with owner__repo copies of the pinned community files'); ap.add_argument('--out', default='data/boss-mechanics.json')
    a = ap.parse_args(argv)
    data = build(romfs_from(a.romfs), a.community)
    Path(a.out).write_text(dump(data), encoding='utf-8', newline='\n')
    print(json.dumps(data['counts'], indent=1)); print(json.dumps(data['claims'][:2], indent=1)); print(json.dumps(data['communityBossRecords'], indent=1))


if __name__ == '__main__': main()
