"""Build data/amiibo-rules.json from your own local copy of the game's data files.

    python tools/build_amiibo_rules.py --romfs DIR --extract PRIVATE_DIR [--out FILE]

PRIVATE_DIR is what `tools/romfs_extract.py extract` wrote (events.json is used). The reward rows are taken from
data/items.json and must equal the game's own reward file. The scan rules in RULES were read by hand from the 1.1.1 program and are written down here,
not extracted. No figure data is read or needed. See docs/amiibo-rules.md.
"""
import argparse, json, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_loot_tables import BUILD_ID, REPO, dump
from romfs import romfs_from
from romfs_extract import murmur3, require_build

KEY_LIST = 'GameData/GameDataList.Product.110.byml.zs'
REWARD_FILE = 'Game/AmiiboSetting/AmiiboSetting.game__ui__AmiiboSetting.bgyml'
LOG = 'AmiiboData.TouchLog'
LOG_FIELDS = {'UIDHash': 'a hash that stands for one figure', 'NumberingID': 'product number', 'CharacterID': 'character', 'CharacterBaseID': 'character family',
              'Year': 'last use', 'Month': 'last use', 'Day': 'last use', 'Hour': 'last use', 'Minute': 'last use', 'Count': 'uses logged'}
CHARACTERS = ('Unknown', 'Link', 'ToonLink', 'Zelda', 'Sheik', 'Ganon', 'Ganondorf', 'WolfLink', 'Darukel', 'Reval', 'Mifar', 'Uruboza', 'Guardian', 'Bokoblin')
MASKS = ('Armor_Child_Mask_Amiibo0', 'Armor_Child_Mask_Amiibo1')
KEYS = {'OptionData.IsUseAmiibo': 'the setting that turns amiibo on', 'IsGet.Pouch_Amiibo': 'the amiibo button is unlocked', 'IsEnableUseAmiiboField': 'set while an area loads; no file reads it',
        'UI_IsAmiiboOnOnce': 'the button was used once (set by the amiibo module)', **{f'IsGet.{m}': 'mask owned' for m in MASKS}, **{f'PouchData.{m}.StockNum': 'masks held' for m in MASKS}}
RULES = [
    ('unlock', 'Scanning needs the option on and the amiibo button owned.', 'data', 'expression IsEnableUseAmiibo'),
    ('match', 'A reward row matches by product number, character, character family or series. The first match in list order is used.', 'program', 'reward lookup'),
    ('unsupported', 'A figure that matches no row is refused.', 'program', 'scan decision'),
    ('unlimited', 'A figure with a matching row that has no daily limit is accepted, also when it was already used today.', 'program', 'scan decision'),
    ('daily', 'Otherwise the figure is refused when its log entry has today\'s year, month and day. It is a calendar date, not a 24 hour wait.', 'program', 'log lookup'),
    ('clock', 'For figures with a daily limit the game also compares the console clock with its last look at it, and can refuse when the clock was changed by the user.', 'program', 'scan decision'),
    ('sameFigure', 'Two scans are the same figure when their hash is equal. If the hash is all ones, product number, character and family must be equal too.', 'program', 'log lookup'),
    ('log', 'An accepted scan writes date, time and figure to its own entry, else the first empty one, else the one used longest ago.', 'program', 'log writer'),
    ('count', 'A known figure\'s use count goes up by one. A figure that replaces an old entry starts at one.', 'program', 'log writer'),
    ('rolls', 'The number of items is drawn evenly between the row\'s minimum and maximum, at least one if the row lists anything.', 'program', 'reward start')]
UNKNOWN = [
    ('dayStart', 'The hour at which a new day begins, and which time zone counts. The conversion code was not read.'),
    ('dailyDefault', 'The series and character rows do not state EnableDailyLimit. That a missing switch means "on" is inferred: the mask rows write it only to turn it off.'),
    ('weights', 'How the listed weights become a chance. The drawing code was not read.'),
    ('specialResult', 'A further step can end a scan that is already used up in a different way. What that is was not found.'),
    ('messages', 'Which refusal text belongs to which refusal is inferred from the order of the names.'),
    ('dayChangeInGame', 'Whether game time matters. No file or code that was read ties the limit to it.'),
    ('thirdMask', 'Whether a third mask will come. Only leftover names exist.')]


