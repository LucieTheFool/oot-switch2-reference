"""Rooms, doors, locks and puzzle conditions of one dungeon, read from its scene files and logic modules.

Used by tools/build_dungeon_routes.py. Rules, checks and limits: docs/dungeon-routes.md.
"""
import math
import re
from collections import Counter, defaultdict

from build_event_graph import Module, either, every, leaves, negate, stem_logic
from build_scene_objects import family, module as short

DOOR_NODES = ('ActorLogicSwitchShutter', 'ActorLogicDungeonDoor')
SWITCH_NODE = re.compile(r'StepSwitch|Stepswitch|EyeSwitch|SwitchHit|DiveSwitch|SolarSwitch|RustySwitch|HammerSwitch|_Switch(?!Shutter|Lamp)')
KEY_ITEMS = {'Item_Dungeon_SmallKey': 'small', 'Item_Dungeon_BossKey': 'boss', 'Obj_Dungeon_SmallKey': 'small'}
AT_DOOR, NEAR_DOOR, PASSAGE = 4.0, 6.0, 5.0  # how near an entrance volume must be to a door, or to the volume of the next room
THIRD = 2.0  # how near a left-over volume must be to one that already has a partner
ABOVE, SHAFT = 1.2, 16.0  # two volumes over each other: most sideways offset, most height
MOST_LEAVES = 60


def dynamic(a): return a.get('Dynamic') or {}


def place(a): return a.get('Translate') or [0.0, 0.0, 0.0]


def facing(a):
    """The direction of the actor's own +Z axis (rotation order X, Y, Z)."""
    x, y, z = a.get('Rotate') or (0.0, 0.0, 0.0)
    return (math.cos(x) * math.sin(y) * math.cos(z) + math.sin(x) * math.sin(z),
            math.cos(x) * math.sin(y) * math.sin(z) - math.sin(x) * math.cos(z), math.cos(x) * math.cos(y))


def ahead(door, pos): return sum((p - q) * d for p, q, d in zip(pos, place(door), facing(door)))


# ---- conditions

def tidy(c):
    """Fold constants and drop repeats. The meaning stays the same."""
    if not isinstance(c, dict): return c
    if 'not' in c:
        v = tidy(c['not'])
        return (not v) if isinstance(v, bool) else negate(v)
    for kind, decides in (('all', False), ('any', True)):
        if kind not in c: continue
        out = []
        for x in c[kind]:
            x = tidy(x)
            if x is decides: return decides
            if isinstance(x, bool): continue
            for y in (x[kind] if isinstance(x, dict) and set(x) == {kind} else [x]):
                if y not in out: out.append(y)
        if not out: return not decides
        return out[0] if len(out) == 1 else {kind: out}
    return c


