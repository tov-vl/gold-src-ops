"""Linux-only tests of the file transition in an unprivileged temporary root."""
import importlib.util
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

OPS = Path(__file__).resolve().parents[2] / 'ops/gameserver'
sys.path.insert(0, str(OPS))
import player_data_schedule as policy
import team_spawn_package as package

spec = importlib.util.spec_from_file_location('installer', OPS / 'team-spawn-install.py')
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class PackageTests(unittest.TestCase):
    def test_preview_and_installed_profiles_are_not_interchangeable(self):
        with (mock.patch.object(package, 'PLUGIN_SHA256', package.digest(b'installed')),
              mock.patch.object(package, 'PREVIEW_SHA256', package.digest(b'preview'))):
            for plugin, preview in ((b'installed', False), (b'preview', True)):
                with self.subTest(preview=preview):
                    raw = package.build(plugin, preview=preview)
                    sha = package.digest(raw)
                    self.assertEqual(package.verify(raw, sha, preview=preview)[0], plugin)
                    with self.assertRaises(ValueError):
                        package.verify(raw, sha, preview=not preview)
                    with self.assertRaises(ValueError):
                        package.build(plugin, preview=not preview)
                    if preview:
                        with self.assertRaises(ValueError):
                            package.verify(raw, sha)


class InstallTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.host = h = installer.Capacity(self.root)
        for directory in (h.config, h.drop.parent, h.plugin.parent, h.loader.parent,
                          h.game / 'maps', h.amx / 'data/vault'):
            directory.mkdir(parents=True, mode=0o750)
            directory.chmod(0o750)
        self.vault = h.amx / 'data/vault/stats.vault'
        self.vault.write_bytes(b'preserved')
        h.unit.write_bytes(b'[Service]\nExecStart=/var/lib/goldsrc/server/hlds_run -game cstrike -console '
                           b'-strictportbind -ip 0.0.0.0 -port 27025 +servercfgfile goldsrcops-public.cfg '
                           b'+maxplayers 4 +map de_dust2\n')
        self.original = installer.checksum(h.unit, h.unit.read_bytes()) * 2
        h.baseline.write_bytes(self.original)
        h.baseline.chmod(0o600)
        self.cycle = h.game / 'goldsrcops-mapcycle.txt'
        self.cycle.write_bytes(''.join(m + '\n' for m in package.MAPS).encode())
        (h.game / 'goldsrcops-fast-reentry-v1.cfg').write_bytes((OPS / 'fast-reentry-loadout-v1.cfg').read_bytes())
        maps = {}
        for name in package.MAPS:
            data = name.encode()
            (h.game / 'maps' / (name + '.bsp')).write_bytes(data)
            maps[name] = package.digest(data)
        for patch in (mock.patch.dict(package.MAPS, maps),
                      mock.patch.object(package, 'PLUGIN_SHA256', package.digest(b'plugin'))):
            patch.start()
            self.addCleanup(patch.stop)
        self.archive = package.build(b'plugin')
        self.params = (self.archive, package.digest(self.archive), package.digest(h.unit.read_bytes()),
                       package.digest(self.original))

    def staging(self):
        h = self.host
        h.state.mkdir(mode=0o700)
        archive = self.root / 'package.zip'
        archive.write_bytes(self.archive)
        args = SimpleNamespace(action='plan', package=archive, package_sha256=self.params[1],
                               unit_sha256=self.params[2], baseline_sha256=self.params[3])
        return args, mock.Mock(), h.state / 'team-spawns-pending.json'

    def test_journal_and_service_guards(self):
        h = self.host
        args, guard, pending = self.staging()
        plan = installer.stage(h, args, policy, guard)
        self.assertEqual(['identity', 'preflight'], [c.args[1] for c in guard.call_args_list])
        self.assertFalse(pending.exists())
        h.check(False)
        for action in ('install', 'rollback'):
            args.action = action
            guard.reset_mock()
            result = installer.stage(h, args, policy, guard)
            self.assertEqual(['identity', 'quiescent', 'quiescent', 'quiescent'],
                             [c.args[1] for c in guard.call_args_list])
            self.assertEqual(result, dict(plan, action=action))
            self.assertFalse(pending.exists())
            journal = h.state / ('team-spawns-' + action + '-' + result['installed'])
            self.assertEqual(policy.read_json(journal / 'staged.json'), result)
            self.assertEqual((journal / 'previous.sha256').read_bytes(), self.original)
            self.assertEqual((journal / 'installed.sha256').read_bytes(), h.after)
            h.check(action == 'install')

    def test_pending_blocks_replay_after_lost_postcheck(self):
        h = self.host
        args, guard, pending = self.staging()
        args.action = 'install'
        guard.side_effect = [None, None, None, TimeoutError()]
        with self.assertRaises(TimeoutError):
            installer.stage(h, args, policy, guard)
        receipt = policy.read_json(pending)
        self.assertEqual(receipt['installed'], package.digest(h.baseline.read_bytes()))
        journal = h.state / ('team-spawns-install-' + receipt['installed'])
        self.assertFalse((journal / 'staged.json').exists())
        self.assertEqual((journal / 'previous.sha256').read_bytes(), self.original)
        for action in ('install', 'rollback'):
            args.action = action
            with self.assertRaisesRegex(ValueError, 'Pending operation'):
                installer.stage(h, args, policy, mock.Mock())
            h.check(True)
            self.assertEqual(policy.read_json(pending), receipt)

    def test_exact_restore_and_startup_guard(self):
        h = self.host
        h.prepare(*self.params)
        h.check(False)
        h.transition()
        self.assertIn('+maxplayers 32 +map de_dust2', h.drop.read_text())
        self.assertIn('+maxplayers 4 +map de_dust2', h.unit.read_text())
        for path in (h.baseline, h.checks):
            subprocess.run(['sha256sum', '--check', '--strict', '--status', str(path)], check=True)
        self.cycle.write_bytes(b'other\n')
        check = subprocess.run(['sha256sum', '--check', '--strict', '--status', str(h.checks)])
        self.assertNotEqual(check.returncode, 0)
        self.cycle.write_bytes(''.join(m + '\n' for m in package.MAPS).encode())
        h.prepare(*self.params, rollback=True)
        h.transition()
        self.assertEqual(self.original, h.baseline.read_bytes())
        self.assertEqual(b'preserved', self.vault.read_bytes())
        self.assertFalse(any(path.exists() for path, *_ in h.files))

    def test_reject_package_drift_and_additional_members(self):
        self.assertEqual(self.archive, package.build(b'plugin'))
        with self.assertRaises(ValueError):
            package.build(b'fixture')
        for raw in (self.archive + b'junk', self.archive.replace(package.PLUGIN.encode(), b'X' * len(package.PLUGIN))):
            with self.assertRaises(ValueError):
                package.verify(raw, package.digest(raw))

    @unittest.skipUnless(shutil.which('systemd-analyze'), 'requires systemd-analyze')
    def test_service_overlay(self):
        h = self.host
        h.unit.write_bytes(b'[Unit]\nDefaultDependencies=no\n' + h.unit.read_bytes())
        h.prepare(*self.params[:2], package.digest(h.unit.read_bytes()), self.params[3])
        h.transition()
        self.assertIn('ExecCondition=/usr/bin/sha256sum ', h.drop.read_text())
        for program in ('var/lib/goldsrc/server/hlds_run', 'usr/bin/sha256sum'):
            stub = self.root / program
            stub.parent.mkdir(exist_ok=True, parents=True)
            stub.write_bytes(b'#!/bin/sh\nexit 1\n')
            stub.chmod(0o755)
        subprocess.run(['systemd-analyze', 'verify', '--generators=no', '--man=no',
                        '--root', str(self.root), installer.GAME], check=True)

    def test_wrong_hash_or_slot_limit(self):
        for i in range(1, 4):
            args = list(self.params)
            args[i] = '0' * 64
            with self.assertRaises(ValueError):
                self.host.prepare(*args)
        unit = self.host.unit
        unit.write_bytes(unit.read_bytes().replace(b'maxplayers 4', b'maxplayers 8'))
        with self.assertRaisesRegex(ValueError, 'service command'):
            self.host.prepare(*self.params[:2], package.digest(unit.read_bytes()), self.params[3])

    def test_bad_map_or_rotation(self):
        h = self.host
        for path in (self.cycle, h.game / 'maps/de_dust2.bsp', h.game / 'maps/de_train.bsp'):
            original = path.read_bytes()
            path.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                h.prepare(*self.params)
            path.write_bytes(original)
            self.assertFalse(h.plugin.exists())

    def test_duplicate_loader_or_override(self):
        h = self.host
        for path, value in ((h.loader.parent / 'plugins.ini', package.PLUGIN),
                            (h.drop.parent / '99-other.conf', '[Service]\nExecStart=\n')):
            path.write_text(value)
            with self.assertRaises(ValueError):
                h.prepare(*self.params)
            path.unlink()

    def test_links_and_occupied_paths(self):
        h = self.host
        h.plugin.symlink_to(self.vault)
        with self.assertRaises(ValueError):
            h.prepare(*self.params)
        h.plugin.unlink()
        h.prepare(*self.params)
        h.loader.write_bytes(b'concurrent')
        with self.assertRaises(ValueError):
            h.transition()
        self.assertEqual(h.loader.read_bytes(), b'concurrent')
        self.assertFalse(h.plugin.exists())

    def test_changed_overlay_blocks_removal(self):
        h = self.host
        h.prepare(*self.params)
        h.transition()
        h.prepare(*self.params, rollback=True)
        h.plugin.write_bytes(b'changed')
        with self.assertRaises(ValueError):
            h.transition()
        self.assertTrue(h.drop.is_file())
        self.assertEqual(h.baseline.read_bytes(), h.after)

    def test_interrupted_install_does_not_enable_32_slots(self):
        h = self.host
        h.prepare(*self.params)
        original = installer.write

        def fail_on_loader(path, *args):
            if path == h.loader:
                raise OSError('injected')
            original(path, *args)

        with mock.patch.object(installer, 'write', fail_on_loader):
            with self.assertRaises(OSError):
                h.transition()
        self.assertEqual(self.original, h.baseline.read_bytes())
        self.assertFalse(h.drop.exists())
        with self.assertRaises(ValueError):
            h.prepare(*self.params)

    def test_baseline_write_failure_keeps_original_command(self):
        h = self.host
        h.prepare(*self.params)
        with mock.patch.object(installer.os, 'replace', side_effect=OSError('injected')):
            with self.assertRaises(OSError):
                h.transition()
        self.assertEqual(self.original, h.baseline.read_bytes())
        self.assertFalse(h.drop.exists())


if __name__ == '__main__':
    unittest.main()
