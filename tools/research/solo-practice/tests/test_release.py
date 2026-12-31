"""Exercise release admission without Docker or external downloads."""
import hashlib
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

RELEASE = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'trial/release.py'))
NAME = RELEASE['NAME']
verify = RELEASE['verify']


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.archive = self.root / NAME
        self.archive.write_bytes(b'changed')
        self.sidecar = self.root / (NAME + '.sha256')
        self.sidecar.write_bytes(RELEASE['CHECKSUM'])

    def test_checksum_is_bound_to_zip_name_and_reviewed_digest(self):
        self.assertEqual(self.sidecar.read_bytes(), (RELEASE['ZIP_SHA256'] + '  ' + NAME + '\n').encode())
        self.sidecar.write_bytes(self.sidecar.read_bytes().replace(NAME.encode(), b'other.zip'))
        with self.assertRaisesRegex(ValueError, 'checksum record'):
            verify(self.root)

    def test_matching_substitute_digest_does_not_authorize_another_build(self):
        new_hash = hashlib.sha256(self.archive.read_bytes()).hexdigest()
        self.sidecar.write_bytes(f'{new_hash}  {NAME}\n'.encode())
        with self.assertRaisesRegex(ValueError, 'checksum record'):
            verify(self.root)

    def test_wrong_bytes_with_original_sidecar(self):
        with self.assertRaisesRegex(ValueError, 'Hash mismatch'):
            verify(self.root)

    def test_missing_and_unexpected_artifacts(self):
        (self.root / 'server.cfg').write_bytes(b'unknown')
        with self.assertRaisesRegex(ValueError, 'checksum only'):
            verify(self.root)
        (self.root / 'server.cfg').unlink()
        self.sidecar.unlink()
        with self.assertRaisesRegex(ValueError, 'checksum only'):
            verify(self.root)

    def test_rehearsal_refuses_bad_archive_before_network_or_compilation(self):
        with patch('sys.argv', ['release.py', 'rehearse', str(self.root)]), \
                patch.dict(RELEASE['main'].__globals__, inputs=None), \
                self.assertRaisesRegex(ValueError, 'Hash mismatch'):
            RELEASE['main']()

    def test_existing_destination_is_immutable(self):
        with patch('sys.argv', ['release.py', 'build', str(self.root)]), \
                self.assertRaisesRegex(ValueError, 'new release directory'):
            RELEASE['main']()
        self.assertEqual(self.archive.read_bytes(), b'changed')

    def test_cached_player_source_cannot_follow_the_stock_addon(self):
        baseline = RELEASE['LAB']['BASELINE']
        self.assertEqual(baseline.player_path, 'player-storage-v0.45.0/player-storage-v0.45.0-rc.1.zip')
        self.assertEqual(baseline.spawns_path, 'team-spawns-v0.1.1/team-spawns-v0.1.1-rc.1.zip')
        source = baseline.player_source
        self.assertIn('/4d9726eeac2f77bb8a36e2ec2ad56e0671581a77/', source['url'])
        (self.root / source['name']).write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'digest mismatch'):
            RELEASE['ENGINE']['download'](source, self.root)

    def test_incompatible_cached_player_archive_fails_before_extraction(self):
        baseline = RELEASE['LAB']['BASELINE']
        archive = self.root / Path(baseline.player_path).name
        archive.write_bytes(b'wrong player archive')
        with self.assertRaisesRegex(ValueError, 'digest mismatch'):
            RELEASE['ENGINE']['download'](dict(name=archive.name, sha256=baseline.player_sha256), self.root)
        self.assertEqual(archive.read_bytes(), b'wrong player archive')

    def test_spawn_markers_require_the_reviewed_profile(self):
        suite = runpy.run_path(str(Path(__file__).with_name('trial.py')))
        verify_spawns = suite['verify_spawns']
        self.assertEqual(tuple(suite['SPAWNS']['CAPACITY']), RELEASE['LAB']['MAPS'])
        observed = 'TEAM_SPAWNS map=de_train original=12 per_team=21 added=18'
        verify_spawns('de_train', observed)
        for drift in ('', 'TEAM_SPAWNS skipped', observed + '\n' + observed, observed.replace('21', '20'),
                      observed.replace('de_train', 'de_dust2'), observed.replace('18', '16')):
            with self.subTest(drift=drift), self.assertRaisesRegex(ValueError, 'Team Spawns'):
                verify_spawns('de_train', drift)

    def test_changed_cached_dependency_fails_closed(self):
        lock = RELEASE['ENGINE']['LOCK']
        first = json.loads(lock.read_bytes())['assets'][0]
        (self.root / first['name']).write_bytes(b'wrong')
        with self.assertRaisesRegex(ValueError, 'digest mismatch'):
            RELEASE['inputs'](self.root)


if __name__ == '__main__':
    unittest.main()
