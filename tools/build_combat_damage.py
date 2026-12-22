"""Build data/combat-damage.json: what weapons deal, what targets take, and which rules sit on top.

    python tools/build_combat_damage.py --romfs DIR [--community DIR] [--out FILE]

DIR is your own extracted 1.1.1 romfs folder and is only read. --community is a folder with copies of
the public sources (owner__repo/...): it supplies extra candidate names for hashes and the public damage
tables to compare with. See docs/combat-damage.md, which also says what these files cannot settle.
"""
import argparse, hashlib, json, re, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_actor_registry import BUILD_ID, dumps, max_life, table
from romfs import file_path, romfs_from
from romfs_extract import REPO, actor_files, actor_param, require_build, stem
from save_diff import murmur3_32

DAMAGE, ATTACK = 'Life/DamageParameters/', 'GameBalance/AttackParam/'
TABLES_MDX = 'tustin2121__OoT26-docs/docs/data/damage-tables.mdx'
WEAPON_REFS = {'WeaponRef': 'melee', 'BowRef': 'bow', 'HookshotRef': 'hookshot'}
# What each exception rule does. The names behind the hashes are unknown; the reading comes from the
# developers' own notes stored beside the rules, and each reading is checked against the numbers (docs).
RULES = {204148089: 'no-damage', 1113656608: 'only-these-damage', 3355902107: 'add', 3425723885: 'multiply'}
# Labels for Link's attacks: our own wording of the developers' note on the attack.
NOTES = {3911192473: 'jump attack', 96414492: 'fully charged spin attack'}


# ---- names for hashes

TOKEN, WORD = re.compile(rb'[A-Za-z_][A-Za-z0-9_]{1,80}'), re.compile(r'[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+|_')

def tokens(data): return {m.decode() for m in TOKEN.findall(data)}


def parts(name):
    """Every run of whole words inside an identifier: ExecuteSweepOut -> Execute, Sweep, SweepOut..."""
    w = WORD.findall(name)
    if len(w) > 14: return
    for i in range(len(w)):
        for j in range(i + 1, len(w) + 1):
            s = ''.join(w[i:j]).strip('_')
            if len(s) > 1: yield s


def name_hashes(wanted, game, community=()):
    """{hash: (name, source)}. Only strings that exist somewhere are tried, never invented combinations.

    game: the string is in the game files; game-part: whole words out of a longer string there;
    community: only in a public source."""
    out = {}
    def scan(strings, source):
        for s in sorted(strings, key=lambda s: (len(s), s)):
            h = murmur3_32(s)
            if h in wanted: out.setdefault(h, (s, source))
    scan(game, 'game')
    if set(wanted) - set(out): scan({q for s in game for q in parts(s)}, 'game-part')
    if set(wanted) - set(out): scan(community, 'community')
    return out


def game_strings(romfs):
    out, seen = set(), set()
    for f in romfs.files(''):
        if f.startswith('AoC1/') or '_MQ' in f: continue
        out |= tokens(f.encode())
        if not f.endswith('.pack.zs'): out |= tokens(romfs.read(f)); continue
        for path, data in romfs.pack(f).items():
            out |= tokens(path.encode())
            digest = hashlib.sha256(data).digest()
            if digest in seen: continue
            seen.add(digest); out |= tokens(data)
    return out


def community_strings(root):
    return {t for f in sorted(Path(root).rglob('*')) if f.is_file() and '.git' not in f.parts for t in tokens(f.read_bytes())}


# ---- the damage sum

def outcome(base, multiplier, damage_type, target, elements=(), attributes=(), affiliation=None):
    """What the data files say one hit does: {'status', 'damage', 'why'}.

    status: normal, immune, exception (a stated rule changed it), unresolved (a value is missing or the
    target has its own damage code, so `damage` is only what the files alone would give)."""
    rates = target.get('rates')
    if base is None or multiplier is None or rates is None or damage_type not in rates:
        return {'status': 'unresolved', 'damage': None, 'why': 'a value is not stated'}
    damage, status, why = base * multiplier * rates[damage_type], 'normal', None
    if rates[damage_type] == 0: status, why = 'immune', 'damage type rate is 0'
    hit = {'damageTypes': {damage_type}, 'elements': set(elements), 'attributes': set(attributes), 'affiliations': {affiliation} - {None}}
    for e in target.get('exceptions') or []:
        # keys of one condition must all hold; a list of conditions needs only one of them
        if any(set(c) - set(hit) for c in e['when']): return {'status': 'unresolved', 'damage': damage, 'why': 'a rule uses a condition not modelled here'}
        match = any(all(hit[k] & set(v) for k, v in c.items()) for c in e['when'])
        if e['rule'] == 'only-these-damage':
            if not match: damage, status, why = 0, 'exception', e['rule']
        elif match and e['rule'] == 'no-damage': damage, status, why = 0, 'exception', e['rule']
        elif match and e['rule'] == 'add': damage, status, why = damage + e['add'], 'exception', e['rule']
        elif match and e['rule'] == 'multiply': damage, status, why = damage * e['rate'], 'exception', e['rule']
        elif match: return {'status': 'unresolved', 'damage': damage, 'why': 'unknown rule'}
    if target.get('damageCode') not in (None, 'None'):
        return {'status': 'unresolved', 'damage': damage, 'why': 'the target has its own damage code'}
    return {'status': status, 'damage': damage, 'why': why}


