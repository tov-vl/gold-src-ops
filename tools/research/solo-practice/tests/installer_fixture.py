"""Root-only disposable fixture. Never register the lab plan with the host CLI."""
import json
import os
from pathlib import Path
import pwd
import runpy
import shutil
import stat
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
fixture = runpy.run_path(str(ROOT / 'tools/smoke/paired-addon-upgrade.py'))
p, u, put = (fixture[key] for key in ('p', 'u', 'put'))
PACKAGE = Path('/tmp/private-package')
STABLE = '5d4502abd2feec790bdc5c1672367910ccd12620267b94689a6b33523778b806'
EVENTS = p.AMXX + 'plugins/goldsrcops_game_events.amxx'
LOADER = 'cstrike/addons/metamod/plugins.ini'
LANG = p.AMXX + 'data/lang/goldsrcops-practice.txt'
BOT = 'cstrike/addons/yapb'
SERVICE = pwd.getpwnam('nobody')


def checked(path):
    return p.read(path, 16 * 1024 * 1024)


def owned(path, data):
    put(path, data, 0o640)
    os.chown(path, 0, SERVICE.pw_gid)


def verify_package():
    raw = checked(PACKAGE / 'pins.json')
    p.require(p.digest(raw) == os.environ['PRACTICE_PIN'])
    pins = p.decode(raw)
    for name, digest in pins.items():
        p.require(p.digest(checked(PACKAGE / name)) == digest)
    return pins


class PracticeHost(fixture['FixtureHost']):
    def versions(self):
        return '0.43.0', '0.43.0'

    def revalidate(self):
        verify_package()
        p.require(self.plan['candidate']['sha256'] == os.environ['PRACTICE_PIN'])
        for key in u.HOOKS:
            p.reference(self.plan['hooks'][key])
        for path, digest in self.frozen.items():
            p.require(p.digest(checked(path)) == digest)
        self.validate_static('previous')

    def validate_static(self, which=None):
        super().validate_static(which)
        for relative, digest in self.assets.items():
            live = self.server / relative
            staged = self.stage / relative
            present = os.path.lexists(live)
            p.require(present != os.path.lexists(staged), 'Ambiguous practice asset')
            if which:
                p.require(present == (which == 'candidate'), 'Wrong practice asset set')
            path = live if present else staged
            p.require(p.digest(checked(path)) == digest and path.stat().st_gid == SERVICE.pw_gid
                      and stat.S_IMODE(path.stat().st_mode) == 0o640, 'Practice asset drift')
        root = self.server / BOT if os.path.lexists(self.server / BOT) else self.stage / BOT
        p.require(not root.is_symlink() and root.is_dir())
        for path in root.rglob('*'):
            p.require(not path.is_symlink() and (path.is_dir() or BOT + '/' + path.relative_to(root).as_posix() in self.assets))

    def install(self, which, closed):
        self.validate_static()
        src, dst = (self.stage, self.server) if which == 'candidate' else (self.server, self.stage)
        for relative in (BOT, LANG):
            if os.path.lexists(dst / relative):
                continue
            self.guard('closed')
            p.require(self.snapshot()[0] == closed)
            self.journal.step(which + '-move-' + Path(relative).name)
            (dst / relative).parent.mkdir(parents=True, exist_ok=True)
            (src / relative).rename(dst / relative)
        super().install(which, closed)


