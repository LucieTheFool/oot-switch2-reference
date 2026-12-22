"""NPC schedules, dialogue choices and quest outcomes, from your own local copy of the game's data files.

  python tools/build_npc_quests.py --romfs <folder> --extract <folder with actors.json> [--community <locations.json>]

Writes data/npc-quests.json (who, where, when, quests) and data/npc-quests-choices.json (dialogue choices).
Static files only. Message labels are published, message text is never read. See docs/npc-quests.md.
"""
import argparse, collections, itertools, json, re
from pathlib import Path

import build_event_graph as graph
import evfl
from build_event_graph import evaluate, every, guards, leaves, negate, stem
from romfs import Params, romfs_from
from romfs_extract import REPO, murmur3, require_build, scene_files
from world_common import BUILD_ID, is_mq, r3, write

FOLDER, PACK = 'Component/AIScheduleParam', 'Pack/AIScheduleParam.pack.zs'
# Each word is a whole string in the game's code module and hashes exactly to the stored number.
WORDS = ['Always', 'Noon', 'Night', 'Free', 'Wander1', 'GoBackHome', 'Sleep1', *(f'Action{i}' for i in range(1, 11))]
NAMES = {murmur3(w): w for w in WORDS}
ENTRY_KINDS = {'OnPlayerTalk': 'talk', 'OnNearPlayer': 'near', 'OnActorGathering': 'gather', 'OnStepStart': 'stepStart', 'EachFrame': 'eachFrame', 'ChasePlayer': 'chase'}


def named(h): return None if h is None else NAMES.get(h, f'0x{h:08x}')


# ---- schedules

def clock(slot):
    """'HH:MM' or None. A missing hour stays unknown; missing minutes beside a given hour are the full hour."""
    return f"{slot['StartTime']:02d}:{slot.get('StartTime_Minutes', 0):02d}" if 'StartTime' in slot else None


def block(b):
    """One set of actions and conversations of a schedule. A list the file does not have is None, not empty."""
    out = {'slots': None if b.get('ActionSchedule') is None else [
        {'from': clock(s), 'division': named(s.get('ActionTimeDivision')), 'action': named(s.get('ActionType'))} for s in b['ActionSchedule']]}
    events = {}
    for e in b.get('EventEntry') or []:
        kind = ENTRY_KINDS.get(e.get('$type', '').rsplit('__', 1)[-1], 'other')
        found = [stem(v) for k, v in sorted(e.items()) if k.endswith('EventName') and isinstance(v, str) and v]
        events.setdefault(kind, []).extend(found or [None])
    return {**out, 'events': events}


def schedule(params):
    out = {'default': block(params.get('DefaultSchedule') or {}), 'conditional': []}
    for c in params.get('ConditionalSchedule') or []:
        out['conditional'].append({'flag': c.get('ConditionFlag') or None, 'mustBe': not c.get('IsReverseCondition', False), **block(c)})
    return out


def schedule_kind(s):
    """timed: some block has two or more start times. conditional: changes with flags only. fixed: one block.

    talkOnly: conversations but no action. empty: neither."""
    blocks = [s['default'], *s['conditional']]
    if any(len({x['from'] for x in b['slots'] or [] if x['from']}) > 1 for b in blocks): return 'timed'
    if not any(b['slots'] for b in blocks): return 'talkOnly' if any(b['events'] for b in blocks) else 'empty'
    return 'conditional' if s['conditional'] else 'fixed'


def load_schedules(romfs):
    pack = romfs.pack(PACK)
    files = {**{f: romfs.read(f) for f in romfs.files(FOLDER)}, **pack}
    params, out = Params(files), {}
    for f in sorted(files):
        got = params.resolved(f)
        if got is None: raise ValueError(f'a parent of {f} is missing')
        chain = params.chain(f)
        out[stem(f)] = {'source': 'pack' if f in pack else 'folder', 'parent': stem(chain[1]) if len(chain) > 1 else None, **schedule(got)}
    return out