class Frame(Module):
    """One use of a logic module at one place in the scene. Inputs come from the module around it."""

    def __init__(self, reader, name, prefix, scene, outer=None, call=None):
        super().__init__(reader.graph, name, reader.module(name))
        self.reader, self.prefix, self.scene, self.outer, self.call, self.inner = reader, prefix, scene, outer, call, {}
        for i, n in enumerate(self.nodes):
            if n['module'] and self.depth() < 8 and reader.has(n['name']):
                at = scene['inner'].get((prefix, self.instance(n)))
                self.inner[i] = Frame(reader, n['name'], at, scene, self, i)

    def depth(self): return 0 if self.outer is None else 1 + self.outer.depth()
    def instance(self, n): return next((p['value'] for p in n['params'] if p['name'] == 'InstanceName' and p.get('value')), None)
    def path(self): return ([] if self.outer is None else self.outer.path()) + [short(self.name)]

    def actor(self, n):
        name = self.instance(n)
        return self.scene['actors'].get(self.scene['paths'].get(self.prefix + name)) if name and self.prefix is not None else None

    def walk(self):
        yield self
        for f in self.inner.values(): yield from f.walk()

    def asked(self, i, name, busy=()): return tidy(either(self.inputs(self.nodes[i], name, busy)))

    def output(self, i, name, busy=()):
        here = (id(self), i)
        if here in busy: return {'unknown': 'depends on itself'}
        n, deeper = self.nodes[i], (*busy, here)
        c = n['name']
        if n['type'] == 'module-input-bool':
            key = n['params'][0].get('value') if n['params'] else None
            if self.outer is None: return bool(next((p.get('value') for p in n['inputs']), False))
            return either(self.outer.inputs(self.outer.nodes[self.call], key, deeper)) if self.outer.given(self.outer.nodes[self.call], key) else False
        if n['module']:
            f = self.inner.get(i)
            found = [j for j, m in enumerate(f.nodes) if m['type'] == 'module-output-bool' and m['params'][0].get('value') == name] if f else []
            return either(f.inputs(f.nodes[found[0]], f.nodes[found[0]]['inputs'][0]['name'], deeper)) if len(found) == 1 else {'unknown': f'output {name} of {short(c)}'}
        # Latches, pulses and delays change when an answer comes and how long it lasts, not what it needs.
        if c.startswith(('OperateAND', 'OperateOR')) and name in ('True', 'False'):
            r = (every if 'AND' in c else either)(self.inputs(n, 'BoolMulti', deeper))
            return r if name == 'True' else negate(r)
        if c == 'OperateInvertBool': return negate(either(self.inputs(n, 'Bool', deeper)))
        if c in ('HoldGeneralDelayBool', 'OperateGameDataAllocAutogenGameData'): return either(self.inputs(n, 'Bool', deeper))
        r = super().output(i, name, ())
        a = self.actor(n)
        if isinstance(r, dict) and 'state' in r and a is not None:
            r = {'state': name, 'actor': a['Gyaml'], 'id': str(a['Hash']), **{k: v for k, v in r.items() if k in ('events', 'value')}}
        elif isinstance(r, dict) and 'areas' in r:
            r = {'state': name, 'who': r.get('who'), 'areas': sorted({str(b['Hash']) if (b := self.scene['actors'].get(self.scene['paths'].get((self.prefix or '') + x))) else x for x in r['areas']})}
        return r


class Reader:
    """Logic modules on demand."""

    def __init__(self, graph, load): self.graph, self.load, self.seen = graph, load, {}

    def module(self, name):
        if name not in self.seen: self.seen[name] = self.load(name)
        return self.seen[name]

    def has(self, name): return self.module(name) is not None


def frames(reader, groups, actors):
    """[(group, outermost frame)] for every logic group whose module exists, and the names of those that do not."""
    out, missing = [], Counter()
    for g in groups:
        paths, inner = {}, {}
        for r in g.get('References') or []:
            path = r.get('Path', '')
            if 'InstanceName' in r:
                here = path.rsplit('/', 1)[0] + '/' if '/' in path else ''
                inner[here[:-1].rsplit('/', 1)[0] + '/' if here.count('/') > 1 else '', r['InstanceName']] = here
            else: paths[path] = r.get('Reference')
        name = stem_logic(g.get('Logic', ''))
        if reader.has(name): out.append((g, Frame(reader, name, '', {'paths': paths, 'inner': inner, 'actors': actors})))
        else: missing[short(name)] += 1
    return out, missing


# ---- rooms

def group_rooms(groups, actors):
    """{position of the group: (room, how it is known)}.

    The game leaves DungeonRoomID out for room 0: no group ever states 0, and in each dungeon exactly one group with a
    room centre has no ID. Other groups without an ID take the room most of their objects state, or that of their family.
    """
    stated, out, families = {}, {}, defaultdict(set)
    for i, g in enumerate(groups):
        r = dynamic(g).get('DungeonRoomID')
        if r is not None:
            out[i] = (r, 'stated')
            if f := family(short(stem_logic(g.get('Logic', '')))): families[f].add(r)
    for i, g in enumerate(groups):
        if i in out: continue
        inside = [a for r in g.get('References') or [] if (a := actors.get(r.get('Reference')))]
        votes = Counter(dynamic(a)['DefaultDungeonRoomIndex'] for a in inside if 'DefaultDungeonRoomIndex' in dynamic(a)).most_common()
        f = family(short(stem_logic(g.get('Logic', ''))))
        if any(a['Gyaml'] == 'DungeonRoomCenterAnchor' for a in inside): out[i] = (0, 'left out, so 0')
        elif votes and (len(votes) == 1 or votes[0][1] > votes[1][1]): out[i] = (votes[0][0], 'its objects')
        elif len(families.get(f, ())) == 1: out[i] = (next(iter(families[f])), 'module name')
    return out


