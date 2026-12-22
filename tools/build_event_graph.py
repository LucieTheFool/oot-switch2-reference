"""Build data/event-graph*.json: who checks, sets, plays, calls and requires what, in flags, quest steps,
events, event charts and logic modules.

    python tools/build_event_graph.py --romfs DIR [--baseline DIR] [--out data]
    python tools/build_event_graph.py --show flag:NAME     (reads the published files, needs no game files)

DIR is your own extracted 1.1.1 romfs, only read. --baseline is a copy of src/data of tustin2121/OoT26-docs;
with it the counts are compared with that project's tables. The same input gives the same bytes.

Conditions are nested data: {"all": [..]}, {"any": [..]}, {"not": c} and leaves. A clause that cannot be read is
kept as {"unknown": why}; `evaluate` answers None (not known) when the answer depends on one.
"""
import argparse, collections, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ainb, evfl
from romfs import FormatError, Romfs, file_path, romfs_from

ROOT = Path(__file__).resolve().parent.parent
BUILD = '1.1.1'


# ---- conditions

def every(items): return _join('all', items)
def either(items): return _join('any', items)


def _join(kind, items):
    flat = []
    for c in items: flat += c[kind] if isinstance(c, dict) and set(c) == {kind} else [c]
    return flat[0] if len(flat) == 1 else {kind: flat}


def negate(c): return c['not'] if isinstance(c, dict) and set(c) == {'not'} else {'not': c}


def evaluate(c, know):
    """True, False or None. `know(leaf)` answers for a leaf and returns None when it does not know."""
    if isinstance(c, bool): return c
    if isinstance(c, str): return know(c)
    if 'not' in c:
        v = evaluate(c['not'], know)
        return None if v is None else not v
    for kind, decides in (('all', False), ('any', True)):
        if kind in c:
            got = [evaluate(x, know) for x in c[kind]]
            return decides if decides in got else None if None in got else not decides
    return None if 'unknown' in c else know(c)


def leaves(c):
    if isinstance(c, str): yield {'node': c, 'op': '==', 'value': True}
    elif isinstance(c, dict):
        inner = c.get('all') or c.get('any') or ([c['not']] if 'not' in c else None)
        if inner is None: yield c
        else:
            for x in inner: yield from leaves(x)


def replaced(c, make):
    """The condition with every {"input": name} filled in by make(name)."""
    if not isinstance(c, dict): return c
    if 'input' in c: return make(c['input'])
    if 'not' in c: return negate(replaced(c['not'], make))
    if 'all' in c: return every(replaced(x, make) for x in c['all'])
    if 'any' in c: return either(replaced(x, make) for x in c['any'])
    return c


def guards(successors, start):
    """What must have been answered on every way from `start` to each step.

    `successors(i)` gives [(next step, (question, answer) or None)]. Returns {step: {question: answers}}: whichever
    way was taken, the latest answer to that question was one of these. Loops are handled: facts only ever shrink.
    """
    known, todo = {start: {}}, [start]
    while todo:
        i = todo.pop()
        out = {}
        for to, taken in successors(i):
            facts = dict(known[i])
            if taken: facts[taken[0]] = frozenset([taken[1]])
            out[to] = _meet(out[to], facts) if to in out else facts
        for to, facts in out.items():
            new = _meet(known[to], facts) if to in known else facts
            if new != known.get(to): known[to] = new; todo.append(to)
    return known


def _meet(a, b): return {q: a[q] | b[q] for q in a if q in b}


def open_branches(successors, known, target):
    """Questions that decide whether `target` is reached but have no single needed answer."""
    back = collections.defaultdict(set)
    for i in known:
        for to, _ in successors(i): back[to].add(i)
    ahead, todo = set(), [target]
    while todo:
        i = todo.pop()
        if i in ahead: continue
        ahead.add(i)
        todo += back[i]
    out = set()
    for i in ahead - {target}:
        ways = successors(i)
        if any(taken and taken[0] not in known[target] and to not in ahead for to, taken in ways): out |= {t[0] for _, t in ways if t}
    return out


# ---- names

def murmur3(text):
    import mmh3
    return mmh3.hash(text, signed=False)


def stem(path): return (path or '').rsplit('/', 1)[-1].split('.')[0]


class Keys:
    """The flags and values the save system knows (GameDataList). It stores name hashes only."""

    def __init__(self, data):
        self.type, self.name, self.expressions, self.members = {}, {}, {}, {}
        for kind, rows in data.items():
            for row in rows:
                self.type[int(row['Hash'])] = kind
                if kind == 'BoolExp': self.expressions[int(row['Hash'])] = row['Values']

    def offer(self, names, where):
        """Try candidate names; the first source that has a name is the one recorded."""
        for n in names:
            h = murmur3(n)
            if h in self.type: self.name.setdefault(h, (n, where))
            self.members.setdefault(h, n)

    def ref(self, h): return self.name[h][0] if h in self.name else f'0x{h:08x}'
    def kind(self, name): return self.type.get(murmur3(name))


# ---- the graph

class Graph:
    def __init__(self, keys, events, quests, modules=None):
        self.keys, self.events, self.quests, self.modules, self.answers = keys, events, quests, modules or {}, {}
        self.edges, self.conditions, self.unresolved = collections.Counter(), {}, collections.Counter()

    def flag(self, name):
        """The node of a save value. That an event has been seen is a save value of its own."""
        if name.startswith('HavePlayedEvent.'): return 'seen:' + name[16:]
        if name.startswith('Step_') and name[5:] in self.quests: return 'quest:' + name[5:]
        return ('expression:' if self.keys.kind(name) == 'BoolExp' else 'flag:') + name

    def answer(self, module, output):
        """An output of a logic module that depends only on its inputs and save values, else None."""
        if (module, output) not in self.answers:
            self.answers[module, output] = None  # a module that asks itself stays unread
            graph = self.modules.get(module)
            found = [i for i, n in enumerate(graph['nodes']) if n['type'] == 'module-output-bool' and n['params'][0]['value'] == output] if graph else []
            if len(found) == 1:
                m = Module(self, module, graph)
                c = either(m.inputs(m.nodes[found[0]], m.nodes[found[0]]['inputs'][0]['name']))
                if all('input' in l or 'unknown' in l or str(l.get('node', '')).startswith(SAVED) for l in leaves(c)): self.answers[module, output] = c
        return self.answers[module, output]

    def add(self, source, kind, target, via, when=None, **more):
        if when is not None and when != {'all': []}: more['when'] = self.conditions.setdefault(json.dumps(when, ensure_ascii=False), len(self.conditions))
        if target is None: self.unresolved[more.get('unresolved')] += 1
        self.edges[json.dumps([source, kind, target, via, more], ensure_ascii=False, sort_keys=True)] += 1


