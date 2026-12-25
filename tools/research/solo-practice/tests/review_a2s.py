"""Replay a private UDP capture against independently timed roster changes."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy

probe = runpy.run_path(str(Path(__file__).with_name('isolated_a2s.py')))
require = probe['require']


def unique(items):
    result = dict(items)
    require(len(items) == len(result), 'duplicate field')
    return result


def validate_info(row, level):
    details = row['info']
    if details == 'timeout':
        require('packet' not in row, 'packet on timeout')
        return
    total, bots = details['total'], details['bots']
    require(type(total) is int and type(bots) is int and 0 <= bots <= total <= 32
            and details['capacity'] == 32 and type(details['humans']) is int
            and details['humans'] == total - bots, 'bad counters')
    if 'packet' in row:
        packet = bytes.fromhex(row['packet'])
        require(hashlib.sha256(packet).hexdigest() == details['sha256'], 'packet digest')
        # The observer already pins the private hostname. Do not copy it to the report.
        name = packet[6:].split(b'\0', 1)[0]
        decoded = probe['info'](packet, name, level)
        require(name and all(details[k] == v for k, v in decoded.items()), 'packet counters')


def read_samples(lines, level):
    require(2 < len(lines) <= 301, 'bad observation count')
    header, *rows = [json.loads(line, object_pairs_hook=unique) for line in lines]
    require(header == dict(observer='udp', isolated=True, separate=True)
            and header['isolated'] is True and header['separate'] is True, 'missing observer')
    for row in rows:
        for key in ('info', 'players'):
            value = row[key]
            require(value == 'timeout' or isinstance(value, dict), 'bad packet result')
        validate_info(row, level)
        if row['players'] != 'timeout':
            listing = row['players']
            require(type(listing['entries']) is int and type(listing['labeled']) is int
                    and 0 <= listing['labeled'] <= listing['entries'] <= 32, 'bad listing')
    return rows


def review(lines, controller, level, mode):
    require(mode in ('control', 'live'), 'unknown mode')
    rows = read_samples(lines, level)
    require(controller[-2:] == ['B40_PASS live=' + str(int(mode == 'live')), 'B40_NETWORK_REMOVED'],
            'incomplete run')
    ordered = ['SEALED internal=1 ports=0 peers=2', 'ISOLATED_NS', 'QUERIES_NS']
    if mode == 'live':
        ordered.insert(0, 'B40_STEAM approved=1 entered=1')
    pos = -1
    stamps = []
    for key in ordered:
        indexes = [i for i, line in enumerate(controller)
                   if line == key or (key.endswith('_NS') and line.startswith(key + ' '))]
        require(len(indexes) == 1 and indexes[0] > pos, 'missing or unordered isolation evidence')
        pos = indexes[0]
        if key.endswith('_NS'):
            _, timestamp = controller[pos].split()
            stamps.append(int(timestamp))
    isolated, opened = stamps
    snapshots = [tuple(map(int, line.split()[1:])) for line in controller if line.startswith('ROSTER_NS ')]
    roster_positions = [i for i, line in enumerate(controller) if line.startswith('ROSTER_NS ')]
    phases = ('drill', 'ordinary', 'empty') if mode == 'live' else ('idle',)
    expected = [(0, 0)] + [probe['ROSTERS'][key] for key in phases]
    require([s[1:] for s in snapshots] == expected, 'wrong controller sequence')
    require(roster_positions[0] < pos < roster_positions[1], 'wrong roster marker order')
    require(0 < snapshots[0][0] < isolated < opened < snapshots[1][0], 'bad isolation times')
    before = [r for r in rows if r['end'] < isolated]
    require(before and all(r['info'] == r['players'] == 'timeout' for r in before),
            'missing negative control')
    require(all(r['end'] >= opened or r['info'] == r['players'] == 'timeout' for r in rows),
            'response before query activation')
    anchors = {key: s[0] for key, s in zip(phases, snapshots[1:])}
    if mode == 'control':
        # The control remains empty from query activation to the second check.
        require(snapshots[1][0] >= opened + probe['WINDOW_NS'], 'short control')
        anchors['idle'] = opened
    results = probe['assess'](rows, anchors, level)
    if mode == 'live':
        # Steam admission precedes isolation. The first independently observable
        # single visitor window starts when the query handler becomes active.
        stop = min(opened + probe['WINDOW_NS'], anchors['drill'])
        singles = [r for r in rows if opened <= r['ns'] and r['end'] < stop
                   and probe['matches'](r, (1, 0))]
        admission = dict(confirmed=any(b['seq'] == a['seq'] + 1 for a, b in zip(singles, singles[1:])),
                         samples=[r['seq'] for r in singles],
                         delayMs=[round((r['end']-opened)/1e6, 1) for r in singles])
        results = {'admitted': admission, **results}
    active = [r for r in rows if r['ns'] >= opened]
    crossing = [r['seq'] for r in rows if r['ns'] < opened <= r['end']]
    incomplete = [r['seq'] for r in active if 'timeout' in (r['info'], r['players'])]
    inconsistent = [r['seq'] for r in active if r['seq'] not in incomplete and
                    not probe['matches'](r, (r['info']['total'], r['info']['bots']))]
    return dict(confirmed=all(r['confirmed'] for r in results.values()), phases=results,
                beforeActivation=len(before), afterActivation=len(active),
                acrossActivation=crossing, incomplete=incomplete, inconsistent=inconsistent)


def read(path):
    with path.open('rb') as stream:
        raw = stream.read(2_000_001)
    require(len(raw) <= 2_000_000, 'oversize evidence')
    return raw.decode('utf-8-sig').splitlines()


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('mode', choices=('control', 'live'))
    parser.add_argument('level', choices=('de_train', 'de_dust2'))
    parser.add_argument('wire', type=Path)
    parser.add_argument('controller', type=Path)
    args = parser.parse_args()
    try:
        result = review(read(args.wire), read(args.controller), args.level, args.mode)
    except (ValueError, KeyError, TypeError, IndexError, OSError, AttributeError, RecursionError):
        parser.error('Invalid or incomplete private evidence.')
    print(json.dumps(result, indent=2))
    return 0 if result['confirmed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
