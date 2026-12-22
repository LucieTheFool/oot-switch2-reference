"""Read-only parser for the game's node graphs (*.ainb, format version 0x408).

    python tools/ainb.py stats --romfs DIR          parse every file and check the layout
    python tools/ainb.py show  --romfs DIR --file Logic/NAME.ainb

`parse(data)` returns one file as plain dicts and lists. It refuses a file (FormatError) unless every
byte in front of the string pool was read exactly as one thing, every link, data source and index lands
on something that exists, and every string offset is the start of a string. Values whose meaning is not
known are kept under `unknown`, never dropped or named by guess.

A node has `links` of a few kinds. `child` links say what runs next; `data` links repeat which node an
input comes from or an output goes to; `state` links jump to another node. What a node class does is decided by the game's code and
is not in the file.
"""
import argparse, collections, json, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from romfs import FormatError

VERSION = 0x408
NONE = 0x7fff  # a link that leads nowhere
TYPES = ('int', 'bool', 'float', 'string', 'vec3', 'pointer')
PARAM_SIZE, INPUT_SIZE, OUTPUT_SIZE = (12, 12, 12, 12, 20, 12), (16, 16, 16, 16, 24, 20), (4, 4, 4, 4, 4, 8)
BLACKBOARD = ('string', 'int', None, 'float', 'bool', 'vec3', 'pointer')  # slot order; slot 2 is always empty
KINDS = {
    0: 'class', 1: 'select-int', 2: 'sequential', 3: 'simultaneous', 4: 'select-float', 5: 'select-string',
    6: 'select-random', 7: 'select-bool', 8: 'fork', 9: 'join', 10: 'alert', 20: 'expression', 300: 'module-child',
    400: 'state-end', 500: 'split-timing',
    **{100 + i: 'module-input-' + t for i, t in enumerate(('int', 'float', 'vec3', 'string', 'bool', 'pointer'))},
    **{200 + i: 'module-output-' + t for i, t in enumerate(('int', 'float', 'vec3', 'string', 'bool', 'pointer'))}}
LINKS = {0: 'data', 2: 'child', 3: 'state', 4: 'data', 5: 'data'}
SECTIONS = ('blackboard', 'strings', 'enums', 'params', 'jumps', 'io', 'multi', 'attachments', 'attachment_ids', 'expressions',
            'replacements', 'queries', 'x50', 'x54', 'x58', 'modules')
# Names as publicly documented for expression version 2; this game has version 3, so treat them as likely.
OPS = ('', 'end', 'store', 'negate', 'not', 'add', 'subtract', 'multiply', 'divide', 'modulo', 'increment', 'decrement', 'scale-vec3',
       'divide-vec3', 'shift-left', 'shift-right', 'lt', 'le', 'gt', 'ge', 'eq', 'ne', 'bit-and', 'bit-xor', 'bit-or', 'and', 'or', 'call',
       'jump-if-zero', 'jump')
CALL, JUMPS = 27, (28, 29)
SELECTS = {1: 'int', 4: 'float', 5: 'string', 6: 'float'}  # node types whose child links carry a value
EXPRESSION_TYPES = {2: 'bool', 3: 'int', 5: 'float', 6: 'string', 7: 'vec3'}  # confirmed by the outputs they read


class _Reader:
    """Reads values and remembers which bytes were read, so nothing in the file goes unnoticed."""
    def __init__(self, b): self.b, self.seen, self.pool, self.used = b, bytearray(len(b)), 0, set()
    def get(self, fmt, o):
        n = struct.calcsize('<' + fmt)
        if o < 0 or o + n > len(self.b): raise FormatError('value outside the file')
        self.seen[o:o + n] = b'\1' * n
        v = struct.unpack_from('<' + fmt, self.b, o)
        return v[0] if len(v) == 1 else v
    def u16(self, o): return self.get('H', o)
    def u32(self, o): return self.get('I', o)
    def string(self, at):
        p = self.pool + at
        if p >= len(self.b) or (at and self.b[p - 1]): raise FormatError('string offset is not the start of a string')
        self.used.add(at)
        return self.b[p:self.b.index(0, p)].decode('utf-8')
    def text(self, o): return self.string(self.u32(o))
    def value(self, t, o):
        if t == 'string': return self.text(o)
        if t == 'bool':
            v = self.u32(o)
            if v > 1: raise FormatError('bool is neither 0 nor 1')
            return v == 1
        return list(self.get('3f', o)) if t == 'vec3' else self.get({'int': 'i', 'float': 'f'}[t], o)


