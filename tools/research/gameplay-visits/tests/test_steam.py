"""Synthetic, fully numeric stand-ins for the private Steam acceptance."""
from pathlib import Path
import runpy
import unittest

verify = runpy.run_path(str(Path(__file__).with_name('verify_steam.py')))['verify']
signals = runpy.run_path(str(Path(__file__).with_name('steam_signals.py')))

SAMPLE = """VISITS_STARTED
WITNESS_IN t=12.0000 train=0
WITNESS_SPAWN t=12.3000 train=0
WITNESS_LEAVE t=21.8000
WITNESS_OUT t=22.0000 drop=1
ENGINE_REASON sent=1 timeout=0
WITNESS_IN t=221.0000 train=0
WITNESS_SPAWN t=221.5000 train=0
WITNESS_CHANGE t=236.0000
VISITS_V1 start_utc=1700000000 window_cs=23000 reason=1 entries=2 dropped=1 map=1 stop=0 unknown=0
VISITS_PLAY spawned=2 met=0 spectated=0 saw_gate=0 resumed=0
VISITS_CS observed=2500 team=2420 gated=0 first_spawn=80 first_peer=0 to_drop=1000
VISITS_DROPS stages=0,1,0 short=0,1,0 bins=1,0,0,0,0
WITNESS_OUT t=236.0100 drop=0
VISITS_STARTED
WITNESS_IN t=2.5000 train=1
WITNESS_SPAWN t=3.5000 train=1
WITNESS_OUT t=20.5000 drop=1
ENGINE_REASON sent=0 timeout=1
VISITS_V1 start_utc=1700000231 window_cs=2110 reason=2 entries=1 dropped=1 map=0 stop=0 unknown=0
VISITS_PLAY spawned=1 met=0 spectated=0 saw_gate=0 resumed=0
VISITS_CS observed=1800 team=1700 gated=0 first_spawn=100 first_peer=0 to_drop=1800
VISITS_DROPS stages=0,1,0 short=0,1,0 bins=1,0,0,0,0
"""


def trial_input():
    dust = 'WITNESS_ROSTER train=0 connected=1 active=1 timeout=12'
    empty = 'WITNESS_ROSTER train=0 connected=0 active=0 timeout=12'
    train = dust.replace('train=0', 'train=1')
    lines = ['WITNESS_BOOT train=0', empty]
    visit = 0
    for row in SAMPLE.splitlines():
        if row == 'ENGINE_REASON sent=0 timeout=1':
            lines.append('DATA2_TIMEOUT elapsed=12.000 rx5=1 tx5=1 at_ms=1700000249000')
        lines.append(row)
        if row.startswith('WITNESS_IN '):
            visit += 1
            lines.extend([train if visit == 3 else dust,
                          f'DATA2_AUTH visit={visit} validated=1 same=1',
                          f'WITNESS_ADMITTED train={int(visit == 3)} authorized=1'])
        elif row.startswith('WITNESS_SPAWN '):
            if visit < 3:
                ready = '16.8000' if visit == 1 else '226.0000'
                lines.extend([f'WITNESS_READY t={ready}', dust])
            else:
                lines.extend(['WITNESS_POSTMAP t=4.0000', train, 'DATA2_CUT at_ms=1700000237000'])
        elif row == 'ENGINE_REASON sent=1 timeout=0':
            lines.extend([empty, 'B64_EMPTY prior=1'])
        elif row.endswith('drop=0'):
            lines.append('WITNESS_BOOT train=1')
        elif row == 'ENGINE_REASON sent=0 timeout=1':
            lines.extend(['DATA2_LOSS_IN=4 OUT=2', empty.replace('train=0', 'train=1')])
    return '\n'.join(lines + ['B64_EMPTY prior=2']) + '\n'


