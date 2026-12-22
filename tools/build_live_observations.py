"""Build data/live-observations.json: what Longshot's telemetry carries and where each value lives in the running game.

    python tools/build_live_observations.py --longshot longshot.git --sources pinned-sources/ [--out data/live-observations.json]

Reads source text only: a clone of Longshot (its tags are compared by file hash) and pinned copies of
the community files. Key hashes and slots are taken from those files and checked here against each other,
the key names and data/runtime-state-locations.json; a mismatch stops the build. No game, port or save is opened.
"""
import argparse, json, re, subprocess
from pathlib import Path

from build_actor_registry import BUILD_ID, dumps
from romfs_extract import REPO
from save_diff import murmur3_32

PIN = 'a2dc5385901812d183c4b7f0f9d48b295f17a510'
STABLE = 'v3.1.1'
TAGS = ('v3.0.0', 'v3.1.0', 'v3.1.1', 'v3.2.0', 'v4.0.0', 'v4.1.0', 'v4.2.0')
TAP, BRIDGE = 'host/oot_state_tap.c', 'docs/dev/reference/control-bridge.md'
TAP_V4 = 'game/crates/game-core/src/state_tap.rs'
SLOP, ATLAS = 'PracticeROM/sloperina', 'antonioalvromero/Ocarina-Atlas'
COMMITS = {SLOP: '0459b7a2bff5e0aa4fe44173436730cfab6d11b6', ATLAS: '4ae9f3c985741be118a130aef1be7a85804070cd'}
FINDINGS, ENEMYHP = 'docs/FINDINGS.md', 'src/features/views/enemyhp.cpp'
CLOCK, SKIP = 'src/features/scene/timeofday.cpp', 'src/features/scene/eventskip.cpp'
READER = 'src/lib/lichii/memory-reader.ts'
PROGRAM_BASE = 0x80020000    # Longshot's guest address of main+0

# field: (constant in the source, key name, GameData type, unit, meaning, note)
FIELDS = {
    't': (None, None, None, 'seconds', 'host monotonic clock when sampled', 'not game time, not wall clock; the zero point is the host\'s'),
    'frame': (None, None, None, 'presents', 'frames the game had presented when sampled', 'generated frames do not count; restarts with the game'),
    'map': ('STATE_MAP', 'Sequence_CurrentBanc', 'String64', None, 'current map name', None),
    'pos': (None, None, None, 'metres', 'x, y, z of the actor being moved as Link', 'two decimals; in a cutscene it is the actor\'s position'),
    'facing': ('STATE_ROT', 'Player_Rot_For_Map', 'Float', 'degrees', 'Link\'s yaw, 0 toward +z, 90 toward +x, from -180 to below 180', 'the stored value plus 180, wrapped'),
    'camera': (None, None, None, 'degrees', 'yaw of the gameplay camera from eye to target, same zero as facing', 'null when the camera points straight up or down'),
    'event': (None, None, None, None, 'an event is running: cutscene, conversation or map change', 'does not say which of the three'),
    'loading': ('STATE_LOADING', 'Sequence_IsLoadingBanc', 'Bool', None, 'a map is loading', 'samples stop while Link is not updated, so silence is the more usual sign of a load'),
    'age': ('STATE_CHILD', 'Sequence_IsChildhood', 'Bool', None, 'child when the flag is set, else adult', None),
    'life': ('STATE_LIFE', 'PlayerStatus.Life', 'Int', 'quarter hearts', 'Link\'s current life', None),
    'max_life': ('STATE_MAX_LIFE', 'PlayerStatus.MaxLife', 'Int', 'quarter hearts', 'Link\'s maximum life', None),
    'rupees': ('STATE_RUPEES', 'PlayerStatus.CurrentRupee', 'Int', 'rupees', 'rupees held', None),
    'prompt': ('STATE_PROMPT', None, 'String64', None, 'the A button\'s action, as the game names it', 'the key\'s name is not known'),
    'music': ('STATE_MUSIC', None, 'String64', None, 'the music playing, as the game names it', 'the key\'s name is not known'),
}
SLOTS = {'STATE_GAMEDATA_SLOT': 'GameDataMgrPtr', 'STATE_EVENTMGR_SLOT': 'EventMgrPtr', 'STATE_CAMERAS_SLOT': None}

