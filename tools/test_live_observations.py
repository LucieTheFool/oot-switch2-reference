"""Checks in the live-observations builder, on made-up sources."""
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_live_observations as lo
from save_diff import murmur3_32
from telemetry import FIELDS as PARSER_FIELDS, NOT_IN_FORMAT


def constants(**over):
    return {c: murmur3_32(k) if k else 7 for c, k, *_ in lo.FIELDS.values() if c} | over


class Live(unittest.TestCase):
    def test_defines(self):
        self.assertEqual(lo.defines('#define A 0x10ULL  /* x */\n#define B 0x1fu\n#define C 12\n  #define D 0x1\n'), {'A': 16, 'B': 31})

    def test_guest_address(self):
        self.assertEqual(lo.main_offset(0x80020010), 0x10)
        with self.assertRaises(ValueError): lo.main_offset(0x1000)

    def test_emitted_keys_in_both_spellings(self):
        c = r'''put(l, "{\"t\":%.3f,\"frame\":%lld"); text(l, mgr, "map", STATE_MAP); put(l, ",\"pos\":null"); number(l, mgr, "life", KIND_INT, STATE_LIFE); put(l, ",\"pos\":[");'''
        self.assertEqual(lo.emitted_keys(c), ['t', 'frame', 'map', 'pos', 'life'])

    def test_wrong_hash_stops_the_build(self):
        self.assertEqual(len(lo.fields(constants())), len(lo.FIELDS))
        with self.assertRaises(SystemExit): lo.fields(constants(STATE_LIFE=1))

    def test_slot_that_disagrees_stops_the_build(self):
        const = {'STATE_GAMEDATA_SLOT': 0x80020100, 'STATE_EVENTMGR_SLOT': 0x80020200, 'STATE_CAMERAS_SLOT': 0x80020300}
        ours = lambda a: {'globals': [{'name': 'GameDataMgrPtr', 'gotSlot': a}, {'name': 'EventMgrPtr', 'gotSlot': '0x200'}]}
        self.assertEqual([s['agrees'] for s in lo.slots(const, ours('0x100'))], [True, True, None])
        with self.assertRaises(SystemExit): lo.slots(const, ours('0x104'))

    def test_claim_needs_its_text(self):
        read = lambda project, path: 'the value is at +0x31C'
        self.assertEqual(lo.check_claims([('a/b', 'x.md', 'claim', ['+0x31C'])], read), [{'project': 'a/b', 'path': 'x.md', 'claim': 'claim'}])
        with self.assertRaises(SystemExit): lo.check_claims([('a/b', 'x.md', 'claim', ['+0x320'])], read)

    def test_releases_are_compared_by_hash(self):
        blob = lambda t, p: None if t.startswith('v4') and p == lo.TAP else ('new' if t == 'v3.0.0' else 'same')
        got = {t['tag']: t for t in lo.compare_tags(blob, lambda t: 'c')}
        self.assertEqual([got[t]['sameSampler'] for t in ('v3.0.0', 'v3.1.1', 'v4.0.0')], [False, True, False])

    def test_table_and_parser_name_the_same_fields(self):
        self.assertEqual(list(lo.FIELDS), list(PARSER_FIELDS))
        self.assertEqual({t['id'] for t in lo.TOPICS if t['id'] in NOT_IN_FORMAT and t['inStream'] is None}, set(NOT_IN_FORMAT) - {'enemies'})


if __name__ == '__main__':
    unittest.main()
