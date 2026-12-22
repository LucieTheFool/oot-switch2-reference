"""Build data/loot-tables.json from your own local copy of the game's data files.

    python tools/build_loot_tables.py --romfs DIR --extract PRIVATE_DIR [--out data/loot-tables.json]

PRIVATE_DIR is what `tools/romfs_extract.py extract` wrote (drops.json is used). The romfs folder is
only read. The files give weights and rules, not the drawing code, so no odds are calculated here.
See docs/loot-tables.md.
"""
import argparse, json, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from romfs import romfs_from
from romfs_extract import murmur3, require_build

REPO = Path(__file__).resolve().parent.parent
BUILD_ID = 'E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348'
GLOBAL_FILE = 'GameParameter/DropGlobalParam/Default.game__drop__DropGlobalParam.bgyml'
BASELINE_PLACED = 2666

# Names tried against the 32-bit numbers. A name is used only when it hashes to the number exactly.
PUBLIC = 'mrissaoussama/oot26-save-editor tools/build_drops.py lists it; hash checked here'
IN_FILES = 'the word occurs in the game files; found by hashing every identifier in them'
GUESSED = 'found by hashing combinations of ordinary words; it also fits its neighbours'
CANDIDATES = {
    **dict.fromkeys(('Rupee', 'Hp', 'Mp', 'Bomb', 'Bombchu', 'DekuNut', 'DekuStick', 'Fairy', 'Insect', 'Other', 'None', 'Max', 'Normal',
                     'Zero', 'MpMax', 'DekuSeedMax', 'ArrowMax', 'BombMax', 'BombchuMax', 'DekuNutMax', 'DekuStickMax', 'FairyMax', 'Unlock',
                     'RedPotion', 'GreenPotion', 'BluePotion', 'HalfMilk', 'MaxMilk', 'MostDepletedResource'), PUBLIC),
    **dict.fromkeys(('Low', 'High', 'LightArrow', 'Lifted', 'UseAI', 'Probability'), IN_FILES),
    **dict.fromkeys(('ArrowOrDekuSeed', 'VeryHigh', 'VeryLow'), GUESSED)}
# Which global setting names the actor for a resource type. Matched by name, so an inference.
TYPE_ACTOR = {'Hp': 'HpActor', 'Mp': 'MpActor', 'Bomb': 'BombActor', 'Bombchu': 'BombchuActor', 'DekuNut': 'DekuNutActor',
              'DekuStick': 'DekuStickActor', 'Fairy': 'FairyActorName', 'Insect': 'InsectActorName'}
CANDIDATE_LISTS = (('first', 'Items_Max_FirstCandidate'), ('second', 'Items_Max_SecondCandidate'), ('third', 'Items_Max_ThirdCandidate'))


def stem(path):
    return path.rsplit('/', 1)[-1].split('.')[0]


def number(v):
    return round(v, 4) if isinstance(v, float) else v


class Names:
    """32-bit numbers to names; remembers where each one was used."""
    def __init__(self, candidates=CANDIDATES):
        self.how, self.known, self.used = candidates, {murmur3(n): n for n in candidates}, {}
    def __call__(self, value, use):
        if value is None: return None
        value = int(value)
        self.used.setdefault(value, set()).add(use)
        return self.known.get(value, f'hash:{value}')
    def rows(self):
        return [{'hash': v, 'name': self.known.get(v), 'usedIn': sorted(u), 'found': self.how.get(self.known.get(v), 'unnamed')}
                for v, u in sorted(self.used.items())]


