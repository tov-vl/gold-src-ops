#!/usr/bin/env python3
"""Upgrade Team Spawns 0.1.0 to 0.1.1 on the existing 32-slot profile."""
import argparse
from collections import Counter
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
import player_storage_pair as storage
import team_spawn_package as team
from team_spawn_package import digest, require


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


# Reuse the ordinary five-plugin host checks and existing maintenance locks.
stock = module('stock', 'gameplay-visits-install.py')
vault = module('vault', 'player-data-bundle.py')
base, policy, read = stock.base, stock.policy, stock.read
INSTALLER = ('team-spawn-upgrade.py', 'player-data-bundle.py', *stock.package.INSTALLER)
OLD = 'b59fcb08d7d634867c494f99c282dc0f61ab8262412bfbbde20c13dcd6cabcea'
NEW = 'eef88aa18fe8ab996662b6c76ffcc0a1a71b3882dae2fd67e5d615e1e00c25f4'
COMPONENT = 'team-spawn-upgrade'


def inventory(reader):
    return ''.join(f'{digest(reader(HERE / n))}  ops/gameserver/{n}\n' for n in INSTALLER).encode()


def script_hash():
    stock.trusted(HERE)
    return digest(inventory(lambda path: read(path, 1 << 20)))


def revised(table, changes):
    """Replace each referenced hash exactly once, preserving order and unrelated duplicates."""
    rows = storage.baseline_rows(table)
    paths = Counter(name for _, name in rows)
    require(all(paths[str(p)] == 1 for p in changes), 'Missing or repeated upgrade member')
    replacements = {str(p): digest(raw) for p, raw in changes.items()}
    return ''.join(f'{replacements.get(name, sha)}  {name}\n' for sha, name in rows).encode()


def closed_data(host):
    files = vault.inventory(host.amx / 'data/vault')
    contents = {name: digest(raw) if raw is not None else None for name, raw in files.items()}
    return stock.plan_hash([storage.semantic(files), contents])


