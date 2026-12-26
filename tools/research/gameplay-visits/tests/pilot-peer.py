"""Isolated receiving peer for synthetic cases only. The image has no external network."""
import json
from pathlib import Path
import runpy
import socket
import sys
import time

pilot = runpy.run_path(str(Path(__file__).with_name('pilot.py')))


def require(ok, label):
    if not ok:
        raise ValueError(label)


mode = sys.argv[1]
require([name for _, name in socket.if_nameindex()] == ['lo'], 'Unexpected interface')
with pilot['listen']() as listener:
    print('READY', flush=True)
    if mode in ('pilot-stock', 'pilot-stop', 'pilot-pair', 'pilot-map', 'pilot-expiry'):
        report = pilot['receive'](listener)
    else:
        listener.settimeout(35)
        conn, _ = listener.accept()
        with conn:
            connected = time.monotonic()
            conn.settimeout(4 if mode == 'pilot-loss' else 12)
            if mode not in ('pilot-silent', 'pilot-wait-stop', 'pilot-wait-slot'):
                conn.sendall(b'X' if mode == 'pilot-grant' else b'A')
            if mode == 'pilot-loss':
                try:
                    conn.recv(1)
                except TimeoutError:
                    pass
                else:
                    raise ValueError('Data or premature close before receiver loss')
            else:
                require(conn.recv(1) == b'', 'Discarded window sent data')
                elapsed = time.monotonic() - connected
                if mode in ('pilot-wait-stop', 'pilot-wait-slot'):
                    require(elapsed < 2, 'Stop or occupied slot during handshake waited for timeout')
                if mode == 'pilot-silent':
                    require(1.5 <= elapsed <= 4, 'Wrong handshake deadline')
        report = None
print(json.dumps(report), flush=True)
# Keep the loopback namespace alive until the game has verified normal play.
sys.stdin.buffer.read(1)
