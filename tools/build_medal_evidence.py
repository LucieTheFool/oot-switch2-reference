#!/usr/bin/env python3
"""Build data/medal-evidence.json: what raises each Zelda Notes counter, and when a Hall statue opens.

Reads the event charts, the actor tag table, the Hall scene and the key list, and links them to
data/achievements.json by medal and key. It changes no existing file. Results of comparing local saves are
kept as short notes in OBSERVED, because the saves themselves are private.

    python tools/build_medal_evidence.py --romfs R
"""
import argparse, collections, json, re
from pathlib import Path
import evfl
from romfs import Romfs, byml
from romfs_extract import murmur3
from world_common import BUILD_ID, REPO, write

KEY_LIST = 'GameData/GameDataList.Product.110.byml.zs'
TAGS = 'RSDB/Tag.Product.111.rstbl.byml.zs'
HALL = ('Banc/DreamWorld/EnemyMuseum_Static.bcett.byml.zs', 'Banc/DreamWorld/EnemyMuseum_Dynamic.bcett.byml.zs')
OPEN, PREVIEW, PLATE = 'HaveDefeatedEnemy_', 'UndefeatedEnemyAfterGameClear_', 'DreamWorldPlate_'
COUNT = 'DefeatedEnemyNum.'
SHADOW_STALFOS = 'Enemy_Stalfos_ShadowTemple'     # the one flag that is not simply a counter
# Chart actions that add to a statistic -> medal. The link from the action's name to the medal is a reading of the name.
ADDS = {'EventTriggerZeldaNotesAddIntegratedValueItem': 'Lover of Luxury', 'EventTriggerZeldaNotesAddUseScrubBusiness': None,
        'EventTriggerZeldaNotesSimpleAddNPCTalkCount': 'Social Butterfly', 'EventTriggerZeldaNotesAddNPCTalkCountNeedOtherFlag': 'Social Butterfly'}
TAG_MEDAL = {'IgnoreDefeatTotalInZeldaNotes': "Monster's Bane", 'IgnoreNPCTalkCountInZeldaNotes': 'Social Butterfly',
             'NeedOtherNPCTalkFlagForZeldaNotes': 'Social Butterfly', 'OnlyUseNPCTalkFlagForZeldaNotes': 'Social Butterfly'}
COMMUNITY = [{'key': '0x0B7F5726', 'medal': 'Wealthy One', 'label': 'L.pvr', 'project': 'mrissaoussama/oot26-save-editor',
              'verdict': 'hash match only; the live observation of the rupee counter stays'}]
RIVALS = ['0xC0BE46BC', '0xFD680ADA']
OBSERVED = [
    {'medal': "Monster's Bane", 'key': '0xF7CB0EE2', 'confidence': 'likely', 'fact': 'Not every kill counter feeds the total. Between saves of one playthrough the total did not move for a Deku Scrub (counter +1) or Flying Pots (+3, and +2 beside two Gibdos that did count), and a Business Scrub was missing from a rise of five.'},
    {'medal': "Monster's Bane", 'key': '0xF7CB0EE2', 'confidence': 'likely', 'fact': 'These did raise it by one each: Deku Baba, withered Deku Baba, Skulltula, Skullwalltula, Gold Skulltula, Field Poe, Dead Hand, Beamos, Wallmaster, ReDead, Keese, Gibdo.'},
    {'medal': "Monster's Bane", 'key': '0xF7CB0EE2', 'confidence': 'likely', 'fact': 'Over a full Boss Rush the total rose by 17 while all kill counters together rose by 8. Rematches add to the total even where the boss counter stays.'},
    {'medal': 'Hero of Historic Battles', 'key': '0x9004BD5A', 'confidence': 'likely', 'fact': 'It went from 2 to 3 between two saves in which the third Boss Rush course was cleared for the first time. The other two candidates stayed at 2, so they are out for this medal. Whether a single rematch counts is not known.'},
    {'medal': 'Explorer', 'key': '0x15EA6AA2', 'confidence': 'likely', 'fact': 'It is not a constant. Across 97 local saves it reads 0, 1, 6, 15, 16, 21, 29, 43, 53, 55, 56, 83, 88 or 100, higher in later saves of a playthrough and never above 100: it behaves like a percentage.'},
    {'medal': None, 'key': f"0x{murmur3('DreamWorld_UnopendEnemyNum'):08X}", 'confidence': 'likely', 'fact': 'DreamWorld_UnopendEnemyNum is 84 until the Hall is visited. In a save made after a visit it is 10, and by the rules below 10 statues were still closed. In a finished save it is 0.'}]