# ---- reading

def number(v):
    """Stored floats without their 32-bit noise; whole ones as integers."""
    if not isinstance(v, float): return v
    v = round(v, 4)
    return int(v) if v == int(v) else v


class Names:
    def __init__(self): self.known, self.used = {}, {}
    def __call__(self, h, where):
        if h in (None, 0): return None
        if isinstance(h, str): return h
        self.used.setdefault(int(h), Counter())[where] += 1
        return self.known.get(int(h), (f'#{int(h)}',))[0]


def attack_set(x, name):
    base = x.get('BaseAttackPower')
    rows = []
    for p in x.get('AttackParams') or []:
        m = p.get('DamageMultiplier')
        rows.append({'attack': name(p.get('AttackType'), 'attack'), 'damageType': name(p.get('DamageType'), 'damageType'), 'multiplier': number(m),
                     'damage': number(base * m) if base and m is not None else None,
                     'elements': [name(e, 'element') for e in p.get('DamageElements') or []],
                     'attributes': [name(e, 'attribute') for e in p.get('DamageAttributres') or []],
                     'intensity': name(p.get('DamageIntensity'), 'strength'), 'knockback': name(p.get('KnockbackIntensity'), 'strength'),
                     'slot': name(p.get('WeaponDynamicEquipmentSlot'), 'slot'), 'label': NOTES.get(p.get('AttackIdentifierHash'))})
    return {'base': base, 'attacks': rows}


def exception(e, name):
    when = []
    for c in e.get('Elements') or []:
        when.append({k: [name(v, w) for v in c[f]] for k, f, w in (('damageTypes', 'DamageTypes', 'damageType'), ('elements', 'DamageElements', 'element'),
                     ('attributes', 'DamageAttributes', 'attribute'), ('affiliations', 'Affiliations', 'affiliation'),
                     ('lastUserAffiliations', 'LastUserAffiliations', 'affiliation')) if c.get(f)})
    rule = RULES.get(e.get('Rule'), 'unknown')
    out = {'rule': rule, 'ruleHash': int(e['Rule']), 'when': when}
    if rule == 'add': out['add'] = e.get('Rule_AddDamageAmount')
    if rule == 'multiply': out['rate'] = number(e.get('Rule_DamageRate'))
    return out


def profile(x, name):
    e, i = x['ExternalDamageParameters'], x.get('InternalDamageParameters') or {}
    code = lambda k: None if name(x.get(k), 'code') == 'None' else name(x.get(k), 'code')
    rates = {name(k, 'damageType'): number(v) for k, v in e['DamageRates'].items()}
    hammer, impulse = e.get('HammerShockwaveDamageParameters') or {}, e.get('ImpulseDamageParameters') or {}
    return {'rates': dict(sorted(rates.items())), 'exceptions': [exception(q, name) for q in e.get('ExternalDamageExceptionDefines') or []],
            'damageCode': code('DamageCalculatorExtensionType'), 'guardCode': code('GuardCalculatorExtensionType'),
            'weakPoints': [{'bone': h.get('HeadshotBoneName'), 'radius': number(h.get('HeadshotHitRadius')), 'ratio': number(h.get('HeadshotDamageRatio'))} for h in e.get('HeadshotDamageParameters') or []],
            'weakPointOnly': e.get('IsHeadshotOnlyDamage'), 'guardOnlyBrokenByStrong': e.get('OnlyAffectedByGuardBreakStrong'),
            'hammerShockwave': {'damage': hammer.get('Damage'), 'kills': hammer.get('IsInstaKill')} if hammer.get('IsEnable') else None,
            'impulseDamage': {k: impulse.get(f'Intensity{k}Damage') for k in ('Weak', 'Moderate', 'Strong', 'Smash', 'Super')} if impulse.get('IsImpulseDamageEnabled') else None,
            'statusDamage': {k[:-len('DamageParameters')]: {f: number(v) for f, v in s.items()} for k, s in sorted(i.items())
                             if any(v not in (0, -1) for v in s.values())}}


