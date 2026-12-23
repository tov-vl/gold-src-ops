#!/usr/bin/env python3
"""Run the adaptive rounds tests inside the pinned, networkless Engine Smoke image."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
PRACTICE = runpy.run_path(str(HERE.parents[1] / 'solo-practice/tests/integration.py'))
require = PRACTICE['require']
CASES = ('baseline', 'ready', 'admin', 'admin-host', 'stop', 'handoff', 'fall')


def exercise(work, image, case):
    mode, level, order = case
    admin = mode in ('admin', 'admin-host')
    script = '/inputs/admin.sh' if admin else '/inputs/integration.sh'
    cmd = [
        'docker', 'run', '--rm', '--pull=never', '--network=none', '--user=1000:1000',
        '--cap-drop=ALL', '--security-opt=no-new-privileges', '--cpus=1', '--memory=1g', '--pids-limit=128',
        '--mount', f'type=bind,source={work},target=/inputs,readonly', '--entrypoint', '/usr/bin/timeout',
        image, '--kill-after=5', '125', 'bash', script, mode, level, order, 'adaptive',
    ]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=160)
    log = result.stdout.decode('utf-8', errors='replace').replace('\r', '')
    try:
        result.check_returncode()
        cold = mode in ('baseline', 'ready')
        require(log.count('ADAPTIVE_READY hooks=5') == (1 if admin or cold else 2), 'Missing active module')
        if admin:
            PRACTICE['unique'](log, 'ADAPTIVE_ADMIN complete=1')
            require(log.count('ADAPTIVE_STEP ') == log.count('ADAPTIVE_COMBAT ') == 5, 'Incomplete admin run')
        else:
            PRACTICE['check'](log, mode, level, False)
            if not cold:
                PRACTICE['unique'](log, 'ADAPTIVE_GATE observed=1')
                require(log.count('ADAPTIVE_RESUME ') == 2, 'Expected elimination and defuse')
                wins = re.findall(r'^ADAPTIVE_WIN event=(\d+)$', log, re.M)
                require(wins == ['8' if level == 'de_train' else '9', '7'], 'Ordinary event order')
                if mode == 'fall':
                    require('ADAPTIVE_SKIP' not in log, 'Unexpected training verdict')
                else:
                    delay = PRACTICE['unique'](log, r'ADAPTIVE_SKIP event=7 delay=(\d+\.\d+)')
                    require(abs(float(delay) - (0.65 if mode == 'stop' else 0.60)) < 0.001,
                            'Training restart delay changed')
    except Exception:
        print('FAILED', *case, flush=True)
        for line in log.splitlines()[-75:]:
            if not line.startswith(('VAULT ', 'EVENT ')):
                print(line[:200])
        raise
    print('PASS', *case, *(s for s in log.splitlines() if s.startswith('ADAPTIVE_')), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('cache', 'steam-client', 'player-storage', 'team-spawns', 'yapb'):
        parser.add_argument('--' + key, type=Path, required=True)
    parser.add_argument('--case', choices=CASES)
    parser.add_argument('--map', choices=PRACTICE['PRACTICE'])
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='round-tests-') as name:
        work = Path(name).resolve()
        image = PRACTICE['inputs'](args, work)
        for source in (HERE.parent / 'goldsrcops_adaptive_rounds.sma', *HERE.glob('*.sma'), *HERE.glob('*.sh')):
            shutil.copyfile(source, work / source.name)
        cases = [(mode, level, order)
                 for mode in CASES if not args.case or args.case == mode
                 for level in PRACTICE['PRACTICE'] if not args.map or args.map == level
                 for order in (PRACTICE['ORDERS'] if mode in ('stop', 'handoff') else ('player',))]
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(lambda case: exercise(work, image, case), cases))
        print('TOTAL', len(cases))


if __name__ == '__main__':
    main()
