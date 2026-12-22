"""Build data/minigame-rules.json: prices, timers, score checks, prizes and saved records of the minigames, and the
fish of the fishing pond, from the maintainer's own 1.1.1 data files.

    python tools/build_minigame_rules.py --romfs DIR [--out data/minigame-rules.json]

Every number comes from an event chart, an actor parameter or a placed object. TIMER_UNIT was worked out from local
saves, which hold the same time both as a raw value and as minutes and seconds.
"""
import argparse, collections, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_event_graph as eg
from build_world_state import Story, key_names
from romfs import byml, romfs_from
from world_common import BUILD_ID, REPO, is_mq, r3, sources, write

TIMER_UNIT = 60
SAVES = {'files': 33, 'differentTimesCompared': 6, 'example': 'raw 7814.1 is stored as 2 min 10.23 s'}
CITED = {125: 'shows where the fish and lure values live; its quoted game values (45, 0.7, 180, 60) match the files read here'}
RUPEES = {'Green': 1, 'Blue': 5, 'Red': 20, 'Purple': 50, 'Gold': 200}
# id, chart, quest, saved keys beginning with, who plays (from charts or map names), gaps
GAMES = [
    ('fishing', 'MiniGame_Fishing', 'MiniGame_Fishing', 'MiniGame_Fishing_', 'both ages, Lake Hylia', [
        'Hours of the good fishing time: the logic asks the program (HoldWmPrimeFishingTime), no file has them.', 'Chance that a fish bites: only distances, times and interest values are in the files.']),
    ('bombchu-bowling', 'MiniGame_BombchuBowling', 'MiniGame_BombchuBowling', 'MiniGame_BombchuBowling_', 'child, Market', [
        'Number of Bombchus per game: not found in the chart.', 'Paths and timing of the obstacles: not read.']),
    ('shooting-gallery', 'MiniGame_HitTarget', 'MiniGame_HitTarget', 'MiniGame_HitTarget_', 'child in the Market, adult in Kakariko Village', [
        'Number of shots and the order of the targets: not found in the chart; a manager object runs it.']),
    ('treasure-chest-shop', 'MiniGame_SequentialChoiceTreasure', 'MiniGame_SequentialChoiceTreasure', 'MiniGame_ChoiceTreasure_', 'child, Market', []),
    ('horseback-archery', 'Minigame_HorsebackArchery', 'Minigame_HorsebackArchery', 'MiniGame_Horse(b|B)ackArchery_', 'adult, Gerudo Fortress', [
        'Number of arrows: not found in the chart.']),
    ('horse-race', 'MiniGame_HorseRace', 'MiniGame_HorseRace', 'MiniGame_HorseRace_', 'adult, Lon Lon Ranch', [
        'What counts as a missed hurdle: decided by the program.', 'Prize for the first time under 40 seconds: this chart gives none.']),
    ('ingo-race', 'Get_Epona', 'MiniGame_GambleRace', None, 'adult, Lon Lon Ranch', [
        'Speed of the rival: not in the chart.', 'Length of a paid ride: no timer in the chart.']),
    ('find-the-super-cucco', 'Minigame_FindOutCucco', 'Minigame_FindOutCucco', 'Minigame_FindOutCucco_|IsClear_Minigame_FindOutCucco', 'child, Lon Lon Ranch', []),
    ('cucco-gathering', 'Minigame_CatchCucco', 'Minigame_CatchCucco', 'MiniGame_CatchCucco_', 'child, Kakariko Village', []),
    ('dampe-race', 'MiniGame_DampeRace', 'MiniGame_DampeRace', 'MiniGame_DampeRace_|UnderTheGrave_DampeRace_HeartGeted', 'adult, Graveyard', [
        'What makes you lose him: no distance found in the chart.']),
    ('grave-digging', 'Npc_Hylia_Dampe_001', 'MiniGame_DiggingHole', 'GraveYard_DiggingHoleTour_', 'child, Graveyard', [
        'Chance of the Piece of Heart: the draw has ten answers and rates for rupees only.']),
    ('diving', 'MiniGame_Diving', 'MiniGame_Diving', 'MiniGame_Diving_', 'child, Zora\'s Domain', []),
    ('frog-songs', 'MiniGame_FrogTenors', 'MiniGame_FrogTenors', 'MiniGame_FrogTenors_', 'child, Zora\'s River', [
        'Time to answer each note: not in the chart.']),
    ('skull-kid-session', 'Npc_SkullKid_Child_02', 'Minigame_SkullKidSession', 'Minigame_SkullKidSession_', 'child, Lost Woods', [
        'Time to answer: not in the chart.']),
    ('running-race', 'Npc_Hylia_RunningMan_Adult', 'SubEvent_RunningRace', 'SubEvent_RunningRace_BestTime_', 'adult', [
        'Whether any time earns the prize: five branches decide it and no single answer is needed.']),
    ('find-richard', 'SubEvent_FindRichard', 'SubEvent_FindRichard', None, 'child, Market', []),
]
# Quests that look like games but have no rules of their own here.
WITHOUT = [
    ('Market_Item_Bottle_TutorialEvent', 'Bottle lesson: marked as a minigame in the quest table, no price, score or prize looked up.'),
    ('SubEvent_AllBossBattle', 'Boss rush: marked as a minigame in the quest table; belongs to the boss data.'),
    ('SubEvent_MaskSalesman', 'Mask trading: a quest, not a scored game.')]


