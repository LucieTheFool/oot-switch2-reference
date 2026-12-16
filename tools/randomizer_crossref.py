#!/usr/bin/env python3
"""Build the audit: python tools/randomizer_crossref.py CLONE_ROOT --output FILE.

Read committed blobs from pinned public source trees and the pinned reference.
Neither randomizer is imported or run. Python 3.11+ (tomllib).
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import tomllib

from save_editor_coverage import SAVE_FILES, git, hex_key, murmur3

ROOT = Path(__file__).resolve().parents[1]
BASE = 'f7a1829e006b5912bef36c38b9300cf0c4811d75'
SOURCES = {
    'ootrr': dict(repo='REALAZK/ootrr', commit='1e9248f5dd603374b5c87fa4083cedf6d0e87263', date='2026-12-16', license='GPL-3.0-or-later'),
    'clawshot': dict(repo='hiKareeem/Clawshot', commit='fd03e78b53b9551232503e2f7afe4f94764240a9', date='2026-12-15', license='MIT'),
}
C = 'src/clawshot/data/'
GIFT = 'src/clawshot/patch/gift_rules.toml'
MISS = 'no key in our list'
CHEST = 'IsTreasureBoxOpen.'
CATEGORIES = ('chests', 'skulltulas', 'heartPieces', 'shops', 'pots', 'rocks', 'entrances')
CATALOGS = ('locations', 'pots_catalog', 'pots_remake', 'rocks_catalog', 'free_remake')
CHEST_KINDS = {'chest', 'treasure_game_box', 'treasure_game_reward'}
RAW_PICKUPS = {'gs', 'gold_skulltula', 'heart', 'bossheart', 'heart_container', 'freestanding', 'rupee'}
POT_KINDS = {'pot', 'flying_pot'}
SCANS = {'pots_catalog': 'pots_scan', 'pots_remake': 'pots_remake_scan', 'rocks_catalog': 'rocks_scan'}
LOGIC_TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|#[^\n]*|//[^\n]*')

# Only exact, identified rewards. Different play modes/actors may share one reward.
# Numbers refer to the reference's heart_pieces IDs, not randomizer ordinals.
HEART_CHECKS = {
    'Kak Man on Roof': 1, 'Kak Man on Roof Piece of Heart': 1,
    'Graveyard Dampe Gravedigging Tour': 2,
    'LH Child Fishing': 6, 'LH Child Fishing Piece of Heart': 6,
    'Market Lost Dog': 7, 'Market Lost Dog Piece of Heart': 7,
    'LW Ocarina Memory Game': 8, 'LW Ocarina Memory Game Piece of Heart': 8,
    'LW Skull Kid': 9, 'LW Skull Kid Piece of Heart': 9, 'GC Pot Freestanding PoH': 10,
    'Market Bombchu Bowling Second Prize': 13, 'Market Bombchu Bowling Second Prize Piece of Heart': 13,
    'Kak 50 Gold Skulltula Reward': 20, 'LH Lab Dive': 22, 'LH Lab Dive Piece of Heart': 22,
    'ZR Frogs in the Rain': 27, 'ZR Frogs Ocarina Game': 27,
    'ZR Frogs Bug Game': 28, 'ZR Frogs Bug Game Piece of Heart': 28,
    'Market Treasure Chest Game Reward': 29, 'GF HBA 1000 Points': 31, 'GF HBA 1000 Points Piece of Heart': 31,
    'HF Paradox Deku Scrub Grotto': 34, 'HF Deku Scrub Grotto': 34,
    'DMC Deku Scrub': 36, 'DMC Deku Scrub Piece of Heart': 36,
}
HEART_IDS = {'16881481538337649070': 29, '5534919361313859554': 19,
             '2518138296199711695': 36, 'MiniGame_FrogTenors/Event384': 27,
             'MiniGame_FrogTenors/Event161': 28, 'MiniGame_FrogTenors/Event75': 28}
# The same OoTR label means different grants in the two published datasets.
FROG_LABELS = {27: {'ootrr': 'ZR Frogs in the Rain', 'clawshot': 'ZR Frogs in the Rain'},
               28: {'ootrr': 'ZR Frogs Bug Game', 'clawshot': 'ZR Frogs Ocarina Game'}}


def parse_world(text):
    """Normalize quoted multiline text and remove comments outside strings."""
    def replace(m):
        value = m[0]
        return value.replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t') if value[0] == '"' else ''
    return json.loads(LOGIC_TOKEN.sub(replace, text))


def u64(identifier):
    if re.fullmatch(r'0|[1-9][0-9]*', str(identifier)) and int(identifier) < 1 << 64:
        return str(identifier)
    return None


def typed_hash(name, bits=32):
    return hex_key(int(name, 16), bits)


class PinnedTree:
    def __init__(self, directory, sha):
        self.directory, self.sha = directory, sha
        self.paths = set(git(directory, 'ls-tree', '-r', '--name-only', sha).splitlines())

    def text(self, path):
        if path not in self.paths:
            raise ValueError(f'Path not tracked at {self.sha}: {path}')
        return git(self.directory, 'show', f'{self.sha}:{path}')

    def json(self, path):
        return json.loads(self.text(path))

    def toml(self, path):
        return tomllib.loads(self.text(path))


class Audit:
    def __init__(self, tree, oot, claw):
        self.oot, self.claw = oot, claw
        self.locations = []
        self.local = {}
        for path in sorted(tree.paths):
            if path.startswith('data/keys/') and path.endswith('.json') and not path.endswith('/index.json'):
                for record in tree.json(path):
                    self.local[typed_hash(record['hash'])] = (path, record)
        for record in tree.json('data/keys64.json'):
            self.local[typed_hash(record['key'], 64)] = ('data/keys64.json', record)
        self.checks = {r['id']: r for r in tree.json('data/checklist.json')['entries']}
        self.ref_logic = {(r['category'], r['number']): r['id'] for r in tree.json('data/logic.json')['locations']}
        self.by_key = defaultdict(set)
        for ident, record in self.checks.items():
            for key in record['keys']:
                # Shared array keys distinguish checks by an index, not by hash alone.
                if 'index' not in key:
                    digest = typed_hash(key['key'], 64) if 'key' in key else typed_hash(key['hash'])
                    self.by_key[digest].add(ident)
        room_rows = [(d['id'], r) for d in tree.json('data/areas.json')['dungeons'] for r in d['rooms']]
        self.rooms = [(d, r['room'], c) for d, r in room_rows for c in r.get('chests', [])]
        self.area_flags = defaultdict(list)
        for dungeon, room in room_rows:
            for flag in room.get('flags', []):
                self.area_flags[(typed_hash(flag['hash']), flag['name'])].append((dungeon, room['room'], flag['type']))
        flags = oot.json('data/flags.json')['flags']
        self.flag_by_name = {f['name']: f for f in flags if 'name' in f}
        self.flag_by_hash = {typed_hash(f['hash'], 64 if f['type'] == 'Bool64bitKey' else 32): f for f in flags}
        self.items = {r['name']: r for r in oot.json('data/items.json')['items']}
        self.source_counts = {'ootrrFlags': len(flags), 'ootrrItems': len(self.items)}
        self.event_chests = oot.json('data/event_chests.json')
        self.chest_events = {e['hash']: e for e in self.event_chests['chests']}
        self.skull_names = {r['hash']: r for r in oot.json('data/skull_names.json')['spots']}
        self.contested = set(oot.json('data/skulltulas.json')['contested'])
        self.claw_gifts = claw.toml(GIFT)['check']
        self.claw_shops = {r['id']: r for r in claw.toml(C + 'shops.toml')['slot']}
        self.oot_shops = oot.json('data/shops.json')['slots']
        self.counters = {(name, r['slot'], r['actor']) for r in self.oot_shops for name in r['counters']}
        self.logic = {s: defaultdict(list) for s in SOURCES}
        self.aliases_by_placement = defaultdict(set)
        self.claw_aliases = defaultdict(set)
        for r in claw.toml(C + 'locations.toml')['location']:
            if r['oot_randomizer_name']:
                self.claw_aliases[r['id']].add(r['oot_randomizer_name'])
        for catalog in CATALOGS:
            for r in oot.json(f'data/{catalog}.json')['locations']:
                for q in r['refs']:
                    self.aliases_by_placement[q['hash']].add(r['name'])

    def local_key(self, digest, kind=None, name=None):
        if digest not in self.local:
            return None
        file, record = self.local[digest]
        local_type = record.get('type', 'Bool64bitKey')
        if (kind and local_type != kind) or (name and record.get('name') not in (None, '', name)):
            return None
        return {'hash': digest, 'file': file, 'type': local_type, 'confidence': record['confidence']}

    def named(self, name, role, source, *, value=None):
        published = self.flag_by_name.get(name)
        digest = hex_key(murmur3(name))
        if published and typed_hash(published['hash']) != digest:
            raise ValueError(f'Named flag hash disagrees: {name}')
        datatype = published['type'] if published else None
        key = self.local_key(digest, datatype, name)
        datatype = datatype or (key['type'] if key else None)
        result = {'role': role, 'name': name, 'hash': digest, 'type': datatype,
                  'confidence': 'likely' if published or key else 'guess', 'evidence': source,
                  'ourKey': key or MISS}
        if published:
            result.update(saveFile=SAVE_FILES.get(published['save']), reset=published['reset'])
            if isinstance(published.get('default'), (bool, int, float)):
                result['default'] = published['default']
        elif key:
            result['saveFile'] = SAVE_FILES.get(self.local[digest][1].get('saveFile', -1))
        if value is not None:
            result['value'] = value
        return result

    def raw(self, identifier, role, source):
        digest = hex_key(int(identifier), 64)
        pub = self.flag_by_hash.get(digest)
        key = self.local_key(digest, 'Bool64bitKey') if role == 'pickup' else None
        if not pub and not key:
            return None
        result = dict(role=role, placementId=identifier, hash=digest, type='Bool64bitKey',
                      confidence='likely', evidence=source, ourKey=key or MISS)
        if pub:
            result.update(saveFile=SAVE_FILES[pub['save']], reset=pub['reset'])
        return result

    def chest_flag(self, identifier):
        name = CHEST + identifier
        if name not in self.flag_by_name:
            return None
        flag = self.named(name, 'opened', 'ootrr:data/flags.json; decimal placement ID is the named Struct member.')
        flag['placementId'] = identifier
        return flag

    def logic_index(self):
        rp = 'data/logic/World/'
        fs = sorted(s for s in self.oot.paths if s.startswith(rp) and s.endswith('.json'))
        num_regions = 0
        for path in fs:
            data = parse_world(self.oot.text(path))
            num_regions += len(data)
            for region in data:
                for name in region.get('locations', {}):
                    self.logic['ootrr'][name].append(dict(source='ootrr', file=path, region=region['region_name'], kind='base'))
        world = C + 'world/'
        claw_world = self.claw.toml(world + 'world.toml')
        base, by_file = {}, defaultdict(list)
        for filename in dict.fromkeys(claw_world['files']):
            path = world + filename
            data = self.claw.toml(path)
            for region in data.get('region', []):
                for name in region.get('locations', {}):
                    pointer = dict(source='clawshot', file=path, region=region['name'], kind='base')
                    self.logic['clawshot'][name].append(pointer)
                    by_file[path].append(name)
            base[path] = data
        overrides = [world + claw_world['overrides'], *sorted(s for s in self.claw.paths if s.startswith(world + 'remake/') and s.endswith('.toml'))]
        n_overrides = 0
        for path in overrides:
            for name, change in self.claw.toml(path).get('locations', {}).items():
                n_overrides += 1
                link = dict(source='clawshot', file=path, kind='override', fields=sorted(set(change) - {'source', 'was', 'rule'}))
                if 'rule' in change:
                    link['changesRule'] = True
                self.logic['clawshot'][name].append(link)
        stock = self.claw.toml(C + 'tracker_logic.toml')
        bindings = []
        for section in ('story', 'bean_spots', 'silver_rupees'):
            for name, entry in stock[section].items():
                native = entry['flag']
                evidence = C + f'tracker_logic.toml [{section}]'
                if isinstance(native, int):
                    digest = hex_key(native)
                    f = self.flag_by_hash.get(digest, {})
                    key = self.local_key(digest, f.get('type'))
                    flag = dict(role='logic_input', hash=digest, type=f.get('type'), confidence='likely', evidence=evidence, ourKey=key or MISS)
                else:
                    flag = self.named(native, 'logic_input', evidence)
                local_checks = sorted(self.by_key[flag['hash']])
                rooms = self.area_flags.get((flag['hash'], flag.get('name')), [])
                if flag['ourKey'] == MISS and section == 'bean_spots' and local_checks:
                    ident = next(i for i in local_checks if i.startswith('magic_beans_planted.'))
                    check = self.checks[ident]
                    flag['ourKey'] = dict(hash=flag['hash'], file='data/checklist.json', type='Bool', confidence=check['confidence'])
                elif flag['ourKey'] == MISS and rooms and len({kind for _, _, kind in rooms}) == 1:
                    flag['ourKey'] = dict(hash=flag['hash'], file='data/areas.json', type=rooms[0][2], confidence='likely')
                binding = dict(group=section, name=name, flag=flag, checklist=local_checks, confidence='likely', evidence=evidence)
                if rooms:
                    binding['referenceRooms'] = [dict(dungeon=d, room=r) for d, r, _ in rooms]
                if 'count' in entry:
                    binding['requiredCount'] = entry['count']
                if section == 'bean_spots' and name == 'Kokiri Forest':
                    binding['confidence'] = 'guess'
                    binding['conflictsWith'] = {'file': 'data/checklist.json', 'id': 'magic_beans_planted.002', 'hash': '0xB55ACADD'}
                bindings.append(binding)
        return {
            'ootrr': {'worldFiles': len(fs), 'regions': num_regions, 'ruleNames': len(self.logic['ootrr']),
                      'evidence': 'data/logic/World: explicit location entries, not entrances or events.'},
            'clawshot': {'baseFiles': len(base), 'regions': sum(len(v.get('region', [])) for v in base.values()),
                         'baseRuleNames': len({name for names in by_file.values() for name in names}),
                         'overrideFiles': len(overrides), 'locationOverrides': n_overrides,
                         'ruleNamesWithOverrides': len(self.logic['clawshot']),
                         'n64UpstreamCommit': self.claw.toml(world + 'port.toml')['ootr_commit'],
                         'evidence': 'world.toml file list plus remake.toml and world/remake/*.toml; rule text is not republished.'},
            'trackerBindings': bindings,
        }

    def add_row(self, source, catalog, identifier, name, kind, *, area=None, item=None,
                actor=None, placements=(), aliases=(), heart=None, extra=(), fields=None,
                inline_logic=None, grant_ids=(), doubt=None):
        placements = tuple(sorted(set(placements), key=int))
        categories = []
        if kind in CHEST_KINDS or kind == 'event_chest':
            categories.append('chests')
        if kind in {'gs', 'gold_skulltula'}:
            categories.append('skulltulas')
        is_heart = item in {'Piece of Heart', 'Piece of Heart (Treasure Chest Game)', 'Obj_Heart_Piece', 'Obj_GerudoValley_Heart_Piece'}
        if is_heart:
            categories.append('heartPieces')
        if kind in POT_KINDS:
            categories.append('pots')
        if kind == 'rock':
            categories.append('rocks')
        if kind == 'shop_slot':
            categories.append('shops')
        if kind == 'entrance':
            categories.append('entrances')
        names = {name, *aliases} - {''}
        for q in placements:
            names.update(self.aliases_by_placement[q])
            names.update(self.claw_aliases[q])
        flags = []
        row = dict(source=source, catalog=catalog, id=identifier, name=name, kind=kind, categories=categories)
        if area:
            row['area'] = area
        if item:
            row['vanillaItem'] = item
        if actor:
            row['itemActor'] = actor
            own = self.local_key(hex_key(murmur3('IsGet.' + actor)), 'Bool', 'IsGet.' + actor)
            if own:
                row['itemOwnershipKey'] = own
        if placements:
            row['placementIds'] = list(placements)
        events = []
        for identifier64 in placements:
            if 'chests' in categories:
                flag = self.chest_flag(identifier64)
                if flag:
                    flags.append(flag)
            if identifier64 in self.chest_events and 'chests' in categories:
                event = self.chest_events[identifier64]
                events.append(dict(placementId=identifier64, event=event['event'], verdict=event['verdict']))
            if kind in RAW_PICKUPS or kind in POT_KINDS | {'rock', 'grass', 'crate', 'beehive', 'other_drop'} or 'chests' in categories:
                role = 'pickup' if kind in RAW_PICKUPS and not doubt else 'placement_metadata'
                raw = self.raw(identifier64, role, 'ootrr:data/flags.json and/or reference data/keys64.json; numeric placement equality.')
                if raw:
                    flags.append(raw)
        if events:
            row['chestEvents'] = events
        if fields:
            row.update(fields)
        flags.extend(extra)
        if is_heart:
            # ID overrides preserve the distinction where shared display names conceal different grants.
            possibilities = {HEART_CHECKS[n] for n in names if n in HEART_CHECKS}
            heart = HEART_IDS.get(identifier) or heart or (next(iter(possibilities)) if len(possibilities) == 1 else None)
        else:
            heart = None
        checklist = set()
        if heart:
            ident = f'heart_pieces.{heart:03d}'
            checklist.add(ident)
            for key in self.checks[ident]['keys']:
                if key.get('name') and not key['name'].startswith(CHEST):
                    flags.append(self.named(key['name'], 'check', f'Reference data/checklist.json {ident}; reward identity, not generic chest-open state.'))
        gift_names = {alias for grant in grant_ids for alias in self.claw_aliases[grant]}
        if grant_ids:
            row['grantIds'] = list(grant_ids)
        if gift_names:
            for alias in sorted(gift_names):
                for track in self.claw_gifts.get(alias, {}).get('track', []):
                    flagname = track.get('bool') or ('HavePlayedEvent.' + track['played'] if 'played' in track else 'Step_' + track['quest'])
                    flag = self.named(flagname, 'check' if track['accepted'] else 'candidate_check', f'clawshot:{GIFT} track entry for {alias}.', value=track.get('step'))
                    flag['acceptedBySource'] = track['accepted']
                    flags.append(flag)
        unique_flags = {}
        our = {}
        for flag in flags:
            unique_flags.setdefault((flag['hash'], flag['role'], flag.get('value')), flag)
            key = flag['ourKey']
            if key != MISS:
                our[key['hash']] = key
                if flag['role'] in {'opened', 'pickup', 'check'}:
                    checklist.update(self.by_key[key['hash']])
        row['flags'] = list(unique_flags.values())
        row['ourKeys'] = [our[k] for k in sorted(our)] or MISS
        row['checklist'] = sorted(checklist)
        row['referenceLogic'] = sorted({self.ref_logic[(self.checks[i]['category'], self.checks[i]['number'])]
                                        for i in checklist if (self.checks[i]['category'], self.checks[i]['number']) in self.ref_logic})
        logic_pointers = []
        for s in SOURCES:
            logic_names = {FROG_LABELS[heart][s]} if heart in FROG_LABELS else names | gift_names
            for n in sorted(logic_names):
                logic_pointers.extend(dict(pointer, name=n) for pointer in self.logic[s].get(n, ()))
        if inline_logic is not None:
            logic_pointers.append(dict(source=source, file=catalog, name=name, region=inline_logic, kind='inline'))
        row['logic'] = logic_pointers
        row['confidence'] = 'guess' if doubt else 'likely'
        row['evidence'] = doubt or 'Pinned source catalog; links use exact native IDs, explicit flag names or the documented reward crosswalk.'
        self.locations.append(row)

    def source_rows(self):
        scan_audit = {}
        for catalog in CATALOGS:
            path = f'data/{catalog}.json'
            table = self.oot.json(path)
            if catalog == 'locations':
                self.source_counts.update(ootrrUnmatchedUpstream=len(table['unmatched_oot']),
                                          ootrrUnmatchedRemake=len(table['unmatched_remake']))
            scanned = {}
            if catalog in SCANS:
                scan_path = f'data/{SCANS[catalog]}.json'
                scanned = {r['name']: r['state'] for r in self.oot.json(scan_path)['locations']}
                catalog_names = {r['name'] for r in table['locations']}
                scan_audit[path] = {
                    'scan': scan_path, 'states': dict(Counter(scanned.values())), 'retired': sorted(table['retire']),
                    'onlyInScan': [dict(name=n, state=scanned[n]) for n in sorted(scanned.keys() - catalog_names)],
                    'onlyInCatalog': sorted(catalog_names - scanned.keys()), 'confidence': 'likely',
                    'evidence': 'Exact-name catalog/scan comparison; a scan entry need not have a bound actor.'}
            for r in table['locations']:
                refs = [q['hash'] for q in r['refs']]
                fields = {}
                if r['name'] in scanned:
                    fields['scanState'] = scanned[r['name']]
                if r['name'] in set(table.get('retire', ())):
                    fields['retired'] = True
                labels = [dict(placementId=q, name=self.skull_names[q]['name'], grade=self.skull_names[q]['grade'])
                          for q in refs if r['kind'] == 'gs' and q in self.skull_names]
                if labels:
                    fields['alternateSkullNames'] = labels
                doubt = 'OOTRR skulltulas.json marks this location contested; source assignment stays unresolved.' if r['name'] in self.contested else None
                if r['name'] == 'Graveyard Dampe Race Freestanding PoH' and refs == ['7277816997830770001']:
                    doubt = 'OOTRR location list names this raw ID; the event audit and Clawshot use a different ID for the goal chest.'
                actor = r['item'] or self.items.get(r['vanilla'], {}).get('actor')
                self.add_row('ootrr', path, r['name'], r['name'], r['kind'], area=r['area'], item=r['vanilla'],
                             actor=actor, placements=refs, fields=fields, doubt=doubt,
                             inline_logic=r.get('region', '') if 'rule' in r else None)
        for r in self.oot.json('data/flow_locations.json')['locations']:
            accepted = [p for p in r['bound_flags'] if isinstance(p, str) and re.fullmatch(r'[\w.]+', p)]
            kind = 'heart_reward' if r['vanilla'] == 'Piece of Heart' else r['cat']
            grants = sorted({f"{Path(edit['file']).stem}/{edit['event']}" for edit in r['edits'] if edit['role'] == 'grant'})
            frog_checks = {HEART_IDS[g] for g in grants if g.startswith('MiniGame_FrogTenors/') and g in HEART_IDS}
            self.add_row('ootrr', 'data/flow_locations.json', r['name'], r['name'], kind, item=r['vanilla'], actor=r['item'],
                         extra=[self.named(p, 'candidate_check', 'ootrr:data/flow_locations.json bound flag') for p in accepted],
                         heart=next(iter(frog_checks), None) if len(frog_checks) == 1 else None,
                         grant_ids=grants, fields=dict(flowSupport=r['support']))
        skull_present = {q for r in self.locations if r['kind'] == 'gs' for q in r.get('placementIds', ())}
        for ident, r in sorted(self.skull_names.items()):
            if ident not in skull_present:
                self.add_row('ootrr', 'data/skull_names.json', ident, r['name'], 'gs', placements=[ident],
                             fields=dict(sourceGrade=r['grade']), doubt=None if r['grade'] == 'release' else 'OOTRR placement label is provisional.')
        seen_chests = {q for r in self.locations if 'chests' in r['categories'] for q in r.get('placementIds', ())}
        for r in self.event_chests['chests']:
            if r['hash'] not in seen_chests:
                self.add_row('ootrr', 'data/event_chests.json', r['hash'], r['location'] or r['event'], 'event_chest',
                             area=r.get('area'), item=r.get('vanilla'), actor=r['drop'], placements=[r['hash']])
        for r in self.oot_shops:
            self.add_row('ootrr', 'data/shops.json', r['target'], r['name'], 'shop_slot', area=r['shop'], item=r['item'], actor=r['actor'],
                         extra=[self.named(p, 'sale_counter', 'ootrr:data/shops.json counter for this shelf.') for p in r['counters']],
                         fields=dict(shelfIndex=r['slot']))
        entries = self.oot.json('data/entrances.json')
        for r in entries['entrances']:
            flags = [self.named(r['init_flag'], 'arrival_init', 'ootrr:data/entrances.json arrival initialization; not a checklist completion bit.')] if r['init_flag'] else []
            self.add_row('ootrr', 'data/entrances.json', r['hash'], r['name'], 'entrance', area=r['src_area'], placements=[r['hash']], extra=flags,
                         fields=dict(destination=r['dst_area'], entranceGroup=r['cat'], ages=r['ages'],
                                     route=dict(adult=r['adult'], child=r['child'], start=r['start'])))
        for r in self.claw.toml(C + 'locations.toml')['location']:
            ident, alias = r['id'], r['oot_randomizer_name']
            refs = [u64(ident)] if u64(ident) and r['kind'] != 'shop_slot' else []
            extra = []
            fields = {'upstreamName': alias} if alias and alias != r['name'] else {}
            if r['kind'] == 'shop_slot':
                shelf = self.claw_shops[ident]
                candidate = f"Shop_SoldNum.{shelf['owner']}.{shelf['index']}"
                if (candidate, shelf['index'], shelf['vanilla_item']) in self.counters:
                    extra.append(self.named(candidate, 'sale_counter', 'Exact keeper, shelf index and vanilla actor join: clawshot:shops.toml and ootrr:data/shops.json.'))
                fields.update(shelfIndex=shelf['index'], shopKeeper=shelf['owner'])
            self.add_row('clawshot', C + 'locations.toml', ident, r['name'], r['kind'], area=r['area'], item=r['vanilla_item'],
                         actor=r['vanilla_item'], placements=refs, aliases=[alias], extra=extra, fields=fields,
                         grant_ids=[ident] if r['kind'] in {'npc_gift', 'event_gift', 'song'} else ())
        for r in self.claw.toml(C + 'dungeon_entrances.toml')['mouth']:
            self.add_row('clawshot', C + 'dungeon_entrances.toml', r['id'], r['name'], 'entrance', area=r['outer_region'],
                         placements=[str(v['hash']) for v in [*r['outer'], r['inner']]], fields=dict(destination=r['lobby'], ages=r['entry_ages']))
        return scan_audit, entries

    def chest_audit(self):
        struct = self.flag_by_name[CHEST.rstrip('.')]
        ids = sorted((n.removeprefix(CHEST) for n in self.flag_by_name if n.startswith(CHEST)), key=int)
        members = {typed_hash(v): typed_hash(k) for k, v in struct['members']}
        flags = []
        for ident in ids:
            flag = self.chest_flag(ident)
            member = members[flag['hash']]
            if hex_key(murmur3(ident)) != member:
                raise ValueError(f'Chest Struct member hash disagrees: {ident}')
            flags.append(dict(flag, memberHash=member))
        if len(ids) != len(members):
            raise ValueError('Unaccounted chest Struct members')
        flag_by_id = {f['placementId']: f for f in flags}
        rooms = []
        for dungeon, index, room in self.rooms:
            ident = str(int(room['id'], 16))
            flag = flag_by_id.get(ident)
            rooms.append(dict(dungeon=dungeon, room=index, placementId=ident, namedFlag=flag['hash'] if flag else None,
                              rawIdSeenInFullSave=room['flagInFullSave'], ourKey=flag['ourKey'] if flag else MISS,
                              confidence='likely', evidence='Reference data/areas.json exact placement ID joined to ootrr:data/flags.json.'))
        events = []
        for e in self.event_chests['events']:
            reads, writes = [], []
            for row, target, role in [(e['flags_read'], reads, 'event_read'), (e['flags_set'], writes, 'event_write')]:
                for text in row:
                    match = re.fullmatch(r'([\w.]+)(?:(=|\+=)([\w.-]+))?', text)
                    if match:
                        name, op, value = match.groups()
                        flag = self.named(name, role, f"ootrr:data/event_chests.json {e['event']}; not itself generic open-state evidence.", value=value)
                        if op:
                            flag['operator'] = op
                        target.append(flag)
                    else:
                        raise ValueError(f'Unhandled chest event flag: {text}')
            events.append(dict(id=e['event'], verdict=e['verdict'], reads=reads, writes=writes, confidence='likely', evidence='ootrr:data/event_chests.json event audit.'))
        return dict(structHash=typed_hash(struct['hash']), namedFlags=flags, roomPlacements=rooms, events=events,
                    eventPlacements=[dict(id=r['hash'], name=r['location'] or r['event'], event=r['event'], verdict=r['verdict'],
                                          confidence='likely', evidence='ootrr:data/event_chests.json actor/event binding.') for r in self.event_chests['chests']],
                    stripUntested=self.event_chests['strip_event_untested'],
                    confidence='likely', evidence='OOTRR Bool/Struct rows reconcile by ID and Murmur3; Clawshot reports separate named and raw save reads.')

    def build(self):
        logic = self.logic_index()
        scans, entrances = self.source_rows()
        rows = sorted(self.locations, key=lambda r: (r['source'], r['catalog'], r['id']))
        if len({(r['source'], r['catalog'], r['id']) for r in rows}) != len(rows):
            raise ValueError('More than one row has the same source identity')
        coverage = {}
        cross_source = {}
        for project in SOURCES:
            subset = [r for r in rows if r['source'] == project]
            def counts(rs):
                return dict(rows=len(rs), distinctNames=len({r['name'] for r in rs}),
                            withOurKey=sum(r['ourKeys'] != MISS for r in rs),
                            withCompletionKey=sum(any(f['role'] in {'opened', 'pickup', 'check'} and f['ourKey'] != MISS
                                                      for f in r['flags']) for r in rs),
                            withChecklist=sum(bool(r['checklist']) for r in rs), withReferenceLogic=sum(bool(r['referenceLogic']) for r in rs),
                            withSourceLogic=sum(any(l['source'] == project for l in r['logic']) for r in rs),
                            distinctPlacementIds=len({q for r in rs for q in r.get('placementIds', ())}))
            coverage[project] = dict(**counts(subset), catalogs=dict(sorted(Counter(r['catalog'] for r in subset).items())),
                                     categories={c: counts([r for r in subset if c in r['categories']]) for c in CATEGORIES})
        for category in CATEGORIES:
            groups = [{q for r in rows if r['source'] == project and category in r['categories']
                       for q in r.get('placementIds', ())} for project in SOURCES]
            cross_source[category] = sorted(set.intersection(*groups), key=int)
        return dict(format=1, referenceCommit=BASE, sources=SOURCES, coverage=coverage,
                    sharedPlacementIds=cross_source, sourceCounts=self.source_counts, logicAudit=logic,
                    chestAudit=self.chest_audit(), scanAudit=scans,
                    entranceDiagnostics=dict(brokenAgeFields=len(entrances['broken']), unclassifiedActors=len(entrances['unclassified']),
                                             broken=[dict(id=r['hash'], name=r['name'], age=r['field'], map=r['map'], state=r['state']) for r in entrances['broken']],
                                             unclassified=[dict(id=r['hash'], name=r['name'], map=r['map'], category=r['cat']) for r in entrances['unclassified']],
                                             confidence='likely', evidence='ootrr:data/entrances.json; diagnostics not added to mapped entrance count.'),
                    locations=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('clone_root', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    trees = [PinnedTree(args.clone_root / src['repo'].split('/')[-1], src['commit']) for src in SOURCES.values()]
    audit = Audit(PinnedTree(ROOT, BASE), *trees).build()
    rows = audit.pop('locations')
    # One logical row per line keeps diffs compact even when a check has variant placements.
    header = json.dumps(audit, ensure_ascii=False, indent=2)
    table = ',\n'.join('    ' + json.dumps(row, ensure_ascii=False, separators=(',', ':')) for row in rows)
    args.output.write_text(header[:-2] + ',\n  "locations": [\n' + table + '\n  ]\n}\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
