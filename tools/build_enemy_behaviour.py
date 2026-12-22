"""Build data/enemy-behaviour.json: how the enemies of 1.1.1 notice, move, choose attacks and die, as far as files say.

Reads your own extracted 1.1.1 romfs folder (actor packs, the shared packs and the AI graphs). The result holds
parameters, conditions and the names and node numbers of graphs, never a graph.

  python tools/build_enemy_behaviour.py --romfs <romfs> --community <folder with owner__repo copies> --out data/enemy-behaviour.json

Output is deterministic: same inputs, same bytes.
"""
import argparse, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ainb
from build_combat_damage import game_strings, murmur3_32, name_hashes
from build_enemy_spawns import BUILD_ID, dump
from romfs import SHARED_PACK, Params, file_path, romfs_from

AI_PACK = 'Pack/AI.Global.Product.111.pack.zs'
DEATH = 'System/CombinationDataTableData'
LOOSE = ('BSA', 'Game/BSA', 'Life', 'Reaction', 'Chemical', DEATH)
COMPARE = {'LessThan': '<', 'LessThanOrEqualTo': '<=', 'GreaterThanOrEqualTo': '>=', 'GreaterThan': '>', 'Equal': '=', 'NotEqual': '!='}
# Words not found as they stand in the game files. They were put together from ordinary words and kept because they
# hash exactly to a value used in a field where that word makes sense. A chance match is unlikely, not impossible.
BUILT = (*COMPARE, 'IsTrue', 'IsFalse', 'UseConditions', 'DoNextAction', 'SuccessEnd', 'SkipOnFailure', 'AlwaysSuccess', 'NormalEnemy',
         'RequestDelete', 'RequestSleep', 'RequestFadeOutDelete', 'MiniBoss', 'OutOfSphere', 'OutOfCylinder', 'BattlingAlly')
SKIP = ('DefineNameHash', 'BlackboardParamTable', '$type', 'LabelHash')
# Topic: the node classes that show it. A class name says what the developers called it, not that the game reaches it.
TOPICS = {
    'reads life': r'^Query(ActorLife|GetLife|LifeGetLifeByActor|BongoBongoParentLife|FlareDancerCalcColorTypeAndPhase|VolvagiaGetAppearSignNumFromCurrentLife|DungeonBossDodongoGetBabySpawnNumFromLife)$',
    'asks for its own death': r'RequestDeath$',
    'deletes itself': r'^OneShotGenericDeleteThisActor$',
    'puts itself to sleep': r'^OneShotActorSleepThis$',
    'shoots or spawns': r'^(OneShotShooterShoot|OneShotShooterShootShockwave|ExecuteBigOcto\w*Shoot)$',
    'wakes a held actor': r'^OneShotActorHolderTryCancelSleepActor$|CancelSleepActorHolder|MorphaSpinTentacleCancelSleep',
    'talks to allies': r'EnemyCoop\w*Message|GroupBattle\w*(Message|Client)|^SelectorGroupBattleAttackPermission$',
    'waits for a turn to attack': r'MeleeBattlePermission|GroupBattleAttackPermission|IsForbidAttackPermission',
    'lens of truth': r'^Query\w*GlassTruth',
    'mask': r'EquippedSkullMask|KeeseTargetEquipped',
    'song of storms': r'SongOfTheStorm',
    'mirror shield': r'MirrorShield',
    'save flag': r'(Query(Get)?|OneShotSet|OneShotAdd)(NonStruct)?GameData(Bool|Int|String64|Vector3|IntHashCalculated)$|^Query(GetNonStruct|Get)GameData(Bool|Int)$',
    'door or room logic': r'^ExecuteLogicSet|^QueryLogicGet|LogicInput',
}


def stem(path): return path.rsplit('/', 1)[-1].split('.')[0] if path else None


def graph_name(path):
    """'Work/AI/Root/X.brain.root.ain' -> 'X.brain.root' (how packs and calls name the file)."""
    name = path.rsplit('/', 1)[-1]
    return re.sub(r'\.ainb?$', '', name)


def plain(v):
    if isinstance(v, bool) or v is None or isinstance(v, str): return v
    if isinstance(v, float): return int(v) if v == int(v) else round(float(v), 4)
    if isinstance(v, int): return int(v)
    if isinstance(v, dict): return {str(k): plain(x) for k, x in v.items()}
    return [plain(x) for x in v]


