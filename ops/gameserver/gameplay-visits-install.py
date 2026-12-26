#!/usr/bin/env python3
"""Stage or undo the observation-off overlay on a stopped, ordinary 32-slot server."""
import argparse
from collections import Counter
import contextlib
import fcntl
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
import adaptive_rounds_package as rounds
import gameplay_visits_package as package
import player_data_schedule as policy
from player_storage_pair import baseline_rows
import team_spawn_package as team
from team_spawn_package import digest, require

spec = importlib.util.spec_from_file_location('capacity', HERE / 'team-spawn-install.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
read, checksum = base.read, base.checksum
PENDING = 'addon-upgrade-pending.json'
PERSISTENT = (b'[Service]\nExecCondition=\n'
              b'ExecCondition=/usr/local/libexec/goldsrcops-game-event-persistent --guard-game\n')
LEGACY = b'[Service]\nExecCondition=/usr/local/libexec/goldsrcops-gameserver-boot-guard --verify\n'
PREFIX = 'gameplay-visits-'


def trusted(path):
    base.secure(path)
    info = path.stat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid() and not info.st_mode & 0o022,
            'Unsafe directory')


def absent(path):
    base.secure(path)
    require(not path.exists(), 'Occupied path')


def condition(path):
    return f'[Service]\nExecCondition=/usr/bin/sha256sum --strict --check --status {path}\n'.encode()


def table(paths):
    return b''.join(checksum(p, read(p, 4 << 20)) for p in paths)


class Visits(base.Capacity):
    def __init__(self, root):
        super().__init__(root)
        self.team = base.Capacity(root)
        self.plugin = self.amx / 'plugins' / package.PLUGIN
        self.loader = self.amx / 'configs' / package.LOADER
        self.drop = self.drop.with_name('70-gameplay-visits.conf')
        self.checks = self.config / 'gameplay-visits.sha256'

    def stock(self, unit_hash, pins):
        t = self.team
        folders = self.drop.parent
        persistent = folders / '30-game-event-persistent.conf'
        adaptive = folders / '60-adaptive-rounds.conf'
        rounds_table = self.config / 'adaptive-rounds.sha256'
        for directory in (self.config, folders, self.amx, self.plugin.parent, self.loader.parent, self.amx / 'modules'):
            trusted(directory)
        unit = read(self.unit)
        require(digest(unit) == unit_hash, 'Unit drift')
        commands = [s for s in unit.decode().splitlines() if re.match(r'^\s*ExecStart\s*=', s)]
        match = re.fullmatch(base.COMMAND, commands[0]) if len(commands) == 1 else None
        require(match and int(match.group(1)) <= 65535, 'Unexpected service command')
        start = commands[0].replace('+maxplayers 4 ', '+maxplayers 32 ')
        # The persistent guard resets the earlier autostart condition. Preserve the exact old file if present.
        legacy = folders / '20-guarded-autostart.conf'
        base.secure(legacy)
        self.legacy = legacy.exists()
        if self.legacy:
            require(read(legacy) == LEGACY, 'Unexpected autostart condition')
        require(set(folders.glob('*.conf')) - {legacy, self.drop} == {persistent, t.drop, adaptive}
                and read(persistent) == PERSISTENT and read(adaptive) == condition(rounds_table)
                and read(t.drop) == condition(t.checks) + f'ExecStart=\n{start}\n'.encode(),
                'Unexpected startup guards or player capacity')

        cycle = self.game / 'goldsrcops-mapcycle.txt'
        profile = self.game / 'goldsrcops-fast-reentry-v1.cfg'
        require(read(cycle) == ''.join(name + '\n' for name in team.MAPS).encode()
                and digest(read(profile)) == base.PROFILE, 'Game profile drift')
        rotation = table((t.plugin, t.loader, cycle, profile))
        for name, sha in team.MAPS.items():
            bsp = self.game / 'maps' / (name + '.bsp')
            require(digest(read(bsp, 32 << 20, False)) == sha, 'Map drift')
            rotation += f'{sha}  {bsp}\n'.encode()
        require(read(t.checks) == rotation, 'Team Spawns inventory drift')

        plugins, configs = self.plugin.parent, self.loader.parent
        main = configs / 'plugins.ini'
        events = plugins / 'goldsrcops_game_events.amxx'
        weapons = plugins / 'goldsrcops_weapon_selection.amxx'
        maps = plugins / 'goldsrcops_map_menu.amxx'
        vault = self.amx / 'modules/nvault_amxx_i386.so'
        sockets = self.amx / 'modules/sockets_amxx_i386.so'
        registrations = {main: events, configs / 'plugins-goldsrcops-weapons.ini': weapons,
                         configs / 'plugins-goldsrcops-maps.ini': maps, t.loader: t.plugin,
                         configs / rounds.LOADER: plugins / rounds.PLUGIN}
        require(set(configs.glob('plugins*.ini')) - {self.loader} == registrations.keys()
                and all(read(path) == (plugin.name + '\n').encode() for path, plugin in registrations.items()),
                'Unexpected plugin registration')
        absent(self.game / 'addons/yapb')
        overrides = configs / 'maps'
        base.secure(overrides)
        if overrides.exists():
            trusted(overrides)
            for path in overrides.rglob('*'):
                require(not path.is_symlink() and not path.match('plugins*.ini'), 'Map plugin overrides')
        for path, sha in ((t.plugin, team.PLUGIN_SHA256), (plugins / rounds.PLUGIN, rounds.BINARY),
                          (weapons, rounds.PRACTICE_BASE_WEAPONS), (vault, rounds.NVAULT), (sockets, package.SOCKETS)):
            require(digest(read(path, 4 << 20)) == sha, 'Unexpected dependency')
        group = self.amx.stat().st_gid
        info = sockets.stat()
        require(info.st_mode & (0o040 if info.st_gid == group else 0o004), 'Unreadable Sockets')
        members = (plugins / rounds.PLUGIN, configs / rounds.LOADER, t.plugin, t.loader,
                   t.checks, t.drop, weapons, vault)
        require(read(rounds_table) == table(members), 'Adaptive Rounds inventory drift')
        # The existing persistent guard authenticates the event producer against its signed payload.
        for path in {*members, *registrations, self.unit, persistent, cycle, profile, maps, rounds_table, adaptive}:
            require(pins.get(str(path)) == digest(read(path, 4 << 20)), 'Incomplete stock baseline')
        return sockets, events, main, rounds_table, adaptive

    def prepare(self, args):
        plugin, loader = package.verify(read(args.package), args.package_sha256)
        old = read(self.baseline)
        require(self.baseline.stat().st_gid == os.getegid() and stat.S_IMODE(self.baseline.stat().st_mode) == 0o600,
                'Unexpected baseline metadata')
        rows = baseline_rows(old)
        # Reconstruct the predecessor even when a write was interrupted before the loader was added.
        self.before = b''.join(old.splitlines(keepends=True)[:34])
        require(len(rows) in (34, 38) and b'\r' not in old and digest(self.before) == args.baseline_sha256,
                'Unexpected predecessor')
        pins = {name: sha for sha, name in rows[:34]}
        counts = Counter(name for _, name in rows[:34])
        repeated = {str(self.loader.parent / name) for name in
                    ('plugins-goldsrcops-weapons.ini', 'plugins/goldsrcops-weapon-selection.cfg')}
        require(len(pins) == 32 and {p for p, count in counts.items() if count == 2} == repeated,
                'Wrong baseline shape')
        dependencies = self.stock(args.unit_sha256, pins)
        checks = checksum(self.plugin, plugin) + checksum(self.loader, loader) + table(dependencies)
        gid = self.amx.stat().st_gid
        self.files = [(self.plugin, plugin, gid, 0o640), (self.checks, checks, gid, 0o640),
                      (self.drop, condition(self.checks), os.getegid(), 0o644), (self.loader, loader, gid, 0o640)]
        require(all(str(path) not in pins for path, *_ in self.files), 'Occupied baseline entry')
        self.after = self.before + b''.join(checksum(path, data) for path, data, *_ in self.files)
        require(len(baseline_rows(self.after)) == 38 and old in (self.before, self.after), 'Unexpected baseline')
        self.rollback = args.action == 'rollback'


