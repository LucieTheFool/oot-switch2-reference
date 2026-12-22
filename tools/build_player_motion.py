"""Build data/player-motion.json: Link's movement numbers from the 1.1.1 parameter files.

    python tools/build_player_motion.py --romfs <extracted romfs> [--out data/player-motion.json]

Every number is copied from a named file; units come from the field's own name. A field without a unit
in its name keeps unit null. Community measurements are set beside the file values, never merged in.
"""
import argparse, json, struct
from pathlib import Path

import ainb
from build_actor_registry import BUILD_ID, dumps
from romfs import SHARED_PACK, Params, byml, romfs_from
from romfs_extract import REPO, require_build
from save_diff import murmur3_32

ACTORS = {'adult': 'Player_Adult', 'child': 'Player_Child'}
FILES = {   # source id: (adult file, child file)
    'player': ('Player/PlayerGameParam/Player.game__player__PlayerGameParam.bgyml', 'Player/PlayerGameParam/Player_Child.game__player__PlayerGameParam.bgyml'),
    'climb': ('GameParameter/CctComponentPlayerClimbParam/Player.game__physics__CctComponentPlayerClimbParam.bgyml',
              'GameParameter/CctComponentPlayerClimbParam/Player_Child.game__physics__CctComponentPlayerClimbParam.bgyml'),
    'controller': ('Phive/CharacterControllerParam/Player.phive__CharacterControllerParam.bgyml', 'Phive/CharacterControllerParam/Player_Child.phive__CharacterControllerParam.bgyml'),
}
GROUND = 'MoveStateParam.PlayerOnGround.'
MODES = {   # mode: [(source, field)]
    'body': [('player', f) for f in ('PlayerHeight', 'PlayerCrouchHeight', 'CctRadius', 'PlayerStepHeight')],
    'ground': [('player', f) for f in ('GroundSpeedScale', 'SpeedZeroThreshold', 'SteadyAccelerationUpperVel', 'UnsteadyAccelerationLowerVel', 'MovingOnIceFrame')]
        + [('controller', f) for f in ('MaxSlopeAngle', GROUND + 'SlopeLimitType', GROUND + 'SlopeLimitAccelerationParam.LimitAngleDeg', GROUND + 'SlopeLimitAccelerationParam.SlipVelocityAttn',
                                       GROUND + 'SlopeLimitAccelerationParam.SpeedRecoveryRatio', GROUND + 'SlopeLimitConstVelocityParam.LimitAngleDegStart',
                                       GROUND + 'SlopeLimitConstVelocityParam.SlipSpeedAdd')],
    'roll': [('player', f) for f in ('RollingMaxSpeed', 'LockOnRollingMaxSpeed', 'RollingMaxSpeedHeavy', 'LockOnRollingMaxSpeedHeavy', 'RollingMinSpeedHeavy', 'RollingTurnStep')],
    'targeting-hops': [('player', f'{d}{f}') for d in ('FrontStep', 'SideStep', 'BackStep', 'BackFlip') for f in ('Speed', 'SpeedInWater', 'Height', 'GravityScale')],
    'jump-and-fall': [('player', f) for f in ('JumpHeight', 'JumpGravityScale', 'JumpMaxInitSpeed', 'StepJumpForwardSpeedMaxMps', 'StepJumpOfsHeight', 'ChangeToFallCliffHeight', 'InvalidFallTime',
                                              'LargeLandHeight', 'HoverBootsFloatingTime', 'HoverBootsFloatingTimeAfterJump', 'HoverBootsAccel')] + [('controller', 'GravityScale')],
    'cucco-glide': [('player', 'CuccoGlide' + f) for f in ('GravityScale', 'MaxFallSpeedMps', 'MaxInitialSpeedMps', 'MaxSpeedMps', 'AccelerationMps2', 'DeaccelerationMps2', 'TurnSpeedDps')],
    'swim': [('player', f) for f in ('SwimMaxSpeedMps', 'SwimDashSpeedMps', 'SwimDashTime', 'SwimDashTurnStep', 'SwimTurnStepMax', 'SwimMaxUpSppedMps', 'SwimMaxDownSppedMps', 'SwimDiveSpeedMinMps',
                                     'SwimDiveSpeedMaxMps', 'SwimVerticalDashSpeed', 'SwimVerticalDashAcc', 'SwimVerticalDashDec', 'SwimSpeedMpsFollowStream', 'SwimDashSpeedMpsFollowStream',
                                     'SwimDashSpeedMpsReverseStream', 'SwimStartClamberHeight', 'UnderWaterStartClamberHeight', 'WaterSurfaceSwimHeight', 'WaterSurfaceSwimRiseHeight', 'FloatEffectiveHeight')],
    'climb-and-ledge': [('climb', f) for f in ('LadderStepHeight', 'UpStartApproachDeltaMinMps', 'UpStartApproachDeltaMaxMps', 'ReviseMoveScaleXZClimbDown')]
        + [('player', f) for f in ('ClimbSlipStartFastVelThreshold', 'ClimbSlipStartFrame', 'ClimbSpeedRateChaseRate', 'StartClamberHeight', 'StartStepJumpFootClamberHeight', 'StartJumpClamberHeight',
                                   'StartJumpCliffHoldHeight', 'StartJumpCliffHoldLimitHeight', 'DelayClamberFrame', 'DelayClamberFrameSlip')],
    'input-timing': [('player', f) for f in ('LiftFailMoveStickLength', 'UseItemTriggerPreInputTime', 'AfterThrowInvalidPreInputTime')],
    'aim-sensitivity': [('player', f) for f in ('ControlShieldSensitivity', 'SensitivityLat', 'SensitivityLat2LngRatio')],
}
# Units a field's own name states. Order matters: the longest ending first.
UNITS = [('Mps2', 'm/s^2'), ('Mps', 'm/s'), ('Mpf', 'm/frame'), ('Dps', 'deg/s'), ('Deg', 'deg'), ('DegStart', 'deg'), ('Frame', 'frames'), ('FrameSlip', 'frames')]
OPTIONS = 'UI/OptionSetTable/OptionSetTable.game__ui__OptionSetTable.bgyml'
OPTION_PACK = 'Pack/Bootup.Nin_Ounce_NVN2.pack.zs'
RIDE = ('AI/Player.action.ride.module.ainb', 'ExecutePlayerRide')
HORSE = 'GameParameter/HorseGlobalParam/Default.game__horse__HorseGlobalParam.bgyml'
EPONA = ('Animal_Epona_Adult', 'Component/HorseParam/Animal_Epona.game__component__HorseParam.bgyml')
# Words tried against the option hashes. Each is a string or part of a string in the game's own files.
WORDS = ('Button Separator Toggle None UseAmiibo ZeldaNoteState OcarinaSongEstimateMode OcarinaKeyAssign DisplayMode VoiceLanguage VoiceSubtitle ControllerRumble VerySlow Slow Normal Fast VeryFast '
         'Hold Switch Disable Instrument Voice Game Performance Pro ProMaster Weak Japanese English French_France French_Canada German Spanish_Spain Spanish_LatinAmerica Italian Portuguese_Brazil '
         'Epona Low Middle High Acceleration').split()