WANTED = [
    {'medal': 'Hall Conqueror', 'do': 'win one single rematch in the Hall', 'watch': ['0x9004BD5A', *RIVALS], 'tells': 'which of the three counts single battles, and which counts Hall medals'},
    {'medal': 'Hero of Historic Battles', 'do': 'repeat a Boss Rush course already cleared', 'watch': ['0x9004BD5A'], 'tells': 'courses cleared or battles fought'},
    {'medal': "Monster's Bane", 'do': 'beat one Business Scrub, one Deku Scrub and break one Flying Pot, one at a time', 'watch': ['0xF7CB0EE2'], 'tells': 'confirms the three that seem left out'},
    {'medal': 'Lover of Luxury', 'do': 'drink one potion, then let a fairy revive Link', 'watch': ['0x1957B8C5'], 'tells': 'whether the bottle actions add to this counter'},
    {'medal': 'Explorer', 'do': 'read the medal, then reveal one new map area and read it again', 'watch': ['0x15EA6AA2'], 'tells': 'the number shown against the stored one'},
    {'medal': 'amiibo Enthusiast', 'do': 'scan one amiibo', 'watch': [], 'tells': 'which Int64 moves; none is known'},
    {'medal': None, 'do': 'stop one short of a tier, then pass it', 'watch': [], 'tells': 'whether a medal appears at the threshold at once, on saving, or when Zelda Notes syncs'}]