def decide(matches, used_today, clock_ok=True):
    """The scan decision as read from the program. matches: daily-limit switch of each matching row."""
    if not matches: return 'unsupported'
    if not all(matches): return 'accepted'
    return 'refused' if not clock_ok or used_today else 'accepted'


def same_figure(entry, scan, all_ones=2**64 - 1):
    if entry['hash'] != scan['hash']: return False
    return entry['hash'] != all_ones or all(entry[k] == scan[k] for k in ('number', 'character', 'family'))


def used_today(log, scan, today):
    """today: (year, month, day). Only the first entry of the figure counts."""
    entry = next((e for e in log if same_figure(e, scan)), None)
    return bool(entry) and tuple(entry['date'][:3]) == tuple(today)


def log_slot(log, scan):
    """Index an accepted scan is written to. Entries: hash 0 = empty, date = (year, month, day, hour, minute)."""
    for i, e in enumerate(log):
        if e['hash'] == 0 or same_figure(e, scan): return i
    return min(range(len(log)), key=lambda i: (log[i]['date'], i))


def cases():
    out = []
    for text, m, used, clock in (('matches nothing', [], False, True), ('limited, not used today', [True], False, True), ('limited, used today', [True], True, True),
                                 ('limited, clock check fails', [True], False, False), ('no limit, used today', [False], True, True),
                                 ('limited and unlimited row both match, used today', [True, False], True, True)):
        out.append({'case': text, 'result': decide(m, used, clock)})
    return out


def key_rows(data):
    by = {r['Hash']: (t, r) for t, rows in data.items() for r in rows}
    def one(name):
        t, r = by.get(murmur3(name), (None, {}))
        return {'key': name, 'hash': f'0x{murmur3(name):08X}', 'type': t, 'resetType': r.get('ResetTypeValue'), 'saveFile': r.get('SaveFileIndex')}, r
    names = {murmur3(c): c for c in CHARACTERS} | {murmur3(f'NumberingID_{i}'): f'NumberingID_{i}' for i in range(10000)}
    log = []
    for f, meaning in LOG_FIELDS.items():
        row, r = one(f'{LOG}.{f}')
        log.append({**row, 'meaning': meaning, 'entries': r.get('TotalSize'), 'values': [names.get(v, f'0x{v:08X}') for v in r['Values']] if r.get('Values') else None})
    return log, [{**one(k)[0], 'meaning': v} for k, v in KEYS.items()]


def charts(rows):
    has = lambda r: any(m in json.dumps(r['params']) for m in MASKS)
    worn = Counter(r['flow'] for r in rows if r['call'] in ('EventQueryPlayerIsEquipArmor', 'EventQueryPlayerIsEquipMask') and has(r))
    grant = [{'chart': r['flow'], 'entries': r['from'], 'item': r['params']['Actor'], 'count': r['params'].get('Num')} for r in rows
             if r['call'] == 'EventTriggerAddOrRemovePouchContent' and isinstance(r['params'].get('Actor'), str) and 'Amiibo' in r['params']['Actor']]
    return {'grants': grant, 'maskChecks': [{'chart': f, 'steps': n} for f, n in sorted(worn.items())],
            'talkFlagSetIn': sorted({r['flow'] for r in rows if r['call'] == 'EventTriggerForceSetAmiiboMaskTalkFlag'}),
            'talkFlagAskedIn': sorted({r['flow'] for r in rows if r['call'] == 'EventQueryIsOnAmiiboMaskTalkFlag'})}