def global_rules(g, name):
    d = g['DropLotteryMasterData']
    def depleted(table):
        return [{'resource': name(k, 'resource type'), 'addProbability': v.get('AddProbability'), 'badLuckMedian': v.get('BadLuckValueMedian'),
                 'badLuckLimit': v.get('BadLuckValueUpperAndLowerLimit'),
                 'thresholds': [{'capacity': x['MaxNum'], 'held': x['NowNum']} for x in v.get('DepletedValueList', [])]}
                for k, v in sorted(table.items(), key=lambda x: int(x[0]))]
    return {
        'replace': [{'condition': name(r.get('Condition'), 'replace condition'), 'target': stem(r['TargetActor']) if r.get('TargetActor') else None,
                     'with': [{'actor': stem(x['ReplaceActor']), 'weight': x['Probability']} for x in r['ReplaceActor']]} for r in d['ReplaceSetting']],
        'unlock': [{'actor': stem(r['Actor']), 'flag': r['GameDataName']} for r in d['DropUnlockCondition']],
        'depletedSevere': depleted(d['DepletedInfoData1']), 'depletedMild': depleted(d['DepletedInfoData2']),
        'areaRatios': sorted(({'area': name(k, 'area ratio'), 'ratio': number(v)} for k, v in d['AreaUniqueRatio'].items()), key=lambda x: x['ratio']),
        'bottleCoefficients': [{'content': name(r['BottleItemType'], 'bottle content'), 'coefficient': number(r['Coefficients']),
                                'resource': name(r.get('Depleted'), 'resource type')} for r in d['BottleContentsAndCoefficients']],
        'defaultActors': {k: stem(v) for k, v in sorted(d.items()) if isinstance(v, str)},
        'foliage': {'interval': number(d['FoliageDropInterval']), 'probability': number(d['FoliageProbability'])}}


def entry(i, name):
    return {'type': name(i.get('Type'), 'resource type'), 'actor': stem(i['DropActorName']) if i.get('DropActorName') else None,
            'count': i.get('DropCreateCount'), 'weight': i.get('DropProbability'), 'badLuckRate': number(i.get('BadLuckValueRate')),
            'replaceable': i.get('IsReplace'), 'mostDepletedOf': [name(x, 'resource type') for x in i.get('MostDepletedResource') or []]}


def outcome(entries, ordered, rules):
    """(kind, actor, conditions of the replace rules that name that actor; None = actor unknown). Never a probability."""
    if ordered: return 'ordered candidates', None, []
    if not entries: return 'nothing listed', None, []
    if not sum(e['weight'] or 0 for e in entries): return 'zero weights', None, []
    if len(entries) > 1: return 'several weights', None, []
    e = entries[0]
    if e['weight'] != 100: return 'one entry below 100', None, []
    actor = e['actor'] or rules['defaultActors'].get(TYPE_ACTOR.get(e['type']))
    if not actor: return 'one entry at 100', None, None
    swaps = [r['condition'] or 'no condition in the file' for r in rules['replace'] if r['target'] == actor] if e['replaceable'] is not False else []
    return 'one entry at 100', actor, swaps


def subtable(key, s, rules, name):
    entries = [entry(i, name) for i in s.get('Items') or []]
    candidates = {}
    for label, field in CANDIDATE_LISTS:
        v = s.get(field)
        if v: candidates[label] = [entry(i, name) for i in (v if isinstance(v, list) else [v])]
    lottery = name(s.get('LotteryType'), 'lottery type')
    kind, actor, swaps = outcome(entries, lottery == 'Max', rules)
    return {'name': key, 'lottery': lottery, 'kind': kind,
            'weightSum': sum(e['weight'] or 0 for e in entries) if entries else None, 'onlyResult': actor, 'replaceConditions': swaps,
            'entries': entries, 'candidates': candidates}


