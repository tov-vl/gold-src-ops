#!/usr/bin/env python3
"""Install or withdraw the disabled solo practice profile with paired storage safeguards."""
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import practice_payload as payload
import adaptive_rounds_package as rounds
import team_spawn_package as team

spec = importlib.util.spec_from_file_location('paired', HERE / 'paired-addon-upgrade.py')
u = importlib.util.module_from_spec(spec)
spec.loader.exec_module(u)
p, require = u.pair, u.require
EVENTS = p.AMXX + 'plugins/goldsrcops_game_events.amxx'
SPAWNS = p.AMXX + 'plugins/goldsrcops_team_spawns.amxx'
LOADER = 'cstrike/addons/metamod/plugins.ini'
LANG = p.AMXX + 'data/lang/goldsrcops-practice.txt'
BOT = 'cstrike/addons/yapb'
LIBRARY = BOT + '/bin/yapb.so'
ROUNDS = p.AMXX + 'plugins/' + rounds.PLUGIN
ROUND_LOADER = p.AMXX + 'configs/' + rounds.LOADER
TEAM_LOADER = p.AMXX + 'configs/' + team.LOADER
OVERRIDES = Path('/etc/systemd/system/goldsrcops-gameserver.service.d')


def read_plan(path, expected):
    plan = p.decode(p.reference(dict(path=str(path), sha256=expected), 16384))
    require(len(json.dumps(plan).encode()) <= 16384, 'Plan exceeds journal limit')
    return plan


def inventory(files):
    return ''.join(f'{p.digest(files[name])}  {name}\n' for name in sorted(files)).encode()


def replace_pin(marker, key, old, new):
    line = f'{key}_sha256={p.digest(old)}\n'.encode()
    require(marker.splitlines(keepends=True).count(line) == 1, 'Wrong predecessor binding')
    return marker.replace(line, f'{key}_sha256={p.digest(new)}\n'.encode())


def rounds_changes(plan, server, config, tracked, player):
    """Derive both startup inventories from the frozen predecessor, never from live edits."""
    stock = p.reference(plan['stockInputs']['rounds'])
    require(p.digest(stock) == rounds.BINARY, 'Expected Adaptive Rounds 0.1.0')
    descriptor = plan['rounds']
    gated, loader = rounds.verify(p.reference(descriptor), descriptor['sha256'], practice=True)
    require('goldsrcops_practice_gate_v1' in p.native_names(gated, expected_version='0.1.0'))
    checks = config / 'adaptive-rounds.sha256'
    drop = OVERRIDES / '60-adaptive-rounds.conf'
    condition = f'[Service]\nExecCondition=/usr/bin/sha256sum --strict --check --status {checks}\n'.encode()
    require(tracked.get(str(drop)) == p.digest(condition)
            and tracked.get(str(server / ROUND_LOADER)) == p.digest(loader)
            and tracked.get(str(server / TEAM_LOADER)) == p.digest((team.PLUGIN + '\n').encode())
            and tracked.get(str(server / SPAWNS)) == team.PLUGIN_SHA256
            and tracked.get(str(server / p.PLUGIN)) == rounds.PRACTICE_BASE_WEAPONS
            and tracked.get(str(server / p.MODULE)) == rounds.NVAULT, 'Unexpected rounds predecessor')
    paths = (server / ROUNDS, server / ROUND_LOADER, server / SPAWNS, server / TEAM_LOADER,
             config / 'team-spawns.sha256', OVERRIDES / '50-team-spawns.conf',
             server / p.PLUGIN, server / p.MODULE)
    require(all(str(path) in tracked for path in paths), 'Incomplete rounds baseline')

    def render(pins):
        return ''.join(f'{pins[str(path)]}  {path}\n' for path in paths).encode()

    updated = dict(tracked)
    updated[str(server / ROUNDS)] = p.digest(gated)
    updated[str(server / p.PLUGIN)] = p.digest(player)
    return [(server / ROUNDS, stock, gated), (checks, render(tracked), render(updated))]