class Names:
    """Turns a 32-bit value into its name, or '#value' when no known string hashes to it."""
    def __init__(self, known=None): self.known, self.wanted, self.used = known or {}, set(), {}
    def __call__(self, h):
        if not isinstance(h, int) or isinstance(h, bool): return h
        h = int(h)
        self.wanted.add(h)
        if h not in self.known: return f'#{h}'
        self.used[h] = self.known[h]
        return self.known[h][0]


class Game:
    """Actor packs, the shared packs, and one parsed copy of every AI graph asked for."""
    def __init__(self, romfs):
        self.romfs = romfs
        self.shared = dict(romfs.pack(SHARED_PACK))
        for folder in LOOSE:
            if (romfs.root / folder).is_dir():
                for f in romfs.files(folder, '.bgyml'): self.shared.setdefault(f, romfs.read(f))
        self.ai = romfs.pack(AI_PACK)
        self.packs, self.parsed = {}, {}

    def actors(self): return sorted(Path(f).name[:-8] for f in self.romfs.files('Pack/Actor', '.pack.zs'))

    def params(self, actor):
        if actor not in self.packs: self.packs[actor] = Params(self.romfs.actor_pack(actor), self.shared)
        return self.packs[actor]

    def graph(self, actor, name):
        """(place, parsed graph) or None. An actor's own copy comes before the shared one."""
        path = f'AI/{name}.ainb'
        for place, files in (('own', self.params(actor).files), ('shared', self.ai)):
            data = files.get(path)
            if data is not None:
                key = bytes(data)
                if key not in self.parsed: self.parsed[key] = ainb.parse(key)
                return place, self.parsed[key]
        return None


class Actor:
    def __init__(self, game, name):
        self.game, self.name, self.p = game, name, game.params(name)
        self.components = (self.p.resolved(f'Actor/{name}.engine__actor__ActorParam.bgyml') or {}).get('Components') or {}
        self.table = (self.get('GameParameterTableRef') or {}).get('Components') or {}
        self.missing = []

    def file(self, ref):
        if not ref: return None
        got = self.p.resolved(file_path(ref))
        if got is None: self.missing.append(file_path(ref))
        return got

    def get(self, component): return self.file(self.components.get(component)) if self.components.get(component) else None
    def game_param(self, key): return self.file(self.table.get(key)) if self.table.get(key) else None


# ---- conditions, attack lists, sequences

def condition(c, name):
    kind = re.sub(r'^game__bsa__(ActionVerbPickCondition|Condition)', '', c.get('$type', ''))
    out = {'if': kind}
    for k, v in c.items():
        if k in SKIP or v is None or v == '': continue
        if k == 'LogicSuffix': out['negated'] = {'IsTrue': False, 'IsFalse': True}.get(name(v), name(v)); continue
        if k == 'CompareOperator': v = COMPARE.get(name(v), name(v))
        elif isinstance(v, int) and not isinstance(v, bool) and v > 100000: v = name(v)
        elif isinstance(v, list): v = [name(x) if isinstance(x, int) and x > 100000 else x for x in v]
        if v is False and k not in ('BBCondition', 'Value', 'IsOK', 'TrueIfMatchTargetValue', 'IsCompareEqual', 'IsWithin', 'IsRiding', 'CheckIsValid', 'IsEnded', 'IsSwiftAttacking', 'HasMeleeBattlePermission'): continue
        out[k[0].lower() + k[1:]] = plain(v)
    if out.get('negated') is False: del out['negated']
    if out.get('logic') == 'And': del out['logic']
    return out