def weapon(kind, x, name, breaks=None):
    actor = lambda k: stem(x[k]) if x.get(k) else None
    return {'kind': kind, 'baseAttack': x.get('BaseAttack'), 'guardBreakPower': x.get('GuardBreakPower'), 'range': number(x.get('Range')),
            'type': name(x.get('WeaponType'), 'weaponType'), 'subTypes': [name(s, 'weaponType') for s in x.get('SubType') or []],
            'criticalRate': number(x.get('CriticalHitDamageRate')), 'shoots': actor('ShootableActor'), 'becomes': actor('BreakChangeActorName')}


def link_damage(weapons, sets):
    """Base x multiplier for each of Link's weapons, one row per distinct result.

    Which attack belongs to which weapon is not stated; it is read off the slot and damage type."""
    swing = {'SmallSword': ('Weapon', 'SmallWeapon'), 'LargeSword': ('Weapon', 'LargeWeapon')}
    special = {'Weapon_DekuStick': ('SubWeapon', 'SmallWeapon'), 'Weapon_Hammer': ('SubWeapon', 'Hammer'), 'Weapon_Bottle': ('SubWeapon', 'Bottle')}
    own = ('Weapon_Sword_Kokiri', 'Weapon_Sword_Master', 'Weapon_Sword_Biggoron', 'Weapon_Sword_Giant', 'Weapon_Sword_BrokenGiant', *special,
           'Weapon_Range_Bow', 'Weapon_Range_SlingShot', 'Weapon_Range_Hookshot', 'Weapon_Range_Longshot')
    rows = []
    for w in own:
        x = weapons.get(w)
        if not x: continue
        slot = None if x['shoots'] else special.get(w) or swing.get(x['type'])
        user = x['shoots'] or 'Player_Child'
        for a in next((s['attacks'] for s in sets.values() if user in s['usedBy']), []):
            if slot and (a['slot'], a['damageType']) != slot: continue
            row = {'weapon': w, 'use': a['label'] or (a['attack'] if x['shoots'] and a['attack'] != 'Default' else 'hit'), 'damageType': a['damageType'],
                   'elements': a['elements'], 'damage': number(x['baseAttack'] * a['multiplier'])}
            if row not in rows: rows.append(row)
    return rows


def read(romfs, name):
    info = table(romfs, 'GameActorInfo')
    out = {k: {} for k in ('weapons', 'shields', 'attackSets', 'shooters', 'damageProfiles', 'targets')}
    failed, timers, missing = [], {}, Counter()
    for actor, p in actor_files(romfs, failed):
        comp = (p.resolved(actor_param(actor)) or {}).get('Components') or {}
        get = lambda ref: p.resolved(file_path(ref)) if ref else None
        gpt = (get(comp.get('GameParameterTableRef')) or {}).get('Components') or {}
        life = get(comp.get('LifeRef'))
        value, source = max_life(p, file_path(comp['LifeRef']), info.get(actor, {})) if life is not None else (None, None)
        for ref, kind in WEAPON_REFS.items():
            if comp.get(ref):
                x = get(comp[ref])
                if x is None: missing[ref] += 1; continue
                out['weapons'][actor] = {**weapon(kind, x, name), 'durability': value if source == 'life-file' else None}
        if comp.get('ShieldRef') and (x := get(comp['ShieldRef'])):
            out['shields'][actor] = {'effectSettings': {str(name(k, 'element')): v for k, v in sorted(x.get('BadConditionAttackGuard', {}).items())},
                                     'reflectionLevel': x.get('ReflectionLevel'), 'durability': value}
        if ref := gpt.get('gamebalance_AttackParam'):
            key = stem(ref)
            if key not in out['attackSets']:
                x = get(ref)
                if x is None: missing['AttackParam'] += 1; continue
                out['attackSets'][key] = {'usedBy': [], **attack_set(x, name)}
            out['attackSets'][key]['usedBy'].append(actor)
        if comp.get('ShooterRef') and (x := get(comp['ShooterRef'])):
            out['shooters'][actor] = [{'key': name(s.get('KeyHash'), 'projectileKey'), 'projectile': stem(s['Actor']), 'max': s.get('MaxActors')}
                                      for s in x.get('ShootableActorSettings') or [] if s.get('Actor')]
        if life is not None:
            ref = life.get('DamageParameters')
            key = stem(ref) if ref else None
            if key and key not in out['damageProfiles']:
                x = get(ref)
                if x is None: missing['DamageParameters'] += 1; key = None
                else: out['damageProfiles'][key] = profile(x, name)
            invincible = life.get('InitInvincibilityType')
            out['targets'][actor] = {'maxLife': value, 'maxLifeFrom': source, 'profile': key,
                                     'startsInvincible': None if invincible is None else name(invincible, 'invincibility'),
                                     'damagedWhileInvincible': life.get('IsDamagedWhileInvincibile')}
        for ref in gpt.values():
            if not isinstance(ref, str) or not ref.endswith('gyml'): continue
            for k, v in (get(ref) or {}).items():
                if re.search(r'Invincib|Paralysis|DekuShock|Repelled', k) and re.search(r'(Time|Frame)$', k) and isinstance(v, (int, float)):
                    timers.setdefault((stem(ref), k), {'file': stem(ref), 'field': k, 'value': number(v)})
    return {**out, 'timers': [timers[k] for k in sorted(timers)]}, {'unreadablePacks': [f[0] for f in failed], 'referencedFilesNotFound': dict(sorted(missing.items()))}


