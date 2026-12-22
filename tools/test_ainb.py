"""Tests for ainb.py on a small made-up file. No game data."""
import struct, unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ainb
from romfs import FormatError

GUID = bytes(range(16))


def build(bool_target=2, source=(1, 0), query=0, case=7, expression=False, node_name='', module='Other.module', tail=b''):
    """Nodes: 0 select-bool (input from node 1) -> 2 / nothing; 1 a query with a string parameter;
    2 select-int on a blackboard value -> 3 (case) / 0 (default); 3 a module call with a float range value."""
    pool, at = bytearray(b'\0'), {'': 0}
    def s(t):
        if t not in at:
            at[t] = len(pool)
            pool.extend(t.encode() + b'\0')
        return at[t]
    p = lambda fmt, *v: struct.pack('<' + fmt, *v)
    kinds = [7, 0, 1, 0]
    names = [node_name, 'QueryFlag', '', module]
    bits = [0, 1, 0, 2]
    cmds = p('I16sHH', s('Root'), GUID, 0, 0)
    nodes_at = 0x74 + len(cmds)
    bb_at = nodes_at + 0x3c * 4
    # Blackboard: one int, named by a file.
    slots = [(0, 0, 0, 0), (1, 0, 0, 0)] + [(0, 1, 4, 0)] * 5
    bb = b''.join(p('4H', *x) for x in slots) + p('II', s('Mode') | 1 << 31, s('note')) + p('i', 5) + p('4I', s('Work/x.gyml'), 1, 2, 3)
    # Bodies: parameters (first, count) x6, inputs/outputs x6, link groups x10, link offsets, links.
    used = {k: [0] * 6 for k in 'pio'}
    def body(where, n, props=(), ins=(), outs=(), links=()):
        def take(k, given):
            row = []
            for t in range(6):
                c = dict(given).get(t, 0)
                row.append((used[k][t], c))
                used[k][t] += c
            return row
        b = b''.join(p('II', *x) for x in take('p', props))
        b += b''.join(p('4I', *i, *o) for i, o in zip(take('i', ins), take('o', outs)))
        total = 0
        for g in range(10):
            c = sum(l[0] == g for l in links)
            b += p('BB', c, total)
            total += c
        o = where + 0xa4 + 4 * total
        for l in links:
            b += p('I', o)
            o += 4 * len(l[1:])
        return b + b''.join(p(f'{len(l) - 1}I', *l[1:]) for l in links)
    where, bodies, offsets = bb_at + len(bb), b'', []
    for args in (
        dict(ins=[(1, 1)], links=[(0, 1, s('Input'), 0, 0), (2, bool_target, s('True')), (2, ainb.NONE, s('False'))]),
        dict(props=[(3, 1)], outs=[(1, 1)]),
        dict(ins=[(0, 1)], links=[(2, 3, s(''), 0, case), (2, 0, s(''), 0, 99)]),
        dict(props=[(2, 1)], links=[]),
    ):
        offsets.append(where + len(bodies))
        bodies += body(where + len(bodies), 0, **args)
    params_at = where + len(bodies)
    rows = {2: p('IIf', s('Range'), 0, 1.5), 3: p('III', s('Flag'), 0, s('SomeFlag'))}
    o, table, data = params_at + 24, b'', b''
    for t in range(6):
        table += p('I', o + len(data))
        data += rows.get(t, b'')
    params = table + data
    io_at = params_at + len(params)
    rows = {0: p('IhHIi', s('Input'), -1, 0, 0x80000000, 0), 2: p('IhHII', s('Input'), *source, 0xc2000000 if expression else 0, 0), 3: p('I', s('Bool') | 1 << 31)}
    o, table, data = io_at + 48, b'', b''
    for t in range(12):
        table += p('I', o + len(data))
        data += rows.get(t, b'')
    io = table + data
    jumps_at = io_at + len(io)
    q = p('HH', query, 0)
    exb = b''
    if expression:  # one step that copies the input to the output, then the end
        info = p('IiIIIIHHHH', 1, -1, 0, 0, 2, 0, 0, 0, 2, 2)
        code = p('I', 2) + p('4B2H', 2, 2, 5, 6, 0, 0) + p('4B2H', 1, 0, 0, 0, 0, 0)
        x = 44 + len(info)
        exb = p('4s10I', b'EXB ', 3, 0, 0, 0, 0, 44, x, x + len(code), x + len(code) + 4, x + len(code) + 4) + info + code + p('I', 0)
    exb_at = jumps_at + len(q)
    mod_at = exb_at + len(exb)
    mods = p('4I', 1, s('AI/Other.module.ainb'), s('AI'), 1)
    states_at = mod_at + len(mods)
    ids_at, repl_at, x6c_at, enum_at = states_at + 4, states_at + 12, states_at + 20, states_at + 24
    small = p('I', 0) + p('II', 11, 0) + p('BBHhh', 0, 0, 0, -1, -1) + p('II', 0, 0) + tail
    pool_at = enum_at + 4 + len(tail)
    nodes = b''
    for i in range(4):
        nodes += p('HHHBBIIII', kinds[i], i, 0, bits[i], 0, s(names[i]), 0, 0, offsets[i]) + p('4H', 0, 0, 0, 0)
        nodes += p('IHHI', 0, 0, 1 if i == 0 else 0, 0) + GUID
    head = b'AIB ' + p('II', 0x408, s('Made.module')) + p('5I', 1, 4, 1, 0, 0)
    head += p('16I', bb_at, pool_at, enum_at, params_at, jumps_at, io_at, jumps_at, params_at, params_at, exb_at if exb else 0, repl_at, jumps_at, jumps_at, 0, 0, mod_at)
    head += p('5I', s('Logic'), 1, states_at, x6c_at, ids_at)
    return head + cmds + nodes + bb + bodies + params + io + q + exb + mods + small + bytes(pool)