# ---- the order of conditions inside a schedule

def order_test(schedules, expressions, quests, limit=20000):
    """Compare every two conditions of a schedule over all states of what they ask about.

    If the first condition that holds were used, a narrower one placed after a wider one could never be used, and the
    other way round. Counts which of the two the files avoid.
    """
    def condition(b):
        c = f"seen:{b['flag'][16:]}" if b['flag'].startswith('HavePlayedEvent.') else expressions.get(b['flag'], 'flag:' + b['flag'])
        return c if b['mustBe'] else negate(c)
    def about(c): return {x['node'] for x in leaves(c) if 'node' in x}
    def test(c, state):
        def know(l):
            node, op, v = (l, '==', True) if isinstance(l, str) else (l.get('node'), l.get('op'), l.get('value'))
            if node not in state or 'index' in (l if isinstance(l, dict) else {}): return None
            x = state[node]
            if node.startswith('quest:'):
                steps = ['NotReady', *quests[node[6:]]]
                if v not in steps: return None
                x, v = steps.index(x), steps.index(v)
            elif not isinstance(v, bool): return None
            return {'==': x == v, '<': x < v, '>=': x >= v, '>': x > v}.get(op)
        return evaluate(c, know)
    counts, examples = collections.Counter(), collections.defaultdict(list)
    for name, s in sorted(schedules.items()):
        blocks = [(i, condition(b)) for i, b in enumerate(s['conditional']) if b['flag']]
        for (i, a), (j, b) in itertools.combinations(blocks, 2):
            nodes = sorted(about(a) | about(b))
            values = [['NotReady', *quests.get(n[6:], [])] if n.startswith('quest:') else [False, True] for n in nodes]
            size = 1
            for v in values: size *= len(v)
            if size > limit: counts['notTested'] += 1; continue
            seen = {(test(a, st), test(b, st)) for st in (dict(zip(nodes, v)) for v in itertools.product(*values))}
            if any(None in x for x in seen): kind = 'notTested'
            elif (True, True) not in seen: kind = 'neverBoth'
            elif (True, False) not in seen and (False, True) not in seen: kind = 'sameCondition'
            elif (False, True) not in seen: kind = 'laterIsNarrower'
            elif (True, False) not in seen: kind = 'earlierIsNarrower'
            else: kind = 'overlap'
            counts[kind] += 1
            if kind in ('laterIsNarrower', 'earlierIsNarrower', 'sameCondition'): examples[kind].append({'schedule': name, 'earlier': i, 'later': j})
    return {'counts': dict(sorted(counts.items())), 'pairs': dict(sorted(examples.items()))}


# ---- placements

def age_of(scene):
    m = re.search(r'_(Child|Adult)(_Alternative)?_(Static|Dynamic)$', scene)
    return (m[1].lower(), bool(m[2])) if m else (None, False)


def placed_npcs(scenes, wanted):
    rows, excluded = [], 0
    for scene, root in scenes:
        if is_mq(scene): excluded += 1; continue
        by_id = {a.get('Hash'): a for a in root.get('Actors') or []}
        logic = collections.defaultdict(list)
        for g in root.get('AiGroups') or []:
            for x in g.get('References') or []: logic[x.get('Reference')].append(g.get('Logic', '').rsplit('/', 1)[-1].split('.')[0])
        for a in by_id.values():
            if not wanted(a.get('Gyaml', '')): continue
            age, alternative = age_of(scene)
            anchors = collections.Counter(by_id[l['Dst']]['Gyaml'].removeprefix('Anchor') for l in a.get('Links') or []
                                          if by_id.get(l.get('Dst'), {}).get('Gyaml', '').startswith('Anchor'))
            p = a.get('Presence') or {}
            row = {'id': str(a['Hash']), 'scene': scene, 'age': age, 'pos': r3(a.get('Translate') or [0, 0, 0]), 'anchors': dict(sorted(anchors.items()))}
            if alternative: row['alternative'] = True
            if p.get('FlagName'): row['presence'] = {'flag': p['FlagName'], 'mustBe': not p.get('IsNegation', False)}
            if logic[a['Hash']]: row['logic'] = sorted(set(logic[a['Hash']]))
            rows.append((a['Gyaml'], row))
    return sorted(rows, key=lambda x: (x[0], x[1]['scene'], int(x[1]['id']))), excluded