# Measured by the community page: (id, adult m/s, child m/s, our mode/field or None, how the field relates)
MEASURED = [
    ('walking', 5.2, 4.3, None, None), ('running', 6.3, 5.3, None, None), ('rolling', 6.6, 5.5, 'RollingMaxSpeed', 'maximum'),
    ('targeting forward hop', 6.5, 6.35, 'FrontStepSpeed', 'speed'), ('targeting backward walk', 3.55, 3.6, None, None), ('targeting side walk', 3.55, 3.6, None, None),
    ('swimming', 3.6, 3.2, 'SwimMaxSpeedMps', 'maximum'), ('swimming dash', 5.0, 4.99, 'SwimDashSpeedMps', 'speed'),
    ('jump impulse', 4.1, 4.1, None, None), ('terminal velocity', -60.0, -60.0, None, None), ('climb speed', 1.3, 1.0, None, None), ('climb hop impulse', 7.7, 5.8, None, None),
]
# Measured on Epona by the same page, slowest to fastest: (gait, lowest, highest) in m/s
EPONA_MEASURED = [('walk', 1.5, 1.6), ('trot', 4.9, 5.7), ('gallop', 9.8, 11.8), ('whip boost', 15.1, 16.4)]
SOURCES = {
    'speeds': {'project': 'tustin2121/OoT26-docs', 'commit': '4466f1a18c955d4e9af4e2b178c8b798f6464495', 'path': 'docs/info/mechanics/links-speed.mdx'},
    'sprint': {'project': 'MagicBeanDev/Longshot', 'commit': 'a2dc5385901812d183c4b7f0f9d48b295f17a510', 'path': 'host/oot_sprint.c'},
    'input': {'project': 'MagicBeanDev/Longshot', 'commit': 'a2dc5385901812d183c4b7f0f9d48b295f17a510', 'path': 'docs/dev/reference/input.md'},
    'runtime': {'project': 'PracticeROM/sloperina', 'commit': '0459b7a2bff5e0aa4fe44173436730cfab6d11b6', 'path': 'docs/FINDINGS.md'},
}


