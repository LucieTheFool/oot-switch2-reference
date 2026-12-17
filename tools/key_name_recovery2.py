#!/usr/bin/env python3
"""Second pass of GameData key-name recovery (build 1.1.1).

Extends tools/key_name_recovery.py (does not modify it). Reads the maintainer's private
GameDataList byml and private token / stem lists, derives further names, and writes
data/key-name-recovery-2.json (hash/name pairs and counts only).

Rules (all verified by hash, never by guesswork):
  boolexp-step-compare   top-level BoolExp whose whole body is [[12, K], [2, S]]:
                         K is the key 'Step_<Event>' and S the Murmur3 of a step token:
                         name = '<Event>_IsAfter_<step token>_Exp'. The two-clause form with the
                         literal 'Complete' gives '<Event>_IsCompleted_Exp'.
  boolexp-dream-plate    BoolExp [[10,Undefeated...],[10,HaveDefeatedEnemy_<X>],[4]]:
                         name = 'DreamWorldPlate_<X>'.
  hpe-test-npc           HavePlayedEvent member 'Test_Npc_<Race>_<1-3 letters>[_<NNN>]_D_<N|T>'
                         (also a few siblings built from token / file-stem bases).
  hpe-numeric-neighbour  an already named HavePlayedEvent member with one decimal run replaced.
A HavePlayedEvent member is accepted only if BOTH Murmur3(member) equals the struct member hash
and Murmur3('HavePlayedEvent.' + member) equals the member's key hash (64 bits of agreement).

Private inputs: GameDataList byml, tokens file, optional --stems (one identifier per line, built
from archive file names). Nothing from them is copied into the output except the recovered
names themselves.

Usage: python tools/key_name_recovery2.py --gdl G.byml --tokens T.txt [--stems S.txt]
           [--private-tsv full.tsv] [--out data/key-name-recovery-2.json]
"""
import argparse, collections, csv, itertools, json, os, re, string, sys

import mmh3

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from key_name_recovery import load_byml  # noqa: E402

M = lambda s: mmh3.hash(s, 0, signed=False)
HERE = os.path.dirname(os.path.abspath(__file__))
DEF_LOCAL = os.environ.get('OOT_LOCAL', 'C:/Users/Lucie/re-tools/local')
RACES = ['Hylia', 'Goron', 'Zora', 'Kokiri', 'Gerudo']
METHODS = {'boolexp-step-compare', 'boolexp-dream-plate', 'hpe-test-npc', 'hpe-numeric-neighbour'}
VARIANTS = ['_D_N', '_D_T', '_D_S', '_D_E', '_D_GN', '_D_GT']


# ---------------------------------------------------------------- pure rules (unit-tested)
def boolexp_step_name(event, step_token):
    return '%s_IsAfter_%s_Exp' % (event, step_token)


def boolexp_completed_name(event):
    return '%s_IsCompleted_Exp' % event


def dream_plate_name(have_defeated_name):
    pre = 'HaveDefeatedEnemy_'
    return 'DreamWorldPlate_' + have_defeated_name[len(pre):] if have_defeated_name.startswith(pre) else None


def test_npc_names():
    """Generator of 'Test_Npc_<Race>_<code>[_<NNN>]' bases (14.5M with the default 5 races)."""
    up = string.ascii_uppercase
    codes = [''.join(p) for n in (1, 2, 3) for p in itertools.product(up, repeat=n)]
    nums = [''] + ['_%03d' % i for i in range(60)]
    for r in RACES:
        for c in codes:
            for nu in nums:
                yield 'Test_Npc_%s_%s%s' % (r, c, nu)


def numeric_neighbours(name, limit=1000):
    """Yield variants of a name with one 1-4 digit run replaced (width kept, then unpadded)."""
    if re.match(r'\d{6,}_', name):
        return
    for m in re.finditer(r'(?<![0-9])(\d{1,4})(?![0-9])', name):
        pre, suf, w = name[:m.start()], name[m.end():], len(m.group(1))
        for i in range(limit):
            yield pre + '%0*d' % (w, i) + suf
            if w > 1 or i > 9:
                yield pre + str(i) + suf


# ---------------------------------------------------------------- private-input driver
def load_table(gdl):
    root = load_byml(open(gdl, 'rb').read())
    data = root['Data']
    typ = {e['Hash']: t for t, lst in data.items() for e in lst if e['Hash'] <= 0xFFFFFFFF}
    defaults = {e['Hash']: e.get('Values', e.get('DefaultValue')) for t, lst in data.items() for e in lst if e['Hash'] <= 0xFFFFFFFF}
    structs = {s['Hash']: s for s in data['Struct']}
    return typ, defaults, structs


