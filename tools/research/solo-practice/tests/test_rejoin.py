"""Exercise the Dust2 telemetry review with synthetic evidence only."""
import hashlib
import json
from pathlib import Path
import runpy
import tempfile
import unittest

review = runpy.run_path(str(Path(__file__).with_name('review_rejoin.py')))['review']
ID = '11111111-2222-4333-8444-555555555555'
STAMP = 1735689600
SECOND = 1_000_000_000
PACKET = b'\xff\xff\xff\xffI\x30fixture\0de_dust2\0cstrike\0game\0\x0a\x00\x01\x20\x00dl\0\0v1\0'
ZERO = '[GoldSrcOps] enabled=1 pending=0 max_pending=1000 emitted=0 failed=0 ignored=0'
END = (f'B70_END utc={STAMP} t=478.4424 status=1 event=12 visible=1 '
       'timeout=1 gate=0 players=1 bots=0 return=1')


def sample(seq):
    start = (STAMP - 2 + seq * 2) * SECOND - SECOND // 4
    return dict(seq=seq, ns=start, end=start + SECOND // 20, packet=PACKET.hex(),
                info=dict(map='de_dust2', app=10, capacity=32, total=1, bots=0, humans=1,
                          sha256=hashlib.sha256(PACKET).hexdigest()),
                players=dict(entries=1, labeled=0))


class RejoinTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / 'live-events' / (ID + '.json')
        self.path.parent.mkdir()
        self.raw = json.dumps(dict(spoolVersion=1, recordId=ID, event=dict(
            type='round.ended', map='de_dust2', players=1, bots=0, occurredAtUtc='2025-01-01T00:00:00Z')))
        self.path.write_bytes(self.raw.encode())
        self.rows = [dict(observer='udp', isolated=True, separate=True), *map(sample, range(3))]
        self.write_rows(self.rows)
        self.payload = f'B70_PAYLOAD {ID}.json {hashlib.sha256(self.raw.encode()).hexdigest()}'
        self.log = '\n'.join([
            ZERO, 'B54_GATE BEFORE blocked=0 hooks=5',
            'B63_MATCH approved=1 same_account=1 new_connection=1',
            ZERO, 'B54_GATE MENU blocked=0 hooks=5', 'PRACTICE_START cycle=1',
            ZERO, 'B54_GATE ACTIVE blocked=1 hooks=5', 'PRACTICE_END cycle=1 reason=down',
            ZERO, 'B54_GATE NORMAL blocked=0 hooks=5', 'B40_NORMAL_VERIFIED', 'B63_DEPART',
            'B64_EMPTY prior=1', 'B63_REJOIN same_account=1 new_connection=1 same_map=1',
            'B63_ORDINARY kind=4 stable=4', ZERO, 'B54_GATE REFUSAL4 blocked=0 hooks=5',
            'B63_REFUSED reason=consumed authorized=1 spawned=1 scoring=1 bots=0',
            self.payload, END, 'B63_DEPART', 'B64_EMPTY prior=2',
            '[GoldSrcOps] enabled=1 pending=1 max_pending=1000 emitted=1 failed=0 ignored=3',
            'B54_GATE EMPTY blocked=0 hooks=5', self.payload, 'B40_CLOSED exit= 0 events= 1',
            self.payload, 'B40_PASS live=1', 'B40_NETWORK_REMOVED'])
        self.write_log(self.log)

    def write_rows(self, rows):
        (self.root / 'live.wire').write_bytes('\n'.join(map(json.dumps, rows)).encode())

    def write_log(self, text):
        (self.root / 'live.log').write_bytes(text.encode())

    def test_exact_record_and_second_boundary(self):
        self.assertEqual(review(self.root)['skewSeconds'], 0)
        self.write_log(self.log.replace(str(STAMP), str(STAMP+1)))
        self.write_rows([self.rows[0], *[dict(r, ns=r['ns']+SECOND//2, end=r['end']+SECOND//2)
                                        for r in self.rows[1:]]])
        self.assertEqual(review(self.root)['skewSeconds'], 1)

    def test_wrong_stage_verdict_or_counters(self):
        for old, new in [
            ('blocked=1', 'blocked=0'), ('reason=consumed', 'reason=other'),
            ('same_account=1', 'same_account=0'), ('gate=0', 'gate=1'),
            ('return=1', 'return=0'), ('bots=0 return', 'bots=1 return'),
            ('visible=1', 'visible=0'), ('event=12', 'event=10'), ('timeout=1', 'timeout=0'),
            (END, ''), (END, END+'\n'+END), (END+'\nB63_DEPART', 'B63_DEPART\n'+END),
            (str(STAMP), str(STAMP-1)), (str(STAMP), str(STAMP+2)),
            ('emitted=1', 'emitted=2'), ('pending=1', 'pending=0'), ('failed=0', 'failed=1'),
            (ZERO+'\nB54_GATE ACTIVE', ZERO.replace('emitted=0', 'emitted=1')+'\nB54_GATE ACTIVE'),
            ('PRACTICE_START', self.payload+'\nPRACTICE_START'), (self.payload, 'B70_PAYLOAD stale'),
            ('B40_NETWORK_REMOVED', '')]:
            with self.subTest(old=old, new=new), self.assertRaises(ValueError):
                self.write_log(self.log.replace(old, new, 1))
                review(self.root)

    def test_invalid_record_even_with_matching_hash(self):
        for old, new in [
            ('"bots": 0', '"bots": false'), ('"players": 1', '"players": 2'),
            ('"bots": 0', '"bots": 0, "bots": 0'), ('"bots": 0', '"bots": 0, "extra": 0'),
            ('de_dust2', 'de_train'), ('round.ended', 'other'), ('00Z', '00+00:00'),
            (ID, ID[::-1]), ('"spoolVersion": 1', '"spoolVersion": true')]:
            data = self.raw.replace(old, new).encode()
            self.path.write_bytes(data)
            self.write_log(self.log.replace(self.payload.split()[-1], hashlib.sha256(data).hexdigest()))
            with self.subTest(old=old, new=new), self.assertRaises(ValueError):
                review(self.root)

    def test_missing_extra_or_changed_record(self):
        extra = self.path.with_name('extra.json')
        extra.write_bytes(self.raw.encode())
        with self.assertRaises(ValueError):
            review(self.root)
        extra.unlink()
        for data in [b'', b'x'*4097, self.raw.encode()+b' ']:
            self.path.write_bytes(data)
            with self.assertRaises(ValueError):
                review(self.root)

    def test_independent_roster_brackets_verdict(self):
        for change in [dict(seq=1), dict(packet='00'), dict(players='timeout'),
                       dict(players=dict(entries=1, labeled=1)), dict(info='timeout'),
                       dict(ns=(STAMP+5)*SECOND, end=(STAMP+6)*SECOND)]:
            self.write_rows(self.rows[:-1]+[dict(self.rows[-1], **change)])
            with self.subTest(change=change), self.assertRaises(ValueError):
                review(self.root)


if __name__ == '__main__':
    unittest.main()