# Claims from the other projects: (project, file, claim, [text that must be in that file]).
C = lambda project, path, claim, *needles: (project, path, claim, needles)
TOPICS = [
    dict(id='position', inStream='pos', entry='player-position-rotation', agreement='agree',
         reading='x, y, z are three 32-bit floats at actor+0x31C.',
         claims=[C(SLOP, FINDINGS, 'actor+0x31C, three floats; rotation matrix from +0x328', '`+0x31C`', '`+0x328`'),
                 C(ATLAS, READER, 'a separate transform object, floats at +0x28; an older copy at +0x1C can stay at the spawn point', 'readFloatLE(0x28)', 'can stay frozen at spawn')],
         note='Atlas reads another object that holds the same position, not a rival offset for the actor.'),
    dict(id='facing', inStream='facing', entry='player-position-rotation', agreement='different-convention',
         reading='Longshot counts from +z, Atlas from -z, and Atlas gives 0 to 360. For one forward vector (x, z): Longshot atan2(x, z), Atlas atan2(x, -z), so Atlas = 180 - Longshot (mod 360).',
         claims=[C(ATLAS, READER, 'atan2(x, -z) of the transform\'s forward vector, 0 to 360', 'Math.atan2(dx, -dz)')],
         note='The formula follows from the two sources and assumes both forward vectors point the same way; not compared on a running game.'),
    dict(id='map', inStream='map', entry='scene-room-floor', agreement='agree',
         reading='The String64 key 0x1D6189DA is Sequence_CurrentBanc.',
         claims=[C(ATLAS, READER, 'reads the layout path the scene was loaded from and takes the map name out of it', 'Work\\/Banc\\/Scene')],
         note='Two routes to the same name; Atlas also turns it into its own scene list.'),
    dict(id='age', inStream='age', entry=None, agreement='agree',
         reading='The Bool Sequence_IsChildhood says it directly.',
         claims=[C(ATLAS, READER, 'inferred from _Adult or _Child in the map or player text', "includes('_Adult')")],
         note='Prefer the flag: maps shared by both ages have no suffix.'),
    dict(id='event-running', inStream='event', entry='cutscene-event-running', agreement='agree',
         reading='The event manager\'s pointer at +0x68 is the running event, 0 when none runs.',
         claims=[C(SLOP, FINDINGS, 'manager at [[main+0x4C7E090]], running event at +0x68', '`[[main+0x4C7E090]]`', '`[M+0x68]`'),
                 C(SLOP, SKIP, 'keeps "event running" and "event active or busy" apart, so a manager can be busy with no event', 'event_active_or_busy', 'event_running')],
         note='This is the running test the existing entry lists as missing. It only says that some event runs.'),
    dict(id='camera', inStream='camera', entry=None, agreement='one-source',
         reading='Yaw from the eye and target points (three 64-bit floats each) of the first camera\'s view.',
         claims=[], note='No second pinned source gives this chain.'),
    dict(id='clock', inStream=None, entry='game-clock', agreement='agree',
         reading='[[main+0x4C7E898]]+0x578 is the clock object; its virtual function at +0x30 returns seconds into the day.',
         claims=[C(SLOP, FINDINGS, 'same chain; the clock reads 06:00 and stands still until the story starts it', '`[[main+0x4C7E898]]`', 'reads exactly 06:00'),
                 C(SLOP, CLOCK, 'reads the seconds and turns them into hour and minute', 'world_time_seconds')],
         note='A function result: a reader outside the game cannot get it from one memory read, and the telemetry does not carry it.'),
    dict(id='enemy-life', inStream=None, entry=None, agreement='one-source',
         reading='Life component at [[actor+0x270]+0x2B8]; current value object at +0x1C10, maximum at +0x1C18, each a 32-bit integer at +0x8. Enemies are actors whose name starts with Enemy_.',
         claims=[C(SLOP, FINDINGS, 'the chain above, checked in game by its author on several enemies', '`[[actor+0x270]+0x2B8]`', '`+0x1C10`', '`+0x1C18`'),
                 C(SLOP, ENEMYHP, 'lists up to 32 living enemies within 30 m of Link', 'kMaxEnemies = 32', '30.0f * 30.0f')],
         note='The largest life per actor is in data/actor-registry.json.'),
    dict(id='room', inStream=None, entry='scene-room-floor', agreement='agree',
         reading='The Int key DungeonRoom (0x9B529F63) records the dungeon room, -1 outside a dungeon. It can be watched by name.',
         claims=[C(SLOP, FINDINGS, 'a record of the room only: writing it wakes nothing and does not move the map marker', '`0x9B529F63`', "it's a record of the room")],
         note='docs/save-format.md has the same key from the writer\'s code: it is stored when a dungeon room is entered or left. When exactly it changes was not seen.'),
    dict(id='floor', inStream=None, entry='scene-room-floor', agreement='not-found',
         reading=None, claims=[], note='No pinned source gives a live floor number.'),
    dict(id='dialogue', inStream=None, entry='dialogue-talk-window', agreement='one-source',
         reading='The message window is the UI screen named MessageDialog_00 (name at screen+0x178) in the UI manager\'s list ([[main+0x4C7E098]]: count +0x8, array +0x10). Its state is the 32-bit number at +0x2F8.',
         claims=[C(SLOP, FINDINGS, 'the chain and the states, read live by its author', '`MessageDialog_00`', '`+0x2F8`', '*[main+0x4c7e098]')],
         states={'2': 'text appearing', '3': 'all shown, waiting for A', '4': 'choice shown', '5': 'choices appearing', '6': 'next page', '12': 'closed'},
         note='This is the open or closed state the existing entry lists as missing. A running event is not the same: cutscenes and map changes run events with no text.'),
    dict(id='menu-screen', inStream=None, entry=None, agreement='one-source',
         reading='The Enum key 0x578D41E1 names the menu screen that is up; None in play and with the item wheel open. It can be watched by hash.',
         claims=[C(SLOP, FINDINGS, 'the key and its values, logged by its author', '`0x578D41E1`')],
         note='The key\'s own name is not known.'),
]
WATCH = [('DungeonRoom', '0x9B529F63', 'Int'), (None, '0x578D41E1', 'Enum'), ('Sequence_IsLoadingBanc', '0xEF2B60C2', 'Bool')]

