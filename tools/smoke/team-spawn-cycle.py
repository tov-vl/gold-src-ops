#!/usr/bin/env python3
"""Exercise the five-map rotation inside a prepared offline Engine Smoke container."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

# (original, expected) positions per team. Include the return to the first map.
CAPACITY = {'de_dust2': (20, 20), 'de_inferno': (16, 21), 'de_nuke': (10, 24),
            'de_train': (12, 21), 'cs_office': (10, 21)}
ROTATION = (*CAPACITY, 'de_dust2')
# Reviewed integer layout. Each LF-terminated row is side (CT=0, T=1),
# one-based index, x, y, z, yaw, in BSP then registration order per side.
LAYOUT = {
    'de_dust2': '74df06abb446d242986afeee176f898b7a479d1efc5d561611f140c304727a91',
    'de_inferno': '782a749da38d17ceee369505aa7aa540166c6a5870cb069657cbfbdbb7687215',
    'de_nuke': 'b1e0ddb14d7818b4a1561bbbf4ae3c8babe533e5eead1b7f6c82dda5fba61c2a',
    'de_train': 'd47b7a5881cf785834a1f7da3a9317946813530a326e179500863bb6d6dfa1a4',
    'cs_office': '3b0644d17cce1d6ac9b90dcd25b8acf1c51ebeb73471ed4b760b6c7b8dcb20ab',
}
FAILURE = re.compile(r'Run time error|Load fails|bad load|ML_NOTFOUND|Host_Error|FATAL ERROR|errors=[1-9]')


def markers(level):
    original, target = CAPACITY[level]
    return [f'TEAM_SPAWNS map={level} original={original} per_team={target} added={2 * (target - original)}',
            f'SPAWN_LAYOUT map={level} sha256={LAYOUT[level]}',
            f'SPAWN_CYCLE map={level} n=32 ct=16 t=16 alive=32 joined=32 moved=32 deaths=0 solid=0 '
            f'rounds=1 dllCT={target} dllT={target} freeze=5']


def validate(text, levels):
    if FAILURE.search(text):
        raise ValueError('Engine or plugin error')
    observed = [line.strip() for line in text.splitlines()
                if line.strip().startswith(('TEAM_SPAWNS ', 'SPAWN_LAYOUT ', 'SPAWN_CYCLE '))]
    if observed != [item for level in levels for item in markers(level)]:
        raise ValueError(f'Unexpected registration or player state at {levels[-1]}')
    return observed


def maps():
    return {name: hashlib.sha256(Path(f'cstrike/maps/{name}.bsp').read_bytes()).hexdigest()
            for name in CAPACITY}


def run():
    if (Path.cwd() != Path('/tmp/server') or os.geteuid() == 0
            or {p.name for p in Path('/sys/class/net').iterdir()} != {'lo'}):
        raise RuntimeError('Run as an unprivileged user in the disposable offline lab')
    before = maps()
    command = ['./hlds_linux', '-norestart', '-nobreakpad', '-insecure', '-game', 'cstrike',
               '-console', '-strictportbind', '+ip', '127.0.0.1', '-port', '27025',
               '+servercfgfile', 'server.cfg', '+maxplayers', '32', '+map', ROTATION[0]]
    with tempfile.TemporaryDirectory() as work:
        log = Path(work) / 'console.log'
        with log.open('wb') as output:
            process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=output, stderr=subprocess.STDOUT)

            def send(line):
                process.stdin.write((line + '\n').encode('ascii'))
                process.stdin.flush()

            def wait_for(marker, count, budget):
                deadline = time.monotonic() + budget
                while time.monotonic() < deadline:
                    if process.poll() is not None or log.stat().st_size > 16_000_000:
                        raise RuntimeError('Unexpected server exit or console size')
                    text = log.read_text(errors='replace')
                    if FAILURE.search(text):
                        raise RuntimeError('Engine or plugin error')
                    if text.count(marker) >= count:
                        return text
                    time.sleep(0.1)
                raise TimeoutError(f'Missing {marker} at {ROTATION[count - 1]}')

            try:
                for index, level in enumerate(ROTATION, start=1):
                    if index > 1:
                        send('changelevel ' + level)
                    wait_for('Executing AMX Mod X Configuration File', index, 18)
                    send('goldsrcops_maps_status')
                    wait_for('MAP_MENU_STATUS version=0.2.0 enabled=1 cycle_ready=1', index, 5)
                    send('lab_spawn_cycle')
                    text = wait_for('SPAWN_CYCLE map=', index, 19)
                    evidence = validate(text, ROTATION[:index])
                    print(*evidence[-3:], sep='\n', flush=True)
                send('quit')
                if process.wait(timeout=10) != 0:
                    raise RuntimeError('Server did not exit cleanly')
                validate(log.read_text(errors='replace'), ROTATION)
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=5)
                process.stdin.close()
    if maps() != before or any(Path('cstrike/addons/amxmodx/logs').glob('error_*.log')):
        raise RuntimeError('Map drift or AMXX error report')
    print('TEAM_SPAWN_CYCLE_OK')


if __name__ == '__main__':
    run()