def rewards(items):
    table = items['amiibo']['dropTable']; out = []
    for r in table['rows']:
        kind = 'product number' if 'numbering' in r else 'series' if 'series' in r else 'character'
        generic = isinstance(r['drops'], str)
        out.append({'matchBy': kind, 'values': [r['numbering']] if 'numbering' in r else [r['series']] if 'series' in r else r['characters'], 'pool': 'pickups' if generic else 'mask',
                    'items': None if generic else r['drops'], 'rolls': r.get('rolls'), 'dailyLimit': r.get('dailyLimit')})
    return {'source': 'data/items.json', 'rows': out, 'pickups': table['genericPickups']}


def check_rewards(r, setting):
    """The rows of data/items.json must be those of the reward file, in its order. Adds what the file says on the daily limit."""
    ours = [(row, v) for row in r['rows'] for v in row['values']]
    theirs = setting['AmiiboDropActorSettingSet']
    if len(ours) != len(theirs): raise SystemExit('the reward file has a different number of rows than data/items.json')
    weights = [(p.split(' (')[0], float(p.split('x')[-1].rstrip(')'))) for p in r['pickups']]
    for (row, value), t in zip(ours, theirs):
        field = {'product number': 'NumberingID', 'series': 'SeriesIDType', 'character': 'CharacterBaseIDType'}[row['matchBy']]
        d = t['DropActorInfoList']; lo, hi = d['MinNumberOfDropChance'], d['MaxNumberOfDropChance']
        drops = [(x['ActorNameShort'], x['Probability'] * x.get('BoostProbabilityRatio', 1.0)) for x in d['DropActorInfo']]
        want = [(i, 1.0) for i in row['items']] if row['items'] else weights
        if t[field] != murmur3(value) or drops != want or (row['rolls'] or '1-1') != f'{lo}-{hi}': raise SystemExit(f'reward row {value} differs from the reward file')
        row['rolls'], row['dailyLimit'] = f'{lo}-{hi}', t.get('EnableDailyLimit', True); row['dailyLimitStated'] = 'EnableDailyLimit' in t
    return {**r, 'source': 'data/items.json, equal to the reward file'}


def build(keys, rows, items, setting):
    log, single = key_rows(keys)
    r, c = check_rewards(rewards(items), setting), charts(rows)
    entries = {f['entries'] for f in log}
    return {'build': '1.1.1', 'buildId': BUILD_ID, 'confidence': 'likely',
            'method': 'Keys and charts read from local data files; scan rules read from the 1.1.1 program; reward rows from data/items.json, checked against the reward file. Nothing was scanned. No figure data was used. null means not known.',
            'counts': {'rewardRows': len(r['rows']), 'maskRewards': sum(x['pool'] == 'mask' for x in r['rows']), 'logEntries': entries.pop() if len(entries) == 1 else None,
                       'productNumbersNamed': len(next(f['values'] for f in log if f['key'].endswith('NumberingID')) or []) - 1, 'maskCheckCharts': len(c['maskChecks']), 'unknowns': len(UNKNOWN)},
            'rules': [{'id': i, 'rule': t, 'source': s, 'where': w} for i, t, s, w in RULES], 'cases': cases(), 'rewards': r, 'log': log, 'keys': single, 'charts': c,
            'unknown': [{'id': i, 'text': t} for i, t in UNKNOWN]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--romfs', required=True); ap.add_argument('--extract', required=True); ap.add_argument('--out', default=str(REPO / 'data' / 'amiibo-rules.json'))
    o = ap.parse_args()
    r = romfs_from(o.romfs); require_build(r)
    data = build(r.byml(KEY_LIST)['Data'], json.loads((Path(o.extract) / 'events.json').read_text(encoding='utf-8'))['rows'],
                 json.loads((REPO / 'data' / 'items.json').read_text(encoding='utf-8')), r.byml(REWARD_FILE))
    Path(o.out).write_text(dump(data), encoding='utf-8', newline='\n')
    print(json.dumps(data['counts']))


if __name__ == '__main__':
    main()
