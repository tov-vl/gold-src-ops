#!/usr/bin/env python3
"""Build or qualify the separately pinned practice-aware Adaptive Rounds ZIP."""
import argparse
from pathlib import Path
import runpy
import tempfile

HERE = Path(__file__).resolve().parent
release = runpy.run_path(str(HERE / 'release.py'))
combined = runpy.run_path(str(HERE.parent / 'tests/combined.py'))
rounds = combined['rounds']
package = rounds['package']
require = release['require']
read = release['PKG']['read']
NAME = 'adaptive-rounds-practice-v0.1.0-rc.2.zip'
PIN = '65253c5d1595af3cb0ad6ca6a9db8201e0c79735228e42a197d0d0f096ee9365'
CHECKSUM = f'{PIN}  {NAME}\n'.encode('ascii')
STOCK = 'adaptive-rounds-v0.1.0-rc.1.zip'
STOCK_PIN = '889a0fc1d6a5f347f3d525c4715f7fb0bfb70009c6ae0bc7d868bb5a0acb469c'


def verify(directory):
    require(not directory.is_symlink() and {p.name for p in directory.iterdir()} == {NAME, NAME + '.sha256'},
            'Expected the companion ZIP and checksum only')
    require(read(directory / (NAME + '.sha256')) == CHECKSUM, 'Unexpected companion checksum')
    raw = read(directory / NAME, PIN)
    package.verify(raw, PIN, practice=True)
    require(package.PRACTICE_ZIP == release['ZIP_SHA256'], 'Practice release pin drift')
    print(f'Verified practice companion {PIN}  {NAME}', flush=True)
    return raw


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument('action', choices=('build', 'verify', 'rehearse'))
    cli.add_argument('directory', type=Path)
    cli.add_argument('--practice', type=Path, required=True)
    cli.add_argument('--cache', type=Path)
    args = cli.parse_args()
    directory = args.directory
    if args.action == 'build':
        require(not directory.exists(), 'Choose a new companion directory')
    else:
        downloaded = verify(directory)
    release['verify'](args.practice)
    if args.action == 'verify':
        return

    with tempfile.TemporaryDirectory(prefix='practice-rounds-') as name:
        work = Path(name).resolve()
        cache = args.cache.resolve() if args.cache else work / 'cache'
        opts = release['inputs'](cache)
        if args.action == 'build':
            engine = work / 'engine'
            engine.mkdir()
            image = rounds['prepare'](opts, engine)
            raw = rounds['compile_archive'](image, engine, practice=True)
            package.verify(raw, PIN, practice=True)
            directory.mkdir()
            for filename, body in ((NAME, raw), (NAME + '.sha256', CHECKSUM)):
                with (directory / filename).open('xb') as output:
                    output.write(body)
            verify(directory)
        else:
            opts.package = args.practice / release['NAME']
            opts.stock_rounds = release['ENGINE']['download'](
                dict(name=STOCK, sha256=STOCK_PIN,
                     url=release['RELEASES'] + 'adaptive-rounds-v0.1.0/' + STOCK), cache)
            combined['check'](opts, work, downloaded=downloaded)


if __name__ == '__main__':
    main()
