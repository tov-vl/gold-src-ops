#!/usr/bin/env python3
"""Exercise the map-local counters with Engine Smoke's pinned assets, offline."""
import argparse
import base64
import json
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
PRACTICE = runpy.run_path(str(LAB / 'solo-practice/tests/integration.py'))
require = PRACTICE['require']
summarize = runpy.run_path(str(HERE.parent / 'report.py'))['summarize']
native_names = runpy.run_path(str(LAB.parents[1] / 'ops/gameserver/player_storage_pair.py'))['native_names']
CASES = ('unit', 'stock', 'refuse', 'disabled', 'reuse', 'map', 'loss', 'minute', 'handoff', 'stop',
         'steam-refuse', 'steam-seal', 'gap', 'drift', 'owner', 'late', 'interrupted', 'callback', 'reversal')
FAULTS = {'loss': 5, 'steam-seal': 5, 'reversal': 1, 'gap': 2, 'drift': 4, 'owner': 7, 'interrupted': 2}


def check_imports(log):
    allowed = set('''register_plugin RegisterHookChain set_fail_state register_srvcmd get_cvar_string
                     get_cvar_num equal cvar_exists get_playersnum server_print get_systime floatround
                     get_gametime floatmul set_task remove_task formatex is_user_connected is_user_bot
                     is_user_hltv get_user_userid get_member_s get_member_game is_user_alive floatcmp'''.split())
    for mode in ('STOCK', 'STEAM', 'PRACTICE'):
        if mode == 'PRACTICE':
            allowed.add('goldsrcops_practice_gate_v1')
        payload = PRACTICE['unique'](log, 'OBSERVER_' + mode + r' ([a-zA-Z0-9+/=]+)')
        imports = native_names(base64.b64decode(payload, validate=True), expected_version='0.1.0')
        require(imports == allowed, f'Unexpected {mode} observer native set: {sorted(imports ^ allowed)}')


def verify(mode, report):
    if mode == 'steam-seal':
        require(report['coverageLost'] and report['end'] == 'unknown'
                and report['connections'] == 0, 'Private fixture gate loss')
        return
    require(report['coverageLost'] == (mode in FAULTS), 'Coverage status')
    expected_end = 'unknown' if mode in FAULTS else {'map': 'map'}.get(mode, 'stop')
    require(report['end'] == expected_end, 'Wrong reason')
    drops = report['serverDrops']
    if mode in ('late', 'interrupted'):
        require(report['connections'] == 1 and not report['opportunity'], 'Delayed join roster')
        if mode == 'late':
            require(report['windowSeconds'] >= 68 and report['ordinarySpawn'] == 1
                    and 10 <= report['meanSecondsToSpawn'] < 11
                    and 10 <= report['observedSeconds'] < 12 and 0 < report['teamSeconds'] < 1
                    and drops['stages'] == drops['under60sByStage'] == [0, 1, 0],
                    'Miscounted menu wait, idle time or delayed spawn')
        else:
            require(report['censored']['unknown'] == 1 and 0 < report['observedSeconds'] < 2
                    and report['meanSecondsToSpawn'] is None and not report['ordinarySpawn']
                    and not report['teamSeconds'] and not drops['count'],
                    'Credited a spawn or drop after coverage loss')
        return
    if mode == 'stock':
        require(report['connections'] == 0 and not report['observedSeconds'], 'Bot counted')
        return
    require(report['connections'] == 2 and report['teamSeconds'] > 0, 'Wrong roster')
    if mode in ('handoff', 'stop'):
        gated = 2 if mode == 'handoff' else 1
        require(report['scoringBlocked'] == report['spawnAfterBlock'] == gated
                and report['blockedSeconds'] > 0, 'Wrong gate observation')
        require(report['ordinarySpawn'] == report['opportunity'] == report['censored']['stop'] == 2
                and report['meanSecondsToOpportunity'] > report['meanSecondsToSpawn'], 'Ordinary play')
        return
    require(report['everSpectator'] == report['ordinarySpawn'] == 1 and not report['opportunity']
            and not report['scoringBlocked'], 'Slot reuse or spectator attribution')
    require(drops['under60sByStage'] == [1, 0, 0], 'Only the spectator should have a short drop')
    if mode == 'minute':
        require(drops['stages'] == [1, 1, 0] and drops['bins'] == [1, 1, 0, 0, 0]
                and 61 <= report['teamSeconds'] < 65, 'Long connection timing')
    else:
        require(drops['count'] == report['censored'][expected_end] == 1, 'Incomplete connection counted')