def volumes(groups, actors, rooms):
    """[(room, volume)] for the DungeonRoomArea volumes, which stand at the ways into a room."""
    out = {}
    for i, g in enumerate(groups):
        for r in g.get('References') or []:
            a = actors.get(r.get('Reference'))
            if a and a['Gyaml'] == 'DungeonRoomArea' and i in rooms: out[a['Hash']] = (rooms[i][0], a)
    return [out[k] for k in sorted(out)]


def sides(door, vols):
    """({'plus': room, 'minus': room}, how) for the two sides of a door; plus is the side its +Z axis points to.

    The nearest volumes of two different rooms name the sides. The room stated on the door itself is one of them, so it
    also fills a side that has no volume. A side that stays open is None.
    """
    own, near = dynamic(door).get('DefaultDungeonRoomIndex'), []
    for limit in (AT_DOOR, NEAR_DOOR):
        near = [(math.dist(place(a), place(door)), r, a) for r, a in vols if math.dist(place(a), place(door)) < limit]
        if near: break
    best = {}
    for d, r, a in sorted(near, key=lambda x: (x[0], x[1])): best.setdefault(r, ahead(door, place(a)))
    two = list(best.items())[:2]
    if len(two) == 2 and own in best and own not in dict(two):  # three rooms meet here: keep the door's own room
        two = [(own, best[own])] + ([x for x in best.items() if x[1] * best[own] < 0] or [x for x in two])[:1]
    if len(two) == 2:
        two.sort(key=lambda x: -x[1])
        return {'plus': two[0][0], 'minus': two[1][0]}, 'entrance volumes'
    out = {'plus': None, 'minus': None}
    if not two: return out, None
    side = 'plus' if two[0][1] > 0 else 'minus'
    out[side] = two[0][0]
    if own is None or own == two[0][0]: return out, 'one entrance volume'
    out['minus' if side == 'plus' else 'plus'] = own
    return out, 'entrance volume and own room'


def side_objects(door, objects, side, known=None):
    """The room of the objects on one side of a door, when at least two are near and four of five agree. See the test in the doc."""
    sign, near = 1 if side == 'plus' else -1, []
    for r, p in objects:
        d, a = math.dist(p, place(door)), sign * ahead(door, p)
        if d < 14 and a > 0.7 and a / d > 0.35 and abs(p[1] - place(door)[1]) < 4 and r != known: near.append((d, r))
    votes = Counter(r for _, r in sorted(near)[:5])
    if votes.total() < 2: return None
    r, n = votes.most_common(1)[0]
    return r if n >= 0.8 * votes.total() else None


def pairs_of(free, distance):
    """Pairs of volumes of different rooms that are each other's nearest; `distance` gives None when a pair is out."""
    near = {}
    for i, (r, a) in enumerate(free):
        options = [(d, j) for j, (q, b) in enumerate(free) if q != r and (d := distance(place(a), place(b))) is not None]
        if options: near[i] = min(options)
    return [(i, j) for i, (_, j) in near.items() if i < j and near.get(j, (0, None))[1] == i]


def shaft(p, q): return abs(p[1] - q[1]) if math.hypot(p[0] - q[0], p[2] - q[2]) <= ABOVE and abs(p[1] - q[1]) <= SHAFT else None


def passages(vols, used):
    """[(kind, volume, volume)] for ways without a door, and the volumes that stay alone.

    'open': two volumes next to each other. 'shaft': two volumes straight above each other, the higher one first.
    """
    out, free = [], [(r, a) for r, a in vols if a['Hash'] not in used]
    for kind, distance in (('open', lambda p, q: d if (d := math.dist(p, q)) <= PASSAGE else None), ('shaft', shaft)):
        pairs = pairs_of(free, distance)
        for i, j in pairs:
            a, b = (free[i], free[j]) if kind == 'open' or place(free[i][1])[1] >= place(free[j][1])[1] else (free[j], free[i])
            out.append((kind, a, b))
        done = {k for p in pairs for k in p}
        free = [v for k, v in enumerate(free) if k not in done]
        if kind == 'open':  # a third room at the same spot
            alone = []
            for r, a in free:
                near = min(((math.dist(place(a), place(b)), b['Hash'], q, b) for q, b in vols if q != r), default=None)
                if near and near[0] <= THIRD: out.append((kind, (r, a), (near[2], near[3])))
                else: alone.append((r, a))
            free = alone
    return out, free


