"""Read the rules of two community randomizer projects as data and compare them with the game's own files.

Used by tools/build_dungeon_routes.py. Nothing here is ever run as code: a rule is split into words and parsed into
nested all/any/not lists. Optional tricks count as false; shuffle settings take their vanilla value.
"""
import json
import re

WORD = re.compile(r"\s*(?:(\d+)|([A-Za-z_]\w*)|'([^']*)'|(==|!=|[()\[\],]))")
TRICK = re.compile(r'logic_|.*_shortcuts$|shortcuts$|can_.*_equip_swap|can_equip_swap|ageless_')
# Vanilla values of the settings that occur in dungeon rules. Every other setting is an error, so none slips by.
SETTINGS = {'keysanity': False, 'shuffle_silver_rupees': False, 'shuffle_master_sword': False, 'shuffle_pots': 'off', 'deadly_bonks': 'none', 'shuffle_dungeon_entrances': False,
            'fire_loop_door': 'locked', 'forest_first_door': 'locked', 'water_north_door': 'locked', 'free_bombchu_drops': False, 'fix_broken_drops': False, 'entrance_shuffle': False, 'shuffle_tcgkeys': 'vanilla', 'limited_ammo': False}
SMALL = re.compile(r'Small_Key_(?!Treasure)\w+$')
# xxx_keys(n) names the n-th lock. With the keys in their usual chests fire and spirit ask for n - 1: the lock that
# could be opened out of turn needs an item from deeper inside (LogicHelpers of the same project).
LAYOUT = {'fire_keys': 1, 'spirit_keys': 1, 'water_keys': 0, 'forest_keys': 0}


class RuleError(ValueError): pass


def words(text):
    out, at, text = [], 0, text.strip()
    while at < len(text):
        m = WORD.match(text, at)
        if not m: raise RuleError(f'cannot read {text[at:at + 20]!r}')
        out.append(next((k, v) for k, v in zip(('number', 'name', 'text', 'sign'), m.groups()) if v is not None))
        at = m.end()
    return out


def join(kind, items):
    decides, out = kind == 'any', []
    for x in items:
        if x is decides: return decides
        if isinstance(x, bool): continue
        for y in (x[kind] if isinstance(x, dict) and set(x) == {kind} else [x]):
            if y not in out: out.append(y)
    return (not decides) if not out else out[0] if len(out) == 1 else {kind: out}


class Parser:
    """rule := and-parts joined by 'or'; part := not / ( rule ) / (item, count) / call / name / name == value"""

    def __init__(self, text): self.w, self.i = words(text), 0

    def peek(self): return self.w[self.i] if self.i < len(self.w) else (None, None)
    def take(self, value=None):
        w = self.peek()
        if w[0] is None or (value is not None and w != ('sign', value)): raise RuleError(f'expected {value or "a word"}, got {w[1]!r}')
        self.i += 1
        return w

    def all(self):
        r = self.either()
        if self.peek()[0] is not None: raise RuleError(f'left over: {self.peek()[1]!r}')
        return r

    def chain(self, word, part):
        items = [part()]
        while self.peek() == ('name', word): self.i += 1; items.append(part())
        return items[0] if len(items) == 1 else join({'or': 'any', 'and': 'all'}[word], items)

    def either(self): return self.chain('or', self.both)
    def both(self): return self.chain('and', self.no)

    def no(self):
        if self.peek() == ('name', 'not'):
            self.i += 1
            r = self.no()
            return (not r) if isinstance(r, bool) else {'not': r}
        return self.one()

    def one(self):
        kind, w = self.take()
        if kind == 'text': return {'event': w}
        if (kind, w) == ('sign', '('):
            if self.peek()[0] == 'name' and self.w[self.i + 1:self.i + 2] == [('sign', ',')]:
                item = self.take()[1]; self.take(',')
                n = self.take()
                self.take(')')
                if n[0] != 'number': raise RuleError('a count must be a number')
                return {'keys': int(n[1])} if SMALL.match(item) else {'item': item, 'count': int(n[1])}
            r = self.either()
            if self.peek() == ('sign', ',') and isinstance(r, dict) and 'event' in r: self.take(','); r = {**r, 'count': self.take()[1]}
            self.take(')')
            return r
        if kind != 'name': raise RuleError(f'unexpected {w!r}')
        if w in ('True', 'False'): return w == 'True'
        if self.peek() == ('sign', '('): return self.call(w)
        if self.peek() == ('sign', '[') and w == 'skipped_trials': self.take('['); self.take(); self.take(']'); return False
        if self.peek()[1] in ('==', '!='):
            same = self.take()[1] == '=='
            v = self.take()[1]
            if w == 'age': return {'age': v} if same else {'not': {'age': v}}
            return (self.setting(w) == v) == same
        if TRICK.match(w): return False
        if w in SETTINGS:
            if not isinstance(SETTINGS[w], bool): raise RuleError(f'{w} needs a comparison')
            return SETTINGS[w]
        if w in ('is_adult', 'is_child'): return {'age': w[3:]}
        return {'keys': 1} if SMALL.match(w) else {'item': w}

    @staticmethod
    def setting(w):
        if TRICK.match(w): return None
        if w not in SETTINGS: raise RuleError(f'unknown setting {w}')
        return SETTINGS[w]

    def call(self, name):
        self.take('(')
        if name == 'here': r = self.either(); self.take(')'); return r
        if name == 'at':
            place = self.take()[1]; self.take(',')
            r = self.either(); self.take(')')
            return join('all', [{'region': place}, r])
        if name == 'child_only': r = self.either(); self.take(')'); return join('all', [{'age': 'child'}, r])
        args = []
        while self.peek() != ('sign', ')'):
            args.append(self.take()[1])
            if self.peek() == ('sign', ','): self.take(',')
        self.take(')')
        if name in ('can_use', 'can_play') and len(args) == 1: return {'item': args[0]}
        if name in LAYOUT and len(args) == 1 and args[0].isdigit(): return {'keys': max(1, int(args[0]) - LAYOUT[name])}
        return {'helper': name, 'with': args}