class TrialTest(unittest.TestCase):
    def test_numeric_trial_keeps_the_same_aggregate(self):
        trial = trial_input().replace('\n', '\r\n')
        self.assertEqual(verify(trial, trial=True), verify(SAMPLE))
        with self.assertRaises(ValueError):
            verify(SAMPLE, trial=True)
        with self.assertRaises(ValueError):
            verify(trial)

    def test_every_line_is_required_once(self):
        lines = trial_input().splitlines(keepends=True)
        for index, row in enumerate(lines):
            for times in (0, 2):
                with self.subTest(index=index, times=times), self.assertRaises(ValueError):
                    verify(''.join(lines[:index] + [row] * times + lines[index + 1:]), trial=True)

    def test_cannot_infer_admission_or_readiness_from_a_spawn(self):
        for old, new in (('same=1', 'same=0'), ('validated=1', 'validated=0'), ('visit=3', 'visit=2'),
                         ('authorized=1', 'authorized=0'), ('active=1', 'active=2'),
                         ('t=16.8000', 't=22.5000'), ('t=226.0000', 't=220.0000'),
                         ('t=4.0000', 't=3.0000'), ('prior=2', 'prior=1'), ('timeout=12', 'timeout=13')):
            with self.subTest(field=old), self.assertRaises(ValueError):
                verify(trial_input().replace(old, new, 1), trial=True)

    def test_timeout_without_bidirectional_loss_is_inconclusive(self):
        for old, new in (('rx5=1', 'rx5=0'), ('tx5=1', 'tx5=0'), ('OUT=2', 'OUT=1'),
                         ('LOSS_IN=4', 'LOSS_IN=1'), ('LOSS_IN=4', 'LOSS_IN=5'),
                         ('12.000 rx5', '12.600 rx5'), ('t=4.0000', 't=10.0000')):
            with self.subTest(field=old), self.assertRaises(ValueError):
                verify(trial_input().replace(old, new), trial=True)

    def test_reject_loss_from_another_window(self):
        for cut, end, duration in ((221, 233, 12), (281, 293, 12), (238, 249, 11), (235, 249, 14)):
            text = trial_input().replace('1700000237000', f'1700000{cut}000')
            text = text.replace('1700000249000', f'1700000{end}000').replace('12.000 rx5', f'{duration}.000 rx5')
            with self.subTest(cut=cut), self.assertRaises(ValueError):
                verify(text, trial=True)