def leaf(node, op='==', value=True):
    """A comparison of a node of the graph with a value. A node alone means: it is true."""
    return node if isinstance(node, str) and op == '==' and value is True else {'node': node, 'op': op, 'value': value}


def indexed(c, index):
    """The same question about one element of an array."""
    if index in (-1, None): return c
    return {**(c if isinstance(c, dict) else {'node': c, 'op': '==', 'value': True}), 'index': index}


# ---- saved expressions

OPERATORS = {1: '==', 11: '<', 12: '>=', 15: '==', 18: '<', 19: '>'}


def expression(terms, name, member):
    """A BoolExp of the save system as nested data. The terms are in postfix order (docs/gamedatalist-record-formats.md)."""
    stack, i = [], 0
    try:
        while i < len(terms):
            op, *rest = terms[i]
            i += 1
            if op in (0, 10): stack.append(leaf(name(rest[0])))
            elif op == 8: stack.append(indexed(leaf(name(rest[0])), int(rest[1])))
            elif op in OPERATORS:
                follow, value = terms[i]
                i += 1
                if follow != (2 if op in (1, 11, 12) else 16): return {'unknown': 'comparison without a constant'}
                stack.append(leaf(name(rest[0]), OPERATORS[op], member(value) if follow == 2 else int(value)))
            elif op == 5: stack.append(negate(stack.pop()))
            elif op in (3, 4):
                b, a = stack.pop(), stack.pop()
                stack.append((every if op == 3 else either)([a, b]))
            else: return {'unknown': f'operation {op}'}
    except (IndexError, ValueError):
        return {'unknown': 'damaged expression'}
    return stack[0] if len(stack) == 1 else {'unknown': 'damaged expression'}


# ---- event charts

# Yes/no questions answer 0 for yes. In 1,100 of 1,102 places a flag is set behind answer 1 to a check of that same flag
# (not set yet), and in 118 of 122 places it is cleared behind answer 0; see docs/event-graph.md.
YES = 0
# Comparing a number answers 0, 1 or 2. Counters that step up by one check 'is it 1? 2? 3?' in turn: they go on with
# answer 2 and stop with answer 1 at the value they then raise by one, so 1 is equal, 2 is more and 0 is less.
INT_ANSWERS = {0: '<', 1: '==', 2: '>'}
INT_ANSWERS_TOGETHER = {**{frozenset([k]): v for k, v in INT_ANSWERS.items()}, frozenset([0, 1]): '<=', frozenset([1, 2]): '>=', frozenset([0, 2]): '!='}


def signed(v): return v - (1 << 32) if v >= 1 << 31 else v


def chart_question(g, flow, i, answers):
    """A branch of a chart as a condition: the answers with which the way goes on."""
    e = flow['events'][i]
    if e['type'] == 'callswitch': return {'answer_of': f"entry:{e['flow'] or flow['name']}/{e['entry']}", 'is': [f'0x{a:08x}' for a in sorted(answers)]}
    p, call = e['params'], e['call']
    name = p.get('GameDataName')
    if call == 'EventQueryHavePlayedEvent': name = p.get('EventName') if not isinstance(p.get('EventName'), str) else 'HavePlayedEvent.' + p['EventName']
    yes_no = answers <= {0, 1}
    if call in ('EventQueryIsGameDataBool', 'EventQueryIsGameDataBoolExp', 'EventQueryHavePlayedEvent', 'EventQueryIsGameDataString64', 'EventQueryIsGameDataEnum') and yes_no and name:
        node = g.flag(name) if isinstance(name, str) else {'argument': name.get('argument')}
        c = leaf(node, '==', p.get('Value', True)) if 'Value' in p else leaf(node)
        c = indexed(c, p.get('Index', -1)) if not isinstance(p.get('Index'), dict) else {**(c if isinstance(c, dict) else leaf(c, '=', True)), 'index': p['Index']}
        return c if answers == {YES} else negate(c)
    if call == 'EventQueryIsGameDataInt' and isinstance(name, str) and isinstance(p.get('Value'), int) and answers < {*INT_ANSWERS}:
        return indexed(leaf(g.flag(name), INT_ANSWERS_TOGETHER[frozenset(answers)], p['Value']), p.get('Index', -1))
    who = {'of': e['actor']} if e['actor'] not in ('EventSystemActor', 'GameDataActor') else {}
    about = next((v for k, v in p.items() if 'GameData' in k and v), None)
    if about is not None: who['node'] = g.flag(about) if isinstance(about, str) else {'argument': about.get('argument')}
    if about is not None and 'Value' in p: who['value'] = p['Value']
    return {'query': call, **who, 'is': sorted(signed(a) for a in answers)}


def chart_ways(flow):
    def ways(i):
        e = flow['events'][i]
        if 'cases' in e: return [(to, (i, v)) for v, to in e['cases'] if to != evfl.NONE]
        return [(to, None) for to in evfl.targets(e)]
    cache = {}
    return lambda i: cache[i] if i in cache else cache.setdefault(i, ways(i))


def arguments(flows):
    """{(flow, entry): {argument: values its callers pass}}, followed through callers that pass on their own argument."""
    direct, passed = collections.defaultdict(lambda: collections.defaultdict(set)), []
    for name, flow in flows.items():
        reach = evfl.reach(flow)
        for i, e in enumerate(flow['events']):
            if e['type'] not in ('subflow', 'callswitch'): continue
            to = (e['flow'] or name, e['entry'])
            for k, v in e['params'].items():
                if isinstance(v, str) and v: direct[to][k].add(v)
                elif isinstance(v, dict) and 'argument' in v: passed += [((name, en), v['argument'], to, k) for en in reach.get(i, [])]
    changed = True
    while changed:
        changed = False
        for a, k1, b, k2 in passed:
            new = direct[a][k1] - direct[b][k2]
            if new: direct[b][k2] |= new; changed = True
    return direct


CHECKS, SETS = re.compile('Query|Compare|Exclude|ToRupee|Wait'), re.compile('Set|Add|Sub|Reset|Copy|Increment')


def charts(g, flows):
    args = arguments(flows)
    for name, flow in sorted(flows.items()):
        ways = chart_ways(flow)
        for entry, start in sorted(flow['entries'].items()):
            if start == evfl.NONE: continue
            source, known = f'entry:{name}/{entry}', guards(ways, start)
            for i in sorted(known):
                e = flow['events'][i]
                rows = list(chart_edges(g, name, e))
                if not rows: continue
                # An answer the chart does not list leads nowhere, so a branch with one listed answer is a condition too.
                need = [chart_question(g, flow, q, a) for q, a in sorted(known[i].items()) if len(a) == 1 or a != {v for v, _ in flow['events'][q]['cases']}]
                loose = [] if e['type'] == 'switch' else open_branches(ways, known, i)
                if loose: need.append({'unknown': f'{len(loose)} more branches decide this, no single answer is needed'})
                for kind, target, more in rows:
                    when = None if kind == 'checks' else every(need)
                    if not isinstance(target, dict): g.add(source, kind, target, e.get('call', e['type']), when, **more)
                    else:  # the name comes from whoever called this entry point
                        a = target['argument']
                        values = sorted(args[name, entry][a]) if (name, entry) in args else []
                        for v in values: g.add(source, kind, target['node'](v), e.get('call', e['type']), when, argument=a, **more)
                        if not values: g.add(source, kind, None, e.get('call', e['type']), when, argument=a, unresolved='no caller gives a fixed name', **more)


