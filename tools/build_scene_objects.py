"""Build data/scene-objects.json: the placed objects that matter to a save or to play, how each links to
save data, which dungeon room it is in, and counts for everything left out.

  python tools/build_scene_objects.py --romfs DIR --extract PRIVATE_DIR [--out data/scene-objects.json]

DIR is your own extracted 1.1.1 romfs, PRIVATE_DIR the output of tools/romfs_extract.py extract. Both are only read.
Selection rule, field meanings and limits: docs/scene-objects.md. The result is the same on every run.
"""
import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from key_name_recovery import load_byml
from romfs import romfs_from
from romfs_extract import BUILD, REPO, murmur3, require_build, scene_files

BUILD_ID = 'E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348'
KEY_LIST = 'GameData/GameDataList.Product.110.byml.zs'
ROOM_PARAM = 'DefaultDungeonRoomIndex'

# ---- which objects are published

KINDS = [  # first match wins; `node` is the actor's logic node without its ActorLogic prefix
    ('chest', 'node', r'(Trap|MiniGameChoice)?TreasureBox$'),
    ('gold_skulltula', 'actor', r'Enemy_Skulltula_Gold$'),
    ('display_only', 'actor', r'Enemy_.*_Dictionary(_Undefeated)?$'),
    ('enemy', 'actor', r'Enemy_'),
    ('npc', 'actor', r'(Npc|NPC)_'),
    ('shop_item', 'actor', r'Shop_'),
    ('collectible', 'actor', r'Item_|TBox_|Weapon_|HeartPieceAnchor$|FairySpirit_AppearPoint|Obj_(GerudoValley_)?Heart|Obj_Rupee|Obj_silverRupeeCounter|'
                             r'Obj_Fairy|Obj_Dungeon_SmallKey|Obj_Deku(Nut|Seed|Stick)$|Obj_Arrow_|Obj_Bottle_|Obj_TimeTemple_SpiritStone_|Obj_InsideJabu_Jabu_Stone_Water'),
    ('door', 'node', r'(Event|Restricted|Dungeon|Gate)?Door(InOutSeparateCondition|ChainLock)?$|(Switch)?Shutter$|MiniGameShutterWithTimer$|GanonCastle(Gate|Shutter)$'),
    ('door', 'actor', r'Obj_.*(SwitchShutter_|DoorChainLock_)'),
    ('switch', 'actor', r'(?i)Obj_.*switch'),
    ('switch', 'node', r'LightSwitch$|TwinSwitchOnce$'),
    ('warp', 'actor', r'FieldAndDungeonEntranceEventRequestActor$|Obj_.*WarpPoint_'),
    ('trigger', 'actor', r'Event(Proxy)?RequestActor|Obj_EnemyCounter_|SupplyItemResetSystemActor$'),
    ('puzzle', 'actor', r'Obj_.*(MovableBox_[A-Z]_|SliderBox_|SongOfTimeSign_|CapstanMirror_|GossipStone_|SmallFarm_|AmosStatue_)|OcarinaPoint_'),
]
RULES = [(k, w, re.compile(p)) for k, w, p in KINDS]
NOT_PUBLISHED = {'display_only'}


def kind_of(actor, node):
    return next((k for k, where, p in RULES if p.match(node if where == 'node' else actor)), None)


# ---- parameters

EVENT_PARAM = re.compile(r'Event(Name|Shutter|$)|EventName')  # the value is an event, even when a flag has the same name
SHOWN = re.compile(r'Drop__|.*EventName|OpenChainEvent$|OpenChainShutterEvent$|ShutterEvent$|NextBancParamName|NextStartPosName$|ScrubBusiness_ShopItemActorName|'
                   r'IsEnableRepeatOpen$|Enemy_Skulltula_Gold_(Nocturnal|IsMagicBeanSoil)$|IsGossipStoneAppearance$|PoeBig_FenceID$|IsInitOpen$|LimitSec$|ShopItemIndex$|SerenityDistance$')