def parse(b):
    if b[:4] != b'AIB ': raise FormatError('not an AINB file')
    try:
        return _parse(_Reader(b))
    except (struct.error, IndexError, UnicodeDecodeError, ValueError, KeyError) as e:
        if isinstance(e, FormatError): raise
        raise FormatError(f'damaged AINB: {e!r}') from None


def _need(ok, what):
    if not ok: raise FormatError(what)


def _flags(r, f, kind, names, n_expressions):
    """Where a value comes from when it is not the constant in the file."""
    hi, i = f >> 16, f & 0xffff
    if hi == 0xc200:
        _need(i < n_expressions, 'value uses a missing expression')
        return {'expression': i}
    if hi & 0x8000:
        _need(hi in (0x8000, 0x8400, 0x8800, 0x8c00) and (hi == 0x8000 or kind == 'float'), 'value has unknown flags')
        slot = 'vec3' if hi != 0x8000 else kind
        _need(i < len(names[slot]), 'value uses a missing blackboard entry')
        # 0x8400, 0x8800 and 0x8c00 are only on floats bound to a vec3 entry: likely which component.
        return {'blackboard': names[slot][i], **({'component': hi >> 10 & 3} if hi != 0x8000 else {})}
    _need(hi in (0, 0x80, 0x180) and not i, 'value has unknown flags')
    return {'unknown_flags': hi} if hi else {}