def chart_edges(g, flow, e):
    """[(kind, target, details)] of one step. A target from an argument is {'argument': name, 'node': how to name it}."""
    if e['type'] in ('subflow', 'callswitch'):
        yield 'calls', f"entry:{e['flow'] or flow}/{e['entry']}", {}
        return
    if e['type'] not in ('action', 'switch'): return
    p, call = e['params'], e['call']
    def to(v, node):
        if isinstance(v, str): return node(v)
        return {'argument': v.get('argument'), 'node': node}
    usable = lambda v: isinstance(v, dict) and 'argument' in v or isinstance(v, str) and v
    seen = lambda n: 'seen:' + n
    event = lambda n: 'event:' + n
    if 'HavePlayed' in call and usable(p.get('EventName')): yield 'checks', to(p['EventName'], seen), {}
    elif call == 'EventTransition' and usable(p.get('EventName')): yield 'plays', to(p['EventName'], event), {}
    elif usable(p.get('BootEventName')): yield 'plays', to(p['BootEventName'], event), {'after': 'scene change'}
    for k, v in p.items():
        if 'GameData' not in k or not usable(v): continue
        if CHECKS.search(call) or k.startswith('Src'): yield 'checks', to(v, g.flag), {}
        elif SETS.search(call):
            more = {'value': p['Value']} if 'Value' in p else {}
            if 'Add' in call: more['how'] = 'add'
            elif 'Copy' in call: more = {'how': 'copy', 'value': p.get('SrcGameDataName')}
            if isinstance(more.get('value'), dict): more['value'] = {'argument': more['value'].get('argument')}
            yield 'sets', to(v, g.flag), more
        else: yield 'checks', to(v, g.flag), {'unknown': 'the action uses this value; whether it also changes it is not known'}
    if usable(p.get('ChallengeName')):
        quest, step = stem(p['ChallengeName']) if isinstance(p['ChallengeName'], str) else None, p.get('StepName', p.get('ChallengeStep'))
        how = 'back' if 'Rollback' in call else 'forward' if 'ProgressChallengeStep' in call else None
        if quest is None or isinstance(step, dict): yield ('sets' if how else 'checks'), None, {'unresolved': 'quest or step comes from the caller'}
        elif how: yield 'sets', f'quest:{quest}/{step}' if step else f'quest:{quest}', {'how': how}
        elif CHECKS.search(call): yield 'checks', f'quest:{quest}/{step}' if step else f'quest:{quest}', {}
        else: yield 'checks', f'quest:{quest}', {'unknown': 'the action names the quest; what it does with it is not known'}
    for k, v in p.items():  # a save value under any other parameter name
        if 'GameData' not in k and k not in ('EventName', 'BootEventName') and isinstance(v, str) and '_' in v and g.keys.kind(v):
            yield 'checks', g.flag(v), {'unknown': f'named as {k}; whether the action reads or changes it is not known'}


# ---- logic modules and other node graphs

