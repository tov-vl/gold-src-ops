#!/usr/bin/env python3
"""Compile the solo practice fixtures and run them with cached Engine Smoke assets only."""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import tempfile
from typing import NamedTuple
import zipfile

HERE = Path(__file__).resolve().parent
ENGINE = runpy.run_path(str(HERE.parents[2] / 'smoke' / 'engine-ci.py'))


class EngineProfile(NamedTuple):
    """Keep the signed player source, dictionary and Team Spawns release together."""
    version: str
    player_rc: int
    player_sha256: str
    revision: str
    source_sha256: str
    spawns_version: str
    spawns_sha256: str

    @property
    def player_source(self):
        return dict(name='goldsrcops_weapon_selection.sma',
                    url=f'https://raw.githubusercontent.com/tov-vl/gold-src-ops/{self.revision}/'
                        'samples/amxmodx-weapon-selection/goldsrcops_weapon_selection.sma',
                    sha256=self.source_sha256)

    @property
    def player_path(self):
        tag = 'player-storage-v' + self.version
        return f'{tag}/{tag}-rc.{self.player_rc}.zip'

    @property
    def spawns_path(self):
        tag = 'team-spawns-v' + self.spawns_version
        return f'{tag}/{tag}-rc.1.zip'


# Stable player storage 0.44.0 and its byte-identical rc.1 (docs/player-first-visit-0.44.0.md).
BASELINE = EngineProfile(
    version='0.44.0', player_rc=1,
    player_sha256='e6d7bd573420158b091f11c175eb3cbccf490d2d013548d70fc28caeb23abc10',
    revision='5a90dfc606fffc879b2a986ec20654e2892ac7e3',
    source_sha256='ffb7453d00ff145fdaa49b66ddc3a2c5237a4a2238fd989ba065d0207b206fac',
    spawns_version='0.1.1',
    spawns_sha256='eef88aa18fe8ab996662b6c76ffcc0a1a71b3882dae2fd67e5d615e1e00c25f4')


def stage_engine(cache, steam_client, work, player_storage, *, baseline=BASELINE):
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
        ENGINE['verify'](player_storage, baseline.player_sha256)
        with zipfile.ZipFile(player_storage) as archive:
            for entry in ('modules/nvault_amxx_i386.so', 'data/lang/goldsrcops-player-menu.txt'):
                (work / Path(entry).name).write_bytes(archive.read('pair/cstrike/addons/amxmodx/' + entry))
        suites.extend(('PRACTICE_HOST_TEST', 'PRACTICE_RETREAT'))
    storage = HERE.parents[3] / 'samples' / 'amxmodx-weapon-selection'
    player = storage / baseline.player_source['name']
    if player_storage is not None:
        player = cache / baseline.player_source['name']
        ENGINE['verify'](player, baseline.source_sha256)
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
    # stage_engine is shared with release builds. Only this fixture needs the private observer.
    for name in ('practice-departure.inc', 'departure-test.sma'):
        shutil.copyfile(HERE / name, work / name)
    suites.append('PRACTICE_DEPARTURE')
    # TemporaryDirectory is owner-only on Linux. Match the package builder's non-root identity.
    user = f'{os.getuid()}:{os.getgid()}' if os.name == 'posix' and os.getuid() else '1000:1000'
    result = subprocess.run([
        'docker', 'run', '--rm', '--pull=never', '--network=none', '--user=' + user,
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
    parser.add_argument('--player-storage', type=Path, help='Also run host tests with the verified 0.44.0 ZIP')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='solo-practice-') as temporary:
        run(args.cache, args.steam_client, Path(temporary).resolve(), args.player_storage)
