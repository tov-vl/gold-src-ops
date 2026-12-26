"""Fail closed at the one-window boundary, including the operator display."""
import base64
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import runpy
import socket
import unittest
from unittest.mock import MagicMock, patch

HERE = Path(__file__).resolve().parent
pilot = runpy.run_path(str(HERE.parent / 'pilot.py'))
sample = runpy.run_path(str(HERE / 'test_report.py'))['SAMPLE']
RAW = sample.replace('saw_gate=1 resumed=1', 'saw_gate=0 resumed=0').replace('gated=1000', 'gated=0').encode()
START = 1700000000


class PilotTest(unittest.TestCase):
    def test_owner_view_is_allowlisted(self):
        row = pilot['validate'](RAW, START, 120, START + 120)
        row['unexpected'] = 'DO NOT DISPLAY'
        view = pilot['view'](row)
        self.assertIn('Connections 3', view)
        self.assertIn('Ordinary spawn 2', view)
        self.assertIn('Opponent available 2', view)
        self.assertIn('Map transition 1', view)
        self.assertIn('1 / 1 / 0 / 0 / 0', view)
        self.assertNotIn('DO NOT DISPLAY', view)
        self.assertIsNone(row['confirmedEarlyExitRate'])

    def test_one_map_deadline(self):
        at_limit = RAW.replace(b'window_cs=12000', b'window_cs=90000')
        self.assertEqual(pilot['validate'](at_limit, START, 900, START + 900)['windowSeconds'], 900)
        with self.assertRaises(ValueError):
            pilot['validate'](at_limit.replace(b'90000', b'90001'), START, 900, START + 900)

    def test_fail_closed_on_stale_future_or_drifting_window(self):
        for armed, elapsed, closed in ((1, 120, 121), (-4, 124, 120), (0, 115, 115),
                                       (0, 120, 123), (0, 120, 117), (0, 905, 905)):
            with self.subTest(armed=armed, elapsed=elapsed, closed=closed), self.assertRaises(ValueError):
                pilot['validate'](RAW, START + armed, elapsed, START + closed)

    def test_no_partial_duplicate_ambiguous_or_practice_result(self):
        for raw in (b'', RAW[:-1], RAW + RAW, RAW + b'unexpected\n', RAW.replace(b'\n', b'\r\n'),
                    RAW.replace(b'map=1 stop=0 unknown=0', b'map=0 stop=0 unknown=1'),
                    RAW.replace(b'reason=1', b'reason=3').replace(b'map=1', b'map=0').replace(
                        b'unknown=0', b'unknown=1'), sample.encode(), b'\xff\n', b'x' * 767 + b'\n'):
            with self.assertRaises(ValueError):
                pilot['validate'](raw, START, 120, START + 120)

    def test_only_numeric_loopback_and_one_listener(self):
        with patch.object(socket, 'socket') as create:
            sock = pilot['listen']()
            create.assert_called_once_with(socket.AF_INET, socket.SOCK_STREAM)
            sock.bind.assert_called_once_with(('127.0.0.1', 39743))
            sock.listen.assert_called_once_with(1)
            sock.bind.side_effect = OSError
            with self.assertRaises(OSError):
                pilot['listen']()
            sock.close.assert_called_once()

    def test_bounded_stream_grants_once_and_checks_eof(self):
        listener, conn = MagicMock(), MagicMock()
        listener.accept.return_value = conn, ('127.0.0.1', 45101)
        conn.recv.side_effect = [RAW[:50], RAW[50:], b'']
        with patch('time.time', side_effect=[START, START + 120]), \
                patch('time.monotonic', side_effect=[0, 10, 20, 120, 120]):
            row = pilot['receive'](listener)
        self.assertEqual(row['connections'], 3)
        listener.settimeout.assert_called_once_with(60)
        listener.close.assert_called_once()
        conn.sendall.assert_called_once_with(b'A')
        self.assertEqual([x.args[0] for x in conn.settimeout.call_args_list], [1, 894, 884, 784])
        self.assertEqual([x.args[0] for x in conn.recv.call_args_list], [768, 718, 768 - len(RAW)])

    def test_no_accept_on_unknown_peer_overflow_or_timeout(self):
        for ip, blocks in (('127.0.0.2', [RAW, b'']), ('127.0.0.1', [b'x' * 768]),
                           ('127.0.0.1', [TimeoutError()]), ('127.0.0.1', [b''])):
            listener, conn = MagicMock(), MagicMock()
            listener.accept.return_value = conn, (ip, 45101)
            conn.recv.side_effect = blocks
            with self.assertRaises((ValueError, TimeoutError)):
                pilot['receive'](listener)
            self.assertEqual(listener.accept.call_count, 1)
            if ip != '127.0.0.1':
                conn.sendall.assert_not_called()
            conn.__exit__.assert_called_once()

    def test_display_expires_even_after_interrupt(self):
        row = pilot['validate'](RAW, START, 120, START + 120)
        for interrupt in (False, True):
            screen, terminal = io.StringIO(), io.StringIO()
            with patch('time.monotonic', side_effect=[0, 0.25]), patch('select.select') as wait:
                if interrupt:
                    wait.side_effect = KeyboardInterrupt
                    with self.assertRaises(KeyboardInterrupt):
                        pilot['display'](row, terminal, screen)
                else:
                    wait.return_value = [], [], []
                    pilot['display'](row, terminal, screen)
                wait.assert_called_once_with([terminal], [], [], 899.75)
            self.assertTrue(screen.getvalue().startswith('\x1b[?1049h'))
            self.assertTrue(screen.getvalue().endswith('\x1b[2J\x1b[H\x1b[?1049l'))


class OrdinaryRoundTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runner = runpy.run_path(str(HERE / 'run.py'))

    def events(self, step=160, repeat=False, **fields):
        lines = []
        for i in range(5):
            name = f'00000000-0000-4000-8000-{0 if repeat else i:012d}'
            stamp = datetime.fromtimestamp(START + i * step, timezone.utc)
            event = {'type': 'round.ended', 'map': 'de_dust2', 'players': 1, 'bots': 1,
                     'occurredAtUtc': stamp.strftime('%Y-%m-%dT%H:%M:%SZ'), **fields}
            row = {'spoolVersion': 1, 'recordId': name, 'event': event}
            payload = base64.b64encode(json.dumps(row).encode()).decode()
            lines.append(f'EVENT clock{i} {name}.json {payload}')
        return '\n'.join(reversed(lines))

    def test_round_order_is_independent_of_filenames(self):
        data = self.runner['check_timeouts'](self.events(), 'de_dust2')
        self.assertEqual(data['ordinaryRoundEnds'], 5)
        self.assertEqual(data['gapsSeconds'], [160] * 4)

    def test_missing_duplicate_unexpected_or_distorted_rounds_fail(self):
        for log in (self.events().partition('\n')[2], self.events(repeat=True), self.events(step=165),
                    self.events(bots=0), self.events(players=2), self.events(map='de_train'),
                    self.events(type='other'), self.events(connections=1)):
            with self.subTest(), self.assertRaises(ValueError):
                self.runner['check_timeouts'](log, 'de_dust2')


if __name__ == '__main__':
    unittest.main()