class Module:
    """One node graph; turns the outputs of its nodes into conditions."""

    def __init__(self, g, name, graph, placed=None): self.g, self.name, self.nodes, self.graph, self.placed = g, name, graph['nodes'], graph, placed or {}

    @staticmethod
    def given(n, name): return next((p for p in [*n['inputs'], *n['params']] if p['name'] == name), None)

    def text(self, n, name):
        """The constant text of an input, or None with the reason."""
        p = self.given(n, name)
        if p is None: return None, 'no such input'
        if 'from' in p: return None, 'the name comes from another node'
        if 'blackboard' in p: return None, 'the name comes from the blackboard'
        return (p['value'], None) if p.get('value') else (None, 'the name is empty')

    def inputs(self, n, name, busy=()):
        """Conditions of everything connected to a bool input (its constant when nothing is)."""
        p = self.given(n, name)
        if p is None: return [{'unknown': f'no input {name}'}]
        if 'from' in p: return [{'unknown': 'value goes through an expression'} if 'expression' in s else self.output(s['node'], s['output'], busy) for s in p['from']]
        if 'blackboard' in p: return [{'state': 'blackboard ' + p['blackboard']}]
        if 'expression' in p: return [{'unknown': 'value goes through an expression'}]
        return [p.get('value')]

    def number(self, n, name):
        """(node of the graph, None) or (None, constant) for an int input, else None."""
        p = self.given(n, name)
        if not p or 'blackboard' in p or 'expression' in p or len(p.get('from', [])) > 1: return None
        if 'from' not in p: return None, p['value']
        s = self.nodes[p['from'][0]['node']]
        if s['name'] == 'HoldGameDataGetIntSimple' and 'expression' not in p['from'][0]:
            name, _ = self.text(s, 'GameDataNameInt')
            if name: return self.g.flag(name), None
        return None

    def output(self, i, name, busy=()):
        """The condition under which a bool output of node i is true."""
        if i in busy: return {'unknown': 'depends on itself'}
        n, busy = self.nodes[i], (*busy, i)
        c, kind = n['name'], n['type']
        if kind == 'module-input-bool': return {'input': n['params'][0]['value']} if n['params'] and n['params'][0].get('value') else {'unknown': 'input without a name'}
        if n['module']:
            inner = self.g.answer(c, name)
            if inner is None: return {'state': name, 'of': 'logic:' + c}
            return replaced(inner, lambda key: either(self.inputs(n, key, busy)))
        if c.startswith(('OperateAND', 'OperateOR')) and name in ('True', 'False'):
            r = (every if 'AND' in c else either)(self.inputs(n, 'BoolMulti', busy))
            # FixInputTrue and Pulse change how long the answer lasts, not which inputs it needs (from the names).
            extra = re.sub('Operate(AND|OR)', '', c)
            if extra: r = {'all': [r, {'unknown': f'timing: {extra}'}]}
            return r if name == 'True' else negate(r)
        if c == 'OperateInvertBool': return negate(either(self.inputs(n, 'Bool', busy)))
        if c == 'HoldGeneralDelayBool': return {'all': [either(self.inputs(n, 'Bool', busy)), {'unknown': 'timing: delayed'}]}
        if c == 'OperateCompareInt' and name in ('A_Bigger', 'A_Smaller', 'Equal'):
            a, b = self.number(n, 'Int_A'), self.number(n, 'Int_B')
            op = {'A_Bigger': '>', 'A_Smaller': '<', 'Equal': '=='}[name]
            if a and b and a[0] and b[0] is None: return leaf(a[0], op, b[1])
            if a and b and b[0] and a[0] is None: return leaf(b[0], {'>': '<', '<': '>', '==': '=='}[op], a[1])
            return {'unknown': 'comparison of values that are not both save values or constants'}
        r = self.known(n, name)
        if r is not None: return r
        thing = next((p['value'] for p in n['params'] if p['name'] == 'InstanceName' and p.get('value')), None)
        more = {'instance': thing} if thing else {}
        started = sorted(self.placed.get(thing, {}).get('events', ())) if c == 'ActorLogicEventRequestActor' else []
        if started: more['events'] = ['event:' + e for e in started]  # what this actor starts; its outputs say how that went
        sensor = self.given(n, 'SensorHitInfoMulti')
        if sensor and 'from' in sensor:
            who, _ = self.text(n, 'ActorName')
            more = {**({'who': who} if who else {}), 'areas': sorted({p['value'] for f in sensor['from'] for p in self.nodes[f['node']]['params'] if p['name'] == 'InstanceName' and p.get('value')})}
        state = self.given(n, 'EventQueryPlayerState')
        if state and 'from' not in state: more['value'] = state['value']
        return {'state': name, 'of': c, **more}

    def known(self, n, name):
        c = n['name']
        def on(key, make):
            text, why = self.text(n, key)
            return make(text) if text else {'unknown': why}
        index = self.given(n, 'GameDataArrayIndex') or self.given(n, 'GameDataIndex')
        index = index.get('value', -1) if index and 'from' not in index else -1
        if c == 'HoldGameDataGetBoolSimple': return on('GameDataNameBool', lambda t: indexed(leaf(self.g.flag(t)), index))
        if c == 'HoldGameDataGetBoolExpSimple': return on('GameDataNameBoolExp', lambda t: leaf(self.g.flag(t)))
        if re.fullmatch('(Seq)?QueryGetNonStructGameDataBool(Exp|IfItFailedGetNonStructGameDataBoolExp)?', c): return on('GameDataFullName', lambda t: indexed(leaf(self.g.flag(t)), index))
        if c == 'HoldGameDataHavePlayedEvent':
            r = on('EventName', lambda t: leaf('seen:' + t))
            return r if name == 'HavePlayed' or not isinstance(r, str) else negate(r)
        if c == 'HoldChallengeCurrentStepCheckOrder' and name in ('IsAfter', 'IsBefore', 'IsEqual'):
            step, why = self.text(n, 'ChallengeStepName')
            if not step: return {'unknown': why}
            return on('ChallengeName', lambda t: {'node': 'quest:' + stem(t), 'op': {'IsAfter': 'after', 'IsBefore': 'before', 'IsEqual': '=='}[name], 'value': step})
        if c == 'HoldGameDataEnumCheckOrder' and name in ('IsEqual', 'IsNotEqual'):
            value, why = self.text(n, 'EnumName')
            if not value: return {'unknown': why}
            r = on('GameDataNameEnum', lambda t: indexed(leaf(self.g.flag(t), '==', value), index))
            return r if name == 'IsEqual' or 'unknown' in r else negate(r)
        if re.search('IsPlayingMainEvent', c): return {'running': 'any main event'}
        return None

    # What a node does.

    def effects(self, n):
        """[(kind, target or None, details)] of a node, read from its class name and its named inputs."""
        c = n['name']
        if n['module']: yield 'calls', 'logic:' + c, {}; return
        for p in [*n['inputs'], *n['params']]:
            if p['type'] != 'string': continue
            k = p['name']
            is_data, is_event = 'GameData' in k and k != 'GameDataNameBoolExpTable', re.search('EventName$', k) is not None
            if not is_data and not is_event: continue
            if is_event and not re.search('HavePlayed|RequestEvent|EventRequestActor|ReserveBootEvent|EventTransition', c) or 'gister' in c: continue
            text, why = self.text(n, k)
            if text is None:
                if why == 'the name is empty': continue
                yield ('plays' if is_event and 'HavePlayed' not in c else 'sets' if is_data and self.writes(c) else 'checks'), None, {'unresolved': why}
                continue
            if is_event:
                if 'HavePlayed' in c: yield 'checks', 'seen:' + text, {}
                elif text in self.g.events: yield 'plays', 'event:' + text, {}
                continue
            if self.g.keys.kind(text) is None:
                yield ('sets' if self.writes(c) else 'checks'), None, {'unresolved': 'member of a struct chosen by another node' if self.given(n, 'ParentStruct') else 'no save value has this name', 'name': text}
                continue
            more = {}
            if self.writes(c):
                v = next((self.given(n, k) for k in ('Value', 'AddValue', 'SetValue', 'EventName', 'EnumName') if self.given(n, k)), None)
                if c.endswith('SetBoolTrue'): more['value'] = True
                elif c.endswith('SetBoolFalse'): more['value'] = False
                elif v is not None and v.get('value') is not None and not {'from', 'blackboard', 'expression'} & set(v): more['value'] = v['value']
                if 'Add' in c: more['how'] = 'add'
                if c.endswith('SetIntSum'): more['unknown'] = 'how the sum is made'
            yield ('sets' if self.writes(c) else 'checks'), self.g.flag(text), more
        if 'Challenge' in c and self.given(n, 'ChallengeName'):
            quest, why = self.text(n, 'ChallengeName')
            step, _ = self.text(n, 'StepName' if self.given(n, 'StepName') else 'ChallengeStepName')
            kind = 'sets' if 'SetStep' in c else 'checks'
            if quest: yield kind, f'quest:{stem(quest)}' + (f'/{step}' if step else ''), {}
            else: yield kind, None, {'unresolved': why}

    @staticmethod
    def writes(c): return re.search('Set|Add|Reset|Increment|Sum', re.sub('IsSet|Settle|Setting', '', c)) is not None and not re.search('Query(Get|Is)|HoldGameData|Exclude', c)


TRIGGERS = ('IsDrive', 'EventRequestTrigger')


def child_ways(m):
    """Which node runs after which, with the answer a branch needs."""
    def ways(i):
        out, n = [], m.nodes[i]
        links = [l for l in n['links'] if l['kind'] in ('child', 'state') and l['node'] is not None]
        labels = {l.get('label') for l in links if l['kind'] == 'child'}
        for l in links:
            taken = None
            if l['kind'] == 'child':
                if n['type'].startswith('select-'): taken = (i, json.dumps(l.get('case', 'default' if l.get('default') else l.get('label')), ensure_ascii=False))
                elif n['type'] == 'class' and len(labels) > 1: taken = (i, l['label'])
            out.append((l['node'], taken))
        return out
    cache = {}
    return lambda i: cache[i] if i in cache else cache.setdefault(i, ways(i))