def attack_list(data, name):
    rows = []
    for c in data.get('ActionVerbContainers') or []:
        steps = []
        for a in c.get('ActionList') or []:
            s = {'do': name(a.get('ActionVerb'))}
            if a.get('ActionVerbVariation'): s['do'] += ':' + a['ActionVerbVariation']
            if a.get('StartCondition'):
                s['startIfNot' if a.get('IsInvertStartCondition') else 'startIf'] = [condition(x, name) for x in a['StartCondition']]
                s['ifItCannotStart'] = name(a.get('ExecModeOnStartFailed'))
            if a.get('EndCondition'): s['untilNot' if a.get('IsInvertEndCondition') else 'until'] = [condition(x, name) for x in a['EndCondition']]
            if (a.get('TimeoutTime') or -1) > 0: s['timeout'] = plain(a['TimeoutTime'])
            if name(a.get('AltActionVerb')) not in ('None', None): s['instead'] = name(a['AltActionVerb']) + (':' + a['AltActionVerbVariation'] if a.get('AltActionVerbVariation') else '')
            steps.append(s)
        row = {'steps': steps, 'pickIf': [condition(x, name) for x in c.get('PickConditions') or []], 'weight': plain(c.get('RandomWeight')),
               'weightAddedWhenNotPicked': plain(c.get('AddWeightOnNotPicked')), 'canBeFirst': c.get('IsFirstPick'), 'notTwiceInARow': c.get('IsNoChain')}
        rows.append(row)
    return rows


def sequence(actor, data, name):
    out = []
    for s in data.get('ActionSeqs') or []:
        ref = s.get('ConditionsRef')
        cond = actor.file(ref) if ref else {}
        row = {'graph': graph_name(s['AinPath']) if s.get('AinPath') else None, 'attackList': stem(s.get('ActionVerbContainerSelectorPath'))}
        extra = {k: stem(v) for k, v in (s.get('AddActionVerbContSelectorPaths') or {}).items() if v}
        if extra: row['otherAttackLists'] = extra
        row['when'] = None if cond is None else [condition(c, name) for c in cond.get('Conditions') or []]
        if s.get('IsInvertConditions'): row['whenInverted'] = True
        for k, label in (('ForbidAfterSuccess', 'SuccessForbidFrames'), ('ForbidAfterFailure', 'FailureForbidFrames')):
            if s.get(k): row[label[0].lower() + label[1:]] = plain(s.get(label))
        out.append(row)
    return out


# ---- death tables

def death_table(data, name):
    """{cause of death: what the table states for it}. A field that is not there is not stated."""
    return {k.split('___')[0]: {f[0].lower() + f[1:]: plain(name(v) if isinstance(v, int) and v > 100000 else v)
                                for f, v in sorted(c.items()) if f not in ('$type', 'RowKey', 'ColumnKey') and v != ''}
            for k, c in sorted((data.get('CellList') or {}).items())}


def differences(table, base):
    """Only what a table says differently from the common one; null for a cause it does not have."""
    out = {c: {f: v for f, v in row.items() if base.get(c, {}).get(f) != v} | {f: None for f in base.get(c, {}) if f not in row} for c, row in table.items()}
    return {**{c: r for c, r in out.items() if r}, **{c: None for c in base if c not in table}}


# ---- graphs

def reach(actor, roots):
    """{graph name: (place, graph)} for the roots and every module they call, and the names that no pack has."""
    found, missing, todo = {}, set(), sorted(set(roots))
    while todo:
        n = todo.pop()
        if n in found or n in missing: continue
        g = actor.game.graph(actor.name, n)
        if g is None: missing.add(n); continue
        found[n] = g
        todo += [graph_name(m['file']) for m in g[1]['modules']]
    return found, sorted(missing)


def constant(node, key):
    for x in node['inputs'] + node['params']:
        if x['name'] == key and not x.get('from'): return x
    return None


def sources(node, key):
    return next((x.get('from') or [] for x in node['inputs'] if x['name'] == key), [])


MATH = re.compile(r'^(?:Query|Selector)Math(LessOrEqual|Less|Equal|NotEqual)(S32|F32)$')
SIGN = {'Less': '<', 'LessOrEqual': '<=', 'Equal': '=', 'NotEqual': '!='}


def parameter(actor, name, graph):
    """What a blackboard name used by a graph holds: a parameter of the file its declaration names, or a start value."""
    row = next((b for b in graph['blackboard'] if b['name'] == name), None)
    kind = re.search(r'/([A-Za-z0-9_]+)\.gdyml$', (row or {}).get('file') or '')
    if kind:
        want = kind[1]
        for key, ref in sorted(actor.table.items()):
            if f'.{want}.' in (ref or ''):
                got = actor.file(ref)
                if got is not None: return {'value': plain(got.get(name)), 'from': want.replace('game__enemy__', '') if name in got else None, 'declaredIn': want.replace('game__enemy__', '')}
        return {'value': None, 'from': None, 'declaredIn': want.replace('game__enemy__', '')}
    info = actor.get('BlackboardRef') or {}
    for ref in info.get('BlackboardParamTables') or []:
        for p in (actor.file(ref) or {}).get('BlackboardParams') or []:
            if p.get('BBKey') == name: return {'value': plain(p.get('InitVal')), 'from': 'start value', 'declaredIn': 'blackboard'}
    return {'value': None, 'from': None, 'declaredIn': None}


