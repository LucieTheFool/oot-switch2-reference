"""Telemetry parser on made-up streams; no game, port or capture needed."""
import io, json, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import telemetry as tm

GAME = {'t': 1.5, 'frame': 100, 'map': 'Field', 'pos': [1.0, -2.0, 3.5], 'facing': -90.0, 'camera': 12.3, 'event': False, 'loading': False,
        'age': 'child', 'life': 12, 'max_life': 12, 'rupees': 0, 'prompt': '', 'music': 'Song'}


def line(d): return json.dumps(d, ensure_ascii=False).encode('utf8') + b'\n'
def sample(frame, kind='oot', sub=1, lag=0, **over): return line({'event': kind, 'sub': sub, 'frame': frame + lag, 'game': {**GAME, 'frame': frame, **over}})
def subscribed(every, frame=0, sub=1): return line({'id': sub, 'ok': True, 'frame': frame, 'events': ['oot'], 'every': every})


class Lines(unittest.TestCase):
    def test_any_split_gives_the_same_result(self):
        data = subscribed(6) + sample(100, map='Forêt') + sample(106)
        whole = tm.Telemetry().feed(data)
        t, bytewise = tm.Telemetry(), []
        for i in range(len(data)): bytewise += t.feed(data[i:i + 1])
        self.assertEqual(whole, bytewise)
        self.assertEqual([o['map'] for o in whole], ['Forêt', 'Field'])

    def test_cut_last_line_is_reported_not_read(self):
        t = tm.Telemetry()
        self.assertEqual(t.feed(sample(100)[:-1]), [])
        self.assertEqual(t.close()['counts'], {'partial-line-dropped': 1})

    def test_bad_lines_do_not_stop_the_stream(self):
        t = tm.Telemetry()
        got = t.feed(b'{"event":\n[1]\n{"x":1}\n\n\xff\n{"event":"oot","game":{"t":NaN}}\n{"event":"oot","game":{"t":1e999}}\n{"event":"oot","game":3}\n' + sample(100))
        self.assertEqual(len(got), 1)
        self.assertEqual({k: v for k, v in t.counts.items() if '-' in k}, {'not-json': 4, 'not-an-object': 1, 'unknown-shape': 1, 'sample-not-an-object': 1})

    def test_too_long_line_is_skipped_whole(self):
        for size in (10, tm.MAX_LINE * 2):
            t, got, data = tm.Telemetry(), [], b'x' * (tm.MAX_LINE + 5) + b'\n' + sample(100)
            for i in range(0, len(data), size * 1000): got += t.feed(data[i:i + size * 1000])
            self.assertEqual((len(got), t.counts['line-too-long']), (1, 1))

    def test_read_ends_with_the_summary(self):
        *obs, last = tm.read(io.BytesIO(sample(100) + sample(101)))
        self.assertEqual((len(obs), last['summary']['counts']['samples']), (2, 2))


class Frames(unittest.TestCase):
    def test_gap_is_measured_against_every(self):
        got = tm.Telemetry().feed(subscribed(6) + sample(100) + sample(106) + sample(130))
        self.assertEqual([o['gap'] for o in got], [None, {'frames': 6, 'every': 6, 'late': 0}, {'frames': 24, 'every': 6, 'late': 18}])

    def test_unknown_every_leaves_late_unknown(self):
        self.assertEqual(tm.Telemetry().feed(sample(100) + sample(130))[1]['gap'], {'frames': 30, 'every': None, 'late': None})

    def test_age_of_a_sample(self):
        self.assertEqual(tm.Telemetry().feed(sample(100, lag=3))[0]['age_frames'], 3)

    def test_counter_going_back_starts_a_session(self):
        got = tm.Telemetry().feed(sample(5000) + sample(20))
        self.assertEqual([(o['session'], o['gap']) for o in got], [(0, None), (1, None)])

    def test_reconnect_drops_the_half_line(self):
        t = tm.Telemetry()
        t.feed(sample(100) + sample(106)[:20])
        t.reconnect()
        got = t.feed(sample(5000))
        self.assertEqual((got[0]['session'], got[0]['gap'], t.counts['partial-line-dropped']), (1, None, 1))

    def test_new_subscription_is_not_a_gap(self):
        self.assertIsNone(tm.Telemetry().feed(sample(100) + sample(400, sub=2))[1]['gap'])