class Parse(unittest.TestCase):
    def test_structure(self):
        d = ainb.parse(build())
        self.assertEqual((d['name'], d['category']), ('Made.module', 'Logic'))
        self.assertEqual(d['commands'][0]['root'], 0)
        self.assertEqual([n['type'] for n in d['nodes']], ['select-bool', 'class', 'select-int', 'class'])
        self.assertEqual(d['nodes'][1]['params'], [{'name': 'Flag', 'type': 'string', 'value': 'SomeFlag'}])
        self.assertTrue(d['nodes'][1]['query'] and d['nodes'][3]['module'])
        self.assertEqual(d['modules'][0]['file'], 'AI/Other.module.ainb')
        self.assertNotIn('unused_strings', d['unknown'])

    def test_data_source_and_queries(self):
        n = ainb.parse(build())['nodes'][0]
        self.assertEqual(n['inputs'][0]['from'], [{'node': 1, 'output': 'Bool'}])
        self.assertEqual(n['queries'], [1])

    def test_links_with_cases(self):
        nodes = ainb.parse(build())['nodes']
        self.assertEqual([(l['kind'], l['node'], l['label']) for l in nodes[0]['links']], [('data', 1, 'Input'), ('child', 2, 'True'), ('child', None, 'False')])
        a, b = nodes[2]['links']
        self.assertEqual(a['case'], 7)
        self.assertTrue(b['default'])
        self.assertNotIn('case', b)  # the value stored with the default is not a case

    def test_blackboard(self):
        d = ainb.parse(build())
        self.assertEqual({k: d['blackboard'][0][k] for k in ('name', 'type', 'default', 'file')}, {'name': 'Mode', 'type': 'int', 'default': 5, 'file': 'Work/x.gyml'})
        self.assertEqual(d['nodes'][2]['inputs'][0]['blackboard'], 'Mode')

    def test_expression(self):
        d = ainb.parse(build(expression=True))
        self.assertEqual(d['nodes'][0]['inputs'][0]['from'], [{'node': 1, 'output': 'Bool', 'expression': 0}])
        self.assertEqual([s['op'] for s in d['expressions'][0]['steps']], ['store', 'end'])

    def test_cycles_are_kept(self):
        self.assertEqual(ainb.parse(build())['nodes'][2]['links'][1]['node'], 0)  # back to the start


class Damage(unittest.TestCase):
    def bad(self, data, what):
        with self.assertRaisesRegex(FormatError, what): ainb.parse(data)

    def test_header(self):
        self.bad(b'BAD ' + build()[4:], 'not an AINB')
        self.bad(build()[:4] + struct.pack('<I', 0x407) + build()[8:], 'version')

    def test_links_and_sources(self):
        self.bad(build(bool_target=9), 'missing node')
        self.bad(build(source=(9, 0)), 'missing node')
        self.bad(build(source=(1, 3)), 'missing output')
        self.bad(build(query=4), 'missing query')

    def test_said_twice_but_different(self):
        self.bad(build(source=(-1, 0)), 'data link matches')
        self.bad(build(module='Third.module'), 'not listed')

    def test_byte_nobody_reads(self):
        self.bad(build(tail=b'\0\0\0\1'), 'was not understood')

    def test_string_offset_inside_a_string(self):
        b = bytearray(build())
        struct.pack_into('<I', b, 8, struct.unpack_from('<I', b, 8)[0] + 1)
        self.bad(bytes(b), 'start of a string')

    def test_cut_short(self):
        b = build()
        for n in range(4, len(b), 7):
            with self.assertRaises(FormatError): ainb.parse(b[:n])

    def test_any_changed_byte_gives_a_result_or_a_format_error(self):
        b = build(expression=True)
        for i in range(len(b)):
            x = bytearray(b)
            x[i] ^= 0xff
            try: ainb.parse(bytes(x))
            except FormatError: pass


if __name__ == '__main__':
    unittest.main()