class Overlay(stock.Visits):
    def __init__(self, root):
        super().__init__(root)
        self.root = root
        self.rounds = self.config / 'adaptive-rounds.sha256'
        # Keep the second startup check closed until the backup inventory agrees.
        self.order = (self.team.plugin, self.team.checks, self.baseline, self.rounds)

    def metadata(self):
        group = self.amx.stat().st_gid
        for directory in (self.config, self.drop.parent, self.amx, self.plugin.parent,
                          self.loader.parent, self.amx / 'modules'):
            stock.trusted(directory)
        for path in (*self.order, self.team.loader):
            base.secure(path)
            info = path.stat()
            expected = (os.getegid(), 0o600) if path == self.baseline else (group, 0o640)
            require((info.st_gid, stat.S_IMODE(info.st_mode)) == expected, 'Unexpected file metadata')
        return group

    def protected(self, unit_hash):
        pins = {name: sha for sha, name in storage.baseline_rows(self.before[self.baseline])}
        configs = self.loader.parent
        guards = self.drop.parent
        legacy = guards / '20-guarded-autostart.conf'
        base.secure(legacy)
        expected = {self.team.drop, guards / '30-game-event-persistent.conf', guards / '60-adaptive-rounds.conf'}
        if legacy.exists():
            expected.add(legacy)
        require(set(guards.glob('*.conf')) == expected, 'Unexpected service guard')
        require(digest(read(self.unit)) == unit_hash, 'Unit drift')
        for path in (self.loader, self.plugin, self.checks, self.game / 'addons/yapb'):
            stock.absent(path)
        overrides = configs / 'maps'
        base.secure(overrides)
        if overrides.exists():
            stock.trusted(overrides)
            require(all(not p.is_symlink() and not p.match('plugins*.ini') for p in overrides.rglob('*')),
                    'Map registration override')
        paths = {Path(p) for p in pins} | expected | set(configs.glob('plugins*.ini'))
        paths.update((self.unit, self.plugin.parent / 'goldsrcops_game_events.amxx',
                      self.amx / 'modules/sockets_amxx_i386.so'))
        maps = {self.game / 'maps' / (level + '.bsp'): sha for level, sha in team.MAPS.items()}
        paths.update(maps)
        frozen = []
        for path in sorted(paths - set(self.order)):
            require(path.is_relative_to(self.root), 'Unexpected baseline path')
            actual = digest(read(path, 32 << 20, owner=False))
            require(actual == pins.get(str(path), actual) == maps.get(path, actual), 'Protected content drift')
            info = path.stat()
            frozen.append((str(path), actual, info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)))
        return stock.plan_hash(frozen)

    def inspect(self, args):
        old, loader = team.verify(read(args.previous), OLD)
        new, same = team.verify(read(args.package), NEW, preview=True)
        require(read(self.team.loader) == loader == same, 'Unexpected loader')
        group = self.metadata()
        live = {p: read(p) for p in self.order}
        counts = Counter(name for _, name in storage.baseline_rows(live[self.baseline]))
        repeated = {str(self.loader.parent / n) for n in
                    ('plugins-goldsrcops-weapons.ini', 'plugins/goldsrcops-weapon-selection.cfg')}
        require(counts.total() == 34 and len(counts) == 32
                and {p for p, count in counts.items() if count == 2} == repeated, 'Unexpected baseline shape')

        def render(plugin):
            result = {self.team.plugin: plugin}
            for p in (self.team.checks, self.rounds, self.baseline):
                result[p] = revised(live[p], result)
            return result

        self.before, self.after = render(old), render(new)
        require(digest(self.before[self.baseline]) == args.baseline_sha256, 'Unexpected 0.1.0 baseline')
        rows = storage.baseline_rows(self.before[self.baseline])
        pins = {name: sha for sha, name in rows}
        require(all(pins.get(str(p)) == digest(data) for p, data in self.before.items() if p != self.baseline),
                'Unexpected startup inventory')
        index = self.position()
        if index == 0:
            self.stock(args.unit_sha256, pins)
        frozen = self.protected(args.unit_sha256)
        return dict(schema=1, component=COMPONENT, operation=args.operation, installer=args.installer_sha256,
                    unit=args.unit_sha256, protected=frozen, old=OLD, new=NEW, gameGroup=group, slots=32,
                    previous=args.baseline_sha256, installed=digest(self.after[self.baseline])), index

    def position(self):
        current = {p: read(p) for p in self.order}
        for index in range(len(self.order) + 1):
            if all(current[p] == (self.after if i < index else self.before)[p] for i, p in enumerate(self.order)):
                return index
        raise ValueError('Unknown or out-of-order file state')

    def replace(self, index, stop, check):
        step = 1 if stop > index else -1
        source, target = (self.before, self.after) if step == 1 else (self.after, self.before)
        while index != stop:
            check()
            self.metadata()
            require(self.position() == index, 'Changed file state')
            path = self.order[min(index, index + step)]
            info = path.stat()
            base.write(path, target[path], info.st_gid, stat.S_IMODE(info.st_mode), source[path])
            index += step


def window(until):
    now = policy.now()
    require(type(until) is int and now.timestamp() < until <= now.timestamp() + 3600, 'Invalid maintenance window')
    require(not policy.weekly_slot(now), 'Weekly maintenance window')


def save(path, data):
    base.write(path, data if isinstance(data, bytes) else stock.encode(data), os.getegid(), 0o600)


def saved(path):
    raw = read(path)
    base.Capacity.check_file(path, raw, os.getegid(), 0o600)
    return json.loads(raw)


def claim(plan, data):
    return dict(component=COMPONENT, planSha256=stock.plan_hash(plan), closedData=data)


def receipt(key, phase):
    return dict(key, phase=phase)