# Structs whose members are named after a placement ID. Names are from docs/placement-flag-derivation.md and the
# published flag lists it cites; a name is used only when its hash is a struct in the key list.
ID_STRUCTS = ('IsTreasureBoxOpen', 'IsGoldSkullDead', 'IsChainLockDoorOpen', 'IsDoorKeepOpen', 'IsOpenHole', 'IsGoBackHome', 'IsCounterAlreadyStarted',
              'IsPlantedMagicBean_SmallFarm', 'IsSongOfTimeSymbolChangeState', 'HaveTalked_ScrubBusiness', 'IsAttacked_ScrubBusiness', 'IsNPC_ScrubBusiness',
              'CapstanMirrorDirIndex', 'AutoPlacementFixedSpawnAreaSpawnNum')
UNNAMED_ID_STRUCTS = (0x65136317, 0xf14d8bfc)


class Keys:
    """The game's own key list, as lookups."""

    def __init__(self, root):
        data = root['Data']
        self.key64 = {e['Hash']: e['ResetTypeValue'] for e in data['Bool64bitKey']}
        self.extra = {e['Hash']: e['ExtraByte'] for e in data['Bool64bitKey'] if 'ExtraByte' in e}
        self.types = {e['Hash']: t for t, entries in data.items() if t != 'Bool64bitKey' for e in entries}
        self.structs = {s['Hash']: {m['Hash']: m['Value'] for m in s['DefaultValue'] or []} for s in data.get('Struct', [])}

    def flag(self, name):
        """The type of a named key, or None when the list has no such name."""
        return self.types.get(murmur3(name))

    def members(self, i):
        """Structs that have a member named after placement ID `i`; named ones only when the full name also hashes to the member's key."""
        out = []
        for s in ID_STRUCTS:
            m = f'{s}_{i}' if s == 'IsGoldSkullDead' else str(i)
            if (v := self.structs.get(murmur3(s), {}).get(murmur3(m))) is not None and v == murmur3(f'{s}.{m}'): out.append(s)
        return out + [f'0x{h:08X}' for h in UNNAMED_ID_STRUCTS if murmur3(str(i)) in self.structs.get(h, {})]


# ---- scenes

def split_scene(scene):
    stage, _, layer = scene.rpartition('_')
    return stage, layer.lower()


def module(path): return path.rsplit('/', 1)[-1].removesuffix('.ain').removesuffix('.logic.module')


def logic_of(groups):
    """{placement ID: [(modules from outer to inner, room the group states or None)]}"""
    out = defaultdict(list)
    for g in groups or []:
        room = (g.get('Dynamic') or {}).get('DungeonRoomID')
        refs = g.get('References') or []
        inner = sorted(((r['Path'].removesuffix('AiGroup'), module(r['Logic'])) for r in refs if r.get('Logic')), key=lambda x: (len(x[0]), x))
        for r in refs:
            if not r.get('Logic'):
                out[r['Reference']].append(([module(g['Logic'])] + [m for p, m in inner if p and r['Path'].startswith(p)], room))
    return out


ROOM_NAME = re.compile(r'(.+?_(?:Level|Map)_Room_?[0-9A-Za-z]+(?:_[A-Z](?=_))?)')


def family(name):
    """'X_Level_Room_19_Prefab_c32c' -> 'X_Level_Room_19': the room a module is named for. The number is NOT the room index."""
    m = ROOM_NAME.match(name)
    return m.group(1) if m else None


def family_rooms(scenes):
    """{(stage, family): room} where every group of that family that states a room states the same one."""
    seen = defaultdict(set)
    for scene, root in scenes:
        for g in root.get('AiGroups') or []:
            room = (g.get('Dynamic') or {}).get('DungeonRoomID')
            if room is not None and (f := family(module(g['Logic']))): seen[split_scene(scene)[0], f].add(room)
    return {k: next(iter(v)) for k, v in seen.items() if len(v) == 1}


def rooms_of(params, logic, stage, named, count, door=False):
    """(room, where it comes from, room of its logic group when that differs or is all a door has). A door joins two rooms, so its logic names only one side."""
    stated = sorted({r for _, r in logic if r is not None})
    if ROOM_PARAM in params:
        room = params[ROOM_PARAM]
        return room, 'parameter' if 0 <= room < count else 'parameterOutsideList', next((r for r in stated if r != room), None)
    if door: return None, None, stated[0] if len(stated) == 1 else None
    if len(stated) == 1: return stated[0], 'logicGroup', None
    guess = {named[stage, f] for mods, _ in logic if (f := family(mods[0])) and (stage, f) in named}
    if len(guess) == 1 and not stated: return next(iter(guess)), 'moduleName', None
    return None, None, None


