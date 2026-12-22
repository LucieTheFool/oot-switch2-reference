#!/usr/bin/env python3
"""Build data/location-checks.json: every community location record, checked against the game's own files.

For each record: what the file gives, which saved flag remembers it, whether it is a check at all, and which
checklist row already covers it. It only links to data/checklist.json and data/randomizer-crossref.json and
never changes them; ideas for changes are listed under `deltas`.

    python tools/build_location_checks.py --romfs R --extract E --community S --saves saves.json
"""
import argparse, collections, json, re, tomllib
from pathlib import Path
import evfl
from romfs import Romfs
from romfs_extract import murmur3
from world_common import REPO, sources, write

BUILD_ID = 'E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348'
KEY_LIST = 'GameData/GameDataList.Product.110.byml.zs'
CLAWSHOT, OOTRR = 93, 89
TRAP_ACTOR = 'Obj_TBox_A_04'
SURVIVES = 24                      # docs/reset-types.md: this reset value outlasts an area change
SCRUB_ONCE = ('_Heart_', '_DekuStickPouch_', '_DekuNutsPouch_')   # sales whose chart sets a flag of its own
GRANT_ITEM = ('ReveiveItem', 'ActorName', 'Actor', 'TakenRewardActor', 'BottleItem')   # the first name is the game's own spelling
ASKS = ('EventQueryIsGameDataBool', 'EventQueryIsGameDataBoolExp')
# Reward name in a scene or chart -> checklist row of the item it becomes. Only names whose own IsGet key does not match.
ITEM_ROWS = {
    'Item_Gauntlet_Goron': 'items.gorons_bracelet', 'Item_Gauntlet_Silver': 'items.silver_gauntlets', 'Item_Gauntlet_Gold': 'items.golden_gauntlets',
    'Item_GlassTruth': 'items.lenses_of_truth', 'Item_Range_Bow': 'items.fairy_bow', 'Item_Range_SlingShot': 'items.fairy_slingshot',
    'Item_Sword_Kokiri': 'equipment.kokiri_sword', 'Item_Shield_Mirror': 'equipment.mirror_shield', 'Item_HeavyBoot': 'equipment.iron_boots',
    'Item_HoverBoot': 'equipment.hover_boots', 'TBox_Shield_Hylian': 'equipment.hylian_shield', 'TBox_Shield_Deku': 'equipment.deku_shield',
    'Obj_Shield_Deku': 'equipment.deku_shield', 'Obj_Armor_Goron': 'equipment.goron_tunic', 'Obj_Armor_Zora': 'equipment.zora_tunic',
    'Item_Sword_Biggoron': 'equipment.biggorons_sword', 'Shop_Sword_Giant': 'equipment.giants_knife', 'Item_Mask_Truth': 'masks.mask_of_truth'}
# A bottle is a bottle everywhere, so these go by the chart that gives it.
BOTTLE_ROWS = {'Npc_Hylia_020_Shop_Child': 'bottles.potion_shop_bottle', 'Npc_Hylia_048_BottleShop': 'bottles.poe_collector_bottle'}
EVENT_ROWS = {'GatheringTokenGold/Event215': 'skulltula_rewards.100_tokens_gold_rupee_200_rupees_repeatable'}


def ages(scenes):
    """Ages named by the scene files an object is placed in; None when no file name says."""
    found = {a for s in scenes for a in ('Child', 'Adult') if f'_{a}' in s}
    return sorted(found) or None


def grant(flow, event, stored=lambda name: True):
    """{reward, sets, ifClear, ifSet} of one event, following straight lines only; None when the chart has no such event.

    sets: flags set right after the reward. ifClear / ifSet: the reward is on the "no" / "yes" side of a question
    about this flag, so it is the first prize / the one paid when the first is already taken. Flags the game does
    not save are left out.
    """
    events = flow['events']
    at = next((i for i, e in enumerate(events) if e['name'] == event), None)
    if at is None: return None
    p = events[at].get('params') or {}
    out = {'reward': next((p[k] for k in GRANT_ITEM if isinstance(p.get(k), str)), None), 'sets': set(), 'ifClear': set(), 'ifSet': set()}
    if out['reward'] is None and isinstance(p.get('GetRupee'), int): out['reward'] = f"GetRupee={p['GetRupee']}"
    if isinstance(p.get('GameDataName'), str): out['sets'].add(p['GameDataName'])   # handed to the chart that pays the reward
    i = at
    for _ in range(12):
        i = events[i].get('next', evfl.NONE)
        if i == evfl.NONE or events[i]['type'] not in ('action', 'subflow', 'join'): break
        q = events[i].get('params') or {}
        if events[i].get('call') == 'EventTriggerSetGameDataBool' and q.get('Value') is True and isinstance(q.get('GameDataName'), str): out['sets'].add(q['GameDataName'])
    for e in events:
        name = (e.get('params') or {}).get('GameDataName')
        if e.get('call') not in ASKS or not isinstance(name, str): continue
        for value, target in e.get('cases', []):
            if target == at: out['ifSet' if value == 0 else 'ifClear'].add(name)
    return {k: v if k == 'reward' else sorted(n for n in v if stored(n)) for k, v in out.items()}