def life_checks(actor, name, graph):
    """Comparisons one step away from the actor's own life. RemainingPercent is compared as a share: 0.5 is half."""
    out = []
    for i, n in enumerate(graph['nodes']):
        m = MATH.match(n['name'] or '')
        if not m: continue
        a, b = m[2], m[2] + 'Base'
        for side, other in ((a, b), (b, a)):
            src = [s for s in sources(n, side) if graph['nodes'][s['node']]['name'] in ('QueryActorLife', 'QueryGetLife')]
            if not src: continue
            row = {'graph': name, 'node': i, 'reads': src[0]['output'], 'is': SIGN[m[1]]}
            if side == b: row['is'] = {'<': '>', '<=': '>='}.get(row['is'], row['is'])
            c = constant(n, other)
            if c is None: row.update(than=None, thanFrom='another node')
            elif c.get('blackboard'):
                p = parameter(actor, c['blackboard'], graph)
                row.update(than=p['value'], thanFrom=c['blackboard'])
                if p['value'] is None: row['unknownReason'] = f"{p['declaredIn']} of this actor has no such field" if p['declaredIn'] else 'set while the game runs'
            elif 'expression' in c: row.update(than=None, thanFrom='expression')
            else: row.update(than=plain(c.get('value')), thanFrom='graph')
            out.append(row)
    return out


def topics(graphs):
    out = defaultdict(list)
    for n in sorted(graphs):
        names = {x['name'] for x in graphs[n][1]['nodes'] if x['name']}
        for t, pattern in TOPICS.items():
            if any(re.search(pattern, x) for x in names): out[t].append(n)
    return {t: out[t] for t in TOPICS if out.get(t)}


# ---- one enemy

def senses(actor):
    r = actor.get('PerceptionReceiverRef')
    if r is None: return None
    s, h, i, z = (r.get(k + 'Param') or {} for k in ('Sight', 'Hearing', 'Intuition', 'Sensor'))
    pick = lambda d, keys: {k[0].lower() + k[1:]: plain(d.get(k)) for k in keys}
    return {'filter': r.get('DefaultFilter'),
            'sight': pick(s, ('IsEnabledOnInit', 'DiscoverHorizontalRange', 'DiscoverAngle', 'DiscoverVerticalRangeMin', 'DiscoverVerticalRangeMax', 'TrackHorizontalRange', 'IsAlertEnabled', 'AlertHorizontalRange', 'AlertAngle')),
            'hearing': pick(h, ('IsEnabledOnInit', 'Range', 'DiscoverNoiseLevel')), 'intuition': pick(i, ('IsEnabledOnInit', 'Range')),
            'sensor': pick(z, ('IsEnabledOnInit', 'SensorLengthMax')),
            'customSets': sorted(k for f in ('Sight', 'Hearing', 'Intuition', 'Sensor') for k in (r.get(f'Custom{f}Param') or {}))}


SPEEDS = ('WalkSpeed', 'RunSpeed', 'JogSpeed', 'DashSpeed', 'StrafeSpeed', 'EscapeSpeed', 'WalkBackwardsSpeed', 'SpecialMoveSpeed')
STATES = ('Boomerang', 'Hookshot', 'LightShock', 'Frozen', 'Hammer', 'Burn')


def role(actor):
    if 'Dictionary' in actor.name: return 'gallery copy'
    if 'BSARef' in actor.components: return 'fighter'
    if 'AIInfoRef' in actor.components: return 'own graph'
    return 'no AI'