def node_question(m, i, answers):
    n = m.nodes[i]
    if n['type'] == 'select-bool' and len(answers) == 1:
        c = either(m.inputs(n, 'Input'))
        return c if answers == {'"True"'} else negate(c)
    if n['type'] == 'class': return {'query': n['name'], 'is': sorted(answers)}
    return {'unknown': n['type'], 'is': sorted(answers)}


SAVED = ('flag:', 'seen:', 'quest:', 'expression:')


def about_story(c): return any(str(x.get('node', '')).startswith(SAVED) for x in leaves(c))


def logic(g, name, graph, placed, source=None):
    """Edges of one node graph. `placed` maps an instance name to the placed actors it stands for."""
    m, source = Module(g, name, graph, placed), source or 'logic:' + name
    ways, routes = child_ways(m), []
    for c in graph['commands']: routes.append(guards(ways, c['root']))
    for i, n in enumerate(m.nodes):
        if n['type'] != 'class': continue
        need = []
        for t in TRIGGERS:
            p = m.given(n, t)
            if p is not None: need.append(either(m.inputs(n, t)))
        met = [k for k in routes if i in k]
        if met:
            one = met[0]
            for k in met[1:]: one = {i: _meet(one[i], k[i])}  # needed whichever command runs it
            need += [node_question(m, q, a) for q, a in sorted(one[i].items()) if a != {t[1] for _, t in ways(q) if t}]
            if len(met) == 1:
                loose = open_branches(ways, met[0], i)
                if loose: need.append({'unknown': f'{len(loose)} more branches decide this, no single answer is needed'})
        for kind, target, more in m.effects(n):
            if kind == 'calls':
                given = {p['name']: either(m.inputs(n, p['name'])) for p in n['inputs'] if p['type'] == 'bool' and 'from' in p}
                given = {k: g.conditions.setdefault(json.dumps(v, ensure_ascii=False), len(g.conditions)) for k, v in given.items() if about_story(v)}
                g.add(source, kind, target, 'module', every(need) if need else None, **({'inputs': given} if given else {}))
            else: g.add(source, kind, target, n['name'], None if kind == 'checks' or not need else every(need), **more)
        instance = next((p['value'] for p in n['params'] if p['name'] == 'InstanceName'), None)
        if n['name'] == 'ActorLogicEventRequestActor':
            found = placed.get(instance, {})
            for e in sorted(found.get('events', ())): g.add(source, 'plays', 'event:' + e, n['name'], every(need) if need else None)
            if not found.get('events'): g.add(source, 'plays', None, n['name'], every(need) if need else None, unresolved='placed actor has no event name' if found else 'no placed actor found for this name', instance=instance)
        elif n['name'].startswith('ActorLogic'):
            for p in n['inputs']:
                if p['type'] != 'bool' or 'from' not in p: continue
                when = either(m.inputs(n, p['name']))
                if not about_story(when): continue
                for a in sorted(placed.get(instance, {}).get('actors', ())) or [None]:
                    g.add('object:' + a if a else source, 'requires', source if a else None, n['name'], when, input=p['name'], instance=instance, **({} if a else {'unresolved': 'no placed actor found for this name'}))


# ---- scenes: what the names in a logic module stand for

def placements(romfs):
    """Every placed actor by its id, and the groups that tie logic modules to them."""
    actors, groups = {}, []
    for f in romfs.files('Banc', '.bcett.byml.zs'):
        root = romfs.byml(f)
        for a in root.get('Actors') or []: actors[a.get('Hash')] = a
        groups += root.get('AiGroups') or []
    return actors, groups


def resolve_placements(actors, groups, modules):
    """Instance names per module. A module used inside another one is found through the caller's path."""
    out = collections.defaultdict(lambda: collections.defaultdict(lambda: {'actors': set(), 'events': set()}))
    def walk(module, prefix, by_path, inner, depth):
        graph = modules.get(module)
        if graph is None or depth > 8: return
        for n in graph['nodes']:
            instance = next((p['value'] for p in n['params'] if p['name'] == 'InstanceName'), None)
            if not instance: continue
            if n['module']:
                at = inner.get((prefix, instance))
                if at is not None: walk(n['name'], at, by_path, inner, depth + 1)
                continue
            a = actors.get(by_path.get(prefix + instance))
            if a is None: continue
            row = out[module][instance]
            row['actors'].add(a.get('Gyaml', ''))
            e = (a.get('Dynamic') or {}).get('RequestEventName')
            if e: row['events'].add(e)
    for group in groups:
        by_path, inner = {}, {}
        for r in group.get('References') or []:
            path = r.get('Path', '')
            if 'InstanceName' in r:
                here = path.rsplit('/', 1)[0] + '/' if '/' in path else ''
                outer = here[:-1].rsplit('/', 1)[0] + '/' if here.count('/') > 1 else ''
                inner[outer, r['InstanceName']] = here
            else: by_path[path] = r.get('Reference')
        walk(stem_logic(group.get('Logic', '')), '', by_path, inner, 0)
    return out


def stem_logic(path): return path.rsplit('/', 1)[-1].removesuffix('.ain')


# ---- tables

def load_events(romfs):
    """{event: how the game sets it up} from RSDB/EventSetting and the setting files it names."""
    folder = 'Event/EventSetting/'
    cache = {}
    def resolved(path):
        if path not in cache:
            own = romfs.byml(path)
            base = resolved(file_path(own['$parent'])) if own.get('$parent') else {}
            cache[path] = {**base, **{k: {**base.get(k, {}), **v} if isinstance(v, dict) else v for k, v in own.items() if k != '$parent'}}
        return cache[path]
    out = {}
    for row in romfs.byml(table(romfs, 'EventSetting')):
        setting = resolved(file_path(row['EventSettingComponentList'])) if row.get('EventSettingComponentList') else {}
        priority = (setting.get('Components') or {}).get('PrioritySetting')
        level = resolved(file_path(priority)) if priority else {}
        out[stem(row['__RowId'])] = {
            'chart': stem(row.get('FlowchartFileName')) or None, 'entry': row.get('EntryPointName') or None,
            'category': setting.get('Category'), 'setting': stem(row.get('EventSettingComponentList')) or None,
            'priority': stem(priority) if priority else None, 'subEvent': bool(level.get('IsSubEvent')),
            'movie': bool(row.get('MovieFileName')), 'timeline': bool(row.get('TimelineFileName') or row.get('SubTimelineNames'))}
    return out


def table(romfs, name):
    found = [f for f in romfs.files('RSDB') if f.startswith(f'RSDB/{name}.Product.')]
    if len(found) != 1: raise FormatError(f'expected one {name} table')
    return found[0]


def load_quests(romfs):
    return {stem(q['__RowId']): {'steps': [s['Name'] for s in q['Steps']],
                                 'forced': {s['Name']: s['ForceProgressGameData'] for s in q['Steps'] if s.get('ForceProgressGameData')},
                                 'depends': q.get('DependFlagName') or None} for q in romfs.byml(table(romfs, 'Challenge'))}


