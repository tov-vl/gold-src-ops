"""Offline review of a private Dust2 timeout after a consumed invitation."""
import argparse
from datetime import datetime, UTC
import hashlib
import json
from pathlib import Path
import re
import runpy
import uuid

wire = runpy.run_path(str(Path(__file__).with_name('review_a2s.py')))
require = wire['require']
SECOND = 1_000_000_000


def event_record(directory):
    require(directory.is_dir() and not directory.is_symlink(), 'missing event directory')
    files = directory.iterdir()
    path = next(files, None)
    require(path is not None and next(files, None) is None, 'expected exactly one event')
    require(path.is_file() and not path.is_symlink(), 'unexpected spool entry')
    with path.open('rb') as stream:
        raw = stream.read(4097)
    require(0 < len(raw) <= 4096, 'invalid size')
    record = json.loads(raw.decode('ascii'), object_pairs_hook=wire['unique'])
    require(isinstance(record, dict) and set(record) == {'spoolVersion', 'recordId', 'event'}
            and type(record['spoolVersion']) is int and record['spoolVersion'] == 1, 'bad envelope')
    key = uuid.UUID(path.stem)
    require(key.version == 4 and str(key) == record['recordId'] and path.name == str(key) + '.json',
            'wrong record identity')
    event = record['event']
    require(isinstance(event, dict) and set(event) == {'type', 'map', 'players', 'bots', 'occurredAtUtc'}
            and event['type'] == 'round.ended' and event['map'] == 'de_dust2'
            and type(event['players']) is type(event['bots']) is int
            and (event['players'], event['bots']) == (1, 0), 'wrong event')
    utc = event['occurredAtUtc']
    require(re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z', utc), 'invalid UTC')
    stamp = datetime.strptime(utc, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=UTC)
    return path.name, hashlib.sha256(raw).hexdigest(), int(stamp.timestamp())


def check_log(lines, name, digest, stamp):
    # The observer flushes the spool and the post-hook independently.
    # Both must fall inside the same ordinary connection.
    markers = ('[GoldSrcOps] enabled=', 'B54_GATE ', 'B63_MATCH ', 'PRACTICE_START ',
               'PRACTICE_END ', 'B40_NORMAL_VERIFIED', 'B63_DEPART', 'B64_EMPTY ',
               'B63_REJOIN ', 'B63_ORDINARY ', 'B63_REFUSED ', 'B40_CLOSED ')
    status = r'\[GoldSrcOps\] enabled=1 pending={0} max_pending=1000 emitted={0} failed=0 ignored=[0-9]+'
    zero = status.format(0)
    expected = [
        zero, 'B54_GATE BEFORE blocked=0 hooks=5',
        'B63_MATCH approved=1 same_account=1 new_connection=1',
        zero, 'B54_GATE MENU blocked=0 hooks=5', 'PRACTICE_START cycle=1',
        zero, 'B54_GATE ACTIVE blocked=1 hooks=5', 'PRACTICE_END cycle=1 reason=down',
        zero, 'B54_GATE NORMAL blocked=0 hooks=5', 'B40_NORMAL_VERIFIED',
        'B63_DEPART', 'B64_EMPTY prior=1', 'B63_REJOIN same_account=1 new_connection=1 same_map=1',
        'B63_ORDINARY kind=4 stable=4', zero, 'B54_GATE REFUSAL4 blocked=0 hooks=5',
        'B63_REFUSED reason=consumed authorized=1 spawned=1 scoring=1 bots=0',
        'B63_DEPART', 'B64_EMPTY prior=2', status.format(1), 'B54_GATE EMPTY blocked=0 hooks=5',
        'B40_CLOSED exit= 0 events= 1',
    ]
    actual = [line for line in lines if line.startswith(markers)]
    require(len(actual) == len(expected), 'wrong lifecycle')
    for pattern, line in zip(expected, actual):
        require(re.fullmatch(pattern, line), 'wrong transition or counters')
    require(lines[-2:] == ['B40_PASS live=1', 'B40_NETWORK_REMOVED'], 'incomplete run')
    start = lines.index('B63_REFUSED reason=consumed authorized=1 spawned=1 scoring=1 bots=0')
    stop = lines.index('B63_DEPART', start)
    payloads = [i for i, line in enumerate(lines) if line.startswith('B70_PAYLOAD')]
    require(payloads and start < payloads[0] < stop and payloads[-1] > lines.index(actual[-1])
            and all(lines[i] == f'B70_PAYLOAD {name} {digest}' for i in payloads), 'payload drift')

    # Empty rounds outside the return window must never explain the event.
    returned = lines.index('B63_REJOIN same_account=1 new_connection=1 same_map=1')
    ordinary = [line for line in lines[returned:stop] if line.startswith('B70_END')]
    require(len(ordinary) == 1 and ordinary[0] in lines[start:stop], 'ambiguous ordinary verdict')
    verdict = re.fullmatch(r'B70_END utc=([0-9]+) t=[0-9]+\.[0-9]+ status=1 event=12 visible=1 '
                           r'timeout=1 gate=0 players=1 bots=0 return=1', ordinary[0])
    require(verdict and 0 <= int(verdict[1]) - stamp <= 1, 'unmatched timeout')
    return int(verdict[1])


def review(root):
    name, digest, stamp = event_record(root / 'live-events')
    verdict = check_log(wire['read'](root / 'live.log'), name, digest, stamp)
    rows = wire['read_samples'](wire['read'](root / 'live.wire'), 'de_dust2')
    wire['probe']['validate_samples'](rows, 'de_dust2')
    # Bracket the full UTC second even when the post-hook crossed a second boundary.
    before = [r for r in rows if r['end'] < stamp * SECOND]
    after = [r for r in rows if r['ns'] >= (verdict + 1) * SECOND]
    require(before and after, 'missing observation')
    first, last = before[-1], after[0]
    require(stamp * SECOND - first['ns'] <= 3 * SECOND and last['ns'] - verdict * SECOND <= 3 * SECOND,
            'stale observation')
    for row in rows[first['seq']:last['seq'] + 1]:
        require('packet' in row and wire['probe']['matches'](row, (1, 0)), 'roster mismatch')
    return dict(map='de_dust2', reason='ROUND_TARGET_SAVED', players=1, bots=0,
                trainingEvents=0, ordinaryEvents=1, skewSeconds=verdict-stamp, sha256=digest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('directory', type=Path)
    try:
        print(json.dumps(review(parser.parse_args().directory), indent=2))
    except (ValueError, KeyError, TypeError, IndexError, OSError, AttributeError, RecursionError):
        parser.error('Invalid or incomplete private evidence.')
