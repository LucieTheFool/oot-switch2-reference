#!/usr/bin/env python3
"""Generate the save-editor comparison from three pinned local Git clones.

Run from the reference root: python3 tools/save_editor_coverage.py CLONE_ROOT
Prints JSON to stdout. Reads committed upstream blobs; never runs editor code.
"""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import re
import subprocess

SOURCES = (
    ('Traiver/OOT-SW2SE', '738bd1dd1736e7754ae3358301f67bb88bf1f448', 'MIT'),
    ('mrissaoussama/oot26-save-editor', 'fe630bb3539c88c5525d3e37bc36bd0c203e2815', None),
    ('ZhaowTao/oot-sw2-save', '34f453c37968f88354eec5c3340cfe646c5398e8', 'MIT'),
)
REFERENCE_BASE = 'cb1d0ad634622a84cb7ec7f9afa8bee2dbc6f3d9'
SAVE_FILES = {0: 'progress.sav', 1: 'option.sav', 2: 'caption.sav', 3: 'account.sav'}
PROGRESS, OPTION, CAPTION, ACCOUNT = SAVE_FILES.values()
SENTINELS = {0xA3DB7114: PROGRESS, 0xA60BA395: OPTION, 0x26F3523B: CAPTION, 0xBE9F04BD: ACCOUNT}
MASK32 = (1 << 32) - 1
MASK64 = (1 << 64) - 1


def murmur3(name):
    data = name.encode('utf-8')
    h = 0

    def rotate(n, count):
        return ((n << count) | (n >> (32 - count))) & MASK32

    def mix(word):
        return (rotate((word * 0xCC9E2D51) & MASK32, 15) * 0x1B873593) & MASK32

    aligned = len(data) // 4 * 4
    for i in range(0, aligned, 4):
        h = (rotate(h ^ mix(int.from_bytes(data[i:i + 4], 'little')), 13) * 5 + 0xE6546B64) & MASK32
    h ^= mix(int.from_bytes(data[aligned:], 'little')) ^ len(data)
    h = ((h ^ (h >> 16)) * 0x85EBCA6B) & MASK32
    h = ((h ^ (h >> 13)) * 0xC2B2AE35) & MASK32
    return h ^ (h >> 16)


def fnv1a64(name):
    h = 0xCBF29CE484222325
    for byte in name.encode('utf-8'):
        h = ((h ^ byte) * 0x100000001B3) & MASK64
    return h


def hex_key(value, bits=32):
    if not 0 <= value < 1 << bits:
        raise ValueError(f'{value} is not u{bits}')
    return f'0x{value:0{bits // 4}X}'


def git(directory, *args):
    return subprocess.check_output([os.environ.get('GIT_EXECUTABLE', 'git'), '-C', str(directory), *args]).decode('utf-8')


def source_blob(root, source, path):
    repo, commit, _ = source
    clone = root / repo.split('/')[-1]
    return git(clone, 'show', f'{commit}:{path}')


def reference_index():
    refs = defaultdict(dict)

    def add(bits, key, path, row):
        tag = hex_key(int(key, 16), bits)
        refs[tag].setdefault(path, []).append(row)

    def at_base(path):
        return json.loads(git(Path.cwd(), 'show', f'{REFERENCE_BASE}:{path}'))

    for path in git(Path.cwd(), 'ls-tree', '-r', '--name-only', REFERENCE_BASE, '--', 'data/keys').splitlines():
        if path.endswith('.json') and path != 'data/keys/index.json':
            for row in at_base(path):
                add(32, row['hash'], path, row)
    known_at_base = set(refs)
    # Keys registered after the snapshot count as known too. Names and leads stay as they were at the snapshot.
    for path in sorted(Path('data/keys').glob('*.json')):
        if path.stem != 'index':
            for row in json.loads(path.read_text(encoding='utf-8')):
                if hex_key(int(row['hash'], 16)) not in known_at_base:
                    add(32, row['hash'], path.as_posix(), row)
    for row in at_base('data/keys64.json'):
        add(64, row['key'], 'data/keys64.json', row)

    items = at_base('data/items.json')
    for item in items['entries']:
        for row in item['keys'].values():
            add(32, row['hash'], 'data/items.json', row)
    for group in items['capacityGroups']:
        add(32, group['capacityHash'], 'data/items.json', {'name': group['capacityKey'], 'type': 'Int'})
    for mask in items['amiibo']['masks']:
        for field, tag in [('ownedKey', 'Bool'), ('countKey', 'Int')]:
            name = mask[field]
            add(32, hex_key(murmur3(name)), 'data/items.json', {'name': name, 'type': tag})
    return refs