def _parse(r):
    _need(r.get('4sI', 0)[1] == VERSION, 'AINB version is not supported')
    n_commands, n_nodes, n_queries, n_attachments, n_outputs = r.get('5I', 0xc)
    at = dict(zip(SECTIONS, r.get('16I', 0x20)))
    category_at, category_id, at['states'], at['x6c'], at['ids'] = r.get('5I', 0x60)
    r.pool = at['strings']
    _need(0x74 <= r.pool < len(r.b) and r.b[-1] == 0, 'bad string pool')
    _need(at['x54'] == at['x58'] == 0, 'sections 0x54 and 0x58 are not supported')
    starts = sorted({v for v in at.values() if v})
    _need(starts[-1] == r.pool and starts[0] == at['blackboard'], 'sections are not in order')
    end = lambda k: min(v for v in starts if v > at[k])
    nodes_at = 0x74 + 0x18 * n_commands
    _need(at['blackboard'] == nodes_at + 0x3c * n_nodes, 'nodes do not end where the blackboard starts')

    out = {'name': r.text(8), 'category': r.string(category_at), 'commands': [], 'unknown': {'category_id': category_id}}
    for i in range(n_commands):
        o = 0x74 + 0x18 * i
        root, other = r.get('2H', o + 0x14)
        _need(root < n_nodes, 'command starts at a missing node')
        out['commands'].append({'name': r.text(o), 'guid': r.get('16s', o + 4).hex(), 'root': root, 'unknown': other})
    out['blackboard'] = _blackboard(r, at['blackboard'])
    names = {t: [e['name'] for e in out['blackboard'] if e['type'] == t] for t in TYPES}
    out['expressions'], constants = _expressions(r, at['expressions'], at['modules']) if at['expressions'] else ([], None)
    if constants: out['unknown']['expression_constants'] = constants
    ne = len(out['expressions'])

    # Parameter, input and output tables: six types each, shared by all nodes.
    tables = lambda k, n, stop: (lambda p: list(zip(p, p[1:] + (stop,))))(r.get(f'{n}I', at[k]))
    def rows(start, stop, size, read):
        _need(start <= stop and (stop - start) % size == 0, 'a value table has a broken size')
        return [read(o) for o in range(start, stop, size)]
    def param(kind, o):
        p = {'name': r.text(o), 'type': kind}
        if kind == 'pointer': return {**p, 'class': r.text(o + 4), **_flags(r, r.u32(o + 8), kind, names, ne)}
        return {**p, 'value': r.value(kind, o + 8), **_flags(r, r.u32(o + 4), kind, names, ne)}
    multi = [r.get('HHI', o) for o in range(at['multi'], end('multi') if at['jumps'] > at['multi'] else at['multi'], 8)]
    def source(node, output, flags, kind):
        return {'node': node, 'output': output & 0x7fff, **({'unknown_flag': True} if output & 0x8000 else {}), **_flags(r, flags, kind, names, ne)}
    def inp(kind, o):
        p, q = {'name': r.text(o), 'type': kind}, o + 4
        if kind == 'pointer':
            p['class'], q = r.text(o + 4), o + 8
            _need(r.u32(o + 16) == 0, 'pointer input has a value')
        node, output, flags = r.get('hHI', q)
        if kind != 'pointer': p['value'] = r.value(kind, q + 8)
        if node >= 0: p['from'] = [source(node, output, flags, kind)]
        elif node <= -100:
            _need(-100 - node + output <= len(multi), 'input uses missing sources')
            p['from'] = [source(*multi[-100 - node + k], kind) for k in range(output)]
            p['_multi'] = output
            p.update(_flags(r, flags, kind, names, ne))
        else:
            _need(node == -1, 'input has an unknown source')
            p.update(_flags(r, flags, kind, names, ne))
        return p
    def outp(kind, o):
        v = r.u32(o)
        return {'name': r.string(v & 0x7fffffff), 'type': kind, **({'class': r.text(o + 4)} if kind == 'pointer' else {}), 'used': bool(v >> 31)}
    params = [rows(*se, PARAM_SIZE[i], lambda o: param(TYPES[i], o)) for i, se in enumerate(tables('params', 6, at['io']))]
    io = tables('io', 12, min(at['multi'], at['jumps']))
    inputs = [rows(*io[2 * i], INPUT_SIZE[i], lambda o: inp(TYPES[i], o)) for i in range(6)]
    outputs = [rows(*io[2 * i + 1], OUTPUT_SIZE[i], lambda o: outp(TYPES[i], o)) for i in range(6)]
    taken = collections.Counter()
    def take(what, table, i, first, count):
        """The next `count` rows; the tables must be used up in order, with nothing shared or left over."""
        _need(first == taken[what, i] and first + count <= len(table[i]), f'{what} are not used in order')
        taken[what, i] += count
        return table[i][first:first + count]

    n_ids = (at['attachments'] - at['attachment_ids']) // 4
    ids = [r.u32(at['attachment_ids'] + 4 * i) for i in range(n_ids)]
    _need(all(i < n_attachments for i in ids), 'node uses a missing attachment')

    # Nodes.
    jumps_at, n_jumps = at['jumps'], 0
    if at['x50'] != at['jumps']: raise FormatError('section 0x50 is not supported')
    stops = sorted({r.u32(nodes_at + 0x3c * i + 0x14) for i in range(n_nodes)} | {at['attachment_ids']})
    nodes, used_ids = [], 0
    for i in range(n_nodes):
        o = nodes_at + 0x3c * i
        kind, index, n_att, bits, zero = r.get('HHHBB', o)
        _need(index == i and not zero, 'node is not where its number says')
        _need(kind in KINDS, f'node type {kind} is not supported')
        body, functions, size, n_multi, z1 = r.get('IHHHH', o + 0x14)
        first_att, first_query, n_query, z2 = r.get('IHHI', o + 0x20)
        n = {'type': KINDS[kind], 'name': r.text(o + 8), 'hash': r.u32(o + 0xc), 'guid': r.get('16s', o + 0x2c).hex(),
             'query': bool(bits & 1), 'module': bool(bits & 2), 'params': [], 'inputs': [], 'outputs': [], 'links': [],
             'attachments': ids[first_att:first_att + n_att],
             'unknown': {'flags': bits & 0xfc, 'expression_functions': functions, 'expression_bytes': size}}
        _need(not (z1 or z2 or r.u32(o + 0x10)), 'node has unknown values')
        _need(not n_att or first_att == used_ids, 'attachments are not used in order')
        used_ids += n_att
        for t in range(6):
            first, count = r.get('2I', body + 8 * t)
            n['params'] += take('parameters', params, t, first, count)
        for t in range(6):
            f_in, c_in, f_out, c_out = r.get('4I', body + 0x30 + 16 * t)
            n['inputs'] += take('inputs', inputs, t, f_in, c_in)
            n['outputs'] += take('outputs', outputs, t, f_out, c_out)
        _need(sum(p.pop('_multi', 0) for p in n['inputs']) == n_multi, 'node has a wrong number of shared sources')
        groups, total = [], 0
        for g in range(10):
            count, base = r.get('2B', body + 0x90 + 2 * g)
            _need(base == total and (not count or g in LINKS), 'node has unknown links')
            total += count
            groups += [g] * count
        entries = [r.u32(body + 0xa4 + 4 * k) for k in range(total)]
        stop = min(s for s in stops if s > body)
        _need((entries[0] if entries else stop) == body + 0xa4 + 4 * total, 'gap in a node')
        for k, (g, e) in enumerate(zip(groups, entries)):
            words = r.get(f'{((entries[k + 1] if k + 1 < total else stop) - e) // 4}I', e)
            _need(len(words) >= 2 and (words[0] < n_nodes or words[0] == NONE), 'link leads to a missing node')
            link = {'kind': LINKS[g], 'node': None if words[0] == NONE else words[0]}
            last = k + 1 == total or groups[k + 1] != g
            if g == 3:
                link['jump'] = words[1]
                n_jumps = max(n_jumps, words[1] + 1)
            else: link['label'] = r.string(words[1])
            _case(r, link, kind, g, words[2:], last, names, e)
            n['links'].append(link)
        n['_queries'] = (first_query, n_query)
        nodes.append(n)
    _need(used_ids == n_ids, 'attachments left over')
    out['attachments'] = []
    for i in range(n_attachments):
        name, body, functions, size, hashed = r.get('IIHHI', at['attachments'] + 16 * i)
        a = {'class': r.string(name), 'hash': hashed, 'params': [], 'unknown': {'expression_functions': functions, 'expression_bytes': size, 'first': r.u32(body), 'rest': list(r.get('12I', body + 0x34))}}
        for t in range(6):
            first, count = r.get('2I', body + 4 + 8 * t)
            a['params'] += take('parameters', params, t, first, count)
        out['attachments'].append(a)
    for what, table in (('parameters', params), ('inputs', inputs), ('outputs', outputs)):
        for i, t in enumerate(table): _need(taken[what, i] == len(t), f'{what} left over')

    # Jumps, queries and the small sections behind them.
    jumps = []
    if n_jumps:
        for o in r.get(f'{n_jumps}I', jumps_at) if n_jumps > 1 else [r.u32(jumps_at)]:
            f = r.u32(o)
            jumps.append({'flags': f, **({} if f & 0xff else {'text': r.text(o + 4)})})
    query_nodes = [i for i, n in enumerate(nodes) if n['query']]
    _need(len(query_nodes) == n_queries, 'number of query nodes is wrong')
    for n in nodes:
        for l in n['links']:
            if 'jump' in l: l['jump'] = jumps[l['jump']]
        first, count = n.pop('_queries')
        n['queries'] = []
        for k in range(first, first + count):
            q, zero = r.get('2H', at['queries'] + 4 * k)
            _need(q < n_queries and not zero, 'node uses a missing query')
            n['queries'].append(query_nodes[q])
        for p in n['inputs']:
            for s in p.get('from', []):
                _need(s['node'] < n_nodes, 'input comes from a missing node')
                kind = p['type']
                if 'expression' in s: kind = EXPRESSION_TYPES.get(out['expressions'][s['expression']]['types'][1])
                names_out = [x['name'] for x in nodes[s['node']]['outputs'] if x['type'] == kind]
                _need(s['output'] < len(names_out), 'input comes from a missing output')
                s['output'] = names_out[s['output']]
    _cross_check(nodes)
    out['nodes'] = nodes
    out['modules'] = [dict(zip(('file', 'category', 'unknown_count'), (r.text(o), r.text(o + 4), r.u32(o + 8)))) for o in _list(r, at['modules'], 12)]
    listed = {m['file'].rsplit('/', 1)[-1].removesuffix('.ainb') for m in out['modules']}  # can also name one no node calls
    _need({n['name'] for n in nodes if n['module']} <= listed, 'node calls a module that is not listed')
    out['states'] = [{'node': r.u32(o), 'slot': r.text(o + 4), 'state': r.text(o + 8)} for o in _list(r, at['states'], 12)]
    _need(all(s['node'] < n_nodes for s in out['states']), 'state names a missing node')
    done, zero, count, kept_nodes, kept_attachments = r.get('BBHhh', at['replacements'])
    _need(not done and not zero, 'replacement table has unknown values')
    out['replacements'] = []
    for i in range(count):
        kind, zero, node, child, new = r.get('BBHHH', at['replacements'] + 8 + 8 * i)
        _need(kind in (0, 1) and not zero and node < n_nodes and (kind == 0 or new < n_nodes), 'unknown replacement')
        out['replacements'].append({'node': node, 'child': child, 'with': new if kind else None})
    out['unknown'].update(ids=list(r.get('2I', at['ids'])), output_count=n_outputs, replacement_counts=[kept_nodes, kept_attachments])
    _need(r.u32(at['x6c']) == 0 and r.u32(at['enums']) == 0, 'sections 0x6c and enums are not supported')

    gap = r.seen.find(0, 0, r.pool)
    _need(gap < 0, f'byte 0x{gap:x} was not understood')
    o = 0
    while r.pool + o < len(r.b):
        if o not in r.used: out['unknown'].setdefault('unused_strings', []).append(r.b[r.pool + o:r.b.index(0, r.pool + o)].decode('utf-8'))
        o = r.b.index(0, r.pool + o) + 1 - r.pool
    return out


