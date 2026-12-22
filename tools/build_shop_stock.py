"""Build data/shop-stock.json from your own local copy of the game's data files.

    python tools/build_shop_stock.py --romfs DIR --extract PRIVATE_DIR [--community DIR] [--out data/shop-stock.json]

PRIVATE_DIR is what `tools/romfs_extract.py extract` wrote (actors.json and events.json are used).
--community is a folder with the two pinned projects as <owner>__<repo>; they are compared with the
result and never fill it in. Without it `comparison` is null. See docs/shop-stock.md.
"""
import argparse, json, struct, sys, tomllib
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evfl
from build_loot_tables import BUILD_ID, REPO, dump, stem
from romfs import SHARED_PACK, FormatError, Params, file_path, romfs_from
from romfs_extract import murmur3, require_build

POUCH_TABLE = 'RSDB/PouchActorInfo.Product.111.rstbl.byml.zs'
DAY_CHANGE = 'Sequence/ResetGameDataOnDayChange.module.ainb'
MASTER_QUEST = '_MQ'
BOTTLES = ('Bug', 'Fish', 'BlueFire', 'Poe', 'BigPoe')
# Item kinds of the display shop chart. The chart only has numbers; the items are inferred from the flag each one checks.
KINDS = {2: ('Deku Seeds', 'Shop_DekuSeed'), 3: ('arrows', 'Shop_Arrow'), 4: ('bombs', 'Shop_BombBundle'), 5: ('bottle contents', 'Shop_Bottle_')}
CLAWSHOT = {'project': 'hiKareeem/Clawshot', 'commit': 'ae01d560dead9568befd1420af9fcf229ecf2361', 'path': 'src/clawshot/data/shops.toml'}
OOTRR = {'project': 'ootrando/ootrr', 'commit': 'ac51690817cffe63d3fb201b8ed88cdb935753e0', 'path': 'data/shops.json'}


def presence(actor):
    p = actor.get('Presence')
    return {'flag': p['FlagName'], 'mustBe': not p.get('IsNegation', False)} if p and p.get('FlagName') else None


def goods(shop, pouch):
    """The shelves of one shop parameter file. Price = BuyingPrice + PriceOffset (an inference, see the docs)."""
    out = []
    for i, g in enumerate(shop.get('GoodsList') or []):
        item, release = stem(g['Actor']), g.get('Release') or {}
        base, offset = (pouch.get(item) or {}).get('BuyingPrice'), g.get('PriceOffset') or 0
        price = None if base is None else base + offset
        out.append({'index': i, 'item': item, 'basePrice': base, 'offset': offset, 'price': price,
                    'discounts': [{'flag': c['GameDataFlag'], 'offset': c['PriceOffset'], 'price': None if price is None else price + c['PriceOffset']}
                                  for c in g.get('ConditionalPriceOffsetList') or []],
                    'stock': g.get('StockNum'),
                    'releaseFlag': release.get('ReleaseGameData') or None if release.get('IsCheckReleaseGameData') else None,
                    'soldOutFlag': release.get('SoldOutGameData') or None if release.get('IsCheckSoldOutGameData') else None})
    return out


def shelves(file, scene, keepers, shops):
    """Placed keepers of one scene file, joined to their shelf objects by the ForSale links."""
    by_id, owners, rows, problems = {a['Hash']: a for a in scene.get('Actors') or []}, [], [], []
    for a in scene.get('Actors') or []:
        if a['Gyaml'] not in keepers: continue
        member = keepers[a['Gyaml']]
        links = [by_id[l['Dst']] for l in a.get('Links') or [] if l.get('Name') == 'ForSale' and l.get('Dst') in by_id]
        placed = {}
        for x in links: placed.setdefault((x.get('Dynamic') or {}).get('ShopItemIndex', 0), []).append(x)
        owners.append({'file': file, 'id': str(a['Hash']), 'actor': a['Gyaml'], 'params': stem(member), 'presence': presence(a), 'shelves': len(links)})
        for g in shops[member]:
            found = placed.pop(g['index'], [])
            if len(found) != 1 or found[0]['Gyaml'] != g['item']:
                problems.append(f"{file} {a['Gyaml']} {g['index']}"); continue
            counter = f"Shop_SoldNum.{a['Gyaml']}.{g['index']}"
            rows.append({'file': file, 'id': str(found[0]['Hash']), 'owner': a['Gyaml'], 'ownerId': str(a['Hash']), **g,
                         'presence': presence(found[0]), 'counter': counter, 'counterHash': murmur3(counter)})
        problems += [f"{file} {a['Gyaml']} unlisted {i}" for i in placed]
    return owners, rows, problems


