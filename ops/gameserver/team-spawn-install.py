#!/usr/bin/env python3
"""Stage or remove the reviewed 32-slot overlay on a stopped game service."""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from team_spawn_package import LOADER, MAPS, PLUGIN, digest, require, verify

GAME = 'goldsrcops-gameserver.service'
PROFILE = '9f967f0dae72374807e8cfc2dd8b906ba931fded8773de3c2259cf0e36fc3b88'
COMMAND = (r'ExecStart=/var/lib/goldsrc/server/hlds_run -game cstrike -console -strictportbind '
           r'-ip 0\.0\.0\.0 -port ([1-9][0-9]{0,4}) \+servercfgfile goldsrcops-public\.cfg '
           r'\+maxplayers 4 \+map de_dust2')


def secure(path):
    require(path.is_absolute() and '..' not in path.parts, 'Invalid path')
    for item in (path, *path.parents):
        require(not item.is_symlink(), 'Unexpected symbolic link')


def read(path, limit=65536, owner=True):
    secure(path)
    info = path.stat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and 0 < info.st_size <= limit,
            'Invalid input file')
    if owner:
        require(info.st_uid == os.geteuid() and not info.st_mode & 0o022, 'Unsafe file ownership')
    return path.read_bytes()


def sync(directory):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def write(path, data, gid, mode, previous=None):
    secure(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fchown(stream.fileno(), -1, gid)
            os.fchmod(stream.fileno(), mode)
            os.fsync(stream.fileno())
            if previous is None:
                os.link(temp, path)
            else:
                require(read(path) == previous, 'Baseline changed')
                os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)
    sync(path.parent)


def checksum(path, raw):
    return f'{digest(raw)}  {path}\n'.encode()


class Capacity:
    def __init__(self, root, *, server=None):
        self.config = root / 'etc/goldsrcops/gameserver'
        self.state = root / 'var/lib/goldsrcops-player-backup'
        self.game = (server or root / 'var/lib/goldsrc/server') / 'cstrike'
        self.amx = self.game / 'addons/amxmodx'
        self.unit = root / 'etc/systemd/system' / GAME
        self.drop = self.unit.with_name(GAME + '.d') / '50-team-spawns.conf'
        self.baseline = self.config / 'player-data-backup-baseline.sha256'
        self.checks = self.config / 'team-spawns.sha256'
        self.plugin = self.amx / 'plugins' / PLUGIN
        self.loader = self.amx / 'configs' / LOADER

    def prepare(self, package, package_hash, unit_hash, baseline_hash, rollback=False):
        plugin, loader = verify(package, package_hash)
        unit = read(self.unit)
        require(digest(unit) == unit_hash, 'Unit drift')
        starts = [line for line in unit.decode().splitlines() if re.match(r'^\s*ExecStart\s*=', line)]
        match = re.fullmatch(COMMAND, starts[0]) if len(starts) == 1 else None
        require(match and int(match.group(1)) <= 65535, 'Unexpected service command')
        require(not self.drop.parent.is_symlink(), 'Invalid drop-in directory')
        for path in self.drop.parent.glob('*.conf'):
            if path != self.drop:
                require(not re.search(rb'(?m)^\s*ExecStart\s*=', read(path)), 'Conflicting service command')
        cycle = self.game / 'goldsrcops-mapcycle.txt'
        profile = self.game / 'goldsrcops-fast-reentry-v1.cfg'
        rotation = ''.join(name + '\n' for name in MAPS).encode()
        if not rollback:
            require(read(cycle) == rotation and digest(read(profile)) == PROFILE, 'Unexpected profile')
            for name, sha in MAPS.items():
                require(digest(read(self.game / 'maps' / (name + '.bsp'), 32 << 20, False)) == sha,
                        'Unexpected BSP')
            for path in (self.amx / 'configs').glob('plugins*.ini'):
                if PLUGIN.encode() in read(path).lower():
                    raise ValueError('Duplicate plugin registration')
        checks = checksum(self.plugin, plugin) + checksum(self.loader, loader) + checksum(cycle, rotation)
        checks += f'{PROFILE}  {profile}\n'.encode()
        for name, sha in MAPS.items():
            checks += f'{sha}  {self.game}/maps/{name}.bsp\n'.encode()
        start = starts[0].replace('+maxplayers 4 ', '+maxplayers 32 ')
        # A failed condition skips startup without a restart loop.
        drop = (f'[Service]\nExecCondition=/usr/bin/sha256sum --strict --check --status {self.checks}\n'
                f'ExecStart=\n{start}\n').encode()
        gid = self.amx.stat().st_gid
        # The override is always created last and removed first.
        self.files = [(self.plugin, plugin, gid, 0o640), (self.loader, loader, gid, 0o640),
                      (self.checks, checks, gid, 0o640), (self.drop, drop, os.getegid(), 0o644)]
        for path, data, group, mode in self.files:
            secure(path)
            parent = path.parent.stat()
            require(parent.st_uid == os.geteuid() and not parent.st_mode & 0o022, 'Unsafe target directory')
            if rollback:
                self.check_file(path, data, group, mode)
            else:
                require(not path.exists(), 'Occupied overlay path')
        old = read(self.baseline)
        require(stat.S_IMODE(self.baseline.stat().st_mode) == 0o600, 'Unexpected baseline mode')
        suffix = b''.join(checksum(p, raw) for p, raw, _, _ in self.files)
        self.before = old.removesuffix(suffix) if rollback else old
        self.after = self.before + suffix
        require(digest(self.before) == baseline_hash and self.before.endswith(b'\n')
                and len(self.after) <= 65536 and old == (self.after if rollback else self.before),
                'Unexpected backup baseline')
        require(all(str(p).encode() not in self.before for p, *_ in self.files), 'Duplicate baseline entry')
        self.rollback = rollback

    @staticmethod
    def check_file(path, data, group, mode):
        require(read(path) == data and path.stat().st_gid == group
                and stat.S_IMODE(path.stat().st_mode) == mode, 'Overlay drift')

    def check(self, installed):
        require(read(self.baseline) == (self.after if installed else self.before), 'Baseline mismatch')
        for path, data, group, mode in self.files:
            if installed:
                self.check_file(path, data, group, mode)
            else:
                require(not path.exists() and not path.is_symlink(), 'Unexpected overlay residue')

    def transition(self):
        self.check(self.rollback)
        group = self.baseline.stat().st_gid
        if self.rollback:
            for path, data, gid, mode in reversed(self.files):
                self.check_file(path, data, gid, mode)
                path.unlink()
                sync(path.parent)
            write(self.baseline, self.before, group, 0o600, self.after)
        else:
            for path, data, gid, mode in self.files[:-1]:
                write(path, data, gid, mode)
            write(self.baseline, self.after, group, 0o600, self.before)
            write(*self.files[-1])
        self.check(not self.rollback)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('plan', 'install', 'rollback'))
    parser.add_argument('--package', required=True, type=Path)
    for name in ('package', 'unit', 'baseline'):
        parser.add_argument('--' + name + '-sha256', required=True)
    args = parser.parse_args()
    require(os.geteuid() == os.getegid() == 0 and not any(k.startswith('GOLDSRCOPS_') for k in os.environ),
            'Requires a clean root environment')
    import player_data_schedule as policy

    def guard(name, phase):
        subprocess.run(['/usr/bin/bash', str(HERE / name), phase], timeout=30, check=True,
                       stdout=subprocess.DEVNULL)

    print(json.dumps(stage(Capacity(Path('/')), args, policy, guard)))