def _cross_check(nodes):
    """The file says several things twice; both must agree."""
    reads = {(i, s['node'], p['name'], s['output']) for i, n in enumerate(nodes) for p in n['inputs'] for s in p.get('from', [])}
    into, out_of, used = {(i, a, p) for i, a, p, _ in reads}, {(a, i, o) for i, a, _, o in reads}, {(a, o) for _, a, _, o in reads}
    data, asked = into | out_of, {}
    for i, a, _, _ in reads:
        if nodes[a]['query']: asked.setdefault(i, set()).add(a)
    for i, n in enumerate(nodes):
        _need(all(o['used'] == ((i, o['name']) in used) for o in n['outputs']), 'output is marked used or unused wrongly')
        _need(all(l['kind'] != 'data' or (i, l['node'], l['label']) in data for l in n['links']), 'data link matches no input or output')
        _need(set(n['queries']) == asked.get(i, set()), 'queries do not match the inputs')


def _list(r, o, size):
    """Offsets of the rows of a table that starts with its row count."""
    count = r.u32(o)
    _need(o + 4 + size * count <= len(r.b), 'table runs past the end')
    return [o + 4 + size * i for i in range(count)]


def _case(r, link, kind, group, extra, last, names, e):
    """The condition on a link, or the extra words nobody can name yet."""
    def value(flags, v):
        if not flags: return v
        return {'value': v, **_flags(r, flags, SELECTS[kind], names, 0)}
    if group == 2 and kind == 4:
        low, high, *rest = zip(extra[::2], r.get('IfIfIfIf', e + 8)[1::2])
        _need(len(extra) == 8 and not any(extra[4:]), 'range on a selector link has unknown values')
        link['case'] = [value(*low), value(*high)]
    elif group == 2 and kind in SELECTS:
        _need(len(extra) == 2, 'selector link has unknown values')
        link['weight' if kind == 6 else 'case'] = value(extra[0], r.text(e + 12) if kind == 5 else r.get('f' if kind == 6 else 'i', e + 12))
    elif group == 2 and kind == 0 and len(extra) == 2 and not extra[0]: link['unknown'] = r.get('i', e + 12)
    elif any(extra): link['unknown'] = list(extra)
    if group == 2 and kind in (1, 4, 5) and last:
        link['default'] = True  # taken when no other case fits; the value stored with it is not a case
        link.pop('case')