class Journal:
    def __init__(self, host, profile, action, previous=None):
        self.home = host.state / f"{COMPONENT}-{profile['operation']}.{action}"
        self.pending = host.state / stock.PENDING
        self.template = dict(profile, action=action, priorReceipt=previous)
        self.start, self.stop = (0, 4) if action == 'install' else (4, 0)
        source = host.before if action == 'install' else host.after
        self.backup = {p.name: data for p, data in source.items()}

    def plan(self, until):
        return dict(self.template, validUntil=until)

    def start_operation(self, plan, data):
        self.home.mkdir(mode=0o700)
        base.sync(self.home.parent)
        save(self.home / 'plan.json', plan)
        for name, raw in self.backup.items():
            save(self.home / name, raw)
        key = claim(plan, data)
        save(self.home / 'claim.json', key)
        save(self.pending, key)
        return key

    def incomplete_preparation(self, index):
        """A lost connection before publishing a claim cannot have replaced a target."""
        policy.private_path(self.home, directory=True)
        names = {path.name for path in self.home.iterdir()}
        ordered = ['plan.json', *self.backup, 'claim.json']
        if self.pending.exists() or names.issuperset(ordered):
            return False
        require(index == self.start and names == set(ordered[:len(names)]), 'Unknown early journal')
        if 'plan.json' in names:
            plan = saved(self.home / 'plan.json')
            require(type(plan.get('validUntil')) is int and plan == self.plan(plan['validUntil']), 'Plan drift')
        for name in names - {'plan.json'}:
            base.Capacity.check_file(self.home / name, self.backup[name], os.getegid(), 0o600)
        return True

    def audit(self, index, outstanding):
        policy.private_path(self.home, directory=True)
        items = {p.name for p in self.home.iterdir()}
        mandatory = {'plan.json', *self.backup, 'claim.json'}
        require(mandatory <= items <= mandatory | {'staged.json', 'restore.json', 'restored.json'},
                'Incomplete or invalid journal')
        plan = saved(self.home / 'plan.json')
        require(type(plan.get('validUntil')) is int and plan == self.plan(plan['validUntil']), 'Plan drift')
        key = saved(self.home / 'claim.json')
        require(re.fullmatch('[a-f0-9]{64}', key['closedData']) and key == claim(plan, key['closedData']),
                'Claim drift')
        records = {'plan.json': stock.encode(plan), **self.backup, 'claim.json': stock.encode(key)}
        if 'staged.json' in items:
            records['staged.json'] = stock.encode(receipt(key, 'staged'))
        if 'restore.json' in items:
            restore = saved(self.home / 'restore.json')
            require(type(restore['index']) is int and 0 <= restore['index'] <= 4
                    and type(restore['validUntil']) is int
                    and restore == self.restore_plan(key, restore['index'], 'staged.json' in items,
                                                     restore['validUntil']), 'Invalid restore plan')
            require(abs(index - self.start) <= abs(restore['index'] - self.start), 'Unexpected restore state')
            records['restore.json'] = stock.encode(restore)
            if 'restored.json' in items:
                records['restored.json'] = stock.encode(receipt(key, 'restored'))
                require(index == self.start, 'Unexpected restored files')
        elif 'staged.json' in items:
            require(index == self.stop, 'Receipt and files disagree')
        require(set(records) == items, 'Unknown journal records')
        for name, raw in records.items():
            base.Capacity.check_file(self.home / name, raw, os.getegid(), 0o600)
        if outstanding:
            base.Capacity.check_file(self.pending, stock.encode(key), os.getegid(), 0o600)
        phase = 'unresolved'
        if not outstanding:
            if 'restored.json' in items:
                phase = 'restored'
            elif 'staged.json' in items and 'restore.json' not in items:
                phase = 'staged'
        return key, phase, items

    def restore_plan(self, key, index, staged, until):
        return dict(key, action='restore-source', index=index, staged=staged, validUntil=until)

    def finish(self, key, phase, fence):
        save(self.home / (phase + '.json'), receipt(key, phase))
        index = self.stop if phase == 'staged' else self.start
        fence()
        require(self.audit(index, True)[0] == key, 'Changed pending operation')
        self.pending.unlink()
        base.sync(self.home.parent)
        require(self.audit(index, False)[:2] == (key, phase), 'Changed receipt')
        return receipt(key, phase)