# Meaning/type evidence from specific reads, not text copied from the editor UI.
CAPTION_FIELDS = {
    0x1E55ECC5: ('Int', 'Current health shown on the slot card, in quarter hearts.'),
    0x74BD05D0: ('Int', 'Maximum health shown on the slot card, in quarter hearts.'),
    0x19F26B6A: ('Int', 'Current magic mirrored into the slot preview.'),
    0x943F8EC3: ('Int', 'Maximum magic mirrored into the slot preview.'),
    0xA9557547: ('Int', 'Rupees mirrored into the slot preview.'),
    0x9811A3F7: ('Int', 'Year in the slot timestamp.'),
    0xDFD840D3: ('Int', 'Month in the slot timestamp.'),
    0xBD46F485: ('Int', 'Day of the month in the slot timestamp.'),
    0x23F3D75E: ('Int', 'Hour in the slot timestamp.'),
    0x27853BF7: ('Int', 'Minute in the slot timestamp.'),
    0x5EE50BED: ('Int', 'Second in the slot timestamp.'),
    0x25F03CAA: ('Bool', 'Distinguishes automatic saves from manual saves.'),
    0x63696A32: ('Binary', 'Slot preview image, stored as a length-prefixed JPEG.'),
    0x8B26618E: ('Vector3', 'Save position for the caption map marker.'),
    0xF74E0E8E: ('String64', 'Location identifier displayed for the slot.'),
    0x0CCCC6CD: ('String64', 'Folder and stage path for the saved location.'),
}
PROGRESS_FIELDS = {
    0xA77921D7: ('Int', 'Current rupee balance.'),
    0xE0010A50: ('Int', 'Saved rupee limit; the editor preserves a custom limit until a standard wallet is chosen.'),
    0x3E42AFFA: ('String64', 'Equipped wallet identifier.'),
    0x61466C21: ('Float', 'Maximum diving depth in metres, separate from scale inventory.'),
    0x31AB5580: ('Int', 'Current health in quarter hearts.'),
    0xFBE01DA1: ('Int', 'Maximum health in quarter hearts.'),
    0x76B18200: ('Int', 'Current magic; Traiver displays one point per ten stored units.'),
    0x12D63A97: ('Int', 'Magic capacity; Traiver uses 240 and 480 raw for single and double magic.'),
    0x7CE1CB81: ('String64', 'Equipped hand armour identifier, separate from gauntlet inventory.'),
    0x1D6189DA: ('String64', 'Current stage identifier used on the slot card.'),
    0x36AADC2D: ('Bool', 'Checklist flag for clearing the barriers in the final castle.'),
    0x5E671D92: ('Int', 'Pouch stock entry set when the editor grants the first magic upgrade.'),
    0x5F043856: ('Int', 'Pouch stock entry set when the editor grants the second magic upgrade.'),
}
VOICE_KEY = 0xA2DCDC9D
VOICE_NAME = 'OptionData.VoiceLanguage'


def make_row(key, name, kind, file, evidence, *, meaning=None, aliases=(), partial=None):
    labelled = [(candidate, hex_key(murmur3(candidate))) for candidate in (name, *aliases) if candidate]
    verified = [candidate for candidate, computed in labelled if computed == hex_key(key)]
    rejected = [dict(name=candidate, computedHash=computed) for candidate, computed in labelled if candidate not in verified]
    row = dict(hash=hex_key(key), name=name, type=kind, file=file,
               confidence='likely' if verified or meaning else 'guess', evidence=evidence,
               editorMeaning=meaning)
    if verified:
        row['verifiedNames'] = verified
    if rejected:
        row['unverifiedNames'] = rejected
    if partial is not None:
        row['partialName'] = partial
    if meaning is None and name:
        for pattern, interpretation in (
            (r'^IsGet\.', 'Item acquisition flag.'),
            (r'^PouchData\..+\.StockNum$', 'Item quantity in the pouch.'),
            (r'^HavePlayedGetEvent\.', 'Whether the item acquisition presentation has played.'),
            (r'^IsTreasureBoxOpen\.', 'Chest opening flag.'),
            (r'^HavePlayed', 'Tracks prior playback of the named event or interaction.'),
            (r'^HaveTalked', 'Tracks whether the named conversation occurred.'),
            (r'^DungeonRoomStep\.', 'Room-specific progress or state.'),
            (r'^Step_', 'Step in the named sequence.'),
            (r'^CaptionData\.Item\.', 'Item indicator in the slot preview.'),
            (r'^IsLastSelectedMQMode$', 'Remembers the last-selected quest mode.'),
        ):
            if re.search(pattern, name):
                row['nameInterpretation'] = interpretation
                break
    return row