def flag_of(kind, i, keys32, keys64):
    """The saved flag of a placed object: {key, form, reset, survives}, or None when the key list has none."""
    if kind in ('chest', 'treasure_game_box', 'treasure_game_reward'):
        k = murmur3(f'IsTreasureBoxOpen.{i}')
        if k in keys32: return {'key': f'0x{k:08X}', 'form': 'IsTreasureBoxOpen.<id>', 'reset': keys32[k], 'survives': keys32[k] == SURVIVES}
    for key, form in ((i, 'id'), (i ^ 2, 'id xor 2')):
        # A scrub's own ID is its "beaten" state, which an area change clears; the other form is the one that stays.
        if key in keys64 and not (kind == 'scrub' and form == 'id'):
            return {'key': f'0x{key:016X}', 'form': form, 'reset': keys64[key], 'survives': keys64[key] == SURVIVES}
    return None


def classify(kind, actor, params, shelf, given):
    """(class, reason) from the game files alone. `given` is grant()'s answer for events."""
    if actor == TRAP_ACTOR: return 'trap', 'the chest actor is the trap version; it names no reward'
    if kind == 'treasure_game_box': return 'session', 'a box of the chest game; the file marks it as one that can be opened again'
    if kind == 'shop_slot':
        if (shelf or {}).get('item', '').startswith('Shop_Mask'): return 'loan', 'mask shop shelf; the masks are lent, the quest has its own rows'
        if shelf is None: return 'unsettled', 'no shelf data'
        return ('repeatable', 'shop shelf without a stock limit') if shelf['stock'] == -1 else ('repeatable', 'limited shelf; its sold counter resets each day')
    if kind == 'scrub':
        if any(p in params.get('TalkEventName', '') for p in SCRUB_ONCE): return 'check', 'one-time sale'
        return 'repeatable', 'sells goods that can be bought again'
    if given is not None:
        if given['ifSet'] and not given['ifClear'] and (not given['sets'] or set(given['ifSet']) & set(given['sets'])): return 'repeatable', 'paid when the first prize is already taken'
        if given['sets'] or given['ifClear']: return 'check', 'the chart asks for or sets a saved flag at the reward'
        return 'unsettled', 'no saved flag directly before or after the reward in the chart'
    return 'check', 'a placed object with a reward'


def twins(rows, near=0.5):
    """{id: first id} for placed records with the same reward at the same spot in the child and adult version of one area."""
    out, seen = {}, collections.defaultdict(list)
    for r in rows:
        if not r['pos']: continue
        area = r['scene'].split('_')[0]
        for other in seen[area, r['actor'], r['reward']]:
            if other['scene'] != r['scene'] and sum((a - b) ** 2 for a, b in zip(r['pos'], other['pos'])) ** 0.5 < near:
                out[r['id']] = other['id']; break
        else: seen[area, r['actor'], r['reward']].append(r)
    return out


def checklist_keys(checklist):
    """{32- or 64-bit key: [row ids]} of every key named by the checklist."""
    out = collections.defaultdict(list)
    for e in checklist['entries']:
        for k in e['keys']:
            if k.get('hash') and e['id'] not in out[int(k['hash'], 16)]: out[int(k['hash'], 16)].append(e['id'])
    return out


def saved(saves):
    """Per save file: (true 32-bit keys, set 64-bit flags)."""
    num = lambda v: int(v, 16) if str(v).startswith('0x') else int(v)
    return [({num(k) for k in s['true32']}, {num(k) for k in s['b64']}) for s in saves]


