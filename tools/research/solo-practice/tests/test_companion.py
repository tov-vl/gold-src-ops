"""Admission checks for the second ZIP, before downloading or running anything."""
import hashlib
import io
import json
import zipfile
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

    def test_solo_hint_must_match_admission_order_and_requested_help(self):
        check = COMPANION['combined']['verify_visit']
        early = 'PROBE_VISIT owner_ru=1 guest_en=1 solo_before_bot=0 pending=0 help_ru=4/5 help_en=4/5 hint_clip=0'
        late = early.replace('solo_before_bot=0', 'solo_before_bot=1')
        bursts = late.replace('hint_clip=0', 'hint_clip=6')
        explore = late.replace('hint_clip=0', 'hint_clip=5')
        for mode, level, valid in (('stop', 'de_train', early), ('stop', 'de_dust2', early),
                                   ('handoff', 'de_train', bursts), ('handoff', 'de_dust2', explore)):
            check(valid, mode, level)
            wrong_order_or_clip = {early, late, bursts, explore} - {valid}
            for drift in ('', *wrong_order_or_clip, valid + '\n' + valid, late + '\n' + valid,
                          valid.replace('pending=0', 'pending=1'), valid.replace('help_ru=4/5', 'help_ru=0/5'),
                          valid.replace('help_en=4/5', 'help_en=4/6')):
                with self.subTest(mode=mode, level=level, log=drift), self.assertRaisesRegex(ValueError, 'first-visit'):
                    check(drift, mode, level)

    def test_profile_versions_and_pair_binding(self):
        package = COMPANION['package']
        baseline = COMPANION['release']['LAB']['BASELINE']
        plugin = b'fixture'
        digest = hashlib.sha256(plugin).hexdigest()
        with patch.multiple(package, BINARY=digest, GATED_BINARY=digest):
            stock = package.build(plugin)
            companion = package.build(plugin, practice=True)
            with zipfile.ZipFile(io.BytesIO(stock)) as archive:
                manifest = json.loads(archive.read('manifest.json'))
                self.assertEqual(manifest['playerStorage'], '0.42.0')
                self.assertEqual(manifest['teamSpawns'], '0.1.0')
                self.assertNotIn('requiresPracticeSha256', manifest)
            with zipfile.ZipFile(io.BytesIO(companion)) as archive:
                manifest = json.loads(archive.read('manifest.json'))
                self.assertEqual(manifest['playerStorage'], baseline.version)
                self.assertEqual(manifest['teamSpawns'], baseline.spawns_version)
                self.assertEqual(manifest['requiresPracticeSha256'], COMPANION['release']['ZIP_SHA256'])
            with patch.object(package, 'PRACTICE_ZIP', '0' * 64):
                stale = package.build(plugin, practice=True)
            with self.assertRaisesRegex(ValueError, 'Noncanonical'):
                package.verify(stale, hashlib.sha256(stale).hexdigest(), practice=True)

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
