"""Cross-check only closed windows and the private fixture's numeric witness lines."""
import json
from pathlib import Path
import re
import runpy
import sys

reader = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'report.py'))


def verify(text, *, trial=False):
    """Two launches. On the second launch the same client continues to Train."""
    require = reader['require']
    require(text.isascii() and len(text) <= 4096)
    lines = iter(text.replace('\r\n', '\n').removesuffix('\n').split('\n'))

    def expect(pattern):
        found = re.fullmatch(pattern, next(lines, ''))
        require(found is not None)
        return found

    def moment(signal, suffix=''):
        match = expect(r'WITNESS_' + signal + r' t=([0-9]{1,6}\.[0-9]{4})' + suffix)
        return float(match[1])

    def roster(level, count):
        expect(f'WITNESS_ROSTER train={level} connected={count} active={count} timeout=12')

    def spawn(number):
        level = '1' if number == 3 else '0'
        enter = moment('IN', ' train=' + level)
        if trial:
            roster(level, 1)
            expect(f'DATA2_AUTH visit={number} validated=1 same=1')
            expect(f'WITNESS_ADMITTED train={level} authorized=1')
        spawned = moment('SPAWN', ' train=' + level)
        require(spawned >= enter)
        ready = spawned
        if trial:
            ready = moment('POSTMAP' if number == 3 else 'READY')
            require(ready >= spawned)
            roster(level, 1)
        return enter, spawned, ready

    def network_timeout(cut, available):
        marker = expect(r'DATA2_TIMEOUT elapsed=([0-9]{1,2}\.[0-9]{3}) rx5=1 tx5=1 at_ms=([1-9][0-9]{12})')
        elapsed, timeout = float(marker[1]), int(marker[2])
        # The relay starts discarding packets after the Train spawn. Compare
        # elapsed monotonic time with wall time and the independent game clock.
        require(11.5 <= elapsed <= 13.5 and abs((timeout - cut) / 1000 - elapsed) < .1)
        require(elapsed <= available + .25)
        return timeout

    def compare(observed, first, dropped, change):
        data = reader['summarize']('\n'.join(next(lines, '') for _ in range(4)))
        require(data['connections'] == data['ordinarySpawn'] == 1 + change)
        require(data['end'] == ('map' if change else 'stop') and not data['coverageLost'])
        require(data['censored'] == dict(map=change, stop=0, unknown=0))
        require(not any(data[key] for key in ('opportunity', 'everSpectator', 'blockedSeconds',
                                               'scoringBlocked', 'spawnAfterBlock')))
        drops = data['serverDrops']
        require(drops['count'] == 1 and drops['stages'] == [0, 1, 0])
        # A centisecond clock can legitimately round across 60 seconds.
        require(drops['under60sByStage'] == [0, int(drops['seconds'] < 60), 0])
        require(data['confirmedEarlyExitRate'] is None)
        # Each interval has two independently rounded endpoints. The spawn mean
        # can also be rounded to the nearest hundredth in the report.
        connections = 1 + change
        require(abs(data['observedSeconds'] - observed) <= .0102 * connections)
        # This client stays on CT from the first spawn to the end of each
        # interval. Team time can start earlier, during the join sequence.
        require(data['observedSeconds'] - data['teamSeconds'] <= (first + .0102) * connections)
        require(abs(data['meanSecondsToSpawn'] - first) <= .0152)
        require(abs(drops['seconds'] - dropped) <= .0102)
        return data

    if trial:
        expect('WITNESS_BOOT train=0')
        roster(0, 0)
    expect('VISITS_STARTED')
    one, first, ready = spawn(1)
    request = moment('LEAVE')
    left = moment('OUT', ' drop=1')
    expect('ENGINE_REASON sent=1 timeout=0')
    if trial:
        roster(0, 0)
        expect('B64_EMPTY prior=1')
    two, second, rejoined = spawn(2)
    boundary = moment('CHANGE')
    require(ready < request <= left < two and left - request <= 2 and rejoined < boundary)
    dust = compare(left - one + boundary - two, (first - one + second - two) / 2, left - one, 1)
    require(boundary - one - .0102 <= dust['windowSeconds'] <= boundary + .0102)
    # This additional disconnect follows the sealed Dust2 window. It must
    # not satisfy the later Train timeout or count as a second Dust2 drop.
    teardown = moment('OUT', ' drop=0')
    require(boundary <= teardown <= boundary + 1)
    if trial:
        expect('WITNESS_BOOT train=1')
    expect('VISITS_STARTED')
    three, third, postmap = spawn(3)
    if trial:
        cut = int(expect(r'DATA2_CUT at_ms=([1-9][0-9]{12})')[1])
    lost = moment('OUT', ' drop=1')
    require(postmap < lost)
    if trial:
        timeout = network_timeout(cut, lost - postmap)
    expect('ENGINE_REASON sent=0 timeout=1')
    if trial:
        # Counts represent thresholds reached (1, 5, 50, 100), not packet totals.
        expect('DATA2_LOSS_IN=[2-4] OUT=[2-4]')
        roster(1, 0)
    train = compare(lost - three, third - three, lost - three, 0)
    if trial:
        expect('B64_EMPTY prior=2')
        start = train['startUtcSeconds']
        # UTC start is truncated to seconds. The observer stops on clock drift.
        require(start + postmap - three - 2 <= cut / 1000)
        require(start + lost - three - 2 <= timeout / 1000 <= start + train['windowSeconds'] + 3)
    # The fixture ends the second window after the final empty-roster
    # check. Allow its five-second budget and the reason flush.
    require(lost - three - .0102 <= train['windowSeconds'] <= lost + 7)
    # Allow for UTC seconds, the observer's drift guard and the bounded
    # map boot. Reject unrelated windows, even with matching totals.
    gap = train['startUtcSeconds'] - dust['startUtcSeconds'] - dust['windowSeconds']
    require(-3 <= gap <= 23)
    require(next(lines, None) is None)
    return dust, train


if __name__ == '__main__':
    if sys.argv[1:] not in ([], ['--trial']):
        sys.exit('Usage: verify_steam.py [--trial]')
    trial = bool(sys.argv[1:])
    try:
        verify(sys.stdin.buffer.read(4097).decode('ascii'), trial=trial)
    except ValueError:
        sys.exit('Incomplete or inconsistent Steam fixture evidence')
    result = {'windows': 2, 'connections': 3, 'clientDrop': 1, 'mapBoundary': 1, 'timeout': 1}
    if trial:
        result.update(verifiedAdmissionMarkers=3, bidirectionalLossMarkers=True)
    print(json.dumps(result))