def mpf_to_mps(v, fps): return v * fps
def mps_to_mpf(v, fps):
    if fps <= 0: raise ValueError('frames per second must be positive')
    return v / fps
def frames_to_seconds(n, fps):
    if fps <= 0: raise ValueError('frames per second must be positive')
    return n / fps


def flat(o, at=''):
    if isinstance(o, dict):
        for k, v in o.items(): yield from flat(v, f'{at}.{k}' if at else str(k))
    else: yield at, o


def clean(v):
    """Stored numbers are 32-bit floats: write the shortest decimal that is still the same float."""
    if isinstance(v, list): return [clean(x) for x in v]
    if not isinstance(v, float): return v
    f32 = lambda x: struct.unpack('<f', struct.pack('<f', x))[0]
    return next(x for d in range(1, 18) if f32(x := float(f'{v:.{d}g}')) == f32(v))


def unit(field):
    name = field.rsplit('.', 1)[-1]
    return next((u for end, u in UNITS if name.endswith(end)), None) or ('m/s' if 'SpeedMps' in name else None)


def values(params):
    """{source id: (file, {field: number})}, each with every parent merged in."""
    out = {}
    for sid, path in params.items():
        p, f = path
        got = p.resolved(f)
        if got is None: raise SystemExit(f'{f}: the file or a parent is missing')
        out[sid] = (f, {k: clean(v) for k, v in flat(got)})
    return out


def modes(adult, child, names):
    out = []
    for mode, wanted in MODES.items():
        for sid, field in wanted:
            a, c = adult[sid][1].get(field), child[sid][1].get(field)
            if a is None and c is None: raise SystemExit(f'{field} is in neither file')
            row = {'mode': mode, 'field': field, 'source': sid, 'adult': a, 'child': c, 'unit': unit(field)}
            if field.endswith('SlopeLimitType'): row |= {'adult': names.get(a, a), 'child': names.get(c, c)}
            if a is None or c is None: row['reason'] = f"not stated for {'adult' if a is None else 'child'}; the program's default is unknown"
            out.append(row)
    return out


def measured(rows):
    by = {r['field']: r for r in rows}
    out = []
    for name, a, c, field, relation in MEASURED:
        r = by[field] if field else None
        diff = lambda m, f: None if f is None else round(m - f, 3)
        out.append({'movement': name, 'adult': a, 'child': c, 'field': field, 'relation': relation,
                    'adultMinusField': diff(a, r['adult']) if r else None, 'childMinusField': diff(c, r['child']) if r else None})
    return out


