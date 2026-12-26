"""Reconcile one closed LAN visit against the independent numeric witness."""
import json
from pathlib import Path
import re
import runpy
import sys

reader = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'report.py'))
TIME = r'([0-9]{1,6}\.[0-9]{4})'
EMPTY = 'WITNESS_ROSTER train=0 connected=0 active=0 timeout=12'


def verify(text):
    """Only numeric markers in capture order. No client identity or raw engine log."""
    require = reader['require']
    require(text.isascii() and len(text) <= 2048)
    lines = iter(text.replace('\r\n', '\n').removesuffix('\n').split('\n'))

    def expect(pattern):
        found = re.fullmatch(pattern, next(lines, ''))
        require(found is not None)
        return found

    expect('WITNESS_BOOT train=0')
    expect(EMPTY)
    start = float(expect('WITNESS_START t=' + TIME)[1])
    expect('VISITS_STARTED')
    enter = float(expect('WITNESS_IN t=' + TIME + ' train=0')[1])
    spawn = float(expect('WITNESS_SPAWN t=' + TIME + ' train=0')[1])
    left = float(expect('WITNESS_OUT t=' + TIME + ' drop=1')[1])
    reason = expect('ENGINE_REASON sent=([01]) timeout=([01])')
    require(reason[1] != reason[2])
    expect(EMPTY)
    raw = expect(r'WITNESS_RAW back_cs=(0|[1-9][0-9]{0,6}) previous=([0-5]) current=([0-6])')
    if int(raw[1]):
        require(int(raw[2]) > 0 and int(raw[3]) >= 2)
    else:
        require(raw[2] == raw[3] == '0')
    clock = expect('WITNESS_CLOCK t=' + TIME +
                   r' samples=([1-9][0-9]{0,6}) max_cs=([1-9][0-9]{0,2}) lag=([0-2]) lead=([0-2])')
    end, samples, gap = float(clock[1]), int(clock[2]), int(clock[3])
    require(start <= enter <= spawn < left <= end <= left + 7)
    # Each complete sample gap must fit the ceiling and the recorded worst gap.
    # The final partial interval is bounded by the observer's own one-second guard.
    span_cs = (end - start) * 100
    require(gap <= 100 and max(samples, gap) <= span_cs + 1.02)
    require(span_cs <= samples * gap + 100 + 1.02)
    data = reader['summarize']('\n'.join(next(lines, '') for _ in range(4)))
    require(next(lines, None) is None)
    require(data['end'] == 'stop' and not data['coverageLost'])
    require(data['connections'] == data['ordinarySpawn'] == 1)
    require(not any(data[key] for key in ('opportunity', 'everSpectator', 'blockedSeconds',
                                           'scoringBlocked', 'spawnAfterBlock')))
    drops = data['serverDrops']
    require(drops['count'] == 1 and drops['stages'] == [0, 1, 0])
    require(drops['seconds'] == data['observedSeconds'] and data['confirmedEarlyExitRate'] is None)
    # Two endpoints rounded to centiseconds vs four decimal places in the witness.
    require(abs(data['windowSeconds'] - (end - start)) <= .0102)
    require(abs(data['observedSeconds'] - (left - enter)) <= .0102)
    require(abs(data['meanSecondsToSpawn'] - (spawn - enter)) <= .0102)
    require(data['teamSeconds'] >= left - spawn - .0102)
    return data


if __name__ == '__main__':
    try:
        print(json.dumps(verify(sys.stdin.buffer.read(2049).decode('ascii')), indent=2))
    except ValueError:
        sys.exit('Incomplete or inconsistent LAN visit evidence')
