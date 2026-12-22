"""Field reconciliation on small made-up key lists; no game data needed."""
import json, struct, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_field_reconciliation as fr
from build_field_reconciliation import h32, hx
from romfs import FormatError, UInt, byml


def row(name, value=False, reset=8, save=0, **more): return {'Hash': h32(name), 'DefaultValue': value, 'ResetTypeValue': reset, 'SaveFileIndex': save, **more}
def member(struct_name, short): return {'Hash': h32(short), 'Value': h32(f'{struct_name}.{short}')}


def game():
    """Bools in the game's order (upper-cased), one struct, one enum, one step formula."""
    return fr.Keys({
        'Bool': [row(n) for n in ('Apple', 'Bag.One', 'Bag.Two', 'Cat_A', 'CatB', 'Dog', 'Egg')],
        'Int64': [row('Secret.Total', 0)],
        'Struct': [{**row('Bag'), 'DefaultValue': [member('Bag', 'One'), member('Bag', 'Two')]}, {**row('Secret'), 'DefaultValue': [member('Secret', 'Total')]}],
        'Enum': [row('Step_Quest', h32('Ready'), Values=[h32('Ready'), h32('Complete')], RawValues=['Ready', 'Complete'])],
        'BoolExp': [{'Hash': h32('Quest_IsCompleted_Exp'), 'ResetTypeValue': 0, 'SaveFileIndex': -1, 'Values': [[1, h32('Step_Quest')], [2, h32('Complete')]]}],
        'Bool64bitKey': [{'Hash': UInt(2 ** 63 + 1), 'ResetTypeValue': 24, 'SaveFileIndex': 0}],
    })


def names(*skip): return {h32(n): n for n in ('Apple', 'Bag', 'Bag.One', 'Bag.Two', 'Cat_A', 'CatB', 'Dog', 'Egg', 'Step_Quest') if n not in skip}


def ainb(resets):
    """A logic file with one reset node per number, laid out as the reader expects."""
    pool = b'\0SeqExecuteResetGameData\0ResetType\0'
    nodes_at, body_at = 0x74, 0x74 + 60 * len(resets)
    table = body_at + 64 * len(resets); entries = table + 24; strings = entries + 16 * len(resets)
    head = bytearray(0x74); head[:4] = b'AIB '
    for at, v in ((0x10, len(resets)), (0x24, strings), (0x34, table)): struct.pack_into('<I', head, at, v)
    nodes = b''.join(struct.pack('<HHI I 2I I', 0, i, 0, 1, 0, 0, body_at + 64 * i).ljust(60, b'\0') for i in range(len(resets)))
    bodies = b''.join((b'\0' * 48 + struct.pack('<2I', i, 1)).ljust(64, b'\0') for i in range(len(resets)))
    return bytes(head) + nodes + bodies + struct.pack('<6I', *[entries] * 6) + b''.join(struct.pack('<IIIi', 25, 0xffff, 0x800000, v) for v in resets) + pool


class Checks(unittest.TestCase):
    def test_order_uses_upper_case(self):
        k = game()
        self.assertEqual(fr.out_of_order(k, names()), [h32('Cat_A')])  # '_' sorts after letters, so CatB must come first
        k.lists['Bool'][3:5] = k.lists['Bool'][4:2:-1]
        self.assertEqual(fr.out_of_order(k, names()), [])

    def test_a_label_must_fit_its_neighbours(self):
        k = game(); real = fr.h32; j = fr.Judge(k, names('Dog', 'Cat_A'))
        try:
            fr.h32 = lambda n: real('Dog') if n == 'zzQ' else real(n)  # a colliding string
            self.assertEqual(j.judge(real('Dog'), 'zzQ')[0], 'collision')
        finally: fr.h32 = real
        self.assertEqual(j.order(real('Dog'), 'Dog'), 'fits')

    def test_wide_gap_is_not_support(self):
        k = game(); j = fr.Judge(k, {h32('Apple'): 'Apple', h32('Egg'): 'Egg'})
        self.assertGreater(j.gap_share(h32('Dog')), fr.TIGHT_GAP)
        self.assertEqual(j.judge(h32('Dog'), 'Dog')[0], 'undecided')

    def test_member_needs_struct_and_short_name(self):
        k = game(); j = fr.Judge(k, names('Bag.Two'))
        self.assertEqual(j.judge(h32('Bag.Two'), 'Bag.Two')[0], 'holds')
        self.assertEqual(j.member(h32('Bag.Two'), 'Bag.Three'), 'does not match')
        self.assertEqual(j.member(h32('Secret.Total'), 'S.pvr'), 'does not match')
        self.assertEqual(j.member(h32('Dog'), 'Dog'), 'not a member')

    def test_formula(self):
        k = game(); j = fr.Judge(k, names()); e = h32('Quest_IsCompleted_Exp')
        self.assertEqual(j.judge(e, 'Quest_IsCompleted_Exp')[0], 'holds')
        self.assertEqual(j.formula(e, 'Quest_IsAfter_Ready_Exp'), 'does not match')
        self.assertEqual(j.formula(e, 'Something'), 'does not apply')

    def test_wrong_hash_never_holds(self):
        self.assertEqual(fr.Judge(game(), names('Dog')).judge(h32('Dog'), 'Dot')[0], 'collision')


