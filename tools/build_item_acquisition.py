"""Build data/item-acquisition.json from your own local copy of the game's data files.

    python tools/build_item_acquisition.py --romfs DIR --extract PRIVATE_DIR [--community DIR] [--saves FILE] [--out FILE]

PRIVATE_DIR is what `tools/romfs_extract.py extract` wrote (actors.json and events.json are used).
--community is a folder with the pinned projects as <owner>__<repo>; they are compared with the result and
never fill it in. --saves is a private list of saves as {true32: [key], num: {key: number}}; only totals are
kept. Without them `comparison` and `saveCheck` are null. Nothing here writes a save. See docs/item-acquisition.md.
"""
import argparse, json, re, sys, tomllib
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_loot_tables import BUILD_ID, REPO, dump, stem
from romfs import romfs_from
from romfs_extract import murmur3, require_build

POUCH_TABLE = 'RSDB/PouchActorInfo.Product.111.rstbl.byml.zs'
KEY_LIST = 'GameData/GameDataList.Product.110.byml.zs'
GRANT = 'EventTriggerAddOrRemovePouchContent'
AGE_CHART = 'ReplaceEquipmentForEraChange'
# Chart calls that change what Link has or wears without naming a pouch row themselves.
EFFECT_CALLS = {
    'EventTriggerHealLifeMax': 'refills hearts', 'EventTriggerPlayerHealMPMax': 'refills magic',
    'EventTriggerIncreaseRupee': 'adds rupees', 'EventTriggerPushToEmptyBottle': 'fills an empty bottle',
    'EventTriggerPlayerEquipDynamicEquipmentFromPouch': 'equips from the pouch',
    'EventTriggerSyncPlayerEquipmentAndPouch': 'makes equipment and pouch agree',
    'EventTriggerRequestDeletePlayerEquipmentFromPouch': 'takes equipment out of the pouch'}
CLAWSHOT = {'project': 'hiKareeem/Clawshot', 'commit': 'ae01d560dead9568befd1420af9fcf229ecf2361', 'path': 'src/clawshot/data/item_actors.toml'}
OOTRR = {'project': 'ootrando/ootrr', 'commit': 'ac51690817cffe63d3fb201b8ed88cdb935753e0', 'path': 'data/items.json'}
HOOKSHOT = {'project': 'ItsNotRexed/Hookshot', 'commit': '38b90dfe70abcd9e9a9c09d17b70808c16f0153d', 'path': 'nx2/saveedit/oot_catalog.py'}
RELINK = {'project': 'pixl27/ProjectReLink', 'commit': '54c76d55c8182a9eaca0db82a12c438842236038', 'path': 'gpu/vk/oot_cheat_items.h'}
LONGSHOT = {'project': 'MagicBeanDev/Longshot', 'commit': 'a2dc5385901812d183c4b7f0f9d48b295f17a510', 'path': 'gpu/vk/oot_cheat_items.h'}


def said(v):
    """The table writes the word None for 'nothing'."""
    return None if v in (None, 'None', '') else v


def actors_of(v):
    return [stem(p) for p in v.split(',')] if said(v) else []


def component(actor):
    ref = ((actor or {}).get('components') or {}).get('PouchContentRef')
    return ((actor or {}).get('files') or {}).get(ref) or {} if ref else {}


def links(name, table, actors):
    """Rows this one points at, in the order they are tried."""
    row, comp = table.get(name) or {}, component(actors.get(name))
    out = [('PouchActor', stem(comp['PouchActor']))] if comp.get('PouchActor') else []
    out += [('BundleActor', x) for x in actors_of(row.get('BundleActor'))]
    return out + [(f, x) for f in ('ChildEquipment', 'AdultEquipment') for x in actors_of(row.get(f))]


def save_rows(name, table, actors, owned, seen=()):
    """[(row with an owned key, how it was reached)]. A row with its own key ends the search."""
    if name in owned: return [(name, [])]
    out = []
    for field, x in links(name, table, actors):
        if x == name or x in seen: continue
        for target, path in save_rows(x, table, actors, owned, (*seen, name)):
            if target not in [t for t, _ in out]: out.append((target, [field, *path]))
        # An equipment row can name one item for each age; the other links have a single meaning.
        if out and field not in ('ChildEquipment', 'AdultEquipment'): break
    return out


def same_name(name, owned):
    """The only keyed row with the same name after its first word (Pouch_Hookshot, Item_Hookshot). A guess from the name."""
    if '_' not in name: return None
    tail = name.split('_', 1)[1]
    found = [n for n in owned if n != name and '_' in n and n.split('_', 1)[1] == tail]
    return found[0] if len(found) == 1 else None


