#!/usr/bin/env python3
"""Build a pinned disabled host ZIP or verify a downloaded build on a clean runner."""
import argparse
import json
from pathlib import Path
import runpy
import tempfile
import uuid

HERE = Path(__file__).resolve().parent
BUILDER = runpy.run_path(str(HERE / 'host_package.py'))
PKG = BUILDER['trial']
LAB = PKG['LAB']
ENGINE = LAB['SUITE']['ENGINE']
require = PKG['require']
NAME = 'solo-practice-v0.1.0-rc.5.zip'
ZIP_SHA256 = 'e538982b3dfa9643ff4821193102e8e49090c213f40e07a2a4bd4b92f8f116e1'
MANIFEST_SHA256 = 'dacf6f8914ed8a35cd34baf0a3bee3574c144722cea05be31fb50a4df94877ec'
CHECKSUM = f'{ZIP_SHA256}  {NAME}\n'.encode('ascii')
RELEASES = 'https://github.com/tov-vl/gold-src-ops/releases/download/'
UPSTREAM = 'https://raw.githubusercontent.com/yapb/'


def inputs(cache):
    cache.mkdir(parents=True, exist_ok=True)
    lock = json.loads(ENGINE['LOCK'].read_bytes())
    for asset in lock['assets']:
        ENGINE['download'](asset, cache)
    baseline = LAB['BASELINE']
    ENGINE['download'](baseline.player_source, cache)

    def fetch(url, pin):
        return ENGINE['download'](dict(name=url.rsplit('/', 1)[1], url=url, sha256=pin), cache)

    storage = fetch(RELEASES + baseline.player_path, baseline.player_sha256)
    spawns = fetch(RELEASES + baseline.spawns_path, baseline.spawns_sha256)
    bot = fetch('https://github.com/yapb/yapb/releases/download/4.4.957/yapb-4.4.957-linux.tar.xz', LAB['YAPB'])
    fetch(UPSTREAM + 'yapb/9b9d4b655898744dcef1f3dfb87bcd4b4554b41e/LICENSE', PKG['LICENSES']['LICENSE'])
    fetch(UPSTREAM + 'graph/e5a3d1025c546d722c9796c56149583c971077c0/LICENSE-GRAPH', PKG['LICENSES']['LICENSE-GRAPH'])
    ENGINE['ensure_image'](lock['images']['engine']['reference'])
    steam = lock['images']['steam']
    client = cache / 'steamclient.so'
    if not client.exists():
        ENGINE['ensure_image'](steam['reference'])
        docker = ENGINE['docker']
        container = 'solo-steam-' + uuid.uuid4().hex
        docker('create', '--name', container, '--network', 'none', '--entrypoint', '/bin/true', steam['reference'])
        try:
            docker('cp', container + ':' + steam['path'], str(client))
        finally:
            docker('rm', '-v', container)
    ENGINE['verify'](client, steam['sha256'])
    return argparse.Namespace(cache=cache, steam_client=client, player_storage=storage,
                              team_spawns=spawns, yapb=bot, notices=cache)


def verify(directory):
    require(not directory.is_symlink() and {p.name for p in directory.iterdir()} == {NAME, NAME + '.sha256'},
            'Expected the release ZIP and checksum only')
    require(PKG['read'](directory / (NAME + '.sha256')) == CHECKSUM, 'Unexpected checksum record')
    raw = PKG['read'](directory / NAME, ZIP_SHA256)
    build, files = BUILDER['host']['verify'](raw)
    manifest = BUILDER['host']['host_manifest'](BUILDER['host']['encode'](build))
    require(PKG['digest'](manifest) == MANIFEST_SHA256, 'Host manifest drift')
    PKG['check_plugins'](files[PKG['PLAYER']], files[PKG['EVENTS']])
    print(f"Verified {len(build['files']) + 1} entries, disabled at startup, {ZIP_SHA256}  {NAME}", flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument('action', choices=('build', 'verify', 'rehearse'))
    cli.add_argument('directory', type=Path)
    cli.add_argument('--cache', type=Path)
    args = cli.parse_args()
    if args.action != 'build':
        verify(args.directory)
        if args.action == 'verify':
            return
    else:
        require(not args.directory.exists(), 'Choose a new release directory')

    with tempfile.TemporaryDirectory(prefix='solo-release-') as name:
        work = Path(name).resolve()
        opts = inputs(args.cache.resolve() if args.cache else work / 'cache')
        if args.action == 'build':
            raw, pin = BUILDER['build'](opts, work)
            require(pin == ZIP_SHA256, 'Rebuild differs from the reviewed host ZIP')
            args.directory.mkdir()
            with (args.directory / NAME).open('xb') as output:
                output.write(raw)
            with (args.directory / (NAME + '.sha256')).open('xb') as output:
                output.write(CHECKSUM)
            verify(args.directory)
        else:
            opts.package, opts.sha256 = args.directory / NAME, ZIP_SHA256
            opts.host, opts.only = True, 'engine'
            suite = runpy.run_path(str(HERE.parent / 'tests/trial.py'))
            suite['check'](opts, work)


if __name__ == '__main__':
    main()