def saved(i, params, keys):
    """Does the key list hold a flag this placement names, or one derived from its ID?"""
    return i in keys.key64 or i ^ 2 in keys.key64 or bool(keys.members(i)) or bool(flags_of(params, keys))


def flags_of(params, keys):
    return {k: v for k, v in sorted(params.items()) if isinstance(v, str) and v and not EVENT_PARAM.search(k) and keys.flag(v)}


def short(v): return [round(x, 2) + 0.0 for x in v]


def record(a, kind, logic, stage, named, count, keys, modules):
    i, params = a['Hash'], a.get('Dynamic') or {}
    r = {'id': str(i), 'pos': short(a.get('Translate') or [])}
    if a.get('Rotate') and any(short(a['Rotate'])): r['rot'] = short(a['Rotate'])
    if a.get('Scale'): r['scale'] = short(a['Scale'])
    room, source, other = rooms_of(params, logic, stage, named, count, kind == 'door')
    if source: r['room'], r['roomFrom'] = room, source
    if other is not None: r['roomOfLogic'] = other
    direct = flags_of(params, keys)
    if direct: r['flags'] = direct
    if p := a.get('Presence'): r['existsIf'] = ('not ' if p.get('IsNegation') else '') + p['FlagName']
    if i in keys.key64: r['key'] = keys.key64[i]
    if i ^ 2 in keys.key64: r['keyXor2'] = keys.key64[i ^ 2]
    if m := keys.members(i): r['structs'] = m
    if e := [k for k, v in sorted(params.items()) if EVENT_PARAM.search(k) and isinstance(v, str) and v and keys.flag(f'HavePlayedEvent.{v}')]: r['playedKeyFor'] = e
    r['link'] = '+'.join(n for n, on in (('direct', 'flags' in r or 'existsIf' in r), ('derived', any(k in r for k in ('key', 'keyXor2', 'structs'))), ('event', 'playedKeyFor' in r)) if on) or 'unknown'
    if logic: r['logic'] = [modules.setdefault('>'.join(mods), len(modules)) for mods, _ in logic]
    if s := {k: v for k, v in sorted(params.items()) if SHOWN.match(k) and k not in direct and v != ''}: r['params'] = s
    if n := len(set(params) - set(direct) - set(r.get('params', ())) - {ROOM_PARAM}): r['otherParams'] = n
    return r