def parse(text): return Parser(' '.join(str(text).split())).all()


# ---- counting keys

def keys_needed(rule, region_keys, cap=99, blocked=10 ** 6):
    """The fewest small keys that satisfy a rule when every item is at hand; `region_keys` answers for other regions."""
    if rule is True: return 0
    if rule is False: return blocked
    if 'keys' in rule: return min(rule['keys'], cap)  # no dungeon asks for more keys than it has
    if 'region' in rule: return region_keys.get(rule['region'], 0)
    if 'all' in rule: return max(keys_needed(x, region_keys, cap, blocked) for x in rule['all'])
    if 'any' in rule: return min(keys_needed(x, region_keys, cap, blocked) for x in rule['any'])
    return 0


def spread(regions, start, cap=99, blocked=10 ** 6):
    """{region: small keys needed to stand there}. Regions no rule leads to are left out."""
    need = {r: 0 for r in start}
    while True:
        changed = False
        for name, r in regions.items():
            if name not in need: continue
            for to, rule in r['exits'].items():
                if to not in regions: continue
                n = max(need[name], keys_needed(rule, need, cap, blocked))
                if n < need.get(to, blocked): need[to] = n; changed = True
        if not changed: return need


# ---- the two file formats

def strip_comments(text): return '\n'.join(x for x in text.split('\n') if not x.lstrip().startswith('#'))


def tolerant_json(text):
    """JSON with # comment lines and line breaks inside strings, as the project writes it."""
    out, inside, escaped = [], False, False
    for c in strip_comments(text):
        if inside and c in '\r\n\t': c = ' '
        if c == '"' and not escaped: inside = not inside
        escaped = c == '\\' and not escaped
        out.append(c)
    return json.loads(''.join(out))


def ootrr_regions(text):
    return {r['region_name']: {'exits': dict(r.get('exits') or {}), 'locations': dict(r.get('locations') or {})} for r in tolerant_json(text)}


def clawshot_regions(base, overrides):
    """The translated N64 graph with the project's remake changes applied. Checks marked n64_only are dropped."""
    out = {r['name']: {'exits': dict(r.get('exits') or {}), 'locations': dict(r.get('locations') or {})} for r in base['region']}
    where = {x: r for r, v in out.items() for x in v['locations']}
    for o in overrides:
        for name in o.get('regions') or {}:
            if any(name in tos for a, tos in (o.get('exits') or {}).items() if a in out): out.setdefault(name, {'exits': {}, 'locations': {}})
        for a, tos in (o.get('exits') or {}).items():
            if a in out:
                for b, v in tos.items(): out[a]['exits'][b] = v['rule']
        for name, v in (o.get('locations') or {}).items():
            old = where.get(name)
            if v.get('n64_only'):
                if old: out[old]['locations'].pop(name, None)
                continue
            new = v.get('region', old)
            if new not in out: continue
            rule = v.get('rule', out[old]['locations'].get(name, 'True') if old else 'True')
            if old and old != new: out[old]['locations'].pop(name, None)
            out[new]['locations'][name] = rule
            where[name] = new
    return out