class Values(unittest.TestCase):
    def test_null_absent_and_wrong_are_told_apart(self):
        g = {k: v for k, v in GAME.items() if k != 'music'} | {'pos': None, 'life': True, 'age': 'old'}
        o = tm.Telemetry().feed(line({'event': 'oot', 'sub': 1, 'frame': 100, 'game': g}))[0]
        self.assertEqual({k: o['missing'].get(k) for k in ('pos', 'music', 'life', 'age', 'rupees')},
                         {'pos': 'unreadable', 'music': 'not-sent', 'life': 'wrong-type', 'age': 'wrong-type', 'rupees': None})
        self.assertEqual((o['pos'], o['rupees'], o['prompt']), (None, 0, ''))     # zero and empty are values

    def test_an_event_is_never_called_dialogue(self):
        o = tm.Telemetry().feed(sample(100, event=True, room=4, dialogue=True))[0]
        self.assertTrue(o['event'])
        for k in ('dialogue', 'room', 'floor', 'enemies'): self.assertEqual((o[k], o['missing'][k]), (None, 'not-in-format'))

    def test_flags(self):
        o = tm.Telemetry().feed(sample(100, flags={'A.B': 1, '0x0000abcd': '#000000ef', 'C': 1.25, 'D': None, 'E': 'word', 'F': []},
                                       changed={'0x00000010': -1}, more=2))[0]
        self.assertEqual(o['flags'], {'A.B': {'kind': 'integer', 'value': 1}, '0x0000ABCD': {'kind': 'enum', 'value': '0x000000EF'}, 'C': {'kind': 'float', 'value': 1.25},
                                      'D': {'kind': 'missing', 'value': None}, 'E': {'kind': 'text', 'value': 'word'}, 'F': {'kind': 'invalid', 'value': None}})
        self.assertEqual((o['changed'], o['changesDropped']), ({'0x00000010': {'kind': 'integer', 'value': -1}}, 2))

    def test_changes_not_asked_for_are_not_an_empty_list(self):
        o = tm.Telemetry().feed(sample(100))[0]
        self.assertEqual((o['flags'], o['changed'], o['changesDropped']), (None, None, None))

    def test_v4_event_name(self):
        a, b = tm.Telemetry().feed(sample(100))[0], tm.Telemetry().feed(sample(100, kind='game'))[0]
        self.assertEqual(a, b)

    def test_status_reply(self):
        t = tm.Telemetry()
        got = t.feed(line({'id': 9, 'ok': True, 'frame': 160, 'game': GAME}) + line({'id': 9, 'ok': True, 'frame': 161, 'game': None})
                     + line({'id': 9, 'ok': True, 'frame': 162, 'game': {'event': True, 'loading': False, 'age': 'adult'}}))
        self.assertEqual([(o['via'], o['age_frames'], o['age']) for o in got], [('status', 60, 'child'), ('status', None, 'adult')])
        self.assertEqual(got[1]['missing']['pos'], 'not-sent')
        self.assertEqual(t.counts['status-without-sample'], 1)

    def test_other_events_are_counted(self):
        t = tm.Telemetry()
        self.assertEqual(t.feed(line({'event': 'present', 'frame': 1}) + line({'event': 'new-kind', 'frame': 2}) + line({'id': 1, 'ok': False, 'frame': 3, 'error': 'busy'})), [])
        self.assertEqual(t.counts, {'event:present': 1, 'event:other': 1, 'replies': 1})


if __name__ == '__main__':
    unittest.main()