def run(a):
    typ, defaults, structs = load_table(a.gdl)
    csv.field_size_limit(10 ** 9)
    rows = list(csv.reader(open(a.private_tsv, encoding='utf-8', newline=''), delimiter='\t', quoting=csv.QUOTE_NONE))
    hdr = rows[0]; ni = hdr.index('name'); si = hdr.index('nameSource')
    # names written by an earlier run of this script are ignored so the report is reproducible
    names = {int(r[0], 16): r[ni] for r in rows[1:] if len(r[0]) == 10 and r[ni] and r[si] not in METHODS}
    toks = [l.rstrip('\n') for l in open(a.tokens, encoding='utf-8', errors='replace') if l.strip()]
    token_by_hash = {M(t): t for t in toks}
    out = {}  # hash -> (name, family, method, confidence)

    # ---- BoolExp rules
    plain = re.compile(r'^\[\[(?:12|1),(\d+)\],\[2,(\d+)\]\]$')
    for h, t in typ.items():
        if t != 'BoolExp' or names.get(h):
            continue
        d = defaults[h]
        dj = json.dumps(d, separators=(',', ':')) if not isinstance(d, str) else d.replace(' ', '')
        m = plain.match(dj)
        if m:
            key = names.get(int(m.group(1)), '')
            if key.startswith('Step_'):
                ev = key[5:]
                step = token_by_hash.get(int(m.group(2)))
                for cand in ([boolexp_step_name(ev, step)] if step and step != 'Complete' else []) + [boolexp_completed_name(ev)]:
                    if M(cand) == h:
                        out[h] = (cand, 'top-level:BoolExp', 'boolexp-step-compare', 'confirmed-by-reproduction'); break
        else:
            refs = re.findall(r'\[10,(\d+)\]', dj)
            if len(refs) == 2 and dj.endswith(',[4]]'):
                hd = names.get(int(refs[1]), '')
                cand = dream_plate_name(hd)
                if cand and M(cand) == h:
                    out[h] = (cand, 'top-level:BoolExp', 'boolexp-dream-plate', 'confirmed-by-reproduction')

    # ---- HavePlayedEvent members
    hpe = next(s for s, n in names.items() if n == 'HavePlayedEvent' and typ.get(s) == 'Struct')
    want = {m['Hash']: m['Value'] for m in structs[hpe]['DefaultValue'] if not names.get(m['Value'])}
    HP = 'HavePlayedEvent.'

    def probe(member, method):
        h = M(member)
        v = want.get(h)
        if v is not None and v not in out and M(HP + member) == v:
            out[v] = (HP + member, 'HavePlayedEvent', method, 'confirmed-by-reproduction')

    for b in test_npc_names():
        for v in VARIANTS[:2]:
            probe(b + v, 'hpe-test-npc')
    bases = set(toks)
    if a.stems:
        bases |= {l.strip() for l in open(a.stems, encoding='utf-8', errors='replace') if l.strip()}
    for b in bases:
        if len(b) > 80 or not re.fullmatch(r'[A-Za-z0-9_]+', b):
            continue
        for pre in ('', 'Test_'):
            for v in ['', '_D_N', '_D_T']:
                probe(pre + b + v, 'hpe-test-npc' if pre else 'hpe-numeric-neighbour')
    named = [n[len(HP):] for n in names.values() if n.startswith(HP)] + [x[0][len(HP):] for x in out.values() if x[1] == 'HavePlayedEvent']
    for n in named:
        for cand in numeric_neighbours(n):
            probe(cand, 'hpe-numeric-neighbour')
    return out, typ, names, rows, ni, si


def family_of(h, owner, names, typ):
    o = owner.get(h)
    if o:
        return names.get(o[0]) or 'unnamed-struct'
    return 'top-level:' + typ[h]


def build_report(out, typ, names, built_from, owner):
    named_before = sum(1 for h in typ if names.get(h))
    new = collections.Counter(v[1] for v in out.values())
    unnamed = collections.Counter()
    for h, t in typ.items():
        if not names.get(h) and h not in out:
            unnamed[family_of(h, owner, names, typ)] += 1
    return {
        'build': '1.1.1', 'generator': 'tools/key_name_recovery2.py', 'builtOn': built_from,
        'keyCount32': len(typ), 'namedBefore': named_before, 'newlyNamed': len(out),
        'named32': named_before + len(out), 'unnamed32': len(typ) - named_before - len(out),
        'byMethod': dict(collections.Counter(v[2] for v in out.values())),
        'byFamily': dict(new), 'byConfidence': dict(collections.Counter(v[3] for v in out.values())),
        'unnamedByFamily': dict(unnamed.most_common()),
        'leads': sorted([['0x%08X' % h, v[0], v[1], v[2], v[3]] for h, v in out.items()], key=lambda r: r[1]),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--gdl', default=DEF_LOCAL + '/GameDataList.Product.110.byml')
    ap.add_argument('--tokens', default=DEF_LOCAL + '/key-name-tokens.txt')
    ap.add_argument('--stems', default=None)
    ap.add_argument('--private-tsv', default=DEF_LOCAL + '/gamedatalist-full.tsv')
    ap.add_argument('--out', default=os.path.join(HERE, '..', 'data', 'key-name-recovery-2.json'))
    ap.add_argument('--write-private', action='store_true', help='fill names into the private tsv (back it up first)')
    a = ap.parse_args()
    out, typ, names, rows, ni, si = run(a)
    structs = load_table(a.gdl)[2]
    owner = {m['Value']: (sh, m['Hash']) for sh, st in structs.items() for m in st['DefaultValue']}
    rep = build_report(out, typ, names, 'data/key-name-recovery.json (13,179 named)', owner)
    json.dump(rep, open(a.out, 'w', encoding='utf-8'), indent=1)
    print('new names', len(out), dict(rep['byMethod']), 'unnamed left', rep['unnamed32'])
    if a.write_private:
        for r in rows[1:]:
            if len(r[0]) == 10 and not r[ni] and int(r[0], 16) in out:
                r[ni] = out[int(r[0], 16)][0]
                r[si] = out[int(r[0], 16)][2]
        with open(a.private_tsv, 'w', encoding='utf-8', newline='') as f:
            for r in rows: f.write('\t'.join(r) + '\n')
        print('private table updated')


if __name__ == '__main__':
    main()
