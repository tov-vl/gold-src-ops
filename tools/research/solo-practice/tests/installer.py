"""Build the exact private plugins in Engine Smoke and exercise the paired coordinator offline."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
LAB = runpy.run_path(str(HERE / 'integration.py'))
ROOT = LAB['ROOT']
SMOKE = ROOT / 'tools/smoke'
FILES = runpy.run_path(str(SMOKE / 'paired-storage-rehearsal.py'))['FILES']
require = LAB['require']


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def prepare(args, root):
    work, package = root / 'engine', root / 'package'
    work.mkdir()
    package.mkdir()
    image = LAB['inputs'](args, work)
    for mode in ('baseline', 'ready'):
        cmd = ['docker', 'run', '--rm', '--pull=never', '--network=none', '--user=1000:1000',
               '--cap-drop=ALL', '--security-opt=no-new-privileges', '--cpus=1', '--memory=1g', '--pids-limit=128',
               '--mount', f'type=bind,source={work},target=/inputs,readonly',
               '--mount', f'type=bind,source={package},target=/export', '--entrypoint', '/usr/bin/timeout',
               image, '110', 'bash', '/inputs/integration.sh', mode, 'de_train', 'player', 'export']
        result = subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=145)
        LAB['check'](result.stdout.decode(errors='replace').replace('\r', ''), mode, 'de_train', False)
        print('Engine verified', mode, flush=True)
    with zipfile.ZipFile(args.player_storage) as pair:
        for name in pair.namelist():
            if name.startswith('pair/') and not name.endswith('/'):
                require('..' not in Path(name).parts, 'Bad pair entry')
                pair.extract(name, package)
    shutil.copyfile(work / 'goldsrcops-practice.txt', package / 'dictionary')
    for path in (work / 'addons/yapb').rglob('*'):
        if not path.is_file() or (path.suffix == '.graph' and path.stem not in LAB['MAPS']):
            continue
        target = package / path.relative_to(work)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    pins = {f.relative_to(package).as_posix(): sha(f) for f in package.rglob('*') if f.is_file()}
    manifest = json.dumps(pins, sort_keys=True).encode()
    (package / 'pins.json').write_bytes(manifest)
    return hashlib.sha256(manifest).hexdigest()


def test(args, root, pin, *, host=False):
    runtime = json.loads((SMOKE / 'paired-storage-runtime.json').read_bytes())
    extra = [] if args.stock else ['tools/research/solo-practice/tests/installer_fixture.py']
    if host:
        extra += ['tools/research/solo-practice/tests/host_fixture.py',
                  'ops/gameserver/adaptive_rounds_package.py', 'ops/gameserver/team_spawn_package.py',
                  'ops/gameserver/practice_payload.py', 'ops/gameserver/solo-practice-install.py']
    for name in FILES + extra:
        target = root / 'repo' / name
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(ROOT / name, target)
    for name in ('tooling', 'runtime32', 'probe-inputs'):
        shutil.copytree(args.runtime / name, root / name)
    require(sha(root / 'tooling/jq') == runtime['jq']['sha256'], 'Unexpected jq')
    libs = sorted((root / 'runtime32').iterdir(), key=lambda f: f.name)
    digest = hashlib.sha256(''.join(f.name + sha(f) for f in libs).encode()).hexdigest()
    require(digest == '440074dd705aeba174667946d82920570446b57a775a041392d0abcd8a8b02fe', 'Changed i386 runtime')
    proof = root / 'probe-inputs/manifest.json'
    require(sha(proof) == '768cd99faaf0cfd43d8d5bbeea1336ced26db42cd61eda507eee15c0612dafc1', 'Unexpected probe')
    for name, value in json.loads(proof.read_bytes())['payload'].items():
        require(sha(proof.parent / name) == value, 'Changed native reader')
    for f in [root / 'tooling/jq', root / 'runtime32/ld-linux.so.2', *proof.parent.glob('player-storage-*')]:
        f.chmod(0o755)
    cmd = ['docker', 'run', '--rm', '--pull=never', '--network=none', '--cpus=2', '--memory=512m',
           '--security-opt=no-new-privileges', '--pids-limit=256']
    for name in ('repo', 'tooling', 'runtime32', 'probe-inputs', 'package'):
        cmd += ['--mount', f'type=bind,source={root / name},target=/{name},readonly']
    cmd += ['--env', 'PAIR_READER_DIR=/probe-inputs', '--env', 'PAIR_I386_LOADER=/runtime32/ld-linux.so.2',
            '--env', 'PATH=/tooling:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin',
            '--env', 'PRACTICE_PIN=' + pin, '--entrypoint', 'python3', runtime['python'], '-IB']
    target = '/repo/tools/research/solo-practice/tests/installer_fixture.py'
    if host:
        target = '/repo/tools/research/solo-practice/tests/host_fixture.py'
    elif args.stock:
        (root / 'package').mkdir(exist_ok=True)
        target = '/repo/tools/smoke/paired-addon-upgrade.py'
    subprocess.run([*cmd, target, *args.cases], check=True, timeout=600)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('cache', 'steam-client', 'player-storage', 'team-spawns', 'yapb', 'runtime'):
        parser.add_argument('--' + key, required=True, type=Path)
    parser.add_argument('--stock', action='store_true', help='Run the original paired installer suite.')
    parser.add_argument('cases', nargs='*')
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='practice-installer-') as name:
        staging = Path(name).resolve()
        test(options, staging, 'stock' if options.stock else prepare(options, staging))