def traiver(root):
    source = SOURCES[0]
    html = source_blob(root, source, 'editor.html')
    match = re.search(r'<script id="catalog" type="application/json">([^<]+)</script>', html)
    if match is None:
        raise ValueError('Missing Traiver catalog')
    catalog = json.loads(match[1])
    fields = {}
    for key, type_id, *names in catalog['fields']:
        kind = catalog['types'][type_id]
        assert key not in fields
        if key in SENTINELS:
            assert kind == 'Unknown'
            continue
        fields[key] = make_row(key, names[0] if names else None, kind, PROGRESS,
                               'editor.html#catalog.fields')
    for key, *_ in catalog['inventory']:
        fields[key].update(editorMeaning='Item stock read by the inventory controls.', confidence='likely')
    for stocks, acquired, related, _ in catalog['registrations']:
        for key in stocks:
            assert key in fields
        for key, meaning in [(acquired, 'Item acquisition flag used by inventory registration.'),
                             (related, 'Companion flag used by inventory registration.')]:
            fields[key].update(editorMeaning=meaning, confidence='likely')
    # Constants used by quantity, capacity, bottle, equipment and checklist controls.
    for start, end, meaning in (
        ('const wallets', 'const capacityGroups', 'Pouch stock selecting a wallet tier.'),
        ('const supplies', 'const smallKeys', 'Supply quantity in the inventory.'),
        ('const smallKeys', 'const bottleSlots', 'Remaining small keys for the corresponding dungeon.'),
        ('const equippedItemFields', 'function removalIssue', 'Equipped item checked before the editor removes stock.'),
        ('{ label: "Songs"', '.map(([name, flag])', 'Song acquisition flag used by the completion checklist.'),
    ):
        section = html[html.index(start):html.index(end, html.index(start))]
        for value in re.findall(r'0x[0-9a-fA-F]{8}\b', section):
            fields[int(value, 16)].update(editorMeaning=meaning, confidence='likely')
    section = html[html.index('const bottleSlots'):html.index('const emptyBottle')]
    for i, value in enumerate(re.findall(r'0x[0-9a-fA-F]{8}\b', section)):
        meaning = ('Bottle inventory quantity.', 'Whether the bottle slot is active.', 'Contents of the bottle slot.')[i % 3]
        fields[int(value, 16)].update(editorMeaning=meaning, confidence='likely')
    section = html[html.index('const capacityGroups'):html.index('const supplies')]
    for kind, value in re.findall(r'(hash: |nameHash: |\[\d+, )0x([0-9a-fA-F]{8})', section):
        meaning = {'hash: ': 'Ammo capacity enforced by the editor.',
                   'nameHash: ': 'Identifier for the current capacity upgrade.'}.get(kind, 'Stock entry used to register the capacity upgrade.')
        fields[int(value, 16)].update(editorMeaning=meaning, confidence='likely')
    named_uses = PROGRESS_FIELDS | {
        VOICE_KEY: ('Enum', 'Spoken dialogue language selected in the options.'),
    } | {k: v for k, v in CAPTION_FIELDS.items() if k not in (0x8B26618E, 0xF74E0E8E, 0x0CCCC6CD)}
    for key, (kind, meaning) in named_uses.items():
        file = OPTION if key == VOICE_KEY else CAPTION if key in CAPTION_FIELDS else PROGRESS
        if key not in fields:
            fields[key] = make_row(key, None, kind, file, 'editor.html (field-specific control)', meaning=meaning)
        else:
            assert fields[key]['type'] == kind, (hex_key(key), fields[key]['type'], kind)
            fields[key].update(editorMeaning=meaning, confidence='likely')
    assert murmur3(VOICE_NAME) == VOICE_KEY
    fields[VOICE_KEY]['candidateName'] = VOICE_NAME
    fields[VOICE_KEY]['candidateNameEvidence'] = 'Audit-derived from the option naming pattern; Murmur3 resolves to the field the editor reads and writes.'
    # The rest of the eight-digit literals must be enum values, ZIP/CRC/header constants, or masks.
    other_values = {0x002D80EB, 0x01020304, 0x02014B50, 0x04034B50, 0x06054B50, 0xEDB88320, 0xFFFFFFFF}
    for start, end in [('const emptyBottle', 'const quantityFields'), ('const voiceLanguages', 'function readSave')]:
        section = html[html.index(start):html.index(end)]
        other_values.update(int(value, 16) for value in re.findall(r'0x[0-9a-fA-F]{8}\b', section))
    assert {int(value, 16) for value in re.findall(r'0x[0-9a-fA-F]{8}\b', html)} <= fields.keys() | other_values
    return list(fields.values())