def tagged(table, tag):
    """Actors that carry one tag. The bit table has one row of tags per actor, lowest bit first."""
    tags, bits = table['TagList'], table['BitTable']
    if tag not in tags: return []
    j = tags.index(tag)
    names = table['PathList'][1::3]
    at = lambda i: i * len(tags) + j
    return sorted(n for i, n in enumerate(names) if bits[at(i) // 8] >> (at(i) % 8) & 1)


def additions(charts):
    """Every chart action that adds to a Zelda Notes statistic, with the switch answer that leads straight to it."""
    out = []
    for name, flow in charts:
        reach = evfl.reach(flow)
        for i, e in enumerate(flow['events']):
            if e.get('call') not in ADDS: continue
            p = e.get('params') or {}
            when = [{'asks': q['call'], 'answers': [v for v, t in q['cases'] if t == i]} for q in flow['events'] if q['type'] == 'switch' and i in [t for _, t in q['cases']]]
            out.append({'medal': ADDS[e['call']], 'chart': name, 'event': e['name'], 'from': reach.get(i, []), 'action': e['call'].replace('EventTriggerZeldaNotes', ''),
                        'type': p.get('Type'), 'person': p.get('ActorName'), 'onlyOtherFlag': p.get('OnlyUseOtherFlag'), 'when': when or None})
    return sorted(out, key=lambda r: (r['chart'], r['event']))


def condition(terms):
    """A stored condition as {kind, keys}: 'count' for `counter > 0`, else 'other'."""
    ops = [t[0] for t in terms]
    if ops == [19, 16] and terms[1][1] == 0: return {'kind': 'count', 'keys': [terms[0][1]]}
    return {'kind': 'other', 'keys': [t[1] for t in terms if len(t) > 1 and t[0] != 16]}


def statues(actors, expressions, rows, rematch):
    """One record per unlock flag of the Hall."""
    seen = lambda a: (a.get('Presence') or {}).get('FlagName') or ''
    models, previews, plates = collections.defaultdict(set), set(), set()
    for a in actors:
        f, g = seen(a), a['Gyaml']
        if 'Plate' in g: plates.add(f.replace(PLATE, '').replace(OPEN, ''))
        elif g.endswith('_Undefeated'): previews.add(f.replace(PREVIEW, ''))
        elif f.startswith(OPEN): models[f[len(OPEN):]].add(g.removesuffix('_Dictionary'))
    by_key = collections.defaultdict(list)
    for r in rows:
        if r['keyName']: by_key[r['keyName']].append(r['statue'])
    out = []
    for name in sorted(models):
        key, terms = COUNT + name, expressions.get(murmur3(OPEN + name))
        c = condition(terms) if terms else None
        simple = bool(c and c['kind'] == 'count' and c['keys'] == [murmur3(key)])
        out.append({'flag': OPEN + name, 'opensWhen': f'{key} > 0' if simple else None, 'key': f'0x{murmur3(key):08X}' if simple else None,
                    'models': sorted(m for m in models[name] if m.startswith('Enemy_')), 'plate': name in plates, 'previewAfterGameClear': name in previews,
                    'battle': next((b for b in (rematch.get(m) for m in [name, *sorted(models[name])]) if b), None), 'achievementsRows': by_key.get(key, []), 'note': None})
    return out


def rematches(romfs, actors):
    """{enemy: battle event} from each statue's own parameter file."""
    out = {}
    for g in sorted({a['Gyaml'] for a in actors if re.fullmatch(r'Enemy_\w+_Dictionary', a['Gyaml'])}):
        for path, b in romfs.actor_pack(g).items():
            if f'EnemyDictionaryParam/{g}.' in path and (e := byml(b).get('RematchEvent')): out[g.removesuffix('_Dictionary')] = e.rsplit('/', 1)[-1].split('.')[0]
    return out


def medals(rows, keys, adds, tags, observed, stats):
    """Each medal of achievements.json with the evidence found for it. A threshold is never written as an unlock."""
    out = []
    for m in rows:
        key = m['key'] or next((o['key'] for o in observed if o['medal'] == m['medal']), None)
        k = keys.get(int(key, 16)) if key else None
        raised = sorted({a['chart'] for a in adds if a['medal'] == m['medal']})
        left_out = [t for t, medal in TAG_MEDAL.items() if medal == m['medal'] and tags[t]]
        out.append({'medal': m['medal'], 'key': key, 'keyFrom': 'achievements' if m['key'] else 'saves' if key else None, 'type': k and k['type'], 'reset': k and k['reset'], 'saved': k and k['saved'],
                    'thresholds': [{'tier': t['name'], 'value': t['threshold'] if isinstance(t['threshold'], int) else None} for t in m['tiers']], 'unlockFlag': None,
                    'statistic': stats.get(m['medal']), 'raisedInCharts': raised, 'tags': left_out,
                    'unknown': None if raised else 'no data file names what raises it; the game code does the counting'})
    return out


def build(romfs, achievements, stats):
    data = romfs.byml(KEY_LIST)['Data']
    keys = {e['Hash']: {'type': t, 'reset': e['ResetTypeValue'], 'saved': e['SaveFileIndex'] >= 0} for t, rows in data.items() if t != 'Bool64bitKey' for e in rows}
    actors = [a for f in HALL for a in romfs.byml(f)['Actors']]
    table = romfs.byml(TAGS)
    tags = {t: tagged(table, t) for t in TAG_MEDAL}
    latest = [f for f in romfs.files('Event/EventFlow', '.bfevfl.zs') if '.110.' not in f]     # the .110 files are second copies
    charts = [(Path(f).name.split('.')[0], flow) for f in latest for flow in evfl.flows(romfs.read(f))]
    adds = additions(charts)
    hall = statues(actors, {e['Hash']: e['Values'] for e in data['BoolExp']}, achievements['hallOfTheFallenFoes'], rematches(romfs, actors))
    for s in hall:
        name = s['flag'][len(OPEN):]
        if name == SHADOW_STALFOS: s.update({'opensWhen': f'DreamWorld_DefeatStalfos or {COUNT}Enemy_Stalfos > 0', 'note': 'the one flag that also has a switch of its own'})
        if name in ('Enemy_IronKnuckle_White', 'Enemy_IronKnuckle_Black'): s['note'] = 'White and Black stand side by side with one plate between the pair, shown by the Black flag; both lead to the same battle'
    return medals(achievements['medals'], keys, adds, tags, OBSERVED, stats), adds, tags, hall


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--romfs', required=True)
    ap.add_argument('--out', default=str(REPO / 'data' / 'medal-evidence.json'))
    o = ap.parse_args()
    achievements = json.loads((REPO / 'data' / 'achievements.json').read_text(encoding='utf-8'))
    recorder = json.loads((REPO / 'data' / 'zelda-notes-recorder.json').read_text(encoding='utf-8'))
    stats = {e['medal']: e['name'] for e in recorder['statsEnum']['entries'] if e['medal']}
    rows, adds, tags, hall = build(Romfs(o.romfs), achievements, stats)
    used = {r for s in hall for r in s['achievementsRows']}
    counts = {'medals': len(rows), 'medalsWithKey': sum(bool(m['key']) for m in rows), 'medalsRaisedInCharts': sum(bool(m['raisedInCharts']) for m in rows), 'chartActions': len(adds),
              'taggedActors': {t: len(v) for t, v in tags.items()}, 'unlockFlags': len(hall), 'plates': sum(s['plate'] for s in hall), 'previews': sum(s['previewAfterGameClear'] for s in hall),
              'flagsWithoutRow': sum(not s['achievementsRows'] for s in hall), 'achievementsRowsWithoutFlag': sum(r['statue'] not in used for r in achievements['hallOfTheFallenFoes'])}
    write(o.out, {
        'build': '1.1.1', 'buildId': BUILD_ID, 'confidence': 'likely',
        'method': 'Event charts, actor tags, the Hall scene and the key list, read from a local copy of the data files. `observed` holds results of comparing local saves.',
        'thresholdRule': 'A threshold is the number shown in Zelda Notes. No saved flag for a medal being awarded is known, so reaching the number is not proof of the medal.',
        'counts': counts, 'medals': rows, 'chartActions': adds, 'tags': [{'tag': t, 'medal': TAG_MEDAL[t], 'actors': v} for t, v in tags.items()],
        'statues': hall, 'rowsWithoutFlag': [{'statue': r['statue'], 'keyName': r['keyName']} for r in achievements['hallOfTheFallenFoes'] if r['statue'] not in used],
        'observed': OBSERVED, 'communityLabels': COMMUNITY, 'wanted': WANTED})
    print(json.dumps(counts, indent=1))


if __name__ == '__main__':
    main()