def script_hash():
    trusted(HERE)
    return digest(package.inventory(lambda name: read(HERE / name, 1 << 20)))


def plan_hash(plan):
    return digest(json.dumps(plan, sort_keys=True, separators=(',', ':')).encode())


@contextlib.contextmanager
def locked(host):
    """Use the four existing maintenance locks without creating files during a read-only plan."""
    policy.private_path(host.state, directory=True)
    trusted(host.config)
    paths = (host.state / 'schedule.lock', host.config / 'player-data-backup.lock',
             host.config / 'game-event-pilot-install.lock', host.config / 'managed-profile.lock')
    with contextlib.ExitStack() as stack:
        for path in paths:
            descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            stack.callback(os.close, descriptor)
            info = os.fstat(descriptor)
            mask = 0o077 if path.parent == host.state else 0o027
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.geteuid()
                    and not info.st_mode & mask, 'Unexpected maintenance lock')
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def claim_for(plan):
    return dict(schema=1, component='gameplay-visits', planSha256=plan_hash(plan))


def receipt(plan):
    return dict(plan, phase='staged', planSha256=plan_hash(plan))


def encode(data):
    return (json.dumps(data, separators=(',', ':')) + '\n').encode()


def check_claim(path, plan):
    base.Capacity.check_file(path, encode(claim_for(plan)), os.getegid(), 0o600)


def records(host, plan):
    return {'plan.json': encode(plan), 'previous.sha256': host.before,
            'installed.sha256': host.after, 'staged.json': encode(receipt(plan))}


def journal_files(directory, expected):
    policy.private_path(directory, directory=True)
    names = {path.name for path in directory.iterdir()}
    order = list(expected)
    require(names == set(order[:len(names)]), 'Unknown or incomplete journal sequence')
    for name in names:
        base.Capacity.check_file(directory / name, expected[name], os.getegid(), 0o600)
    return len(names)


