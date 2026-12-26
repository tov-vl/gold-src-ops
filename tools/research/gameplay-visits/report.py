#!/usr/bin/env python3
"""Read one four-line, closed lab window. Never copy free-form log fields."""
import json
import re
import sys

FIELDS = (
    ('VISITS_V1', 'start_utc window_cs reason entries dropped map stop unknown'),
    ('VISITS_PLAY', 'spawned met spectated saw_gate resumed'),
    ('VISITS_CS', 'observed team gated first_spawn first_peer to_drop'),
    ('VISITS_DROPS', 'stages short bins'),
)
WIDTH = {'stages': 3, 'short': 3, 'bins': 5}
BOUNDS_CS = (0, 6000, 18000, 60000, 180000)
REASONS = {1: 'map', 2: 'stop', 3: 'unknown'}


def require(ok):
    if not ok:
        raise ValueError('Invalid or incomplete visit aggregate')


def parse(text):
    require(len(text) <= 1024 and text.isascii())
    lines = text.replace('\r\n', '\n').removesuffix('\n').split('\n')
    require(len(lines) == len(FIELDS))
    data = {}
    for line, (prefix, keys) in zip(lines, FIELDS, strict=True):
        marker, *fields = line.split(' ')
        require(marker == prefix and len(fields) == len(keys.split()))
        for key, field in zip(keys.split(), fields, strict=True):
            label, _, value = field.partition('=')
            values = value.split(',')
            require(label == key and len(values) == WIDTH.get(key, 1))
            require(all(re.fullmatch('0|[1-9][0-9]{0,9}', v) for v in values))
            nums = [int(v) for v in values]
            data[key] = nums if key in WIDTH else nums[0]
    return data


def summarize(text):
    d = parse(text)
    n, window, drops, bins = d['entries'], d['window_cs'], d['dropped'], d['bins']
    require(0 < d['start_utc'] <= 2147483647 and window <= 8640000 and n <= 65535)
    require(d['reason'] in REASONS and d['map'] + d['stop'] + d['unknown'] + drops == n)
    require((not d['map'] or d['reason'] == 1) and (not d['stop'] or d['reason'] == 2))
    require(d['met'] <= d['spawned'] <= n and d['spectated'] <= n and d['saw_gate'] <= n)
    require(d['resumed'] <= min(d['spawned'], d['saw_gate']))
    # The first opportunity is recorded simultaneously for at least one pair.
    require(d['met'] != 1)
    require(d['first_spawn'] <= d['first_peer'] + (d['spawned'] - d['met']) * window)
    require(d['team'] + d['gated'] <= d['observed'] <= min(32, n) * window)
    require(d['gated'] <= d['saw_gate'] * window)
    for count, duration in (('spawned', 'first_spawn'), ('met', 'first_peer'), ('dropped', 'to_drop')):
        require(d[duration] <= min(d['observed'], d[count] * window))
    require(sum(bins) == sum(d['stages']) == drops and sum(d['short']) == bins[0])
    populations = (n - d['spawned'], d['spawned'] - d['met'], d['met'])
    require(all(short <= count <= total for short, count, total in zip(d['short'], d['stages'], populations)))
    minimum = sum(count * low for count, low in zip(bins, BOUNDS_CS))
    upper = (*BOUNDS_CS[1:], window + 1)
    maximum = sum(count * min(window, high - 1) for count, high in zip(bins, upper))
    require(all(not count or low <= window for count, low in zip(bins, BOUNDS_CS)))
    require(minimum <= d['to_drop'] <= maximum)
    require(d['observed'] - d['to_drop'] <= (n - drops) * window)
    median = next((low / 100 for i, low in enumerate(BOUNDS_CS)
                   if drops and sum(bins[:i + 1]) * 2 >= drops), None)

    def mean(total, count):
        return round(total / (100 * count), 2) if count else None

    return {
        'scope': 'isolated-connections-v1',
        'startUtcSeconds': d['start_utc'], 'windowSeconds': window / 100,
        'end': REASONS[d['reason']], 'coverageLost': bool(d['unknown'] or d['reason'] == 3),
        'connections': n, 'ordinarySpawn': d['spawned'], 'opportunity': d['met'],
        'everSpectator': d['spectated'], 'scoringBlocked': d['saw_gate'], 'spawnAfterBlock': d['resumed'],
        'observedSeconds': d['observed'] / 100, 'teamSeconds': d['team'] / 100,
        'blockedSeconds': d['gated'] / 100,
        'meanSecondsToSpawn': mean(d['first_spawn'], d['spawned']),
        'meanSecondsToOpportunity': mean(d['first_peer'], d['met']),
        'censored': {k: d[k] for k in ('map', 'stop', 'unknown')},
        'serverDrops': {
            'count': drops, 'seconds': d['to_drop'] / 100, 'stages': d['stages'],
            'under60sByStage': d['short'], 'bins': bins, 'medianBinStartSeconds': median,
        },
        'confirmedEarlyExitRate': None,
    }


if __name__ == '__main__':
    try:
        print(json.dumps(summarize(sys.stdin.buffer.read(1025).decode('ascii')), indent=2))
    except ValueError:
        sys.exit('Expected one complete VISITS_V1 aggregate')