def build(romfs, scenes, claw, non_checks, ootrr, crossref, checklist, shelves, saves):
    data = romfs.byml(KEY_LIST)['Data']
    keys64 = {e['Hash']: e['ResetTypeValue'] for e in data['Bool64bitKey']}
    keys32 = {e['Hash']: e['ResetTypeValue'] for t, rows in data.items() if t != 'Bool64bitKey' for e in rows}
    unsaved = {e['Hash'] for rows in data.values() for e in rows if e.get('SaveFileIndex') == -1}
    stored = lambda name: murmur3(name) not in unsaved
    placed = collections.defaultdict(list)
    for o in scenes: placed[o['id']].append(o)
    theirs = collections.defaultdict(list)
    for x in ootrr:
        for r in x['refs']: theirs[r['hash']].append(x)
    ours = {l['id']: l for l in crossref['locations'] if l['source'] == 'clawshot' and l['catalog'].endswith('/locations.toml')}
    by_key, held, flows = checklist_keys(checklist), saved(saves), {}
    row_ids = {e['id'] for e in checklist['entries']}
    records = []
    for x in claw:
        i, kind = x['id'], x['kind']
        link = ours.get(i, {'checklist': [], 'flags': []})
        actor = pos = reward = flag = given = None
        params, where = {}, []
        if i.isdigit():
            objects = placed.get(int(i), [])
            if objects:
                o = objects[0]
                actor, pos, params, where = o['actor'], o['pos'], o['params'], sorted({p['scene'] for p in objects})
                if kind == 'scrub': reward = params.get('ScrubBusiness_ShopItemActorName0')
                elif kind == 'gold_skulltula': reward = 'Obj_Token_Gold'
                else: reward = params.get('Drop__DropActor') or (None if 'TBox' in actor else actor)
            flag = flag_of(kind, int(i), keys32, keys64)
        else:
            file, event = i.rsplit('/', 1)
            if file not in flows: flows[file] = evfl.flows(romfs.read(f'Event/EventFlow/{file}.bfevfl.zs'))[0]
            given = grant(flows[file], event, stored) or {'reward': None, 'sets': [], 'ifClear': [], 'ifSet': []}
            reward = given['reward']
        cls, why = classify(kind, actor, params, shelves.get(i), given if not i.isdigit() else None)
        if i.isdigit() and not where: cls, why = 'unsettled', 'the ID is not placed in build 1.1.1'
        names = sorted({n for k in ('sets', 'ifClear', 'ifSet') for n in given[k]} if given else set())
        gate = {k: given[k] for k in ('sets', 'ifClear', 'ifSet') if given[k]} if given else None
        community = sorted({f['name'] for f in link['flags'] if f.get('name')} - set(names))
        rows = set(link['checklist'])
        for n in ((given['sets'] + given['ifClear']) if given and cls == 'check' else []): rows |= set(by_key.get(murmur3(n), []))
        if flag: rows |= set(by_key.get(int(flag['key'], 16), []))
        item = reward or x.get('vanilla_item') or None
        item_rows = set(by_key.get(murmur3(f'IsGet.{item}'), [])) if item else set()
        named = EVENT_ROWS.get(i) or ITEM_ROWS.get(item) or (BOTTLE_ROWS.get(i.split('/')[0]) if item == 'Item_Bottle' else None)
        if named: item_rows.add(named)
        if not item_rows <= row_ids: raise ValueError(f'{i}: unknown checklist row')
        k = int(flag['key'], 16) if flag else 0
        records.append({
            'id': i, 'name': x['name'], 'kind': kind, 'class': cls, 'reason': why, 'sameAs': None,
            'scenes': where or None, 'actor': actor, 'pos': pos, 'scene': where[0] if where else '',
            'reward': reward, 'communityReward': x.get('vanilla_item') or None,
            'age': ages(where), 'flag': flag, 'chartFlags': gate or None, 'communityFlags': community or None,
            'savesSet': sum(k in (b if k > 0xFFFFFFFF else a) for a, b in held) if flag else (sum(any(murmur3(n) in a for n in names) for a, _ in held) if names else None),
            'communityClass': non_checks['world'].get(x['name']) or ('repeat' if i in non_checks['repeat_scrubs'] or i == non_checks.get('repeat_prize') else None),
            'ootrr': [{'name': t['name'], 'grade': t['conf'], 'age': t.get('age')} for t in theirs.get(i, [])] or None,
            'checklist': sorted(rows), 'itemRows': sorted(item_rows - rows)})
    same = twins([r for r in records if r['kind'] in ('chest', 'scrub')])
    first = {}
    for r in records:      # the same reward behind the same saved flag, or the same song taught twice
        if r['id'].isdigit() or r['id'].startswith('Dm_SY_Ocarina/') or r['class'] not in ('check', 'unsettled'): continue
        gate = r['chartFlags'] or {}
        for key in [r['reward']] if r['kind'] == 'song' else [(r['reward'], n) for k in ('ifClear', 'sets') for n in gate.get(k, []) if r['reward']]:
            if first.setdefault(key, r['id']) != r['id']: same.setdefault(r['id'], first[key])
    for r in records:
        if r['id'].startswith('Dm_SY_Ocarina/') and r['reward'] in first: same[r['id']] = first[r['reward']]
        if r['id'] in same and r['class'] in ('check', 'unsettled'):
            r.update({'class': 'same-check', 'reason': 'the same reward as another record', 'sameAs': same[r['id']]})
        elif r['kind'] == 'song' and r['class'] == 'unsettled': r.update({'class': 'check', 'reason': 'teaches a song; the song has its own saved item flag'})
        elif r['id'] in EVENT_ROWS: r.update({'class': 'repeatable', 'reason': 'its checklist row says it is repeatable'})
        elif r['class'] == 'unsettled' and (r['checklist'] or r['itemRows']): r.update({'class': 'check', 'reason': 'gives an item the checklist already follows'})
        elif r['class'] == 'unsettled' and r['communityFlags']: r['reason'] += '; a community project names one'
        elif r['class'] == 'check' and r['communityClass']: r.update({'class': 'unsettled', 'reason': f"the files look like a check, a community project says {r['communityClass']}"})
        r['covered'] = 'row' if r['checklist'] else 'item-row' if r['itemRows'] else 'none'
        for k in ('pos', 'scene'): del r[k]
    known = {r['id'] for r in records}
    extra = [{'ids': [r['hash'] for r in x['refs']], 'name': x['name'], 'kind': x['kind'], 'grade': x['conf'],
              'placed': all(int(r['hash']) in placed for r in x['refs']), 'reset': sorted({keys64[int(r['hash'])] for r in x['refs'] if int(r['hash']) in keys64}) or None}
             for x in ootrr if not any(r['hash'] in known for r in x['refs'])]
    traps = [{'id': str(i), 'scene': o[0]['scene'], 'inRecords': str(i) in known, 'key': (flag_of('chest', i, keys32, keys64) or {}).get('key')} for i, o in sorted(placed.items()) if o[0]['actor'] == TRAP_ACTOR]
    return records, extra, traps, deltas(records, traps, checklist)