def exercise(work, image, mode, level):
    practice = mode in ('handoff', 'stop')
    script = '/inputs/integration.sh' if practice else '/inputs/visits-runtime.sh'
    cmd = [
        'docker', 'run', '--rm', '--pull=never', '--network=none', '--user=1000:1000',
        '--cap-drop=ALL', '--security-opt=no-new-privileges', '--cpus=1', '--memory=1g', '--pids-limit=128',
        '--mount', f'type=bind,source={work},target=/inputs,readonly', '--entrypoint', '/usr/bin/timeout',
        image, '--kill-after=5', '125' if practice or mode in ('minute', 'late') else '45',
        'bash', script, mode, level, 'player', 'visits',
    ]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=160)
    log = result.stdout.decode('utf-8', errors='replace').replace('\r', '')
    try:
        result.check_returncode()
        require(not re.search(r'Run time error|Native error|Host_Error|FATAL ERROR|bad load|load fails|'
                              r': (?:error|warning) \d+', log, re.I), 'Engine error')
        if practice:
            PRACTICE['check'](log, mode, level, False)
            PRACTICE['unique'](log, 'ADAPTIVE_GATE observed=1')
            require(log.count('ADAPTIVE_RESUME ') == 2, 'Missing elimination or defuse')
        else:
            require(log.count('ADAPTIVE_READY hooks=5') == (2 if mode == 'map' else 1), 'Missing adaptive rounds')
            PRACTICE['check_storage'](log, False, False)
        lines = [line for line in log.splitlines() if line.startswith('VISITS_')]
        report = None
        fault = None
        if mode == 'unit':
            require(lines == ['VISITS_TEST checks=71'], 'Incomplete counter suite')
            check_imports(log)
        elif mode in ('refuse', 'disabled', 'steam-refuse'):
            require(lines == ['VISITS_REFUSED'], 'Unrestricted start')
        else:
            require(lines and lines[0] == 'VISITS_STARTED', 'Missing begin')
            if mode == 'callback':
                require(log.count('DRIVER_CALLBACK preserved=1') == 1, 'Missing command clock test')
            if mode in FAULTS:
                require(lines[1:2] == [f'VISITS_LOSS cause={FAULTS[mode]}'], 'Unexpected loss diagnostic')
                fault = int(lines.pop(1).split('=')[1])
            require(lines[5:] == (['VISITS_REFUSED'] if mode in ('reuse', 'stock') else []), 'Extra output')
            report = summarize('\n'.join(lines[1:5]))
            verify(mode, report)
    except Exception:
        for line in log.splitlines()[-60:]:
            if not line.startswith(('VAULT ', 'EVENT ', 'OBSERVER_')):
                print(line[:200])
        raise
    print('PASS', mode, level, flush=True)
    return {'case': mode, 'map': level, 'report': report, 'lossCode': fault}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('cache', 'steam-client', 'player-storage', 'team-spawns', 'yapb'):
        parser.add_argument('--' + key, type=Path, required=True)
    parser.add_argument('--case', choices=CASES, action='append')
    parser.add_argument('--output', type=Path, help='New file for sanitized fixture results')
    args = parser.parse_args()
    results = []
    with tempfile.TemporaryDirectory(prefix='visits-') as name:
        work = Path(name).resolve()
        image = PRACTICE['inputs'](args, work)
        rounds = LAB / 'adaptive-rounds'
        for path in (rounds / 'goldsrcops_adaptive_rounds.sma', rounds / 'tests/round-test.sma',
                     rounds / 'tests/adaptive.sh', HERE.parent / 'goldsrcops_visits.sma',
                     HERE.parent / 'visit-counters.inc', HERE / 'visits-runtime.sh', HERE / 'steam-witness.sma',
                     *HERE.glob('visit-*.sma')):
            shutil.copyfile(path, work / path.name)
        for mode in args.case or CASES:
            maps = PRACTICE['PRACTICE'] if mode in ('stop', 'handoff') else [
                'de_dust2' if mode.startswith('steam-') or mode in ('late', 'interrupted') else 'de_train']
            for level in maps:
                results.append(exercise(work, image, mode, level))
    if args.output:
        with args.output.open('x', encoding='utf-8') as out:
            json.dump({'source': 'isolated-synthetic', 'results': results}, out, indent=2)
            out.write('\n')


if __name__ == '__main__':
    main()
