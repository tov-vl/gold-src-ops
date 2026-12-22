"""Synthetic services, actual plan reader, guards, hooks, file transactions and vault readers."""
import io
import json
import os
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import patch
import zipfile

HERE = Path(__file__).resolve().parent
if __name__ == '__main__' and sys.argv[1:2] == ['--runtime']:
    phase, directory, identity, manifest = sys.argv[2:]
    root = Path(os.environ['PAIR_FIXTURE'])
    practice = manifest == (root / 'candidate-hash').read_text()
    quota = int(practice and (root / 'unexpected-quota').exists())
    print(json.dumps(dict(schema=1, phase=phase, state='verified', planSha256=identity,
                          manifestSha256=manifest, processContract=1, addonVersion='0.42.0',
                          storageHealthy=True, map='de_train', practiceState='disabled' if practice else 'absent',
                          botQuota=quota, botCount=0, maxPlayers=32)))
    sys.exit(0)

lab = runpy.run_path(str(HERE / 'installer_fixture.py'))
fixture, put, p, package = [lab[k] for k in ('fixture', 'put', 'p', 'PACKAGE')]
source = Path('/tmp/host-source')
if __name__ == '__main__':
    os.umask(0o077)
    p.require(os.geteuid() == 0 and Path('/.dockerenv').exists())
    for src, dst in [(Path('/package'), package), (fixture['SOURCE'], source)]:
        dst.mkdir(mode=0o700)
        for file in src.rglob('*'):
            p.require(not file.is_symlink())
            if file.is_file():
                put(dst / file.relative_to(src), file.read_bytes())
module = runpy.run_path(str(source / 'solo-practice-install.py'))
u, host, payload = module['u'], module['PracticeHost'], module['payload']
service = lab['SERVICE']


def ref(path):
    return dict(path=str(path), sha256=p.digest(lab['checked'](path)))


class Host(host):
    adapter = fixture['FixtureHost']
    unit, empty, start, stop = adapter.unit, adapter.empty, adapter.start, adapter.stop

    def engine_maps(self):
        rows = []
        for name in (p.MODULE, module['LIBRARY']):
            path = self.server / name
            if path.exists():
                info = path.stat()
                device = f'{os.major(info.st_dev):02x}:{os.minor(info.st_dev):02x}'
                rows.append(f'0100-0200 r-xp 0 {device} {info.st_ino} {path}')
        return '\n'.join(rows)


