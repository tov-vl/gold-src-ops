#!/usr/bin/env python3
"""Check the rebuilt preview, exercise the ZIP and run an independent window fixture."""
import hashlib
import json
from pathlib import Path
import re
import runpy
import shutil
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
PKG = runpy.run_path(str(HERE.parent / 'trial/package.py'))
LAB, require = PKG['LAB'], PKG['require']
INSTALLER = runpy.run_path(str(HERE / 'installer.py'))
SPAWNS = runpy.run_path(str(HERE.parents[2] / 'smoke/team-spawn-cycle.py'))
FAULTS = {'no-dictionary': 'scene', 'no-config': 'files', 'no-names': 'files', 'no-graph': 'scene', 'no-module': 'profile',
          'old-producer': 'profile'}
CLEAN = ' quota=0 bots=0 owned_restart=0 scoring=1'


def verify_spawns(level, block):
    markers = [line.strip() for line in block.splitlines() if line.startswith('TEAM_SPAWNS ')]
    require(markers == [SPAWNS['markers'](level)[0]], 'Unexpected Team Spawns profile on ' + level)


def verify_map(mode, level, block):
    verify_spawns(level, block)
    supported = level in LAB['PRACTICE']
    ready = supported and mode not in FAULTS
    expected_host = []
    if supported:
        expected_host = ['ready=1 quota=0 cycle=0' if ready else 'ready=0 reason=' + FAULTS[mode]]
    require(re.findall(r'^PRACTICE_HOST (.+)$', block, re.M) == expected_host, 'Unexpected profile state')
    LAB['unique'](block, r'map\s+:\s+' + level + r' at: .*')
    LAB['unique'](block, r'players\s+:\s+0 active \(32 max\)')
    LAB['unique'](block, '"sv_lan" is "' + ('0' if mode == 'dedicated' else '1') + '" *')
    require(bool(re.search(r'\] YaPB +RUN +- +yapb\.so +v4\.4\.957 ', block)) == (mode != 'no-module'),
            'Unexpected module state')
    LAB['unique'](block, r'\[GoldSrcOps\] enabled=1 pending=0 max_pending=\d+ emitted=0 failed=0 ignored=0')
    for line in ('WEAPON_SELECTION_STATUS version=0.44.0 enabled=1', 'PLAYER_STATS_STATUS version=0.44.0 storage=nvault',
                 'PLAYER_LEADERBOARD_STATUS version=0.44.0 ready=1 entries=2', 'MAP_MENU_STATUS version=0.2.0 enabled=1'):
        require(block.count(line) == 1, 'Ordinary profile unavailable')
    for key, fields in (
        ('HELP', ('languages=ru,en', 'welcome=once_per_connection', 'scope=private', 'storage_writes=none')),
        ('HUD', ('messages=1', 'score=compact_kd', 'storage_writes=explicit_toggle')),
        ('PROFILE', ('languages=ru_en', 'source=loaded_player_state', 'storage_writes=none')),
        ('RULES', ('languages=ru,en', 'respawn=live', 'protection=live', 'storage_writes=none')),
    ):
        status = LAB['unique'](block, rf'PLAYER_{key}_STATUS (.+)')
        require({'version=0.44.0', *fields} <= set(status.split()), 'Unexpected player ' + key)
    off = 'requested=0 phase=off reason=' + ('disabled' if ready else 'unavailable') + CLEAN
    armed = 'requested=1 phase=waiting reason=admission' + CLEAN if ready else off
    phases = re.split(r'^(?:COLD|STALE|ARM|END)_CHECK *$', block, flags=re.M)
    require(re.findall(r'^(COLD|STALE|ARM|END)_CHECK *$', block, re.M) == ['COLD', 'STALE', 'ARM', 'END'],
            'Console synchronization')
    for part, state in zip(phases[:4], [off, off, armed, armed if mode == 'cycle' else off], strict=True):
        require(re.findall(r'^PRACTICE_STATUS (.+)$', part, re.M) == [state], 'Unexpected state for ' + level)
    if mode == 'window':
        layouts = re.findall(r'^PRACTICE_LAYOUT (.+)$', block, re.M)
        require(layouts == ['armed=0 valid=1', 'armed=1 valid=1', 'armed=0 valid=1'],
                f'{level} lost the screened approach during admission: {layouts}')
        LAB['unique'](phases[3], 'WINDOW_PROOF expiry=60 retained_active=1 reused_admission=0 quota=0')
        LAB['unique'](phases[3], 'PRACTICE_ARM rejected=1')
    else:
        require('WINDOW_PROOF' not in block, 'Fixture outside window test')
    if mode == 'startup':
        for control in ('ARM', 'ENABLE', 'QUOTA'):
            require('PRACTICE_' + control + ' rejected=1' in phases[0], 'Stale configuration accepted')
    require('PRACTICE_ENABLE rejected=1' in phases[1], 'Bare switch accepted')
    require(('PRACTICE_QUOTA rejected=1' in phases[1]) == (mode != 'no-module'), 'Unowned quota accepted')
    if mode != 'no-module':
        require('PRACTICE_MODE rejected=1' in phases[1] and '"yb_quota_mode" is "normal"' in phases[1],
                'Nonzero quota multiplier possible')
    LAB['unique'](phases[2], 'PRACTICE_ARM rejected=' + str(int(not ready)))
    require('PRACTICE_START' not in block and 'PRACTICE_FRESH' not in block, 'Unexpected training cycle')


