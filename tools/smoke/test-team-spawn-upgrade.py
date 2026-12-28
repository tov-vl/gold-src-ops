"""Linux-only checks of the 32-to-32 transition and its recovery boundary."""
import fcntl
import importlib.util
import itertools
import os
from pathlib import Path
import runpy
import shutil
import stat
import struct
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
OPS = ROOT / 'ops/gameserver'
fixture = runpy.run_path(str(ROOT / 'tools/research/gameplay-visits/tests/install_fixture.py'))
spec = importlib.util.spec_from_file_location('upgrade', OPS / 'team-spawn-upgrade.py')
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)
team, digest = app.team, app.digest


def file_state(path):
    info = path.stat()
    return path.read_bytes(), info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)


class Upgrade(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='team-view-')
        self.addCleanup(tmp.cleanup)
        self.root = root = Path(tmp.name)
        ops = root / 'ops'
        ops.mkdir(mode=0o700)
        for name in app.INSTALLER:
            shutil.copyfile(OPS / name, ops / name)
        self.enterContext(mock.patch.object(app, 'HERE', ops))
        self.enterContext(mock.patch.object(app.policy, 'weekly_slot', return_value=None))
        self.host = h = app.Overlay(root)
        for folder in (h.plugin.parent, h.loader.parent / 'plugins', h.game / 'maps',
                       h.amx / 'modules', h.amx / 'data/vault'):
            folder.mkdir(parents=True, mode=0o750)
        self.vaults = [h.amx / 'data/vault' / (stem + '.vault') for stem in app.vault.STEMS]
        for path in self.vaults:
            path.write_bytes(struct.pack('<IHI', 0x6E564C54, 0x200, 0))
        for name, data in [('sockets', b'sockets'), ('nvault', b'nvault')]:
            path = h.amx / f'modules/{name}_amxx_i386.so'
            path.write_bytes(data)
            path.chmod(0o640)
        for mod, key, data in [(app.stock.package, 'SOCKETS', b'sockets'),
                               (app.stock.rounds, 'NVAULT', b'nvault'),
                               (app.stock.rounds, 'BINARY', b'adaptive_rounds'),
                               (app.stock.rounds, 'PRACTICE_BASE_WEAPONS', b'weapon_selection'),
                               (team, 'PLUGIN_SHA256', b'team_spawns'), (team, 'PREVIEW_SHA256', b'new')]:
            self.enterContext(mock.patch.object(mod, key, digest(data)))
        for label, stem in [('', 'game_events'), ('-goldsrcops-weapons', 'weapon_selection'),
                            ('-goldsrcops-maps', 'map_menu'), ('-goldsrcops-team-spawns', 'team_spawns'),
                            ('-goldsrcops-rounds', 'adaptive_rounds')]:
            filename = f'goldsrcops_{stem}.amxx'
            (h.loader.parent / f'plugins{label}.ini').write_text(filename + '\n')
            (h.plugin.parent / filename).write_bytes(stem.encode())
        (h.loader.parent / 'plugins/goldsrcops-weapon-selection.cfg').write_text('fixture\n')
        self.enterContext(mock.patch.dict(team.MAPS, {m: digest(m.encode()) for m in team.MAPS}))
        for name in team.MAPS:
            (h.game / 'maps' / (name + '.bsp')).write_bytes(name.encode())
        (h.game / 'goldsrcops-mapcycle.txt').write_text(''.join(m + '\n' for m in team.MAPS))
        shutil.copyfile(OPS / 'fast-reentry-loadout-v1.cfg', h.game / 'goldsrcops-fast-reentry-v1.cfg')
        fixture['setup'](app.stock, h)
        for path in (h.team.plugin, h.team.loader, h.team.checks, h.rounds):
            path.chmod(0o640)
        self.args = SimpleNamespace(action='install', operation='v011', previous=root / 'old.zip',
                                    package=root / 'new.zip', installer_sha256=app.script_hash(),
                                    unit_sha256=digest(h.unit.read_bytes()), baseline_sha256=digest(h.baseline.read_bytes()),
                                    until=int(app.policy.now().timestamp()) + 900, stopped=False,
                                    apply=None, reconcile=False, restore=None)
        for binary, path, key in [(b'team_spawns', self.args.previous, 'OLD'), (b'new', self.args.package, 'NEW')]:
            path.write_bytes(team.build(binary, preview=key == 'NEW'))
            self.enterContext(mock.patch.object(app, key, digest(path.read_bytes())))
        self.pending = h.state / app.stock.PENDING
        self.journal = h.state / f'{app.COMPONENT}-v011.install'
        self.guard = mock.Mock()
        self.original = self.snapshot()

    def snapshot(self):
        return {p: file_state(p) for p in self.root.rglob('*') if p.is_file()}

    def call(self, **kw):
        return app.stage(self.host, SimpleNamespace(**(vars(self.args) | kw)), self.guard)

    def rejected(self, error=ValueError, **kw):
        before = self.snapshot()
        with self.assertRaises(error):
            self.call(**kw)
        self.assertEqual(self.snapshot(), before)

    def plan(self, action='install'):
        before = self.snapshot()
        result = self.call(action=action)
        self.assertEqual(result['phase'], 'planned')
        self.assertEqual(result['slots'], 32)
        self.assertEqual(self.snapshot(), before)
        return result['planSha256']

    def transition(self, action='install'):
        token = self.plan(action)
        self.assertEqual(self.call(action=action, apply=token)['phase'], 'staged')
        result = self.call(action=action, reconcile=True, until=None)
        self.assertEqual((result['phase'], result['pending'], result['planSha256']), ('staged', False, token))
        self.rejected(action=action, apply=token)
        fixture['verify_files'](self.host)

    def test_round_trip_preserves_capacity_guards_and_new_progress(self):
        h = self.host
        self.assertEqual(self.call(reconcile=True)['phase'], 'not-started')
        self.rejected(error=FileNotFoundError, action='rollback')
        self.transition()
        self.assertEqual({p for p, state in self.original.items() if file_state(p) != state}, set(h.order))
        for path, length, changes in [(h.team.checks, 9, 1), (h.rounds, 8, 2), (h.baseline, 34, 3)]:
            old = self.original[path][0].splitlines()
            now = path.read_bytes().splitlines()
            self.assertEqual(len(now), length)
            self.assertEqual(sum(a != b for a, b in zip(old, now, strict=True)), changes)
        self.assertIn(b'+maxplayers 32 ', h.team.drop.read_bytes())
        updated = struct.pack('<IHIIBH', 0x6E564C54, 0x200, 1, 123, 1, 1) + b'xy'
        self.vaults[0].write_bytes(updated)
        self.transition('rollback')
        for p, state in self.original.items():
            self.assertEqual(file_state(p), (updated, *state[1:]) if p == self.vaults[0] else state)
        self.rejected(reconcile=True)

    @unittest.skipUnless(shutil.which('systemd-analyze'), 'requires systemd-analyze')
    def test_startup_conditions_on_both_versions(self):
        for program in ('var/lib/goldsrc/server/hlds_run', 'usr/bin/sha256sum',
                        'usr/local/libexec/goldsrcops-game-event-persistent'):
            stub = self.root / program
            stub.parent.mkdir(exist_ok=True, parents=True)
            stub.write_bytes(b'#!/bin/sh\nexit 1\n')
            stub.chmod(0o755)
        for action in ('install', 'rollback'):
            self.transition(action)
            subprocess.run(['systemd-analyze', 'verify', '--generators=no', '--man=no',
                            '--root', str(self.root), self.host.unit.name], check=True, timeout=15)

    def test_loaded_service_must_match_reviewed_files(self):
        h = self.host
        drops = sorted(h.drop.parent.glob('*.conf'))
        loaded = f'FragmentPath={h.unit}\nDropInPaths={" ".join(map(str, drops))}\nNeedDaemonReload=no\n'
        with mock.patch.object(subprocess, 'check_output', return_value=loaded) as query:
            app.verify_loaded_unit(h)
            for other in (loaded.replace('=no', '=yes'), loaded.replace(str(h.unit), '/other.service'),
                          loaded.replace(f' {drops[1]}', ''), loaded.replace(str(drops[1]), '/run/extra.conf'),
                          loaded + 'NeedDaemonReload=no\n'):
                query.return_value = other
                with self.assertRaisesRegex(ValueError, 'Loaded service differs'):
                    app.verify_loaded_unit(h)

    def test_package_identity_plan_expiration_and_inputs(self):
        token = self.plan()
        self.rejected(apply='0' * 64)
        self.rejected(apply=token, until=self.args.until + 1)
        self.rejected(apply=token, operation='different')
        for bad in [None, self.args.until - 1000, self.args.until + 3600]:
            self.rejected(until=bad)
        for field in ('installer_sha256', 'baseline_sha256', 'unit_sha256'):
            self.rejected(**{field: '0' * 64})
        for bad in ('', '../invalid', 'bad.op', 'a' * 44):
            self.rejected(operation=bad)
        for path in (self.args.previous, self.args.package, app.HERE / 'player-data-schedule-guard.sh'):
            raw = path.read_bytes()
            path.write_bytes(raw + b'!')
            self.rejected(apply=token)
            path.write_bytes(raw)

    def test_drift_and_wrong_shapes(self):
        h = self.host
        for path in [*h.order, h.unit, h.team.loader, h.team.drop, h.drop.with_name('60-adaptive-rounds.conf'),
                     h.config / 'protected-2', h.game / 'maps/de_nuke.bsp']:
            raw = path.read_bytes()
            path.write_bytes(raw + b'!')
            self.rejected()
            path.write_bytes(raw)
        for p in h.order:
            mode = stat.S_IMODE(p.stat().st_mode)
            p.chmod(0o666)
            self.rejected()
            p.chmod(mode)
        old = h.baseline.read_bytes()
        for bad in [old + old.splitlines(keepends=True)[0], old.replace(str(h.team.plugin).encode(), b'/missing'),
                    old.replace(str(h.rounds).encode(), str(h.team.checks).encode()),
                    old.replace(b'\n', b'\r\n')]:
            h.baseline.write_bytes(bad)
            self.rejected(baseline_sha256=digest(bad))
        h.baseline.write_bytes(old)
        h.drop.write_text('other profile')
        self.rejected()

    def test_link_guard_and_registration_drift(self):
        h = self.host
        token = self.plan()
        for path in [h.team.plugin, h.team.checks, h.baseline, h.rounds]:
            second = self.root / 'linked'
            os.link(path, second)
            self.rejected(apply=token)
            second.unlink()
        for extra in (h.plugin, h.loader, h.checks, h.loader.parent / 'plugins-extra.ini'):
            extra.write_text('conflict')
            self.rejected()
            extra.unlink()
        self.pending.symlink_to(self.root / 'absent')
        self.rejected()
        self.pending.unlink()
        (h.state / 'other-pending.json').touch()
        self.rejected()

    def test_each_lock_and_weekly_slot(self):
        h = self.host
        token = self.plan()
        for lock in (h.state / 'schedule.lock', *h.config.glob('*.lock')):
            with lock.open('r') as fd:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                self.rejected(error=BlockingIOError, apply=token)
        with mock.patch.object(app.policy, 'weekly_slot', return_value='busy'):
            self.rejected(apply=token)

    def test_rollback_plan_does_not_require_starting_a_failed_service(self):
        self.transition()
        token = self.plan('rollback')

        def inactive(name, phase):
            if phase == 'preflight':
                raise RuntimeError('inactive')

        self.guard.side_effect = inactive
        self.rejected(error=RuntimeError, action='rollback')
        self.assertEqual(self.call(action='rollback', stopped=True)['planSha256'], token)
        self.assertEqual(self.call(action='rollback', apply=token)['phase'], 'staged')

    def test_interruption_while_recording_the_source(self):
        token = self.plan()
        save = app.save

        def lost(path, data):
            if path.name == self.host.rounds.name:
                raise RuntimeError('backup interrupted')
            save(path, data)

        with mock.patch.object(app, 'save', side_effect=lost):
            with self.assertRaisesRegex(RuntimeError, 'backup interrupted'):
                self.call(apply=token)
        self.assertFalse(self.pending.exists())
        before = self.snapshot()
        self.assertEqual(self.call(reconcile=True), dict(phase='unresolved', pending=False, index=0,
                                                        reason='incomplete-preparation'))
        self.assertEqual(before, self.snapshot())
        self.rejected(apply=token)
        self.rejected(restore=token)

    def test_still_running_or_unclosed_vault(self):
        token = self.plan()
        for phase in ('identity', 'quiescent', 'closed'):
            def refuse(name, step):
                if phase == step:
                    raise RuntimeError('busy')
            self.guard.side_effect = refuse
            self.rejected(error=RuntimeError, apply=token)
        self.guard.side_effect = None
        self.vaults[0].with_suffix('.journal').write_bytes(b'uncommitted')
        self.rejected(apply=token)
        self.vaults[0].with_suffix('.journal').unlink()
        self.vaults[1].write_bytes(b'invalid')
        self.rejected(apply=token)

    def test_reject_mixed_states_even_with_valid_members(self):
        h = self.host
        self.plan()
        for bits in itertools.product((0, 1), repeat=4):
            if bits == tuple(sorted(bits, reverse=True)):
                continue
            for path, bit in zip(h.order, bits):
                path.write_bytes((h.before, h.after)[bit][path])
            self.rejected(reconcile=True)


    def interrupt(self, action, count):
        token = self.plan(action)
        h = self.host
        writes = []
        order = h.order if action == 'install' else h.order[::-1]
        write = app.base.write

        def fail(path, *args, **kw):
            if path not in order:
                return write(path, *args, **kw)
            self.assertTrue(self.pending.exists())
            if not count:
                raise RuntimeError('interrupted')
            self.assertEqual(path, order[len(writes)])
            write(path, *args, **kw)
            writes.append(path)
            if len(writes) == count:
                raise RuntimeError('interrupted')

        with mock.patch.object(app.base, 'write', side_effect=fail):
            with self.assertRaisesRegex(RuntimeError, 'interrupted'):
                self.call(action=action, apply=token)
        self.assertEqual(len(writes), count)
        self.assertTrue(self.pending.exists())
        self.rejected(action=action, apply=token)
        return token

    def exercise_partial(self, action, count):
        if action == 'rollback':
            self.transition()
        h = self.host
        initial = {p: file_state(p) for p in h.order}
        self.interrupt(action, count)
        state = self.snapshot()
        result = self.call(action=action, reconcile=True, until=None)
        self.assertEqual(result['phase'], 'unresolved')
        self.assertEqual(result['index'], count if action == 'install' else 4 - count)
        self.assertNotIn('restoreSha256', result)
        guards = [subprocess.run(['sha256sum', '--strict', '--check', '--status', p]).returncode
                  for p in (h.team.checks, h.rounds)]
        self.assertEqual(any(guards), count in (1, 2, 3))
        restore = self.call(action=action, reconcile=True)['restoreSha256']
        self.assertEqual(state, self.snapshot())
        self.rejected(action=action, restore='0' * 64)
        self.rejected(action=action, restore=restore, until=self.args.until + 1)
        self.assertEqual(self.call(action=action, restore=restore)['phase'], 'restored')
        self.assertFalse(self.pending.exists())
        self.assertEqual(self.call(action=action, reconcile=True)['phase'], 'restored')
        self.rejected(action=action, restore=restore)
        self.assertEqual({p: file_state(p) for p in h.order}, initial)
        fixture['verify_files'](h)

    def test_partial_install_and_rollback(self):
        for action, count in itertools.product(('install', 'rollback'), range(5)):
            with self.subTest(action=action, count=count):
                attempt = Upgrade()
                try:
                    attempt.setUp()
                    attempt.exercise_partial(action, count)
                finally:
                    attempt.doCleanups()

    def test_process_exit_releases_locks_but_preserves_the_claim(self):
        token = self.plan()
        write = app.base.write

        def terminate(path, *args, **kw):
            write(path, *args, **kw)
            if path == self.host.team.checks:
                os._exit(73)

        child = os.fork()
        if child == 0:
            try:
                with mock.patch.object(app.base, 'write', side_effect=terminate):
                    self.call(apply=token)
            finally:
                os._exit(1)
        self.assertEqual(os.waitstatus_to_exitcode(os.waitpid(child, 0)[1]), 73)
        self.rejected(apply=token)
        result = self.call(reconcile=True)
        self.assertEqual((result['phase'], result['index']), ('unresolved', 2))
        self.assertEqual(self.call(restore=result['restoreSha256'])['phase'], 'restored')
        fixture['verify_files'](self.host)

    def test_interrupted_restore_cannot_resume_or_repeat(self):
        self.interrupt('install', 3)
        token = self.call(reconcile=True)['restoreSha256']
        original = app.base.write

        def lost(path, *args, **kw):
            original(path, *args, **kw)
            if path == self.host.baseline:
                raise RuntimeError('lost')

        with mock.patch.object(app.base, 'write', side_effect=lost):
            with self.assertRaisesRegex(RuntimeError, 'lost'):
                self.call(restore=token)
        self.rejected(restore=token)
        result = self.call(reconcile=True)
        self.assertTrue(result['pending'])
        self.assertEqual((result['index'], result['phase']), (2, 'unresolved'))
        self.assertNotIn('restoreSha256', result)

    def test_lost_quiescence_preserves_pending_and_untouched_targets(self):
        token = self.plan()

        def stopped(name, phase):
            if phase == 'closed' and self.pending.exists():
                raise RuntimeError('service restarted')

        self.guard.side_effect = stopped
        with self.assertRaisesRegex(RuntimeError, 'service restarted'):
            self.call(apply=token)
        self.assertTrue(self.pending.exists())
        self.assertEqual(self.host.position(), 0)
        self.rejected(error=RuntimeError, reconcile=True)
        self.guard.side_effect = None
        self.assertEqual(self.call(reconcile=True)['phase'], 'unresolved')

    def test_tamper_after_interruption(self):
        self.interrupt('install', 2)
        restore = self.call(reconcile=True)['restoreSha256']
        for p in (self.pending, self.journal / 'plan.json', self.journal / 'claim.json',
                  self.journal / self.host.team.plugin.name, self.host.team.drop,
                  self.host.rounds, self.host.config / 'protected-1'):
            raw = p.read_bytes()
            p.write_bytes(raw + b'!')
            self.rejected(restore=restore)
            p.write_bytes(raw)
        self.vaults[0].write_bytes(struct.pack('<IHIIBH', 0x6E564C54, 0x200, 1, 234, 1, 1) + b'xy')
        self.rejected(restore=restore)
        self.assertNotIn('restoreSha256', self.call(reconcile=True, until=None))

    def test_linked_rollback_requires_complete_unmodified_install(self):
        self.transition()
        token = self.plan('rollback')
        for path in (self.journal / 'staged.json', self.journal / 'claim.json',
                     self.journal / self.host.baseline.name, self.host.team.plugin):
            raw = path.read_bytes()
            path.write_bytes(raw + b'!')
            self.rejected(action='rollback', apply=token)
            path.write_bytes(raw)
        (self.journal / 'staged.json').unlink()
        self.rejected(action='rollback', apply=token)

    def test_receipt_without_claim_clear_is_unresolved(self):
        token = self.plan()
        original = Path.unlink

        def lost(path, *args, **kw):
            if path == self.pending:
                raise RuntimeError('receipt only')
            return original(path, *args, **kw)

        with mock.patch.object(Path, 'unlink', lost):
            with self.assertRaisesRegex(RuntimeError, 'receipt only'):
                self.call(apply=token)
        self.rejected(apply=token)
        self.rejected(action='rollback')
        result = self.call(reconcile=True)
        self.assertEqual((result['phase'], result['index']), ('unresolved', 4))
        self.assertEqual(self.call(restore=result['restoreSha256'])['phase'], 'restored')
        self.assertEqual(self.host.position(), 0)


if __name__ == '__main__':
    unittest.main()
