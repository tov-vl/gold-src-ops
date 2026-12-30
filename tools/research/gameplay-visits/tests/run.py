#!/usr/bin/env python3
"""Exercise the map-local counters with Engine Smoke's pinned assets, offline."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import tempfile
import uuid
import zipfile

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
PRACTICE = runpy.run_path(str(LAB / 'solo-practice/tests/integration.py'))
# Rehearse the frozen observer manifest even when the practice target advances.
BASELINE = PRACTICE['SUITE']['EngineProfile'](
    version='0.43.0', player_rc=2,
    player_sha256='93f099dda73265e8b42f7c88372fae3de3fa2cfa8c7cf9c68a2e3e3a467939c3',
    revision='20282b500a43b0cf5c45f3309600770497b85d36',
    source_sha256='57f5a69f72b988d06e4bc40946e6a5aff9c025c41f2c82849f21dfce24d76983',
    spawns_version='0.1.0',
    spawns_sha256='b59fcb08d7d634867c494f99c282dc0f61ab8262412bfbbde20c13dcd6cabcea')
require = PRACTICE['require']
summarize = runpy.run_path(str(HERE.parent / 'report.py'))['summarize']
native_names = runpy.run_path(str(LAB.parents[1] / 'ops/gameserver/player_storage_pair.py'))['native_names']
CASES = ('unit', 'stock', 'refuse', 'disabled', 'reuse', 'map', 'loss', 'minute', 'handoff', 'stop',
         'steam-refuse', 'steam-seal', 'gap', 'drift', 'owner', 'late', 'interrupted', 'callback', 'reversal')
FAULTS = {'loss': 5, 'steam-seal': 5, 'reversal': 1, 'gap': 2, 'drift': 4, 'owner': 7, 'interrupted': 2}
PILOT_DENIED = ('pilot-absent', 'pilot-refuse', 'pilot-grant', 'pilot-silent', 'pilot-wait-stop', 'pilot-wait-slot')
SHORT = ('pilot-idle', *PILOT_DENIED, 'pilot-stock', 'pilot-stop', 'pilot-cancel', 'pilot-gap',
         'pilot-loss', 'pilot-profile', 'pilot-owner', 'pilot-map', 'pilot-pair')
LONG = ('pilot-reference', 'pilot-expiry')
PILOT = SHORT + LONG
ROUNDS_ZIP = '889a0fc1d6a5f347f3d525c4715f7fb0bfb70009c6ae0bc7d868bb5a0acb469c'
PYTHON = 'python@sha256:b18b261e1b4974b4f321451ad5251ded85abb22c2b8b262da527dda1d031ab30'


def check_imports(log):
    allowed = set('''register_plugin RegisterHookChain set_fail_state register_srvcmd get_cvar_string
                     get_cvar_num equal cvar_exists get_playersnum server_print get_systime floatround
                     get_gametime floatmul set_task remove_task formatex is_user_connected is_user_bot
                     is_user_hltv get_user_userid get_member_s get_member_game is_user_alive floatcmp'''.split())
    for mode in ('STOCK', 'STEAM', 'PILOT', 'PRACTICE'):
        expected = allowed.copy()
        if mode == 'PILOT':
            expected.update('socket_open socket_is_readable socket_is_writable socket_send socket_recv '
                            'socket_close read_argc arrayset add strlen'.split())
        if mode == 'PRACTICE':
            expected.add('goldsrcops_practice_gate_v1')
        payload = PRACTICE['unique'](log, 'OBSERVER_' + mode + r' ([a-zA-Z0-9+/=]+)')
        imports = native_names(base64.b64decode(payload, validate=True), expected_version='0.1.0')
        require(imports == expected, f'Unexpected {mode} observer native set: {sorted(imports ^ expected)}')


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


def run_engine(cmd, limit):
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=limit + 35)


def paired_run(cmd, work, mode, limit):
    # Only the receiver owns the loopback namespace, with no external interfaces.
    name = 'visit-peer-' + uuid.uuid4().hex
    peer = ['docker', 'run', '--name', name, '--rm', '-i', '--pull=never', '--network=none',
            '--user=1000:1000', '--read-only', '--cap-drop=ALL', '--security-opt=no-new-privileges',
            '--memory=96m', '--pids-limit=16', '--mount', f'type=bind,source={work / "peer"},target=/peer,readonly',
            '--entrypoint', '/usr/bin/timeout', PYTHON, str(limit + 25), 'python', '-IBu', '/peer/pilot-peer.py', mode]
    with subprocess.Popen(peer, stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0) as active:
        require(active.stdout.readline() == b'READY\n', 'Missing isolated receiver')
        cmd[cmd.index('--network=none')] = '--network=container:' + name
        result = run_engine(cmd, limit)
        raw, _ = active.communicate(input=b'1', timeout=45)
        if result.returncode:
            return result, None
        require(active.returncode == 0 and len(raw) <= 2048, 'Receiver failed')
        return result, json.loads(raw)


def check_pilot(mode, lines, report, log):
    before = 'VISITS_PILOT active=0 waiting=0 consumed=0'
    after = 'VISITS_PILOT active=0 waiting=0 consumed=1'
    if mode in ('pilot-idle', 'pilot-reference'):
        require(lines == [before, before] and log.count('DRIVER_AFTER') == 1, 'Default activity')
        return
    denied = mode in PILOT_DENIED
    expected = [before] + ([] if denied else ['VISITS_STARTED'])
    if mode == 'pilot-refuse':
        expected += ['VISITS_REFUSED'] * 3
    if mode == 'pilot-expiry':
        expected += ['VISITS_PILOT active=1 waiting=0 consumed=1']
        require(log.index('DRIVER_BEFORE') < log.index('VISITS_SENT') < log.index('DRIVER_UNCHANGED'),
                'Missing control across automatic stop')
    accepted = mode in ('pilot-stock', 'pilot-stop', 'pilot-pair', 'pilot-map', 'pilot-expiry')
    expected += ['VISITS_SENT' if accepted else 'VISITS_DISCARDED']
    expected += [before] if mode == 'pilot-map' else ['VISITS_REFUSED', after]
    require(lines == expected, 'Unexpected pilot state or data in console')
    if not denied and mode not in ('pilot-stock', 'pilot-map'):
        require(log.count('DRIVER_AFTER') == log.count('DRIVER_CLEARED') == 1, 'Unsafe stop')
    if not accepted:
        require(report is None, 'Discarded pilot data')
        return
    require(report['scope'] == 'ordinary-connections-one-map-v1' and not report['coverageLost']
            and report['confirmedEarlyExitRate'] is None, 'Wrong pilot scope')
    if mode == 'pilot-stock':
        require(report['connections'] == report['ordinarySpawn'] == report['serverDrops']['count'] == 0,
                'Synthetic bot counted')
        return
    if mode == 'pilot-pair':
        require(report['connections'] == 3 and report['everSpectator'] == report['serverDrops']['count'] == 1
                and report['ordinarySpawn'] == report['opportunity'] == report['censored']['stop'] == 2
                and report['meanSecondsToOpportunity'] > report['meanSecondsToSpawn']
                and log.count('DRIVER_OPPONENT') == 1, 'Wrong opponent window')
        return
    expected_end = 'map' if mode == 'pilot-map' else 'stop'
    require(report['connections'] == 2 and report['ordinarySpawn'] == report['everSpectator'] == 1
            and not report['opportunity'] and report['teamSeconds'] > 0
            and report['serverDrops']['under60sByStage'] == [1, 0, 0]
            and report['serverDrops']['count'] == report['censored'][expected_end] == 1
            and report['end'] == expected_end, 'Wrong pilot censoring')
    if mode == 'pilot-expiry':
        require(897 <= report['windowSeconds'] <= 900, 'Wrong pilot expiry')


def check_timeouts(log, level):
    events = [PRACTICE['check_event'](log, level, f'clock{i}', synthetic_players=1) for i in range(5)]
    require(len({name for name, _, _ in events}) == 5, 'Duplicate game event')
    times = sorted(stamp for _, stamp, _ in events)
    gaps = [int((b - a).total_seconds()) for a, b in zip(times, times[1:])]
    require(all(158 <= gap <= 162 for gap in gaps), 'Unexpected ordinary round timing')
    return {'ordinaryRoundEnds': len(times), 'players': 1, 'bots': 1, 'gapsSeconds': gaps}


def exercise(work, image, mode, level):
    practice = mode in ('handoff', 'stop')
    script = '/inputs/integration.sh' if practice else '/inputs/visits-runtime.sh'
    limit = 950 if mode in LONG else 125 if practice or mode in ('minute', 'late') else 45
    cmd = [
        'docker', 'run', '--rm', '--pull=never', '--network=none', '--user=1000:1000',
        '--cap-drop=ALL', '--security-opt=no-new-privileges', '--cpus=1', '--memory=1g', '--pids-limit=128',
        '--mount', f'type=bind,source={work},target=/inputs,readonly', '--entrypoint', '/usr/bin/timeout',
        image, '--kill-after=5', str(limit),
        'bash', script, mode, level, 'player', 'visits',
    ]
    if mode in PILOT and mode not in ('pilot-idle', 'pilot-reference', 'pilot-absent', 'pilot-refuse'):
        result, report = paired_run(cmd, work, mode, limit)
    else:
        result, report = run_engine(cmd, limit), None
    log = result.stdout.decode('utf-8', errors='replace').replace('\r', '')
    try:
        result.check_returncode()
        require(not re.search(r'Run time error|Native error|Host_Error|FATAL ERROR|bad load|load fails|'
                              r': (?:error|warning) \d+', log, re.I), 'Engine error')
        if practice:
            PRACTICE['check'](log, mode, level, False, baseline=BASELINE)
            PRACTICE['unique'](log, 'ADAPTIVE_GATE observed=1')
            require(log.count('ADAPTIVE_RESUME ') == 2, 'Missing elimination or defuse')
        else:
            require(log.count('ADAPTIVE_READY hooks=5') == (2 if mode in ('map', 'pilot-map') else 1),
                    'Missing adaptive rounds')
            PRACTICE['check_storage'](log, False, False)
        lines = [line for line in log.splitlines() if line.startswith('VISITS_')]
        fault = None
        if mode in PILOT:
            check_pilot(mode, lines, report, log)
        elif mode == 'unit':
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
    row = {'case': mode, 'map': level, 'report': report, 'lossCode': fault}
    if mode in LONG:
        row['gameEvents'] = check_timeouts(log, level)
    if mode in PILOT and 'DRIVER_AFTER' in log:
        before = PRACTICE['unique'](log, r'DRIVER_BEFORE weapons=(-?\d+) mp5=1')
        after = PRACTICE['unique'](log, r'DRIVER_UNCHANGED weapons=(-?\d+) mp5=1')
        respawn = PRACTICE['unique'](log, r'DRIVER_RESPAWN alive=1 same=1 ct=1 spawns=1 weapons=(-?\d+) mp5=([01])')
        require(before == after and int(before) & (1 << 19), 'Control weapon changed')
        row['control'] = {'alive': True, 'sameTeam': True, 'sameConnection': True, 'respawns': 1,
                          'mp5AtStop': True, 'healthAndScoreUnchanged': True, 'moneyUnchanged': True,
                          'afterRespawn': {'mask': int(respawn[0]), 'mp5': bool(int(respawn[1]))}}
    print('PASS', mode, level, flush=True)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('cache', 'steam-client', 'player-storage', 'team-spawns', 'yapb'):
        parser.add_argument('--' + key, type=Path, required=True)
    cases = parser.add_mutually_exclusive_group()
    cases.add_argument('--case', choices=CASES + PILOT, action='append')
    cases.add_argument('--pilot', action='store_true', help='Run the short single-window checks')
    cases.add_argument('--pilot-long', action='store_true', help='Compare two isolated 15-minute windows')
    parser.add_argument('--output', type=Path, help='New file for sanitized fixture results')
    args = parser.parse_args()
    modes = LONG if args.pilot_long else SHORT if args.pilot else args.case or CASES
    results = []
    with tempfile.TemporaryDirectory(prefix='visits-') as name:
        work = Path(name).resolve()
        image = PRACTICE['inputs'](args, work, baseline=BASELINE)
        if any(case in PILOT for case in modes):
            (work / 'peer').mkdir()
            for path in (HERE.parent / 'pilot.py', HERE.parent / 'report.py', HERE / 'pilot-peer.py'):
                shutil.copyfile(path, work / 'peer' / path.name)
            archive = args.cache / 'adaptive-rounds-v0.1.0-rc.1.zip'
            require(hashlib.sha256(archive.read_bytes()).hexdigest() == ROUNDS_ZIP, 'Unpinned Adaptive Rounds')
            with zipfile.ZipFile(archive) as pair:
                plugin = 'goldsrcops_adaptive_rounds.amxx'
                (work / plugin).write_bytes(pair.read(plugin))
        rounds = LAB / 'adaptive-rounds'
        for path in (rounds / 'goldsrcops_adaptive_rounds.sma', rounds / 'tests/round-test.sma',
                     rounds / 'tests/adaptive.sh', HERE.parent / 'goldsrcops_visits.sma',
                     HERE.parent / 'visit-counters.inc', HERE.parent / 'visit-pilot.inc',
                     HERE / 'visits-runtime.sh', HERE / 'pilot-runtime.sh', HERE / 'steam-witness.sma',
                     *HERE.glob('visit-*.sma')):
            shutil.copyfile(path, work / path.name)
        if args.pilot_long:
            # Separate servers, clocks and queues. Only the read-only fixture inputs are shared.
            with ThreadPoolExecutor(max_workers=2) as pool:
                runs = [pool.submit(exercise, work, image, mode, 'de_dust2') for mode in LONG]
                results = [run.result() for run in runs]
            require(results[0]['control'] == results[1]['control'], 'Expiry changed play')
            baseline, observed = (r['gameEvents']['gapsSeconds'] for r in results)
            require(all(abs(a - b) <= 2 for a, b in zip(baseline, observed, strict=True)), 'Round timing changed')
        for mode in (() if args.pilot_long else modes):
            dust = ('late', 'interrupted', 'pilot-idle', 'pilot-stop', 'pilot-gap', *LONG)
            maps = PRACTICE['PRACTICE'] if mode in ('stop', 'handoff', 'pilot-pair') else [
                'de_dust2' if mode.startswith('steam-') or mode in dust else 'de_train']
            for level in maps:
                results.append(exercise(work, image, mode, level))
    if args.pilot:
        controls = {r['case']: r['control'] for r in results if 'control' in r}
        require(controls['pilot-idle'] == controls['pilot-stop'], 'Loadout differs from inactive control')
    if args.output:
        with args.output.open('x', encoding='utf-8') as out:
            json.dump({'source': 'isolated-synthetic', 'results': results}, out, indent=2)
            out.write('\n')


if __name__ == '__main__':
    main()