def oot26(root):
    source = SOURCES[1]
    db = json.loads(source_blob(root, source, 'oot_flags_db.json'))
    names, meta, partial, actors = (db[k] for k in ('names', 'meta', 'partial', 'actor'))
    known = names.keys() | meta.keys() | partial.keys() | actors.keys() | db['enum'].keys()
    gui_meanings = {
        'Sequence_CurrentBanc': 'Map selected when loading the save.',
        'PlayerStatus.Life': 'Current health; the overview displays raw units divided by 16.',
        'PlayerStatus.MaxLife': 'Maximum health; the overview displays raw units divided by 16.',
        'PlayerStatus.MP': 'Current magic shown in the player overview.',
        'PlayerStatus.MPMax': 'Magic capacity shown in the player overview.',
        'PlayerStatus.CurrentRupee': 'Current rupee balance shown in the player overview.',
        '?f80f8077.Rupee': 'Saved rupee limit shown in the player overview.',
        'PouchData.Obj_Heart_Piece.StockNum': 'Heart piece count shown in the player overview.',
        'PouchData.Item_Token_Gold.StockNum': 'Gold Skulltula token count shown in the player overview.',
        '?e7162146.PlayTime': 'Play time displayed in hours and minutes.',
        '?e7162146.TreasureBoxCount': 'Total chests opened shown in the player overview.',
        '?e7162146.DefeatTotal': 'Total enemies defeated shown in the player overview.',
        'PlayerStatus.EquipWeapon': 'Equipped weapon identifier.',
        'PlayerStatus.EquipShield': 'Equipped shield identifier.',
        'PlayerStatus.EquipArmor': 'Equipped tunic identifier.',
        'PlayerStatus.EquipBoot': 'Equipped boots identifier.',
        'PlayerStatus.EquipOcarina': 'Equipped ocarina identifier.',
        'PlayerStatus.LiftGrade': 'Strength tier shown in the player overview.',
        'PlayerStatus.SavePos': 'Position loaded when opening the save.',
        'PlayerStatus.SavePosRadY': 'Facing angle loaded when opening the save.',
        'Player_Pos_For_Map': 'Player position used by the pause map.',
        'CaptionData.Life': 'Current health mirrored into the slot card; the overview divides by 16.',
        'CaptionData.MaxLife': 'Maximum health mirrored into the slot card; the overview divides by 16.',
        'CaptionData.GoldToken': 'Gold Skulltula count shown on the slot card.',
        'CaptionData.IsClear': 'Game-clear flag shown on the slot card.',
    }
    caption_ui = {k: v[1] for k, v in CAPTION_FIELDS.items()
                  if k not in (0x8B26618E, 0x0CCCC6CD, 0x5EE50BED, 0x1E55ECC5, 0x74BD05D0)}
    rows = []
    for raw in sorted(known, key=int):
        key = int(raw)
        kind, index, _, default = meta.get(raw, (None, None, None, None))
        if kind == 'BoolExp' or index == -1 or key in SENTINELS:
            continue
        # Only the editor's explicit interpretations; not an expansion of every name into prose.
        if key in (0x8773F02D, 0x4A6BDB7D):
            fallback = {0x8773F02D: 'Last ground position, updated by the spawn editor.',
                        0x4A6BDB7D: 'Second map-name field, updated by the spawn editor.'}
            inferred_type = {0x8773F02D: 'Vector3', 0x4A6BDB7D: 'String32'}
            row = make_row(key, names.get(raw), kind or inferred_type[key], SAVE_FILES.get(index, PROGRESS),
                           'oot_flags_db.json; ootsave_gui.py (spawn controls)', meaning=fallback[key], partial=partial.get(raw))
        else:
            meaning = gui_meanings.get(names.get(raw) or partial.get(raw)) or caption_ui.get(key)
            evidence = 'oot_flags_db.json; ootsave_gui.py (slot or player overview)' if meaning else 'oot_flags_db.json'
            row = make_row(key, names.get(raw), kind, SAVE_FILES.get(index), evidence, meaning=meaning, partial=partial.get(raw))
        if kind in {'Bool', 'Int', 'UInt', 'Int64', 'UInt64', 'Float'} and type(default) in (bool, int, float):
            row['editorDefault'] = default
        elif kind == 'Enum' and isinstance(default, str):
            row['editorDefault'] = 0 if not default else murmur3(default)
            if default:
                row['editorDefaultEncoding'] = 'Murmur3 of the editor default label'
        if key == VOICE_KEY:
            row['candidateName'] = VOICE_NAME
            row['candidateNameEvidence'] = 'Audit-derived spelling hashes to this editor’s option Enum and Traiver’s dialogue-language control.'
        if raw in actors:
            # A UI annotation is not an internal key name.
            label = actors[raw].split(' @ ', 1)
            if len(label) == 2:
                row['placementHint'] = dict(actor=label[0], scene=label[1])
        rows.append(row)
    for label_hash, label in db['bkey'].items():
        key = int(label_hash, 16)
        match = re.fullmatch(r'(.+) @ (.+) \(\+(\d+)\)', label)
        if match is None:
            raise ValueError(f'Unexpected placement label for {label_hash}')
        actor, scene, offset = match.groups()
        candidate = fnv1a64(label)
        row = dict(hash=hex_key(key, 64), name=label if candidate == key else None,
                   type='Bool64bitKey', file=PROGRESS, confidence='guess', evidence='oot_flags_db.json#bkey; ootcore.py (numeric flag list)',
                   editorMeaning='Placed-object flag; the editor supplies an actor, scene and relative index but no per-flag behavior.',
                   placementHint=dict(actor=actor, scene=scene, relativeIndex=int(offset)),
                   labelFNV1a64=hex_key(candidate, 64))
        rows.append(row)
    excluded = Counter('computed' if val[0] == 'BoolExp' else 'runtime' for val in meta.values()
                       if val[0] == 'BoolExp' or val[1] == -1)
    return rows, dict(sorted(excluded.items()))