class SteamTest(unittest.TestCase):
    def test_two_launches_three_connections(self):
        dust, train = verify(SAMPLE.replace('\n', '\r\n'))
        self.assertEqual(dust['observedSeconds'], 25)
        self.assertEqual(train['observedSeconds'], 18)
        self.assertEqual(dust['censored']['map'], 1)
        self.assertEqual(dust['serverDrops']['count'] + train['serverDrops']['count'], 2)
        self.assertIsNone(train['confirmedEarlyExitRate'])

    def test_witness_must_match(self):
        for old, new in (('sent=1', 'sent=0'), ('timeout=1', 'timeout=0'), ('drop=1', 'drop=0'),
                         ('drop=0', 'drop=1'), ('train=1', 'train=0'), ('22.0000', '22.3000'),
                         ('236.0100', '235.9900'), ('21.8000', '18.7000'),
                         ('t=236.0000', 't=236.0500'), ('t=3.5000', 't=3.4000'), ('t=221.0000', 't=21.0000'),
                         ('map=1 stop=0', 'map=0 stop=0'), ('first_spawn=80', 'first_spawn=95'),
                         ('window_cs=23000', 'window_cs=2250'), ('1700000231', '1700000000'),
                         ('1700000231', '1700000500'),
                         ('VISITS_STARTED', 'VISITS_REFUSED')):
            with self.subTest(field=old), self.assertRaises(ValueError):
                verify(SAMPLE.replace(old, new, 1))

    def test_team_interval_and_final_window_match_the_fixture(self):
        for old, new in (('team=2420', 'team=2300'), ('team=1700', 'team=0'),
                         ('window_cs=2110', 'window_cs=360000')):
            with self.subTest(field=old), self.assertRaises(ValueError):
                verify(SAMPLE.replace(old, new))
        self.assertEqual(verify(SAMPLE.replace('team=2420', 'team=2490'))[0]['teamSeconds'], 24.9)

    def test_truncated_duplicate_or_extra_data(self):
        for text in (SAMPLE[:-30], SAMPLE + SAMPLE, SAMPLE + 'other\n', SAMPLE.replace('sent=1', 'sent=1 extra=2'),
                     SAMPLE.replace('WITNESS_IN', 'WITNESS_IN\nWITNESS_IN'), 'x' * 4097):
            with self.assertRaises(ValueError):
                verify(text)

    def test_wait_starts_after_loss_not_at_map_change(self):
        prefix = SAMPLE.split('WITNESS_OUT t=20.5000')[0]
        start = len(prefix)
        self.assertEqual(prefix.count('WITNESS_OUT '), 2)
        self.assertFalse(signals['observed_drop'](prefix[start:]))
        departure = "WITNESS_OUT t=20.5000 drop=1\n"
        self.assertTrue(signals['observed_drop']((prefix + departure)[start:]))
        for invalid in (prefix, departure * 2, departure.replace('drop=1', 'drop=0')):
            with self.assertRaises(ValueError):
                signals['observed_drop'](invalid)

    def test_disconnect_crosses_histogram_boundary_after_rounding(self):
        rounded = SAMPLE.replace('20.5000', '62.4999').replace('2110', '6250')
        rounded = rounded.replace('observed=1800 team=1700', 'observed=6000 team=5900')
        rounded = rounded.replace('to_drop=1800', 'to_drop=6000')
        with self.assertRaises(ValueError):
            verify(rounded)
        old = 'short=0,1,0 bins=1,0,0,0,0'
        rounded = rounded[:rounded.rindex(old)] + 'short=0,0,0 bins=0,1,0,0,0'
        self.assertEqual(verify(rounded)[1]['serverDrops']['seconds'], 60)

    def test_interrupted_train_window_is_not_a_timeout(self):
        incomplete = """VISITS_V1 start_utc=1700000231 window_cs=1000 reason=3 entries=1 dropped=0 map=0 stop=0 unknown=1
VISITS_PLAY spawned=1 met=0 spectated=0 saw_gate=0 resumed=0
VISITS_CS observed=680 team=630 gated=0 first_spawn=50 first_peer=0 to_drop=0
VISITS_DROPS stages=0,0,0 short=0,0,0 bins=0,0,0,0,0
"""
        summarize = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'report.py'))['summarize']
        row = summarize(incomplete)
        self.assertTrue(row['coverageLost'])
        self.assertEqual(row['censored']['unknown'], 1)
        self.assertEqual(row['serverDrops']['count'], 0)
        self.assertIsNone(row['confirmedEarlyExitRate'])
        with self.assertRaises(ValueError):
            verify(SAMPLE[:SAMPLE.rindex('VISITS_V1')] + incomplete)

    def test_engine_reason_is_bounded_and_unambiguous(self):
        prefix = 'WITNESS_OUT t=20.5000 drop=1\nDropped example from server\n'
        timeout = prefix + 'Reason: Timed out\n'
        self.assertEqual(signals['classify'](timeout), 'ENGINE_REASON sent=0 timeout=1')
        sent = prefix + "Reason: Client sent 'drop'\n"
        self.assertEqual(signals['classify'](sent), 'ENGINE_REASON sent=1 timeout=0')
        for text in (prefix, prefix + 'Reason: Other\n', sent + 'Reason: Timed out\n',
                     timeout + timeout, timeout.replace('drop=1', 'drop=0'), 'Reason: Timed out\n'):
            with self.assertRaises(ValueError):
                signals['classify'](text)


if __name__ == '__main__':
    unittest.main()