def missing_anchors(s, anchors):
    """Actions a schedule uses that have no linked anchor of that name in this placement."""
    used = {x['action'] for b in (s['default'], *s['conditional']) for x in b['slots'] or [] if x['action'] and re.match(r'Action\d', x['action'])}
    return sorted(used - set(anchors), key=lambda a: int(a[6:]))


# ---- what a chart gives, takes and starts

def own_effects(e):
    """[(kind, target, amount)] of one chart step: items, rupees and quest steps. A target may be {'argument': name}."""
    if e['type'] != 'action': return []
    p, call = e['params'], e['call']
    if call == 'EventTriggerAddOrRemovePouchContent' and p.get('Actor'): return [('item', p['Actor'], p.get('Num'))]
    if call == 'EventTriggerPushToEmptyBottle': return [('bottle', p.get('Item'), 1)]
    if call == 'EventTriggerIncreaseRupee': return [('rupees', None, p.get('Value'))]
    if call == 'EventTriggerAddGameDataIntToRupee': return [('rupees', None, None)]
    if p.get('ChallengeName') and 'Challenge' in call and 'Query' not in call and ('Progress' in call or 'Rollback' in call):
        if isinstance(p['ChallengeName'], str) and isinstance(p.get('StepName', p.get('ChallengeStep')), str):
            step = p.get('StepName', p.get('ChallengeStep'))
            return [('questBack' if 'Rollback' in call else 'quest', f"{stem(p['ChallengeName'])}/{step}", None)]
    if call == 'EventTransition' and isinstance(p.get('EventName'), str) and p['EventName']: return [('plays', stem(p['EventName']), None)]
    return []


def freeze(x): return ('argument', x['argument']) if isinstance(x, dict) and 'argument' in x else x


def filled(effect, params):
    """A called entry's effect with the caller's arguments put in. An argument the caller does not give stays open."""
    def put(v):
        if isinstance(v, tuple) and v[0] == 'argument' and params.get(v[1]) not in (None, ''): return freeze(params[v[1]])
        return v
    return effect[0], put(effect[1]), put(effect[2])


class Charts:
    """Effects of every entry point, followed through the entry points it calls."""

    def __init__(self, flows):
        self.flows, self.reach = flows, {n: evfl.reach(f) for n, f in flows.items()}
        self.effects = collections.defaultdict(set)
        calls = []
        for name, f in flows.items():
            for i, at in self.reach[name].items():
                e = f['events'][i]
                for entry in at:
                    self.effects[name, entry] |= {(k, freeze(t), freeze(n)) for k, t, n in own_effects(e)}
                    if e['type'] in ('subflow', 'callswitch'): calls.append(((name, entry), (e['flow'] or name, e['entry']), e['params']))
        self.calls = collections.defaultdict(set)
        for a, b, _ in calls: self.calls[a].add(b)
        changed = True
        while changed:
            changed = False
            for a, b, params in calls:
                new = {filled(x, params) for x in self.effects.get(b, ())} - self.effects[a]
                if new: self.effects[a] |= new; changed = True

    def of_step(self, name, i):
        """[(effect, called entry or None)] of one step, including what the entry point it calls does."""
        e = self.flows[name]['events'][i]
        out = [((k, freeze(t), freeze(n)), None) for k, t, n in own_effects(e)]
        if e['type'] in ('subflow', 'callswitch'):
            to = (e['flow'] or name, e['entry'])
            out += [(filled(x, e['params']), '/'.join(to)) for x in sorted(self.effects.get(to, ()), key=repr)]
        return out

    def all_called(self, entry):
        seen, todo = set(), [entry]
        while todo:
            x = todo.pop()
            if x in seen: continue
            seen.add(x); todo += self.calls.get(x, ())
        return seen


