#!/usr/bin/env python3
"""Compile the solo practice fixtures and run them with cached Engine Smoke assets only."""
import argparse
import json
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ENGINE = runpy.run_path(str(HERE.parents[2] / 'smoke' / 'engine-ci.py'))

# Stable player storage 0.43.0 and its byte-identical rc.2 (docs/player-interface-0.43.0.md).
STORAGE_SHA256 = '93f099dda73265e8b42f7c88372fae3de3fa2cfa8c7cf9c68a2e3e3a467939c3'
# Practice uses the signed player revision and the matching signed dictionary.
PLAYER_SOURCE = dict(name='goldsrcops_weapon_selection.sma',
                     url='https://raw.githubusercontent.com/tov-vl/gold-src-ops/'
                         '20282b500a43b0cf5c45f3309600770497b85d36/samples/amxmodx-weapon-selection/'
                         'goldsrcops_weapon_selection.sma',
                     sha256='57f5a69f72b988d06e4bc40946e6a5aff9c025c41f2c82849f21dfce24d76983')


def stage_engine(cache, steam_client, work, player_storage):
    lock = json.loads(ENGINE['LOCK'].read_bytes())
    for asset in lock['assets']:
        if asset['directory'] not in {'rehlds', 'regamedll', 'metamod', 'amxx', 'cstrike', 'reapi'}:
            continue
        path = cache / asset['name']
        ENGINE['verify'](path, asset['sha256'])
        if path.suffix == '.zip':
            with zipfile.ZipFile(path) as archive:
                target = work / asset['directory']
                if any(not (target / name).resolve().is_relative_to(target) for name in archive.namelist()):
                    raise ValueError('Unsafe engine archive path')
                archive.extractall(target)
        else:
            shutil.copyfile(path, work / (asset['directory'] + '.tar.gz'))
    ENGINE['verify'](steam_client, lock['images']['steam']['sha256'])
    shutil.copyfile(steam_client, work / 'steamclient.so')
    suites = ['PRACTICE_GUIDANCE', 'PRACTICE_CONTROLLER', 'PRACTICE_FEEDBACK', 'PRACTICE_STOP']
    if player_storage is not None:
        ENGINE['verify'](player_storage, STORAGE_SHA256)
        with zipfile.ZipFile(player_storage) as archive:
            for entry in ('modules/nvault_amxx_i386.so', 'data/lang/goldsrcops-player-menu.txt'):
                (work / Path(entry).name).write_bytes(archive.read('pair/cstrike/addons/amxmodx/' + entry))
        suites.extend(('PRACTICE_HOST_TEST', 'PRACTICE_RETREAT'))
    storage = HERE.parents[3] / 'samples' / 'amxmodx-weapon-selection'
    player = storage / PLAYER_SOURCE['name']
    if player_storage is not None:
        player = cache / PLAYER_SOURCE['name']
        ENGINE['verify'](player, PLAYER_SOURCE['sha256'])
    for source in (HERE / 'retreat-test.sma', HERE.parent / 'integration' / 'practice-opponent.inc',
                   HERE / 'host-test.sma', player,
                   storage / 'goldsrcops-process-storage.inc', HERE.parent / 'controller' / 'practice-host.inc',
                   HERE.parent / 'controller' / 'practice-round.inc', HERE.parent / 'controller' / 'practice-runtime.inc',
                   HERE / 'runtime.sh', HERE / 'guidance-test.sma', HERE / 'controller-test.sma',
                   HERE.parent / 'controller' / 'practice-controller.inc',
                   HERE.parent / 'controller' / 'practice-feedback.inc', HERE / 'feedback-tests.inc', HERE / 'stop-tests.inc',
                   HERE.parent / 'practice-visuals.inc', HERE.parent / 'goldsrcops-practice.txt'):
        shutil.copyfile(source, work / source.name)

    return lock, suites


def run(cache, steam_client, work, player_storage):
    lock, suites = stage_engine(cache, steam_client, work, player_storage)
    result = subprocess.run([
        'docker', 'run', '--rm', '--pull=never', '--network=none', '--user=1000:1000',
        '--cap-drop=ALL', '--security-opt=no-new-privileges', '--cpus=1', '--memory=1g',
        '--pids-limit=128', '--mount', f'type=bind,source={work},target=/inputs,readonly',
        '--entrypoint', '/usr/bin/timeout', lock['images']['engine']['reference'],
        '--kill-after=5', '45', 'bash', '/inputs/runtime.sh',
    ], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=75)
    log = result.stdout.decode('utf-8', errors='replace').replace('\r', '')
    try:
        result.check_returncode()
        reports = []
        for suite in suites:
            ENGINE['validate_log'](log, suite)
            markers = [line for line in log.splitlines() if line.startswith(suite + '=')]
            if len(markers) != 1 or not re.fullmatch(suite + r'=passed failures=0 checks=[1-9]\d*', markers[0]):
                raise ValueError(f'Expected exactly one completed practice suite for {suite}')
            reports.append(markers[0])
        if re.search(r'ML_LANGNOTFOUND|Native error|Host_Error|FATAL ERROR', log, re.I):
            raise ValueError('Engine or localization error')
    except (ValueError, subprocess.CalledProcessError):
        print(log)
        raise
    print(*reports, sep='\n')
    if player_storage is None:
        print('Host and retreat fixtures compiled only. Supply --player-storage to run both.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--steam-client', type=Path, required=True)
    parser.add_argument('--player-storage', type=Path, help='Also run host tests with the verified 0.43.0 ZIP')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='solo-practice-') as temporary:
        run(args.cache, args.steam_client, Path(temporary).resolve(), args.player_storage)