def zhaowtao(root):
    src = SOURCES[2]
    names = json.loads(source_blob(root, src, 'ootsw2/data/fields.json'))
    by_id = defaultdict(list)
    for name, key in names.items():
        by_id[key].append(name)
    typed: dict[int, tuple[str | None, str]] = {
        key: PROGRESS_FIELDS[key] for key in (0xA77921D7, 0x61466C21, 0x31AB5580, 0x7CE1CB81)
    }
    typed[0x7CE1CB81] = ('String64', 'Equipped hand armour identifier.')
    for name, kind, meaning in (
        ('PouchData.Item_Scale_Gold.StockNum', 'Int', 'Gold scale inventory quantity, which does not set diving depth.'),
        ('PouchData.Armor_Child_Mask_Bunny.StockNum', 'Int', 'Bunny Hood inventory quantity, separate from acquisition history.'),
        ('IsGet.Armor_Child_Mask_Bunny', 'Bool', 'Bunny Hood acquisition history; selling the mask need not clear this flag.'),
        ('IsAfterSell_Mask_Bunny', 'Bool', 'Tracks the Bunny Hood sale for mask shop progression.'),
        ('HappyMaskShop_FirstTimeTalk', None, 'One of the fields driving mask shop progression.'),
        ('HappyMaskShop_RentedMaskChoice', None, 'One of the fields driving mask shop progression.'),
    ):
        typed[murmur3(name)] = (kind, meaning)
    for name, description in {
        'EquipWeapon': 'Equipped sword identifier.', 'EquipShield': 'Equipped shield identifier.',
        'EquipBoot': 'Equipped boots identifier.', 'EquipArmor': 'Equipped tunic identifier.',
        'EquipHeadArmor': 'Equipped head armour identifier.', 'EquipOcarina': 'Equipped ocarina identifier.',
    }.items():
        typed[murmur3('PlayerStatus.' + name)] = ('String64', description)
    caption_keys = (0x8B26618E, 0xF74E0E8E, 0x0CCCC6CD, 0x25F03CAA,
                    0x9811A3F7, 0xDFD840D3, 0xBD46F485, 0x23F3D75E, 0x27853BF7)
    rows = []
    for key in sorted(by_id.keys() | set(typed) | set(caption_keys)):
        if key in SENTINELS:
            continue
        names = sorted(by_id[key], key=lambda s: (murmur3(s) != key, s))
        if key in caption_keys:
            kind, meaning = CAPTION_FIELDS[key]
            evidence = 'ootsw2/savedir.py; docs/FORMAT.md §4.4'
            # The documentation describes unsigned words, not section-tagged GameData types.
            if kind in ('Int', 'Bool'):
                kind = 'u32'
            file = CAPTION
        elif key in typed:
            kind, meaning = typed[key]
            evidence = 'docs/FORMAT.md; docs/DISCOVERY.md; ootsw2/data/fields.json'
            file = PROGRESS
        else:
            kind = meaning = file = None
            evidence = 'ootsw2/data/fields.json (name dictionary; no type or file metadata)'
        rows.append(make_row(key, names[0] if names else None, kind, file, evidence,
                             meaning=meaning, aliases=names[1:]))
    return rows