ACTOR_NAMES = {}  # {hash: actor}; a few steps name an item by the hash of its actor


def shown(effect, via=None, need=None):
    kind, target, amount = effect
    out = {'do': kind}
    if isinstance(target, int):
        name = ACTOR_NAMES.get(target % 2 ** 32)
        if name is None: out['what'] = None; out['unknown'] = f'the file gives the number {target} here, not a name'
        target = name
    for k, v in (('what', target), ('amount', amount)):
        if isinstance(v, tuple): out[k] = None; out['unknown'] = f'comes from the caller ({v[1]})'
        elif v is not None: out[k] = v
    if kind == 'rupees' and 'amount' not in out: out['amount'] = None; out.setdefault('unknown', 'the amount is a save value or comes from the caller')
    if via: out['via'] = via
    if need: out['when'] = need
    return out


# ---- choices

CHOICE = re.compile(r'EventQueryTalkChoice(\d)$')


def before(flow, i, wanted, stop):
    """Nearest earlier steps that match `wanted`, on every way back from step i that does not pass `stop`."""
    back = collections.defaultdict(set)
    for j, e in enumerate(flow['events']):
        for t in evfl.targets(e): back[t].add(j)
    out, seen, todo = [], {i}, list(back[i])
    while todo:
        j = todo.pop()
        if j in seen: continue
        seen.add(j)
        if wanted(flow['events'][j]): out.append(j); continue
        if not stop(flow['events'][j]): todo += back[j]
    return sorted(out)


def is_choice(e): return bool(CHOICE.match(e.get('call') or ''))


def needs(g, flow, known):
    """The questions with a needed answer as conditions. A dialogue choice also says which step of the chart asks it."""
    out = []
    for q, a in sorted(known.items()):
        e = flow['events'][q]
        if len(a) > 1 and a == {v for v, _ in e['cases']}: continue
        c = graph.chart_question(g, flow, q, a)
        if isinstance(c, dict) and 'query' in c:
            asked = {k: v for k, v in e['params'].items() if 'GameData' not in k and isinstance(v, (str, int)) and v not in ('', False) and k != 'Value'}
            c = {**c, **({'asks': asked} if asked else {}), **({'value': e['params']['Value']} if isinstance(e['params'].get('Value'), (int, str)) else {})}
        out.append({**c, 'step': q} if is_choice(e) else c)
    return out


