"""Independent, paced UDP observations of a private practice server.

The observer receives no roster events. Join its samples to the controller's
UTC nanosecond markers offline, after both processes have exited.
"""
import hashlib
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path
import socket
import struct
import time

HEADER = b'\xff' * 4
INFO = HEADER + b'TSource Engine Query\0'
PLAYER = HEADER + b'U'
PERIOD_NS = 2_000_000_000
WINDOW_NS = 2 * PERIOD_NS
TIMEOUT = .35
PRIVATE = tuple(map(IPv4Network, ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16')))
ROSTERS = {'idle': (0, 0), 'drill': (2, 1), 'ordinary': (1, 0), 'empty': (0, 0)}


class Invalid(ValueError):
    """Fixed diagnostic strings only. Never include player names."""


def require(condition, reason):
    if not condition:
        raise Invalid(reason)


def exchange(sock, request):
    require(request in (INFO, PLAYER), 'unexpected request')
    sock.send(request if request == INFO else PLAYER + HEADER)
    reply = sock.recv(4096)
    challenged = reply.startswith(HEADER + b'A')
    if challenged:
        require(len(reply) == 9, 'bad challenge')
        sock.send(request + reply[5:])
        reply = sock.recv(4096)
    kind = b'I' if request == INFO else b'D'
    require(reply.startswith(HEADER + kind), 'unexpected response')
    return reply, challenged


def info(packet, name, level):
    require(packet.startswith(HEADER + b'I\x30'), 'not protocol 48')
    fields = packet[6:].split(b'\0', 4)
    require(len(fields) == 5 and fields[:3] == [name, level.encode('ascii'), b'cstrike'],
            'unexpected server')
    tail = fields[-1]
    require(len(tail) >= 11 and b'\0' in tail[9:], 'short server info')
    app, total, cap, bots, kind, system = struct.unpack_from('<H5B', tail)
    require((app, cap, kind, system) == (10, 32, ord('d'), ord('l')) and bots <= total <= cap,
            'unexpected server counters')
    return dict(total=total, bots=bots, humans=total-bots, capacity=cap, map=level, app=app)


def players(packet):
    require(packet.startswith(HEADER + b'D') and len(packet) >= 6 and packet[5] <= 32,
            'bad player list')
    pos = 6
    labels = 0
    for _ in range(packet[5]):
        end = packet.find(b'\0', pos + 1)
        require(end >= 0 and end + 9 <= len(packet), 'short player record')
        labels += packet.startswith(b'[BOT]', pos + 1, end)
        pos = end + 9  # terminator, score and duration
    require(pos == len(packet), 'trailing player data')
    return dict(entries=packet[5], labeled=labels)


def sample(sock, name, level, seq, retain_info=False):
    row = dict(seq=seq, ns=time.time_ns())
    for key, query in (('info', INFO), ('players', PLAYER)):
        try:
            packet, challenge = exchange(sock, query)
        except socket.timeout:
            row[key] = 'timeout'
            continue
        if key == 'info':
            decoded = info(packet, name, level)
            if retain_info:
                row['packet'] = packet.hex()
        else:
            decoded = players(packet)
        row[key] = dict(**decoded, challenge=challenge, sha256=hashlib.sha256(packet).hexdigest())
    row['end'] = time.time_ns()
    return row


def paced(read, count):
    require(type(count) is int and 1 <= count <= 300, 'invalid sample limit')
    for seq in range(count):
        start = time.monotonic_ns()
        yield read(seq)
        if seq + 1 < count:
            remaining = start + PERIOD_NS - time.monotonic_ns()
            if remaining > 0:
                time.sleep(remaining / 1e9)


def observe(address, name, level, count, *, retain_info=False):
    """Run only on the internal Linux bridge. No DNS, port scan or host mounts."""
    ip = IPv4Address(address)
    require(any(ip in network for network in PRIVATE), 'expected private bridge peer')
    require(level in ('de_train', 'de_dust2') and isinstance(name, bytes) and name, 'invalid identity')
    routes = Path('/proc/net/route').read_text().splitlines()[1:]
    require(routes and all(row.split()[1] != '00000000' for row in routes), 'default route')
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.connect((str(ip), 27025))
        require(sock.getsockname()[0] != str(ip), 'observer must be a different host')
        sock.settimeout(TIMEOUT)
        yield from paced(lambda seq: sample(sock, name, level, seq, retain_info), count)


def matches(row, roster):
    total, bots = roster
    details, listing = row['info'], row['players']
    if not isinstance(details, dict) or not isinstance(listing, dict):
        return False
    values = (details['total'], details['bots'], details['humans'], details['capacity'],
              listing['entries'], listing['labeled'])
    return (all(type(v) is int for v in values)
            and values == (total, bots, total-bots, 32, total, bots))


def validate_samples(rows, level):
    require(level in ('de_train', 'de_dust2'), 'bad map')
    for i, row in enumerate(rows):
        require(type(row['seq']) is int and row['seq'] == i, 'missing or repeated sample')
        require(type(row['ns']) is int and type(row['end']) is int and row['ns'] < row['end'],
                'bad timestamps')
        if i:
            previous = rows[i-1]
            require(previous['end'] <= row['ns'] and row['ns']-previous['ns'] >= PERIOD_NS-5_000_000,
                    'overlapping or accelerated samples')
        if row['info'] != 'timeout':
            require(row['info']['map'] == level and row['info']['app'] == 10, 'wrong identity')


def assess(rows, markers, level):
    """Use a separate empty control or the three ordered live phase markers."""
    validate_samples(rows, level)
    require(tuple(markers) in (('idle',), ('drill', 'ordinary', 'empty')), 'bad phase order')
    anchors = list(markers.values())
    require(all(type(t) is int and t > 0 for t in anchors)
            and all(a < b for a, b in zip(anchors, anchors[1:])), 'bad anchors')
    result = {}
    for i, (phase, start) in enumerate(markers.items()):
        stop = min(start + WINDOW_NS, anchors[i+1]) if i+1 < len(anchors) else start + WINDOW_NS
        hits = [r for r in rows if start <= r['ns'] and r['end'] < stop
                and matches(r, ROSTERS[phase])]
        confirmed = any(b['seq'] == a['seq'] + 1 for a, b in zip(hits, hits[1:]))
        result[phase] = dict(confirmed=confirmed, samples=[r['seq'] for r in hits],
                             delayMs=[round((r['end']-start)/1e6, 1) for r in hits])
    return result