def add_sequence(actor, key, data, name, tables, used):
    seq = {'pick': name(data.get('ExecuteMode')), 'rows': sequence(actor, data, name)}
    if tables['sequences'].setdefault(key, seq) != seq: raise SystemExit(f'two different sequences are called {key}')
    for s in data.get('ActionSeqs') or []:
        if s.get('AinPath'): used.append(graph_name(s['AinPath']))
        for r in [s.get('ActionVerbContainerSelectorPath'), *(s.get('AddActionVerbContSelectorPaths') or {}).values()]:
            lst = actor.file(r)
            if lst is None: continue
            lst = attack_list(lst, name)
            if tables['attackLists'].setdefault(stem(r), lst) != lst: raise SystemExit(f'two different attack lists are called {stem(r)}')


def enemy(actor, name, tables):
    kind, c = role(actor), actor.components
    row = {'actor': actor.name, 'role': kind}
    if kind in ('gallery copy', 'no AI'): return row, {}
    common, roots, used = actor.game_param('EnemyCommonParam'), {}, []
    row['class'] = name(common.get('EnemyClass')) if common else None
    if common:
        row['startsIn'] = name(common.get('SelectIdleBrainVerbDefault'))
        row['goesHome'] = common.get('IsReturnToHomePosition')
    row['senses'] = senses(actor)
    nest = actor.get('NestRef')
    if nest: row['territory'] = {'radius': plain((nest.get('DefaultTerritory') or {}).get('Radius')), 'check': name(nest.get('OutsideOfTerritoryCheckType'))}
    move = actor.game_param('MovementParam')
    if move: row['speeds'] = {k[0].lower() + k[1:]: plain(move[k]) for k in SPEEDS if k in move}
    if kind == 'fighter':
        bsa = actor.get('BSARef') or {}
        for label, key in (('brain', 'BrainAinPath'), ('utility', 'UtilityAinPath'), ('action', 'ActionSlotMainAin'), ('subAction', 'ActionSlotSubAin'), ('afterSensors', 'PostSensorUtilityAinPath'), ('whileSkipped', 'NoCalcSkipUtilityAin')):
            if bsa.get(key): roots[label] = graph_name(bsa[key])
        sch = actor.file(bsa.get('SchedulerParamPath')) or {}
        states = []
        for b in sch.get('BrainVerbs') or []:
            for form, ref in ((None, b.get('ActionSeqContainer')), *(b.get('FormChangeActionSeqContainers') or {}).items()):
                if not ref: continue
                states.append({'state': name(b['BrainVerb']), **({'form': form} if form else {}), 'sequence': stem(ref)})
                data = actor.file(ref)
                if data is not None: add_sequence(actor, stem(ref), data, name, tables, used)
        row['states'] = states
        inter = actor.file(sch.get('InterruptSeqParam')) or {}
        if inter.get('InterruptSeqAinPath'): roots['interrupt'] = graph_name(inter['InterruptSeqAinPath'])
    else:
        info = actor.get('AIInfoRef') or {}
        for k, v in sorted(info.items()):
            if isinstance(v, str) and v.endswith('.ain'): roots[k.replace('Ref', '')] = graph_name(v)
    row['graphs'] = roots
    graphs, missing = reach(actor, [*roots.values(), *used])
    if missing: row['graphsNotFound'] = missing
    row['shows'] = topics(graphs)
    checks = [x for n in sorted(graphs) for x in life_checks(actor, n, graphs[n][1]) if x['than'] is not None or x['thanFrom'] not in ('another node', 'expression')]
    if checks: row['lifeChecks'] = checks
    holder = actor.get('ActorHolderRef')
    if holder and holder.get('ActorHoldSettings'):
        row['holds'] = [{'slot': k, 'actor': stem(v.get('Actor')), 'max': plain(v.get('MaxActors'))} for k, v in sorted(holder['ActorHoldSettings'].items())]
    shooter = actor.get('ShooterRef')
    if shooter and shooter.get('ShootableActorSettings'):
        row['shoots'] = [{'key': name(s.get('KeyHash')), 'actor': stem(s.get('Actor')), 'max': plain(s.get('MaxActors'))} for s in shooter['ShootableActorSettings']]
    cond = actor.get('ConditionRef')
    if cond: row['statusFrames'] = {s[0].lower() + s[1:]: plain(cond[s + 'DurationFrame']) for s in STATES if s + 'DurationFrame' in cond}
    death = actor.get('DeathRef')
    if death or common:
        row['death'] = {'table': re.sub(r'_game__death__.*', '', stem((death or {}).get('DeathProcedures')) or '') or None}
        ref = (death or {}).get('DeathProcedures')
        if ref:
            table = actor.file(ref)
            tables['deathTables'][row['death']['table']] = None if table is None else death_table(table, name)
        if common: row['death'].update(counter=stem(common.get('DefeatedNumActorName')), counted=common.get('IsIncrementDefeatedNumOnDeath'), ragdoll=common.get('IsDieRagdollReaction'))
    if actor.missing: row['filesNotFound'] = sorted(set(actor.missing))
    return row, graphs