# ---- comparison with the public damage tables

def parse_tables(text):
    """{actor: {'health', 'rates', 'weapon', 'attacks'}} from the public tables' plain-text blocks."""
    out = {}
    for block in re.split(r'(?m)^== ', text)[1:]:
        head, _, body = block.partition('\n')
        body = body.split('```')[0]
        row = {'health': None, 'rates': {}, 'weapon': None, 'attacks': len(re.findall(r'(?m)^  - \S+ {2,}', body))}
        if m := re.search(r'(?m)^HEALTH: (\d+)', body): row['health'] = int(m[1])
        if m := re.search(r'(?m)^  BaseAttack +(\d+)', body): row['weapon'] = int(m[1])
        if m := re.search(r'(?m)^DAMAGE IT TAKES[^\n]*\n((?:  .*\n?)+)', body):
            for line in m[1].splitlines():
                if q := re.match(r'  (?:\w+ \()?x([\d.]+)\)?: (.*)', line):
                    for t in q[2].split(', '): row['rates'][t.strip()] = float(q[1])
        for actor in re.findall(r'[A-Za-z]\w+', head): out[actor] = row
    return out


def compare(public, data):
    out = {'actors': len(public), 'notHere': sorted(set(public) - set(data['targets']) - set(data['weapons']) - {a for s in data['attackSets'].values() for a in s['usedBy']}),
           'healthCompared': 0, 'healthDifferent': [], 'ratesCompared': 0, 'ratesDifferent': [], 'weaponsCompared': 0, 'weaponsDifferent': [],
           'attackListsCompared': 0, 'attackListsDifferent': [], 'actorsWithRulesNotShownThere': []}
    users = {a: s for s in data['attackSets'].values() for a in s['usedBy']}
    for actor, row in sorted(public.items()):
        t, w = data['targets'].get(actor), data['weapons'].get(actor)
        if row['health'] is not None and t:
            out['healthCompared'] += 1
            if t['maxLife'] != row['health']: out['healthDifferent'].append(actor)
        prof = data['damageProfiles'].get(t['profile']) if t and t['profile'] else None
        if row['rates'] and prof:
            for k, v in row['rates'].items():
                k = data['publicSpelling'].get(k, k)
                out['ratesCompared'] += 1
                if prof['rates'].get(k) != v: out['ratesDifferent'].append(f'{actor}: {k}')
            if prof['exceptions']: out['actorsWithRulesNotShownThere'].append(actor)
        if row['weapon'] is not None and w:
            out['weaponsCompared'] += 1
            if w['baseAttack'] != row['weapon']: out['weaponsDifferent'].append(actor)
        if row['attacks'] and actor in users:
            out['attackListsCompared'] += 1
            if len(users[actor]['attacks']) != row['attacks']: out['attackListsDifferent'].append(actor)
    return out