def kind_gates(flow):
    """What the chart checks per item kind before it lets you pick an item."""
    events, start = flow['events'], flow['entries']['SelectItem_CheckAvailable']
    out = []
    for kind, at in events[start]['cases']:
        e = events[at]
        if e.get('call') == 'EventQueryCheckBuyResult': continue  # the general check every kind gets
        label = KINDS.get(kind)
        out.append({'kind': kind, 'items': label[0] if label else None, 'query': e['call'], 'flag': e['params'].get('GameDataName')})
    return out


def talk_sales(name, flow):
    """Prices written in an event chart: a call that passes a literal Price."""
    events, reach, asked = flow['events'], evfl.reach(flow), {}
    for e in events:  # a switch on the selected item's name; case 0 means it matches
        if e.get('call') == 'EventQueryIsGameDataString64':
            for case, at in e['cases']:
                if case == 0: asked.setdefault(at, set()).add(e['params'].get('Value'))
    out = []
    for i, e in enumerate(events):
        p = e.get('params') or {}
        if e['type'] not in ('subflow', 'callswitch') or not isinstance(p.get('Price'), int) or e['entry'].startswith('AfterPayment'): continue
        item = next((p[k] for k in ('Actor', 'ActorName', 'DisplayActor') if isinstance(p.get(k), str)), None)
        choice = sorted(asked.get(i, []))
        out.append({'chart': name, 'from': reach.get(i, []), 'calls': e['entry'], 'item': item, 'offer': choice[0] if len(choice) == 1 else None, 'price': p['Price']})
    return out


def reset_types(b):
    """Integer inputs named ResetType in an AINB 0x408 file. Only what this one question needs."""
    if b[:4] != b'AIB ' or b[4:6] != b'\x08\x04': raise FormatError('not an AINB 0x408 file')
    u = lambda o: struct.unpack_from('<I', b, o)[0]
    names, table, out = u(0x24), u(0x34), []
    for o in range(u(table), u(table + 4), 16):
        at = names + u(o)
        if b[at:b.index(0, at)] == b'ResetType': out.append(struct.unpack_from('<i', b, o + 12)[0])
    return out


def compare(rows, clawshot, ootrr):
    mine = {(r['file'], r['ownerId'], r['index']): r for r in rows}
    claw = []
    for s in clawshot['slot']:
        r = mine.get((s['file'], s['owner_id'], s['index']))
        if r is None: claw.append({'id': s['id'], 'field': 'shelf', 'here': None, 'there': s['owner']}); continue
        for field, key in (('id', 'id'), ('item', 'vanilla_item'), ('price', 'price')):
            if r[field] != s[key]: claw.append({'id': s['id'], 'field': field, 'here': r[field], 'there': s[key]})
    counters, rr, named = {}, [], set()
    for r in rows: counters.setdefault(r['counter'], []).append(r)
    for s in ootrr['slots']:
        for c in s['counters']:
            named.add(c)
            for r in counters.get(c) or [{'item': None, 'price': None}]:
                for field, key in (('item', 'actor'), ('price', 'price')):
                    if r[field] != s[key]: rr.append({'id': c, 'field': field, 'here': r[field], 'there': s[key]})
    return {'clawshot': {**CLAWSHOT, 'records': len(clawshot['slot']), 'differences': claw},
            'ootrr': {**OOTRR, 'records': len(ootrr['slots']), 'counters': len(named), 'placedShelvesCovered': sum(len(counters.get(c, [])) for c in named),
                      'differences': rr, 'countersNotCovered': sorted(set(counters) - named)}}