def build(drops, g, candidates=CANDIDATES):
    name = Names(candidates)
    rules = global_rules(g, name)
    tables, subs, actors = drops['tables'], drops['subs'], drops['actors']
    missing = sorted({s for t in tables.values() for s in t['subs'] if s not in subs} | {t for v in actors.values() for t in v if t not in tables})
    table_rows = [{'name': k, 'selector': t.get('DropTableName'), 'reason': name(t.get('DropReason'), 'drop reason'),
                   'keepOnUnlock': t.get('NotReplaceOnUnlockCondition'), 'subtables': t['subs']} for k, t in sorted(tables.items())]
    # A placed override names a table by its selector; which table that is depends on the actor's own list.
    placed, unresolved = [], []
    for r in sorted(drops['placed'], key=lambda r: (r['scene'], r['id'], r['actor'])):
        p, picked = r['params'], None
        if 'Drop__DropTable' in p:
            picked = sorted({t for t in actors.get(r['actor'], []) if t in tables and tables[t].get('DropTableName') == p['Drop__DropTable']})
            if len(picked) != 1: unresolved.append(f"{r['scene']}/{r['id']}")
        row = {'scene': r['scene'], 'id': str(r['id']), 'actor': r['actor']}
        for field, key in (('selector', 'Drop__DropTable'), ('item', 'Drop__DropActor'), ('checkItem', 'Drop__CheckActor'), ('substitute', 'Drop__DropActor_Substitute'),
                           ('shownItem', 'DropViewActor'), ('flag', 'ScrubDeku_ItemDropGameDataFlag'), ('event', 'GetEventName'), ('repeatOpen', 'IsEnableRepeatOpen')):
            if key in p: row[field] = p[key]
        if picked: row['tables'] = picked
        placed.append(row)
    sub_rows = [subtable(k, s, rules, name) for k, s in sorted(subs.items())]
    plain = lambda t: not tables[t].get('DropTableName') and tables[t].get('DropReason') is None
    has = lambda k: sum(k in r for r in placed)
    return {
        'build': '1.1.1', 'buildId': BUILD_ID, 'confidence': 'likely',
        'method': 'Read from a local copy of the data files with tools/build_loot_tables.py. Static files only: no drop was watched in the running game. Weights are as stored; no odds are derived.',
        'sources': [{'project': 'tustin2121/OoT26-docs', 'commit': '4466f1a18c955d4e9af4e2b178c8b798f6464495', 'path': 'src/data/1.0.0/drops.json', 'use': 'comparison'},
                    {'project': 'mrissaoussama/oot26-save-editor', 'commit': 'fe630bb3539c88c5525d3e37bc36bd0c203e2815', 'path': 'tools/build_drops.py', 'use': 'candidate names for hashes'}],
        'counts': {'tables': len(tables), 'subtables': len(subs), 'actors': len(actors), 'placed': len(placed), 'placedInPublicTable': BASELINE_PLACED,
                   'placedDistinctIds': len({r['id'] for r in placed}), 'placedWithoutOverride': sum(len(r) == 3 for r in placed),
                   'placedWithSelector': has('selector'), 'placedWithItem': has('item'), 'placedWithCheckItem': has('checkItem'), 'placedWithFlag': has('flag'),
                   'subtableKinds': dict(sorted(Counter(s['kind'] for s in sub_rows).items()))},
        'checks': {'missingReferences': missing, 'selectorsNotResolved': unresolved,
                   'tablesWithoutSubtable': sorted(k for k, t in tables.items() if not t['subs']),
                   'weightSumsNot100': {s['name']: s['weightSum'] for s in sub_rows if s['weightSum'] not in (None, 100)},
                   'actorsWithSeveralPlainTables': sorted(a for a, v in actors.items() if sum(plain(t) for t in v if t in tables) > 1),
                   'tablesOnlyUsedByFoliage': sorted(k for k in tables if not any(k in v for v in actors.values()))},
        'globalRules': rules, 'subtables': sub_rows, 'tables': table_rows,
        'actors': [{'actor': a, 'tables': v} for a, v in sorted(actors.items())],
        'placed': placed, 'hashes': name.rows()}


def dump(data):
    """JSON with one record per line inside top-level lists, so diffs stay readable."""
    one = lambda v: json.dumps(v, ensure_ascii=False)
    parts = []
    for k, v in data.items():
        if isinstance(v, list) and v: parts.append(f'  {one(k)}: [\n' + ',\n'.join('    ' + one(x) for x in v) + '\n  ]')
        elif isinstance(v, dict) and v: parts.append(f'  {one(k)}: {{\n' + ',\n'.join(f'    {one(a)}: {one(b)}' for a, b in v.items()) + '\n  }')
        else: parts.append(f'  {one(k)}: {one(v)}')
    return '{\n' + ',\n'.join(parts) + '\n}\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--romfs'); ap.add_argument('--extract', required=True); ap.add_argument('--out', default=str(REPO / 'data' / 'loot-tables.json'))
    o = ap.parse_args()
    romfs = romfs_from(o.romfs); require_build(romfs)
    data = build(json.loads((Path(o.extract) / 'drops.json').read_text(encoding='utf-8')), romfs.byml(GLOBAL_FILE))
    Path(o.out).write_text(dump(data), encoding='utf-8', newline='\n')
    print(json.dumps({**data['counts'], **data['checks']}, indent=1))


if __name__ == '__main__':
    main()