def choices(g, charts, name):
    """Every dialogue choice of one chart, with what each answer leads to."""
    flow = charts.flows[name]
    ways, out = graph.chart_ways(flow), []
    for i in sorted(charts.reach[name]):
        e = flow['events'][i]
        if not is_choice(e): continue
        talks = [flow['events'][t]['params'].get('MessageId') for t in before(flow, i, lambda x: bool(x.get('params', {}).get('MessageId')), is_choice)]
        messages = sorted({m for m in talks if isinstance(m, str)})
        hides = collections.defaultdict(list)
        for x in before(flow, i, lambda x: 'ExcludeNextTalkChoice' in (x.get('call') or ''), is_choice):
            p = flow['events'][x]['params']
            for k in range(1, 6):
                flag = p.get(f'ChoiceExcludeGameData{k}')
                if not flag: continue
                h = {'flag': flag if isinstance(flag, str) else None, 'hiddenWhen': not p.get(f'IsInvertGameData{k}', False)}
                if not isinstance(flag, str): h['unknown'] = f"comes from the caller ({flag.get('argument')})"
                if h not in hides[k - 1]: hides[k - 1].append(h)
        # The way ends when the same question is asked again, or "no" would seem to give what "yes" gives.
        onward = lambda j: [] if j == i else ways(j)
        answers = []
        for value, to in e['cases']:
            found, known = [], guards(onward, to) if to != evfl.NONE and to != i else {}
            for j in sorted(known):
                if j == i: continue
                need = needs(g, flow, known[j])
                rows = [shown(x, via, every(need) if need else None) for x, via in charts.of_step(name, j)]
                for kind, node, more in graph.chart_edges(g, name, flow['events'][j]):
                    if kind == 'sets' and isinstance(node, str) and node.startswith(('flag:', 'seen:')):
                        rows.append({'do': 'set', 'what': node, 'value': more.get('value'), **({'when': every(need)} if need else {})})
                found += [r for r in rows if r not in found]
            a = {'answer': value, 'effects': found}
            if to == evfl.NONE: a['ends'] = True
            if value in hides: a['hidden'] = hides[value]
            answers.append(a)
        listed = {v for v, _ in e['cases']}
        out.append({'chart': name, 'step': i, 'entries': charts.reach[name][i], 'options': int(CHOICE.match(e['call']).group(1)), 'messages': messages, **({} if messages else {'unknown': 'the message label comes from the caller' if talks else 'no step with a message label was found before the question'}),
                    'answers': answers, 'unlistedAnswers': sorted(set(range(int(CHOICE.match(e['call']).group(1)))) - listed)})
    return out


# ---- quests

def follows(flow):
    """{step: steps that can come after it}."""
    out = {}
    for i in range(len(flow['events'])):
        seen, todo = set(), list(evfl.targets(flow['events'][i]))
        while todo:
            j = todo.pop()
            if j in seen: continue
            seen.add(j); todo += evfl.targets(flow['events'][j])
        out[i] = seen
    return out


def quest_moves(g, charts):
    """{(quest, step): [where a chart moves the quest there, under what conditions, and what is handed over on the same way]}"""
    out = collections.defaultdict(list)
    for name, flow in sorted(charts.flows.items()):
        steps = {i: own_effects(flow['events'][i]) for i in charts.reach[name]}
        moves = [(i, k, t) for i, es in sorted(steps.items()) for k, t, _ in es if k in ('quest', 'questBack')]
        if not moves: continue
        after, ways = follows(flow), graph.chart_ways(flow)
        for i, kind, target in moves:
            goods = [shown(x, via) for j in sorted(charts.reach[name]) if i in after[j] or j in after[i] for x, via in charts.of_step(name, j) if x[0] in ('item', 'bottle', 'rupees')]
            for entry in charts.reach[name][i]:
                known = guards(ways, flow['entries'][entry]).get(i, {})
                need = needs(g, flow, known)
                row = {'by': f'entry:{name}/{entry}', 'how': 'back' if kind == 'questBack' else 'forward'}
                if need: row['when'] = every(need)
                if goods: row['sameWay'] = [x for n, x in enumerate(goods) if x not in goods[:n]]
                if row not in out[target]: out[target].append(row)
    return out


def asks_choice(c): return any(CHOICE.match(str(x.get('query', ''))) for x in leaves(c)) if c else False


