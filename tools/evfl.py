"""Read-only parser for the game's event flow files (Event/EventFlow/*.bfevfl.zs).

Only structure is read: entry points, events and how they lead to each other, the action or
query each one calls and its parameters. Dialogue text is not in these files.

Two event types are not in the older, publicly documented format: 'callswitch' runs another
flow and branches on what it returns, and 'return' ends a flow with a 32-bit answer.
"""
import struct
from romfs import FormatError

ACTION, SWITCH, FORK, JOIN, SUBFLOW, CALL_SWITCH, RETURN = range(7)
NONE = 0xffff
EVENT_SIZE = 0x30  # container version 4 of this game; older games use 0x28


class _Reader:
    def __init__(self, b): self.b = b
    def u8(self, o): return self.b[o]
    def u16(self, o): return struct.unpack_from('<H', self.b, o)[0]
    def u32(self, o): return struct.unpack_from('<I', self.b, o)[0]
    def ptr(self, o): return struct.unpack_from('<Q', self.b, o)[0]
    def text(self, o):
        """A length-prefixed string at the address stored at `o`."""
        p = self.ptr(o)
        return self.b[p + 2:p + 2 + self.u16(p)].decode('utf-8') if p else ''
    def names(self, p):
        """Names of a DIC table, in order (the root entry is skipped)."""
        if not p: return []
        if self.b[p:p + 4] != b'DIC ': raise FormatError('bad dictionary in event flow')
        return [self.text(p + 8 + 16 * (i + 1) + 8) for i in range(self.u32(p + 4))]
    def params(self, p):
        if not p: return {}
        if self.u8(p) != 1: raise FormatError('event parameters are not a container')
        n = self.u16(p + 2)
        return dict(zip(self.names(self.ptr(p + 8)), (self.item(self.ptr(p + 16 + 8 * i)) for i in range(n))))
    def item(self, p):
        t, n, at = self.u8(p), self.u16(p + 2), p + 16
        if t == 0: return {'argument': self.text(at)}  # the caller's value of that name
        if t == 1: return self.params(p)
        one = {2: lambda o: struct.unpack_from('<i', self.b, o)[0], 3: lambda o: self.u32(o) != 0,
               4: lambda o: struct.unpack_from('<f', self.b, o)[0]}
        if t in one: return one[t](at)
        if t in (5, 6): return self.text(at)
        if t in (7, 8, 9): return [one[t - 5](at + 4 * i) for i in range(n)]
        if t in (10, 11): return [self.text(at + 8 * i) for i in range(n)]
        if t == 12: return [self.text(at), self.text(at + 8)]
        raise FormatError(f'event parameter type {t} is not supported')


def flows(b):
    """[{name, actors, entries: {name: event index}, events: [...]}] of one file."""
    if b[:6] != b'BFEVFL': raise FormatError('not an event flow file')
    r = _Reader(b)
    try:
        table = r.ptr(0x28)
        return [_flow(r, r.ptr(table + 8 * i)) for i in range(r.u16(0x20))]
    except (struct.error, IndexError, UnicodeDecodeError) as e:
        raise FormatError(f'damaged event flow: {e}') from None


def _flow(r, o):
    if r.b[o:o + 4] != b'EVFL': raise FormatError('bad flowchart')
    n_actors, n_events, n_entries = r.u16(o + 0x10), r.u16(o + 0x16), r.u16(o + 0x18)
    actors = []
    for i in range(n_actors):
        a = r.ptr(o + 0x28) + 0x38 * i
        listed = lambda at, n: [r.text(r.ptr(at) + 8 * k) for k in range(n)]
        actors.append({'name': r.text(a), 'sub': r.text(a + 8), 'actions': listed(a + 0x18, r.u16(a + 0x30)), 'queries': listed(a + 0x20, r.u16(a + 0x32))})
    cases = lambda c, n: [[r.u32(c + 8 * k), r.u16(c + 8 * k + 4)] for k in range(n)]
    events = []
    for i in range(n_events):
        e = r.ptr(o + 0x30) + EVENT_SIZE * i
        t, ev = r.u8(e + 8), {'name': r.text(e)}
        if t in (ACTION, SWITCH):
            who, what = r.u16(e + 0xc), r.u16(e + 0xe)
            calls = actors[who]['queries' if t == SWITCH else 'actions']
            ev.update(type='switch' if t == SWITCH else 'action', actor=actors[who]['name'], call=calls[what], params=r.params(r.ptr(e + 0x10)))
            if t == ACTION: ev['next'] = r.u16(e + 0xa)
            else: ev['cases'] = cases(r.ptr(e + 0x18), r.u16(e + 0xa))
        elif t == FORK:
            f = r.ptr(e + 0x10)
            ev.update(type='fork', forks=[r.u16(f + 2 * k) for k in range(r.u16(e + 0xa))], join=r.u16(e + 0xc))
        elif t == JOIN: ev.update(type='join', next=r.u16(e + 0xa))
        elif t == SUBFLOW:
            ev.update(type='subflow', next=r.u16(e + 0xa), params=r.params(r.ptr(e + 0x10)), flow=r.text(e + 0x18), entry=r.text(e + 0x20))
        elif t == CALL_SWITCH:
            ev.update(type='callswitch', params=r.params(r.ptr(e + 0x10)), cases=cases(r.ptr(e + 0x18), r.u16(e + 0xa)), flow=r.text(e + 0x20), entry=r.text(e + 0x28))
        elif t == RETURN: ev.update(type='return', value=r.u32(e + 0xc))
        else: raise FormatError(f'event type {t} is not supported')
        for k in [ev.get('next', NONE), ev.get('join', NONE), *ev.get('forks', []), *(c[1] for c in ev.get('cases', []))]:
            if k != NONE and k >= n_events: raise FormatError('event leads outside the flowchart')
        events.append(ev)
    names, at = r.names(r.ptr(o + 0x38)), r.ptr(o + 0x40)
    entries = {names[i]: r.u16(at + 0x20 * i + 0x1c) for i in range(n_entries)}
    return {'name': r.text(o + 0x20), 'actors': actors, 'entries': entries, 'events': events}


def targets(event):
    """Indices of the events that can follow this one."""
    out = [event.get('next', NONE), *event.get('forks', []), event.get('join', NONE), *(c[1] for c in event.get('cases', []))]
    return [i for i in out if i != NONE]


def reach(flow):
    """{event index: sorted entry names that can lead to it}. Handles loops."""
    out = {}
    for name, start in flow['entries'].items():
        todo, seen = [start], set()
        while todo:
            i = todo.pop()
            if i in seen or i == NONE: continue
            seen.add(i); out.setdefault(i, []).append(name)
            todo += targets(flow['events'][i])
    return {i: sorted(v) for i, v in out.items()}