class PracticeTests(fixture['InstallationFixture']):
    paired = True

    def prepare_refresh(self):
        self.pins = verify_package()
        self.previous = dict(directory=str(PACKAGE / 'pair'), sha256=STABLE)
        _, self.old = p.package(self.previous, True, version='0.43.0')
        p.require(self.old[p.PLUGIN] == checked(PACKAGE / 'baseline.player'))
        self.candidate = dict(directory=str(PACKAGE), sha256=os.environ['PRACTICE_PIN'])
        self.new = {**self.old, p.PLUGIN: checked(PACKAGE / 'ready.player')}
        self.new_manifest = {'addonVersion': 'practice-lab'}
        self.overlay_hash = p.STOCK_MODULE
        for key, suffix in ((EVENTS, 'events'), (LOADER, 'loader')):
            self.old[key] = checked(PACKAGE / ('baseline.' + suffix))
            self.new[key] = checked(PACKAGE / ('ready.' + suffix))
        p.require(self.new[LOADER] == self.old[LOADER] + b'linux addons/yapb/bin/yapb.so\n')
        p.require(self.new[EVENTS] != self.old[EVENTS] and self.new[p.PLUGIN] != self.old[p.PLUGIN])
        p.require({'nvault_process_version', 'nvault_process_commit'} <=
                  p.native_names(self.new[p.PLUGIN], expected_version='0.43.0'))
        p.require(not any(n.startswith('nvault_') for n in p.native_names(self.new[EVENTS])))
        self.assets = {'cstrike/' + k: v for k, v in self.pins.items() if k.startswith('addons/yapb/')}
        self.assets[LANG] = self.pins['dictionary']
        p.require(self.assets[BOT + '/bin/yapb.so'] == '624519512b30bde6ce1d2c9937ae39195fcbdb24458614af21e91ac862dda275')
        for level in ('de_train', 'de_dust2', 'de_nuke', 'cs_office', 'de_inferno'):
            p.require(BOT + '/data/graph/' + level + '.graph' in self.assets)

    def refresh(self):
        # Keep the original pilot immutable. A second lab release carries the
        # identical agent and a manifest for the additional game files.
        stage = self.root / 'offline'
        for name in self.assets:
            source = 'dictionary' if name == LANG else name.removeprefix('cstrike/')
            owned(stage / name, checked(PACKAGE / source))
        for name in self.old:
            os.chown(self.server / name, 0, SERVICE.pw_gid)
        release = self.overlay.parent.with_name(self.candidate['sha256'])
        shutil.copytree(self.overlay.parent / 'agent', release / 'agent')
        for item in (release, release / 'agent', release / 'agent/GoldSrcOps.GameEventAgent'):
            os.chown(item, 0, SERVICE.pw_gid)
            item.chmod(0o750)
        manifest = p.decode(checked(self.overlay))
        pins = {k: p.digest(self.new[k]) for k in (EVENTS, LOADER)}
        for name, digest in sorted({**pins, **self.assets}.items()):
            manifest['payload'].append(dict(path='gameserver/' + name, sha256=digest, mode='0640'))
        overlay = release / 'manifest.json'
        owned(overlay, json.dumps(manifest, sort_keys=True))
        pilot = self.config / 'game-event-pilot-installed'
        trial = ('schema_version=1\nbundle_sha256=' + release.name + '\nmanifest_sha256='
                 + p.digest(checked(overlay)) + '\n').encode()
        guard, marker, _ = u.persistent_files(self.plan, self.config, self.persistent_guard,
                                                   self.installed_backup_guard, self.new, self.old)
        updated = marker[2]
        for name, path, data in [('manifest', self.overlay, checked(overlay)), ('pilot_marker', pilot, trial)]:
            pin = (name + '_sha256=' + p.digest(checked(path)) + '\n').encode()
            p.require(updated.count(pin) == 1)
            updated = updated.replace(pin, (name + '_sha256=' + p.digest(data) + '\n').encode())
        controls = [guard, (pilot, checked(pilot), trial), (marker[0], marker[1], updated)]
        self.before += (p.digest(checked(pilot)) + '  ' + str(pilot) + '\n').encode()
        self.after = p.transition(self.before, self.server, self.config, self.old, self.new,
                                  self.old_receipt, self.new_receipt, controls)
        self.after += ''.join(h + '  ' + str(self.server / k) + '\n' for k, h in sorted(self.assets.items())).encode()
        p.baseline_rows(self.after)
        put(self.base, self.before)
        self.plan['schema'] = 'private-practice-only'
        self.plan['baselines'] = dict(previous=p.digest(self.before), candidate=p.digest(self.after))
        self.plan['trialOverlay'] = p.digest(checked(overlay))
        self.journal = u.Journal(self.state, p.digest(json.dumps(self.plan, sort_keys=True).encode()))
        h = self.host = PracticeHost.__new__(PracticeHost)
        h.root, h.plan, h.journal, h.case_name = self.root, self.plan, self.journal, self._testMethodName
        h.server, h.config_root, h.base, h.vault = self.server, self.config, self.base, self.vault
        h.persistent_guard, h.installed_backup_guard = self.persistent_guard, self.installed_backup_guard
        h.active, h.generation, h.calls = True, 1, []
        h.before, h.after, h.metadata = self.before, self.after, {}
        h.rounds = p.rounds_changes(self.before, self.server, self.config, self.previous['sha256'], self.old, self.new)
        self.assertEqual(h.rounds, ())
        h.refresh, h.stock_hash, h.stage, h.assets = True, p.STOCK_MODULE, stage, self.assets
        h.frozen = {x: p.digest(checked(x)) for x in (self.overlay, overlay, self.installed_backup_guard)}
        h.changes = [(self.server / k, self.old[k], self.new[k]) for k in (p.PLUGIN, EVENTS, LOADER)]
        h.changes += [(self.receipt, self.old_receipt, self.new_receipt), *controls[:-1],
                      (self.base, self.before, self.after), controls[-1]]

    def execute(self):
        return u.execute(self.plan, self.journal, self.host)

    def assert_guards(self, accepted):
        commands = ([str(self.persistent_guard), '--guard-game'],
                    [str(self.installed_backup_guard.with_name('player-data-schedule-guard.sh')), 'preflight'])
        for command in commands:
            if accepted:
                u.base.run(['bash', *command])
            else:
                with self.assertRaisesRegex(ValueError, 'Command failed'):
                    u.base.run(['bash', *command])

    def test_install_and_guard_drift(self):
        self.terminal('accepted', 'candidate')
        self.assertEqual(p.read(self.receipt), self.new_receipt)
        self.assertEqual(p.read(self.base), self.after)
        rows = {name: digest for digest, name in p.baseline_rows(self.after)}
        for name, digest in self.assets.items():
            self.assertEqual(rows[str(self.server / name)], digest)
        for name, data in self.new.items():
            self.assertEqual(rows[str(self.server / name)], p.digest(data))
        self.assertEqual(rows[str(self.receipt)], p.digest(self.new_receipt))
        self.assertEqual(self.host.calls, ['stop', 'start', 'stop', 'start'])
        self.assert_guards(True)
        for name in (p.PLUGIN, EVENTS, LOADER, LANG, BOT + '/bin/yapb.so',
                     BOT + '/conf/yapb.cfg', BOT + '/data/graph/de_train.graph',
                     BOT + '/data/graph/de_dust2.graph'):
            with self.subTest(path=name):
                path = self.server / name
                original = checked(path)
                try:
                    path.write_bytes(original + b'!')
                    self.assert_guards(False)
                finally:
                    path.write_bytes(original)
        self.assert_guards(True)

    def test_progress_after_reopen_survives_rollback(self):
        accept = self.host.accept_pair
        progress = {}

        def reject(which, phase):
            accept(which, phase)
            if phase == 'candidate-reopened':
                for index, name in enumerate(sorted(self.vault.glob('*.vault'))):
                    name.write_bytes(fixture['vault'](b'updated-' + bytes([65 + index]), 1700000100 + index))
                    progress[name.name] = name.read_bytes()
                raise ValueError('Controlled rejection after new progress')

        self.host.accept_pair = reject
        self.assertEqual('rolled-back', self.execute())
        self.assertEqual(len(progress), 2)
        self.assertFalse(self.journal.pending.exists())
        self.host.validate_static('previous')
        self.assertEqual(p.read(self.base), self.before)
        self.assertEqual(p.read(self.receipt), self.old_receipt)
        self.assertFalse((self.server / BOT).exists())
        self.assertFalse((self.server / LANG).exists())
        current = u.base.bundle.inventory(self.vault)
        self.assertEqual({name: current[name] for name in progress}, progress)
        evidence = p.decode(p.read(self.journal.directory / 'backup-rollback/expected.json'))
        self.assertEqual(evidence['semanticSha256'], p.semantic(current))
        self.assertNotEqual(p.semantic(self.original_data), p.semantic(current))
        self.assert_guards(True)

    def test_staged_graph_drift_refuses_before_stop(self):
        path = self.host.stage / BOT / 'data/graph/de_train.graph'
        path.write_bytes(b'changed')
        self.assertEqual('refused', self.execute())
        self.assertEqual(self.host.calls, [])
        self.assert_guards(True)

    def test_changed_overlay_after_backup_prevents_install(self):
        backup = self.host.backup

        def change_after_backup(*args):
            result = backup(*args)
            trial = self.overlay.parent.with_name(self.candidate['sha256']) / 'manifest.json'
            trial.write_bytes(b'{}')
            return result

        self.host.backup = change_after_backup
        self.terminal('rolled-back', 'previous')
        self.assertEqual(self.host.calls, ['stop', 'start'])
        self.assertFalse(any(self.journal.directory.glob('candidate-*.json')))
        self.assert_guards(True)

    def test_partial_install_restores_original(self):
        replace = u.replace_exact

        def fail_after_loader(path, *args):
            replace(path, *args)
            if path == self.server / LOADER and checked(path) == self.new[LOADER]:
                raise ValueError('Controlled failure after loader replacement')

        with patch.object(u, 'replace_exact', fail_after_loader):
            self.terminal('rolled-back', 'previous')
        self.assert_guards(True)
        self.assertEqual(self.host.calls, ['stop', 'start'])

    def test_unknown_asset_blocks_automatic_rollback(self):
        accept = self.host.accept_pair

        def drift(which, phase):
            accept(which, phase)
            if phase == 'candidate-runtime':
                (self.server / BOT / 'bin/yapb.so').write_bytes(b'unexpected')
                raise ValueError('Unknown asset')

        self.host.accept_pair = drift
        with self.assertRaisesRegex(ValueError, 'Practice asset drift'):
            self.execute()
        self.assertTrue(self.journal.pending.exists())
        self.assertEqual(p.decode(p.read(self.journal.directory / 'status.json'))['phase'],
                         'reconciliation-required')
        self.assertEqual(self.host.calls, ['stop', 'start'])
        self.assert_guards(False)


if __name__ == '__main__':
    os.umask(0o077)
    p.require(os.geteuid() == 0 and Path('/.dockerenv').exists())
    # Docker Desktop bind mounts can synthesize writable permission bits.
    # Admit only a private Linux copy verified against the external pin.
    PACKAGE.mkdir(mode=0o700)
    for source in Path('/package').rglob('*'):
        p.require(not source.is_symlink())
        if not source.is_dir():
            p.require(source.is_file())
            put(PACKAGE / source.relative_to('/package'), source.read_bytes())
    verify_package()
    unittest.main(verbosity=2)