def build(romfs, extract, community=None):
    shared, pouch = romfs.pack(SHARED_PACK), {r['__RowId']: r for r in romfs.byml(POUCH_TABLE)}
    actors = json.loads((extract / 'actors.json').read_text(encoding='utf-8'))['actors']
    keepers = {n: a['components']['ShopRef'] for n, a in actors.items() if a['components'].get('ShopRef')}
    raw = {}
    for n, ref in keepers.items():
        if ref not in raw: raw[ref] = Params(romfs.actor_pack(n), shared).resolved(file_path(ref))
    shops = {ref: goods(s, pouch) for ref, s in raw.items()}
    files = romfs.files('Banc', '.bcett.byml.zs')
    owners, rows, problems, scrubs = [], [], [], []
    for f in files:
        if MASTER_QUEST in f: continue
        scene = romfs.byml(f)
        if not isinstance(scene, dict): continue
        o, r, p = shelves(f, scene, keepers, shops)
        owners += o; rows += r; problems += p
        for a in scene.get('Actors') or []:
            if a['Gyaml'].startswith('Enemy_Scrub_Business') and '_Leaf' not in a['Gyaml']:
                d = a.get('Dynamic') or {}
                scrubs.append({'file': f, 'id': str(a['Hash']), 'actor': a['Gyaml'], 'event': d.get('TalkEventName'),
                               'offers': [d[k] for k in (f'ScrubBusiness_ShopItemActorName{i}' for i in range(3)) if d.get(k)]})
    chart = lambda n: evfl.flows(romfs.read(f'Event/EventFlow/{n}.bfevfl.zs'))[0]
    calls = json.loads((extract / 'events.json').read_text(encoding='utf-8'))
    sales = [s for n in sorted(calls['flows']) for s in talk_sales(n, chart(n))]
    fees = [{'entry': r['from'][0], 'price': r['params']['Value']} for r in calls['rows']
            if r['flow'] == 'Npc_Hylia_023_Shop_Child' and r['call'] == 'EventQueryHasRuppe' and isinstance(r['params'].get('Value'), int)]
    buys = [{'keeper': stem(ref), 'content': next((b for b in BOTTLES if murmur3(b) == h), f'hash:{h}')} for ref, s in raw.items() for h in s.get('BottlesList') or []]
    for b in buys: b['sellingPrice'] = (pouch.get('Item_Bottle_' + b['content']) or {}).get('SellingPrice')
    result = None
    if community:
        result = compare(rows, tomllib.loads((community / 'hiKareeem__Clawshot' / CLAWSHOT['path']).read_text(encoding='utf-8')),
                         json.loads((community / 'ootrando__ootrr' / OOTRR['path']).read_text(encoding='utf-8')))
    rows.sort(key=lambda r: (r['file'], r['owner'], r['index']))
    return {
        'build': '1.1.1', 'buildId': BUILD_ID, 'confidence': 'likely',
        'method': 'Read from a local copy of the data files with tools/build_shop_stock.py. Static files only: nothing was bought in the running game. Community tables are compared, never used as input.',
        'counts': {'shopParameterFiles': len(raw), 'placedKeepers': len(owners), 'keepersWithShelves': sum(o['shelves'] > 0 for o in owners), 'shelves': len(rows),
                   'soldCounters': len({r['counter'] for r in rows}), 'limitedShelves': sum((r['stock'] or 0) > 0 for r in rows), 'unknownStock': sum(r['stock'] is None for r in rows),
                   'withoutBasePrice': sum(r['basePrice'] is None for r in rows), 'withFixedOffset': sum(r['offset'] != 0 for r in rows), 'withDiscount': sum(bool(r['discounts']) for r in rows),
                   'scrubs': len(scrubs), 'talkSales': len(sales), 'sceneFiles': len(files), 'masterQuestFilesSkipped': sum(MASTER_QUEST in f for f in files)},
        'linkProblems': problems,
        'restock': {'counterResetValue': 2, 'counterResetSource': 'data/gamedatalist-record-formats.json: 104 of the 105 keys with reset value 2 are Shop_SoldNum counters',
                    'module': DAY_CHANGE, 'moduleResetTypes': reset_types(romfs.read(DAY_CHANGE)),
                    'reading': 'The module that runs on a day change resets type 1. Read as a bit number, type 1 is mask 2, which is the counters\' value.'},
        'kindGates': kind_gates(chart('DisplayShop')), 'keepers': owners, 'shelves': rows, 'maskFees': sorted(fees, key=lambda f: f['price']),
        'bottleBuyers': buys, 'scrubs': scrubs, 'talkSales': sales, 'comparison': result}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--romfs'); ap.add_argument('--extract', required=True, type=Path); ap.add_argument('--community', type=Path)
    ap.add_argument('--out', default=str(REPO / 'data' / 'shop-stock.json'))
    o = ap.parse_args()
    romfs = romfs_from(o.romfs); require_build(romfs)
    data = build(romfs, o.extract, o.community)
    Path(o.out).write_text(dump(data), encoding='utf-8', newline='\n')
    print(json.dumps({**data['counts'], 'linkProblems': data['linkProblems'], 'restock': data['restock']['moduleResetTypes'], 'comparison': data['comparison']}, indent=1))


if __name__ == '__main__':
    main()
