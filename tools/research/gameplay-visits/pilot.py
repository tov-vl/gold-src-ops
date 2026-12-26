#!/usr/bin/env python3
"""One local, operator-attended observation. Never read or retain server logs."""
from datetime import datetime, timezone
from pathlib import Path
import runpy
import select
import socket
import sys
import time

reader = runpy.run_path(str(Path(__file__).with_name('report.py')))
require = reader['require']
ENDPOINT = ('127.0.0.1', 39743)
ARM_SECONDS = 60
WINDOW_SECONDS = 900
DISPLAY_SECONDS = 900
MAX_BYTES = 767


def validate(raw, armed, elapsed, closed):
    """Only one recent complete ordinary window from this connection."""
    require(len(raw) <= MAX_BYTES and raw.endswith(b'\n') and b'\r' not in raw)
    row = reader['summarize'](raw.decode('ascii'))
    duration = row['windowSeconds']
    require(0 <= elapsed <= WINDOW_SECONDS + 4 and 0 <= duration <= WINDOW_SECONDS)
    require(0 <= closed - armed <= WINDOW_SECONDS + 4 and abs(closed - armed - elapsed) <= 2)
    require(int(armed) <= row['startUtcSeconds'] <= min(int(closed), int(armed) + 3))
    require(abs(closed - row['startUtcSeconds'] - duration) <= 4)
    require(not row['coverageLost'] and not row['scoringBlocked'])
    require(not row['blockedSeconds'] and not row['spawnAfterBlock'])
    row['scope'] = 'ordinary-connections-one-map-v1'
    return row


def receive(listener):
    """Grant once. No payload before close, no retry after a broken window."""
    listener.settimeout(ARM_SECONDS)
    conn, peer = listener.accept()
    with conn:
        listener.close()
        require(peer[0] == ENDPOINT[0])
        armed, start = time.time(), time.monotonic()
        conn.settimeout(1)
        conn.sendall(b'A')
        data = bytearray()
        while True:
            left = WINDOW_SECONDS + 4 - (time.monotonic() - start)
            require(left > 0)
            conn.settimeout(left)
            block = conn.recv(MAX_BYTES + 1 - len(data))
            if not block:
                break
            data.extend(block)
            require(len(data) <= MAX_BYTES)
    return validate(bytes(data), armed, time.monotonic() - start, time.time())


def listen():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind(ENDPOINT)
        sock.listen(1)
        return sock
    except BaseException:
        sock.close()
        raise


def view(row):
    """Render only the operator fields, even if the lab report grows later."""
    drops, cut = row['serverDrops'], row['censored']
    stamp = datetime.fromtimestamp(row['startUtcSeconds'], timezone.utc)

    def seconds(value):
        return 'n/a' if value is None else f'{value:.2f} s'

    def counts(values):
        return ' / '.join(str(v) for v in values)

    return '\n'.join((
        f"One map | {stamp:%Y-%m-%d %H:%M:%S} UTC | {seconds(row['windowSeconds'])} | {row['end']}",
        f"Connections {row['connections']}   Ever spectator {row['everSpectator']}",
        f"Ordinary spawn {row['ordinarySpawn']}   Mean wait {seconds(row['meanSecondsToSpawn'])}",
        f"Opponent available {row['opportunity']}   Mean wait {seconds(row['meanSecondsToOpportunity'])}",
        f"Presence {seconds(row['observedSeconds'])}   On team {seconds(row['teamSeconds'])}",
        f"Still present at stop {cut['stop']}   Map transition {cut['map']}",
        f"Server drops {drops['count']}   Occupied until drop {seconds(drops['seconds'])}",
        'Seconds to slot release   <60 / <180 / <600 / <1800 / >=1800',
        f"Disjoint buckets          {counts(drops['bins'])}",
        'Stage                     before spawn / alone / with opponent',
        f"All drops                 {counts(drops['stages'])}",
        f"Drops under 60 s          {counts(drops['under60sByStage'])}",
        'Voluntary exits, unique players and returns are unknown.',
    ))


def display(row, terminal, screen):
    """Use a private alternate screen. Enter or expiry clears it and ends the process."""
    deadline = time.monotonic() + DISPLAY_SECONDS
    try:
        screen.write('\x1b[?1049h\x1b[2J\x1b[H')
        screen.write(view(row) + '\n')
        screen.write('Enter clears this view. Maximum display time is 15 minutes.\n')
        screen.flush()
        remaining = deadline - time.monotonic()
        if remaining > 0 and select.select([terminal], [], [], remaining)[0]:
            terminal.readline(1)
    finally:
        screen.write('\x1b[2J\x1b[H\x1b[?1049l')
        screen.flush()


def main():
    import os
    import resource
    import signal

    def stop(*_):
        raise KeyboardInterrupt

    if (len(sys.argv) != 1 or not sys.flags.isolated or not sys.flags.dont_write_bytecode
            or not all(f.isatty() for f in (sys.stdin, sys.stdout, sys.stderr))
            or os.environ.get('TERM', 'dumb') in ('', 'dumb')):
        sys.exit('Use python3 -IB pilot.py in a private, unrecorded Linux terminal.')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    for sig in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, stop)
    try:
        with listen() as listener:
            print('Ready for goldsrcops_visits_pilot for 60 seconds. Ctrl+C discards.', flush=True)
            row = receive(listener)
        display(row, sys.stdin, sys.stdout)
    except (OSError, ValueError, KeyboardInterrupt):
        sys.exit('Observation unavailable or discarded. Do not count this window.')


if __name__ == '__main__':
    main()
