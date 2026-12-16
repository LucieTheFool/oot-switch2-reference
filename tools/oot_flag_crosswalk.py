#!/usr/bin/env python3
"""Build data/oot-original-flag-crosswalk.json from a zeldaret/oot checkout.

Usage: python tools/oot_flag_crosswalk.py OOT_CLONE [--output FILE] [--check]
Reads only include/save.h and include/item.h (flag index macros and enums).
Only facts (names and bit positions) are recorded; nothing is copied.
Matches to our keys come from MATCHES below (hand-made, semantic) and are
verified against data/keys/*.json at build time.
"""
import argparse, json, re, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FLAG_RE = re.compile(r'^#define (EVENTCHKINF|ITEMGETINF|INFTABLE|EVENTINF)_([A-Z0-9_]+)\s+(0x[0-9A-Fa-f]+|[A-Z0-9_]+)\b')
CATEGORY = {'EVENTCHKINF': 'eventChkInf', 'ITEMGETINF': 'itemGetInf',
            'INFTABLE': 'infTable', 'EVENTINF': 'eventInf'}
SKIP_SUFFIX = ('SHIFT', 'MASK')
UNNAMED = re.compile(r'^([0-9A-F]{2,3}(_UNUSED)?|HORSES_0[0-9A-F]|INGO_RACE_0F)$')

# (original category, original name) -> (key name in our data, basis)
MATCHES = {}
MATCH_FILE = Path(__file__).with_name('oot_flag_crosswalk_matches.json')


def parse_save(text):
    consts, order = {}, []
    for line in text.splitlines():
        m = FLAG_RE.match(line)
        if not m:
            continue
        fam, name, val = m.groups()
        if name.endswith(SKIP_SUFFIX) or name.startswith('INDEX') or '_INDEX_' in name:
            continue
        full = f'{fam}_{name}'
        if val.startswith('0x'):
            v = int(val, 16)
        elif val in consts:
            v = consts[val][1]
        else:
            continue
        consts[full] = (fam, v)
        order.append((fam, name, v, val if not val.startswith('0x') else None))
    return order


def parse_enum(text, enum):
    m = re.search(r'typedef enum %s \{(.*?)\} %s;' % (enum, enum), text, re.S)
    return [(n, int(v, 16)) for v, n in re.findall(r'/\* (0x[0-9A-F]+) \*/\s+([A-Z0-9_]+)', m.group(1))]


def our_keys():
    keys = {}
    for f in sorted((ROOT / 'data' / 'keys').glob('*.json')):
        if f.name == 'index.json':
            continue
        for r in json.loads(f.read_text(encoding='utf-8')):
            if r.get('name'):
                keys[r['name']] = r['hash']
    return keys


