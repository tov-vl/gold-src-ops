"""Admission checks for the second ZIP, before downloading or running anything."""
import hashlib
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

COMPANION = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'trial/companion.py'))
NAME = COMPANION['NAME']
verify = COMPANION['verify']


class CompanionTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.archive = self.root / NAME
        self.archive.write_bytes(b'changed')
        self.sidecar = self.root / (NAME + '.sha256')
        self.sidecar.write_bytes(COMPANION['CHECKSUM'])

    def test_exact_filename_and_digest(self):
        self.assertEqual(self.sidecar.read_bytes(), f"{COMPANION['PIN']}  {NAME}\n".encode())
        self.assertNotEqual(COMPANION['STOCK_PIN'], COMPANION['PIN'])
        self.assertEqual(COMPANION['package'].PRACTICE_ZIP, COMPANION['release']['ZIP_SHA256'])

    def test_mixed_profiles(self):
        (self.root / COMPANION['STOCK']).write_bytes(b'stock')
        with self.assertRaisesRegex(ValueError, 'checksum only'):
            verify(self.root)

    def test_missing_sidecar(self):
        self.sidecar.unlink()
        with self.assertRaisesRegex(ValueError, 'checksum only'):
            verify(self.root)

    def test_changed_bytes_and_matching_sidecar(self):
        digest = hashlib.sha256(self.archive.read_bytes()).hexdigest()
        self.sidecar.write_bytes(f'{digest}  {NAME}\n'.encode())
        with self.assertRaisesRegex(ValueError, 'companion checksum'):
            verify(self.root)

    def test_damaged_download_rejected_before_fetching_dependencies(self):
        with patch('sys.argv', ['companion.py', 'rehearse', str(self.root), '--practice', 'absent']), \
                patch.dict(COMPANION['release'], inputs=None), \
                self.assertRaisesRegex(ValueError, 'Hash mismatch'):
            COMPANION['main']()

    def test_existing_destination_cannot_be_overwritten(self):
        with patch('sys.argv', ['companion.py', 'build', str(self.root), '--practice', 'absent']), \
                self.assertRaisesRegex(ValueError, 'new companion directory'):
            COMPANION['main']()
        self.assertEqual(self.archive.read_bytes(), b'changed')


if __name__ == '__main__':
    unittest.main()