CONFLICTS = [
    dict(id='actor-manager', subject='main+0x4E90D90',
         ours='actor-mgr-slot-correction: not an actor list; do not use it to find actors',
         theirs='the actor manager, with the live actors in a tree at +0x38; its author walked it in game and found 140 to 1,000 actors',
         claims=[C(SLOP, FINDINGS, '', '`mgr = *(main+0x4E90D90)`', '`[mgr+0x38]`', '140-1000 actors')],
         status='open', leaning='theirs: a walk in game that returned named actors is stronger than a static reading that found no list'),
    dict(id='actor-vtable', subject='main+0x4B4C460',
         ours='player-actor: the Player vtable, at actor+0x00',
         theirs='sloperina: the vtable of the Life component. Longshot v3.1.1: an actor vtable shared by other actors, so it also checks the resource name.',
         claims=[C(SLOP, FINDINGS, '', 'vtable `main+0x4B4C460`', "Game actors share Link's vtable"),
                 ('MagicBeanDev/Longshot', 'host/hos_main.c', '', ['0x84b6c460ULL', 'Other actors share this vtable'])],
         status='open', leaning='unsettled for the component; both projects agree the vtable alone does not identify Link'),
    dict(id='controlled-link', subject='main+0x4C7E0D0',
         ours='not described',
         theirs='Longshot v3.1.1 calls it the actor manager in one file and a pouch singleton in another; sloperina uses it for changing equipment.',
         claims=[(('MagicBeanDev/Longshot'), 'host/oot_sprint.c', '', ['#define ACTOR_MGR 0x84c9e0d0ull']),
                 ('MagicBeanDev/Longshot', 'host/hos_main.c', '', ['pouch_singleton = recomp_load64(c, 0x84c9e0d0ULL)']),
                 C(SLOP, FINDINGS, '', '`0x4C7E0D0`')],
         status='open', leaning=None),
]
CHECKS = [
    'Walk the tree at [main+0x4E90D90]+0x38 once and see whether it yields named actors.',
    'Read the first 8 bytes of Link\'s actor and of [[actor+0x270]+0x2B8] and see which one is main+0x4B4C460.',
    'Watch DungeonRoom while crossing a dungeon door: when does it change, and does it differ per floor?',
    'Watch the message window state through one conversation, one cutscene without text and one map change.',
    'Record one capture across a load: is loading ever sent as true, or do samples only stop?',
    'Compare facing with Atlas\'s yaw at one spot.',
    'Is v3.1.1 output the same on Windows and Linux? Only the source was read.',
]