def attach_comparison(refs, rows):
    matched, missing, conflicts = [], [], []
    seen = set()
    for row in sorted(rows, key=lambda row: (len(row['hash']), row['hash'])):
        key = row['hash']
        assert key not in seen, key
        seen.add(key)
        local = refs.get(key)
        if local is None:
            missing.append(row)
            continue
        matched.append(row | {'referenceFiles': list(local)})
        local_keys = [item for path, items in local.items() if path != 'data/items.json' for item in items]
        local_types = sorted({item['type'] for item in local_keys if item.get('type')})
        local_names = sorted({item['name'] for item in local_keys if item.get('name')})
        local_defaults = [item['default'] for item in local_keys if 'default' in item]
        local_files = sorted({SAVE_FILES.get(item['saveFile'], 'runtime') for item in local_keys if 'saveFile' in item})
        kind = row['type']
        issues = {}
        if kind and kind != 'u32' and local_types and kind not in local_types:
            issues.update(editorType=kind, referenceTypes=local_types)
        if row.get('verifiedNames') and local_names and not set(row['verifiedNames']).intersection(local_names):
            issues.update(editorNames=row['verifiedNames'], referenceNames=local_names)
        if row['file'] and local_files and row['file'] not in local_files:
            issues.update(editorFile=row['file'], referenceScopes=local_files)
        numeric_defaults = [int(value) if kind in ('Int64', 'UInt64') and isinstance(value, str)
                            and re.fullmatch(r'-?\d+', value) else value for value in local_defaults]
        if ('editorDefault' in row and kind in local_types and numeric_defaults
                and all(type(value) in (bool, int, float) for value in numeric_defaults)
                and row['editorDefault'] not in numeric_defaults):
            issues.update(editorDefault=row['editorDefault'], referenceDefaults=numeric_defaults)
        if key == '0x0B7F5726' and row.get('verifiedNames') == ['L.pvr']:
            issues.update(editorNames=row['verifiedNames'], note='The filename-shaped hash preimage has no supplied link to the reference’s observed rupees-earned counter.')
        if issues:
            conflicts.append(dict(hash=key, confidence='guess', evidence=row['evidence'], **issues))
    stats = dict(editorFields=len(seen), matched=len(matched), missingFromReference=len(missing),
                 referenceFieldsAbsentFromEditor=len(refs.keys() - seen),
                 matchedByWidth=dict(u32=sum(len(r['hash']) == 10 for r in matched),
                                     u64=sum(len(r['hash']) == 18 for r in matched)),
                 missingByScope=dict(sorted(Counter(r['file'] or 'unspecified' for r in missing).items())),
                 missing64Bit=sum(len(r['hash']) == 18 for r in missing),
                 unverifiedNames=sum(len(r.get('unverifiedNames', [])) for r in rows))
    return dict(counts=stats, matched=matched, missing=missing, referenceConflicts=conflicts)


