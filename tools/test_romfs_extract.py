"""romfs, event-flow and extraction tools on tiny files built here; no game data needed."""
import json, math, struct, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evfl, romfs, romfs_extract as rx
from romfs import FormatError, Params, UInt, byml, sarc


def make_sarc(files):
    names, nodes, data = b'', b'', b''
    for path, b in files.items():
        nodes += struct.pack('<IIII', 0, 0x01000000 | len(names) // 4, len(data), len(data) + len(b))
        names += path.encode() + b'\0'; names += b'\0' * (-len(names) % 4)
        data += b
    sfnt = b'SFNT' + struct.pack('<HH', 8, 0) + names
    sfat = b'SFAT' + struct.pack('<HHI', 12, len(files), 0x65) + nodes
    start = 0x14 + len(sfat) + len(sfnt)
    return b'SARC' + struct.pack('<HHIIHH', 0x14, 0xfeff, start + len(data), start, 0x100, 0) + sfat + sfnt + data


def make_byml(root):
    keys, strings, late = set(), set(), []
    def scan(v):
        if isinstance(v, dict):
            for k, x in v.items():
                if isinstance(k, str): keys.add(k)
                scan(x)
        elif isinstance(v, list): [scan(x) for x in v]
        elif isinstance(v, str): strings.add(v)
    scan(root); keys, strings = sorted(keys), sorted(strings)
    out = bytearray(16)
    def table(items):
        if not items: return 0
        at = len(out); body, offs = b'', []
        for s in items: offs.append(4 + 4 * (len(items) + 1) + len(body)); body += s.encode() + b'\0'
        offs.append(4 + 4 * (len(items) + 1) + len(body))
        out.extend(b'\xc2' + len(items).to_bytes(3, 'little') + struct.pack(f'<{len(offs)}I', *offs) + body); pad(); return at
    def pad(): out.extend(b'\0' * (-len(out) % 4))
    def put(v):
        """(type, 4-byte value)"""
        if v is None: return 0xff, 0
        if isinstance(v, bool): return 0xd0, int(v)
        if isinstance(v, str): return 0xa0, strings.index(v)
        if isinstance(v, UInt):
            if v < 2 ** 32: return 0xd3, int(v)
            at = len(out); out.extend(struct.pack('<Q', v)); return 0xd5, at
        if isinstance(v, int): return 0xd1, v & 0xffffffff
        if isinstance(v, float): return 0xd2, struct.unpack('<I', struct.pack('<f', v))[0]
        return node(v)
    def node(v):
        if isinstance(v, list):
            kids = [put(x) for x in v]; at = len(out)
            out.extend(b'\xc0' + len(v).to_bytes(3, 'little') + bytes(t for t, _ in kids)); pad()
            for _, x in kids: out.extend(struct.pack('<I', x))
            return 0xc0, at
        kids = {k: put(x) for k, x in v.items()}; at = len(out)
        if v and all(isinstance(k, UInt) for k in v):
            out.extend(b'\x20' + len(v).to_bytes(3, 'little'))
            for k, (_, x) in kids.items(): out.extend(struct.pack('<II', k, x))
            out.extend(bytes(t for t, _ in kids.values())); pad(); return 0x20, at
        out.extend(b'\xc1' + len(v).to_bytes(3, 'little'))
        for k, (t, x) in kids.items(): out.extend(keys.index(k).to_bytes(3, 'little') + bytes([t]) + struct.pack('<I', x))
        return 0xc1, at
    k, s = table(keys), table(strings); _, r = node(root)
    out[:16] = b'YB' + struct.pack('<HIII', 7, k, s, r)
    return bytes(out)


def make_flow(events, entries, actor=('Npc', ['Say'], ['Ask'])):
    """events: (type, a, b, c, extra) with extra = params {str: str}, cases or (flow, entry)."""
    out, fixes = bytearray(0x38), {}
    def text(s):
        while len(out) % 2: out.append(0)
        at = len(out); out.extend(struct.pack('<H', len(s)) + s.encode() + b'\0'); return at
    def align(): out.extend(b'\0' * (-len(out) % 8))
    def ptrs(v): align(); at = len(out); out.extend(struct.pack(f'<{len(v)}Q', *v)); return at
    def dic(names):
        t = [text(n) for n in names]; align(); at = len(out)
        out.extend(b'DIC ' + struct.pack('<I', len(names)) + bytes(16) + b''.join(struct.pack('<IHHQ', 0, 0, 0, x) for x in t)); return at
    def params(p):
        if not p: return 0
        items = []
        for v in p.values():
            kind = 0 if isinstance(v, tuple) else 5
            t = text(v[0] if kind == 0 else v); align(); items.append(len(out)); out.extend(struct.pack('<BBHIQQ', kind, 0, 1, 0, 0, t))
        d = dic(p); align(); at = len(out); out.extend(struct.pack('<BBHIQ', 1, 0, len(p), 0, d) + struct.pack(f'<{len(items)}Q', *items)); return at
    def cases(c): align(); at = len(out); out.extend(b''.join(struct.pack('<IHH', v, i, 0) for v, i in c)); return at
    name = text('Flow'); who = text(actor[0]); acts = ptrs([text(x) for x in actor[1]]); asks = ptrs([text(x) for x in actor[2]])
    align(); actors = len(out); out.extend(struct.pack('<7Q', who, 0, 0, acts, asks, 0, len(actor[1]) | len(actor[2]) << 16))
    recs = []
    for t, a, b, c, extra in events:
        n = text(f'E{len(recs)}'); body = bytearray(0x30); struct.pack_into('<QBBHHH', body, 0, n, t, 0, a, b, c)
        if t == evfl.ACTION: struct.pack_into('<Q', body, 0x10, params(extra))
        elif t == evfl.SWITCH: struct.pack_into('<HxxxxxxxxxxxxQ', body, 0xa, len(extra), cases(extra))
        elif t == evfl.FORK:
            align(); at = len(out); out.extend(struct.pack(f'<{len(extra)}H', *extra)); struct.pack_into('<H', body, 0xa, len(extra)); struct.pack_into('<Q', body, 0x10, at)
        elif t == evfl.SUBFLOW: struct.pack_into('<QQ', body, 0x18, text(extra[0]), text(extra[1]))
        elif t == evfl.CALL_SWITCH: struct.pack_into('<H', body, 0xa, len(extra[2])); struct.pack_into('<QQQ', body, 0x18, cases(extra[2]), text(extra[0]), text(extra[1]))
        elif t == evfl.RETURN: struct.pack_into('<I', body, 0xc, extra)
        recs.append(bytes(body))
    align(); ev = len(out); out.extend(b''.join(recs)); d = dic(entries); align(); en = len(out)
    out.extend(b''.join(struct.pack('<QQQHHHH', 0, 0, 0, 0, 0, i, 0) for i in entries.values()))
    align(); chart = len(out)
    out.extend(b'EVFL' + bytes(12) + struct.pack('<HHHHHHI', 1, len(actor[1]), len(actor[2]), len(events), len(entries), 0, 0) + struct.pack('<5Q', name, actors, ev, d, en))
    table = ptrs([chart]); out[:8] = b'BFEVFL\0\0'; struct.pack_into('<HH', out, 0x20, 1, 0); struct.pack_into('<Q', out, 0x28, table)
    return bytes(out)


def make_romfs(where, product='111', scenes=None):
    """A folder with uncompressed content; Romfs.read is patched by the tests to skip Zstandard."""
    root = Path(where)
    files = {f'RSDB/ActorInfo.Product.{product}.rstbl.byml.zs': b'x', 'Banc/GameBancParam/Field.game__banc__GameBancParam.bgyml': b'',
             'Pack/ResidentCommon.pack.zs': make_sarc({'Life/Base.bgyml': make_byml({'Hp': 4, 'Armor': 1})}),
             'Pack/FoliageDropParam.pack.zs': make_sarc({'Drop/DropTable/Grass.x.bgyml': make_byml({'SubTableList': []})}),
             'Pack/Actor/Bat.pack.zs': make_sarc({'Actor/Bat.engine__actor__ActorParam.bgyml': make_byml({'Components': {'LifeRef': '?Life/Bat.bgyml'}}),
                                                  'Life/Bat.bgyml': make_byml({'$parent': 'Work/Life/Base.gyml', 'Hp': 2})}),
             'Event/EventFlow/Talk.bfevfl.zs': make_flow([(evfl.ACTION, 1, 0, 0, {'EventName': 'Hello'}), (evfl.RETURN, 0, 0, 0, 7)], {'Start': 0})}
    for name, actors in (scenes or {}).items(): files[f'Banc/Field/{name}.bcett.byml.zs'] = make_byml(actors)
    for f, b in files.items(): (root / f).parent.mkdir(parents=True, exist_ok=True); (root / f).write_bytes(b)
    r = romfs.Romfs(root); r.read = r.raw
    return r


class Formats(unittest.TestCase):
    def test_sarc_round_trip_and_damage(self):
        files = {'A/one.txt': b'1', 'B/two.bin': b'\0' * 9}
        b = make_sarc(files)
        self.assertEqual(sarc(b), files)
        for bad in (b'', b'SARC', b'NOPE' + b[4:]):
            with self.assertRaises((FormatError, struct.error)): sarc(bad)
        with self.assertRaises(FormatError): sarc(b[:-4])

    def test_byml_keeps_types_and_64_bit_ids(self):
        v = {'id': UInt(2 ** 63 + 5), 'small': UInt(7), 'neg': -3, 'f': 0.5, 'b': True, 'n': None, 'l': [1, 'x', {'k': 2}], 'h': {UInt(4000000000): 9}}
        got = byml(make_byml(v))
        self.assertEqual(got, v)
        self.assertIsInstance(got['id'], UInt); self.assertNotIsInstance(got['neg'], UInt)

    def test_big_endian_byml(self):
        b = b'BY' + struct.pack('>HIII', 7, 16, 0, 32) + b'\xc2' + (1).to_bytes(3, 'big') + struct.pack('>II', 12, 14) + b'a\0\0\0'
        b += b'\xc1' + (1).to_bytes(3, 'big') + (0).to_bytes(3, 'big') + b'\xd1' + struct.pack('>i', -5)
        self.assertEqual(byml(b), {'a': -5})

    def test_big_endian_byml_as_used_by_the_save_data_list(self):
        node = b'\xc1\x00\x00\x02' + b'\x00\x00\x00\xd5' + struct.pack('>I', 60) + b'\x00\x00\x01\xd1' + struct.pack('>i', -24)
        keys = b'\xc2\x00\x00\x02' + struct.pack('>3I', 16, 21, 23) + b'Hash\0N\0\0'
        b = b'BY' + struct.pack('>HIII', 7, 16, 0, 40) + keys + node + struct.pack('>Q', 2 ** 63 + 5)
        self.assertEqual(byml(b), {'Hash': 2 ** 63 + 5, 'N': -24})

    def test_byml_damage_is_a_format_error(self):
        b = make_byml({'a': [1, 2, 3]})
        for bad in (b'BY' + b[2:], b[:-6], b[:20]):
            with self.assertRaises(FormatError): byml(bad)

    def test_flow_types_loops_and_reach(self):
        b = make_flow([(evfl.SWITCH, 0, 0, 0, [(0, 1), (1, 2)]), (evfl.ACTION, 0, 0, 0, {'A': 'v', 'B': ('Given',)}), (evfl.CALL_SWITCH, 0, 0, 0, ('Other', 'In', [(99, 3)])),
                       (evfl.RETURN, 0, 0, 0, 99), (evfl.ACTION, 0xffff, 0, 0, None)], {'Start': 0, 'Alone': 4})
        f = evfl.flows(b)[0]
        self.assertEqual([e['type'] for e in f['events']], ['switch', 'action', 'callswitch', 'return', 'action'])
        self.assertEqual(f['events'][1]['params'], {'A': 'v', 'B': {'argument': 'Given'}})
        self.assertEqual((f['events'][2]['flow'], f['events'][2]['entry'], f['events'][2]['cases'], f['events'][3]['value']), ('Other', 'In', [[99, 3]], 99))
        self.assertEqual(evfl.reach(f), {0: ['Start'], 1: ['Start'], 2: ['Start'], 3: ['Start'], 4: ['Alone']})  # 1 loops back to 0

    def test_flow_link_outside_the_chart_is_refused(self):
        with self.assertRaises(FormatError): evfl.flows(make_flow([(evfl.JOIN, 9, 0, 0, None)], {'S': 0}))
        with self.assertRaises(FormatError): evfl.flows(make_flow([(7, 0, 0, 0, None)], {'S': 0}))


class Inheritance(unittest.TestCase):
    def setUp(self):
        self.own = {'A.bgyml': make_byml({'$parent': 'Work/B.gyml', 'x': 1, 'd': {'p': 1}})}
        self.shared = {'B.bgyml': make_byml({'x': 0, 'y': 0, 'd': {'p': 0, 'q': 0}})}

    def test_parent_comes_from_the_shared_pack_and_zero_is_kept(self):
        self.assertEqual(Params(self.own, self.shared).resolved('A.bgyml'), {'x': 1, 'y': 0, 'd': {'p': 1, 'q': 0}})

    def test_a_missing_parent_is_none_not_a_partial_result(self):
        self.assertIsNone(Params(self.own).resolved('A.bgyml'))

    def test_a_cycle_is_an_error(self):
        with self.assertRaises(FormatError): Params({'A.bgyml': make_byml({'$parent': 'Work/A.gyml'})}).chain('A.bgyml')


class Extraction(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.scenes = {'Field_Static': {'Actors': [{'Gyaml': 'StartPos', 'Hash': UInt(2 ** 63 + 1), 'Translate': [1.0, 2.0, 3.0], 'Rotate': [math.pi, 0.0, math.pi]},
                                                   {'Gyaml': 'Bat', 'Hash': UInt(5), 'Translate': [0.0, 0.0, 0.0], 'Dynamic': {'Drop__DropActor': 'Heart'}}],
                                        'AiGroups': [{'Logic': 'Work/Logic/Door_1.logic.module.ain', 'References': [{'Id': 'a', 'Reference': UInt(5)}]}]}}
        self.romfs = make_romfs(self.tmp.name + '/game', scenes=self.scenes)

    def test_wrong_or_mixed_versions_are_refused(self):
        other = make_romfs(self.tmp.name + '/old', product='100')
        with self.assertRaisesRegex(SystemExit, 'Product.100'): rx.require_build(other)
        (other.root / 'RSDB/Tag.Product.111.byml').write_bytes(b'')
        with self.assertRaisesRegex(SystemExit, 'cannot tell'): rx.require_build(other)
        with self.assertRaises(FileNotFoundError): romfs.Romfs(self.tmp.name + '/nowhere')

    def test_tables(self):
        rows = rx.scenes(self.romfs)['rows']
        self.assertEqual([(r['id'], r['logic']) for r in rows], [(2 ** 63 + 1, []), (5, ['Door_1.logic.module'])])
        s = rx.spawns(self.romfs)['rows'][0]
        self.assertEqual((s['map'], s['file'], abs(s['yaw'])), ('Field', 'Static', 3.1416))
        a = rx.actors(self.romfs)
        self.assertEqual((a['actors']['Bat']['files'], a['failed']), ({'Life/Bat.bgyml': {'Hp': 2, 'Armor': 1}}, []))
        d = rx.drops(self.romfs)
        self.assertEqual(([p['id'] for p in d['placed']], list(d['tables'])), ([5], ['Grass']))
        self.assertEqual(rx.events(self.romfs)['rows'][0]['from'], ['Start'])

    def test_an_update_file_stored_twice_is_read_once(self):
        folder = self.romfs.root / 'Event/EventFlow'
        (folder / 'Talk.110.bfevfl.zs').write_bytes((folder / 'Talk.bfevfl.zs').read_bytes())
        e = rx.events(self.romfs); self.assertEqual((e['updateCopies'], list(e['flows'])), (['Talk.110'], ['Talk']))
        (folder / 'Talk.110.bfevfl.zs').write_bytes(make_flow([(evfl.RETURN, 0, 0, 0, 1)], {'Start': 0}))
        e = rx.events(self.romfs); self.assertEqual((e['updateCopies'], sorted(e['flows'])), ([], ['Talk', 'Talk.110']))

    def test_dry_run_writes_nothing_and_repeat_runs_match(self):
        out = Path(self.tmp.name) / 'out'
        rx.run_extract(self.romfs, out, ['scenes'], True); self.assertFalse(out.exists())
        rx.run_extract(self.romfs, out, rx.TABLES, False); first = {p.name: p.read_bytes() for p in out.iterdir()}
        rx.run_extract(self.romfs, out, rx.TABLES, False); self.assertEqual(first, {p.name: p.read_bytes() for p in out.iterdir()})
        self.assertNotIn(self.tmp.name.encode(), b''.join(first.values()))

    def test_full_tables_stay_out_of_the_repository(self):
        for bad in (rx.REPO, rx.REPO / 'data', rx.REPO / 'docs' / 'x'):
            with self.assertRaisesRegex(SystemExit, 'private'): rx.private_folder(bad)
        rx.private_folder(rx.REPO / 'local' / 'x'); rx.private_folder(self.tmp.name)


class Comparison(unittest.TestCase):
    def test_hashed_keys_and_values_match_the_names_they_stand_for(self):
        arrow = str(rx.murmur3('Arrow'))
        new = {'Rates': {arrow: 1.5, '123': 0.0}, 'Kind': rx.murmur3('Fire'), 'List': [{'a': 1}], 'Extra': 0}
        self.assertEqual(rx.differences(new, {'Rates.Arrow': 1.5, 'Rates.#123': 0.0, 'Kind': 'Fire', 'List[0].a': 1}), ([], ['Extra'], 4))
        self.assertEqual(rx.differences(new, {'Rates.Arrow': 2.0, 'Gone': 1})[0], ['Rates.Arrow', 'Gone'])

    def test_users_of_a_name(self):
        u = rx.users({'a': {'F<1>', 'F<2>'}, 'b': {'F<1>'}}, {'a': ['F<1>'], 'c': []})
        self.assertEqual((u['added'], u['removed'], u['usersDiffer']), (['b'], ['c'], [['a', ['F<2>'], []]]))

    def test_rows_added_removed_changed(self):
        rows = lambda *v: [{'id': i, 'x': x} for i, x in v]
        c = rx.compare_rows(rows((1, 'a'), (2, 'b'), (3, 'c')), rows((1, 'a'), (2, 'B'), (4, 'd')), lambda r: r['id'], {'x': lambda r: r['x']})
        self.assertEqual((c['added'], c['removed'], c['changed']), ([3], [4], [(2, ['x'])]))

    def test_committed_summary_matches_its_own_counts_and_holds_no_paths(self):
        text = (rx.REPO / 'data' / 'remake-extract.json').read_text(encoding='utf-8'); d = json.loads(text)
        c = d['comparison']
        self.assertEqual(d['build'], rx.BUILD); self.assertEqual(set(d['inputs']), set(rx.FOLDERS))
        for t in (c['scenes'], c['drops']['placed']): self.assertEqual(t['newKeys'] - len(t['added']), t['baselineKeys'] - len(t['removed']))
        self.assertNotRegex(text, r'(?i)[a-z]:[\\/]|users[\\/]')


if __name__ == '__main__': unittest.main()