def stage(host, args, policy, guard):
    state = host.state
    guard('addon-upgrade-guard.sh', 'identity')
    with (policy.lock(state / 'schedule.lock'),
          policy.lock(host.config / 'player-data-backup.lock', shared=True),
          policy.lock(host.config / 'game-event-pilot-install.lock', shared=True),
          policy.lock(host.config / 'managed-profile.lock', shared=True)):
        pending = state / 'team-spawns-pending.json'
        for name in ('pending.json', 'agent-upgrade-pending.json', 'addon-upgrade-pending.json', pending.name):
            require(not (state / name).exists() and not (state / name).is_symlink(), 'Pending operation')
        phase = 'preflight' if args.action == 'plan' else 'quiescent'
        guard('player-data-schedule-guard.sh', phase)
        host.prepare(read(args.package), args.package_sha256, args.unit_sha256, args.baseline_sha256,
                     args.action == 'rollback')
        result = dict(action=args.action, package=args.package_sha256, unit=args.unit_sha256,
                      previous=digest(host.before), installed=digest(host.after))
        if args.action != 'plan':
            journal = state / ('team-spawns-' + args.action + '-' + result['installed'])
            journal.mkdir(mode=0o700)
            policy.write_json(pending, result)
            write(journal / 'previous.sha256', host.before, os.getegid(), 0o600)
            write(journal / 'installed.sha256', host.after, os.getegid(), 0o600)
            guard('player-data-schedule-guard.sh', 'quiescent')
            host.transition()
            guard('player-data-schedule-guard.sh', 'quiescent')
            policy.write_json(journal / 'staged.json', result)
            pending.unlink()
            sync(state)
        return result


if __name__ == '__main__':
    os.umask(0o077)
    main()