def rupees(actor):
    m = re.search(r'Rupee_(Green|Blue|Red|Purple|Gold)', actor or '')
    return RUPEES[m.group(1)] if m else None


def is_gift(e):
    p = e.get('params') or {}
    item = p.get('ReveiveItem') or p.get('ReceiveItem') or p.get('ActorName')
    return e['type'] in ('subflow', 'callswitch') and isinstance(item, str) and bool(re.match('(Item|Obj)_', item)) and bool(re.search('HandOver|GetInEvent|MushiTori', e.get('entry') or ''))


def pays(e):
    """Rupees taken (negative) or given (positive) by this step, or None."""
    p = e.get('params') or {}
    for name in ('PaidRupee', 'GetRupee'):
        if isinstance(p.get(name), int) and p[name]: return p[name]
    if e.get('call') == 'EventTriggerIncreaseRupee' and isinstance(p.get('Value'), int): return p['Value']
    return None


def once(rows):
    """Equal rows of different entry points become one row that lists the entries."""
    out = {}
    for r in rows:
        key = json.dumps({k: v for k, v in r.items() if k != 'entry'}, sort_keys=True)
        out.setdefault(key, {**{k: v for k, v in r.items() if k != 'entry'}, 'entries': []})['entries'].append(r['entry'])
    return list(out.values())


def r_entries(r): return [r['entry']] if 'entry' in r else r['entries']


def chart_rules(story, chart):
    prices, prizes, timers, draws = [], [], [], []
    for entry, i, e, when in story.steps(chart, lambda e: is_gift(e) or pays(e) is not None or e.get('call') == 'EventTriggerMiniGameTimerSetting'):
        row, p = {'entry': entry, 'step': i, 'when': when}, e['params']
        if e.get('call') == 'EventTriggerMiniGameTimerSetting': timers.append({**row, 'raw': p['TimerLimit'], 'seconds': r3(p['TimerLimit'] / TIMER_UNIT), 'countsDown': p['IsCountDown']})
        elif is_gift(e):
            item = p.get('ReveiveItem') or p.get('ReceiveItem') or p.get('ActorName')
            prizes.append({**row, 'item': item, 'rupees': rupees(item)})
        elif pays(e) < 0: prices.append({**row, 'rupees': -pays(e)})
        else: prizes.append({**row, 'item': None, 'rupees': pays(e)})
    giving = {x for r in prizes for x in r_entries(r)}
    def callers(names, accept=lambda when: True):
        return [{'entry': entry, 'step': i, 'gives': e['entry'], 'when': when} for entry, i, e, when in story.steps(
            chart, lambda e: e['type'] in ('subflow', 'callswitch') and not e.get('flow') and e.get('entry') in names) if accept(when)]
    # Dampe's chests appear through routines that hand over nothing themselves.
    giving |= {n for n in story.flows[chart]['entries'] if re.match('DampeRace_TreasureBox', n)}
    calls = callers(giving)
    calls += callers({r['entry'] for r in calls} - giving, lambda when: 'MiniGame_Score' in json.dumps(when))
    checks = collections.Counter()
    for e in story.flows[chart]['events']:
        p = e.get('params') or {}
        if e.get('call') in ('EventQueryIsGameDataInt', 'EventQueryIsGameDataFloat') and isinstance(p.get('GameDataName'), str): checks[p['GameDataName'], p.get('Value')] += 1
        if 'Lottery' in e.get('call', '') and any(isinstance(v, float) for v in p.values()): draws.append({k: r3(v) for k, v in sorted(p.items()) if isinstance(v, float)})
        if e.get('call') == 'EventQueryCheckElapsedTime': checks[p['GameDataName'], f"{p['ElapsedHour']}:{p['ElapsedMinute']:02d} game hours"] += 1
    return {'prices': once(prices), 'prizes': once(prizes), 'prizeSteps': once(calls), 'timers': once(timers),
            'comparedValues': [{'key': k, 'value': r3(v) if isinstance(v, float) else v, 'times': n} for (k, v), n in sorted(checks.items(), key=str)], 'draws': draws}


