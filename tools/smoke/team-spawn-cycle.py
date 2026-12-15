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
FAILURE = re.compile(r'Run time error|Load fails|bad load|ML_NOTFOUND|Host_Error|FATAL ERROR|errors=[1-9]')


def markers(level):
    original, target = CAPACITY[level]
    registration = ('TEAM_SPAWNS skipped' if original == target else
                    f'TEAM_SPAWNS map={level} original={original} per_team={target} added={2 * (target - original)}')
    return [registration,
            f'SPAWN_CYCLE map={level} n=32 ct=16 t=16 alive=32 joined=32 moved=32 deaths=0 solid=0 '
            f'rounds=1 dllCT={target} dllT={target} freeze=5']


def validate(text, levels):
    if FAILURE.search(text):
        raise ValueError('Engine or plugin error')
    observed = [line.strip() for line in text.splitlines()
                if line.strip().startswith(('TEAM_SPAWNS ', 'SPAWN_CYCLE '))]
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
                    print(*evidence[-2:], sep='\n', flush=True)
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