def quest_rows(table, moves, edges):
    """One record per quest. `edges` are the published event graph's (source, how, when) rows that move a quest, for steps no chart sets."""
    out = []
    for q in table:
        name, steps = stem(q['__RowId']), []
        for s in q['Steps']:
            key = f"{name}/{s['Name']}"
            found = moves.get(key, [])
            other = [x for x in edges.get(key, []) if not x['by'].startswith('entry:')]
            row = {'step': s['Name'], 'movedBy': [*found, *other]}
            if s.get('ForceProgressGameData'): row['forcedBy'] = s['ForceProgressGameData']
            if s.get('Participants'):
                row['schedules'] = [{'actor': stem(p['ActorName']), 'schedule': stem(p['Schedule']) or None, **({'instance': p['InstanceName']} if p.get('InstanceName') else {})} for p in s['Participants']]
            if not row['movedBy'] and not s.get('ForceProgressGameData'):
                row['unknown'] = 'no chart, logic module or forcing flag that reaches this step was found' + ('; it is the first step' if s is q['Steps'][0] else '')
            steps.append(row)
        # The end of a quest is a step value of its own that the game's step list leaves out.
        listed = {s['step'] for s in steps}
        for key in sorted({k for k in (*moves, *edges) if k.startswith(name + '/') and k[len(name) + 1:] not in listed}):
            steps.append({'step': key[len(name) + 1:], 'notInStepList': True, 'movedBy': [*moves.get(key, []), *(x for x in edges.get(key, []) if not x['by'].startswith('entry:'))]})
        end = next((s['movedBy'] for s in steps if s['step'] == 'Complete'), [])
        out.append({'quest': name, 'inLog': q.get('IsListAdventureLog'), 'countsForCompletion': q.get('IsCompleteTarget'), 'needsFlag': q.get('DependFlagName') or None,
                    'steps': steps, 'waysToComplete': len(end), 'choiceDecides': sorted({s['step'] for s in steps for m in s['movedBy'] if asks_choice(m.get('when'))}),
                    **({'movedToUnknownStep': [x['by'] for x in edges[name]]} if edges.get(name) else {}),
                    'canGoBack': sorted({s['step'] for s in steps for m in s['movedBy'] if m.get('how') == 'back'})})
    return out


def graph_edges(folder):
    """The published event graph's rows that move a quest: {quest/step: [{by, how, when}]}, and what each placed actor's logic asks."""
    e = json.loads((folder / 'event-graph-edges.json').read_text(encoding='utf-8'))
    c = json.loads((folder / 'event-graph-conditions.json').read_text(encoding='utf-8'))['conditions']
    moves, logic = collections.defaultdict(list), collections.defaultdict(list)
    for a, k, b, via, when, more in e['edges']:
        source, kind = e['nodes'][a], e['kinds'][k]
        more = more or {}
        if kind == 'sets' and b is not None and e['nodes'][b].startswith('quest:'):  # without a step: the module picks it while running
            row = {'by': source, 'how': more.get('how') or 'set', **({} if when is None else {'when': c[when]})}
            if row not in moves[e['nodes'][b][6:]]: moves[e['nodes'][b][6:]].append(row)
        elif kind == 'requires' and source.startswith('object:') and b is not None and when is not None:
            row = {'module': e['nodes'][b].removeprefix('logic:').split('.')[0], 'input': more.get('input'), 'instance': more.get('instance'), 'when': c[when]}
            if row not in logic[source[7:]]: logic[source[7:]].append(row)
    return moves, logic


# ---- everything together

def presence_class(placements, has_schedule, kind):
    """scheduled, staticOnly (placed; no schedule or one without an action), scheduleOnly (never placed) or neither."""
    if has_schedule and kind not in ('empty', 'talkOnly'): return 'scheduled' if placements else 'scheduleOnly'
    return 'staticOnly' if placements else 'neither'


def compare_locations(rows, ids):
    """Do the ids of a community location list fall on NPC placements? They cover chests, tokens and the like."""
    theirs = {r['hash'] for x in rows for r in x.get('refs', []) if r.get('hash')}
    return {'rows': len(rows), 'ids': len(theirs), 'onNpcPlacements': len(theirs & ids), 'kinds': dict(sorted(collections.Counter(x['kind'] for x in rows).items()))}