def transition(plan, server, config, guard, backup_guard):
    require(set(plan) == {'schema', 'operationId', 'action', 'previous', 'candidate',
                          'stockInputs', 'hooks', 'rounds'} and type(plan['schema']) is int and plan['schema'] == 5)
    require(re.fullmatch('[a-z0-9][a-z0-9-]{0,63}', plan['operationId']))
    require(plan['action'] in ('install', 'remove'))
    remove = plan['action'] == 'remove'
    stable, practice = ((plan['candidate'], plan['previous']) if remove else
                        (plan['previous'], plan['candidate']))
    require(stable['sha256'] == payload.STABLE)
    _, stock = p.package(stable, True, version='0.43.0')
    require(set(practice) == {'sha256', 'archive'})
    archive = p.reference(practice['archive'], payload.LIMIT)
    require(p.digest(archive) == rounds.PRACTICE_ZIP, 'Unreviewed practice archive')
    build, files = payload.verify(archive)
    require(practice['sha256'] == p.digest(payload.host_manifest(payload.encode(build))),
            'Wrong practice manifest')
    require(set(plan['hooks']) == set(u.HOOKS))
    for hook in plan['hooks'].values():
        p.reference(hook)
    refs = plan['stockInputs']
    require(set(refs) == {'producer', 'loader', 'guard', 'marker', 'baseline', 'rounds'})
    producer = p.reference(refs['producer'], payload.LIMIT)
    loader, original, marker, baseline = [p.reference(refs[key]) for key in ('loader', 'guard', 'marker', 'baseline')]
    require(p.digest(original) == p.GUARD_042 and marker.endswith(b'\n')
            and marker.startswith(b'schema_version=2\n') and b'practice_inventory' not in marker)
    require(p.digest(loader) == build['metamodBaseSha256']
            and files[LOADER] == loader + b'linux addons/yapb/bin/yapb.so\n')
    require(producer != files[EVENTS] and stock[p.PLUGIN] != files[p.PLUGIN])
    require(not any(n.startswith('nvault_') for n in p.native_names(producer)))
    require('goldsrcops_practice_gate_v1' in p.native_names(files[EVENTS]))
    require({'nvault_process_version', 'nvault_process_commit', 'is_user_authorized'}
            <= p.native_names(files[p.PLUGIN], expected_version='0.43.0'))
    requirements = build['requires']
    for name in (p.MODULE, p.CONFIG, p.DICTIONARY):
        require(p.digest(stock[name]) == requirements[Path(name).name])
    rows = p.baseline_rows(baseline)
    tracked = {name: h for h, name in rows}
    require(tracked.get(str(server / SPAWNS)) == requirements[Path(SPAWNS).name],
            'Expected the reviewed 32-slot profile')
    old = p.receipt(stable['sha256'], {k: p.digest(v) for k, v in stock.items()}, True)
    new = p.receipt(practice['sha256'], {k: p.digest(v) for k, v in {**stock, **files}.items()}, True)

    reviewed = p.read(HERE / 'game-event-persistent.sh', 131072)
    updated = replace_pin(marker, 'guard', original, reviewed)
    updated = replace_pin(updated, 'storage_plugin', stock[p.PLUGIN], files[p.PLUGIN])
    require(b'storage_module_sha256=' + p.digest(stock[p.MODULE]).encode() + b'\n' in marker)
    extra = {k: v for k, v in files.items() if k != p.PLUGIN}
    updated += f'practice_inventory_sha256={p.digest(inventory(extra))}\n'.encode()
    guard_change = (guard, original, reviewed)
    marker_change = (config / 'game-event-persistent-active', marker, updated)
    changes = [(server / p.PLUGIN, stock[p.PLUGIN], files[p.PLUGIN]),
               (server / EVENTS, producer, files[EVENTS]), (server / LOADER, loader, files[LOADER]),
               (config / 'weapon-selection-installed', old, new), (backup_guard, original, reviewed)]
    # The original pilot owns the loader and producer. Preserve all old baseline
    # rows, including repeated profile checks, and extend coverage where absent.
    controls = [guard_change, marker_change]
    controls.extend(change for change in (changes[1], changes[2], changes[4]) if str(change[0]) in tracked)
    adaptive = rounds_changes(plan, server, config, tracked, files[p.PLUGIN])
    controls.extend(adaptive)
    changes.extend(adaptive)
    after = p.transition(baseline, server, config, stock, {**stock, p.PLUGIN: files[p.PLUGIN]},
                         old, new, controls)
    assets = {k: v for k, v in extra.items() if k not in (LOADER, EVENTS)}
    require(not any(str(server / k) in tracked for k in assets))
    added = {str(server / k): v for k, v in extra.items() if str(server / k) not in tracked}
    if str(backup_guard) not in tracked:
        added[str(backup_guard)] = reviewed
    after += inventory(added)
    p.baseline_rows(after)
    changes.extend([guard_change, (config / 'player-data-backup-baseline.sha256', baseline, after), marker_change])
    if remove:
        changes = [(path, b, a) for path, a, b in changes]
    return changes, baseline, assets