# ---- one dungeon

def door_lock(door, node, frame, is_key):
    name = f"IsChainLockDoorOpen.{door['Hash']}"
    if not is_key(name): return None
    return {'key': 'boss' if 'BossDoor' in (frame.instance(node) or '') else 'small', 'openFlag': name}


def limited(c):
    c = tidy(c)
    n = sum(1 for _ in leaves(c))
    return {'unknown': f'condition with {n} parts, too long to list'} if n > MOST_LEAVES else c


def read(actors, groups, reader, is_key):
    """Everything the files say about one dungeon, before routes are worked out."""
    rooms = group_rooms(groups, actors)
    vols = volumes(groups, actors, rooms)
    tops, missing = frames(reader, groups, actors)
    index = {id(g): i for i, g in enumerate(groups)}
    nodes, setters, starters, moves, seen = [], defaultdict(list), {}, [], set()
    for g, top in tops:
        room = rooms.get(index[id(g)], (None, None))[0]
        for f in top.walk():
            for i, n in enumerate(f.nodes):
                if n['name'] == 'TriggerGameDataSetBoolTrue':
                    flag, _ = f.text(n, 'GameDataNameBool')
                    row = {'when': limited(f.asked(i, 'IsDrive')), 'module': '>'.join(f.path())}
                    if flag and row['when'] is not False and row not in setters[flag]: setters[flag].append(row)
                a = f.actor(n)
                if a is not None and n['name'] == 'ActorLogicEventRequestActor' and f.given(n, 'EventRequestTrigger'):
                    starters[str(a['Hash'])] = {'event': dynamic(a).get('RequestEventName'), 'when': limited(f.asked(i, 'EventRequestTrigger'))}
                elif a is not None:
                    c = [limited(f.asked(i, p['name'])) for p in n['inputs'] if p['type'] == 'bool' and 'from' in p]
                    if c: moves.append((a, c))
                if a is not None and a['Hash'] not in seen:
                    seen.add(a['Hash'])
                    nodes.append((a, n, i, f, room))
    doors, gates, used = [], [], set()
    for a, n, i, f, room in nodes:
        if n['name'] not in DOOR_NODES: continue
        used |= {v['Hash'] for _, v in vols if math.dist(place(v), place(a)) < AT_DOOR}
        s, how = sides(a, vols)
        doors.append({'id': str(a['Hash']), 'actor': a['Gyaml'], 'pos': [round(x, 2) for x in place(a)],
                      'rooms': s, 'how': how, 'ownRoom': dynamic(a).get('DefaultDungeonRoomIndex'), 'moduleRoom': room,
                      'lock': door_lock(a, n, f, is_key),
                      'barred': {'plus': limited(f.asked(i, 'LockPlusZ')) if f.given(n, 'LockPlusZ') else False, 'minus': limited(f.asked(i, 'LockMinusZ')) if f.given(n, 'LockMinusZ') else False},
                      'module': '>'.join(f.path())})
    spots = [d['pos'] for d in doors]
    lone = [a for a in actors.values() if a['Gyaml'].startswith('Obj_Door_') and 'Dictionary' not in a['Gyaml'] and all(math.dist(place(a), p) > 1.5 for p in spots)]
    for a, n, i, f, room in nodes:
        if n['name'] == 'ActorLogicShutter' and all(math.dist(place(a), p) > 2.5 for p in spots):
            gates.append({'id': str(a['Hash']), 'actor': a['Gyaml'], 'pos': [round(x, 2) for x in place(a)], 'room': dynamic(a).get('DefaultDungeonRoomIndex', room), 'open': limited(f.asked(i, 'Open')), 'module': '>'.join(f.path())})
    ways, alone = passages(vols, used)
    return {'rooms': rooms, 'volumes': vols, 'nodes': nodes, 'setters': dict(setters), 'starters': starters, 'moves': moves, 'doors': sorted(doors, key=lambda d: int(d['id'])), 'gates': sorted(gates, key=lambda d: int(d['id'])),
            'plainDoors': sorted(lone, key=lambda a: a['Hash']), 'passages': ways, 'alone': alone, 'missing': missing}


