"""Offline operator input and canonical Steam key checks."""
from contextlib import redirect_stdout
import hashlib
import io
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import patch

helper = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'invitation/invite.py'))
selector = helper['selector']
SALT = '1234567890abcdef' * 2
FIRST = 'STEAM_0:1:989898'


class InviteTest(unittest.TestCase):
    def test_digest(self):
        expected = hashlib.sha256((SALT + ':v1:' + FIRST).encode('ascii')).hexdigest()
        self.assertEqual(selector(SALT, FIRST), expected)
        self.assertEqual(selector(SALT, 'STEAM_1:1:989898'), expected)
        self.assertNotEqual(selector(SALT, 'STEAM_0:0:989898'), expected)
        self.assertNotEqual(selector(SALT[::-1], FIRST), expected)
        for valid in ('STEAM_1:1:0', 'STEAM_0:0:2147483647'):
            self.assertRegex(selector(SALT, valid), '^[0-9a-f]{64}$')

    def test_invalid_identity(self):
        for invalid in ('', 'STEAM_ID_LAN', 'STEAM_ID_PENDING', 'BOT', 'STEAM_0:0:0',
                        'STEAM_0:1:00', 'STEAM_0:1:2147483648', 'STEAM_0:2:42', 'STEAM_2:1:42',
                        'STEAM_0:1:１', FIRST + '\n', FIRST + ' extra'):
            with self.subTest(value=invalid), self.assertRaises(ValueError):
                selector(SALT, invalid)

    def test_invalid_challenge(self):
        for invalid in ('', SALT[1:], SALT + '0', SALT.upper(), SALT + '\n', 'x' * 32):
            with self.assertRaises(ValueError):
                selector(invalid, FIRST)

    def test_terminal_only(self):
        with patch.object(sys, 'argv', ['invite.py']), patch.object(sys, 'stdin', io.StringIO()), \
                self.assertRaises(SystemExit):
            helper['main']()
        with patch.object(sys, 'argv', ['invite.py', FIRST]), self.assertRaises(SystemExit):
            helper['main']()

    def test_operator_output(self):
        output = io.StringIO()
        with patch.object(sys, 'argv', ['invite.py']), patch.object(sys.stdin, 'isatty', return_value=True), \
                patch('builtins.input', return_value=SALT), patch('getpass.getpass', return_value=FIRST), \
                redirect_stdout(output):
            helper['main']()
        self.assertEqual(output.getvalue(), 'goldsrcops_practice_arm ' + selector(SALT, FIRST) + '\n')


if __name__ == '__main__':
    unittest.main()
