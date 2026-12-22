"""Player motion reader and unit conversions on made-up numbers; no game data needed."""
import struct, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_player_motion as pm


def f32(x): return struct.unpack('<f', struct.pack('<f', x))[0]


class Units(unittest.TestCase):
    def test_speed_conversions(self):
        self.assertEqual(pm.mpf_to_mps(0.1, 60), 6.0)
        self.assertEqual(pm.mpf_to_mps(0.1, 30), 3.0)       # the same step per frame is half the speed at 30
        self.assertAlmostEqual(pm.mps_to_mpf(6.0, 60), 0.1)
        self.assertAlmostEqual(pm.mpf_to_mps(pm.mps_to_mpf(5.0, 60), 60), 5.0)

    def test_frames(self):
        self.assertEqual((pm.frames_to_seconds(90, 60), pm.frames_to_seconds(90, 30)), (1.5, 3.0))

    def test_no_frame_rate_is_an_error(self):
        for f in (pm.mps_to_mpf, pm.frames_to_seconds):
            for fps in (0, -60):
                with self.assertRaises(ValueError): f(1, fps)

    def test_a_unit_comes_only_from_the_name(self):
        for name, want in {'SwimDashSpeedMps': 'm/s', 'SwimSpeedMpsFollowStream': 'm/s', 'XAccelerationMps2': 'm/s^2', 'SpeedMpf': 'm/frame', 'TurnSpeedDps': 'deg/s',
                           'A.B.LimitAngleDeg': 'deg', 'DelayClamberFrame': 'frames', 'RollingMaxSpeed': None, 'SwimDashTime': None, 'JumpHeight': None}.items():
            self.assertEqual(pm.unit(name), want, name)


class Values(unittest.TestCase):
    def test_float_noise_is_removed_without_changing_the_number(self):
        for v in (0.8, -0.95, 6.75, 1.763481, 0.0): self.assertEqual(pm.clean(f32(v)), v)
        self.assertEqual(pm.clean([f32(0.7), 1]), [0.7, 1])
        self.assertEqual((pm.clean(7), pm.clean(True)), (7, True))

    def test_missing_for_one_age_stays_null_with_a_reason(self):
        full = {f: 1.0 for rows in pm.MODES.values() for _, f in rows}
        ages = lambda player: {s: ('file', dict(player)) for s in pm.FILES}
        adult = {k: v for k, v in full.items() if k != 'SwimMaxSpeedMps'}
        rows = {r['field']: r for r in pm.modes(ages(adult), ages({**full, 'JumpHeight': 0.0}), {})}
        self.assertEqual((rows['SwimMaxSpeedMps']['adult'], rows['SwimMaxSpeedMps']['child']), (None, 1.0))
        self.assertIn('adult', rows['SwimMaxSpeedMps']['reason'])
        self.assertEqual(rows['JumpHeight']['child'], 0.0)       # zero is a value
        self.assertNotIn('reason', rows['JumpHeight'])

    def test_field_gone_from_both_files_stops_the_build(self):
        with self.assertRaises(SystemExit): pm.modes({s: ('f', {}) for s in pm.FILES}, {s: ('f', {}) for s in pm.FILES}, {})

    def test_measurement_never_fills_a_missing_field(self):
        row = lambda f, a, c: {'field': f, 'adult': a, 'child': c}
        got = {r['movement']: r for r in pm.measured([row('RollingMaxSpeed', 6.75, 5.625), row('FrontStepSpeed', 6.5, 6.4), row('SwimMaxSpeedMps', None, 3.3), row('SwimDashSpeedMps', 5.0, 5.0)])}
        self.assertEqual((got['swimming']['adultMinusField'], got['swimming']['childMinusField']), (None, -0.1))
        self.assertEqual((got['running']['field'], got['running']['adultMinusField']), (None, None))

    def test_horse_set_must_fit_every_gait(self):
        ranges = [('a', 1, 2), ('b', 4, 5)]
        self.assertEqual(pm.fitting([[1.5, 4.5], [1.5, 6.0], [1.5], [2, 4]], ranges), [0, 3])


class Options(unittest.TestCase):
    def test_unnamed_hashes_are_kept(self):
        got = pm.options({'OptionSetArray': [{'ButtonType': 1, 'OptionType': 9}, {'ButtonType': 2, 'OptionType': 7, 'ChoiceType': [5, 6]}, {'ChoiceType': []}]}, {1: 'Separator', 5: 'Slow'})
        self.assertEqual(got[0], {'row': 1, 'option': {'name': None, 'hash': '0x00000007'}, 'control': {'name': None, 'hash': '0x00000002'},
                                  'choices': [{'name': 'Slow', 'hash': '0x00000005'}, {'name': None, 'hash': '0x00000006'}], 'shownWhen': None})
        self.assertEqual((got[1]['row'], got[1]['option']), (2, None))


if __name__ == '__main__':
    unittest.main()
