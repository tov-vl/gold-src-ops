#!/usr/bin/env python3
"""Exercise the sealed artifact and its actual installer in one throwaway Linux volume."""
import argparse
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import uuid

HERE = Path(__file__).resolve().parent
RELEASE = runpy.run_path(str(HERE.parent / 'release.py'))
HOST = runpy.run_path(str(HERE.parents[1] / 'adaptive-rounds/tests/host.py'))
VISITS = runpy.run_path(str(HERE / 'run.py'))
LAB = HOST['fixture']
ROOT, package, require = RELEASE['ROOT'], RELEASE['package'], RELEASE['require']
engine = RELEASE['ENGINE']
docker = engine['docker']


def prepare(cache, directory, work):
    lock = json.loads(engine['LOCK'].read_bytes())
    for asset in lock['assets']:
        engine['download'](asset, cache)
    baseline = VISITS['BASELINE']
    engine['download'](baseline.player_source, cache)

    def fetch(relative, pin):
        path = 'https://github.com/tov-vl/gold-src-ops/releases/download/' + relative
        return engine['download'](dict(name=relative.split('/')[-1], url=path, sha256=pin), cache)

    player = fetch(baseline.player_path, baseline.player_sha256)
    team = fetch(baseline.spawns_path, baseline.spawns_sha256)
    rounds = fetch('adaptive-rounds-v0.1.0/adaptive-rounds-v0.1.0-rc.1.zip', VISITS['ROUNDS_ZIP'])
    steam = lock['images']['steam']
    client = cache / 'steamclient.so'
    if not client.exists():
        engine['ensure_image'](steam['reference'])
        container = 'visits-steam-' + uuid.uuid4().hex
        docker('create', '--name', container, '--network', 'none', '--entrypoint', '/bin/true', steam['reference'])
        try:
            docker('cp', container + ':' + steam['path'], str(client))
        finally:
            docker('rm', '-v', container)
    args = argparse.Namespace(cache=cache, steam_client=client, player_storage=player, team_spawns=team)
    image = HOST['prepare'](args, work, baseline=baseline, expected_weapons=package.BASE_WEAPONS)
    plugin, _ = HOST['package'].verify(rounds.read_bytes(), VISITS['ROUNDS_ZIP'])
    (work / HOST['package'].PLUGIN).write_bytes(plugin)
    (work / 'ops').mkdir()
    for name in package.INSTALLER:
        shutil.copyfile(RELEASE['OPS'] / name, work / 'ops' / name)
    for path in (directory / package.NAME, directory / 'installer.sha256', HERE / 'install_fixture.py',
                 HERE / 'host.sh', ROOT / 'samples/amxmodx-map-menu/goldsrcops_map_menu.sma',
                 ROOT / 'samples/amxmodx-game-event-producer/goldsrcops_game_events.sma'):
        shutil.copyfile(path, work / path.name)
    return image


def rehearse(directory, cache):
    require(RELEASE['verify'](directory) == RELEASE['compile_archive'](cache), 'Independent rebuild mismatch')
    engine['ensure_image'](VISITS['PYTHON'])
    with tempfile.TemporaryDirectory(prefix='visits-engine-') as tmp:
        work = RELEASE['inputs_directory'](tmp)
        image = prepare(cache, directory, work)
        volume = 'visits-' + uuid.uuid4().hex
        args = ('run', '--rm', '--pull=never', '--network=none', '--user=1000:1000', '--read-only',
                '--cap-drop=ALL', '--security-opt=no-new-privileges', '--cpus=1', '--memory=1g', '--pids-limit=128',
                '--mount', f'type=bind,source={work},target=/inputs,readonly',
                '--mount', f'type=volume,source={volume},target=/tmp', '--entrypoint', '/usr/bin/timeout')

        def step(name):
            print(f'Checking {name}', flush=True)
            if name in ('install', 'rollback'):
                command = (VISITS['PYTHON'], '--kill-after=5', '45', 'python', '-IB', '/inputs/install_fixture.py')
            else:
                command = (image, '--kill-after=5', '100', 'bash', '/inputs/host.sh')
            try:
                return docker(*args, *command, name, timeout=130).stdout
            except subprocess.CalledProcessError as error:
                # The two synthetic vaults stay within this verification process.
                print('\n'.join(line for line in error.stdout.splitlines()
                                if not line.startswith(('VAULT ', 'RESTORED ')))[-1800:])
                raise

        require(docker('volume', 'create', volume).stdout.strip() == volume, 'Unexpected test volume')
        try:
            for name in ('seed', 'install'):
                require(f'VISITS_{name.upper()} verified' in step(name), 'Setup failed')
            staged = step('staged')
            reboot = step('reboot')
            require(reboot.count('PROFILE reboot de_train verified') == 1, 'Missing cold reboot profile')
            require('VISITS_ROLLBACK verified' in step('rollback'), 'Rollback failed')
            restored = step('restored')
            for level in ('de_train', 'de_dust2', 'de_inferno', 'de_nuke', 'cs_office'):
                require(staged.count(f'PROFILE staged {level} verified') == 1, 'Missing staged profile')
            require(restored.count('PROFILE restored de_train verified') == 1, 'Missing stock profile')
            for log in (staged, reboot):
                LAB['check_storage'](log + restored, False, False, rollback=True)
        finally:
            docker('volume', 'rm', volume)
    print('Five maps idle, cold restart and rollback boot verified, both vaults and all timestamps preserved.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--cache', type=Path, required=True)
    opt = parser.parse_args()
    rehearse(opt.directory, opt.cache)