def item(name, table, actors, owned, stocked):
    r, c = table[name], component(actors.get(name))
    targets = save_rows(name, table, actors, owned)
    ages = [a for a, f in (('child', 'ChildEquipment'), ('adult', 'AdultEquipment')) if said(r.get(f))]
    return {
        'item': name, 'category': said(r.get('PouchCategory')), 'getType': said(r.get('PouchGetType')), 'specialDeal': said(r.get('PouchSpecialDeal')),
        'ownership': {'keyed': name in owned, 'counted': name in stocked, 'rows': [{'row': t, 'via': p} for t, p in targets],
                      'sameNameGuess': None if targets else same_name(name, owned)},
        'amount': r.get('BundleActorNum'), 'bundleOf': actors_of(r.get('BundleActor')),
        'usable': {'assignAs': said(r.get('AssignableItem')), 'equipmentNamedFor': ages, 'riding': r.get('IsUsableSelectItemRiding'),
                   'inWater': r.get('IsUsableSelectItemInWater'), 'isUsable': r.get('IsUsable')},
        'capacity': {'group': said(r.get('MaxNumGameData')), 'fixed': r.get('FixedMaxNum'), 'firstBag': stem(r['SmallBagActor']) if said(r.get('SmallBagActor')) else None,
                     'raisesTo': r.get('AfterExpansionMaxNum'), 'raises': actors_of(r.get('ExpansionMaxNumActor')), 'fillsOnGet': r.get('IsItemStockMaxIfGet')},
        'upgrade': {'ability': said(r.get('ExpansionAvility')), 'magicMax': r.get('MPMax'), 'liftGrade': said(r.get('LiftableGrade')), 'diveDepth': r.get('DiveDepth')},
        'pickup': {'autosave': r.get('IsAutoSaveAfterGet'), 'takenOnTouch': c.get('DefaultAutoGet'), 'sceneEveryTime': c.get('PlayGetEventManyTimes'),
                   'sceneWhenFull': c.get('IsPlayGetEventPouchMax'), 'magic': r.get('MPRecover'), 'hearts': r.get('HitPointRecover')}}


def chart_grants(rows):
    out = []
    for r in rows:
        if r['call'] != GRANT: continue
        p = r['params']; who = p.get('Actor')
        fixed = isinstance(who, str)
        out.append({'chart': r['flow'], 'entries': r['from'], 'item': who if fixed else None, 'argument': None if fixed else (who or {}).get('argument'),
                    'count': p.get('Num'), 'equipDirect': p.get('IsEquipDIrect')})
    return sorted(out, key=lambda g: (g['chart'], g['item'] or '', g['entries']))


def chart_effects(rows):
    c = Counter((r['call'], r['flow']) for r in rows if r['call'] in EFFECT_CALLS)
    return [{'call': k, 'effect': EFFECT_CALLS[k], 'charts': [{'chart': f, 'steps': n} for (x, f), n in sorted(c.items()) if x == k]} for k in EFFECT_CALLS]


def age_change(rows):
    """What the age change chart copies, sets and asks. The order of the steps is described in the docs."""
    mine = [r for r in rows if r['flow'] == AGE_CHART]
    pick = lambda call, *fields: [{k: r['params'].get(f) for k, f in fields} for r in mine if r['call'].startswith(call)]
    unique = lambda v: [json.loads(x) for x in sorted({json.dumps(i) for i in v})]
    return {'chart': AGE_CHART, 'copies': unique(pick('EventTriggerCopyGameData', ('from', 'SrcGameDataName'), ('to', 'DstGameDataName'))),
            'sets': unique([{'key': x['key'], 'value': json.dumps(x['value'])} for x in pick('EventTriggerSetGameData', ('key', 'GameDataName'), ('value', 'Value'))]),
            'needsHeld': sorted({r['params']['Actor'] for r in mine if r['call'] == 'EventQueryIsExistInPouch'})}


def compare(items, claims):
    """claims: {source key: (source, [(label, item, amount or None)])}."""
    by, out = {i['item']: i for i in items}, []
    for source, rows in claims:
        names = sorted({n for _, n, _ in rows})
        out.append({'source': source, 'names': len(names), 'notInTable': [n for n in names if n not in by],
                    'noKeyOfItsOwn': [{'item': n, 'ownedAs': [t['row'] for t in by[n]['ownership']['rows']], 'sameNameGuess': by[n]['ownership']['sameNameGuess']} for n in names if n in by and not by[n]['ownership']['keyed']],
                    'amounts': sum(q is not None for *_, q in rows),
                    'amountDiffers': [{'label': l, 'item': n, 'theirs': q, 'table': by[n]['amount']} for l, n, q in rows if q is not None and n in by and by[n]['amount'] != q]})
    return out


