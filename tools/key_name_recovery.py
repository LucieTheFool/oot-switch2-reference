#!/usr/bin/env python3
"""Recover GameData key names (build 1.1.1) from private inputs and write the public lead list.

Private inputs (never committed; the maintainer approved local reading of her own install):
  --gdl     the game's key list (GameDataList.Product.110.byml, already decompressed)
  --tokens  one candidate string per line (strings found in the install's data files; see docs/key-name-recovery.md)
  --ids     one decimal u64 per line (placement ids from the scene placement files; used for hashing only)
  --paths   optional: one file path per line, only used to build the word vocabulary of the dictionary filter
Public output: data/key-name-recovery.json (hash, name, family, method, confidence; counts; rules).
Optional: --private-tsv rewrites the name/nameSource columns of the private full table.

Derivation rules (all Murmur3 x86_32, seed 0):
  struct key hash          = M(StructName)                       (nested: M('Parent.Child'))
  member entry hash        = M(Member)                            (leaf only)
  full member key hash     = M('<StructName>.<Member>')
  per-placement members    = Member is the decimal placement id (or 'IsGoldSkullDead_<id>')
  top-level key hash       = M(Name)
A member name is accepted only if the member hash AND the full key hash AND the struct hash all agree.
"""
import argparse, collections, csv, json, multiprocessing as mp, os, re, struct, sys, time
import mmh3

DEF_LOCAL = os.environ.get('OOT_LOCAL', 'C:/Users/Lucie/re-tools/local')
M = lambda s: mmh3.hash(s, 0, signed=False)
M64 = (1 << 64) - 1


# ---------------------------------------------------------------- BYML (just enough for GameDataList)
def load_byml(b):
    bo = '>' if b[:2] == b'BY' else '<'
    ver, kt, st, root = struct.unpack_from(bo + 'HIII', b, 2)
    u = lambda o, n=4: int.from_bytes(b[o:o + n], 'big' if bo == '>' else 'little')

    def strtab(o):
        n = u(o + 1, 3); out = []
        for i in range(n):
            so = u(o + 4 + 4 * i); e = b.index(0, o + so); out.append(b[o + so:e].decode())
        return out
    keys = strtab(kt) if kt else []; strs = strtab(st) if st else []

    def val(t, v):
        if t == 0xA0: return strs[v]
        if t == 0xD0: return bool(v)
        if t == 0xD1: return struct.unpack(bo + 'i', struct.pack(bo + 'I', v))[0]
        if t == 0xD2: return struct.unpack(bo + 'f', struct.pack(bo + 'I', v))[0]
        if t == 0xD3: return v
        if t == 0xD4: return struct.unpack_from(bo + 'q', b, v)[0]
        if t == 0xD5: return struct.unpack_from(bo + 'Q', b, v)[0]
        if t == 0xD6: return struct.unpack_from(bo + 'd', b, v)[0]
        if t == 0xFF: return None
        if t == 0xA1:
            n = u(v); return ('bin', b[v + 4:v + 4 + n].hex())
        if t in (0xC0, 0xC1): return node(v)
        raise ValueError(hex(t))

    def node(o):
        t = b[o]; n = u(o + 1, 3)
        if t == 0xC0:
            ts = b[o + 4:o + 4 + n]; base = o + 4 + ((n + 3) // 4 * 4)
            return [val(ts[i], u(base + 4 * i)) for i in range(n)]
        d = {}
        for i in range(n):
            e = o + 4 + 8 * i; k = u(e, 3); d[keys[k]] = val(b[e + 3], u(e + 4))
        return d
    return node(root)


# ---------------------------------------------------------------- affix search (multiprocessing)
IDENT = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_]{1,80}$')
G = {}


def _init(leaf, top, pre, suf):
    G.update(l=leaf, t=top, p=pre, s=suf)


def _work(chunk):
    L, T, out = G['l'], G['t'], []

    def chk(c):
        h = M(c)
        v = L.get(h)
        if v:
            for sn, full in v:
                if M(sn + '.' + c) == full: out.append(('leaf', full, sn + '.' + c))
        if h in T: out.append(('top', h, c))
    for b in chunk:
        for p in G['p']: chk(p + b)
        for s in G['s']: chk(b + s)
    return out


def affix_search(leaf, top, bases, pre, suf, procs):
    ch = [bases[i:i + 20000] for i in range(0, len(bases), 20000)]
    res = collections.defaultdict(set)
    with mp.Pool(procs, initializer=_init, initargs=(leaf, top, pre, suf)) as pool:
        for o in pool.imap_unordered(_work, ch):
            for k, h, s in o: res[(k, h)].add(s)
    return res