def reconcile(host, plan, journal, pending):
    """Report durable facts only. Never complete, retry or remove an interrupted claim."""
    count = journal_files(journal, records(host, plan))
    base.secure(pending)
    claimed = pending.exists()
    if claimed:
        require(count, 'Claim without a plan')
        check_claim(pending, plan)
    installed = read(host.baseline) == host.after
    present = []
    for path, data, gid, mode in host.files:
        base.secure(path)
        if path.exists():
            host.check_file(path, data, gid, mode)
            present.append(path.name)
    target = (not installed and not present) if host.rollback else (installed and len(present) == 4)
    if count == 4:
        require(target, 'Staged receipt disagrees with disk')
    complete = count == 4 and not claimed
    return dict(phase='staged' if complete else 'unresolved', planSha256=plan_hash(plan),
                journalFiles=count, pending=claimed, installedBaseline=installed, present=present)


def stage(host, args, guard):
    reverse = args.action == 'rollback'
    operation = args.operation.removesuffix('-undo') if reverse else args.operation
    require(re.fullmatch('[a-z0-9][a-z0-9-]{0,42}', operation) and not operation.endswith('-undo')
            and (not reverse or args.operation == operation + '-undo'), 'Invalid operation identifier')

    def checked_guard(name, phase):
        require(args.installer_sha256 == script_hash(), 'Installer inventory drift')
        guard(name, phase)

    checked_guard('addon-upgrade-guard.sh', 'identity')
    journal = host.state / (PREFIX + operation)
    undo = journal.with_name(journal.name + '-undo')
    pending = host.state / PENDING
    with locked(host):
        require(not any(p != pending for p in host.state.glob('*pending.json')), 'Other pending operation')
        phase = 'quiescent' if args.apply is not None else 'preflight'

        def validate(installed):
            if not args.reconcile:
                checked_guard('player-data-schedule-guard.sh', phase)
            host.prepare(args)
            if not args.reconcile:
                host.check(installed)
            return dict(schema=1, component='gameplay-visits', action=args.action, operation=args.operation,
                        package=args.package_sha256, installer=args.installer_sha256, unit=args.unit_sha256,
                        previous=digest(host.before), installed=digest(host.after), legacyGuard=host.legacy,
                        gameGroup=host.amx.stat().st_gid, observationEnabled=False)

        if not args.reconcile:
            absent(pending)
            absent(undo)
            if not reverse:
                absent(journal)
        plan = validate(reverse)
        if reverse:
            forward = dict(plan, action='install', operation=operation)
            require(journal_files(journal, records(host, forward)) == 4, 'Incomplete installation journal')
            journal = undo
        if args.reconcile:
            return reconcile(host, plan, journal, pending)
        identity = plan_hash(plan)
        if args.apply is None:
            result = dict(plan, phase='planned', planSha256=identity)
            if not reverse:
                rollback = dict(plan, action='rollback', operation=operation + '-undo')
                result.update(rollbackOperation=rollback['operation'], rollbackSha256=plan_hash(rollback))
            return result
        require(args.apply == identity, 'Expected reviewed plan digest')
        require(not policy.weekly_slot(policy.now()), 'Weekly maintenance window')
        journal.mkdir(mode=0o700)
        base.sync(host.state)
        policy.write_json(journal / 'plan.json', plan)
        policy.write_json(pending, claim_for(plan))
        base.write(journal / 'previous.sha256', host.before, os.getegid(), 0o600)
        base.write(journal / 'installed.sha256', host.after, os.getegid(), 0o600)
        require(validate(reverse) == plan and journal_files(journal, records(host, plan)) == 3,
                'Changed installation plan')
        check_claim(pending, plan)
        host.transition()
        require(validate(not reverse) == plan, 'Changed installation result')
        result = receipt(plan)
        policy.write_json(journal / 'staged.json', result)
        require(journal_files(journal, records(host, plan)) == 4, 'Changed receipt')
        check_claim(pending, plan)
        pending.unlink()
        base.sync(host.state)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('action', choices=('install', 'rollback'))
    parser.add_argument('--operation', required=True)
    parser.add_argument('--package', required=True, type=Path)
    for name in ('package', 'installer', 'unit', 'baseline'):
        parser.add_argument('--' + name + '-sha256', required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--apply', metavar='PLAN_SHA256', help='Stage on an already stopped server')
    mode.add_argument('--reconcile', action='store_true', help='Read an existing journal and disk state')
    args = parser.parse_args()
    require(os.geteuid() == os.getegid() == 0 and not any(k.startswith('GOLDSRCOPS_') for k in os.environ)
            and sys.flags.isolated and sys.dont_write_bytecode, 'Requires a clean root environment and python3 -IB')

    def guard(name, phase):
        subprocess.run(['/usr/bin/bash', str(HERE / name), phase], timeout=30, check=True,
                       stdout=subprocess.DEVNULL)

    result = stage(Visits(Path('/')), args, guard)
    print(json.dumps(result))
    if result['phase'] == 'unresolved':
        raise SystemExit(2)


if __name__ == '__main__':
    os.umask(0o077)
    main()
