"""Read Longshot's live telemetry (newline-delimited JSON) into plain observations.

    python tools/telemetry.py capture.ndjson      # or - for standard input

Reads a file or a stream it is given. It opens no socket or process, sends nothing and writes nothing
but its own output. The format is described in docs/live-observations.md; written from that
description, for the stable release v3.1.1 (`oot` events) and v4.0.0 to v4.2.0 (the same, named `game`).

One observation per sample. A value the sample does not give is None, and `missing` says why:
  unreadable     sent as null: the game value could not be read
  not-sent       the key is absent
  wrong-type     present, but not what the format says
  not-in-format  this telemetry never carries it (room, floor, dialogue, enemies)
"""
import argparse, json, math, re, sys

SAMPLE_EVENTS = ('oot', 'game')      # v3.x, v4.x
OTHER_EVENTS = ('present', 'state', 'log', 'log_dropped', 'map')
NOT_IN_FORMAT = ('room', 'floor', 'dialogue', 'enemies')
MAX_LINE = 1 << 20
FLAG_KEY = re.compile(r'0x[0-9a-fA-F]{8}\Z')
ENUM = re.compile(r'#[0-9a-fA-F]{8}\Z')


def _number(v): return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
def _integer(v): return isinstance(v, int) and not isinstance(v, bool)
def _text(v): return isinstance(v, str)


FIELDS = {
    't': _number, 'frame': _integer, 'map': _text,
    'pos': lambda v: isinstance(v, list) and len(v) == 3 and all(map(_number, v)),
    'facing': _number, 'camera': _number,
    'event': lambda v: isinstance(v, bool), 'loading': lambda v: isinstance(v, bool),
    'age': lambda v: v in ('child', 'adult'),
    'life': _integer, 'max_life': _integer, 'rupees': _integer, 'prompt': _text, 'music': _text,
}


def _reject(token): raise ValueError(f'{token} is not JSON')


def _float(text):
    v = float(text)
    if not math.isfinite(v): raise ValueError(f'{text} is out of range')
    return v


def flag_value(v):
    """A watched or changed value: {'kind', 'value'}. The stream does not tell Bool, Int and UInt apart."""
    if v is None: return {'kind': 'missing', 'value': None}
    if isinstance(v, str): return {'kind': 'enum', 'value': '0x' + v[1:].upper()} if ENUM.match(v) else {'kind': 'text', 'value': v}
    if _integer(v): return {'kind': 'integer', 'value': v}
    if _number(v): return {'kind': 'float', 'value': v}
    return {'kind': 'invalid', 'value': None}