def event_suffixes():
    lets = ['T', 'N', 'E', 'S', 'GT', 'GN', 'CT', 'CN', 'TT', 'NN', 'EE', 'TTT', 'NNN', '']
    segs = (['D'] + ['C%d' % i for i in range(10)] + ['DC%d' % i for i in range(10)]
            + ['DC%dC%d' % (i, i + 1) for i in range(9)] + ['C%dC%d' % (i, i + 1) for i in range(9)]
            + ['C%dC%d' % (i, j) for i in range(8) for j in range(i + 2, 8)])
    return {'_' + sg + ('_' + l if l else '') for sg in segs for l in lets}


def words(s):
    return [w for w in re.split(r'[_.]', s) if w]


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--gdl', default=DEF_LOCAL + '/GameDataList.Product.110.byml')
    ap.add_argument('--tokens', default=DEF_LOCAL + '/key-name-tokens.txt')
    ap.add_argument('--ids', default=DEF_LOCAL + '/placement-ids.txt')
    ap.add_argument('--paths', default=DEF_LOCAL + '/work/rom_list.tsv')
    ap.add_argument('--extra-names', nargs='*', default=[
        'C:/Users/Lucie/AppData/Local/hermes/cache/scratch/oot-research/ootrr/data/flag_names.tsv',
        DEF_LOCAL + '/key-names-from-module.tsv'],
        help='third-party / own name lists (tab-separated, any column) used as extra candidates')
    ap.add_argument('--repo-keys', default=os.path.join(os.path.dirname(__file__), '..', 'data', 'keys'))
    ap.add_argument('--keys64', default=os.path.join(os.path.dirname(__file__), '..', 'data', 'keys64.json'))
    ap.add_argument('--out', default=os.path.join(os.path.dirname(__file__), '..', 'data', 'key-name-recovery.json'))
    ap.add_argument('--private-tsv', default=None, help='private full table to rewrite name/nameSource (optional)')
    ap.add_argument('--no-affix', action='store_true', help='skip the slow prefix/suffix stage (several minutes)')
    ap.add_argument('--no-keys64', action='store_true')
    ap.add_argument('--procs', type=int, default=max(1, (os.cpu_count() or 4) - 2))
    a = ap.parse_args()
    t0 = time.time()
    log = lambda *x: print('[%5.0fs]' % (time.time() - t0), *x, flush=True)

    root = load_byml(open(a.gdl, 'rb').read())
    data = root['Data']
    typ = {}; typ64 = []
    for t, lst in data.items():
        for e in lst:
            if e['Hash'] > 0xFFFFFFFF: typ64.append(e['Hash'])
            else: typ[e['Hash']] = t
    structs = {s['Hash']: s for s in data['Struct']}
    owner = {m['Value']: (sh, m['Hash']) for sh, s in structs.items() for m in s['DefaultValue']}
    log('keys32', len(typ), 'keys64', len(typ64), 'structs', len(structs), 'members', len(owner))

    toks = [l.rstrip('\n') for l in open(a.tokens, encoding='utf-8', errors='replace') if l.strip()]
    # extra candidate names from public/third-party lists: struct prefixes and leaves of 'Struct.Member' names
    extra = set()
    for fn in a.extra_names:
        if not os.path.exists(fn): continue
        for l in open(fn, encoding='utf-8', errors='replace'):
            for part in l.rstrip('\n').split('\t'):
                if re.match(r'^[A-Za-z_][A-Za-z0-9_.\-]{2,200}$', part):
                    extra.add(part)
                    bits = part.split('.')
                    for i in range(1, len(bits)):
                        extra.add('.'.join(bits[:i])); extra.add('.'.join(bits[i:])); extra.add(bits[-1])
    if os.path.isdir(a.repo_keys):
        for fn in os.listdir(a.repo_keys):
            if fn.endswith('.json') and fn != 'index.json':
                try: d = json.load(open(os.path.join(a.repo_keys, fn), encoding='utf-8'))
                except Exception: continue
                for e in (d if isinstance(d, list) else d.get('keys', [])):
                    n = e.get('name') if isinstance(e, dict) else None
                    if n:
                        bits = n.split('.'); extra.add(n)
                        for i in range(1, len(bits)):
                            extra.add('.'.join(bits[:i])); extra.add('.'.join(bits[i:])); extra.add(bits[-1])
    toks = sorted(set(toks) | extra)
    tok_by = collections.defaultdict(list)
    for t in toks: tok_by[M(t)].append(t)
    ids = []
    if os.path.exists(a.ids): ids = [l.strip() for l in open(a.ids) if l.strip()]
    id_by = collections.defaultdict(list)
    for i in ids:
        id_by[M(i)].append(i); id_by[M('IsGoldSkullDead_' + i)].append('IsGoldSkullDead_' + i)
    log('tokens', len(toks), 'ids', len(ids))

    names = {}      # hash -> (name, family, method, confidence)
    sname = {}      # struct hash -> name
    sname_conf = {}

    def fam_of(h):
        o = owner.get(h)
        if o and o[0] in sname: return sname[o[0]].split('.')[0]
        return 'top-level:' + typ[h]

    # stage 1..3: fixpoint over struct names, member names (token / placement id), nested structs
    def member_pass():
        changed = False
        for sh, s in structs.items():
            if sh not in sname:
                c = sorted(tok_by.get(sh, []))
                if c:
                    sname[sh] = c[0]; sname_conf[sh] = 'likely'; changed = True
            if sh not in sname: continue
            N = sname[sh]
            for m in s['DefaultValue']:
                v = m['Value']
                if v in names: continue
                hit = None
                for t in sorted(tok_by.get(m['Hash'], [])):
                    if M(N + '.' + t) == v: hit = (t, 'struct-member-rule'); break
                if not hit:
                    for t in id_by.get(m['Hash'], []):
                        if M(N + '.' + t) == v: hit = (t, 'placement-id-rule'); break
                if hit:
                    names[v] = (N + '.' + hit[0], N.split('.')[0], hit[1], 'confirmed-by-reproduction')
                    sname_conf[sh] = 'confirmed-by-reproduction'
                    if v in structs: sname[v] = N + '.' + hit[0]; sname_conf[v] = 'likely'
                    changed = True
        return changed
    while member_pass(): pass
    # struct hash keys themselves
    for sh, n in sname.items():
        names.setdefault(sh, (n, n.split('.')[0], 'struct-name', sname_conf.get(sh, 'likely')))
    log('after member rules', len(names), 'structs named', len(sname), 'of', len(structs))

    # stage 4: top-level dictionary
    amb = 0
    for h in typ:
        if h in names or h in owner: continue
        c = tok_by.get(h)
        if c:
            if len(c) > 1: amb += 1
            names[h] = (sorted(c)[0], 'top-level:' + typ[h], 'top-level-token', 'likely')
    log('after top-level tokens', len(names), 'ambiguous', amb)

    # stage 5: event-flag numeric families (<H(event)>_<H(step)>_<H(npc)>_<variant>) on already-known A/B/C
    pat = re.compile(r'^(\d+)_(\d+)_(\d+)_([A-Z0-9_]+)$')
    A = set(); B = set(); C = set(); ev_structs = set()
    for h, (n, f, m_, c_) in names.items():
        mm = pat.match(n.rsplit('.', 1)[-1]) if h in owner else None
        if mm: A.add(mm[1]); B.add(mm[2]); C.add(mm[3]); ev_structs.add(owner[h][0])
    sufs = sorted(event_suffixes())
    ev_hits = 0
    for sh, s in structs.items():
        if sh not in ev_structs or sh not in sname: continue
        want = {m['Hash']: m['Value'] for m in s['DefaultValue'] if m['Value'] not in names}
        if not want or not A: continue
        N = sname[sh]
        for x in A:
            for y in B:
                for z in C:
                    base = '%s_%s_%s' % (x, y, z)
                    for sf in sufs:
                        c = base + sf; h = M(c)
                        if h in want and M(N + '.' + c) == want[h]:
                            names[want[h]] = (N + '.' + c, N.split('.')[0], 'event-hash-triple', 'confirmed-by-reproduction'); ev_hits += 1
    log('event triples', ev_hits)

    # stage 6: prefix/suffix variants of tokens
    if not a.no_affix:
        leaf = collections.defaultdict(list)
        for sh, s in structs.items():
            if sh in sname:
                for m in s['DefaultValue']:
                    if m['Value'] not in names: leaf[m['Hash']].append((sname[sh], m['Value']))
        top = {h for h in typ if h not in names and h not in owner}
        P = collections.Counter(); Sx = collections.Counter()
        for h, (n, f, m_, c_) in names.items():
            l = n.split('.', 1)[1] if h in owner and '.' in n else n
            w = l.split('_')
            for k in (1, 2):
                if len(w) > k: P['_'.join(w[:k]) + '_'] += 1; Sx['_' + '_'.join(w[-k:])] += 1
        pre = sorted(p for p, c in P.items() if c >= 3)
        suf = sorted({s for s, c in Sx.items() if c >= 3} | event_suffixes() | {'_%02d' % i for i in range(30)}
                     | {'_%d' % i for i in range(30)} | {'_%03d' % i for i in range(1, 30)})
        bases = [t for t in toks if IDENT.match(t)]
        log('affix search: targets leaf', len(leaf), 'top', len(top), 'prefixes', len(pre), 'suffixes', len(suf), 'bases', len(bases))
        res = affix_search(leaf, top, bases, pre, suf, a.procs)
        V = collections.Counter()
        for h, (n, f, m_, c_) in names.items():
            for w in words(n.split('.', 1)[-1]): V[w] += 1
        if os.path.exists(a.paths):
            for l in open(a.paths):
                p = l.strip()
                if p.split('/')[0] in ('Tex', 'Sound', 'Voice', 'TerrainArc', 'PreComputedCulling', 'Bake', 'Phive', 'Model'): continue
                for part in re.split(r'[/.]', p):
                    for w in words(part): V[w] += 1
        n_leaf = n_top = 0
        for (k, h), cands in sorted(res.items()):
            if k == 'leaf' and h not in names:
                c = sorted(cands)[0]; N = c.split('.')[0]
                # leaf candidates were verified against '<Struct>.<cand>' with the struct name in the string
                sn = c; fam = sn.split('.')[0]
                names[h] = (c, fam, 'member-affix-rule', 'confirmed-by-reproduction'); n_leaf += 1
            elif k == 'top' and h not in names and h not in owner:
                good = sorted(c for c in cands if all(V[w] >= 2 for w in words(c)))
                if len(good) == 1:
                    names[h] = (good[0], 'top-level:' + typ[h], 'top-level-affix', 'likely'); n_top += 1
        log('affix: member', n_leaf, 'top-level (vocabulary-filtered, unique)', n_top)

    # relabel per-placement members (member name is a decimal placement id or IsGoldSkullDead_<id>)
    plc = re.compile(r'^(IsGoldSkullDead_)?\d{12,20}$')
    for h, (n, f, m_, c_) in list(names.items()):
        if h in owner and m_ in ('struct-member-rule', 'member-affix-rule') and plc.match(n.rsplit('.', 1)[-1]):
            names[h] = (n, f, 'placement-id-rule', c_)

    # ------------------------------------------------ counts
    unnamed = [h for h in typ if h not in names]
    fam_counts = collections.Counter(); meth = collections.Counter(); conf = collections.Counter()
    for h, (n, f, m_, c_) in names.items():
        fam_counts[f] += 1; meth[m_] += 1; conf[c_] += 1
    unn_fam = collections.Counter()
    for h in unnamed:
        o = owner.get(h)
        unn_fam[(sname.get(o[0], 'unnamed-struct-%08X' % o[0]).split('.')[0]) if o else 'top-level:' + typ[h]] += 1

    # repo comparison
    repo = {}
    if os.path.isdir(a.repo_keys):
        for fn in os.listdir(a.repo_keys):
            if fn.endswith('.json') and fn != 'index.json':
                try: d = json.load(open(os.path.join(a.repo_keys, fn), encoding='utf-8'))
                except Exception: continue
                for e in (d if isinstance(d, list) else d.get('keys', [])):
                    if e.get('name') and e.get('hash'):
                        try: repo[int(e['hash'], 16)] = e['name']
                        except ValueError: pass
    agree = sum(1 for h, n in repo.items() if h in names and names[h][0] == n)
    disagree = [h for h, n in repo.items() if h in names and names[h][0] != n]
    newly = sum(1 for h in names if h not in repo)
    log('repo-named', len(repo), 'agree', agree, 'disagree', len(disagree), 'new', newly)

    # ------------------------------------------------ 64-bit keys
    k64 = {}
    if not a.no_keys64:
        k64 = keys64_report(typ64, ids, toks, a, log)

    leads = sorted([['0x%08X' % h, n, f, m_, c_] for h, (n, f, m_, c_) in names.items()])
    out = {
        'build': '1.1.1',
        'generator': 'tools/key_name_recovery.py',
        'keyCount32': len(typ), 'named32': len(names), 'unnamed32': len(unnamed),
        'namedInRepoBefore': len(repo), 'newlyNamed': newly,
        'repoAgree': agree, 'repoDisagree': len(disagree),
        'structsTotal': len(structs), 'structsNamed': len(sname),
        'byConfidence': dict(conf), 'byMethod': dict(meth),
        'byFamily': dict(sorted(fam_counts.items(), key=lambda kv: -kv[1])),
        'unnamedByFamily': dict(unn_fam.most_common()),
        'keys64': k64,
        'leads': leads,
    }
    json.dump(out, open(a.out, 'w', encoding='utf-8'), indent=1)
    log('wrote', a.out, len(leads), 'leads')

    if a.private_tsv:
        csv.field_size_limit(10 ** 9)
        rows = list(csv.reader(open(a.private_tsv, encoding='utf-8', newline=''), delimiter='\t', quoting=csv.QUOTE_NONE))
        hdr = rows[0]; ni = hdr.index('name'); si = hdr.index('nameSource')
        for r in rows[1:]:
            if len(r[0]) != 10: continue
            h = int(r[0], 16)
            if h in names and not r[ni]:
                r[ni] = names[h][0]; r[si] = names[h][2]
        with open(a.private_tsv, 'w', encoding='utf-8', newline='') as f:
            for r in rows: f.write('\t'.join(r) + '\n')
        log('private table updated')


