#!/usr/bin/env python3
"""Check the real operator CLI with synthetic counts on a disposable Linux PTY."""
import argparse
import os
from pathlib import Path
import pty
import runpy
import select
import socket
import subprocess
import sys
import time

SCRIPT = Path(__file__).resolve().parents[1] / 'pilot.py'
pilot = runpy.run_path(str(SCRIPT))
require = pilot['require']
CMD = [sys.executable, '-IB', str(SCRIPT)]


def until(master, marker):
    seen = b''
    deadline = time.monotonic() + 6
    while marker not in seen:
        left = deadline - time.monotonic()
        require(left > 0 and select.select([master], [], [], left)[0])
        block = os.read(master, 2048)
        require(block and len(seen) + len(block) <= 4096)
        seen += block
    return seen


def exercise(mode):
    master, slave = pty.openpty()
    try:
        with subprocess.Popen(CMD, stdin=slave, stdout=slave, stderr=slave,
                              env={**os.environ, 'TERM': 'xterm'}) as child:
            try:
                until(master, b'Ctrl+C discards.')
                with socket.create_connection(pilot['ENDPOINT'], timeout=3) as sender:
                    require(sender.recv(2) == b'A')
                    data = (f'VISITS_V1 start_utc={int(time.time())} window_cs=0 reason=2 entries=0 '
                            'dropped=0 map=0 stop=0 unknown=0\n'
                            'VISITS_PLAY spawned=0 met=0 spectated=0 saw_gate=0 resumed=0\n'
                            'VISITS_CS observed=0 team=0 gated=0 first_spawn=0 first_peer=0 to_drop=0\n'
                            'VISITS_DROPS stages=0,0,0 short=0,0,0 bins=0,0,0,0,0\n').encode()
                    sender.sendall(data[:36])
                    sender.sendall(data[36:])
                screen = until(master, b'15 minutes.')
                require(b'\x1b[?1049h' in screen and b'Connections 0' in screen and b'Mean wait n/a' in screen)
                started = time.monotonic()
                if mode == 'enter':
                    os.write(master, b'\n')
                elif mode == 'interrupt':
                    child.terminate()
                status = child.wait(timeout=906 if mode == 'expiry' else 5)
                elapsed = time.monotonic() - started
                require(status == (1 if mode == 'interrupt' else 0))
                require(b'\x1b[2J\x1b[H\x1b[?1049l' in until(master, b'\x1b[?1049l'))
                if mode == 'expiry':
                    require(899 <= elapsed <= 905)
                print(f'PASS terminal {mode} elapsed={elapsed:.2f}s', flush=True)
            finally:
                if child.poll() is None:
                    child.kill()
    finally:
        os.close(slave)
        os.close(master)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expiry', action='store_true', help='Also observe the full 15-minute timeout')
    options = parser.parse_args()
    require([name for _, name in socket.if_nameindex()] == ['lo'])
    blocked = subprocess.run(CMD, capture_output=True, timeout=5)
    require(blocked.returncode != 0 and not blocked.stdout and b'private' in blocked.stderr)
    print('PASS terminal redirected', flush=True)
    exercise('enter')
    exercise('interrupt')
    if options.expiry:
        exercise('expiry')