def community(root):
    read = lambda s: (Path(root) / s['project'].replace('/', '__') / s['path']).read_text(encoding='utf-8')
    claw = tomllib.loads(read(CLAWSHOT))['items']
    rando = json.loads(read(OOTRR))['items']
    header = lambda s: [('', n, None) for n in re.findall(r'OOT_ITEM\("(?:[^"\\]|\\.)*",\s*"([^"]+)"', read(s))]
    block = read(HOOKSHOT).split('ITEMS = (', 1)[1].split('\n)', 1)[0]
    return [(CLAWSHOT, [(k, v['actor'] if isinstance(v, dict) else v, None) for k, v in claw.items()]),
            (OOTRR, [(i['name'], i['actor'], i.get('qty')) for i in rando if i.get('actor')]),
            (HOOKSHOT, [('', n, None) for n in re.findall(r"^\s*\('(\w+)'", block, re.M)]),
            (RELINK, header(RELINK)), (LONGSHOT, header(LONGSHOT))]


def held(saves, owned, stocked):
    """Owned flag against held count over saves [{'true32': [...], 'num': {...}}]. Totals only, nothing per save."""
    out = []
    for n in sorted(owned & stocked):
        o, k, c = murmur3(f'IsGet.{n}'), murmur3(f'PouchData.{n}.StockNum'), Counter()
        for s in saves: c[o in s['true32'], bool(s['num'].get(str(k)))] += 1
        out.append((n, c))
    return {'saves': len(saves), 'rowsWithBothKeys': len(out), 'ownedAndHeld': sum(c[True, True] for _, c in out), 'heldNotOwned': sum(c[False, True] for _, c in out),
            'ownedNoneHeld': [{'item': n, 'saves': c[True, False]} for n, c in out if c[True, False]]}


def build(pouch, actors, rows, key_hashes, claims=None, saves=None):
    table = {r['__RowId']: r for r in pouch}
    owned = {n for n in table if murmur3(f'IsGet.{n}') in key_hashes}
    stocked = {n for n in table if murmur3(f'PouchData.{n}.StockNum') in key_hashes}
    items = [item(n, table, actors, owned, stocked) for n in sorted(table)]
    grants = chart_grants(rows)
    return {
        'build': '1.1.1', 'buildId': BUILD_ID, 'confidence': 'likely',
        'method': 'Item table, pouch component files, key list and event charts read from local data files. Nothing was picked up in the running game. null means the file does not say; it never means zero or no.',
        'related': ['items.json', 'equipment-and-dpad.json', 'grant-and-warp-paths.json', 'write-recipes.json', 'shop-stock.json', 'chest-evidence.json'],
        'counts': {'items': len(items), 'withOwnedKey': len(owned), 'withCountKey': len(stocked),
                   'pointToAnotherRow': sum(not i['ownership']['keyed'] and bool(i['ownership']['rows']) for i in items),
                   'noOwnedRowFound': sum(not i['ownership']['rows'] for i in items), 'sameNameGuesses': sum(bool(i['ownership']['sameNameGuess']) for i in items),
                   'bundles': sum(bool(i['bundleOf']) for i in items),
                   'autosave': sum(bool(i['pickup']['autosave']) for i in items),
                   'chartGrants': len(grants), 'chartGives': sum((g['count'] or 0) > 0 for g in grants), 'chartTakes': sum((g['count'] or 0) < 0 for g in grants),
                   'chartItemFromCaller': sum(g['item'] is None for g in grants)},
        'items': items, 'chartGrants': grants, 'chartEffects': chart_effects(rows), 'ageChange': age_change(rows),
        'saveCheck': held(saves, owned, stocked) if saves else None,
        'comparison': compare(items, claims) if claims else None}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--romfs', required=True); ap.add_argument('--extract', required=True); ap.add_argument('--community'); ap.add_argument('--saves')
    ap.add_argument('--out', default=str(REPO / 'data' / 'item-acquisition.json'))
    o = ap.parse_args()
    r, ex = romfs_from(o.romfs), Path(o.extract)
    require_build(r)
    load = lambda n: json.loads((ex / n).read_text(encoding='utf-8'))
    hashes = {k['Hash'] for rows in r.byml(KEY_LIST)['Data'].values() for k in rows}
    data = build(r.byml(POUCH_TABLE), load('actors.json')['actors'], load('events.json')['rows'], hashes, community(o.community) if o.community else None,
                 json.loads(Path(o.saves).read_text(encoding='utf-8')) if o.saves else None)
    Path(o.out).write_text(dump(data), encoding='utf-8', newline='\n')
    print(json.dumps(data['counts']))


if __name__ == '__main__':
    main()
