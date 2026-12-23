#!/usr/bin/env python3
"""Stage a pinned stock-profile round plugin while the game is stopped."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import adaptive_rounds_package as package
import player_data_schedule as policy
from player_storage_pair import baseline_rows
import team_spawn_package as team
from team_spawn_package import digest, require

spec = importlib.util.spec_from_file_location('capacity', HERE / 'team-spawn-install.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
read, checksum = base.read, base.checksum
PENDING = 'addon-upgrade-pending.json'
PERSISTENT = '30-game-event-persistent.conf'
GUARDS = {
    '20-guarded-autostart.conf': b'[Service]\nExecCondition=/usr/local/libexec/goldsrcops-gameserver-boot-guard --verify\n',
    PERSISTENT: b'[Service]\nExecCondition=\nExecCondition=/usr/local/libexec/goldsrcops-game-event-persistent --guard-game\n',
}


def trusted(path):
    base.secure(path)
    info = path.stat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
            and not info.st_mode & 0o022, 'Unsafe target directory')


class Rounds(base.Capacity):
    def __init__(self, root):
        super().__init__(root)
        self.stock = base.Capacity(root)
        self.plugin = self.amx / 'plugins' / package.PLUGIN
        self.loader = self.amx / 'configs' / package.LOADER
        self.drop = self.drop.with_name('60-adaptive-rounds.conf')
        self.checks = self.config / 'adaptive-rounds.sha256'

    def stock_files(self, unit_hash):
        stock = self.stock
        unit = read(self.unit)
        require(digest(unit) == unit_hash, 'Unit drift')
        starts = [line for line in unit.decode().splitlines() if re.match(r'^\s*ExecStart\s*=', line)]
        match = re.fullmatch(base.COMMAND, starts[0]) if len(starts) == 1 else None
        require(match and int(match.group(1)) <= 65535, 'Unexpected service command')
        require((self.drop.parent / PERSISTENT).is_file(), 'Missing persistent guard')
        for path in self.drop.parent.glob('*.conf'):
            if path.name in GUARDS:
                require(read(path) == GUARDS[path.name], 'Startup guard drift')
            elif path not in (stock.drop, self.drop):
                require(not re.search(rb'(?m)^\s*(ExecStart|ExecCondition)\s*=', read(path)),
                        'Conflicting service override')
        start = starts[0].replace('+maxplayers 4 ', '+maxplayers 32 ')
        drop = (f'[Service]\nExecCondition=/usr/bin/sha256sum --strict --check --status {stock.checks}\n'
                f'ExecStart=\n{start}\n').encode()
        require(read(stock.drop) == drop, 'Expected Team Spawns override')
        loader = (team.PLUGIN + '\n').encode()
        require(read(stock.loader) == loader and digest(read(stock.plugin)) == team.PLUGIN_SHA256,
                'Team Spawns drift')
        profile = self.game / 'goldsrcops-fast-reentry-v1.cfg'
        cycle = self.game / 'goldsrcops-mapcycle.txt'
        rotation = ''.join(name + '\n' for name in team.MAPS).encode()
        require(read(cycle) == rotation and digest(read(profile)) == base.PROFILE, 'Profile drift')
        checks = checksum(stock.plugin, read(stock.plugin)) + checksum(stock.loader, loader)
        checks += checksum(cycle, rotation) + checksum(profile, read(profile))
        for name, sha in team.MAPS.items():
            bsp = self.game / 'maps' / (name + '.bsp')
            require(digest(read(bsp, 32 << 20, False)) == sha, 'Map drift')
            checks += f'{sha}  {bsp}\n'.encode()
        require(read(stock.checks) == checks, 'Team Spawns checks drift')
        weapons = self.amx / 'plugins/goldsrcops_weapon_selection.amxx'
        vault = self.amx / 'modules/nvault_amxx_i386.so'
        require(digest(read(weapons, 4 << 20)) == package.WEAPONS
                and digest(read(vault, 4 << 20)) == package.NVAULT, 'Expected stock 0.42.0')
        bots = self.game / 'addons/yapb'
        require(not bots.exists() and not bots.is_symlink(), 'Unexpected bot profile')
        return (stock.plugin, stock.loader, stock.checks, stock.drop, weapons, vault)

    def prepare(self, raw, expected, unit_hash, baseline_hash, rollback):
        plugin, loader = package.verify(raw, expected)
        for directory in (self.config, self.drop.parent, self.amx, self.plugin.parent, self.loader.parent):
            trusted(directory)
        stock = self.stock_files(unit_hash)
        maps = self.loader.parent / 'maps'
        base.secure(maps)
        for path in (*self.loader.parent.glob('plugins*.ini'), *maps.glob('**/plugins*.ini')):
            if path != self.loader:
                require(package.PLUGIN.encode() not in read(path).lower(), 'Duplicate registration')
        gid = self.amx.stat().st_gid
        checks = checksum(self.plugin, plugin) + checksum(self.loader, loader)
        checks += b''.join(checksum(p, read(p, 4 << 20)) for p in stock)
        drop = f'[Service]\nExecCondition=/usr/bin/sha256sum --strict --check --status {self.checks}\n'.encode()
        # The inherited transition writes the last file after the baseline and removes it first.
        self.files = [(self.plugin, plugin, gid, 0o640), (self.checks, checks, gid, 0o640),
                      (self.drop, drop, os.getegid(), 0o644), (self.loader, loader, gid, 0o640)]
        old = read(self.baseline)
        require(stat.S_IMODE(self.baseline.stat().st_mode) == 0o600, 'Unexpected baseline mode')
        suffix = b''.join(checksum(path, data) for path, data, *_ in self.files)
        self.before = old.removesuffix(suffix) if rollback else old
        self.after = self.before + suffix
        require(digest(self.before) == baseline_hash, 'Unexpected stock baseline')
        pins = {name: sha for sha, name in baseline_rows(self.before)}
        require(all(pins.get(str(p)) == digest(read(p, 4 << 20)) for p in stock), 'Incomplete stock baseline')
        require(all(str(p) not in pins for p, *_ in self.files), 'Occupied baseline entry')
        baseline_rows(self.after)
        self.rollback = rollback
        self.check(rollback)


def plan_hash(plan):
    return digest(json.dumps(plan, sort_keys=True, separators=(',', ':')).encode())


def stage(host, args, guard):
    state = host.state
    guard('addon-upgrade-guard.sh', 'identity')
    with (policy.lock(state / 'schedule.lock'),
          policy.lock(host.config / 'player-data-backup.lock', shared=True),
          policy.lock(host.config / 'game-event-pilot-install.lock', shared=True),
          policy.lock(host.config / 'managed-profile.lock', shared=True)):
        for name in ('pending.json', 'agent-upgrade-pending.json', 'team-spawns-pending.json', PENDING):
            require(not (state / name).exists() and not (state / name).is_symlink(), 'Pending operation')
        phase = 'quiescent' if args.apply else 'preflight'

        def validate(rollback):
            guard('player-data-schedule-guard.sh', phase)
            host.prepare(read(args.package), args.package_sha256, args.unit_sha256, args.baseline_sha256, rollback)

        rollback = args.action == 'rollback'
        validate(rollback)
        plan = dict(schema=1, component='adaptive-rounds', action=args.action, operation=args.operation,
                    package=args.package_sha256, unit=args.unit_sha256, previous=digest(host.before),
                    installed=digest(host.after))
        identity = plan_hash(plan)
        journal = state / ('adaptive-rounds-' + args.operation)
        require(not journal.exists() and not journal.is_symlink(), 'Operation already claimed')
        if not rollback:
            reverse_journal = journal.with_name(journal.name + '-undo')
            require(not reverse_journal.exists() and not reverse_journal.is_symlink(), 'Rollback ID unavailable')
        if not args.apply:
            result = dict(plan, phase='planned', planSha256=identity)
            if not rollback:
                reverse = dict(plan, action='rollback', operation=args.operation + '-undo')
                result.update(rollbackOperation=reverse['operation'], rollbackSha256=plan_hash(reverse))
            return result
        require(args.apply == identity, 'Expected reviewed plan digest')
        require(not policy.weekly_slot(policy.now()), 'Weekly maintenance window')
        journal.mkdir(mode=0o700)
        policy.write_json(journal / 'plan.json', plan)
        pending = state / PENDING
        claim = dict(schema=1, component='adaptive-rounds', planSha256=identity)
        policy.write_json(pending, claim)
        base.write(journal / 'previous.sha256', host.before, os.getegid(), 0o600)
        base.write(journal / 'installed.sha256', host.after, os.getegid(), 0o600)
        validate(rollback)
        require(digest(host.after) == plan['installed'], 'Changed installation plan')
        host.transition()
        validate(not rollback)
        require(digest(host.after) == plan['installed'], 'Changed installation result')
        result = dict(plan, phase='staged', planSha256=identity)
        policy.write_json(journal / 'staged.json', result)
        require(policy.read_json(pending) == claim, 'Changed pending claim')
        pending.unlink()
        base.sync(state)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('action', choices=('install', 'rollback'))
    parser.add_argument('--operation', required=True)
    parser.add_argument('--package', required=True, type=Path)
    for name in ('package', 'unit', 'baseline'):
        parser.add_argument('--' + name + '-sha256', required=True)
    parser.add_argument('--apply', metavar='PLAN_SHA256', help='Stage on an already stopped server')
    args = parser.parse_args()
    require(re.fullmatch('[a-z0-9][a-z0-9-]{0,47}', args.operation), 'Invalid operation identifier')
    require(args.action != 'install' or len(args.operation) <= 43, 'Reserve space for rollback ID')
    require(os.geteuid() == os.getegid() == 0 and not any(k.startswith('GOLDSRCOPS_') for k in os.environ),
            'Requires a clean root environment')

    def guard(name, phase):
        subprocess.run(['/usr/bin/bash', str(HERE / name), phase], timeout=30, check=True,
                       stdout=subprocess.DEVNULL)

    print(json.dumps(stage(Rounds(Path('/')), args, guard)))


if __name__ == '__main__':
    os.umask(0o077)
    main()
