"""Run in a disposable Linux directory with synthetic player state."""
import importlib.util
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
OPS = HERE.parents[1] / 'ops/gameserver'
spec = importlib.util.spec_from_file_location('rounds', OPS / 'adaptive-rounds-install.py')
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)
package, digest = app.package, app.digest
capacity_suite = runpy.run_path(str(HERE / 'test-team-spawn-install.py'))


ARCHIVE = None


class RoundsTests(unittest.TestCase):
    def setUp(self):
        fixture = capacity_suite['InstallTests']()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        fixture.host.prepare(*fixture.params)
        fixture.host.transition()
        self.vault = fixture.vault
        self.host = h = app.Rounds(fixture.root)
        (h.drop.parent / '20-guarded-autostart.conf').write_bytes(
            b'[Service]\nExecCondition=/usr/local/libexec/goldsrcops-gameserver-boot-guard --verify\n')
        self.persistent = h.drop.parent / '30-game-event-persistent.conf'
        self.persistent.write_bytes(
            b'[Service]\nExecCondition=\nExecCondition=/usr/local/libexec/goldsrcops-game-event-persistent --guard-game\n')
        h.state.mkdir(mode=0o700)
        h.state.chmod(0o700)
        self.pending = h.state / app.PENDING
        self.weapons = h.amx / 'plugins/goldsrcops_weapon_selection.amxx'
        self.module = h.amx / 'modules/nvault_amxx_i386.so'
        self.module.parent.mkdir()
        self.weapons.write_bytes(b'weapons')
        self.module.write_bytes(b'module')
        self.original = h.baseline.read_bytes() + b''.join(
            app.base.checksum(p, p.read_bytes()) for p in (self.weapons, self.module))
        h.baseline.write_bytes(self.original)
        self.enterContext(mock.patch.object(package, 'WEAPONS', digest(b'weapons')))
        self.enterContext(mock.patch.object(package, 'NVAULT', digest(b'module')))
        self.enterContext(mock.patch.object(app.policy, 'weekly_slot', return_value=None))
        # Use the actual host binary when checking a built ZIP, otherwise use a fixture.
        archive = fixture.root / 'rounds.zip'
        if ARCHIVE is None:
            self.enterContext(mock.patch.object(package, 'BINARY', digest(b'rounds')))
            archive.write_bytes(package.build(b'rounds'))
        else:
            archive.write_bytes(ARCHIVE.read_bytes())
        self.args = SimpleNamespace(action='install', operation='trial', apply=None, package=archive,
                                    package_sha256=digest(archive.read_bytes()), unit_sha256=fixture.params[2],
                                    baseline_sha256=digest(self.original))
        self.guard = mock.Mock()

    def stage(self):
        return app.stage(self.host, self.args, self.guard)

    def install(self):
        plan = self.stage()
        self.args.apply = plan['planSha256']
        result = self.stage()
        self.assertEqual('staged', result['phase'])
        self.assertEqual(plan['installed'], digest(self.host.baseline.read_bytes()))
        self.assertFalse(self.pending.exists())
        self.args.action, self.args.operation = 'rollback', plan['rollbackOperation']
        self.args.apply = plan['rollbackSha256']
        return plan

    def test_round_trip(self):
        h = self.host
        plan = self.install()
        self.assertEqual([x.args[1] for x in self.guard.call_args_list],
                         ['identity', 'preflight', 'identity', 'quiescent', 'quiescent', 'quiescent'])
        self.assertEqual(self.vault.read_bytes(), b'preserved')
        self.assertEqual(h.loader.read_bytes(), (package.PLUGIN + '\n').encode())
        self.assertNotIn('ExecStart', h.drop.read_text())
        self.assertIn('ExecCondition=/usr/bin/sha256sum', h.drop.read_text())
        for path in (h.checks, h.baseline):
            subprocess.run(['sha256sum', '--strict', '--check', '--status', str(path)], check=True)
        self.vault.write_bytes(b'new progress')
        self.args.apply = None
        self.assertEqual(self.stage()['planSha256'], plan['rollbackSha256'])
        self.args.apply = plan['rollbackSha256']
        self.assertEqual(self.stage()['phase'], 'staged')
        self.assertEqual(h.baseline.read_bytes(), self.original)
        self.assertEqual(self.vault.read_bytes(), b'new progress')
        self.assertTrue(h.stock.drop.is_file())
        h.check(False)
        self.args.action, self.args.operation, self.args.apply = 'install', 'trial', None
        with self.assertRaisesRegex(ValueError, 'claimed'):
            self.stage()

    @unittest.skipUnless(shutil.which('systemd-analyze'), 'requires systemd-analyze')
    def test_service_definition(self):
        self.install()
        h = self.host
        root = h.unit.parents[3] / 'isolated-systemd'
        unit = root / 'etc/systemd/system' / h.unit.name
        directory = unit.with_name(unit.name + '.d')
        directory.mkdir(parents=True)
        unit.write_bytes(b'[Unit]\nDefaultDependencies=no\n' + h.unit.read_bytes())
        for drop in h.drop.parent.glob('*.conf'):
            (directory / drop.name).write_bytes(drop.read_bytes())
        for name in ('var/lib/goldsrc/server/hlds_run', 'usr/bin/sha256sum',
                     'usr/local/libexec/goldsrcops-game-event-persistent',
                     'usr/local/libexec/goldsrcops-gameserver-boot-guard'):
            stub = root / name
            stub.parent.mkdir(exist_ok=True, parents=True)
            stub.write_bytes(b'#!/bin/sh\nexit 1\n')
            stub.chmod(0o755)
        subprocess.run(['systemd-analyze', 'verify', '--generators=no', '--man=no',
                        '--root', str(root), h.unit.name], check=True)

    def test_plan_and_pins(self):
        self.assertEqual(self.stage()['phase'], 'planned')
        self.host.check(False)
        self.assertFalse(self.pending.exists())
        for field in ('package_sha256', 'baseline_sha256', 'unit_sha256', 'apply'):
            with self.subTest(field=field), mock.patch.object(self.args, field, '0' * 64):
                with self.assertRaises(ValueError):
                    self.stage()
        self.assertFalse(self.pending.exists())

    def test_profile_and_loader(self):
        h = self.host
        for path in (self.weapons, self.module, h.stock.checks, h.stock.plugin, h.stock.loader,
                     h.stock.drop, h.game / 'maps/de_train.bsp'):
            data = path.read_bytes()
            path.write_bytes(b'drift')
            with self.subTest(path=path.name), self.assertRaises(ValueError):
                self.stage()
            path.write_bytes(data)
        for path in (h.loader.parent / 'plugins.ini', h.loader, h.loader.parent / 'maps/plugins-de_train.ini'):
            path.parent.mkdir(exist_ok=True)
            path.write_text(package.PLUGIN.upper())
            with self.assertRaises(ValueError):
                self.stage()
            path.unlink()
        (h.game / 'addons/yapb').mkdir()
        with self.assertRaisesRegex(ValueError, 'bot profile'):
            self.stage()

    def test_startup_guards_and_rollback_reservation(self):
        claimed = self.host.state / 'adaptive-rounds-trial-undo'
        claimed.mkdir()
        with self.assertRaisesRegex(ValueError, 'Rollback ID'):
            self.stage()
        claimed.rmdir()
        self.persistent.write_bytes(b'[Service]\nExecCondition=\n')
        with self.assertRaisesRegex(ValueError, 'Startup guard drift'):
            self.stage()
        self.persistent.unlink()
        with self.assertRaisesRegex(ValueError, 'Missing persistent guard'):
            self.stage()

    def test_conflict_and_links(self):
        h = self.host
        h.plugin.symlink_to(self.vault)
        with self.assertRaises(ValueError):
            self.stage()
        h.plugin.unlink()
        (h.drop.parent / '99-other.conf').write_text('[Service]\nExecCondition=\n')
        with self.assertRaisesRegex(ValueError, 'override'):
            self.stage()

    def test_modified_archive_even_with_new_digest(self):
        path = self.args.package
        path.write_bytes(path.read_bytes() + b'extra')
        self.args.package_sha256 = digest(path.read_bytes())
        with self.assertRaises(ValueError):
            self.stage()

    def test_guard_drift_and_pending(self):
        for name in ('pending.json', 'agent-upgrade-pending.json', 'team-spawns-pending.json', app.PENDING):
            path = self.host.state / name
            path.touch()
            with self.assertRaisesRegex(ValueError, 'Pending'):
                self.stage()
            path.unlink()
        self.args.apply = self.stage()['planSha256']
        self.guard.side_effect = [None, RuntimeError('busy')]
        with self.assertRaisesRegex(RuntimeError, 'busy'):
            self.stage()
        self.assertFalse(self.pending.exists())
        with mock.patch.object(app.policy, 'weekly_slot', return_value='reserved'):
            self.guard.side_effect = None
            with self.assertRaisesRegex(ValueError, 'Weekly'):
                self.stage()

    def test_interruption_blocks_retry_and_leaves_loader_absent(self):
        self.args.apply = self.stage()['planSha256']
        with mock.patch.object(app.base.os, 'replace', side_effect=OSError('injected')):
            with self.assertRaises(OSError):
                self.stage()
        self.assertTrue(self.pending.exists())
        self.assertEqual(self.host.baseline.read_bytes(), self.original)
        self.assertFalse(self.host.loader.exists())
        with self.assertRaisesRegex(ValueError, 'Pending'):
            self.stage()

    def test_changed_binary_blocks_rollback(self):
        self.install()
        self.host.plugin.write_bytes(b'drift')
        with self.assertRaises(ValueError):
            self.stage()
        self.assertTrue(self.host.loader.is_file())

    def test_failed_postcheck_preserves_claim(self):
        self.args.apply = self.stage()['planSha256']
        self.guard.side_effect = [None, None, None, RuntimeError('postcheck')]
        with self.assertRaisesRegex(RuntimeError, 'postcheck'):
            self.stage()
        self.assertTrue(self.pending.exists())
        self.host.check(True)


if __name__ == '__main__':
    if sys.argv[1:2] == ['--archive']:
        ARCHIVE = Path(sys.argv[2])
        del sys.argv[1:3]
    unittest.main()