class HostTests(fixture['InstallationFixture']):
    paired = True
    assert_guards = lab['PracticeTests'].assert_guards

    def prepare_refresh(self):
        self.previous = dict(directory=str(package / 'pair'), sha256=payload.STABLE)
        _, self.old = p.package(self.previous, True, version='0.42.0')
        archive = ref(package / 'host.zip')
        p.require(archive['sha256'] == os.environ['PRACTICE_PIN'])
        with zipfile.ZipFile(package / 'host.zip') as contents:
            self.candidate = dict(archive=archive, sha256=p.digest(contents.read('manifest.json')))
        self.new = dict(self.old)
        self.new_manifest = {'addonVersion': 'practice-lab'}
        self.overlay_hash = p.STOCK_MODULE

    def persistent_profile(self):
        profile, _ = super().persistent_profile()
        for name in self.old:
            os.chown(self.server / name, 0, service.pw_gid)
        before = p.read(self.overlay)
        overlay = p.decode(before)
        for name, file in [(module['EVENTS'], 'baseline.amxx'), (module['LOADER'], 'baseline.loader')]:
            data = lab['checked'](package / file)
            lab['owned'](self.server / name, data)
            overlay['payload'].append(dict(path='gameserver/' + name, sha256=p.digest(data), mode='0640'))
        self.overlay.write_text(json.dumps(overlay))
        pilot = self.config / 'game-event-pilot-installed'
        previous = p.read(pilot)
        pilot.write_bytes(module['replace_pin'](previous, 'manifest', before, p.read(self.overlay)))
        self.controls = [self.overlay, pilot, self.root / 'install/game-event-pilot/activation/state']
        self.immutable = [p.read(path) for path in self.controls]
        marker = self.config / 'game-event-persistent-active'
        original = p.read(package / 'guard')
        raw = module['replace_pin'](p.read(marker), 'guard', p.read(self.persistent_guard), original)
        raw = module['replace_pin'](raw, 'manifest', before, p.read(self.overlay))
        marker.write_bytes(module['replace_pin'](raw, 'pilot_marker', previous, p.read(pilot)))
        self.persistent_guard.write_bytes(original)
        self.installed_backup_guard.write_bytes(original)
        lab['owned'](self.server / module['SPAWNS'], lab['checked'](package / 'spawns.amxx'))
        changes = [(path, lab['checked'](path), lab['checked'](path))
                   for path in (self.persistent_guard, marker, self.server / module['SPAWNS'])]
        return profile, changes

    def refresh(self):
        marker = self.config / 'game-event-persistent-active'
        put(self.root / 'marker-stock', p.read(marker))
        inputs = dict(marker=ref(self.root / 'marker-stock'), guard=ref(package / 'guard'),
                      loader=ref(package / 'baseline.loader'), producer=ref(package / 'baseline.amxx'),
                      baseline=ref(self.root / 'baseline-before'))
        runtime = self.root / 'runtime.sh'
        put(runtime, f'#!/bin/sh\nexec python3 -IB {Path(__file__).resolve()} --runtime "$@"\n')
        self.plan = dict(schema=4, operationId='install', action='install', stockInputs=inputs,
                         previous=self.previous, candidate=self.candidate,
                         hooks=dict(self.plan['hooks'], runtime=ref(runtime)))
        self.open_plan()

    def open_plan(self):
        path = self.root / 'host-plan.json'
        put(path, json.dumps(self.plan))
        self.journal = u.Journal(self.state, ref(path)['sha256'])
        h = self.host = Host.__new__(Host)
        h.root, h.plan, h.journal = self.root, module['read_plan'](path, self.journal.identity), self.journal
        h.server, h.config_root, h.base, h.vault = self.server, self.config, self.base, self.vault
        h.persistent_guard, h.installed_backup_guard = self.persistent_guard, self.installed_backup_guard
        h.active, h.generation, h.calls = True, 1, []
        h.initialize()

    def execute(self):
        return u.execute(self.host.plan, self.journal, self.host)

    def prepare_removal(self):
        self.terminal('accepted', 'candidate')
        self.assertIn(('manifest_sha256=' + self.candidate['sha256'] + '\n').encode(), p.read(self.receipt))
        self.assert_guards(True)
        self.assertEqual(self.immutable, [p.read(path) for path in self.controls])
        for path in self.vault.glob('*.vault'):
            path.write_bytes(fixture['vault'](b'progress', 1700000123))
        self.original_data = u.base.bundle.inventory(self.vault)
        self.plan.update(operationId='remove', action='remove', previous=self.candidate, candidate=self.previous)
        self.open_plan()
        # Independent transport destination for the second operation.
        (self.root / 'off-host').rename(self.root / 'off-host-first')

    def test_round_trip(self):
        self.prepare_removal()
        self.terminal('accepted', 'candidate')
        self.assert_guards(True)
        self.assertEqual(self.immutable, [p.read(path) for path in self.controls])
        self.assertEqual(p.read(self.base), self.before)
        self.assertFalse((self.server / module['BOT']).exists())
        self.assertFalse((self.server / module['LANG']).exists())

    def test_failed_removal_restores_disabled_profile(self):
        self.prepare_removal()
        accept = self.host.accept_pair

        def reject(which, phase):
            accept(which, phase)
            if phase == 'candidate-runtime':
                raise ValueError('Rejected removal')

        self.host.accept_pair = reject
        self.terminal('rolled-back', 'previous')
        self.assert_guards(True)
        self.assertTrue((self.server / module['LIBRARY']).exists())

    def test_plan_and_pending_exclusion(self):
        def factory(plan, journal):
            self.assertEqual(self.plan, plan)
            self.assertEqual(self.journal.identity, journal.identity)
            return self.host

        args = ['install', '--plan', str(self.root / 'host-plan.json'), '--plan-sha256', self.journal.identity]
        clean = {k: v for k, v in os.environ.items() if not k.startswith('GOLDSRCOPS_')}
        # Restore the fixture roots only inside the service adapter.
        original = dict(os.environ)
        guard = self.host.guard
        consumers = self.host.consumers

        def run(method, *args):
            with patch.dict(os.environ, original):
                method(*args)

        self.host.guard = lambda phase: run(guard, phase)
        self.host.consumers = lambda: run(consumers)
        with patch.dict(os.environ, clean, clear=True), patch.object(sys, 'argv', args), \
                patch.object(u.base, 'STATE', self.state), patch.object(u.base, 'CONFIG', self.config):
            u.main(factory, module['read_plan'], 'SOLO_PRACTICE')
            self.assertFalse(self.journal.directory.exists())
            put(self.state / 'pending.json', '{}')
            with self.assertRaises(ValueError):
                u.main(factory, module['read_plan'], 'SOLO_PRACTICE')
        self.assertEqual(self.host.calls, [])
        self.assertEqual(p.read(self.base), self.before)

    def test_preview_and_changed_bytes_rejected_even_with_new_outer_pin(self):
        raw = lab['checked'](package / 'host.zip')
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            files = {name: archive.read(name) for name in archive.namelist()}
        manifest = p.decode(files['manifest.json'])
        for name, bad in [('manifest.json', payload.encode(manifest['reviewedBuild'])),
                          ('manifest.json', payload.encode(dict(manifest, quota=1))),
                          (module['LIBRARY'], b'other')]:
            path = self.root / 'wrong.zip'
            with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as out:
                for key, body in files.items():
                    info = zipfile.ZipInfo(key)
                    info.external_attr = 0o100644 << 16
                    out.writestr(info, bad if key == name else body, compress_type=zipfile.ZIP_DEFLATED)
            self.plan['candidate'] = dict(archive=ref(path), sha256=p.digest(bad))
            with self.assertRaises(ValueError):
                self.open_plan()
        self.assertFalse(self.journal.pending.exists())

    def test_refuse_archive_digest_as_manifest(self):
        self.plan['candidate']['sha256'] = self.candidate['archive']['sha256']
        with self.assertRaisesRegex(ValueError, 'Wrong practice manifest'):
            self.open_plan()

    def test_stock_refresh_cannot_drop_practice_pins(self):
        guard = ref(package / 'guard')
        rows = dict(previousGuard=guard, previousBackupGuard=guard, candidateGuard=guard,
                    previousMarker=self.plan['stockInputs']['marker'])
        plan = dict(schema=3, persistent=rows)
        paths = (self.config, self.persistent_guard, self.installed_backup_guard)
        u.persistent_files(plan, *paths, self.old, self.old)
        path = self.root / 'bound'
        put(path, p.read(self.config / 'game-event-persistent-active') +
            b'practice_inventory_sha256=' + b'0' * 64 + b'\n')
        rows['previousMarker'] = ref(path)
        with self.assertRaisesRegex(ValueError, 'Remove practice'):
            u.persistent_files(plan, *paths, self.old, self.old)

    def test_refuse_changed_baseline_and_wrong_spawns(self):
        target = self.root / 'baseline-before'
        target.write_bytes(b''.join(line for line in self.before.splitlines(True) if b'team_spawns' not in line))
        with self.assertRaisesRegex(ValueError, 'Frozen input'):
            self.open_plan()
        self.plan['stockInputs']['baseline'] = ref(target)
        with self.assertRaisesRegex(ValueError, '32-slot'):
            self.open_plan()

    def test_occupied(self):
        (self.root / 'busy').touch()
        self.terminal('refused', 'previous')
        self.assertEqual(self.host.calls, [])

    def test_unmanaged_path_before_stop(self):
        (self.server / module['BOT']).symlink_to(self.root / 'missing')
        self.assertEqual('refused', self.execute())
        self.assertEqual(self.host.calls, [])

    def test_bad_readback(self):
        (self.root / 'bad-recovery').touch()
        self.terminal('rolled-back', 'previous')
        self.assertEqual(self.host.calls, ['stop', 'start'])

    def test_missing_and_stale_mappings(self):
        path = self.server / p.MODULE
        maps = self.host.engine_maps().replace(str(path), str(path.with_name('yapb.so')))
        with self.assertRaises(ValueError):
            module['verify_mappings']('', path, True)
        with self.assertRaises(ValueError):
            module['verify_mappings'](maps, path, False)
        with self.assertRaises(ValueError):
            module['verify_mappings'](maps + ' (deleted)', path, True)

    def test_nonzero_quota_rolls_back(self):
        (self.root / 'unexpected-quota').touch()
        self.terminal('rolled-back', 'previous')
        self.assertEqual(self.host.calls, ['stop', 'start', 'stop', 'start'])
        self.assert_guards(True)

    def test_after_loader_write(self):
        replace = u.replace_exact

        def reject(path, old, target, metadata, journal, phase):
            replace(path, old, target, metadata, journal, phase)
            if path == self.server / module['LOADER'] and phase.startswith('candidate'):
                raise ValueError('Injected failure')

        with patch.object(u, 'replace_exact', reject):
            self.terminal('rolled-back', 'previous')
        self.assertEqual(self.host.calls, ['stop', 'start'])
        self.assert_guards(True)

    def test_interrupted_move_retains_claim(self):
        rename = Path.rename

        def interrupt(path, dst):
            result = rename(path, dst)
            if dst == self.server / module['BOT']:
                raise OSError('Interrupted rename')
            return result

        with patch.object(Path, 'rename', interrupt), self.assertRaises(u.Uncertain):
            self.execute()
        self.assertTrue(self.journal.pending.exists())
        self.assertEqual(self.host.calls, ['stop'])
        self.assertEqual(p.decode(p.read(self.journal.directory / 'status.json'))['phase'],
                         'reconciliation-required')
        with self.assertRaises(ValueError):
            self.execute()

    def test_both_guards_reject_drift(self):
        self.terminal('accepted', 'candidate')
        for key in (p.PLUGIN, module['EVENTS'], module['LOADER'], module['LANG'], module['LIBRARY'],
                    module['BOT'] + '/conf/yapb.cfg', module['BOT'] + '/data/graph/de_train.graph',
                    module['BOT'] + '/data/graph/de_dust2.graph'):
            with self.subTest(key=key):
                path = self.server / key
                original = lab['checked'](path)
                try:
                    path.write_bytes(original + b'!')
                    self.assert_guards(False)
                finally:
                    path.write_bytes(original)
        self.assert_guards(True)
        (self.server / module['LIBRARY']).chmod(0o660)
        self.assert_guards(False)

    def test_unknown_asset_does_not_trigger_blind_rollback(self):
        accept = self.host.accept_pair

        def drift(which, phase):
            accept(which, phase)
            if phase == 'candidate-runtime':
                (self.server / module['LIBRARY']).write_bytes(b'changed')
                raise ValueError('Drift')

        self.host.accept_pair = drift
        with self.assertRaisesRegex(ValueError, 'Unknown practice bytes'):
            self.execute()
        self.assertEqual(self.host.calls, ['stop', 'start'])
        self.assertTrue(self.journal.pending.exists())
        self.assert_guards(False)

    test_progress_after_reopen_survives_rollback = lab['PracticeTests'].test_progress_after_reopen_survives_rollback


if __name__ == '__main__':
    unittest.main(verbosity=2)
