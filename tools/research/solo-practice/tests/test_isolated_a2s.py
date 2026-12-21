"""Offline checks for the two-second observer. No Steam client or network."""
import hashlib
import json
from pathlib import Path
import runpy
import socket
import unittest
from unittest.mock import Mock, patch

mod = runpy.run_path(str(Path(__file__).with_name('isolated_a2s.py')))
H = mod['HEADER']
Q = mod['INFO']
P = mod['PLAYER']
S = 1_000_000_000
NAME = b'fixture'
LEVEL = 'de_train'
MARKERS = dict(drill=S, ordinary=7*S, empty=13*S)
INFO = H + b'I\x30fixture\0de_train\0cstrike\0game\0\x0a\x00\x02\x20\x01dl\0\0v1\0'
LIST = H + b'D\x02\x00visitor\0' + bytes(8) + b'\x01[BOT] practice\0' + bytes(8)


def capture(total, bots, i):
    return dict(seq=i, ns=(2*i+2)*S, end=(2*i+2)*S + 50_000_000,
                info=dict(map=LEVEL, app=10, capacity=32, total=total, bots=bots, humans=total-bots),
                players=dict(entries=total, labeled=bots))


def sequence():
    return [capture(n, b, i) for i, (n, b) in enumerate([(2, 1)]*3 + [(1, 0)]*3 + [(0, 0)]*3)]


class IsolatedA2S(unittest.TestCase):
    def test_challenges_reuse_socket_and_do_not_retain_names(self):
        challenge = H + b'A1234'
        sock = Mock()
        sock.recv.side_effect = [challenge, INFO, challenge, LIST]
        row = mod['sample'](sock, NAME, LEVEL, 0)
        self.assertEqual([x.args[0] for x in sock.send.call_args_list],
                         [Q, Q+b'1234', P+H, P+b'1234'])
        self.assertTrue(mod['matches'](row, (2, 1)))
        self.assertNotIn('visitor', str(row))
        self.assertNotIn('packet', row)

    def test_timeout_keeps_the_other_half_and_never_retries(self):
        sock = Mock()
        sock.recv.side_effect = [socket.timeout(), LIST]
        row = mod['sample'](sock, NAME, LEVEL, 0)
        self.assertEqual(row['info'], 'timeout')
        self.assertEqual(row['players']['entries'], 2)
        self.assertEqual(sock.send.call_count, 2)
        self.assertFalse(mod['matches'](row, (2, 1)))

    def test_wrong_and_repeated_challenges(self):
        for answers in ([H+b'A1'], [H+b'A1234']*2, [LIST]):
            sock = Mock()
            sock.recv.side_effect = answers
            with self.assertRaises(mod['Invalid']):
                mod['exchange'](sock, Q)
            self.assertLessEqual(sock.send.call_count, 2)

    def test_identity_and_counter_checks(self):
        for packet in (INFO[:7], INFO.replace(NAME, b'other'), INFO.replace(b'de_train', b'de_dust2'),
                       INFO.replace(b'cstrike', b'valve'), INFO.replace(b'\x02\x20', b'\x00\x20'),
                       INFO.replace(b'\x02\x20', b'\x02\x04')):
            with self.assertRaises(mod['Invalid']):
                mod['info'](packet, NAME, LEVEL)

    def test_malformed_player_records(self):
        for packet in (LIST[:-1], LIST+b'x', H+b'D\x01\x00missing', H+b'D\x21'):
            with self.assertRaises(mod['Invalid']):
                mod['players'](packet)

    def test_no_external_target_or_default_route(self):
        with patch('socket.socket') as sock, patch.object(Path, 'read_text', return_value='head\neth0 00000000'):
            for address in ('127.0.0.1', '192.0.2.1', '172.20.0.2'):
                with self.assertRaises(mod['Invalid']):
                    list(mod['observe'](address, NAME, LEVEL, 2))
            sock.assert_not_called()

    def test_minimum_interval_and_no_burst_after_stall(self):
        clock = [0]
        starts = []

        def advance(ns):
            clock[0] += ns

        def read(i):
            starts.append(clock[0])
            advance([100_000_000, 3*S, 0, 0][i])
            return i

        with patch('time.monotonic_ns', side_effect=lambda: clock[0]), \
                patch('time.sleep', side_effect=lambda secs: advance(round(secs*S))):
            self.assertEqual(list(mod['paced'](read, 4)), list(range(4)))
        self.assertEqual(starts, [0, 2*S, 5*S, 7*S])

    def test_empty_control_and_live(self):
        self.assertTrue(mod['assess']([capture(0, 0, i) for i in range(2)],
                                      {'idle': S}, LEVEL)['idle']['confirmed'])
        result = mod['assess'](sequence(), MARKERS, LEVEL)
        self.assertEqual([row['samples'] for row in result.values()], [[0, 1], [3, 4], [6, 7]])
        self.assertTrue(all(row['confirmed'] for row in result.values()))

    def test_disagreeing_bot_flag_label_or_timeout(self):
        for k, v in [('info', capture(2, 0, 0)['info']), ('players', dict(entries=2, labeled=0)),
                     ('info', 'timeout'), ('players', 'timeout')]:
            rows = sequence()
            rows[1][k] = v
            self.assertFalse(mod['assess'](rows, MARKERS, LEVEL)['drill']['confirmed'])

    def test_late_answer_or_sample_across_transition(self):
        rows = sequence()
        rows[1]['end'] = 5*S
        self.assertFalse(mod['assess'](rows, MARKERS, LEVEL)['drill']['confirmed'])
        self.assertFalse(mod['assess'](sequence(), dict(MARKERS, ordinary=4*S), LEVEL)['drill']['confirmed'])

    def test_old_rapid_poll_or_missing_row(self):
        rows = sequence()
        rows[1]['ns'] = rows[0]['ns'] + 400_000_000
        for bad in (rows, sequence()[1:], sequence()[:2] + sequence()[3:]):
            with self.assertRaises(mod['Invalid']):
                mod['assess'](bad, MARKERS, LEVEL)

    def test_missing_final_or_out_of_order_phase(self):
        for markers in (dict(drill=S, ordinary=7*S), dict(MARKERS, empty=6*S)):
            with self.assertRaises(mod['Invalid']):
                mod['assess'](sequence(), markers, LEVEL)
        self.assertFalse(mod['assess'](sequence()[:6], MARKERS, LEVEL)['empty']['confirmed'])