def key_leads(refs, editors):
    candidates = defaultdict(lambda: defaultdict(list))
    for editor in editors:
        blocked = {r['hash'] for r in editor['referenceConflicts']}
        for row in editor['matched']:
            key = row['hash']
            if key in blocked or len(key) != 10:
                continue
            for name in row.get('verifiedNames', []):
                candidates[key][name].append(editor['repository'].split('github.com/', 1)[1])

    leads = []
    for key, names in sorted(candidates.items()):
        if len(names) != 1:
            continue
        name, sources = next(iter(names.items()))
        for path, rows in refs[key].items():
            if not path.startswith('data/keys/') or any(row.get('name') for row in rows):
                continue
            leads.append(dict(hash=key, referenceFile=path, kind='name', candidateName=name,
                              confidence='likely', sources=sources,
                              evidence='The source spells the key this way and Murmur3 x86-32 (seed 0) reproduces the reference hash.'))
    leads.append(dict(hash='0x12D63A97', referenceFile='data/keys/player-status.json', kind='meaning',
                      confidence='likely', sources=['Traiver/OOT-SW2SE'],
                      evidence='The editor uses 240 raw units for single magic and 480 for double magic. Double magic still needs a reference save diff.'))
    return leads


def cross_type_notes(editors):
    reported = defaultdict(dict)
    for editor in editors:
        repo = editor['repository'].split('github.com/', 1)[1]
        for row in editor['matched'] + editor['missing']:
            if row['type']:
                reported[row['hash']][repo] = row['type']
    return [dict(hash=key, reportedTypes=types, confidence='likely',
                 evidence='The CLI reads unsigned words; the other editors label the GameData value type.'
                          if 'u32' in types.values() else 'Different type labels in the pinned sources.')
            for key, types in sorted(reported.items()) if len(set(types.values())) > 1]


def coverage(root):
    refs = reference_index()
    rows26, excluded26 = oot26(root)
    editors = []
    unique_missing = set()
    for source, rows, excluded in zip(SOURCES, (traiver(root), rows26, zhaowtao(root)), ({}, excluded26, {})):
        repo, commit, license_id = source
        comparison = attach_comparison(refs, rows)
        unique_missing.update(row['hash'] for row in comparison['missing'])
        editors.append(dict(repository=f'https://github.com/{repo}', commit=commit, license=license_id,
                            excludedNonSave=excluded, **comparison))
    return dict(gameVersion='1.1.1', comparisonBase=REFERENCE_BASE,
                referenceCounts=dict(u32=sum(len(h) == 10 for h in refs), u64=sum(len(h) == 18 for h in refs)),
                distinctMissingCounts=dict(u32=sum(len(h) == 10 for h in unique_missing),
                                           u64=sum(len(h) == 18 for h in unique_missing)),
                crossEditorTypeNotes=cross_type_notes(editors), keyLeads=key_leads(refs, editors),
                editors=editors)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('clone_root', type=Path)
    parser.add_argument('--check', action='store_true', help='compare with the checked-in JSON instead of printing')
    args = parser.parse_args()
    result = coverage(args.clone_root)
    if args.check:
        actual = json.loads(Path('data/save-editor-coverage.json').read_text(encoding='utf-8'))
        if result != actual:
            parser.exit(1, 'Coverage differs from data/save-editor-coverage.json\n')
        print('Coverage matches all three pinned snapshots.')
    else:
        # Keep one record per line so ID searches and reviews do not need a JSON formatter.
        text = json.dumps(result, indent=2, ensure_ascii=True)
        for field in ('matched', 'missing', 'referenceConflicts'):
            pattern = rf'("{field}": \[\n)(.*?)(\n      \])'
            def compact(match):
                records = json.loads('[' + match[2] + ']')
                return match[1] + ',\n'.join('        ' + json.dumps(row) for row in records) + match[3]
            text = re.sub(pattern, compact, text, flags=re.S)
        print(text)


if __name__ == '__main__':
    main()