def defines(text):
    """{name: number} of a C file's #define NAME 0x... lines."""
    return {n: int(v, 16) for n, v in re.findall(r'^#define\s+(\w+)\s+(0x[0-9a-fA-F]+)[uUlL]*\b', text, re.M)}


def main_offset(guest, base=PROGRAM_BASE):
    if guest < base: raise ValueError(f'{guest:#x} is below the program')
    return guest - base


def hex32(v): return f'0x{v:08X}'
def off(v): return f'0x{v:X}'


def emitted_keys(text):
    """Top-level keys the sampler writes, in order: both the C and the Rust sources spell them \\"name\\":"""
    body = text[text.index('\\"t\\":'):]
    keys = []
    for k in re.findall(r'\\"([a-z_]+)\\":|"([a-z_]+)", (?:KIND_INT, )?(?:STATE_|layout::FLAG_)', body):
        k = k[0] or k[1]
        if k not in keys: keys.append(k)
    return keys


def fields(const):
    out = []
    for name, (c, key, kind, unit, meaning, note) in FIELDS.items():
        h = const[c] if c else None
        if key and murmur3_32(key.encode()) != h: raise SystemExit(f'{name}: {key} does not hash to {h:#x}')
        out.append({'field': name, 'key': key, 'hash': h and hex32(h), 'type': kind, 'unit': unit, 'meaning': meaning, 'note': note})
    return out


def slots(const, runtime):
    ours = {g['name']: g for g in runtime['globals']}
    out = []
    for c, name in SLOTS.items():
        at = off(main_offset(const[c]))
        mine = ours[name]['gotSlot'] if name else None
        if mine and int(mine, 16) != int(at, 16): raise SystemExit(f'{c}: {at} is not our {mine}')
        out.append({'constant': c, 'mainOffset': at, 'ours': name, 'agrees': True if mine else None})
    return out


def check_claims(items, read):
    """Every quoted anchor must still be in the pinned file; returns the published form without the anchors."""
    out = []
    for project, path, claim, needles in items:
        text = read(project, path)
        gone = [n for n in needles if n not in text]
        if gone: raise SystemExit(f'{project} {path}: not found: {gone}')
        out.append({'project': project, 'path': path, 'claim': claim})
    return out


def compare_tags(blob, commit):
    """How each release differs from the stable one: by file hash, not by reading a changelog."""
    base = {p: blob(STABLE, p) for p in (TAP, BRIDGE)}
    out = []
    for t in TAGS:
        tap, doc = blob(t, TAP), blob(t, BRIDGE)
        out.append({'tag': t, 'commit': commit(t), 'sampler': tap and tap[:12], 'description': doc and doc[:12],
                    'sameSampler': tap == base[TAP], 'sameDescription': doc == base[BRIDGE]})
    return out