def _blackboard(r, o):
    slots, total, size = [], 0, 0
    for i, kind in enumerate(BLACKBOARD):
        count, first, offset, zero = r.get('4H', o + 8 * i)
        _need(not zero and (not count or kind and first == total and (kind == 'pointer' or offset == size)), 'blackboard is not in order')
        slots.append((kind, count))
        total += count
        size += count * {'vec3': 12, 'pointer': 0}.get(kind, 4)
    entries, values, files = o + 0x38, o + 0x38 + 8 * total, o + 0x38 + 8 * total + size
    out, i = [], 0
    for kind, count in slots:
        for _ in range(count):
            f = r.u32(entries + 8 * i)
            e = {'name': r.string(f & 0x3fffff), 'type': kind, 'note': r.text(entries + 8 * i + 4), 'unknown_flags': f >> 22 & 3}
            if f >> 31:
                at = files + 16 * (f >> 24 & 0x7f)
                e['file'], e['file_hashes'] = r.text(at), list(r.get('3I', at + 4))
            else: _need(not f >> 24, 'blackboard entry has unknown flags')
            if kind != 'pointer':
                e['default'] = r.value(kind, values)
                values += 12 if kind == 'vec3' else 4
            out.append(e)
            i += 1
    return out


def _expressions(r, o, stop):
    """Small programs that compute a value. Offsets inside this block count from its own start."""
    magic, version, static, fields, s32, s64, infos, code, names, data, pool = r.get('4s10I', o)
    _need(magic == b'EXB ' and version == 3, 'expression version is not supported')
    _need(infos <= code <= names <= data <= pool and o + pool <= stop, 'expression sections are not in order')
    n_code, n_names = r.u32(o + code), r.u32(o + names)
    _need(infos == 44 and code + 4 + 8 * n_code == names and names + 4 + 4 * n_names == data, 'gap in the expressions')
    text = lambda p: r.b[o + pool + p:r.b.index(0, o + pool + p, stop)].decode('utf-8')
    calls = [text(r.u32(o + names + 4 + 4 * i)) for i in range(n_names)]
    r.seen[o + data:stop] = b'\1' * (stop - o - data)  # large constants, given as they are, and function names
    out, at = [], 0
    for i in _list(r, o + infos, 28):
        before, zero, first, count, memory, a, c, given, wanted = r.get('iIIIIHHHH', i)
        _need(before == -1 and not zero and first == at and count and at + count <= n_code, 'expression has unknown values')
        ops = []
        for k in range(first, first + count):
            op, kind, left, right, x, y = r.get('4B2H', o + code + 4 + 8 * k)
            _need(0 < op < len(OPS), 'expression step is not supported')
            step = {'op': OPS[op], 'type': kind}
            if op == CALL:
                _need(x | y << 16 < n_names, 'expression calls a missing function')
                step.update(function=calls[x | y << 16], memory=left | right << 8)
            elif op in JUMPS: step.update(unknown=[left, right, x, y])
            elif op != 1: step.update(left=[left, x], right=[right, y])
            ops.append(step)
        _need(ops[-1]['op'] == 'end' and all(s['op'] != 'end' for s in ops[:-1]), 'expression does not end where it should')
        at += count
        out.append({'types': [given, wanted], 'memory': [memory, a, c], 'steps': ops})
    _need(at == n_code, 'expression steps left over')
    return out, r.b[o + data:o + pool].hex()