def sync_directory(path):
    fd = os.open(path, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def trusted_parent(path):
    require(not any(q.is_symlink() for q in (path, *path.parents)))
    info = path.stat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022)


def verify_mappings(maps, library, installed):
    matches = []
    for line in maps.splitlines():
        fields = line.split(None, 5)
        if len(fields) == 6 and Path(fields[5].removesuffix(' (deleted)')).name == 'yapb.so':
            matches.append(fields)
    if not installed:
        require(not matches, 'Unexpected YaPB mapping')
        return
    info = library.stat()
    device = f'{os.major(info.st_dev):02x}:{os.minor(info.st_dev):02x}'
    require(matches and any('x' in row[1] for row in matches)
            and all(row[5] == str(library) and row[3] == device and int(row[4]) == info.st_ino
                    for row in matches), 'Wrong YaPB mapping')


class PracticeHost(u.Host):
    """Plan a disabled solo practice install or removal. Only --apply can claim it."""
    runtime_fields = u.Host.runtime_fields | {'map', 'practiceState', 'botQuota', 'botCount', 'maxPlayers',
                                             'roundsProfile', 'roundsHooks', 'roundsGate'}

    def frozen(self):
        return transition(self.plan, self.server, self.config_root, self.persistent_guard,
                          self.installed_backup_guard)

    def initialize(self):
        self.refresh, self.stock_hash, self.metadata = True, p.STOCK_MODULE, {}
        self.changes, self.stock_baseline, self.assets = self.frozen()
        self.before, self.after = self.changes[-2][1:]
        self.stage = self.journal.directory / 'practice-assets'
        self.prepared = False
        self.group = self.vault.stat().st_gid
        self.removing = self.plan['action'] == 'remove'
        for root in (BOT, LANG):
            parent = (self.server / root).parent
            trusted_parent(parent)
            require(parent.stat().st_dev == self.journal.root.stat().st_dev, 'Cannot move across filesystems')
        for path, _, _ in self.changes:
            trusted_parent(path.parent)

    def revalidate(self):
        require(self.frozen() == (self.changes, self.stock_baseline, self.assets))
        self.validate_static('previous')

    def versions(self):
        return '0.43.0', '0.43.0'

    def practice_for(self, which):
        return which == ('previous' if self.removing else 'candidate')

    def mapped(self):
        verify_mappings(super().mapped(), self.server / LIBRARY, self.in_practice)

    def accept_pair(self, which, phase):
        self.in_practice = self.practice_for(which)
        super().accept_pair(which, phase)
        self.validate_static(which)

    def hook(self, kind, phase, directory, manifest_hash):
        result = super().hook(kind, phase, directory, manifest_hash)
        if kind == 'runtime':
            level = result['map']
            require(level in ('de_dust2', 'de_inferno', 'de_nuke', 'de_train', 'cs_office'))
            expected = 'disabled' if level in ('de_train', 'de_dust2') else 'unavailable'
            require(result['roundsProfile'] == ('practice' if self.in_practice else 'stock')
                    and type(result['roundsHooks']) is int and result['roundsHooks'] == 5
                    and result['roundsGate'] == ('open' if self.in_practice else 'absent'),
                    'Adaptive rounds runtime mismatch')
            require(result['practiceState'] == (expected if self.in_practice else 'absent')
                    and all(type(result[k]) is int and result[k] == v
                            for k, v in [('botQuota', 0), ('botCount', 0), ('maxPlayers', 32)]),
                    'Expected an unarmed, bot-free 32-slot server')
        return result

    def check_asset(self, path, relative):
        require(p.read(path, payload.LIMIT) == self.assets[relative], 'Unknown practice bytes')
        info = path.stat()
        require(info.st_gid == self.group and stat.S_IMODE(info.st_mode) == 0o640)

    def check_tree(self, root):
        pending, seen = [root], set()
        expected = {key for key in self.assets if key.startswith(BOT + '/')}
        directories = {Path(key).parent for key in expected}
        directories.update(Path(BOT) / name for name in ('.', 'data'))
        while pending:
            directory = pending.pop()
            info = directory.lstat()
            require(stat.S_ISDIR(info.st_mode) and info.st_uid == 0 and info.st_gid == self.group
                    and stat.S_IMODE(info.st_mode) == 0o750)
            for path in directory.iterdir():
                name = Path(BOT) / path.relative_to(root)
                if name in directories:
                    pending.append(path)
                else:
                    require(name.as_posix() in expected, 'Unexpected YaPB entry')
                    self.check_asset(path, name.as_posix())
                    seen.add(name.as_posix())
        require(seen == expected, 'Incomplete practice tree')

    def validate_static(self, which=None):
        self.validate_changes(self.stock_baseline, which)
        for key in (BOT, LANG):
            live, saved = self.server / key, self.stage / Path(key).name
            trusted_parent(live.parent)
            present, staged = os.path.lexists(live), os.path.lexists(saved)
            if self.prepared:
                trusted_parent(self.stage)
                require(present != staged, 'Ambiguous practice asset')
            else:
                require(not staged and present == self.removing, 'Unexpected initial practice assets')
            if which:
                require(present == self.practice_for(which), 'Incomplete practice transition')
            if present or staged:
                path = live if present else saved
                if key == BOT:
                    self.check_tree(path)
                else:
                    self.check_asset(path, key)

    def prepare_assets(self):
        self.journal.step('stage-practice-assets')
        try:
            self.stage.mkdir(mode=0o700)
            if not self.removing:
                for key, raw in sorted(self.assets.items()):
                    relative = Path(key).relative_to('cstrike/addons') if key != LANG else Path(LANG).name
                    path = self.stage / relative
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with path.open('xb') as stream:
                        stream.write(raw)
                        stream.flush()
                        os.fchown(stream.fileno(), 0, self.group)
                        os.fchmod(stream.fileno(), 0o640)
                        os.fsync(stream.fileno())
                for directory, _, _ in os.walk(self.stage / 'yapb', topdown=False):
                    os.chown(directory, 0, self.group)
                    os.chmod(directory, 0o750)
                    sync_directory(directory)
            sync_directory(self.stage)
            sync_directory(self.stage.parent)
            self.prepared = True
        except BaseException as error:
            raise u.Uncertain('Interrupted practice staging') from error

    def install(self, which, closed):
        self.validate_static()
        if not self.prepared and which == 'candidate':
            self.prepare_assets()
        if self.prepared:
            for key in (BOT, LANG):
                self.validate_static()
                live, saved = self.server / key, self.stage / Path(key).name
                src, dst = (saved, live) if self.practice_for(which) else (live, saved)
                if os.path.lexists(dst):
                    continue
                if self.snapshot()[0] != closed:
                    raise u.Uncertain('Vault changed before practice move')
                self.journal.step(which + '-move-' + live.name)
                try:
                    require(not os.path.lexists(dst))
                    src.rename(dst)
                    sync_directory(src.parent)
                    sync_directory(dst.parent)
                except BaseException as error:
                    raise u.Uncertain('Interrupted practice move') from error
        super().install(which, closed)


if __name__ == '__main__':
    u.cli(PracticeHost, read_plan, 'SOLO_PRACTICE')