def build(romfs, actors, folder, community=None):
    ACTOR_NAMES.update({murmur3(a): a for a in actors})
    schedules = load_schedules(romfs)
    events, quests = graph.load_events(romfs), graph.load_quests(romfs)
    flows, *_, failed = graph.load_flows(romfs)
    if failed: raise ValueError(f'{len(failed)} event charts could not be read')
    keys = graph.Keys(romfs.byml('GameData/GameDataList.Product.110.byml.zs')['Data'])
    g, charts = graph.Graph(keys, events, quests), Charts(flows)
    expressions = json.loads((folder / 'event-graph.json').read_text(encoding='utf-8'))['expressions']
    moves, logic = graph_edges(folder)

    of_actor = {n: stem(a['components'].get('AIScheduleRef')) or None for n, a in actors.items()}
    parents = {p for a in actors.values() for p in a['parents']}
    wanted = {n for n in actors if n.startswith('Npc_') or of_actor[n]}
    rows, excluded = placed_npcs(scene_files(romfs), wanted.__contains__)
    where = collections.defaultdict(list)
    for actor, row in rows: where[actor].append(row)
    in_charts = collections.Counter(n for f in flows.values() for n in {(a.get('name') if isinstance(a, dict) else a) for a in f['actors']})
    table = quest_rows(romfs.byml(graph.table(romfs, 'Challenge')), quest_moves(g, charts), moves)
    in_quest = collections.defaultdict(set)
    for q in table:
        for s in q['steps']:
            for p in s.get('schedules', ()): in_quest[p['actor']].add(f"{q['quest']}/{s['step']}")

    found = [c for name in sorted(flows) for c in choices(g, charts, name)]
    for n, c in enumerate(found): c['id'] = n
    by_entry = collections.defaultdict(list)
    for c in found:
        for entry in c['entries']: by_entry[c['chart'], entry].append(c['id'])
    def choices_of(names):
        """Choices that conversations of this name can reach, also through the entry points they call."""
        out = set()
        for e in names:
            x = events.get(e)
            if not x or not x['chart']: continue
            entry = x['entry'] or 'EntryPoint0'
            for y in charts.all_called((x['chart'], entry)): out |= {i for i in by_entry.get(y, ()) if y[0] not in SHARED}
        return sorted(out)

    npcs = []
    for n in sorted(wanted):
        s = schedules.get(of_actor[n]) if of_actor[n] else None
        kind = schedule_kind(s) if s else None
        swaps = sorted({p['schedule'] for q in table for st in q['steps'] for p in st.get('schedules', ()) if p['actor'] == n and p['schedule']})
        talks = {e for x in [s, *(schedules[w] for w in swaps if w in schedules)] if x for b in (x['default'], *x['conditional']) for es in b['events'].values() for e in es if e}
        row = {'actor': n, 'files': presence_class(where[n], s is not None, kind), 'schedule': of_actor[n], 'scheduleKind': kind, 'isTemplate': n in parents, 'placements': where[n]}
        for p in where[n]:
            if s and (gone := missing_anchors(s, p['anchors'])): p['actionsWithoutAnchor'] = gone
        if logic.get(n): row['logicConditions'] = logic[n]
        if in_quest[n]: row['questSteps'] = sorted(in_quest[n])
        if got := choices_of(talks): row['choices'] = got
        if in_charts[n]: row['eventCharts'] = in_charts[n]
        npcs.append(row)

    people = [n for n in npcs if n['actor'].startswith('Npc_')]
    used = {n['schedule'] for n in npcs} | {p['schedule'] for q in table for s in q['steps'] for p in s.get('schedules', ())}
    blocks = [b for s in schedules.values() for b in (s['default'], *s['conditional'])]
    all_events = [e for b in blocks for es in b['events'].values() for e in es]
    counts = {
        'schedules': {'inFolder': sum(s['source'] == 'folder' for s in schedules.values()), 'inPack': sum(s['source'] == 'pack' for s in schedules.values()),
                      'usedByActor': len({n['schedule'] for n in npcs if n['schedule']}), 'usedByQuestStep': len({p['schedule'] for q in table for s in q['steps'] for p in s.get('schedules', ())} - {None}),
                      'usedByNeither': sorted(set(schedules) - used), 'kinds': dict(sorted(collections.Counter(schedule_kind(s) for s in schedules.values()).items()))},
        'npcActors': {'all': len(people), 'templates': sum(n['isTemplate'] for n in people), 'files': dict(sorted(collections.Counter(n['files'] for n in people).items())),
                      'scheduleKinds': dict(sorted(collections.Counter(n['scheduleKind'] or 'none' for n in people).items()))},
        'otherActorsWithSchedule': len(npcs) - len(people),
        'npcPlacements': {'all': sum(len(n['placements']) for n in people), 'age': dict(sorted(collections.Counter(p['age'] or 'unknown' for n in people for p in n['placements']).items())),
                          'alternative': sum('alternative' in p for n in people for p in n['placements']), 'withPresenceFlag': sum('presence' in p for n in people for p in n['placements'])},
        'eventsNamed': {'all': len(set(filter(None, all_events))), 'notDefined': sorted({e for e in all_events if e and e not in events}), 'withoutName': all_events.count(None)},
        'choices': {'all': len(found), 'charts': len({c['chart'] for c in found}), 'withHiddenAnswer': sum(any('hidden' in a for a in c['answers']) for c in found),
                    'withDifferentOutcome': sum(len({json.dumps(a['effects'], sort_keys=True) for a in c['answers']}) > 1 for c in found), 'withoutMessageLabel': sum(not c['messages'] for c in found), 'withUnlistedAnswer': sum(bool(c['unlistedAnswers']) for c in found)},
        'quests': {'all': len(table), 'steps': sum('notInStepList' not in s for q in table for s in q['steps']), 'withCompleteStep': sum(bool(q['waysToComplete']) for q in table),
                   'stepsWithoutKnownCause': sum('unknown' in s for q in table for s in q['steps']),
                   'ofTheseFirstSteps': sum('unknown' in s for q in table for s in q['steps'][:1]),
                   'choiceDecides': sum(bool(q['choiceDecides']) for q in table), 'canGoBack': sum(bool(q['canGoBack']) for q in table),
                   'severalWaysToComplete': sum(q['waysToComplete'] > 1 for q in table)},
        'masterQuestSceneFilesExcluded': excluded}
    head = {'build': '1.1.1', 'buildId': BUILD_ID, 'confidence': 'likely'}
    main = {'doc': 'Which NPC the files place where and when, and what moves each quest. Read docs/npc-quests.md first.', **head, 'counts': counts,
            'names': {f'0x{h:08x}': w for h, w in sorted(NAMES.items(), key=lambda x: x[1])}, 'conditionOrder': order_test(schedules, expressions, {k: v['steps'] for k, v in quests.items()}),
            'comparison': compare_locations(community, {p['id'] for n in people for p in n['placements']}) if community is not None else None,
            'npcs': npcs, 'schedules': [{'name': k, **v} for k, v in sorted(schedules.items())], 'quests': table}
    more = {'doc': 'Every dialogue choice of the event charts: message labels, hidden answers and what each answer leads to. Read docs/npc-quests.md first.', **head,
            'choices': [{'id': c.pop('id'), **c} for c in found]}
    return main, more


SHARED = {'NpcCommon', 'InitTalk', 'GetPouchContent', 'Dm_SY_GetInEvent', 'SimpleShop', 'ActionGuide'}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--romfs'); ap.add_argument('--extract', required=True, type=Path); ap.add_argument('--community', type=Path)
    ap.add_argument('--out', type=Path, default=REPO / 'data')
    o = ap.parse_args()
    romfs = romfs_from(o.romfs); require_build(romfs)
    actors = json.loads((o.extract / 'actors.json').read_text(encoding='utf-8'))['actors']
    community = json.loads(o.community.read_text(encoding='utf-8'))['locations'] if o.community else None
    npc, choice = build(romfs, actors, REPO / 'data', community)
    write(o.out / 'npc-quests.json', npc); write(o.out / 'npc-quests-choices.json', choice)
    print(json.dumps({**npc['counts'], 'order': npc['conditionOrder'], 'comparison': npc['comparison']}, indent=1))


if __name__ == '__main__':
    main()
