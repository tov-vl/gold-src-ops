"""Offline contract checks. The reader accepts only the aggregate, never engine logs."""
from pathlib import Path
import runpy
import unittest

summarize = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'report.py'))['summarize']
SAMPLE = """VISITS_V1 start_utc=1700000000 window_cs=12000 reason=1 entries=3 dropped=2 map=1 stop=0 unknown=0
VISITS_PLAY spawned=2 met=2 spectated=1 saw_gate=1 resumed=1
VISITS_CS observed=14000 team=8000 gated=1000 first_spawn=1300 first_peer=3200 to_drop=9200
VISITS_DROPS stages=1,0,1 short=1,0,0 bins=1,1,0,0,0
"""


class ReportTest(unittest.TestCase):
    def test_preflight_only_does_not_invent_visits(self):
        text = """VISITS_V1 start_utc=1700000000 window_cs=4273 reason=2 entries=0 dropped=0 map=0 stop=0 unknown=0
VISITS_PLAY spawned=0 met=0 spectated=0 saw_gate=0 resumed=0
VISITS_CS observed=0 team=0 gated=0 first_spawn=0 first_peer=0 to_drop=0
VISITS_DROPS stages=0,0,0 short=0,0,0 bins=0,0,0,0,0
"""
        row = summarize(text)
        self.assertEqual(row['windowSeconds'], 42.73)
        self.assertFalse(row['coverageLost'])
        self.assertEqual(row['end'], 'stop')
        for key in ('connections', 'ordinarySpawn', 'opportunity', 'observedSeconds', 'teamSeconds'):
            self.assertEqual(row[key], 0)
        self.assertEqual(row['serverDrops']['count'], 0)
        self.assertIsNone(row['serverDrops']['medianBinStartSeconds'])
        for key in ('meanSecondsToSpawn', 'meanSecondsToOpportunity', 'confirmedEarlyExitRate'):
            self.assertIsNone(row[key])
        with self.assertRaises(ValueError):
            summarize(text.replace('spawned=0', 'spawned=1'))

    def test_denominators(self):
        row = summarize(SAMPLE)
        self.assertEqual(row['censored'], dict(map=1, stop=0, unknown=0))
        self.assertEqual(row['meanSecondsToSpawn'], 6.5)
        self.assertEqual(row['meanSecondsToOpportunity'], 16)
        self.assertEqual(row['serverDrops']['count'], 2)
        self.assertEqual(row['serverDrops']['medianBinStartSeconds'], 0)
        self.assertIsNone(row['confirmedEarlyExitRate'])

    def test_no_observed_exit(self):
        text = SAMPLE.replace('dropped=2 map=1', 'dropped=0 map=3').replace('to_drop=9200', 'to_drop=0')
        text = text.split('stages=')[0] + 'stages=0,0,0 short=0,0,0 bins=0,0,0,0,0'
        self.assertIsNone(summarize(text)['serverDrops']['medianBinStartSeconds'])

    def test_unknown_window(self):
        text = SAMPLE.replace('reason=1', 'reason=3').replace('map=1 stop=0 unknown=0', 'map=0 stop=0 unknown=1')
        self.assertTrue(summarize(text)['coverageLost'])

    def test_solo_connection_has_no_opportunity_time(self):
        text = SAMPLE.replace('met=2', 'met=0').replace('first_peer=3200', 'first_peer=0')
        row = summarize(text.replace('stages=1,0,1', 'stages=1,1,0'))
        self.assertIsNone(row['meanSecondsToOpportunity'])

    def test_right_edge_of_each_duration_bin(self):
        for duration, band in ((0, 0), (5999, 0), (6000, 1), (17999, 1), (18000, 2),
                               (59999, 2), (60000, 3), (179999, 3), (180000, 4), (8640000, 4)):
            bins = ','.join(str(int(i == band)) for i in range(5))
            text = (f'VISITS_V1 start_utc=1 window_cs={duration} reason=2 entries=1 dropped=1 map=0 stop=0 unknown=0\n'
                    'VISITS_PLAY spawned=0 met=0 spectated=0 saw_gate=0 resumed=0\n'
                    f'VISITS_CS observed={duration} team=0 gated=0 first_spawn=0 first_peer=0 to_drop={duration}\n'
                    f'VISITS_DROPS stages=1,0,0 short={int(duration < 6000)},0,0 bins={bins}')
            row = summarize(text.replace('\n', '\r\n'))
            self.assertEqual(row['serverDrops']['medianBinStartSeconds'], (0, 60, 180, 600, 1800)[band])
            self.assertIsNone(row['meanSecondsToSpawn'])

    def test_reject_partial_or_unexpected_output(self):
        for text in (SAMPLE + SAMPLE, SAMPLE.split('VISITS_DROPS')[0], SAMPLE + 'name=example',
                     SAMPLE.replace('stop=0', 'stop=0 extra=1'), SAMPLE.replace('map=1', 'stop=1'),
                     SAMPLE.replace('unknown=0', 'unknown=-1'), SAMPLE.replace('gated=1000', 'gated=0x1'),
                     SAMPLE.replace('stages=1,0,1', 'stages=1,0,1,0'), SAMPLE.replace('entries=3', 'entries=03'),
                     SAMPLE.replace('\n', '\x0b'), 'x' * 1025):
            with self.subTest(sample=text[:24]), self.assertRaises(ValueError):
                summarize(text)

    def test_reject_impossible_totals(self):
        for old, new in (('reason=1', 'reason=2'), ('reason=1', 'reason=4'),
                         ('dropped=2', 'dropped=3'), ('map=1', 'map=0'), ('met=2', 'met=3'),
                         ('met=2', 'met=1'), ('first_peer=3200', 'first_peer=1299'),
                         ('spectated=1', 'spectated=4'), ('saw_gate=1', 'saw_gate=0'),
                         ('resumed=1', 'resumed=2'), ('team=8000', 'team=13500'),
                         ('observed=14000', 'observed=36001'), ('first_spawn=1300', 'first_spawn=15000'),
                         ('to_drop=9200', 'to_drop=5999'), ('short=1,0,0', 'short=0,1,0'),
                         ('bins=1,1', 'bins=0,2'), ('bins=1,1,0', 'bins=1,0,1'),
                         ('stages=1,0,1', 'stages=2,0,0')):
            with self.subTest(field=old), self.assertRaises(ValueError):
                summarize(SAMPLE.replace(old, new))


if __name__ == '__main__':
    unittest.main()