def scripted(packs):
    """Input numbers the behaviour graphs hand to the program: ride thresholds and virtual key ids."""
    ride, keys = None, {}
    for path in sorted(p for p in packs if p.endswith('.ainb')):
        for i, n in enumerate(ainb.parse(packs[path])['nodes']):
            got = {p['name']: p.get('value') for p in n['params'] + n['inputs']}
            if (path, n['name']) == RIDE: ride = {'file': path, 'node': i, 'values': {k: clean(v) for k, v in got.items()}}
            if 'VirtualKey' in got:
                k = keys.setdefault((path, got['VirtualKey']), {'file': path, 'key': got['VirtualKey'], 'held': 0, 'pressed': 0})
                k['held' if n['name'].endswith('Hold') else 'pressed'] += 1
    return ride, [keys[k] for k in sorted(keys)]


def options(table, names):
    name = lambda h: {'name': names.get(h), 'hash': f'0x{h:08X}'}
    out = []
    for i, r in enumerate(table['OptionSetArray']):
        kind = names.get(r.get('ButtonType'))
        if kind == 'Separator': continue
        out.append({'row': i, 'option': name(r['OptionType']) if 'OptionType' in r else None, 'control': name(r['ButtonType']) if 'ButtonType' in r else None,
                    'choices': [name(c) for c in r.get('ChoiceType', [])], 'shownWhen': r.get('CheckGameData')})
    return out


def fitting(sets, ranges):
    """Indexes of the speed sets whose four speeds all lie inside the measured ranges."""
    return [i for i, s in enumerate(sets) if len(s) == len(ranges) and all(lo <= v <= hi for v, (_, lo, hi) in zip(s, ranges))]


def horse(g, epona, names):
    fit = fitting([clean(s['LinearSpeeds']) for s in g['HorseGearSpeeds']], EPONA_MEASURED)
    return {'eponaMeasured': [{'gait': n, 'low': lo, 'high': hi} for n, lo, hi in EPONA_MEASURED],
            'eponaPower': f"0x{epona['HorsePower']:08X}", 'eponaSet': None, 'setsFittingMeasurements': fit,
            'eponaReason': 'her own file gives a HorsePower as a hash with no name found; the rule from it to a set is in the program. The fit to the community speeds is an inference.',
            'unit': None, 'gearSets': [{'set': i, 'linear': clean(s['LinearSpeeds']), 'angular': clean(s['AngularSpeeds'])} for i, s in enumerate(g['HorseGearSpeeds'])],
            'jumpHeight': [{'name': names.get(int(k)), 'hash': f'0x{int(k):08X}', 'value': clean(v)} for k, v in sorted(g['JumpHeight'].items(), key=lambda x: int(x[0]))]}


