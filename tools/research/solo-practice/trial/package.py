#!/usr/bin/env python3
"""Build a closed offline preview. Never install to a running game tree."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import runpy
import shutil
import stat
import struct
import subprocess
import tempfile
import zipfile
import zlib

HERE = Path(__file__).resolve().parent
LAB = runpy.run_path(str(HERE.parent / 'tests/integration.py'))
ROOT, require = LAB['ROOT'], LAB['require']
PAIR = runpy.run_path(str(ROOT / 'ops/gameserver/player_storage_pair.py'))
PLAYER = PAIR['PLUGIN']
EVENTS = PAIR['AMXX'] + 'plugins/goldsrcops_game_events.amxx'
LOADER = 'cstrike/addons/metamod/plugins.ini'
LANG = PAIR['AMXX'] + 'data/lang/goldsrcops-practice.txt'
BOT = 'cstrike/addons/yapb/'
LICENSES = {
    'LICENSE': '9731de86669d2b92664bf08c14333d1e10ac9943760e817bd6bcac91beafe52f',
    'LICENSE-GRAPH': '23ee78c8bae49cf08ea2f0c84945c66b987ebe4520881fb51b3dad4fb43d07c2',
}
# The five unmodified files from the pinned YaPB release, also checked against graph/CREDITS.md.
GRAPHS = {
    'de_train': 'afec48acabd7f94d63573b46f76e436cb7c0190eb0331d5ad3b82fb2c624db10',
    'de_dust2': '215f7fa0a08c55c95ad68a74d4c17f92960960fab4315598db84482e65a49a18',
    'de_inferno': 'f4c71927bcc8ef128deeeae51b716cf213abd4887ea5b045d310a9cc0130d48a',
    'de_nuke': 'bb6da7451bd140efef2f13101ae10193e912c34530f85f335df2fe0bdaaa7208',
    'cs_office': 'e9c936188fee916d1ecd4dfdb3d2e45c607a2f848830c751751f90524f7d5393',
}
SOURCE = ('goldsrcops_weapon_selection.sma', 'goldsrcops_game_events.sma', 'goldsrcops-process-storage.inc',
          'practice-addon.inc', 'practice-controller.inc', 'practice-feedback.inc', 'practice-opponent.inc',
          'practice-round.inc', 'practice-runtime.inc', 'practice-scene.inc', 'practice-trial.inc',
          'practice-visuals.inc', 'build.sh', 'stage.sh')
LIMIT = 4 * 1024 * 1024


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path, pin=None):
    require(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= LIMIT, 'Invalid ' + path.name)
    raw = path.read_bytes()
    require(pin is None or digest(raw) == pin, 'Hash mismatch for ' + path.name)
    return raw


def run(image, work, mounts, script, *args, timeout=100):
    # The compiler must be able to write its bind-mounted export on Linux runners.
    user = f'{os.getuid()}:{os.getgid()}' if os.name == 'posix' and os.getuid() else '1000:1000'
    cmd = ['docker', 'run', '--rm', '--pull=never', '--network=none', '--user=' + user, '--cap-drop=ALL',
           '--security-opt=no-new-privileges', '--cpus=1', '--memory=1g', '--pids-limit=128']
    for path, target in [(work, '/inputs'), *mounts]:
        cmd += ['--mount', f'type=bind,source={path},target={target}' + ('' if target == '/export' else ',readonly')]
    cmd += ['--entrypoint', '/usr/bin/timeout', image, '--kill-after=4', str(timeout), 'bash', '/inputs/' + script, *args]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout + 35)
    log = result.stdout.decode(errors='replace').replace('\r', '')
    if result.returncode:
        print(log[-3200:], flush=True)
        raise ValueError(f'{script} exited {result.returncode}')
    return log


def check_plugins(player, producer):
    # Check the real AMX data, not the compressed wrapper or source text.
    for raw, version in ((player, '0.45.0'), (producer, None)):
        names = PAIR['native_names'](raw, expected_version=version)
        if version:
            require({'nvault_process_version', 'nvault_process_commit', 'is_user_authorized'} <= names,
                    'Player identity or persistence gate missing')
            require({'hash_string', 'get_systime', 'get_user_userid'} <= names,
                    'Invitation primitives missing')
        else:
            require('goldsrcops_practice_gate_v1' in names and not any(n.startswith('nvault_') for n in names),
                    'Producer must consume the scoring gate')
        cells, disk, size, _, offset = struct.unpack_from('<BIIII', raw, 7)
        require(cells == 4 and offset == 24 and offset + disk == len(raw), 'Unexpected plugin layout')
        image = zlib.decompress(raw[offset:])
        require(len(image) == size, 'Truncated AMX image')
        for marker in ('test_practice_', 'gso_lab_readiness', 'FixtureAuth', 'PROBE_', '989898', '989899'):
            require(marker.encode() not in image and marker.encode('utf-32le') not in image, 'Fixture in plugin')
        if version:
            require('PRACTICE_CHALLENGE %s'.encode('utf-32le') in image, 'Missing invitation challenge')
        expected = 'goldsrcops_practice_arm' if version else 'goldsrcops_practice_events_v1'
        require((expected + '\0').encode('utf-32le') in image, 'Wrong profile')


def prepare(args, root):
    work, out = root / 'engine', root / 'compiled'
    work.mkdir()
    out.mkdir()
    image = LAB['inputs'](args, work)
    shutil.copyfile(HERE / 'build.sh', work / 'build.sh')
    # Include the invitation policy in the hashed translation unit.
    policy = read(HERE / 'practice-trial.inc') + b'\n' + read(HERE.parent / 'invitation/admission.inc')
    (work / 'practice-trial.inc').write_bytes(policy)
    log = run(image, work, [(out, '/export')], 'build.sh')
    require(log.count('Done.') == 4 and 'warning' not in log.lower(), 'AMXX build')
    player, producer = read(out / 'player.amxx'), read(out / 'producer.amxx')
    check_plugins(player, producer)
    base = read(out / 'baseline.loader')
    require(base == b'linux addons/amxmodx/dlls/amxmodx_mm_i386.so\n', 'Unexpected base loader')
    bot = work / 'addons/yapb'
    files = {PLAYER: player, EVENTS: producer, LOADER: base + b'linux addons/yapb/bin/yapb.so\n',
             LANG: read(work / 'goldsrcops-practice.txt', '75b918b115114c2680a9684a9152dd2670e9d70cad4f2fe565758b5a2bcf2ba8'),
             BOT + 'bin/yapb.so': read(bot / 'bin/yapb.so', '624519512b30bde6ce1d2c9937ae39195fcbdb24458614af21e91ac862dda275'),
             BOT + 'conf/yapb.cfg': read(HERE / 'yapb.cfg'), BOT + 'conf/lang/en_names.cfg': b'Training\n',
             'notices/CREDITS.md': read(HERE / 'CREDITS.md')}
    for name, pin in LICENSES.items():
        files['notices/' + name] = read(args.notices / name, pin)
    # YaPB opens these even at zero quota. Keep no player portraits or synthetic chat inventory.
    for name in ('avatars', 'chatter', 'lang/en_chat'):
        files[BOT + f'conf/{name}.cfg'] = b'; Disabled for practice.\n'
    for name in ('weapon', 'custom', 'difficulty', 'logos'):
        path = f'conf/{name}.cfg'
        files[BOT + path] = read(bot / path)
    require(set(GRAPHS) == set(LAB['MAPS']), 'Map rotation changed')
    for level, pin in GRAPHS.items():
        path = f'data/graph/{level}.graph'
        files[BOT + path] = read(bot / path, pin)
    manifest = {
        'profile': 'solo-practice-preview-v1', 'deployable': False, 'startup': 'off', 'quota': 0,
        'practiceMaps': list(LAB['PRACTICE']), 'rotation': list(LAB['MAPS']),
        'readOnlyTrees': [BOT.rstrip('/')], 'metamodBaseSha256': digest(base),
        'inputs': {'playerStorage0450': LAB['BASELINE'].player_sha256, 'teamSpawns011': LAB['BASELINE'].spawns_sha256,
                   'yapb44957': LAB['YAPB'], 'engine': image, 'compilerAssets': digest(read(LAB['SUITE']['ENGINE']['LOCK']))},
        'requires': {name: digest(read(work / name)) for name in
                     ('nvault_amxx_i386.so', 'goldsrcops_team_spawns.amxx', 'goldsrcops-player-menu.txt',
                      'goldsrcops-weapon-selection.cfg')},
        'sources': {name: digest(read(work / name)) for name in SOURCE},
        'files': {name: digest(data) for name, data in files.items()},
    }
    files['manifest.json'] = (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode()
    return image, files


def encode(files):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as archive:
        for name, raw in sorted(files.items()):
            item = zipfile.ZipInfo(name)
            item.create_system = 3
            item.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(item, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return stream.getvalue()


def verify(raw, pin, expected):
    require(len(raw) <= LIMIT and digest(raw) == pin, 'Wrong archive hash')
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        require(not archive.comment and archive.namelist() == sorted(expected), 'Unexpected or duplicate entry')
        actual = {}
        for item in archive.infolist():
            name = item.filename
            require(item.file_size == len(expected[name]) and item.external_attr >> 16 == stat.S_IFREG | 0o644
                    and not item.extra and not item.comment and item.orig_filename == name, 'Unexpected metadata')
            actual[name] = archive.read(item)
            require(actual[name] == expected[name], 'Unexpected bytes in ' + name)
    require(raw == encode(actual), 'Noncanonical archive')
    return actual


def parser(description):
    options = argparse.ArgumentParser(description=description, allow_abbrev=False)
    for name in ('cache', 'steam-client', 'player-storage', 'team-spawns', 'yapb', 'notices'):
        options.add_argument('--' + name, type=Path, required=True)
    return options


if __name__ == '__main__':
    cli = parser(__doc__)
    cli.add_argument('--output', type=Path, required=True)
    opts = cli.parse_args()
    require(opts.output.suffix == '.zip' and not opts.output.exists(), 'Choose a new ZIP path')
    with tempfile.TemporaryDirectory(prefix='practice-build-') as name:
        _, payload = prepare(opts, Path(name).resolve())
        encoded = encode(payload)
        pin = digest(encoded)
        verify(encoded, pin, payload)
        with opts.output.open('xb') as output:
            output.write(encoded)
        verify(read(opts.output, pin), pin, payload)
        print(f'{pin}  {opts.output.name}')
