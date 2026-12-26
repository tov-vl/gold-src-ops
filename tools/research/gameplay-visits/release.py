#!/usr/bin/env python3
"""Build a closed gameplay visits ZIP and independently check a downloaded artifact."""
import argparse
import base64
import json
from pathlib import Path
import re
import runpy
import shutil
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OPS = ROOT / 'ops/gameserver'
sys.path.insert(0, str(OPS))
import gameplay_visits_package as package
from team_spawn_package import require

ENGINE = runpy.run_path(str(ROOT / 'tools/smoke/engine-ci.py'))


def inputs_directory(temp):
    # The runner and the fixed container UID may differ. Only mount this public fixture subtree.
    path = Path(temp).resolve() / 'inputs'
    path.mkdir()
    path.chmod(0o755)
    return path


def compile_archive(cache):
    cache.mkdir(parents=True, exist_ok=True)
    lock = json.loads(ENGINE['LOCK'].read_bytes())
    image = lock['images']['engine']['reference']
    ENGINE['ensure_image'](image)
    inputs = {a['directory']: ENGINE['download'](a, cache) for a in lock['assets']
              if a['directory'] in ('amxx', 'reapi')}
    with tempfile.TemporaryDirectory(prefix='visit-builder-') as tmp:
        work = inputs_directory(tmp)
        shutil.copyfile(inputs['amxx'], work / 'amxx.tar.gz')
        with zipfile.ZipFile(inputs['reapi']) as api:
            for name in api.namelist():
                if name.startswith('addons/amxmodx/scripting/include/') and name.endswith('.inc'):
                    api.extract(name, work / 'reapi')
        for path in (HERE / 'goldsrcops_visits.sma', HERE / 'visit-counters.inc', HERE / 'visit-pilot.inc',
                     HERE / 'tests/compile-host.sh'):
            shutil.copyfile(path, work / path.name)
        result = ENGINE['docker'](
            'run', '--rm', '--pull=never', '--network=none', '--user=1000:1000', '--cap-drop=ALL',
            '--security-opt=no-new-privileges', '--cpus=1', '--memory=1g', '--pids-limit=128',
            '--mount', f'type=bind,source={work},target=/inputs,readonly', '--entrypoint', '/usr/bin/timeout',
            image, '--kill-after=5', '45', 'bash', '/inputs/compile-host.sh', timeout=70)
        rows = re.findall(r'^HOST_BINARY (\S+)$', result.stdout, re.M)
        require(len(rows) == 1, 'Expected one compiler output')
        return package.build(base64.b64decode(rows[0], validate=True))


def artifacts(raw):
    package.verify(raw, package.ARCHIVE)
    inventory = package.inventory(lambda name: (OPS / name).read_bytes())
    return {package.NAME: raw, package.NAME + '.sha256': f'{package.ARCHIVE}  {package.NAME}\n'.encode(),
            'installer.sha256': inventory}


def verify(directory):
    require(not directory.is_symlink() and directory.is_dir(), 'Expected artifact directory')
    paths = list(directory.iterdir())
    require(len(paths) == 3 and all(not p.is_symlink() and p.is_file() and p.stat().st_size < 65536
                                    for p in paths), 'Expected three bounded regular files')
    actual = {p.name: p.read_bytes() for p in paths}
    raw = actual.get(package.NAME, b'')
    require(actual == artifacts(raw), 'Unexpected artifact inventory, checksum or installer code')
    print(f'Verified {package.ARCHIVE}  {package.NAME} (observation disabled)', flush=True)
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('build', 'verify'))
    parser.add_argument('directory', type=Path)
    parser.add_argument('--cache', type=Path)
    args = parser.parse_args()
    if args.action == 'build':
        if args.cache is None:
            parser.error('build requires --cache')
        outputs = artifacts(compile_archive(args.cache))
        args.directory.mkdir(parents=True, exist_ok=False)
        for name, content in outputs.items():
            with (args.directory / name).open('xb') as handle:
                handle.write(content)
    verify(args.directory)


if __name__ == '__main__':
    main()