def load_flows(romfs):
    flows, copies, timelines, failed = {}, [], [], []
    for f in romfs.files('Event/EventFlow', '.bfevfl.zs'):
        name = f.rsplit('/', 1)[-1].removesuffix('.bfevfl.zs')
        if name.endswith('.110'): copies.append(name); continue
        try: found = evfl.flows(romfs.read(f))
        except FormatError as e: failed.append([f, str(e)]); continue
        if found: flows[name] = {**found[0], 'name': name}
        else: timelines.append(name)  # a timed cutscene; it holds no flag, quest or event names
    return flows, copies, timelines, failed


def load_graphs(romfs):
    """{module name: graph}, once per distinct file. Two files with one name and different content are kept apart."""
    out, seen, where, failed = {}, {}, {}, []
    for path, data in ainb.files(romfs):
        if path.startswith('AoC') or '_MQ' in path: continue
        if data in seen: continue
        seen[data] = path
        name = path.rsplit('/', 1)[-1].removesuffix('.ainb')
        try: graph = ainb.parse(data)
        except FormatError as e: failed.append([path, str(e)]); continue
        if name in out: name = f"{name}@{path.split('//')[0].rsplit('/', 1)[-1].split('.')[0]}"
        out[name], where[name] = graph, path.split('/')[0] if '//' not in path else 'Pack'
    return out, where, failed


def strings(x):
    if isinstance(x, str): yield x
    elif isinstance(x, dict):
        for v in x.values(): yield from strings(v)
    elif isinstance(x, list):
        for v in x: yield from strings(v)


def build(romfs, key_names=()):
    if 'GameData/GameDataList.Product.110.byml.zs' not in romfs.files('GameData', '.zs'): raise SystemExit('this is not a 1.1.1 copy')
    keys = Keys(romfs.byml('GameData/GameDataList.Product.110.byml.zs')['Data'])
    events, quests = load_events(romfs), load_quests(romfs)
    flows, copies, timelines, failed = load_flows(romfs)
    graphs, where, bad = load_graphs(romfs)
    actors, groups = placements(romfs)
    words = {s for f in flows.values() for e in f['events'] for s in strings(e.get('params', {}))} | {s for d in graphs.values() for n in d['nodes'] for p in [*n['inputs'], *n['params']] if isinstance(p.get('value'), str) for s in [p['value']]}
    words |= {s for a in actors.values() for s in strings(a.get('Dynamic') or {})} | {s for q in quests.values() for s in (*q['steps'], *q['forced'].values(), q['depends'] or '')}
    keys.offer(sorted(words), 'game file')
    keys.offer(sorted({'HavePlayedEvent.' + e for e in events} | {'Step_' + q for q in quests} | {'Complete', 'Ready'}), 'game file, with a known prefix')
    keys.offer(sorted(key_names), 'reference key list')
    g = Graph(keys, events, quests, {n: d for n, d in graphs.items() if where[n] == 'Logic'})
    charts(g, flows)
    placed = resolve_placements(actors, groups, {n: d for n, d in graphs.items() if where[n] == 'Logic'})
    for name in sorted(graphs): logic(g, name, graphs[name], placed.get(name, {}))
    for name, e in sorted(events.items()):
        flow = flows.get(e['chart'])
        if flow is None: continue
        entry, more = e['entry'], {}
        if entry is None and 'EntryPoint0' in flow['entries']: entry, more = 'EntryPoint0', {'inferred': 'the event names no entry point'}
        if entry in flow['entries']: g.add('event:' + name, 'calls', f"entry:{e['chart']}/{entry}", 'EventSetting', **more)
        else: g.add('event:' + name, 'calls', None, 'EventSetting', unresolved='the event names no entry point and the chart has no EntryPoint0')
    for name, q in sorted(quests.items()):
        for step, flag in q['forced'].items(): g.add(f'quest:{name}/{step}', 'requires', g.flag(flag), 'ForceProgressGameData')
        if q['depends']: g.add(f'quest:{name}', 'requires', g.flag(q['depends']), 'DependFlagName')
    named = collections.Counter()
    for a in actors.values():
        for k, v in (a.get('Dynamic') or {}).items():
            if isinstance(v, str) and k != 'RequestEventName' and re.search('Event', k) and v in events: named[a['Gyaml'], k, v] += 1
    for (actor, field, event), n in sorted(named.items()): g.add('object:' + actor, 'plays', 'event:' + event, field, placed=n)
    expressions = {keys.ref(h): expression(t, lambda x: g.flag(keys.ref(int(x))) if int(x) in keys.name else ('expression:' if int(x) in keys.expressions else 'flag:') + keys.ref(int(x)), lambda x: keys.members.get(int(x), f'0x{int(x):08x}')) for h, t in keys.expressions.items()}
    for name, c in sorted(expressions.items()):
        for node in sorted({str(x['node']) for x in leaves(c) if 'node' in x}): g.add('expression:' + name, 'requires', node, 'BoolExp')
    return g, {'events': events, 'quests': quests, 'flows': flows, 'copies': copies, 'timelines': timelines, 'failed': failed + bad, 'graphs': graphs, 'where': where, 'expressions': expressions, 'placed': placed, 'left_out': len(romfs.files('AoC1')) if (romfs.root / 'AoC1').is_dir() else 0}


# ---- output

KINDS = ('checks', 'sets', 'plays', 'calls', 'requires')