def saved_keys(story, words, data):
    """Keys the save system knows, among the names used in the game's own files."""
    by_hash = {r['Hash']: (kind, r) for kind, rows in data.items() for r in rows if isinstance(r, dict) and 'Hash' in r}
    out = []
    for name in sorted(words):
        found = by_hash.get(eg.murmur3(name))
        if not found: continue
        kind, r = found
        value = r.get('DefaultValue')
        out.append({'key': name, 'type': kind, 'default': r3(value) if isinstance(value, float) else value if isinstance(value, (int, str, bool)) else None,
                    'reset': r.get('ResetTypeValue'), 'inSaveFile': r.get('SaveFileIndex', -1) >= 0})
    return out


def fish(romfs):
    """The placed pond fish with their size range, and what differs between the situations."""
    placed = collections.Counter()
    for f in romfs.files('Banc', '.bcett.byml.zs'):
        if is_mq(f): continue
        for a in romfs.byml(f).get('Actors') or []:
            if a['Gyaml'] in ('Animal_Fish_Bass', 'Animal_Fish_Loach'):
                d = a.get('Dynamic') or {}
                placed[eg.stem(f).rpartition('_')[0], a['Gyaml'], d.get('MinFishSizeCMRange'), d.get('MaxFishSizeCMRange')] += 1
    names = {eg.murmur3(w): w for w in ('Default', 'DawnOrDusk', 'Rainy', 'SinkingLure')}
    kinds = {}
    for n in ('Bass', 'Loach'):
        d = byml(romfs.pack(f'Pack/Actor/Animal_Fish_{n}.pack.zs')[f'Component/FishParam/Animal_Fish_{n}.game__component__FishParam.bgyml'])
        rows = []
        for key, value in d['SituationParams'].items():
            for group, items in value.items():
                for item in items or []:
                    for k, v in item.items():
                        if isinstance(v, (int, float)): rows.append({'situation': names.get(int(key), f'0x{int(key):08x}'), 'group': group.replace('Param', '', 1), 'value': k, 'is': r3(v)})
        own = ('JumpOutPercentageBig', 'JumpOutPercentageSmall', 'BorderSizeSightChange', 'DesiredBattleCount', 'DesiredBattleCountBig')
        kinds[n] = {'own': {k: r3(d[k]) for k in own if k in d}, 'inherits': eg.stem(d.get('$parent')) or None,
                    'bySituation': sorted(rows, key=lambda r: (r['situation'], r['group'], r['value']))}
    lures = {}
    for n in ('Weapon_Lure', 'Weapon_SinkingLure'):
        d = byml(romfs.pack(f'Pack/Actor/{n}.pack.zs')[f'Component/LureParam/{n}.game__component__LureParam.bgyml'])
        lures[n] = {k: r3(d[k]) for k in ('BuoyancyDensity', 'HitFailureFrame', 'ShootRangeMax', 'Speed', 'LeftStickSpeedMax') if k in d}
    return {'placed': [{'map': m, 'actor': a, 'minCm': lo, 'maxCm': hi, 'count': c, 'reversed': lo is not None and hi is not None and lo > hi} for (m, a, lo, hi), c in sorted(placed.items(), key=str)],
            'kinds': kinds, 'lures': lures}


def chests(romfs):
    """Chests whose opening event belongs to a minigame."""
    out = collections.Counter()
    for f in romfs.files('Banc', '.bcett.byml.zs'):
        if is_mq(f): continue
        for a in romfs.byml(f).get('Actors') or []:
            d = a.get('Dynamic') or {}
            if str(d.get('GetEventName', '')).startswith('MiniGame_'): out[eg.stem(f).rpartition('_')[0], d['GetEventName'], d.get('Drop__DropActor')] += 1
    return [{'map': m, 'event': e, 'item': i, 'rupees': rupees(i), 'count': c} for (m, e, i), c in sorted(out.items(), key=str)]


def archery(romfs):
    out = []
    for f in ('Land_Gerudo_HorsebackArcheryTarget_A_01', 'Land_Gerudo_HorsebackArcheryTarget_B_01', 'Land_Gerudo_HorsebackArcheryTarget_C_01', 'Obj_Gerudo_HorsebackArcheryPot_A_01'):
        values = {}
        for k, v in romfs.pack(f'Pack/Actor/{f}.pack.zs').items():
            if '/BlackboardParamTable/' in k: values.update({r['BBKey']: r['InitVal'] for r in byml(v).get('BlackboardParamS32Array') or [] if 'GainScore' in r['BBKey']})
        out.append({'actor': f, 'points': values or None})
    return out