# ---- every file of a local copy

def files(romfs):
    """Yields (path, bytes) for each .ainb file; files inside packs are named 'pack//file'."""
    for f in romfs.files('.', '.ainb'): yield f, romfs.raw(f)
    for f in romfs.files('Pack', '.pack.zs'):
        for name, data in romfs.pack(f).items():
            if name.endswith('.ainb'): yield f'{f}//{name}', data


def stats(romfs):
    n, seen, failed = collections.Counter(), {}, []
    for path, data in files(romfs):
        where = path.split('/')[0]
        n[f'files in {where}'] += 1
        if data in seen: continue
        seen[data] = path
        n[f'distinct in {where}'] += 1
        try: d = parse(data)
        except FormatError as e:
            failed.append([path, str(e)])
            continue
        n['bytes in front of the strings'] += struct.unpack_from('<I', data, 0x24)[0]
        for k in ('commands', 'nodes', 'blackboard', 'expressions', 'attachments', 'modules', 'replacements', 'states'): n[k] += len(d[k])
        for x in d['nodes']:
            for k in ('params', 'inputs', 'outputs'): n[k] += len(x[k])
            for l in x['links']: n[l['kind'] + ' links'] += 1; n['links to nothing'] += l['node'] is None
        n['unused strings'] += len(d['unknown'].get('unused_strings', []))
    return {'counts': dict(sorted(n.items())), 'failed': failed}


def main(argv=None):
    from romfs import romfs_from
    p = argparse.ArgumentParser(description='Read the game\'s node graphs from your own local copy.')
    p.add_argument('command', choices=('stats', 'show'))
    p.add_argument('--romfs')
    p.add_argument('--file', help='path inside the copy; for a file in a pack: PACK//FILE')
    a = p.parse_args(argv)
    romfs = romfs_from(a.romfs)
    if a.command == 'stats': result = stats(romfs)
    else:
        if not a.file: p.error('show needs --file')
        pack, _, inner = a.file.partition('//')
        result = parse(romfs.pack(pack)[inner] if inner else romfs.read(pack))
    print(json.dumps(result, indent=1, ensure_ascii=False))
    return 1 if a.command == 'stats' and result['failed'] else 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