# ---- verb numbers inside graphs

def verb_numbers(game, rows):
    """{number: name} from the actions an enemy's action graph answers. A number is named only when its users with a
    variation all have exactly one action name for it (at least three such users), or all its users share one."""
    seen = defaultdict(list)
    for actor, graphs, root in rows:
        if root not in graphs: continue
        offered = {c['name'] for c in graphs[root][1]['commands']}
        for n in sorted(graphs):
            for node in graphs[n][1]['nodes']:
                v = constant(node, 'ActionVerb')
                if v is None or not isinstance(v.get('value'), int) or v.get('blackboard') or not v['value']: continue
                var = constant(node, 'ActionVerbVariation')
                seen[v['value']].append((actor, (var or {}).get('value') or '', offered))
    out = []
    for number in sorted(seen):
        uses, by_var = seen[number], None
        varied = [(v, o) for _, v, o in uses if v and any(x.endswith(':' + v) for x in o)]
        for v, o in varied:
            s = {x.split(':')[0] for x in o if x.endswith(':' + v)}
            by_var = s if by_var is None else by_var & s
        shared = set.intersection(*({x.split(':')[0] for x in o} for _, _, o in uses))
        users = len({a for a, _, _ in uses})
        found, how = None, None
        if by_var and len(by_var) == 1 and len(varied) >= 3: found, how = by_var, 'variation'
        elif len(shared) == 1 and users >= 3: found, how = shared, 'only shared action'
        out.append({'number': number, 'name': next(iter(found)) if found else None, 'how': how, 'actors': users, 'uses': len(uses)})
    for a in out:  # one action has one number: the number with more uses keeps the name
        rival = max((b for b in out if b['name'] == a['name']), key=lambda b: b['uses'])
        if a['name'] and rival is not a: a.update(name=None, how=f"same evidence as {rival['number']}, which has more uses")
    return out


# ---- community

def compare(enemies, community, numbers, game):
    kinds = json.loads((Path(community) / 'ootrando__ootrr/data/enemy_kinds.json').read_text(encoding='utf-8'))
    cards = json.loads((Path(community) / 'ootrando__ootrr/data/enemy_fight_cards.json').read_text(encoding='utf-8'))
    mine = {e['actor']: e for e in enemies}
    vanilla = {k: v for k, v in kinds.items() if v.get('source') == 'vanilla'}
    pairs = [(a, c) for a, v in sorted(vanilla.items()) for c in v.get('companions') or []]
    linked = lambda a, c: any(h['actor'] == c for h in mine.get(a, {}).get('holds', [])) or any(h['actor'] == a for h in mine.get(c, {}).get('holds', []))
    named = {n['number']: n['name'] for n in numbers}
    verbs = [{'number': int(k), 'community': v['name'], 'theirConfidence': v['sure'], 'ours': named.get(int(k))} for k, v in sorted(cards['verbs'].items(), key=lambda x: int(x[0]))]
    return {'kinds': len(kinds), 'customLeftOut': len(kinds) - len(vanilla), 'vanillaKinds': len(vanilla), 'vanillaKindsHere': len(set(vanilla) & set(mine)),
            'onlyThere': sorted(set(vanilla) - set(mine)), 'onlyHere': sorted(a for a in set(mine) - set(vanilla)),
            'companionLinks': len(pairs), 'companionLinksReproduced': sum(linked(a, c) for a, c in pairs), 'verbNumbers': verbs}


