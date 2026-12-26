"""Linux-only service fixtures. No operator credentials, activation or service manager."""
import importlib.util
import json
from pathlib import Path
import shutil
import stat
import subprocess
import sys
from types import SimpleNamespace


def load(ops):
    spec = importlib.util.spec_from_file_location('observer', ops / 'gameplay-visits-install.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def setup(app, h):
    """Use real game files in the engine rehearsal and substitute data in fault injection tests."""
    h.state.mkdir(parents=True, mode=0o700)
    for folder in (h.config, h.drop.parent):
        folder.mkdir(parents=True, mode=0o750)
    for lock in (h.state / 'schedule.lock', h.config / 'player-data-backup.lock',
                 h.config / 'game-event-pilot-install.lock', h.config / 'managed-profile.lock'):
        lock.touch(mode=0o600)
    start = ('ExecStart=/var/lib/goldsrc/server/hlds_run -game cstrike -console -strictportbind '
             '-ip 0.0.0.0 -port 27025 +servercfgfile goldsrcops-public.cfg +maxplayers 4 +map de_dust2\n')
    h.unit.write_text('[Unit]\nDefaultDependencies=no\n[Service]\n' + start)
    persistent = h.drop.parent / '30-game-event-persistent.conf'
    persistent.write_bytes(b'[Service]\nExecCondition=\n'
                           b'ExecCondition=/usr/local/libexec/goldsrcops-game-event-persistent --guard-game\n')

    def check(path):
        return f'[Service]\nExecCondition=/usr/bin/sha256sum --strict --check --status {path}\n'

    def inventory(paths):
        return ''.join(f'{app.digest(path.read_bytes())}  {path}\n' for path in paths).encode()

    t = h.team
    t.drop.write_text(check(t.checks) + 'ExecStart=\n' + start.replace('+maxplayers 4 ', '+maxplayers 32 '))
    cycle, cfg = h.game / 'goldsrcops-mapcycle.txt', h.game / 'goldsrcops-fast-reentry-v1.cfg'
    t.checks.write_bytes(inventory((t.plugin, t.loader, cycle, cfg,
                                    *(h.game / 'maps' / (level + '.bsp') for level in app.team.MAPS))))
    plugins, configs = h.plugin.parent, h.loader.parent
    weapons = plugins / 'goldsrcops_weapon_selection.amxx'
    rounds = h.config / 'adaptive-rounds.sha256'
    adaptive = h.drop.parent / '60-adaptive-rounds.conf'
    adaptive.write_text(check(rounds))
    members = [plugins / 'goldsrcops_adaptive_rounds.amxx', configs / 'plugins-goldsrcops-rounds.ini',
               t.plugin, t.loader, t.checks, t.drop, weapons, h.amx / 'modules/nvault_amxx_i386.so']
    rounds.write_bytes(inventory(members))
    weapon_loader = configs / 'plugins-goldsrcops-weapons.ini'
    settings = configs / 'plugins/goldsrcops-weapon-selection.cfg'
    baseline = [configs / 'plugins.ini', persistent, cfg, cycle, h.unit, settings, weapon_loader,
                configs / 'plugins-goldsrcops-maps.ini', plugins / 'goldsrcops_map_menu.amxx',
                *members, settings, weapon_loader, rounds, adaptive]
    # The other private baseline entries are opaque to this installer.
    for index in range(13):
        path = h.config / f'protected-{index}'
        path.write_text(f'untouched {index}\n')
        baseline.append(path)
    app.require(len(baseline) == 34 and len(set(baseline)) == 32, 'Wrong synthetic inventory')
    h.baseline.write_bytes(inventory(baseline))
    h.baseline.chmod(0o600)


def options(app, h, archive):
    return SimpleNamespace(action='install', operation='rehearsal', package=archive, apply=None, reconcile=False,
                           package_sha256=app.digest(archive.read_bytes()), installer_sha256=app.script_hash(),
                           unit_sha256=app.digest(h.unit.read_bytes()), baseline_sha256=app.digest(h.baseline.read_bytes()))


def verify_files(h):
    paths = [h.baseline, h.team.checks, h.config / 'adaptive-rounds.sha256']
    if h.checks.exists():
        paths.append(h.checks)
    for path in paths:
        subprocess.run(['sha256sum', '--strict', '--check', '--status', str(path)], timeout=15, check=True)


def transition(step):
    root, ops = Path('/tmp/rehearsal'), Path('/tmp/rehearsal/ops')
    if step == 'install':
        ops.mkdir()
        for source in Path('/inputs/ops').iterdir():
            path = ops / source.name
            shutil.copyfile(source, path)
            path.chmod(0o600)
    app = load(ops)
    h = app.Visits(root)
    review, archive = root / 'review.json', root / app.package.NAME
    if step == 'install':
        setup(app, h)
        shutil.copyfile(Path('/inputs') / archive.name, archive)
        archive.chmod(0o600)
    args = options(app, h, archive)
    app.require(args.installer_sha256 == app.digest(Path('/inputs/installer.sha256').read_bytes()), 'Installer drift')

    def guard(name, phase):
        app.require((name, phase) in {('addon-upgrade-guard.sh', 'identity'),
                                      ('player-data-schedule-guard.sh', 'preflight'),
                                      ('player-data-schedule-guard.sh', 'quiescent')}, 'Unknown guard')
        verify_files(h)

    # A fixture must not depend on the CI runner's weekday.
    import datetime as dt
    app.policy.now = lambda: dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)
    if step == 'install':
        plan = app.stage(h, args, guard)
        review.write_text(json.dumps(plan))
        args.apply = plan['planSha256']
    else:
        plan = json.loads(review.read_bytes())
        args.baseline_sha256 = plan['previous']
        args.reconcile = True
        app.require(app.stage(h, args, guard)['phase'] == 'staged', 'Missing forward receipt')
        args.action, args.operation = 'rollback', plan['rollbackOperation']
        args.reconcile = False
        args.apply = plan['rollbackSha256']
    result = app.stage(h, args, guard)
    args.apply, args.reconcile = None, True
    status = app.stage(h, args, guard)
    app.require(result['phase'] == status['phase'] == 'staged' and not status['pending'], 'Unresolved transition')
    app.require(status['installedBaseline'] == (step == 'install'), 'Wrong final state')
    app.require(stat.S_IMODE(h.baseline.stat().st_mode) == 0o600, 'Unexpected metadata')
    verify_files(h)
    print(f'VISITS_{step.upper()} verified')


if __name__ == '__main__':
    if sys.argv[1:] not in (['install'], ['rollback']) or not Path('/inputs/install_fixture.py').samefile(__file__):
        raise SystemExit('Run only via the isolated engine rehearsal')
    transition(sys.argv[1])