# ---------------------------------------------------------------- 64-bit key algorithm tests
def _algos(s):
    import mmh3 as m3
    b = s.encode()
    lo, hi = m3.hash64(b, 0, signed=False)
    out = {'murmur3_x64_128_lo': lo, 'murmur3_x64_128_hi': hi}
    try:
        import cityhash; out['cityhash64'] = cityhash.CityHash64(b)
    except ImportError: pass
    try:
        import xxhash; out['xxh64'] = xxhash.xxh64_intdigest(b); out['xxh3_64'] = xxhash.xxh3_64_intdigest(b)
    except ImportError: pass
    h = 0xcbf29ce484222325; g = h
    for c in b:
        h = ((h ^ c) * 0x100000001b3) & M64
        g = ((g * 0x100000001b3) & M64) ^ c
    out['fnv1a64'] = h; out['fnv1_64'] = g
    return out


def _k_init(K, K47):
    G['K'] = K; G['K47'] = K47


def _k_work(chunk):
    K, K47, out = G['K'], G['K47'], collections.Counter()
    for s in chunk:
        for n, h in _algos(s).items():
            if h in K: out[(n, 'full')] += 1
            if (h & ((1 << 47) - 1)) in K47: out[(n, 'low47')] += 1
    return out


def keys64_report(typ64, ids, toks, a, log):
    K = set(typ64); K47 = {k & ((1 << 47) - 1) for k in K}
    cands = [t for t in toks if len(t) <= 100] + ids + ['IsGoldSkullDead_' + i for i in ids]
    labels = []
    try:
        for e in json.load(open(a.keys64, encoding='utf-8')): labels.append(e.get('label', '')); labels.append(e['key'])
    except Exception: pass
    cands += [l for l in labels if l]
    known = {int(e['key'], 16) for e in json.load(open(a.keys64, encoding='utf-8'))} if os.path.exists(a.keys64) else set()
    chunks = [cands[i:i + 50000] for i in range(0, len(cands), 50000)]
    tot = collections.Counter()
    with mp.Pool(a.procs, initializer=_k_init, initargs=(K, K47)) as pool:
        for o in pool.imap_unordered(_k_work, chunks): tot.update(o)
    idset = {int(i) & M64 for i in ids}
    rel = {'equalsPlacementId': sum(1 for k in K if k in idset),
           'equalsPlacementIdXor2': sum(1 for k in K if k not in idset and (k ^ 2) in idset)}
    rel['explainedByPlacementIdOrXor2'] = rel['equalsPlacementId'] + rel['equalsPlacementIdXor2']
    other = {int(t) for t in toks if t.isdigit() and 15 <= len(t) <= 20} - idset
    rel['unexplainedEqualOtherDecimalInData'] = sum(1 for k in K if k not in idset and (k ^ 2) not in idset and (k in other or (k ^ 2) in other))
    rel['unexplained'] = len(K) - rel['explainedByPlacementIdOrXor2']
    pair = sum(1 for k in K if (k ^ 2) in K)
    out = {
        'keys': len(K), 'knownRepoKeys': len(known & K), 'repoKeysInTable': len(known & K),
        'candidateStrings': len(cands),
        'algorithmsTested': sorted({n for n, _ in tot} | set(_algos('x').keys())),
        'hashHits': {'%s/%s' % k: v for k, v in tot.items()},
        'placementIdRelation': rel, 'keysWhoseXor2PartnerIsAlsoAKey': pair,
        'repoKeysEqualPlacementId': sum(1 for k in known if k in idset),
        'repoKeysEqualPlacementIdXor2': sum(1 for k in known if k not in idset and (k ^ 2) in idset),
    }
    log('keys64', out['hashHits'], rel)
    return out


if __name__ == '__main__':
    main()