def engine(root, image, mode, levels, *, rounds=False):
    mounts = [(root / 'compiled', '/reference'), (root / 'preview', '/preview')]
    log = PKG['run'](image, root / 'engine', mounts, 'trial.sh', mode, *levels, timeout=110 + 25 * len(levels))
    require(log.count('TRIAL_FINISHED') == 1 and 'Unknown command' not in log, 'Engine error')
    sections = re.split(r'^OBSERVED (\d+) (\w+)$', log, flags=re.M)
    require(len(sections) == 1 + 3 * len(levels), 'Missing map evidence')
    for i, level in enumerate(levels):
        index, name, block = sections[1 + i * 3:4 + i * 3]
        require(int(index) == i + 1 and name == level, 'Wrong map sequence')
        verify_map(mode, level, block)
        if rounds:
            LAB['unique'](block, 'ADAPTIVE_READY hooks=5')
            LAB['unique'](block, 'ADAPTIVE_GATE version=1 blocked=0')
            LAB['unique'](block, r'ADAPTIVE_STATUS version=0\.1\.0 slots=32 lan=0 practice=1 bomb='
                          + str(int(level.startswith('de_'))))
    LAB['check_storage'](log, False, False)
    print('PASS', mode, *levels, flush=True)


def installer(args, root, files):
    # The fixture alone understands this layout. No production plan or CLI registration.
    pkg = root / 'package'
    pkg.mkdir()
    with zipfile.ZipFile(args.player_storage) as pair:
        for name in pair.namelist():
            if name.startswith('pair/') and not name.endswith('/'):
                require('..' not in Path(name).parts, 'Bad pair entry')
                pair.extract(name, pkg)
    for name, role in [('player', PKG['PLAYER']), ('loader', PKG['LOADER']), ('events', PKG['EVENTS']),
                       ('dictionary', PKG['LANG'])]:
        if name != 'dictionary':
            base = {'player': 'engine/goldsrcops_weapon_selection.amxx', 'loader': 'compiled/baseline.loader',
                    'events': 'compiled/baseline.amxx'}[name]
            shutil.copyfile(root / base, pkg / ('baseline.' + name))
        (pkg / ('dictionary' if name == 'dictionary' else 'ready.' + name)).write_bytes(files[role])
    for key, raw in files.items():
        if key.startswith(PKG['BOT']):
            path = pkg / key.removeprefix('cstrike/')
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
    pins = {f.relative_to(pkg).as_posix(): INSTALLER['sha'](f) for f in pkg.rglob('*') if f.is_file()}
    manifest = json.dumps(pins, sort_keys=True).encode()
    (pkg / 'pins.json').write_bytes(manifest)
    args.stock, args.cases = False, []
    INSTALLER['test'](args, root, hashlib.sha256(manifest).hexdigest())
    print('PASS paired installer fixture', flush=True)


def check(args, root):
    raw = PKG['read'](args.package, args.sha256)
    image, expected = PKG['prepare'](args, root)
    if args.host:
        require(args.only == 'engine', 'Use host_installer.py for host transactions')
        host = runpy.run_path(str(LAB['ROOT'] / 'ops/gameserver/practice_payload.py'))
        expected['manifest.json'] = host['host_manifest'](expected['manifest.json'])
        host['verify'](raw)
    actual = PKG['verify'](raw, args.sha256, expected)
    print('PASS rebuilt ZIP', len(actual), 'entries', args.sha256, flush=True)
    for name, data in actual.items():
        path = root / 'preview' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    for name in ('trial.sh', 'invite.sh'):
        shutil.copyfile(HERE / name, root / 'engine' / name)
    if args.only in (None, 'engine'):
        for level in LAB['MAPS']:
            engine(root, image, 'cold', [level])
        engine(root, image, 'cycle', [*LAB['MAPS'], 'de_dust2', 'de_train'])
        for mode in ('startup', 'dedicated', 'policy-loss', *FAULTS, 'expiry'):
            engine(root, image, mode, ['de_dust2'])
    if args.only in (None, 'window'):
        shutil.copyfile(HERE / 'trial-window.sma', root / 'engine/trial-window.sma')
        for level in LAB['PRACTICE']:
            engine(root, image, 'window', [level])
    if args.only in (None, 'installer'):
        installer(args, root, actual)


if __name__ == '__main__':
    cli = PKG['parser'](__doc__)
    cli.add_argument('--host', action='store_true', help='Exercise the host ZIP with --only engine.')
    cli.add_argument('--package', required=True, type=Path)
    cli.add_argument('--sha256', required=True)
    cli.add_argument('--runtime', required=True, type=Path)
    cli.add_argument('--only', choices=('engine', 'installer', 'window'))
    with tempfile.TemporaryDirectory(prefix='practice-preview-') as name:
        check(cli.parse_args(), Path(name).resolve())