def deltas(records, traps, checklist):
    """Ideas for the maintainer. Nothing here is applied anywhere."""
    new = [r for r in records if r['class'] == 'check' and r['covered'] == 'none']
    pick = lambda *kinds, rows=new: [r['id'] for r in rows if r['kind'] in kinds]
    dungeon = lambda r: str(r['reward']).startswith(('Item_Dungeon', 'Obj_Dungeon'))
    out = [
        ('chests-dungeon-items', [r['id'] for r in new if r['kind'] == 'chest' and dungeon(r)], 'Chests with a small key, boss key, map or compass. Could be listed as chests; the checklist has no dungeon item rows.'),
        ('chests-other', [r['id'] for r in new if r['kind'] == 'chest' and not dungeon(r)], 'Chests with rupees, ammunition or other goods. Could be listed; each has its own open flag that stays set.'),
        ('chests-with-an-item-row', [r['id'] for r in records if r['kind'] == 'chest' and r['class'] == 'check' and r['covered'] == 'item-row'], 'Chests whose item has a row, but the chest itself has none. Deku Shield chests are the clearest case: four chests, one row.'),
        ('keys-lying-around', pick('freestanding'), 'Small keys outside chests. No saved flag of their own was found in the key list.'),
        ('one-time-sales', pick('scrub'), 'One-time scrub sales without a row.'),
        ('gifts-with-a-flag', pick('npc_gift', 'event_gift'), 'One-time gifts whose chart asks for or sets a saved flag.'),
        ('loose-rupees', pick('rupee'), 'Single rupees whose flag stays set once taken. A tracker could show them as an optional list.'),
        ('gifts-without-a-flag', [r['id'] for r in records if r['class'] == 'unsettled' and not r['id'].isdigit()], 'Gifts where the chart shows no flag. Needs a look in game before anyone lists them.'),
        ('chests-in-dispute', [r['id'] for r in records if r['class'] == 'unsettled' and r['kind'] == 'chest'], 'The files look like normal chests; a community project calls them repeat, duplicate or consolation chests. Decide before a chest total is shown.'),
        ('traps', [x['id'] for x in traps], 'Trap chests; not among the community records. Leave them out of any chest total.')]
    rows = [{'id': i, 'proposal': t, 'countsTowardCompletion': False, 'records': ids} for i, ids, t in out if ids]
    knife = next((e for e in checklist['entries'] if e['id'] == 'equipment.giants_knife'), None)
    if knife: rows.append({'id': 'giants-knife', 'proposal': f"No change made. The checklist row has countsToward100 = {str(knife['countsToward100']).lower()}; the maintainer's rule is that the knife is not required.", 'countsTowardCompletion': False, 'records': []})
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for a in ('romfs', 'extract', 'community', 'saves'): ap.add_argument('--' + a, required=True, type=Path)
    ap.add_argument('--out', default=str(REPO / 'data' / 'location-checks.json'))
    o = ap.parse_args()
    load = lambda p: json.loads(p.read_text(encoding='utf-8'))
    claw = o.community / 'hiKareeem__Clawshot' / 'src/clawshot/data'
    checklist = load(REPO / 'data' / 'checklist.json')
    all_theirs = load(o.community / 'ootrando__ootrr' / 'data/locations.json')
    saves = load(o.saves)
    records, extra, traps, ideas = build(
        Romfs(o.romfs), load(o.extract / 'scenes.json')['rows'], tomllib.loads((claw / 'locations.toml').read_text(encoding='utf-8'))['location'],
        tomllib.loads((claw / 'non_checks.toml').read_text(encoding='utf-8')), all_theirs['locations'], load(REPO / 'data' / 'randomizer-crossref.json'),
        checklist, {s['id']: s for s in load(REPO / 'data' / 'shop-stock.json')['shelves']}, saves)
    count = lambda k, rows=records: dict(sorted(collections.Counter(str(r[k]) for r in rows).items()))
    checks = [r for r in records if r['class'] == 'check']
    linked = {c for r in records for c in r['checklist'] + r['itemRows']}
    counts = {
        'records': len(records), 'byKind': count('kind'), 'byClass': count('class'), 'checksByCover': count('covered', checks),
        'rewardDiffers': sum(bool(r['reward'] and r['communityReward'] and r['reward'] != r['communityReward']) for r in records),
        'communityRewardMissing': sum(r['communityReward'] is None for r in records),
        'flagSurvives': sum(bool(r['flag'] and r['flag']['survives']) for r in records), 'placedWithoutFlag': sum(r['id'].isdigit() and r['flag'] is None for r in records),
        'ootrrLocations': len(all_theirs['locations']), 'ootrrMatched': len(all_theirs['locations']) - len(extra), 'ootrrOnly': len(extra),
        'ootrrUnmatchedOriginal': len(all_theirs['unmatched_oot']), 'ootrrUnmatchedRemake': len(all_theirs['unmatched_remake']),
        'checklistRows': len(checklist['entries']), 'checklistRowsLinked': len(linked), 'saveFiles': len(saves)}
    write(o.out, {
        'build': '1.1.1', 'buildId': BUILD_ID, 'confidence': 'likely',
        'method': 'Community location records looked up by exact ID in a local copy of the game files. Static files only, plus how many of the local saves hold each flag. A set flag shows a state, not when it was set.',
        'sources': sources([CLAWSHOT, OOTRR], {CLAWSHOT: 'the 742 records, their names and its list of non-checks', OOTRR: 'names, ages and match grades; also the records only it has'}),
        'classes': {'check': 'one reward that can be taken once', 'same-check': 'another record of a check already listed (sameAs)', 'trap': 'trap chest', 'session': 'exists only while a mini-game runs',
                    'loan': 'lent, not kept', 'repeatable': 'can be bought or won again', 'unsettled': 'the files do not decide it'},
        'counts': counts, 'deltas': ideas,
        'rowsWithoutRecord': sorted(e['id'] for e in checklist['entries'] if e['id'] not in linked),
        'trapChests': traps, 'records': records, 'ootrrOnly': extra})
    print(json.dumps({**counts, 'deltas': {d['id']: len(d['records']) for d in ideas}}, indent=1))


if __name__ == '__main__':
    main()
