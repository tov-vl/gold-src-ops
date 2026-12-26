"""Synthetic LAN visit with a long wait at team selection."""
from pathlib import Path
import runpy
import unittest

verify = runpy.run_path(str(Path(__file__).with_name('verify_lan.py')))['verify']
reader = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'report.py'))

OPEN = """WITNESS_BOOT train=0
WITNESS_ROSTER train=0 connected=0 active=0 timeout=12
WITNESS_START t=2.2000
VISITS_STARTED
WITNESS_IN t=61.0000 train=0
"""
CONTINUE = """WITNESS_SPAWN t=71.1700 train=0
WITNESS_OUT t=120.5000 drop=1
ENGINE_REASON sent=0 timeout=1
WITNESS_ROSTER train=0 connected=0 active=0 timeout=12
WITNESS_RAW back_cs=4 previous=2 current=4
WITNESS_CLOCK t=121.2000 samples=1189 max_cs=20 lag=1 lead=0
"""
REPORT = """VISITS_V1 start_utc=1700000000 window_cs=11900 reason=2 entries=1 dropped=1 map=0 stop=0 unknown=0
VISITS_PLAY spawned=1 met=0 spectated=0 saw_gate=0 resumed=0
VISITS_CS observed=5950 team=4940 gated=0 first_spawn=1017 first_peer=0 to_drop=5950
VISITS_DROPS stages=0,1,0 short=0,1,0 bins=1,0,0,0,0
"""
INTERRUPTED = """VISITS_V1 start_utc=1700000000 window_cs=5991 reason=3 entries=1 dropped=0 map=0 stop=0 unknown=1
VISITS_PLAY spawned=0 met=0 spectated=0 saw_gate=0 resumed=0
VISITS_CS observed=111 team=0 gated=0 first_spawn=0 first_peer=0 to_drop=0
VISITS_DROPS stages=0,0,0 short=0,0,0 bins=0,0,0,0,0
"""
SAMPLE = OPEN + CONTINUE + REPORT


class LanVisitTests(unittest.TestCase):
    def test_long_join_and_timeout(self):
        data = verify(SAMPLE.replace('\n', '\r\n'))
        self.assertEqual(data['meanSecondsToSpawn'], 10.17)
        self.assertEqual(data['serverDrops']['seconds'], 59.5)
        self.assertIsNone(data['confirmedEarlyExitRate'])

    def test_client_drop_at_minute_boundary(self):
        evidence = SAMPLE.replace('sent=0 timeout=1', 'sent=1 timeout=0').replace('120.5000', '121.0000')
        evidence = evidence.replace('back_cs=4 previous=2 current=4', 'back_cs=0 previous=0 current=0')
        evidence = evidence.replace('5950', '6000').replace('4940', '4990')
        evidence = evidence.replace('short=0,1,0 bins=1,0', 'short=0,0,0 bins=0,1')
        self.assertEqual(verify(evidence)['serverDrops']['under60sByStage'], [0, 0, 0])

    def test_callback_reversal_and_split_window(self):
        # A player spawn ahead of the next server sample does not break frame time.
        proof = SAMPLE.replace('back_cs=4 previous=2 current=4', 'back_cs=1 previous=4 current=2')
        self.assertFalse(verify(proof)['coverageLost'])
        # A valid player duration cannot compensate for a mistimed stop command.
        with self.assertRaises(ValueError):
            verify(proof.replace('t=121.2000', 't=121.1873'))

    def test_wrong_aggregate_cannot_hide_behind_valid_witness(self):
        for old, new in (('first_spawn=1017', 'first_spawn=1015'), ('to_drop=5950', 'to_drop=5940'),
                         ('reason=2', 'reason=1'), ('reason=2', 'reason=3'), ('spectated=0', 'spectated=1'),
                         ('saw_gate=0', 'saw_gate=1'), ('window_cs=11900', 'window_cs=11898')):
            with self.subTest(field=old), self.assertRaises(ValueError):
                verify(SAMPLE.replace(old, new))

    def test_seal_before_spawn_remains_unknown(self):
        data = reader['summarize'](INTERRUPTED)
        self.assertTrue(data['coverageLost'])
        self.assertIsNone(data['meanSecondsToSpawn'])
        self.assertEqual(data['observedSeconds'], 1.11)
        self.assertEqual(data['serverDrops']['count'], 0)
        for evidence in (OPEN + INTERRUPTED + CONTINUE, OPEN + CONTINUE + INTERRUPTED,
                         OPEN + 'VISITS_LOSS cause=2\n' + CONTINUE + REPORT,
                         OPEN + INTERRUPTED + CONTINUE + REPORT):
            with self.assertRaises(ValueError):
                verify(evidence)

    def test_witness_and_window_must_agree(self):
        for old, new in (('t=71.1700', 't=71.2000'), ('t=61.0000', 't=62.0000'),
                         ('t=120.5000', 't=120.0000'), ('t=2.2000', 't=2.1800'),
                         ('team=4940', 'team=1000'), ('drop=1', 'drop=0'),
                         ('stages=0,1,0', 'stages=1,0,0'), ('timeout=1\n', 'timeout=0\n'),
                         ('sent=0', 'sent=1'), ('timeout=12', 'timeout=15'),
                         ('active=0', 'active=1'), ('max_cs=20', 'max_cs=101'),
                         ('back_cs=4', 'back_cs=0'), ('current=4', 'current=8'),
                         ('samples=1189', 'samples=2'), ('lag=1', 'lag=3'), ('lead=0', 'lead=3')):
            with self.subTest(field=old), self.assertRaises(ValueError):
                verify(SAMPLE.replace(old, new))

    def test_missing_extra_or_untrusted_input(self):
        for evidence in (SAMPLE + REPORT, SAMPLE + 'name=example', SAMPLE.replace('WITNESS_IN', 'WITNESS_OUT'),
                         OPEN + REPORT, SAMPLE[:-10], SAMPLE.replace('t=61.0000', 't=61.0000 id=1'),
                         SAMPLE + 'x' * 2049, SAMPLE.replace('IN', '\u0406N')):
            with self.assertRaises(ValueError):
                verify(evidence)


if __name__ == '__main__':
    unittest.main()
