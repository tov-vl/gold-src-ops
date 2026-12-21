"""A previous roster poll must never complete the final empty-server query."""
from pathlib import Path
import runpy
import unittest

response = runpy.run_path(str(Path(__file__).with_name('console_response.py')))['response_after']


class ResponseTest(unittest.TestCase):
    def test_wait_for_new_exact_line(self):
        old = 'CHECK_EMPTY \n' + ''.join(f'CHECK_EMPTY{i}_ \n' for i in range(74))
        reply = 'CHECK_EMPTY74_ \nWEAPON_SELECTION_STATUS ok\n'
        for tail in ('', 'CHECK_EMPTY', 'CHECK_EMPTY \r', 'CHECK_EMPTY_ \n', 'echo CHECK_EMPTY\n'):
            with self.subTest(tail=tail):
                self.assertIsNone(response(old + reply + tail, len(old), 'CHECK_EMPTY'))
        for term in ('\n', ' \r\n'):
            self.assertEqual(response(old + reply + 'CHECK_EMPTY' + term + 'extra\n',
                                      len(old), 'CHECK_EMPTY'), reply)

    def test_ignore_partial_line_at_cursor(self):
        self.assertIsNone(response('prefixCHECK_ARM\n', 6, 'CHECK_ARM'))
        self.assertEqual(response('prefixCHECK_ARM\nready\nCHECK_ARM\n', 6, 'CHECK_ARM'), 'ready\n')

    def test_reject_invalid_cursors_and_patterns(self):
        for start, key in ((-1, 'CHECK_ARM'), (3, 'CHECK_ARM'), (0, 'CHECK_.*'), (0, '')):
            with self.assertRaises(ValueError):
                response('', start, key)


if __name__ == '__main__':
    unittest.main()