class Review(unittest.TestCase):
    def setUp(self):
        self.review = runpy.run_path(str(Path(__file__).with_name('review_a2s.py')))['review']
        self.log = ['ROSTER_NS 100 0 0', 'B40_STEAM approved=1 entered=1',
                    'SEALED internal=1 ports=0 peers=2', 'ISOLATED_NS 3000000000',
                    'QUERIES_NS 3500000000', 'ROSTER_NS 7000000000 2 1',
                    'ROSTER_NS 13000000000 1 0', 'ROSTER_NS 19000000000 0 0',
                    'B40_PASS live=1', 'B40_NETWORK_REMOVED']
        rows = [dict(observer='udp', isolated=True, separate=True),
                dict(seq=0, ns=2*S, end=2*S+700_000_000, info='timeout', players='timeout'),
                capture(1, 0, 1), capture(1, 0, 2)]
        for row in sequence():
            row['ns'] += 6*S
            row['end'] += 6*S
            row['seq'] += 3
            rows.append(row)
        self.lines = list(map(json.dumps, rows))

    def test_control_and_live_are_distinct(self):
        result = self.review(self.lines, self.log, LEVEL, 'live')
        self.assertTrue(result['confirmed'])
        self.assertEqual(result['phases']['empty']['samples'], [9, 10])
        self.assertEqual(result['incomplete'], [])
        with self.assertRaises(ValueError):
            self.review(self.lines, self.log, LEVEL, 'control')
        log = [self.log[0], *self.log[2:5], 'ROSTER_NS 9000000000 0 0',
               'B40_PASS live=0', self.log[-1]]
        lines = self.lines[:2] + [json.dumps(capture(0, 0, i)) for i in (1, 2)]
        self.assertTrue(self.review(lines, log, LEVEL, 'control')['confirmed'])

    def test_admission_cannot_borrow_a_sample_across_activation(self):
        row = json.loads(self.lines[2])
        self.lines[2] = json.dumps(dict(row, ns=3*S + 400_000_000))
        self.lines[1] = json.dumps(dict(json.loads(self.lines[1]), ns=S, end=S+700_000_000))
        result = self.review(self.lines, self.log, LEVEL, 'live')
        self.assertEqual(result['acrossActivation'], [1])
        self.assertFalse(result['phases']['admitted']['confirmed'])
        self.assertFalse(result['confirmed'])

    def test_isolation_and_authorization_are_required(self):
        for i in (1, 2, 3, 4, 6, 8, 9):
            with self.assertRaises(ValueError):
                self.review(self.lines, self.log[:i] + self.log[i+1:], LEVEL, 'live')
        with self.assertRaises(ValueError):
            self.review(self.lines, self.log[:3] + [self.log[4], self.log[3]] + self.log[5:], LEVEL, 'live')

    def test_partial_or_transient_response_stays_visible(self):
        for key, value in [('incomplete', 'timeout'), ('inconsistent', dict(entries=2, labeled=0))]:
            lines = self.lines.copy()
            lines[4] = json.dumps(dict(capture(2, 1, 3), players=value))
            result = self.review(lines, self.log, LEVEL, 'live')
            self.assertFalse(result['confirmed'])
            self.assertEqual(result[key], [3])
            self.assertTrue(result['phases']['ordinary']['confirmed'])

    def test_reject_duplicate_and_unsealed_samples(self):
        lines = self.lines.copy()
        for bad in (lines[1].replace('{"seq":', '{"seq": 0, "seq":'), json.dumps(capture(0, 0, 0))):
            lines[1] = bad
            with self.assertRaises(ValueError):
                self.review(lines, self.log, LEVEL, 'live')

    def test_retained_info_must_match_digest_and_decoded_values(self):
        digest = hashlib.sha256(INFO).hexdigest()
        row = dict(capture(2, 1, 3), packet=INFO.hex())
        row['info']['sha256'] = digest
        self.lines[4] = json.dumps(row)
        self.assertTrue(self.review(self.lines, self.log, LEVEL, 'live')['confirmed'])
        for update in (dict(sha256='0'*64), dict(humans=2, bots=0), dict(total=1, humans=0)):
            self.lines[4] = json.dumps(dict(row, info={**row['info'], **update}))
            with self.assertRaises(ValueError):
                self.review(self.lines, self.log, LEVEL, 'live')

    def test_moved_query_marker_or_contradictory_isolation(self):
        swapped = self.log.copy()
        swapped[4], swapped[5] = swapped[5], swapped[4]
        for log in (swapped, self.log[:2] + [self.log[2]+' ports=1'] + self.log[3:]):
            with self.assertRaises(ValueError):
                self.review(self.lines, log, LEVEL, 'live')


if __name__ == '__main__':
    unittest.main()