def build(clone, revision=None):
    clone = Path(clone)
    save = (clone / 'include' / 'save.h').read_text(encoding='utf-8', errors='replace')
    item = (clone / 'include' / 'item.h').read_text(encoding='utf-8', errors='replace')
    try:
        head = subprocess.run(['git', '-C', str(clone), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    except OSError:
        head = ''
    head = revision or head
    matches = json.loads(MATCH_FILE.read_text(encoding='utf-8'))
    keys = our_keys()
    rows = []
    for fam, name, v, alias in parse_save(save):
        cat = CATEGORY[fam]
        rows.append(dict(category=cat, name=f'{fam}_{name}', index=v >> 4, bit=v & 0xF,
                         value=v, named=not UNNAMED.match(name), aliasOf=alias))
    for nm, v in parse_enum(item, 'QuestItem'):
        rows.append(dict(category='questItems', name=nm, index=None, bit=v,
                         value=v, named=True, aliasOf=None))
    for nm, v in parse_enum(item, 'DungeonItem'):
        rows.append(dict(category='dungeonItems', name=nm, index=None, bit=v, value=v, named=True, aliasOf=None))
    out = []
    for r in rows:
        m = matches.get(f"{r['category']}:{r['name']}")
        row = dict(category=r['category'], name=r['name'], index=r['index'], bit=r['bit'],
                   named=r['named'], ourKeys=None, ourKeyNames=None, hash64=None, basis=None, confidence=None, evidence=None)
        if m:
            names = m['keys']
            missing = [n for n in names if n not in keys]
            if missing:
                raise SystemExit(f'match for {r["name"]} names unknown keys: {missing}')
            row.update(ourKeys=[keys[n] for n in names], ourKeyNames=names, basis=m['basis'],
                       confidence=m['confidence'], evidence=m['evidence'])
        out.append(row)
    return head, out


def write_doc(doc, path):
    rows, c, src = doc['rows'], doc['counts'], doc['source']
    L = ['# Original N64 flag names vs our keys', '',
         '[Machine-readable crosswalk](../data/oot-original-flag-crosswalk.json) · generator `tools/oot_flag_crosswalk.py` · tests `tools/test_oot_flag_crosswalk.py`', '',
         f"Source: [zeldaret/oot](https://github.com/zeldaret/oot) at `{src['revision']}` (2026-12-09), files `include/save.h` and `include/item.h`. "
         'The repository has no licence file at its root and GitHub reports no licence; it is a decompilation of a commercial game, so only names and bit positions are recorded here, in our own words. '
         'The original is the 2-byte N64 layout; the Switch 2 remake stores named keys, so a match is a naming and meaning link, never a proof that the remake keeps the same bit.', '',
         '## Counts', '',
         f"- Originals scanned: **{c['scanned']}** ({c['named']} carry a descriptive name; the rest are numbered placeholders)",
         f"- Matched to at least one of our keys: **{c['matched']}** (all `likely` or `guess`)",
         f"- Unmatched (`null`): **{c['unmatched']}**", '']
    cats = {}
    for r in rows:
        d = cats.setdefault(r['category'], [0, 0, 0])
        d[0] += 1; d[1] += bool(r['named']); d[2] += bool(r['ourKeys'])
    L += ['| Category | Scanned | Named | Matched |', '|---|---|---|---|']
    L += [f'| `{k}` | {v[0]} | {v[1]} | {v[2]} |' for k, v in cats.items()]
    L += ['', '`eventChkInf`, `itemGetInf`, `infTable`, `eventInf` are u16 arrays (index = flag >> 4, bit = flag & 15). `questItems` and `dungeonItems` are bit positions in the quest-status and per-dungeon bitfields. '
          'Scene switch, collect and chest flags and Gold Skulltula bits are addressed by scene and number in the original and have no name table, so they are not rows here.', '',
          '## Matches', '', '| Original | Index/bit | Our key(s) | Conf. | Basis |', '|---|---|---|---|---|']
    for r in rows:
        if r['ourKeys']:
            ib = f"{r['index']}/{r['bit']}" if r['index'] is not None else f"bit {r['bit']}"
            ks = ', '.join(f'`{h}` {n}' for h, n in zip(r['ourKeys'], r['ourKeyNames']))
            L.append(f"| `{r['name']}` | {ib} | {ks} | {r['confidence']} | {r['basis']}. {r['evidence']} |")
    L += ['', '## Named originals with no match', '', 'No key of ours has the same event, item or place by name or description. Listed so a later key discovery can be linked.', '']
    for r in rows:
        if r['named'] and not r['ourKeys']:
            ib = f"{r['index']}/{r['bit']}" if r['index'] is not None else f"bit {r['bit']}"
            L.append(f"- `{r['name']}` ({ib})")
    L += ['', 'Numbered placeholders without a name are in the JSON only.', '']
    Path(path).write_text('\n'.join(L), encoding='utf-8')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('clone')
    ap.add_argument('--revision', help='commit id to record if git cannot be run')
    ap.add_argument('--output', default=str(ROOT / 'data' / 'oot-original-flag-crosswalk.json'))
    a = ap.parse_args()
    head, rows = build(a.clone, a.revision)
    named = [r for r in rows if r['named']]
    doc = dict(source=dict(repo='zeldaret/oot', revision=head, files=['include/save.h', 'include/item.h']),
               counts=dict(scanned=len(rows), named=len(named),
                           matched=sum(1 for r in rows if r['ourKeys']),
                           unmatched=sum(1 for r in rows if not r['ourKeys'])),
               rows=rows)
    Path(a.output).write_text(json.dumps(doc, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    write_doc(doc, ROOT / 'docs' / 'oot-original-flag-crosswalk.md')
    print(doc['counts'])


if __name__ == '__main__':
    main()