def publish(g, x):
    """The three files: tables, edges, conditions. Calls that lead to nothing in the graph are left out and counted."""
    rows = [(*json.loads(e), n) for e, n in g.edges.items()]
    useful, callers = {s for s, k, *_ in rows if k != 'calls'}, collections.defaultdict(set)
    for s, k, t, *_ in rows:
        if k == 'calls' and t: callers[t].add(s)
    todo = list(useful)
    while todo:
        for s in callers[todo.pop()] - useful: useful.add(s); todo.append(s)
    kept = sorted((r for r in rows if r[1] != 'calls' or r[2] is None or r[2] in useful), key=lambda r: json.dumps(r, sort_keys=True))
    texts = list(g.conditions)
    used = sorted({c for r in kept for c in ([r[4]['when']] if 'when' in r[4] else []) + list((r[4].get('inputs') or {}).values())}, key=lambda i: texts[i])
    number = {old: new for new, old in enumerate(used)}
    nodes = sorted({n for r in kept for n in (r[0], r[2]) if n})
    vias = sorted({r[3] for r in kept})
    at, via_at, edges = {n: i for i, n in enumerate(nodes)}, {v: i for i, v in enumerate(vias)}, []
    for s, k, t, v, more, n in kept:
        when = number[more.pop('when')] if 'when' in more else None
        if 'inputs' in more: more['inputs'] = {a: number[b] for a, b in more['inputs'].items()}
        if n > 1: more['times'] = n
        edges.append([at[s], KINDS.index(k), None if t is None else at[t], via_at[v], when, more])
    conditions = [json.loads(texts[i]) for i in used]
    flat = [l for c in conditions for l in leaves(c)]
    kinds = collections.Counter(f"{r[0].split(':')[0]} {r[1]} {r[2].split(':')[0] if r[2] else 'unresolved'}" for r in kept)
    missing_events = {r[2][6:] for r in kept if r[1] == 'plays' and r[2] and r[2][6:] not in g.events}
    known_steps = {f'quest:{q}/{s}' for q, v in g.quests.items() for s in (*v['steps'], 'Complete')} | {'quest:' + q for q in g.quests}
    entries = {f'entry:{f}/{e}' for f, v in x['flows'].items() for e in v['entries']}
    counts = {
        'edges': len(kept), 'edgesByKind': dict(sorted(kinds.items())), 'callsLeftOut': len(rows) - len(kept), 'nodes': len(nodes),
        'conditions': len(conditions), 'conditionsWithUnknownClause': sum(any('unknown' in l for l in leaves(c)) for c in conditions),
        'clauses': len(flat), 'unknownClauses': sum('unknown' in l for l in flat), 'unresolvedTargets': dict(sorted(collections.Counter(r[4]['unresolved'] for r in kept if 'unresolved' in r[4]).items())),
        'eventCharts': len(x['flows']), 'timelinesWithoutChart': len(x['timelines']), 'updateCopiesLeftOut': len(x['copies']), 'nodeGraphs': len(x['graphs']), 'filesNotRead': len(x['failed']),
        'expressions': len(x['expressions']), 'expressionsWithoutName': sum(k.startswith('0x') for k in x['expressions']),
        'entriesInCallLoops': loops((r[0], r[2]) for r in rows if r[1] == 'calls' and r[2] and r[0].startswith('entry:') and r[2].startswith('entry:')),
        'masterQuestFilesLeftOut': x['left_out']}
    references = {'eventsPlayedButNotDefined': sorted(missing_events), 'questStepsNotDefined': sorted({r[2] for r in kept if r[2] and r[2].startswith('quest:')} - known_steps),
                  'calledEntriesNotDefined': sorted({r[2] for r in kept if r[1] == 'calls' and r[2] and r[2].startswith('entry:')} - entries)}
    slim = lambda d: {k: v for k, v in d.items() if v not in (None, False, {}, [])}
    head = {'build': BUILD, 'confidence': 'likely'}
    return {
        'event-graph': {'doc': 'Events, quest steps and saved expressions of the game, with counts for the edges in event-graph-edges.json. Read docs/event-graph.md first.', **head,
                        'counts': counts, 'references': references, 'baseline': None, 'sources': SOURCES,
                        'events': {k: slim(v) for k, v in sorted(g.events.items())}, 'quests': {k: slim(v) for k, v in sorted(g.quests.items())}, 'expressions': x['expressions']},
        'event-graph-edges': {'doc': 'One edge per row: [from, kind, to, via, when, details]. from and to are places in nodes, kind in kinds, via in vias, when in the conditions of event-graph-conditions.json. A null target is explained by details.unresolved.', **head,
                              'kinds': list(KINDS), 'vias': vias, 'nodes': nodes, 'edges': edges},
        'event-graph-conditions': {'doc': 'Conditions used by event-graph-edges.json, by place. all, any and not nest; a node alone means it is true; unknown marks a clause that could not be read.', **head, 'conditions': conditions}}


def loops(pairs):
    """How many steps of a graph can reach themselves again."""
    after = collections.defaultdict(set)
    for a, b in pairs: after[a].add(b)
    n = 0
    for start in list(after):
        todo, seen = list(after[start]), set()
        while todo:
            i = todo.pop()
            if i in seen: continue
            seen.add(i)
            todo += after[i]
        n += start in seen
    return n


RAW = 'https://github.com/tustin2121/OoT26-docs/blob/4466f1a18c955d4e9af4e2b178c8b798f6464495/src/data/'
SOURCES = [
    {'citation': 73, 'project': 'tustin2121/OoT26-docs', 'path': 'src/data/1.0.0/event_index.json', 'permalink': RAW + '1.0.0/event_index.json', 'buildTag': '1.0.0', 'use': 'comparison only'},
    {'citation': 74, 'project': 'tustin2121/OoT26-docs', 'path': 'src/data/1.0.0/logic_rules.json', 'permalink': RAW + '1.0.0/logic_rules.json', 'buildTag': '1.0.0', 'use': 'comparison only'},
    {'citation': 78, 'project': 'tustin2121/OoT26-docs', 'path': 'src/data/global/event_priority.csv', 'permalink': RAW + 'global/event_priority.csv', 'buildTag': None, 'use': 'comparison only'}]


# ---- comparison with the public 1.0.0 tables

def compare(g, x, folder):
    import csv
    read = lambda n: json.loads((Path(folder) / n).read_text('utf-8'))
    index, rules = read('1.0.0/event_index.json'), read('1.0.0/logic_rules.json')
    rows = [(*json.loads(e), n) for e, n in g.edges.items()]
    chart = [r for r in rows if r[0].startswith('entry:') and r[2]]
    used = {r[2] for r in chart if r[1] in ('checks', 'sets')}
    steps, blank = set(), set()
    for f in x['flows'].values():
        for e in f['events']:
            p = e.get('params', {})
            if isinstance(p.get('ChallengeName'), str): (steps if p.get('StepName') else blank).add(f"{p['ChallengeName']}.{p.get('StepName') or ''}")
    played = {r[2][6:] for r in chart if r[1] == 'plays' and r[3] == 'EventTransition'}
    called = {r[2][6:].replace('/', '<', 1) + '>' for r in rows if r[1] == 'calls' and r[0].startswith('entry:') and r[2]}
    out = {
        'flags': {'theirs': len(index['flags']), 'found': sum(g.flag(n) in used for n in index['flags']), 'notFound': sorted(n for n in index['flags'] if g.flag(n) not in used),
                  'onlyHere': len({t for t in used if not t.startswith('quest:')} - {g.flag(n) for n in index['flags']})},
        'questSteps': {'theirs': len(index['challenge_steps']), 'found': len(set(index['challenge_steps']) & (steps | blank)), 'withoutStepName': len(set(index['challenge_steps']) & blank)},
        'cutscenes': {'theirs': len(index['cutscenes']), 'found': len(played & set(index['cutscenes'])), 'notFound': sorted(set(index['cutscenes']) - played), 'onlyHere': sorted(played - set(index['cutscenes']))},
        'calledEntries': {'theirs': len(index['subflow_callers']), 'found': len(called & set(index['subflow_callers'])), 'onlyHere': len(called - set(index['subflow_callers']))}}
    with open(Path(folder) / 'global/event_priority.csv', encoding='utf-8') as f: priorities = list(csv.DictReader(f))
    def same(r):
        e = g.events.get(r['event'])
        return e and e['category'] == r['category'] and e['subEvent'] == ('IsSubEvent' in r['priority_flags']) and ('SubEvent' if (e['priority'] or '').startswith('SubEvent') else e['priority'] or 'Default(code)') == r['priority']
    out['priorities'] = {'theirs': len(priorities), 'equal': sum(bool(same(r)) for r in priorities)}
    out['rules'] = compare_rules(g, x, rows, rules)
    return out


