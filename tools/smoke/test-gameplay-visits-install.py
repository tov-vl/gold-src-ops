"""Run with python3 -IB on Linux. All writes are confined to disposable test roots."""
import argparse
import io
import json
from pathlib import Path
import runpy
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

ROOT = Path(__file__).resolve().parents[2]
OPS = ROOT / 'ops/gameserver'
LAB = ROOT / 'tools/research/gameplay-visits'
fixture = runpy.run_path(str(LAB / 'tests/install_fixture.py'))
app = fixture['load'](OPS)
release = runpy.run_path(str(LAB / 'release.py'))
package, digest = app.package, app.digest


class ArchiveTests(unittest.TestCase):
    def test_observer_fixture_matches_frozen_archive(self):
        baseline = runpy.run_path(str(LAB / 'tests/run.py'))['BASELINE']
        with zipfile.ZipFile(ARTIFACT / package.NAME) as z:
            manifest = json.loads(z.read('manifest.json'))
        self.assertEqual((baseline.version, baseline.spawns_version),
                         (manifest['playerStorage'], manifest['teamSpawns']))
        self.assertEqual(baseline.player_path, 'player-storage-v0.43.0/player-storage-v0.43.0-rc.2.zip')
        self.assertEqual(baseline.spawns_path, 'team-spawns-v0.1.0/team-spawns-v0.1.0-rc.1.zip')

    def test_artifact_and_companions(self):
        raw = release['verify'](ARTIFACT)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            for name, payload in release['artifacts'](raw).items():
                (path / name).write_bytes(payload)
            for file in path.iterdir():
                with self.subTest(file=file.name):
                    data = file.read_bytes()
                    file.write_bytes(data + b'\n')
                    with self.assertRaises(ValueError):
                        release['verify'](path)
                    file.write_bytes(data)
            (path / 'unexpected').touch()
            with self.assertRaises(ValueError):
                release['verify'](path)
            (path / 'unexpected').unlink()
            (path / package.NAME).unlink()
            (path / package.NAME).symlink_to(ARTIFACT / package.NAME)
            with self.assertRaises(ValueError):
                release['verify'](path)

    def test_archive_structure_even_with_fresh_checksum(self):
        with zipfile.ZipFile(ARTIFACT / package.NAME) as z:
            files = {name: z.read(name) for name in z.namelist()}
        for name, edit in (('manifest.json', b'{"enabled":true}'), (package.LOADER, b'other.amxx\n'),
                           ('../other', b'X'), (package.PLUGIN, b'Y')):
            stream = io.BytesIO()
            with zipfile.ZipFile(stream, 'w') as archive:
                for key, raw in (files | {name: edit}).items():
                    entry = zipfile.ZipInfo(key)
                    entry.create_system, entry.external_attr = 3, 0o100640 << 16
                    archive.writestr(entry, raw)
            altered = stream.getvalue()
            with self.subTest(member=name), mock.patch.object(package, 'ARCHIVE', digest(altered)):
                with self.assertRaises(ValueError):
                    package.verify(altered, digest(altered))


class InstallTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='visit-files-')
        self.addCleanup(tmp.cleanup)
        self.root = root = Path(tmp.name)
        ops = root / 'ops'
        ops.mkdir(mode=0o700)
        for name in package.INSTALLER:
            shutil.copyfile(OPS / name, ops / name)
        self.enterContext(mock.patch.object(app, 'HERE', ops))
        self.enterContext(mock.patch.object(app.policy, 'weekly_slot', return_value=None))
        self.host = h = app.Visits(root)
        for folder in (h.plugin.parent, h.loader.parent / 'plugins', h.game / 'maps',
                       h.amx / 'modules', h.amx / 'data/vault'):
            folder.mkdir(parents=True, mode=0o750)
        self.vaults = [h.amx / 'data/vault' / (stem + '.vault') for stem in ('stats', 'prefs')]
        for v in self.vaults:
            v.write_bytes(b'old ' + v.name.encode())
        self.sockets = h.amx / 'modules/sockets_amxx_i386.so'
        self.sockets.write_bytes(b'sockets')
        self.sockets.chmod(0o640)
        (h.amx / 'modules/nvault_amxx_i386.so').write_bytes(b'nvault')
        self.enterContext(mock.patch.object(app.rounds, 'NVAULT', digest(b'nvault')))
        self.enterContext(mock.patch.object(app.rounds, 'BINARY', digest(b'adaptive_rounds')))
        self.enterContext(mock.patch.object(app.team, 'PLUGIN_SHA256', digest(b'team_spawns')))
        # Replace host dependencies on the wrapper only. Keep the real archive verifier intact.
        dependencies = mock.Mock(wraps=package, PLUGIN=package.PLUGIN, LOADER=package.LOADER,
                                 SOCKETS=digest(b'sockets'), BASE_WEAPONS=digest(b'weapon_selection'))
        self.enterContext(mock.patch.object(app, 'package', dependencies))
        for label, stem in (('', 'game_events'), ('-goldsrcops-weapons', 'weapon_selection'),
                            ('-goldsrcops-maps', 'map_menu'), ('-goldsrcops-team-spawns', 'team_spawns'),
                            ('-goldsrcops-rounds', 'adaptive_rounds')):
            filename = f'goldsrcops_{stem}.amxx'
            (h.loader.parent / f'plugins{label}.ini').write_text(filename + '\n')
            (h.plugin.parent / filename).write_bytes(stem.encode())
        (h.loader.parent / 'plugins/goldsrcops-weapon-selection.cfg').write_text('fixture\n')
        self.enterContext(mock.patch.dict(app.team.MAPS, {m: digest(m.encode()) for m in app.team.MAPS}))
        for name in app.team.MAPS:
            (h.game / 'maps' / (name + '.bsp')).write_bytes(name.encode())
        (h.game / 'goldsrcops-mapcycle.txt').write_text(''.join(m + '\n' for m in app.team.MAPS))
        shutil.copyfile(OPS / 'fast-reentry-loadout-v1.cfg', h.game / 'goldsrcops-fast-reentry-v1.cfg')
        fixture['setup'](app, h)
        self.before = h.baseline.read_bytes()
        archive = root / package.NAME
        shutil.copyfile(ARTIFACT / package.NAME, archive)
        self.args = fixture['options'](app, h, archive)
        self.guard = mock.Mock()
        self.pending = h.state / app.PENDING
        self.journal = h.state / (app.PREFIX + self.args.operation)

    def stage(self):
        return app.stage(self.host, self.args, self.guard)

    def snapshot(self):
        return {p.relative_to(self.root): (p.lstat().st_mode, p.lstat().st_ino,
                                          p.read_bytes() if p.is_file() and not p.is_symlink() else None)
                for p in self.root.rglob('*')}

    def reject(self, error=ValueError):
        prior = self.snapshot()
        with self.assertRaises(error):
            self.stage()
        self.assertEqual(self.snapshot(), prior)

    def install(self):
        prior = self.snapshot()
        self.plan = self.stage()
        self.assertEqual(self.snapshot(), prior)
        self.args.apply = self.plan['planSha256']
        result = self.stage()
        self.assertEqual(result['phase'], 'staged')
        self.assertFalse(self.pending.exists())
        self.assertEqual(result['installed'], digest(self.host.baseline.read_bytes()))

    def reverse(self):
        self.args.action, self.args.operation = 'rollback', self.plan['rollbackOperation']
        self.args.apply = self.plan['rollbackSha256']

    def reconcile(self):
        prior = self.snapshot()
        with mock.patch.multiple(self.args, apply=None, reconcile=True):
            result = self.stage()
        self.assertEqual(self.snapshot(), prior)
        return result

    def test_rollback_preserves_new_progress(self):
        h = self.host
        self.install()
        self.assertEqual([x.args[1] for x in self.guard.call_args_list],
                         ['identity', 'preflight', 'identity', 'quiescent', 'quiescent', 'quiescent'])
        self.assertEqual(self.reconcile()['phase'], 'staged')
        self.assertTrue(h.baseline.read_bytes().startswith(self.before))
        rows = app.baseline_rows(h.baseline.read_bytes())
        self.assertEqual((len(rows), len(set(rows))), (38, 36))
        self.assertEqual([name for _, name in rows[-4:]], list(map(str, (h.plugin, h.checks, h.drop, h.loader))))
        self.assertEqual([Path(name).name for _, name in app.baseline_rows(h.checks.read_bytes())],
                         [package.PLUGIN, package.LOADER, self.sockets.name, 'goldsrcops_game_events.amxx',
                          'plugins.ini', 'adaptive-rounds.sha256', '60-adaptive-rounds.conf'])
        self.assertEqual(h.drop.read_text(), '[Service]\nExecCondition=/usr/bin/sha256sum --strict --check --status '
                         + str(h.checks) + '\n')
        fixture['verify_files'](h)
        for v in self.vaults:
            self.assertEqual(v.read_bytes(), b'old ' + v.name.encode())
            v.write_bytes(b'new ' + v.name.encode())
        self.reverse()
        with mock.patch.object(self.args, 'apply', None):
            self.assertEqual(self.stage()['planSha256'], self.plan['rollbackSha256'])
        self.assertEqual(self.stage()['phase'], 'staged')
        self.assertEqual(self.reconcile()['phase'], 'staged')
        self.assertEqual(h.baseline.read_bytes(), self.before)
        self.assertTrue(all(not p.exists() for p in (h.drop, h.plugin, h.checks, h.loader)))
        fixture['verify_files'](h)
        for v in self.vaults:
            self.assertEqual(v.read_bytes(), b'new ' + v.name.encode())
        self.reject()
        self.args.action, self.args.operation = 'install', 'rehearsal'
        self.args.apply = self.plan['planSha256']
        self.reject()

    def test_service_guards_and_unit(self):
        h = self.host
        for path in ('var/lib/goldsrc/server/hlds_run', 'usr/bin/sha256sum',
                     'usr/local/libexec/goldsrcops-game-event-persistent'):
            stub = self.root / path
            stub.parent.mkdir(exist_ok=True, parents=True)
            stub.write_bytes(b'#!/bin/sh\nexit 1\n')
            stub.chmod(0o755)
        for expected in (3, 4, 3):
            with self.subTest(conditions=expected):
                if expected == 4:
                    self.install()
                elif h.drop.exists():
                    self.reverse()
                    self.stage()
                result = subprocess.run(['systemd-analyze', 'verify', '--generators=no', '--man=no',
                                         '--root', str(self.root), h.unit.name], capture_output=True, timeout=20)
                self.assertEqual((result.returncode, result.stderr, result.stdout), (0, b'', b''))
                data = h.unit.read_text() + ''.join(p.read_text() for p in sorted(h.drop.parent.glob('*.conf')))
                starts, checks = [], []
                for line in data.splitlines():
                    for field, bag in (('ExecStart=', starts), ('ExecCondition=', checks)):
                        if line == field:
                            bag.clear()
                        elif line.startswith(field):
                            bag.append(line)
                self.assertEqual((len(starts), len(checks), len(set(checks))), (1, expected, expected))
                self.assertIn('+maxplayers 32 ', starts[0])

    def test_legacy_guard_preserved_and_bound(self):
        legacy = self.host.drop.parent / '20-guarded-autostart.conf'
        data = b'[Service]\nExecCondition=/usr/local/libexec/goldsrcops-gameserver-boot-guard --verify\n'
        plan = self.stage()
        legacy.write_bytes(data)
        self.args.apply = plan['planSha256']
        self.reject()
        self.args.apply = None
        legacy.write_bytes(data + b'ExecStart=\n')
        self.reject()
        legacy.write_bytes(data)
        self.install()
        self.assertTrue(self.plan['legacyGuard'])
        self.reverse()
        self.stage()
        self.assertEqual(legacy.read_bytes(), data)

    def test_wrong_inputs_and_replaced_plan(self):
        for attr in ('package_sha256', 'installer_sha256', 'baseline_sha256', 'unit_sha256', 'apply'):
            with self.subTest(name=attr), mock.patch.object(self.args, attr, '0' * 64):
                self.reject()
        self.args.apply = self.stage()['planSha256']
        for op in ('new', '../other', 'rehearsal-undo', 'x' * 44, ''):
            with self.subTest(operation=op), mock.patch.object(self.args, 'operation', op):
                self.reject()
        self.args.package.write_bytes(b'changed')
        self.reject()

    def test_predecessor_and_dependencies(self):
        h = self.host
        self.args.apply = self.stage()['planSha256']
        for path in (h.unit, h.team.checks, h.team.drop, h.team.plugin, h.team.loader, self.sockets,
                     h.game / 'goldsrcops-mapcycle.txt', h.game / 'goldsrcops-fast-reentry-v1.cfg',
                     h.game / 'maps/de_nuke.bsp', h.config / 'adaptive-rounds.sha256',
                     h.drop.parent / '60-adaptive-rounds.conf', h.drop.parent / '30-game-event-persistent.conf',
                     h.plugin.parent / 'goldsrcops_adaptive_rounds.amxx', h.plugin.parent / 'goldsrcops_game_events.amxx',
                     h.plugin.parent / 'goldsrcops_weapon_selection.amxx', h.amx / 'modules/nvault_amxx_i386.so',
                     h.loader.parent / 'plugins.ini', h.baseline, app.HERE / 'team-spawn-install.py'):
            data = path.read_bytes()
            with self.subTest(path=path.name):
                path.write_bytes(data + b'X')
                self.reject()
                path.write_bytes(data)
        self.sockets.chmod(0o600)
        self.reject()

    def test_conflicting_registrations_and_pending(self):
        h = self.host
        for path in (h.plugin, h.loader, h.drop, h.checks, h.game / 'addons/yapb',
                     h.loader.parent / 'plugins-other.ini', h.loader.parent / 'maps/de_train/plugins-other.ini',
                     h.drop.parent / '80-other.conf', self.pending, h.state / 'pending.json',
                     h.state / 'agent-upgrade-pending.json', h.state / 'team-spawns-pending.json',
                     self.journal, self.journal.with_name(self.journal.name + '-undo')):
            with self.subTest(name=path.name):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'goldsrcops_visits.amxx\n')
                self.reject()
                path.unlink()

    def test_bad_metadata_and_links(self):
        h = self.host
        for path in (h.baseline, h.plugin.parent, h.loader.parent, h.drop.parent, self.args.package):
            mode = stat.S_IMODE(path.stat().st_mode)
            with self.subTest(name=path.name):
                path.chmod(mode | 0o020)
                self.reject()
                path.chmod(mode)
        h.loader.symlink_to(h.config / 'missing')
        self.reject()
        h.loader.unlink()
        (self.root / 'second').hardlink_to(self.args.package)
        self.reject()

    def test_bad_baseline_even_when_rehashed(self):
        h = self.host
        lines = self.before.splitlines(keepends=True)
        for bad in (lines[:-1], lines + lines[:1], lines[:2] + [lines[0]] + lines[3:],
                    lines[:-1] + [b'f' * 64 + lines[5][64:]], lines[:-1] + [app.checksum(h.plugin, b'occupied')]):
            h.baseline.write_bytes(b''.join(bad))
            self.args.baseline_sha256 = digest(h.baseline.read_bytes())
            self.reject()

    def test_contention_and_weekly_slot(self):
        h = self.host
        self.args.apply = self.stage()['planSha256']
        with mock.patch.object(app.policy, 'weekly_slot', return_value='2026-01-04'):
            self.reject()
        for lock in (h.state / 'schedule.lock', *h.config.glob('*.lock')):
            with self.subTest(lock=lock.name), app.policy.lock(lock, shared=lock.parent == h.config):
                self.reject(BlockingIOError)
        (h.state / 'schedule.lock').unlink()
        self.reject(FileNotFoundError)

    def test_game_running(self):
        self.args.apply = self.stage()['planSha256']
        self.guard.side_effect = lambda name, phase: app.require(phase != 'quiescent', 'Game running')
        self.reject()

    def test_order_and_interrupted_install(self):
        h = self.host
        self.args.apply = self.stage()['planSha256']
        original = app.base.write
        order = []

        def write(path, *args):
            if path.parent != self.journal:
                order.append(path)
            if path == h.loader:
                raise OSError('Interrupted before loader')
            original(path, *args)

        with mock.patch.object(app.base, 'write', write), self.assertRaises(OSError):
            self.stage()
        self.assertEqual(order, [h.plugin, h.checks, h.drop, h.baseline, h.loader])
        status = self.reconcile()
        self.assertEqual(status['phase'], 'unresolved')
        self.assertEqual(status['present'], [h.plugin.name, h.checks.name, h.drop.name])
        self.assertTrue(status['pending'] and status['installedBaseline'])
        self.reject()
        self.pending.write_bytes(b'{}\n')
        with self.assertRaises(ValueError):
            self.reconcile()

    def test_interrupted_rollback_removes_loader_first(self):
        h = self.host
        self.install()
        self.reverse()
        original = app.base.sync

        def sync(directory):
            if directory == h.loader.parent:
                raise OSError('Interrupted after loader')
            original(directory)

        with mock.patch.object(app.base, 'sync', sync), self.assertRaises(OSError):
            self.stage()
        self.assertFalse(h.loader.exists())
        self.assertEqual(self.reconcile()['present'], [h.plugin.name, h.checks.name, h.drop.name])
        self.assertEqual(self.reconcile()['phase'], 'unresolved')
        self.reject()

    def test_finished_files_without_receipt_are_not_success(self):
        self.args.apply = self.stage()['planSha256']
        self.guard.side_effect = [None, None, None, ValueError('Postcondition failed')]
        with self.assertRaises(ValueError):
            self.stage()
        self.guard.side_effect = None
        status = self.reconcile()
        self.assertEqual((status['phase'], status['journalFiles'], len(status['present'])), ('unresolved', 3, 4))
        self.reject()

    def test_receipt_without_claim_clear_still_blocks_retry(self):
        original = Path.unlink
        self.args.apply = self.stage()['planSha256']

        def interrupt(path, *args, **kwargs):
            if path == self.pending:
                raise OSError('Interrupted after receipt')
            original(path, *args, **kwargs)

        with mock.patch.object(Path, 'unlink', interrupt), self.assertRaises(OSError):
            self.stage()
        status = self.reconcile()
        self.assertEqual((status['phase'], status['journalFiles'], status['pending']), ('unresolved', 4, True))
        self.reject()
        self.pending.write_bytes(self.pending.read_bytes() + b' ')
        with self.assertRaises(ValueError):
            self.reconcile()

    def test_lost_quiescence_after_claim_preserves_stock(self):
        self.args.apply = self.stage()['planSha256']
        self.guard.side_effect = [None, None, ValueError('Game restarted')]
        with self.assertRaises(ValueError):
            self.stage()
        self.guard.side_effect = None
        status = self.reconcile()
        self.assertEqual(status['present'], [])
        self.assertTrue(status['pending'])
        self.assertEqual(self.host.baseline.read_bytes(), self.before)
        self.reject()

    def test_start_guard_detects_each_changed_file(self):
        self.install()
        checks = self.host.checks
        for _, name in app.baseline_rows(checks.read_bytes()):
            path = Path(name)
            with self.subTest(name=path.name):
                original = path.read_bytes()
                path.write_bytes(original + b'X')
                result = subprocess.run(['sha256sum', '--strict', '--check', '--status', str(checks)], timeout=15)
                self.assertEqual(result.returncode, 1)
                path.write_bytes(original)
        fixture['verify_files'](self.host)

    def test_rollback_requires_unchanged_files_and_linked_journal(self):
        self.install()
        self.reverse()
        for path in (self.host.loader, self.host.plugin, self.host.drop, self.host.checks, self.host.baseline,
                     self.journal / 'previous.sha256', self.journal / 'installed.sha256',
                     self.journal / 'plan.json', self.journal / 'staged.json'):
            data = path.read_bytes()
            with self.subTest(name=path.name):
                path.write_bytes(data + b'changed')
                self.reject()
                path.write_bytes(data)
        self.host.loader.chmod(0o644)
        self.reject()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('artifact', type=Path)
    ARTIFACT = parser.parse_args().artifact.absolute()
    unittest.main(argv=[sys.argv[0]], verbosity=2)
