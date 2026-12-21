"""Fast controls for the archive boundary. No game files or downloads required."""
import io
from pathlib import Path
import runpy
import stat
import unittest
import warnings
import zipfile

PKG = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'trial/package.py'))
encode, digest, verify = (PKG[k] for k in ('encode', 'digest', 'verify'))
CFG = PKG['BOT'] + 'conf/yapb.cfg'


class PreviewTests(unittest.TestCase):
    def setUp(self):
        self.payload = {CFG: b'yb_quota "0"\n', PKG['EVENTS']: b'compatible', 'manifest.json': b'{}'}
        self.raw = encode(self.payload)

    def rejected(self, raw):
        # Even a recomputed outer digest must not admit a payload different from the rebuild.
        with self.assertRaises(ValueError):
            verify(raw, digest(raw), self.payload)

    def test_exact_bytes(self):
        self.assertEqual(self.raw, encode(dict(reversed(list(self.payload.items())))))
        self.assertEqual(verify(self.raw, digest(self.raw), self.payload), self.payload)

    def test_wrong_external_digest(self):
        with self.assertRaises(ValueError):
            verify(self.raw, '0' * 64, self.payload)

    def test_equal_length_quota_edit(self):
        self.rejected(encode({**self.payload, CFG: b'yb_quota "1"\n'}))

    def test_missing_peer(self):
        self.rejected(encode({k: v for k, v in self.payload.items() if k != PKG['EVENTS']}))

    def test_path_escape(self):
        self.rejected(encode({**self.payload, '../server.cfg': b'changed'}))

    def test_untracked_fixture(self):
        self.rejected(encode({**self.payload, 'cstrike/addons/amxmodx/plugins/fixture.amxx': b'fixture'}))

    def test_duplicate(self):
        stream = io.BytesIO(self.raw)
        with zipfile.ZipFile(stream, 'a') as z, warnings.catch_warnings():
            warnings.filterwarnings('ignore', 'Duplicate name', UserWarning)
            z.writestr(CFG, self.payload[CFG])
        self.rejected(stream.getvalue())

    def test_symlink(self):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, 'w') as z:
            for name in sorted(self.payload):
                info = zipfile.ZipInfo(name)
                info.create_system = 3
                info.external_attr = ((stat.S_IFLNK if name == CFG else stat.S_IFREG) | 0o644) << 16
                z.writestr(info, self.payload[name])
        self.rejected(stream.getvalue())

    def test_trailing_bytes(self):
        self.rejected(self.raw + b'unexpected')

    def test_rejects_malformed_plugin(self):
        with self.assertRaises(ValueError):
            PKG['check_plugins'](b'not an AMX image', b'not a producer')


if __name__ == '__main__':
    unittest.main()