def build(romfs, community=None):
    game = Game(romfs)
    names_of = [a for a in game.actors() if a.startswith('Enemy_') or a == 'Dm_Enemy_DungeonBoss_Volvagia']
    probe = Names()
    def run(name):
        tables, rows, graphs = {'sequences': {}, 'attackLists': {}, 'deathTables': {}}, [], []
        for a in names_of:
            actor = Actor(game, a)
            row, g = enemy(actor, name, tables)
            rows.append(row); graphs.append((a, g, (row.get('graphs') or {}).get('action')))
        return rows, tables, graphs
    run(probe)
    known = {murmur3_32(w): (w, 'built') for w in BUILT}
    known.update(name_hashes(probe.wanted, game_strings(romfs)))
    name = Names(known)
    rows, tables, graphs = run(name)
    numbers = verb_numbers(game, graphs)
    used = defaultdict(set)
    size = {}
    for a, g, _ in graphs:
        for n, (place, data) in g.items():
            used[n].add(a)
            size.setdefault(n, set()).add((place, len(data['nodes'])))
    index = [{'graph': n, 'in': '/'.join(sorted({p for p, _ in size[n]})), 'nodes': sorted({k for _, k in size[n]}), 'enemies': len(used[n])} for n in sorted(used)]
    fighters = [r for r in rows if r['role'] == 'fighter']
    base = death_table(Params(game.shared).resolved(f'{DEATH}/EnemyCommon_game__death__DeathReasonProcedures.pp__CombinationDataTableData.bgyml') or {}, name)
    deaths = {'common': base, 'differences': {k: None if t is None else differences(t, base) for k, t in sorted(tables['deathTables'].items()) if k != 'EnemyCommon'}}
    counts = {'enemies': len(rows), 'byRole': dict(sorted(Counter(r['role'] for r in rows).items())), 'byClass': dict(sorted(Counter(str(r['class']) for r in fighters).items())),
              'sequences': len(tables['sequences']), 'attackLists': len(tables['attackLists']), 'attackChoices': sum(map(len, tables['attackLists'].values())),
              'deathTables': len(tables['deathTables']), 'graphs': len(index), 'withLifeCheck': sum('lifeChecks' in r for r in rows), 'withHeldActors': sum('holds' in r for r in rows), 'withShotActors': sum('shoots' in r for r in rows),
              'hashesNamed': len(name.used), 'hashesUnnamed': len(name.wanted - set(name.used)), 'verbNumbersNamed': sum(n['name'] is not None for n in numbers), 'verbNumbers': len(numbers),
              'enemiesWithMissingFiles': sum('filesNotFound' in r for r in rows), 'enemiesWithMissingGraphs': sum('graphsNotFound' in r for r in rows)}
    return {'build': '1.1.1', 'buildId': BUILD_ID, 'confidence': 'likely',
            'method': 'Read from the actor packs, shared packs and AI graphs of a local 1.1.1 romfs. Not checked in the running game.',
            'sources': [{'project': 'ootrando/ootrr', 'commit': 'ac51690817cffe63d3fb201b8ed88cdb935753e0', 'path': p, 'usedFor': u} for p, u in (('data/enemy_kinds.json', 'comparison of enemy names and companions'), ('data/enemy_fight_cards.json', 'comparison of verb numbers'))],
            'notInFiles': ['Fields a parameter file leaves out: the built-in default of the program applies and is not in the files. They are null here.',
                           'Whether a graph node is ever reached, and what the classes of the program do.'],
            'units': {'range, radius, distance': 'game length units; speed fields elsewhere are named Mps, which points to metres', 'angle': 'not stated; -1 is used for no limit', 'frames': 'frame counts as stored; the files do not state the rate'},
            'counts': counts, 'comparison': compare(rows, community, numbers, game) if community else None,
            'builtNames': sorted(w for h, (w, s) in name.used.items() if s == 'built'),
            'verbNumbers': numbers, 'enemies': rows, 'sequences': dict(sorted(tables['sequences'].items())), 'attackLists': dict(sorted(tables['attackLists'].items())), 'deathTables': deaths, 'graphs': index}


def main(argv=None):
    ap = argparse.ArgumentParser(description='Build data/enemy-behaviour.json from your own romfs.')
    ap.add_argument('--romfs'); ap.add_argument('--community', help='folder with owner__repo copies of the pinned community files'); ap.add_argument('--out', default='data/enemy-behaviour.json')
    a = ap.parse_args(argv)
    data = build(romfs_from(a.romfs), a.community)
    Path(a.out).write_text(dump(data), encoding='utf-8', newline='\n')
    print(json.dumps(data['counts'], indent=1)); print(json.dumps(data['comparison'], indent=1)[:3000])


if __name__ == '__main__': main()