def compare_rules(g, x, rows, rules):
    linked = lambda p: p['type'] == 'bool' and 'from' in p
    inputs = [(p['name'], n['name'], n['type']) for name, d in x['graphs'].items() if x['where'][name] == 'Logic' for n in d['nodes'] for p in n['inputs'] if linked(p)]
    kinds = collections.Counter(r['kind'] for r in rules)
    ours, theirs, texts = collections.defaultdict(list), collections.defaultdict(list), [json.loads(c) for c in g.conditions]
    never = 0
    def names(c):
        if isinstance(c, list): return set().union(*map(names, c)) if c else set()
        if not isinstance(c, dict): return set()
        t = c.get('t', '').split(' ')
        if c.get('edit') and c['edit'][0] != 'EXP': return {c['edit'][0]}
        return {t[-3]} if t[-2:] == ['is', 'true'] and len(t) >= 3 else set()
    for source, kind, target, via, more, n in rows:
        if via not in ('TriggerGameDataSetBoolTrue', 'TriggerGameDataSetBoolFalse') or not target: continue
        when = texts[more['when']]
        if when is False: never += n; continue
        about = {('HavePlayedEvent.' if t[0] == 'seen' else 'Step_' if t[0] == 'quest' else '') + t[1] for l in leaves(when) if str(l.get('node', '')).startswith(SAVED) for t in [l['node'].split(':', 1)]}
        ours[source[6:], target, more['value']] += [sorted(about)] * n
    for r in rules:
        if r['kind'] == 'set' and len(r['effect'].split()) == 4: theirs[r['module'], g.flag(r['effect'].split()[1]), r['effect'].endswith('true')].append(sorted(names(r['cond'])))
    result = collections.Counter()
    for key in sorted(set(ours) | set(theirs), key=str):
        a, b = sorted(ours.get(key, [])), sorted(theirs.get(key, []))
        result['setsOnlyHere'] += max(0, len(a) - len(b)); result['setsOnlyTheirs'] += max(0, len(b) - len(a))
        for y in list(a):  # equal pairs first
            if y in b: a.remove(y); b.remove(y); result['sameNamesInCondition'] += 1
        for y, z in zip(a, b):
            y, z = set(y), set(z)
            result['sameNamesInCondition' if y == z else 'moreNamesHere' if y > z else 'moreNamesTheirs' if z > y else 'differentNames'] += 1
    return {'theirs': len(rules), 'theirsByKind': dict(sorted(kinds.items())),
            'here': {'setsThatCanHappen': sum(map(len, ours.values())), 'setsNothingTriggers': never,
                     'eventTriggersConnected': sum(p == 'EventRequestTrigger' for p, _, _ in inputs), 'actorCreateOrDeleteConnected': sum(p in ('Logic_Create', 'Logic_Delete') for p, _, _ in inputs)},
            'setRules': dict(sorted(result.items()))}


# ---- command line

def write(path, value):
    """One line per row, so changes stay readable."""
    big = {'events', 'quests', 'expressions', 'nodes', 'edges', 'conditions'}
    line = lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':'))
    parts = []
    for k, v in value.items():
        if k in big and isinstance(v, dict) and k != 'counts': parts.append(f'{json.dumps(k)}:{{\n' + ',\n'.join(f'{json.dumps(a, ensure_ascii=False)}:{line(b)}' for a, b in v.items()) + '\n}')
        elif k in big and isinstance(v, list): parts.append(f'{json.dumps(k)}:[\n' + ',\n'.join(map(line, v)) + '\n]')
        else: parts.append(f'{json.dumps(k)}:{json.dumps(v, ensure_ascii=False, indent=1)}')
    Path(path).write_text('{\n' + ',\n'.join(parts) + '\n}\n', encoding='utf-8', newline='\n')


def show(folder, name):
    """Every edge of one node, with its condition in full."""
    read = lambda n: json.loads((Path(folder) / f'{n}.json').read_text('utf-8'))
    e, c = read('event-graph-edges'), read('event-graph-conditions')['conditions']
    if name not in e['nodes']: raise SystemExit(f'no node {name}; similar: ' + ', '.join([n for n in e['nodes'] if name.split(':')[-1].lower() in n.lower()][:8]))
    i = e['nodes'].index(name)
    for a, k, b, via, when, more in e['edges']:
        if i not in (a, b): continue
        row = {'from': e['nodes'][a], 'kind': e['kinds'][k], 'to': None if b is None else e['nodes'][b], 'via': e['vias'][via], **more}
        if when is not None: row['when'] = c[when]
        if 'inputs' in row: row['inputs'] = {p: c[q] for p, q in row['inputs'].items()}
        print(json.dumps(row, ensure_ascii=False))


def main(argv=None):
    p = argparse.ArgumentParser(description='Build or read the event graph.')
    p.add_argument('--romfs')
    p.add_argument('--baseline', help='folder src/data of tustin2121/OoT26-docs')
    p.add_argument('--keys', default=str(ROOT / 'data'), help='data folder of this reference, for key names')
    p.add_argument('--out', default=str(ROOT / 'data'))
    p.add_argument('--show', metavar='NODE')
    a = p.parse_args(argv)
    if a.show: return show(a.out, a.show)
    names = set()
    def named(v):
        if isinstance(v, dict):
            if isinstance(v.get('name'), str) and 'hash' in v: names.add(v['name'])
            v = list(v.values())
        if isinstance(v, list):
            if len(v) > 1 and isinstance(v[0], str) and re.fullmatch('0x[0-9A-Fa-f]{8}', v[0]) and isinstance(v[1], str): names.add(v[1])
            for x in v: named(x)
    for f in [*sorted((Path(a.keys) / 'keys').glob('*.json')), *sorted(Path(a.keys).glob('key-name-recovery*.json'))]: named(json.loads(f.read_text('utf-8')))
    g, x = build(romfs_from(a.romfs), names)
    if x['failed']: raise SystemExit(f"{len(x['failed'])} files could not be read: {x['failed'][:3]}")
    out = publish(g, x)
    out['event-graph']['baseline'] = compare(g, x, a.baseline) if a.baseline else None
    for name, value in out.items(): write(Path(a.out) / f'{name}.json', value)
    print(json.dumps({'counts': out['event-graph']['counts'], 'baseline': out['event-graph']['baseline']}, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