def stage(host, args, guard):
    require(re.fullmatch('[a-z0-9][a-z0-9-]{0,42}', args.operation), 'Invalid operation name')
    require(args.action in ('install', 'rollback')
            and sum([args.apply is not None, args.restore is not None, args.reconcile, args.stopped]) <= 1,
            'Invalid operation')

    def check(name, phase):
        require(script_hash() == args.installer_sha256, 'Installer inventory drift')
        guard(name, phase)

    check('addon-upgrade-guard.sh', 'identity')
    with stock.locked(host):
        pending = host.state / stock.PENDING
        base.secure(pending)
        require(not any(p != pending for p in host.state.glob('*pending.json')), 'Other pending operation')
        if not args.reconcile and args.restore is None:
            stock.absent(pending)
            phase = 'quiescent' if args.apply is not None or args.stopped else 'preflight'
            check('player-data-schedule-guard.sh', phase)
        profile, index = host.inspect(args)
        forward = Journal(host, profile, 'install')
        if args.action == 'rollback':
            prior, status, _ = forward.audit(forward.stop, False)
            require(status == 'staged', 'Missing successful installation')
            journal = Journal(host, profile, 'rollback', stock.plan_hash(receipt(prior, status)))
        else:
            stock.absent(Journal(host, profile, 'rollback').home)
            journal = forward

        def stopped():
            window(args.until)
            check('addon-upgrade-guard.sh', 'closed')

        if args.reconcile or args.restore is not None:
            base.secure(journal.home)
            if not journal.home.exists():
                require(args.reconcile and index == journal.start and not pending.exists(), 'No matching claim')
                return dict(phase='not-started', pending=False, index=index)
            if journal.incomplete_preparation(index):
                require(args.reconcile, 'Incomplete preparation cannot be restored')
                return dict(phase='unresolved', pending=False, index=index, reason='incomplete-preparation')
            key, phase, files = journal.audit(index, pending.exists())
            result = dict(phase=phase, pending=pending.exists(), index=index, planSha256=key['planSha256'])
            if not pending.exists() or 'restore.json' in files or args.until is None:
                require(args.restore is None, 'No recoverable pending transition')
                return result
            undo = journal.restore_plan(key, index, 'staged.json' in files, args.until)
            stopped()
            require(closed_data(host) == key['closedData'], 'Player data changed')
            identity = stock.plan_hash(undo)
            if args.reconcile:
                return dict(result, restoreSha256=identity)
            require(args.restore == identity, 'Expected reviewed restore digest')
            save(journal.home / 'restore.json', undo)
            stop, phase = journal.start, 'restored'
        else:
            stock.absent(journal.home)
            require(index == journal.start, 'Wrong starting profile')
            window(args.until)
            plan = journal.plan(args.until)
            identity = stock.plan_hash(plan)
            if args.apply is None:
                return dict(plan, phase='planned', planSha256=identity)
            require(args.apply == identity, 'Expected reviewed plan digest')
            stopped()
            key = journal.start_operation(plan, closed_data(host))
            stop, phase = journal.stop, 'staged'

        def fence():
            stopped()
            require(journal.audit(host.position(), True)[0] == key, 'Claim changed')
            require(closed_data(host) == key['closedData'], 'Player data changed')

        require(host.inspect(args) == (profile, index), 'Changed initial state')
        host.replace(index, stop, fence)
        fence()
        require(host.inspect(args) == (profile, stop), 'Changed final state')
        check('player-data-schedule-guard.sh', 'quiescent')
        fence()
        return journal.finish(key, phase, fence)


def verify_loaded_unit(host):
    # A reset ExecStart in an extra drop-in could silently reinstate a different capacity.
    output = subprocess.check_output(['/usr/bin/systemctl', 'show',
                                      '--property=FragmentPath,DropInPaths,NeedDaemonReload',
                                      '--', base.GAME], text=True, timeout=10)
    lines = output.splitlines()
    drops = sorted(host.drop.parent.glob('*.conf'))
    require(len(lines) == 3 and set(lines) == {f'FragmentPath={host.unit}', 'NeedDaemonReload=no',
                                               'DropInPaths=' + ' '.join(map(str, drops))},
            'Loaded service differs from the reviewed unit')


def main():
    if sys.argv[1:] == ['--inventory']:
        sys.stdout.buffer.write(inventory(Path.read_bytes))
        return
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('action', choices=('install', 'rollback'))
    parser.add_argument('--operation', required=True)
    parser.add_argument('--previous', type=Path, required=True, help='Exact 0.1.0 ZIP')
    parser.add_argument('--package', type=Path, required=True, help='Exact 0.1.1 ZIP')
    parser.add_argument('--until', type=int, help='UTC Unix seconds, up to one hour ahead')
    for name in ('installer', 'unit', 'baseline'):
        parser.add_argument('--' + name + '-sha256', required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--stopped', action='store_true', help='Plan while the service is already stopped')
    mode.add_argument('--apply', metavar='PLAN_SHA256')
    mode.add_argument('--reconcile', action='store_true')
    mode.add_argument('--restore', metavar='RESTORE_SHA256', help='Undo an incomplete operation')
    args = parser.parse_args()
    require(os.geteuid() == os.getegid() == 0 and not any(k.startswith('GOLDSRCOPS_') for k in os.environ)
            and sys.flags.isolated and sys.dont_write_bytecode, 'Requires a clean root environment and python3 -IB')

    host = Overlay(Path('/'))

    def guard(name, phase):
        if phase != 'identity':
            verify_loaded_unit(host)
        subprocess.run(['/usr/bin/bash', str(HERE / name), phase], timeout=30, check=True,
                       stdout=subprocess.DEVNULL)

    result = stage(host, args, guard)
    print(json.dumps(result))
    if result['phase'] == 'unresolved':
        raise SystemExit(2)


if __name__ == '__main__':
    os.umask(0o077)
    main()