def build(git, read_pinned, runtime):
    blob = lambda t, p: git('rev-parse', '--verify', '-q', f'{t}:{p}')
    commit = lambda t: git('rev-parse', f'{t}^{{commit}}')
    show = lambda t, p: git('show', f'{t}:{p}')
    if commit(STABLE) != PIN: raise SystemExit(f'{STABLE} is no longer the pinned commit')
    read = lambda project, path: show(PIN, path) if project == 'MagicBeanDev/Longshot' else read_pinned(project, path)
    const = defines(show(PIN, TAP))
    old, new = emitted_keys(show(STABLE, TAP)), emitted_keys(show('v4.2.0', TAP_V4))
    core = list(FIELDS)
    if [k for k in old if k in core] != core: raise SystemExit(f'the sampler\'s fields changed: {old}')
    tags = compare_tags(blob, commit)
    notes = {'v3.0.0': 'the sampler differs in one comment line only; the description was at docs/control.md',
             'v4.0.0': 'the event is named game instead of oot; the sampler was rewritten in Rust'}
    for t in tags:
        t['eventName'] = 'oot' if t['tag'].startswith('v3') else 'game'
        t['note'] = notes.get(t['tag'])
    ids = {e['id'] for e in runtime['entries']}
    topics = []
    for t in TOPICS:
        if t['entry'] and t['entry'] not in ids: raise SystemExit(f"{t['id']}: no entry {t['entry']}")
        topics.append({**{k: t[k] for k in ('id', 'inStream', 'entry', 'agreement', 'reading')}, 'states': t.get('states'),
                       'claims': check_claims(t['claims'], read), 'note': t['note']})
    conflicts = [{**{k: v for k, v in c.items() if k != 'claims'},
                  'sources': [{k: x[k] for k in ('project', 'path')} for x in check_claims(c['claims'], read)]} for c in CONFLICTS]
    for name, h, _ in WATCH:
        if name and hex32(murmur3_32(name.encode())) != h: raise SystemExit(f'{name} does not hash to {h}')
    used = sorted({(c['project'], c['path']) for t in topics for c in t['claims']} | {(s['project'], s['path']) for c in conflicts for s in c['sources']}
                  | {('MagicBeanDev/Longshot', TAP), ('MagicBeanDev/Longshot', BRIDGE)})
    return {
        'build': '1.1.1', 'buildId': BUILD_ID, 'confidence': 'likely',
        'method': 'Read from pinned community source files and compared with this repository. No capture of a running game was used, so nothing here is confirmed.',
        'sources': [{'project': p, 'commit': COMMITS.get(p, PIN), 'path': f} for p, f in used],
        'format': {
            'project': 'MagicBeanDev/Longshot', 'release': STABLE, 'commit': PIN, 'pinnedCommitIsRelease': True, 'protocol': 1,
            'framing': 'one JSON object per line, UTF-8',
            'sampleEvent': 'oot', 'otherEvents': ['present', 'state', 'log', 'log_dropped', 'map'],
            'everyDefault': 60, 'maxFlags': 64, 'maxChanges': 32,
            'flagOrder': ['Bool', 'Int', 'Float', 'Enum', 'String64', 'UInt'], 'changeTypes': ['Bool', 'Int', 'Enum', 'UInt'],
            'v42SameFields': [k for k in new if k in core] == core,
            'releases': tags},
        'fields': fields(const), 'slots': slots(const, runtime),
        'watchable': [{'key': n, 'hash': h, 'type': t} for n, h, t in WATCH],
        'topics': topics, 'conflicts': conflicts, 'openChecks': CHECKS,
        'notComparable': [{'project': 'ItsNotRexed/Hookshot', 'reason': 'the pinned file is a save editor catalogue; it gives no running-game location'}],
        'summary': {'fields': len(FIELDS), 'topics': len(topics), 'conflicts': len(conflicts), 'openChecks': len(CHECKS),
                    'agreement': {a: sum(t['agreement'] == a for t in topics) for a in sorted({t['agreement'] for t in topics})}},
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--longshot', required=True, help='a clone of the Longshot repository (bare is fine)')
    ap.add_argument('--sources', required=True, type=Path, help='pinned copies as <owner>__<repo>/<path>')
    ap.add_argument('--git', default='git')
    ap.add_argument('--out', type=Path, default=REPO / 'data' / 'live-observations.json')
    a = ap.parse_args(argv)

    def git(*args):
        r = subprocess.run([a.git, '-C', a.longshot, *args], capture_output=True)
        if r.returncode:
            if '-q' in args and not r.stderr: return None    # the file does not exist in that release
            raise SystemExit(r.stderr.decode('utf8', 'replace').strip() or f'git {args} failed')
        text = r.stdout.decode('utf8')
        return text if args[0] == 'show' else text.strip()

    read = lambda project, path: (a.sources / project.replace('/', '__') / path).read_text(encoding='utf8')
    runtime = json.loads((REPO / 'data' / 'runtime-state-locations.json').read_text(encoding='utf8'))
    doc = build(git, read, runtime)
    a.out.write_text(dumps(doc, ('fields', 'slots', 'topics', 'watchable')), encoding='utf8', newline='\n')
    print(json.dumps(doc['summary']))


if __name__ == '__main__':
    main()