def build(scenes, actors, keys, stages, map_param):
    """The published tables from parsed inputs: [(scene, root)], {actor: components}, Keys, {stage: areas.json row}, map parameters."""
    part = lambda actor, name: actors.get(actor, {}).get(name, '').rsplit('/', 1)[-1].split('.')[0]
    named = family_rooms(scenes)
    out, where, rest, presence, policies = [], defaultdict(list), defaultdict(Counter), defaultdict(Counter), defaultdict(Counter)
    totals, kinds, links, room_from, check, supply = Counter(), Counter(), defaultdict(Counter), Counter(), defaultdict(Counter), Counter()
    room_out, published_actors, modules = Counter(), {}, {}
    order = {scene: n for n, (scene, _) in enumerate(scenes)}
    for scene, root in scenes:
        stage, layer = split_scene(scene)
        logic, rows, n = logic_of(root.get('AiGroups')), defaultdict(lambda: defaultdict(list)), Counter()
        room_count = len(map_param.get(stage, {}).get('Room') or [])
        for a in root.get('Actors') or []:
            i, actor, params = a['Hash'], a['Gyaml'], a.get('Dynamic') or {}
            node = part(actor, 'ActorLogicNodeRef').removeprefix('ActorLogic')
            has = bool(params) or i in logic
            where[i].append((scene, actor, a.get('Translate'), has))
            totals['objects'] += 1; totals['withParametersOrLogic'] += has; n['objects'] += 1
            totals['idIsKey'] += i in keys.key64; totals['idXor2IsKey'] += i ^ 2 in keys.key64
            policies[part(actor, 'ActorGameDataSetting') or 'none'][str(keys.key64.get(i)), str(keys.key64.get(i ^ 2))] += 1
            if p := a.get('Presence'): presence[p['FlagName'], bool(p.get('IsNegation'))][scene] += 1
            if keys.key64.get(i) == 88 and stage in stages:
                x = keys.extra.get(i)
                supply['absent' if x is None else 'sameAsAreaIndex' if x & 127 == stages[stage]['areaIndex'] else 'different'] += 1
                if x is not None and x >> 7: supply['highBit' + ('ResetActor' if actor == 'SupplyItemResetSystemActor' else 'Other')] += 1
            kind = kind_of(actor, node)
            if ROOM_PARAM in params:
                if not 0 <= params[ROOM_PARAM] < room_count: room_out[stage, params[ROOM_PARAM]] += 1
                else:
                    without = {k: v for k, v in params.items() if k != ROOM_PARAM}
                    guess, source, _ = rooms_of(without, logic.get(i, []), stage, named, room_count)
                    if source: check[source, 'door' if kind == 'door' else 'other'][guess == params[ROOM_PARAM]] += 1
            if kind is None and saved(i, params, keys): kind = 'other_saved'
            if kind is None or kind in NOT_PUBLISHED:
                rest[actor][scene] += 1
                if kind: totals[kind] += 1
                continue
            r = record(a, kind, logic.get(i, []), stage, named, room_count, keys, modules)
            rows[kind][actor].append(r); n[kind] += 1; kinds[kind] += 1
            for x in r['link'].split('+'): links[kind][x] += 1
            room_from[r.get('roomFrom') or ('noRoomFound' if room_count else 'sceneHasNoRooms')] += 1
            published_actors[actor] = {'actor': actor, 'respawnPolicy': part(actor, 'ActorGameDataSetting') or None, 'logicNode': node or None}
        s = stages.get(stage, {})
        out.append({'scene': scene, 'stage': stage, 'layer': layer, 'era': s.get('era'), 'areaIndex': s.get('areaIndex'), 'rooms': room_count or None,
                    'counts': {'all': n.pop('objects', 0), 'published': sum(n[k] for k in rows), **dict(sorted(n.items()))},
                    'objects': {k: {a: sorted(v, key=lambda r: int(r['id'])) for a, v in sorted(by.items())} for k, by in sorted(rows.items())}})
    repeated = {i: v for i, v in where.items() if len(v) > 1}
    subset = [(i, v) for i, v in ((i, [x for x in v if x[3]]) for i, v in where.items()) if v]
    text = lambda c: [{'key': k[0], 'keyXor2': k[1], 'objects': n} for k, n in sorted(c.items(), key=lambda x: (-x[1], x[0]))]
    return {
        'totals': {**{k: totals[k] for k in ('objects', 'withParametersOrLogic', 'idIsKey', 'idXor2IsKey')}, 'distinctIds': len(where), 'published': sum(kinds.values()),
                   'countedOnly': sum(sum(c.values()) for c in rest.values()), 'museumDisplays': totals['display_only'],
                   'distinctPlacementsWithKey': sum(i in keys.key64 or i ^ 2 in keys.key64 for i in where),
                   'keysExplained': sum(k in where or k ^ 2 in where for k in keys.key64), 'keysInList': len(keys.key64)},
        'baseline': {'rows': sum(len(v) for _, v in subset), 'distinctIds': len(subset), 'idsTwice': sum(len(v) == 2 for _, v in subset), 'idsThreeTimes': sum(len(v) == 3 for _, v in subset)},
        'kinds': [{'kind': k, 'objects': n, **{x: links[k][x] for x in ('direct', 'derived', 'event', 'unknown')}} for k, n in sorted(kinds.items(), key=lambda x: (-x[1], x[0]))],
        'roomSources': dict(sorted(room_from.items())),
        'roomCheck': [{'source': s, 'kind': k, 'agrees': c[True], 'differs': c[False]} for (s, k), c in sorted(check.items())],
        'roomParameterOutsideList': [{'stage': s, 'value': v, 'objects': n} for (s, v), n in sorted(room_out.items())],
        'respawnPolicies': [{'policy': p, 'keys': text(c)} for p, c in sorted(policies.items())],
        'supplyKeyByte': dict(sorted(supply.items())),
        'supplyKeysWithoutPlacement': dict(sorted(Counter(str(x & 127) for k, x in keys.extra.items() if k not in where and k ^ 2 not in where).items(), key=lambda x: int(x[0]))),
        'existenceFlags': [{'flag': f, 'negated': neg, 'type': keys.flag(f), 'objects': sum(c.values()), 'scenes': sorted(order[s] for s in c)} for (f, neg), c in sorted(presence.items())],
        'repeatedIds': [{'id': str(i), 'actor': v[0][1], 'sameActor': len({x[1] for x in v}) == 1, 'samePosition': len({json.dumps(x[2]) for x in v}) == 1, 'scenes': [x[0] for x in v]}
                        for i, v in sorted(repeated.items())],
        'actors': [published_actors[a] for a in sorted(published_actors)],
        'logicModules': list(modules),
        'scenes': out,
    }, rest