# ---- keys and routes

class World:
    """What can come true with the rooms reached so far. Everything only grows: this never says a way is shut when the
    files leave it open, so the key numbers are lower bounds. Items, enemies and ledges are not looked at."""

    def __init__(self, setters=(), starters=(), where=()): self.setters, self.starters, self.where = dict(setters), dict(starters), dict(where)

    def can(self, c, want, got, busy=()):
        if isinstance(c, bool): return c is want
        if isinstance(c, dict):
            if 'not' in c: return self.can(c['not'], not want, got, busy)
            for kind in ('all', 'any'):
                if kind in c: return (all if (kind == 'all') is want else any)(self.can(x, want, got, busy) for x in c[kind])
        if not want: return True  # nothing here is true from the start
        name = c if isinstance(c, str) else str(c.get('node', ''))
        if name.startswith('flag:') and name[5:] in self.setters:
            if name in busy: return False
            return any(self.can(s, True, got, (*busy, name)) for s in self.setters[name[5:]])
        if isinstance(c, dict) and 'id' in c:
            i = c['id']
            if i in self.starters and i not in busy: return self.can(self.starters[i], True, got, (*busy, i))
            return self.where.get(i) is None or self.where[i] in got
        return True

    def passes(self, barred, got): return barred is False or self.can(barred, False, got)


def edges_of(doors, ways):
    """[(from, to, lock, barred)] and the small-key doors in use. `ways` are (from, to, both ways?). A lock is None, 'boss' or a position in the list."""
    out, locks = [], []
    for d in doors:
        a, b = d['rooms']['plus'], d['rooms']['minus']
        if a is None or b is None or a == b: continue
        lock = None
        if d['lock']: lock = 'boss' if d['lock']['key'] == 'boss' else len(locks)
        if isinstance(lock, int): locks.append(d['id'])
        out += [(a, b, lock, d['barred']['plus']), (b, a, lock, d['barred']['minus'])]
    for a, b, both in ways: out += [(a, b, None, False)] + ([(b, a, None, False)] if both else [])
    return out, locks


def reach(edges, start, opened, world=None):
    """Rooms joined to the start when the given locks are open. Without a world, barred doors count as open."""
    got = set(start)
    while True:
        more = {b for a, b, lock, barred in edges if a in got and b not in got and (lock in (None, 'boss') or lock in opened) and (world is None or world.passes(barred, got))}
        if not more: return got
        got |= more


def orders(edges, start, world):
    """Every set of small locks that can be open, following any order of spending keys: [(opened, rooms, next locks)]."""
    out, todo, seen = [], [frozenset()], {frozenset()}
    while todo:
        opened = todo.pop(0)
        got = reach(edges, start, opened, world)
        options = sorted({lock for a, _, lock, barred in edges if isinstance(lock, int) and lock not in opened and a in got and (world is None or world.passes(barred, got))})
        out.append((opened, got, options))
        for lock in options:
            if (more := opened | {lock}) not in seen: seen.add(more); todo.append(more)
    return out


def key_needs(states):
    """{room: (fewest keys, keys that are enough in any order)}. The second is one more than the most keys that can be
    spent while the room is still shut: with that many keys no order of doors leaves the room closed."""
    fewest, most, rooms = {}, {}, set().union(*(got for _, got, _ in states))
    for opened, got, _ in states:
        for r in rooms:
            if r in got: fewest[r] = min(fewest.get(r, len(opened)), len(opened))
            else: most[r] = max(most.get(r, 0), len(opened))
    return {r: (fewest[r], most[r] + 1 if r in most else 0) for r in sorted(rooms)}


def collect(states, count, keys_in):
    """Play the locks with the keys found on the way. `keys_in` is {room: small keys lying there}.
    Returns (every lock can be opened, some order leaves locks shut with no key left)."""
    table = {opened: (got, options) for opened, got, options in states}
    todo, seen, done, stuck = [frozenset()], {frozenset()}, False, False
    while todo:
        opened = todo.pop()
        got, options = table[opened]
        if len(opened) == count: done = True; continue
        if sum(n for r, n in keys_in.items() if r in got) <= len(opened) or not options: stuck = True; continue
        for lock in options:
            if (more := opened | {lock}) not in seen: seen.add(more); todo.append(more)
    return done, stuck