class Tables(unittest.TestCase):
    def test_source_differences_are_counted_apart(self):
        k = game(); f = lambda **v: {'type': None, 'name': None, 'default': None, 'reset': None, 'save': None, **v}
        c = fr.compare_source(k, names('Dog'), {h32('Apple'): f(type='Bool', default=False, reset=8, save=0), h32('Dog'): f(type='Int', name='Dog', default=True, reset=1), h32('Step_Quest'): f(default='Ready'), 5: f()})
        self.assertEqual((c['keysNotInGameList'], c['type'], c['reset'], c['save']), (1, {'compared': 2, 'different': 1}, {'compared': 2, 'different': 1}, {'compared': 1, 'different': 0}))
        self.assertEqual(c['default'], {'compared': 3, 'different': 1})  # an enum default is compared by its text
        self.assertEqual(c['names']['newLabels'], 1)

    def test_written_names(self):
        rows = [{'params': {'GameDataName': 'Dog', 'Text': 'nothing', 'Other': {'argument': 'Egg'}}}, {'params': {'Short': 'Total'}}]
        got = fr.written_names(game(), names('Dog', 'Egg'), {'event charts': fr.strings_by_parameter(rows, ('params',))})
        self.assertEqual(got['event charts']['forUnnamedKeys'], ['Dog'])  # 'Egg' is only the name of an argument
        self.assertEqual([p['parameter'] for p in got['event charts']['keyParameters']], ['GameDataName'])
        self.assertEqual(got['shortNamesOfUnnamedMembers'], [{'struct': hx(h32('Secret')), 'member': 'Total', 'hash': hx(h32('Secret.Total')), 'type': 'Int64'}])

    def test_reset_calls_and_bits(self):
        self.assertEqual(fr.reset_calls(ainb([0, 8, -1])), [0, 8, -1]); self.assertEqual(fr.reset_calls(ainb([])), [])
        with self.assertRaises(FormatError): fr.reset_calls(b'nope')
        got = fr.reset_facts(game(), {'Day': [3]})
        self.assertEqual(got['bits'][3], {'bit': 3, 'keys32': 11, 'keys64': 1, 'resetBy': ['Day']})
        self.assertEqual(got['bits'][4], {'bit': 4, 'keys32': 0, 'keys64': 1, 'resetBy': []})

    def test_big_endian_byml(self):
        strings = b'\xc2\0\0\x01' + struct.pack('>2I', 12, 14) + b'A\0' + b'\0\0'
        b = b'BY\0\x07' + struct.pack('>3I', 16, 0, 32) + strings + b'\xc1\0\0\x01' + b'\0\0\0\xd3' + struct.pack('>I', 0x0B7F5726)
        self.assertEqual(byml(b), {'A': 0x0B7F5726})


class Whole(unittest.TestCase):
    def test_corrections_and_gaps(self):
        with tempfile.TemporaryDirectory() as t:
            repo = Path(t); (repo / 'data/keys').mkdir(parents=True)
            (repo / 'data/keys/a.json').write_text(json.dumps([{'hash': hx(h32('Apple')), 'default': False, 'resetType': 8, 'label': 'x'}]), encoding='utf-8')
            (repo / 'data/keys64.json').write_text(json.dumps([{'key': '0x8000000000000001'}]), encoding='utf-8')
            wrong = {**names('Cat_A', 'Dog'), h32('Bag.Two'): 'zz'}
            args = (game(), {'pass.json': wrong}, {'sloperina': {h32('Bag.Two'): {'type': 'Bool', 'name': 'Bag.Two', 'default': False, 'reset': 8, 'save': 0}}}, {'event charts': {}, 'scenes': {}}, {}, {}, repo)
            d = fr.reconcile(*args)
            self.assertEqual(d['proposedChanges']['correctNames'], [{'hash': hx(h32('Bag.Two')), 'file': 'pass.json', 'from': 'zz', 'to': 'Bag.Two'}])
            self.assertEqual({(f['field'], *f['values'].values()) for f in d['proposedChanges']['fillFields']}, {('type', 'Bool'), ('saveFile', 0), ('name', 'Apple')})
            self.assertEqual(d['remaining']['unnamed'], len(args[0].type) - d['remaining']['namedAfter'])
            self.assertEqual(json.dumps(d), json.dumps(fr.reconcile(*args)))


if __name__ == '__main__':
    unittest.main()