def build(romfs, community=None):
    name = Names()
    read(romfs, name)                      # first pass only collects the hashes in use
    name.known = name_hashes(set(name.used), game_strings(romfs), community_strings(community) if community else ())
    name.used = {}
    data, problems = read(romfs, name)
    data['linkDamage'] = link_damage(data['weapons'], data['attackSets'])
    for s in data['attackSets'].values(): s['usedBy'].sort()
    names = {name.known[h][0] if h in name.known else f'#{h}': {'hash': h, 'source': name.known[h][1] if h in name.known else None, 'usedAs': sorted(name.used[h])} for h in sorted(name.used)}
    data['publicSpelling'] = {f'#{v["hash"]}': k for k, v in names.items()}
    comparison = compare(parse_tables((Path(community) / TABLES_MDX).read_text(encoding='utf8')), data) if community else None
    del data['publicSpelling']
    prof = data['damageProfiles'].values()
    code_users = Counter(data['damageProfiles'][t['profile']]['damageCode'] for t in data['targets'].values() if t['profile'])
    summary = {**{k: len(v) for k, v in data.items()}, 'attacks': sum(len(s['attacks']) for s in data['attackSets'].values()), 'attackSetsWithBaseZero': sum(s['base'] == 0 for s in data['attackSets'].values()),
                'exceptionRules': sum(len(p['exceptions']) for p in prof), 'profilesWithExceptions': sum(bool(p['exceptions']) for p in prof),
                'profilesWithDamageCode': sum(p['damageCode'] is not None for p in prof), 'profilesWithGuardCode': sum(p['guardCode'] is not None for p in prof),
                'targetsWithDamageCode': sum(n for c, n in code_users.items() if c), 'targetsWithoutProfile': sum(t['profile'] is None for t in data['targets'].values()),
                'maxLifeFrom': dict(sorted(Counter(str(t['maxLifeFrom']) for t in data['targets'].values()).items())),
                'names': dict(sorted(Counter(v['source'] or 'unnamed' for v in names.values()).items())),
                'masterQuestFilesExcluded': len(romfs.files('AoC1')) if (romfs.root / 'AoC1').is_dir() else 0, **problems}
    return data, names, summary, comparison


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--romfs'); ap.add_argument('--community'); ap.add_argument('--out', default=str(REPO / 'data/combat-damage.json'))
    a = ap.parse_args(argv)
    romfs = romfs_from(a.romfs)
    require_build(romfs)
    data, names, summary, comparison = build(romfs, a.community)
    editor, docs = ('mrissaoussama/oot26-save-editor', 'fe630bb3539c88c5525d3e37bc36bd0c203e2815'), ('tustin2121/OoT26-docs', '4466f1a18c955d4e9af4e2b178c8b798f6464495')
    source = lambda s, path, use: {'project': s[0], 'commit': s[1], 'path': path, 'usedFor': use}
    doc = {
        'build': '1.1.1', 'buildId': BUILD_ID, 'confidence': 'likely',
        'method': 'Read from the actor packs of a local 1.1.1 copy with tools/build_combat_damage.py. Static files only: no hit was measured in the running game.',
        'sources': [source(docs, 'docs/data/damage-tables.mdx', 'comparison, and names for hashes'), source(docs, 'docs/info/mechanics/boss-ai.mdx', 'reported stun times'),
                    source(docs, 'src/data/1.0.0/actor_stats.json', 'names for hashes'), source(editor, 'tools/build_damage_ext.py', 'what the damage code classes can do')],
        'units': {'lifePerHeart': 4, 'basis': 'the heart pickup restores 4 and Link starts with 12; the public tables use the same scale'},
        'formula': {'expression': 'weapon base (or attack base) x attack multiplier x target rate, then the exception rules',
                    'status': 'inferred', 'notSettled': ['rounding of fractions', 'whether exception rules run in the listed order', 'when the critical and weak point factors apply', 'anything a damageCode or actor script does afterwards']},
        'rules': {str(h): {'reading': r, 'status': 'inferred from the developers\' notes beside the rules'} for h, r in RULES.items()},
        'reportedNotReproduced': [
            {'actor': 'Enemy_DungeonBoss_Twinrova', 'claim': 'stun lasts 385 frames if not hit, 130 from the first hit', 'citation': 'docs/info/mechanics/boss-ai.mdx'},
            {'actor': 'not named in the source', 'claim': 'a boss stun of 105 frames to land a hit, then 196, then 180 more if under 12 damage was dealt', 'citation': 'docs/info/mechanics/boss-ai.mdx'},
            {'actor': 'Enemy_Freezard', 'claim': 'fire and light arrows kill at once, ice and normal arrows do nothing, and some large sword, jump and charged spin hits do nothing', 'citation': 'docs/data/damage-tables.mdx'},
            {'actor': 'Enemy_DungeonBoss_BongoBongo', 'claim': 'bombs that go off far from the eye are cancelled by code', 'citation': 'tools/build_damage_ext.py'}],
        'summary': summary, 'comparison': comparison, **data, 'names': names}
    Path(a.out).write_text(dumps(doc, ('weapons', 'shields', 'attackSets', 'shooters', 'damageProfiles', 'targets', 'timers', 'linkDamage', 'names')), encoding='utf8', newline='\n')
    print(json.dumps({'summary': summary, 'comparison': comparison}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