class Telemetry:
    """Feed bytes in pieces of any size; get finished observations back.

    `session` goes up when the stream restarts: on reconnect(), or when the game's frame counter runs
    backwards. Nothing is compared across sessions."""

    def __init__(self):
        self.session, self.problems, self.counts = 0, [], {}
        self._line_no = 0
        self._fresh()

    def _fresh(self):
        self._buf, self._skip = b'', False
        self._envelope = self._last = self._every = self._sub = None

    def reconnect(self):
        """The connection was opened again: drop the half line and the old frame numbers."""
        if self._buf or self._skip: self._problem('partial-line-dropped')
        self._fresh()
        self.session += 1

    def _count(self, k): self.counts[k] = self.counts.get(k, 0) + 1

    def _problem(self, kind, detail=None):
        self._count(kind)
        if len(self.problems) < 100: self.problems.append({'line': self._line_no, 'problem': kind, 'detail': detail})

    def feed(self, data):
        out = []
        *lines, rest = (self._buf + data).split(b'\n')
        for line in lines:
            if self._skip: self._skip = False; continue   # the tail of a line already reported as too long
            self._line_no += 1
            if len(line) > MAX_LINE: self._problem('line-too-long'); continue
            if line.strip():
                o = self._line(line)
                if o: out.append(o)
        self._buf = b'' if self._skip else rest
        if len(self._buf) > MAX_LINE:
            self._line_no += 1
            self._problem('line-too-long')
            self._buf, self._skip = b'', True
        return out

    def close(self):
        """The stream ended. A last line without a newline may be cut short, so it is reported, not read."""
        if self._buf.strip():
            self._line_no += 1
            self._problem('partial-line-dropped')
        self._buf = b''
        return {'session': self.session, 'lines': self._line_no, 'counts': dict(sorted(self.counts.items()))}

    def _line(self, raw):
        try: d = json.loads(raw.decode('utf8'), parse_constant=_reject, parse_float=_float)
        except (ValueError, RecursionError) as e: return self._problem('not-json', str(e)[:80])
        if not isinstance(d, dict): return self._problem('not-an-object')
        event, reply = d.get('event'), 'ok' in d
        if not reply and not isinstance(event, str): return self._problem('unknown-shape')
        envelope = d.get('frame') if _integer(d.get('frame')) else None
        if envelope is not None:
            if self._envelope is not None and envelope < self._envelope:
                self.session += 1
                self._last = self._every = self._sub = None
                self._count('frame-counter-restarted')
            self._envelope = envelope
        if reply:
            self._count('replies')
            if d['ok'] is True and isinstance(d.get('events'), list):
                sampled = any(e in SAMPLE_EVENTS for e in d['events'])
                self._every = d.get('every') if sampled and _integer(d.get('every')) and d['every'] > 0 else None
                self._last, self._sub = None, d.get('id')
            if d['ok'] is not True or 'game' not in d: return None
            if d['game'] is None: self._count('status-without-sample'); return None
            return self._sample(d['game'], 'status', envelope, d.get('id'))
        self._count(f'event:{event}' if event in SAMPLE_EVENTS + OTHER_EVENTS else 'event:other')
        return self._sample(d.get('game'), 'event', envelope, d.get('sub')) if event in SAMPLE_EVENTS else None

    def _sample(self, g, via, envelope, sub):
        if not isinstance(g, dict): return self._problem('sample-not-an-object')
        o, missing = {'session': self.session, 'via': via, 'sub': sub, 'envelopeFrame': envelope}, {}
        for name, ok in FIELDS.items():
            v = g.get(name)
            if name not in g: missing[name] = 'not-sent'
            elif v is None: missing[name] = 'unreadable'
            elif not ok(v): missing[name] = 'wrong-type'
            o[name] = None if name in missing else v
        for name in NOT_IN_FORMAT: o[name], missing[name] = None, 'not-in-format'
        o['missing'] = missing
        frame = o['frame']
        o['age_frames'] = envelope - frame if None not in (envelope, frame) else None
        # Only event samples are spaced by `every`; a status reply may repeat the last sample.
        o['repeated'], o['gap'] = False, None
        if via == 'event' and frame is not None:
            if sub != self._sub: self._last, self._every, self._sub = None, None, sub
            if self._last is not None:
                step = frame - self._last
                o['repeated'] = step == 0
                if step > 0:
                    late = None if self._every is None else max(0, step - self._every)
                    o['gap'] = {'frames': step, 'every': self._every, 'late': late}
            self._last = frame
        elif via == 'status' and o['age_frames']: o['repeated'] = None    # old; whether seen before is the caller's to know
        o['flags'] = self._flags(g, 'flags')
        o['changed'] = self._flags(g, 'changed')
        o['changesDropped'] = g['more'] if _integer(g.get('more')) else (0 if o['changed'] is not None else None)
        self._count('samples')
        return o

    def _flags(self, g, key):
        if key not in g: return None
        if not isinstance(g[key], dict): return self._problem(f'{key}-not-an-object')
        name = lambda k: '0x' + k[2:].upper() if FLAG_KEY.match(k) else k
        return {name(k): flag_value(v) for k, v in g[key].items()}


def read(stream, size=65536):
    """Yield the observations of one binary stream, then its closing summary as {'summary': ...}."""
    t = Telemetry()
    take = getattr(stream, 'read1', stream.read)
    while data := take(size): yield from t.feed(data)
    yield {'summary': {**t.close(), 'problems': t.problems}}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('file', help='a saved stream, or - for standard input')
    a = ap.parse_args(argv)
    stream = sys.stdin.buffer if a.file == '-' else open(a.file, 'rb')
    with stream:
        for o in read(stream):
            print(json.dumps(o, ensure_ascii=True), file=sys.stderr if 'summary' in o else sys.stdout, flush=True)


if __name__ == '__main__':
    main()
