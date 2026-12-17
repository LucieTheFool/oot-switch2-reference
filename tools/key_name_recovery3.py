#!/usr/bin/env python3
"""Third pass of GameData key-name recovery (build 1.1.1).

Extends tools/key_name_recovery2.py (does not modify it). Reads the maintainer's private
GameDataList byml, private token list and private full key table, and writes
data/key-name-recovery-3.json (hash/name pairs and counts only).

Rules:
  hpe-segment-mutation   HavePlayedEvent member made from an already named member (or an earlier
                         hit of this pass) by replacing one '_' segment, inserting one segment
                         before or after a segment, or deleting a segment. Segments come from the
                         names of the key list (seen twice or more, plus decimal numbers) and from
                         the private token list (seen ten times or more). Rounds repeat until no
                         new hit. Accepted only if BOTH Murmur3(member) equals the struct member
                         hash and Murmur3('HavePlayedEvent.' + member) equals the key hash
                         (64 bits of agreement): confirmed-by-reproduction.
  hpe-test-npc-grammar   'Test_Npc_<Race>_<segment>[_NNN][_Adult|_Child]_D_<N|T|S|E>' (also without
                         'Test_'), same 64-bit acceptance.
  toplevel-segment-mutation  Same mutation on top-level (not struct member) keys, 32 bits only.
                         A hit is kept only if the key type equals the type of the name it was
                         derived from and the name is not a struct-member path
                         ('HavePlayedEvent.', 'HaveTalked_Special.', 'HavePlayedGetEvent.' ...).
                         Plain 32-bit agreement is a likely, not a proof; a control run with random
                         targets gives about one tenth of the hit rate (see the doc).

Usage: python tools/key_name_recovery3.py [--gdl G.byml] [--tokens T.txt] [--private-tsv full.tsv]
           [--out data/key-name-recovery-3.json] [--write-private] [--control SEED]
"""
import argparse, collections, csv, json, multiprocessing as mp, os, random, re, sys

import mmh3

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import key_name_recovery2 as k2  # noqa: E402

M = k2.M
HERE = os.path.dirname(os.path.abspath(__file__))
DEF_LOCAL = k2.DEF_LOCAL
HP = 'HavePlayedEvent.'
RACES = ['Hylia', 'Goron', 'Zora', 'Kokiri', 'Gerudo']
METHODS3 = {'hpe-segment-mutation', 'hpe-test-npc-grammar', 'toplevel-segment-mutation'}
STRUCT_PATH = re.compile(r'^(HavePlayedEvent|HaveTalked_Special|HavePlayedGetEvent)[A-Za-z_]*\.|^Room\d+_Have')


# ---------------------------------------------------------------- pure rules (unit-tested)
def mutations(name, vocab):
    """Yield variants of one '_'-separated name: replace / insert before / insert after one segment
    by a vocabulary segment, and delete a segment."""
    sg = name.split('_')
    for i in range(len(sg)):
        pre = '_'.join(sg[:i]); pre = pre + '_' if pre else ''
        suf = '_'.join(sg[i + 1:]); post = '_' + suf if suf else ''
        yield pre + suf if suf else pre[:-1]
        for v in vocab:
            yield pre + v + post
            yield pre + v + '_' + sg[i] + post
            yield pre + sg[i] + '_' + v + post


def grammar_names(race, segs):
    for x in segs:
        for nn in [''] + ['_%03d' % i for i in range(1, 13)]:
            for y in ('', '_Adult', '_Child'):
                for v in ('_D_N', '_D_T', '_D_S', '_D_E'):
                    yield 'Test_Npc_%s_%s%s%s%s' % (race, x, nn, y, v)
                    yield 'Npc_%s_%s%s%s%s' % (race, x, nn, y, v)


def is_struct_path(name):
    return bool(STRUCT_PATH.match(name))


# ---------------------------------------------------------------- workers
G = {}


def _init(g):
    G.update(g)


def _hpe_work(job):
    kind, chunk = job
    want, vocab, hits = G['want'], G['vocab'], {}

    def chk(c):
        v = want.get(M(c))
        if v is not None and M(HP + c) == v:
            hits[v] = c
    if kind == 'mut':
        for n in chunk:
            for c in mutations(n, vocab): chk(c)
    else:
        for r in chunk:
            for c in grammar_names(r, G['gsegs']): chk(c)
    return kind, hits


def _top_work(items):
    tgt, vocab, hits = G['tgt'], G['tvocab'], {}
    for n, t in items:
        for c in mutations(n, vocab):
            h = M(c)
            if tgt.get(h) == t and not is_struct_path(c):
                hits[h] = (c, n, t)
    return hits