def lure_spots(story):
    """Chances with which the pond places the hidden Sinking Lure, one draw against rising limits."""
    limits, spots = [], 0
    for name, d in story.graphs.items():
        if not name.startswith('MiniGame_Fishing_Prefab_'): continue
        here = [n for n in d['nodes'] if n['name'] == 'ActorLogicSimpleActor' and any('Obj_SinkingLure' in str(p.get('value')) for p in n['params'])]
        if not here: continue
        spots += len(here)
        limits += [r3(p['value']) for n in d['nodes'] if n['name'] == 'OperateCompareF32' for p in n['inputs'] if p['name'] == 'F32_B']
    return {'spots': spots, 'limits': sorted(limits)}


def swap_chance(story):
    """Chest shop: one draw per pair decides whether its two chests change places."""
    found = {r3(p['value']) for name, d in story.graphs.items() if name.startswith('MiniGame_SequentialChoiceTreasure_BoxShuffle_')
             for n in d['nodes'] if n['name'] == 'OperateCompareF32' for p in n['inputs'] if p['name'] == 'F32_B'}
    return found.pop() if len(found) == 1 else None


UNKNOWN = [
    {'what': 'Games between two rain spells when the draw is below 0.25', 'why': 'The logic then writes both 3 and 4 to the counter. From 0.25 to 0.75 it writes 4, above that 5.', 'needs': 'a test'},
    {'what': 'What the ten answers of the digging draw mean', 'why': 'The chart shows what each answer leads to, the draw itself is in the program.', 'needs': 'reading the program'},
    {'what': 'Which size a pond fish gets inside its range', 'why': 'The files give a lowest and a highest size only. Two adult fish have them the wrong way round (50 and 45).', 'needs': 'reading the program or many catches'},
    {'what': 'Whether frame values of the fish also count 60 per second', 'why': 'The unit was only shown for the minigame timer.', 'needs': 'a test'}]


def build(romfs, names=()):
    story = Story(romfs, names)
    data = romfs.byml('GameData/GameDataList.Product.110.byml.zs')['Data']
    words = {s for f in story.flows.values() for e in f['events'] for s in eg.strings(e.get('params', {}))} | set(names)
    words |= {p['value'] for d in story.graphs.values() for n in d['nodes'] for p in [*n['inputs'], *n['params']] if isinstance(p.get('value'), str)}
    quests = {eg.stem(q['__RowId']): q for q in romfs.byml(eg.table(romfs, 'Challenge'))}
    games = []
    for gid, chart, quest, prefix, who, gaps in GAMES:
        steps = quests[quest]['Steps'] if quest in quests else []
        games.append({'id': gid, 'chart': chart, 'quest': quest, 'where': who, 'playingSteps': [s['Name'] for s in steps if s.get('IsMiniGame')],
                      'eggTimerStopsIn': [s['Name'] for s in steps if s.get('IsStopEggHatchTimer')], **chart_rules(story, chart),
                      'keys': saved_keys(story, {w for w in words if prefix and re.match(prefix, w)}, data), 'notFound': gaps})
    known = {g[2] for g in GAMES} | {w for w, _ in WITHOUT}
    rest = sorted(q for q in quests if re.match('(?i)minigame', q) and q not in known)
    return {
        'build': '1.1.1', 'buildId': BUILD_ID, 'confidence': 'likely', 'doc': 'docs/minigame-rules.md',
        'method': "Read from the maintainer's own 1.1.1 data files with tools/build_minigame_rules.py. Nothing was played in the running game.",
        'units': {'timer': f'raw timer values count {TIMER_UNIT} per second', 'saves': SAVES, 'fishSize': 'centimetres, as the parameter name says', 'chance': 'percent for draws and jumps, 0 to 1 for lure spots'},
        'sources': sources(sorted(CITED), CITED),
        'counts': {'games': len(games), 'prizes': sum(len(g['prizes']) for g in games), 'prices': sum(len(g['prices']) for g in games), 'timers': sum(len(g['timers']) for g in games), 'keys': sum(len(g['keys']) for g in games)},
        'games': games, 'chests': chests(romfs), 'archeryPoints': archery(romfs), 'fish': fish(romfs), 'sinkingLure': lure_spots(story), 'chestSwapChance': swap_chance(story),
        'withoutRules': [{'quest': q, 'why': w} for q, w in WITHOUT] + [{'quest': q, 'why': 'not covered by this table'} for q in rest], 'unknown': UNKNOWN}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--romfs'); ap.add_argument('--out', default=str(REPO / 'data' / 'minigame-rules.json'))
    o = ap.parse_args(argv)
    data = build(romfs_from(o.romfs), key_names()); write(o.out, data)
    print(json.dumps(data['counts'], indent=1))


if __name__ == '__main__': main()
