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
        source = RELEASE['LAB']['SUITE']['PLAYER_SOURCE']
        self.assertIn('/79e4d41b1d8960cf524575db49bf265f5248472a/', source['url'])
        (self.root / source['name']).write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'digest mismatch'):
            RELEASE['ENGINE']['download'](source, self.root)

    def test_changed_cached_dependency_fails_closed(self):
        lock = RELEASE['ENGINE']['LOCK']
        first = json.loads(lock.read_bytes())['assets'][0]
        (self.root / first['name']).write_bytes(b'wrong')
        with self.assertRaisesRegex(ValueError, 'digest mismatch'):
            RELEASE['inputs'](self.root)


if __name__ == '__main__':
    unittest.main()