# ---------------------------------------------------------------- driver
def run(a):
    typ, defaults, structs = k2.load_table(a.gdl)
    csv.field_size_limit(10 ** 9)
    rows = list(csv.reader(open(a.private_tsv, encoding='utf-8', newline=''), delimiter='\t', quoting=csv.QUOTE_NONE))
    hdr = rows[0]; ni = hdr.index('name'); si = hdr.index('nameSource')
    names = {int(r[0], 16): r[ni] for r in rows[1:] if len(r[0]) == 10 and r[ni] and r[si] not in METHODS3}
    hpe = next(s for s, n in names.items() if n == 'HavePlayedEvent' and typ.get(s) == 'Struct')
    members = structs[hpe]['DefaultValue']
    want = {m['Hash']: m['Value'] for m in members if not names.get(m['Value'])}
    # vocabulary: names of the key list + private tokens
    segc = collections.Counter()
    for n in names.values():
        for s in n.replace('.', '_').split('_'): segc[s] += 1
    tokc = collections.Counter()
    for l in open(a.tokens, encoding='utf-8', errors='replace'):
        for s in re.split(r'[_:.\s]', l.strip()):
            if 0 < len(s) < 26 and s.isalnum(): tokc[s] += 1
    vocab = sorted({s for s, c in segc.items() if len(s) < 26 and (c >= 2 or s.isdigit())}
                   | {'%03d' % i for i in range(1000)} | {str(i) for i in range(100)} | {'%02d' % i for i in range(100)}
                   | {s for s, c in tokc.items() if c >= 10})
    gsegs = sorted(s for s in vocab if len(s) <= 14)
    out = {}  # key hash -> (name, family, method, confidence)
    bases = [names[m['Value']][len(HP):] for m in members if names.get(m['Value'], '').startswith(HP)]
    bases = [b for b in bases if not re.match(r'\d{6,}_', b)]
    pool = mp.Pool(max(2, min(15, os.cpu_count() or 2)), initializer=_init, initargs=({'want': want, 'vocab': vocab, 'gsegs': gsegs},))
    jobs = [('gram', [r]) for r in RACES]
    gram_hits = {}
    cur = bases
    while True:
        jobs += [('mut', cur[i::48]) for i in range(48) if cur[i::48]]
        new = {}
        for kind, h in pool.map(_hpe_work, jobs, chunksize=1):
            for v, c in h.items():
                if v not in out:
                    new[v] = c
                    if kind == 'gram': gram_hits[v] = c
        jobs = []
        if not new: break
        for v, c in new.items():
            out[v] = (HP + c, 'HavePlayedEvent', 'hpe-test-npc-grammar' if v in gram_hits else 'hpe-segment-mutation', 'confirmed-by-reproduction')
        cur = list(new.values())
        for v in new: want = {h: x for h, x in want.items() if x != v}
        pool.close(); pool = mp.Pool(max(2, min(15, os.cpu_count() or 2)), initializer=_init, initargs=({'want': want, 'vocab': vocab, 'gsegs': gsegs},))
    pool.close()

    # ---- top-level keys (not struct members)
    own = {m['Value'] for s in structs.values() for m in s['DefaultValue']}
    tg0 = sorted(h for h in typ if h not in names and h not in own)
    if a.control is not None:
        rnd = random.Random(a.control); ts = [typ[h] for h in tg0]
        tgt = {rnd.getrandbits(32): rnd.choice(ts) for _ in tg0}
    else:
        tgt = {h: typ[h] for h in tg0}
    nm = {n: typ[h] for h, n in names.items() if not n.startswith('Autogen') and not re.match(r'\d', n) and len(n) < 90 and h in typ}
    sc = collections.Counter(s for n in nm for s in n.split('_'))
    tvocab = [s for s, c in sc.items() if c >= 2 and len(s) < 30]
    items = list(nm.items()); top = {}
    for rnd_i in range(3):
        with mp.Pool(max(2, min(15, os.cpu_count() or 2)), initializer=_init, initargs=({'tgt': tgt, 'tvocab': tvocab},)) as p:
            rs = p.map(_top_work, [items[i::60] for i in range(60)])
        new = {}
        for r in rs:
            for h, v in r.items():
                if h not in top: new[h] = v
        if not new: break
        top.update(new)
        items = [(v[0], v[2]) for v in new.values()]
        for h in new: tgt.pop(h, None)
    if a.control is None:
        for h, (c, base, t) in top.items():
            out[h] = (c, 'top-level:' + t, 'toplevel-segment-mutation', 'likely')
    return out, typ, names, rows, ni, si, structs, (len(top) if a.control is not None else None)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--gdl', default=DEF_LOCAL + '/GameDataList.Product.110.byml')
    ap.add_argument('--tokens', default=DEF_LOCAL + '/key-name-tokens.txt')
    ap.add_argument('--private-tsv', default=DEF_LOCAL + '/gamedatalist-full.tsv')
    ap.add_argument('--out', default=os.path.join(HERE, '..', 'data', 'key-name-recovery-3.json'))
    ap.add_argument('--write-private', action='store_true')
    ap.add_argument('--control', type=int, default=None, help='random-target control run: print hit count only')
    a = ap.parse_args()
    out, typ, names, rows, ni, si, structs, ctl = run(a)
    if a.control is not None:
        print('control seed', a.control, 'top-level hits', ctl); return
    owner = {m['Value']: (sh, m['Hash']) for sh, st in structs.items() for m in st['DefaultValue']}
    rep = k2.build_report(out, typ, names, 'data/key-name-recovery-2.json (13,428 named)', owner)
    rep['generator'] = 'tools/key_name_recovery3.py'
    json.dump(rep, open(a.out, 'w', encoding='utf-8'), indent=1)
    print('new names', len(out), dict(rep['byMethod']), 'unnamed left', rep['unnamed32'])
    if a.write_private:
        for r in rows[1:]:
            if len(r[0]) == 10 and not r[ni] and int(r[0], 16) in out:
                r[ni] = out[int(r[0], 16)][0]; r[si] = out[int(r[0], 16)][2]
        with open(a.private_tsv, 'w', encoding='utf-8', newline='') as f:
            for r in rows: f.write('\t'.join(r) + '\n')
        print('private table updated')


if __name__ == '__main__':
    main()