def flat(v): return json.dumps(v, ensure_ascii=False, separators=(',', ':'))


def lines(items, a, b): return f'{a}\n' + ',\n'.join(items) + f'\n{b}' if items else a + b


def text_of(data):
    """JSON with one record per line, so a diff shows single objects."""
    def scene(s):
        objects = lines([f'{flat(k)}:' + lines([f'{flat(a)}:' + lines([flat(r) for r in v], '[', ']') for a, v in by.items()], '{', '}') for k, by in s['objects'].items()], '{', '}')
        return flat({k: v for k, v in s.items() if k != 'objects'})[:-1] + f',"objects":{objects}}}'
    def top(k, v):
        if k == 'scenes': return lines([scene(s) for s in v], '[', ']')
        if k == 'countedOnly': return lines([f'{flat(a)}:{flat(c)}' for a, c in v.items()], '{', '}')
        if isinstance(v, list): return lines([flat(x) for x in v], '[', ']')
        return flat(v)
    return lines([f'{flat(k)}:{top(k, v)}' for k, v in data.items()], '{', '}') + '\n'


def load(romfs_arg, extract):
    romfs = romfs_from(romfs_arg)
    require_build(romfs)
    actors = {a: x['components'] for a, x in json.loads((Path(extract) / 'actors.json').read_text(encoding='utf-8'))['actors'].items()}
    stages = {s['id']: s for s in json.loads((REPO / 'data' / 'areas.json').read_text(encoding='utf-8'))['bancStages']}
    return romfs, list(scene_files(romfs)), actors, Keys(load_byml(romfs.read(KEY_LIST))), stages


def excluded(romfs, scenes):
    return {'masterQuestSceneFiles': sum('_MQ' in s for s, _ in scenes), 'addOnFiles': len(romfs.files('AoC1')), 'scenesWithoutObjects': [s for s, r in scenes if not r.get('Actors')]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--romfs'); ap.add_argument('--extract', required=True); ap.add_argument('--out', default=str(REPO / 'data' / 'scene-objects.json'))
    o = ap.parse_args()
    romfs, scenes, actors, keys, stages = load(o.romfs, o.extract)
    out = excluded(romfs, scenes)
    scenes = [s for s in scenes if '_MQ' not in s[0]]
    tables, rest = build(scenes, actors, keys, stages, romfs.byml('Banc/BancBasedResource/MapParam.byml.zs'))
    index = {s: n for n, (s, _) in enumerate(scenes)}
    data = {'build': BUILD, 'buildId': BUILD_ID, 'confidence': 'likely',
            'method': 'Read from the scene files, actor components, map parameters and key list of a local 1.1.1 copy with tools/build_scene_objects.py. Static files only: nothing here was seen in the running game.',
            'excluded': out, **tables,
            'countedOnly': {a: {str(index[s]): n for s, n in sorted(c.items(), key=lambda x: index[x[0]])} for a, c in sorted(rest.items())}}
    Path(o.out).write_text(text_of(data), encoding='utf-8', newline='\n')
    print(json.dumps({**data['totals'], 'bytes': Path(o.out).stat().st_size}))


if __name__ == '__main__':
    main()