def build(romfs):
    names = {murmur3_32(w): w for w in WORDS}
    shared = romfs.pack(SHARED_PACK)
    packs = {k: romfs.actor_pack(a) for k, a in ACTORS.items()}
    got = {k: values({s: (Params(packs[k], shared), FILES[s][i]) for s in FILES}) for i, k in enumerate(ACTORS)}
    rows = modes(got['adult'], got['child'], names)
    ride, keys = scripted(packs['adult'])
    if ride is None: raise SystemExit('the riding node was not found')
    same = {p: v for p, v in packs['adult'].items() if p.endswith('.ainb')} == {p: v for p, v in packs['child'].items() if p.endswith('.ainb')}
    actions = sorted({p.split('.')[2].lower() for p in packs['adult'] if p.startswith('AI/Player.action.') and p.split('.')[2] not in ('root', 'module')})
    opts = options(byml(romfs.pack(OPTION_PACK)[OPTIONS]), names)
    return {
        'build': '1.1.1', 'buildId': BUILD_ID, 'confidence': 'likely',
        'method': 'Read from the parameter and behaviour files of a local 1.1.1 copy with parents merged in. Nothing was measured in game here.',
        'files': {s: {'adult': FILES[s][0], 'child': FILES[s][1]} for s in FILES} | {'options': f'{OPTION_PACK}:{OPTIONS}', 'horse': HORSE, 'epona': EPONA[1]},
        'sources': list(SOURCES.values()),
        'timing': {
            'step': {'value': '1/60 s of game time per frame', 'origin': 'community', 'source': SOURCES['runtime'], 'status': 'measured by its author on the unmodified game; not checked here',
                     'effect': 'below 60 frames per second the game runs in slow motion, so speeds per real second drop with the frame rate'},
            'frameFields': 'A field ending in Frame counts frames; its length in seconds assumes 60 per second.',
            'conversions': [{'from': 'm/frame', 'to': 'm/s', 'rule': 'multiply by frames per second'}, {'from': 'frames', 'to': 's', 'rule': 'divide by frames per second'}]},
        'parameters': rows,
        'measured': {'source': SOURCES['speeds'], 'unit': 'm/s', 'build': None, 'frameRate': None, 'rows': measured(rows),
                     'otherReports': [{'source': SOURCES['sprint'], 'movement': 'running', 'low': 4.5, 'high': 5.3, 'note': 'a code comment: 4.5 for the child, up to 5.3; lower than the page above. Neither gives its frame rate, so the difference is not explained.'}]},
        'behaviour': {'actions': actions, 'sameForBothAges': same},
        'input': {'ride': ride, 'virtualKeys': keys, 'virtualKeyNames': None,
                  'virtualKeyReason': 'the files give the key only as a number; the list that ties numbers to actions or buttons is in the program',
                  'buttonLayout': None, 'buttonLayoutReason': 'no button table, dead zone or walk/run stick threshold was found in the files read', 'options': opts,
                  'optionNames': 'A name is given only when a string from the game\'s own files hashes to the number exactly; no name was guessed.'},
        'horse': horse(romfs.byml(HORSE), Params(romfs.actor_pack(EPONA[0]), shared).resolved(EPONA[1]), names),
        'notVanilla': [
            {'what': 'sprint', 'source': SOURCES['sprint'], 'fact': 'A modification. It keeps the game\'s own dash input bit (0x10) set, which the game sets for the run after a roll, so its speed is a game value but holding it is not.',
             'numbers': {'stopFrames': 4, 'startFrames': 90, 'stillSpeed': 0.5, 'stillFrames': 16}},
            {'what': 'port input handling', 'source': SOURCES['input'], 'fact': 'Dead zone, camera inversion, mouse camera, gyro and rebinding belong to the port, applied before the game reads the controller.', 'numbers': None}],
        'unknown': [
            'Gravity in m/s^2: only scales of it are in the files.', 'Walking, running and climbing speed: no field states them; the community page reports that animation drives them.',
            'Terminal velocity and jump impulse: community measurements only.', 'The stick position where a walk becomes a run, and the dead zone.', 'Which button each virtual key is.',
            'Units of fields whose name does not state one.', 'Why some fields exist only in the child file.', 'Which horse speed set Epona uses.'],
        'summary': {'parameters': len(rows), 'perAgeDifferent': sum(None not in (r['adult'], r['child']) and r['adult'] != r['child'] for r in rows),
                    'oneAgeOnly': sum('reason' in r for r in rows), 'withoutUnit': sum(r['unit'] is None for r in rows), 'actions': len(actions),
                    'options': len(opts), 'optionsNamed': sum(bool(o['option'] and o['option']['name']) for o in opts), 'measured': len(MEASURED)},
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--romfs', help='your own extracted 1.1.1 romfs folder (or set OOT_ROMFS)')
    ap.add_argument('--out', type=Path, default=REPO / 'data' / 'player-motion.json')
    a = ap.parse_args(argv)
    romfs = romfs_from(a.romfs)
    require_build(romfs)
    doc = build(romfs)
    a.out.write_text(dumps(doc, ('parameters',)), encoding='utf8', newline='\n')
    print(json.dumps(doc['summary']))


if __name__ == '__main__':
    main()
