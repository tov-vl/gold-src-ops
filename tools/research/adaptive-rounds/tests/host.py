#!/usr/bin/env python3
"""Build a deterministic, stock-only archive and exercise its actual loader in Engine Smoke."""
import argparse
import base64
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1] / 'solo-practice/tests'
sys.path.insert(0, str(HERE.parents[3] / 'ops/gameserver'))
import adaptive_rounds_package as package
import team_spawn_package as team
from player_storage_pair import native_names
from team_spawn_package import digest, require

fixture = runpy.run_path(str(LAB / 'integration.py'))


def run(image, work, case):
    command = [
        'docker', 'run', '--rm', '--pull=never', '--network=none', '--user=1000:1000',
        '--cap-drop=ALL', '--security-opt=no-new-privileges', '--cpus=1', '--memory=1g', '--pids-limit=128',
        '--mount', f'type=bind,source={work},target=/inputs,readonly', '--entrypoint', '/usr/bin/timeout',
        image, '--kill-after=5', '38', 'bash', '/inputs/host.sh', case,
    ]
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
    log = result.stdout.decode('utf-8', errors='replace').replace('\r', '')
    if result.returncode:
        print('\n'.join(log.splitlines()[-30:])[:2500])
        result.check_returncode()
    return log


def prepare(args, work, *, baseline=fixture['BASELINE'], expected_weapons=package.PRACTICE_BASE_WEAPONS):
    suite = fixture['SUITE']
    lock, _ = suite['stage_engine'](args.cache, args.steam_client, work, args.player_storage, baseline=baseline)
    suite['ENGINE']['verify'](args.team_spawns, baseline.spawns_sha256)
    with zipfile.ZipFile(args.player_storage) as pair:
        for name in ('plugins/goldsrcops_weapon_selection.amxx', 'configs/plugins/goldsrcops-weapon-selection.cfg'):
            (work / Path(name).name).write_bytes(pair.read('pair/cstrike/addons/amxmodx/' + name))
    require(digest((work / 'goldsrcops_weapon_selection.amxx').read_bytes()) == expected_weapons
            and digest((work / 'nvault_amxx_i386.so').read_bytes()) == package.NVAULT,
            f'Expected the {baseline.version} stock pair')
    spawns, _ = team.verify(args.team_spawns.read_bytes(), baseline.spawns_sha256,
                            preview=baseline.spawns_version == '0.1.1')
    (work / team.PLUGIN).write_bytes(spawns)
    for path in (LAB / 'stage.sh', LAB / 'console.sh', HERE / 'host.sh',
                 HERE.parent / 'goldsrcops_adaptive_rounds.sma',
                 HERE.parents[3] / 'ops/gameserver/fast-reentry-loadout-v1.cfg',
                 HERE.parents[3] / 'samples/amxmodx-map-menu/goldsrcops-map-menu.txt'):
        shutil.copyfile(path, work / path.name)
    for name, rows in zip(fixture['BUNDLE'].STEMS, fixture['SEED'], strict=True):
        fixture['seed'](work / (name + '.vault'), rows)
    return lock['images']['engine']['reference']


def compile_archive(image, work, *, practice=False):
    log = run(image, work, 'practice' if practice else 'build')
    binary = base64.b64decode(fixture['unique'](log, r'HOST_BINARY (\S+)'), validate=True)
    raw = package.build(binary, practice=practice)
    plugin, _ = package.verify(raw, digest(raw), practice=practice)
    natives = native_names(plugin, expected_version='0.1.0')
    require('is_user_bot' in natives and ('goldsrcops_practice_gate_v1' in natives) == practice,
            'Wrong build profile')
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('cache', 'steam-client', 'player-storage', 'team-spawns', 'output'):
        parser.add_argument('--' + key, type=Path, required=True)
    args = parser.parse_args()
    require(not args.output.exists(), 'Choose a new ZIP path')
    with tempfile.TemporaryDirectory(prefix='rounds-host-') as name:
        work = Path(name).resolve()
        image = prepare(args, work)
        raw = compile_archive(image, work)
        plugin, loader = package.verify(raw, digest(raw))
        (work / package.PLUGIN).write_bytes(plugin)
        (work / package.LOADER).write_bytes(loader)
        for level in team.MAPS:
            log = run(image, work, level)
            fixture['unique'](log, 'ADAPTIVE_READY hooks=5')
            fixture['unique'](log, r'ADAPTIVE_STATUS version=0\.1\.0 slots=32 lan=0 practice=0 bomb='
                              + str(int(level.startswith('de_'))))
            print('PASS', level)
        with args.output.open('xb') as destination:
            destination.write(raw)
        print('Adaptive rounds ZIP SHA-256', digest(raw))


if __name__ == '__main__':
    main()
