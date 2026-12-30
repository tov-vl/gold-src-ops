#!/usr/bin/env python3
"""Exercise private builds against the real GameDLL and a fresh, synthetic nVault pair."""
import argparse
import base64
from contextlib import closing
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import sqlite3
import struct
import subprocess
import sys
import tarfile
import tempfile
from unittest.mock import patch
import uuid
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
AGENT = ROOT / 'src/GoldSrcOps.GameEventAgent/bin/Debug/net10.0/GoldSrcOps.GameEventAgent.dll'
SUITE = runpy.run_path(str(HERE / 'run.py'))
RECOVERY = ROOT / 'tools' / 'player-data-recovery'
BUNDLE = runpy.run_path(str(RECOVERY / 'check.py'))['bundle']
# Use the independent offline reader, not the plugin's own lookup function.
with patch.dict(sys.modules, bundle=BUNDLE):
    records = runpy.run_path(str(RECOVERY / 'load.py'))['records']

YAPB = '8c095ac89b9b2ccc70a66a71d608e1a570b5268c57c6083ced8c06161533a4b1'
BASELINE = SUITE['BASELINE']
MAPS = ('de_dust2', 'de_inferno', 'de_nuke', 'de_train', 'cs_office')
PRACTICE = ('de_train', 'de_dust2')
ORDERS = ('player', 'events')
CASES = ('baseline', 'private', 'ready', 'off', 'no-graph', 'no-dictionary', 'old-producer',
         'partial', 'stop', 'handoff', 'fall')
STAMP = 1700000000
ALPHA, BRAVO = (b'v1:STEAM_0:1:989898', b'v1:STEAM_0:1:989899')
SEED = (
    {ALPHA: b'1 24 6', BRAVO: b'1 24 5'},
    {ALPHA: b'1 1 0 0', BRAVO: b'1 2 0 0', b'streak:' + ALPHA: b'1 2', b'streak:' + BRAVO: b'1 1',
     b'name:' + ALPHA: b'1 Alpha', b'name:' + BRAVO: b'1 Bravo'},
)


def require(ok, label):
    if not ok:
        raise ValueError(label)


def seed(path, rows):
    data = bytearray(struct.pack('<IHI', 0x6E564C54, 0x0200, len(rows)))
    for key, value in rows.items():
        data.extend(struct.pack('<IBH', STAMP, len(key), len(value)) + key + value)
    path.write_bytes(data)


def inputs(args, work, *, baseline=BASELINE):
    verify = SUITE['ENGINE']['verify']
    verify(args.yapb, YAPB)
    verify(args.team_spawns, baseline.spawns_sha256)
    lock, _ = SUITE['stage_engine'](args.cache, args.steam_client, work, args.player_storage, baseline=baseline)
    with zipfile.ZipFile(args.player_storage) as pair:
        for name in ('plugins/goldsrcops_weapon_selection.amxx', 'configs/plugins/goldsrcops-weapon-selection.cfg'):
            (work / Path(name).name).write_bytes(pair.read('pair/cstrike/addons/amxmodx/' + name))
    with zipfile.ZipFile(args.team_spawns) as spawns:
        name = 'goldsrcops_team_spawns.amxx'
        (work / name).write_bytes(spawns.read(name))
    for path in (HERE / 'stage.sh', HERE / 'console.sh', HERE / 'integration.sh', HERE / 'rollback.sh', HERE / 'integration-player.sma',
                 ROOT / 'samples/amxmodx-game-event-producer/goldsrcops_game_events.sma',
                 ROOT / 'samples/amxmodx-map-menu/goldsrcops_map_menu.sma',
                 ROOT / 'samples/amxmodx-map-menu/goldsrcops-map-menu.txt',
                 ROOT / 'ops/gameserver/fast-reentry-loadout-v1.cfg',
                 *(HERE.parent / 'integration').glob('practice-*.inc')):
        shutil.copyfile(path, work / path.name)
    for name, rows in zip(BUNDLE.STEMS, SEED, strict=True):
        seed(work / (name + '.vault'), rows)
    # Copy only regular files from the pinned YaPB bundle, without archive permissions.
    with tarfile.open(args.yapb, 'r:xz') as archive:
        for item in archive:
            require(item.name.startswith('addons/yapb/') and '..' not in Path(item.name).parts
                    and (item.isfile() or item.isdir()), 'Unexpected bot asset')
            if item.isfile():
                target = work / item.name
                require(target.resolve().is_relative_to(work / 'addons/yapb'), 'Unexpected bot path')
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.extractfile(item).read())
    cfg = work / 'addons/yapb/conf/yapb.cfg'
    text = cfg.read_text(encoding='utf-8')
    values = dict(quota=0, join_team='t', name_prefix='[BOT]', radio_mode=0, chat=0, show_latency=0,
                  show_avatars=0, display_welcome_text=0, graph_analyze_auto_start=0, graph_analyze_auto_save=0,
                  ignore_cvars_on_changelevel='', graph_url='', graph_url_upload='')
    for key, value in values.items():
        text, changes = re.subn(r'(?m)^yb_' + key + r' .*$', f'yb_{key} "{value}"', text)
        require(changes == 1, 'Unexpected bot configuration')
    cfg.write_text(text, encoding='utf-8', newline='\n')
    return lock['images']['engine']['reference']


def unique(text, pattern):
    hits = re.findall('^' + pattern + '$', text, re.M)
    require(len(hits) == 1, 'Missing or repeated proof: ' + pattern[:70])
    return hits[0]


def check_storage(log, normal, choice, rollback=False):
    for stem, original in zip(BUNDLE.STEMS, SEED, strict=True):
        content = unique(log, 'VAULT ' + re.escape(stem) + r' ([a-zA-Z0-9+/=]{1,2048})')
        rows = list(records(base64.b64decode(content, validate=True)))
        found = {key: (stamp, value) for stamp, key, value in rows}
        require(len(found) == len(rows), 'Duplicate vault key')
        if rollback:
            after = unique(log, 'RESTORED ' + re.escape(stem) + r' ([a-zA-Z0-9+/=]{1,2048})')
            require(sorted(records(base64.b64decode(after, validate=True))) == sorted(rows),
                    'Rollback changed player records or timestamps')
        expected = dict(original)
        if stem == BUNDLE.STEMS[0]:
            if normal:
                expected.update({ALPHA: b'1 25 6', BRAVO: b'1 24 6'})
        else:
            if normal:
                expected[b'streak:' + ALPHA] = b'1 3'
            if choice:
                expected[ALPHA] = b'1 1 1 0'
        require({key: value for key, (_, value) in found.items()} == expected, 'Closed vault contents')
        for key, (stamp, value) in found.items():
            require(stamp == STAMP if value == original[key] else stamp > STAMP, 'Vault timestamp drift')


def check_event(log, level, outcome, *, synthetic_players=2):
    name, payload = unique(log, 'EVENT ' + outcome + r' ([a-f0-9-]{36})\.json ([A-Za-z0-9+/=]{1,5464})')
    raw = base64.b64decode(payload, validate=True)
    require(0 < len(raw) <= 4096 and uuid.UUID(name).version == 4 and str(uuid.UUID(name)) == name, 'Spool identity')
    row = json.loads(raw)
    event = row['event']
    require(set(row) == {'spoolVersion', 'recordId', 'event'} and type(row['spoolVersion']) is int
            and row['spoolVersion'] == 1 and row['recordId'] == name, 'Envelope')
    require(set(event) == {'type', 'map', 'occurredAtUtc', 'players', 'bots'} and event['type'] == 'round.ended'
            and event['map'] == level and type(event['bots']) is int and type(event['players']) is int
            and event['players'] == event['bots'] == synthetic_players, 'Event schema or synthetic counts')
    when = datetime.datetime.strptime(event['occurredAtUtc'], '%Y-%m-%dT%H:%M:%SZ')
    return name, when.replace(tzinfo=datetime.UTC), raw


def check_import(events, level):
    """Feed only verified native bytes to the ordinary one-shot agent, without delivery."""
    with tempfile.TemporaryDirectory(prefix='practice-import-') as name:
        root = Path(name).resolve()
        incoming, queue = root / 'spool/incoming', root / 'queue.db'
        incoming.mkdir(parents=True)
        env = {k: v for k, v in os.environ.items() if not k.lower().startswith('gameeventagent')}
        env.update(GameEventAgent__QueuePath=str(queue), GameEventAgent__Spool__RootPath=str(root / 'spool'),
                   GameEventAgent__Spool__Enabled='true', GameEventAgent__Delivery__Enabled='false')

        def invoke(*args):
            return subprocess.run(['dotnet', str(AGENT), *args], cwd=root, env=env, check=True,
                                  capture_output=True, timeout=30, text=True).stdout

        invoke('initialize-queue', '--fresh')
        expected = []
        for item in [*events, None]:
            if item:
                record, when, raw = item
                (incoming / (record + '.json')).write_bytes(raw)
                expected.append((len(expected) + 1, when, 'round.ended', level, 2, 2, 0, 0))
            summary = invoke('import-spool')
            require(f'imported={int(item is not None)}, reconciled=0, finalized=0, rejected=0, deferred=0' in summary
                    and not any(incoming.iterdir()), 'Import count or spool cleanup')
            with closing(sqlite3.connect(queue.as_uri() + '?mode=ro', uri=True)) as db:
                rows = db.execute('SELECT sequence_number, occurred_at_utc, event_type, map, players, bots, '
                                  'status, attempt_count FROM game_event_outbox ORDER BY sequence_number')
                actual = [(seq, datetime.datetime.fromisoformat(time), *rest) for seq, time, *rest in rows]
            require(actual == expected, 'Unexpected outbox contents or delivery attempt')
    print('IMPORT verified', len(events), 'delivery_attempts=0')


def check(log, mode, level, import_spool, *, baseline=BASELINE):
    require(not re.search(r'INTEGRATION_FAILED|Run time error|Native error|ML_[A-Z]*NOTFOUND|Host_Error|FATAL ERROR|'
                          r'Load fails|bad load|errors=[1-9]|Invalid (player|entity)|: (?:error|warning) \d+', log, re.I),
            'Runtime failure')
    rollback = mode == 'rollback'
    if rollback:
        unique(log, 'ORIGINAL_PROFILE_OK')
        unique(log, 'RESTORED_PROFILE_OK')
        mode = 'stop'
    normal = mode not in ('baseline', 'private', 'ready')
    verdict = mode in ('stop', 'handoff')
    choice = verdict or mode == 'fall'
    objective = choice or mode == 'partial'
    unique(log, 'INTEGRATION_FINISHED')
    require(f'WEAPON_SELECTION_STATUS version={baseline.version} enabled=1' in log and 'MAP_MENU_STATUS version=0.2.0 enabled=1' in log
            and 'storage=nvault schema=1 identity=steam loaded=0 errors=0' in log, 'Addon disabled')
    statuses = re.findall(r'^\[GoldSrcOps\] enabled=1 pending=(\d+) max_pending=\d+ emitted=(\d+) failed=0 ignored=(\d+)$', log, re.M)
    require(statuses and statuses[0] == ('0', '0', '0'), 'Startup events')
    check_storage(log, normal, choice, rollback)
    if not normal:
        require(len(statuses) == 1 and 'EVENT ' not in log and 'PROBE_' not in log, 'Unexpected cold event')
        require(('PRACTICE_STATUS requested=0 phase=off' in log) == (mode != 'baseline'), 'Wrong addon')
        if mode == 'ready':
            status = r' quota=0 bots=0 owned_restart=0 scoring=1'
            unique(log, 'PRACTICE_STATUS requested=1 phase=waiting reason=admission' + status)
            require(log.count('PRACTICE_STATUS requested=0 phase=off reason=disabled' + status) == 2,
                    'Uninstrumented switch')
        snapshot = [line for line in log.splitlines()
                    if re.match(r'^(?:WEAPON_SELECTION|MAP_MENU|MAP_STATS|PLAYER_\w+|KILL_\w+)_STATUS ', line)]
        require(len(snapshot) == len({s.split()[0] for s in snapshot}) == 19, 'Missing or duplicate startup status')
        return snapshot
    require(len(statuses) == 3 + objective and statuses[1][:2] == ('0', '0')
            and statuses[2][:2] == ('1', '1'), 'Producer counts')
    unique(log, f'PROBE_CLEAN events=0 ignored={int(verdict)} stats=0 choice={int(choice)}')
    unique(log, 'PROBE_ORDINARY kills=1 deaths=1 streak=3 heal=15')
    unique(log, 'PROBE_VOTE quorum=1 tally=1')
    unique(log, 'PROBE_ELIMINATION score=1 restarts=1')
    unique(log, rf'PROBE_DONE checks=[1-9]\d* defuses={int(objective)} restarts={1 + objective}')
    unique(log, 'READBACK_OK')
    require(log.count('PROBE_DURABLE kills=25 deaths=6 best=3 rank=1 position=1 guest_deaths=6 primary=' +
                      str(int(choice))) == 2, 'Restarted player and leaderboard readback')
    if mode == 'partial':
        unique(log, 'PROBE_PARTIAL clean=1')
    if mode in ('no-graph', 'no-dictionary', 'old-producer'):
        reason = 'profile' if mode == 'old-producer' else 'scene'
        require('PRACTICE_HOST ready=0 reason=' + reason in log, 'Wrong admission failure')
        unique(log, 'PRACTICE_ENABLE rejected=1')
    if choice:
        unique(log, 'PROBE_ACTIVE labeled=1 scoring=0 practice_writes=0 choices=1')
        unique(log, 'PROBE_AFTER_BOT gated=1 streak=2 hud_cleared=1')
    if mode == 'fall':
        unique(log, 'PROBE_FALL deaths=0 streak=2')
        unique(log, 'PRACTICE_END cycle=1 reason=down')
    if verdict:
        unique(log, rf'PROBE_VERDICT eligible=0 bots={int(mode == "stop")} event=\d+')
        require(int(statuses[1][2]) >= 1, 'No discarded verdict')
    require(log.count('EVENT ') == 1 + objective, 'Wrong number of records')
    events = [check_event(log, level, 'elimination')]
    if objective:
        require(statuses[3][:2] == ('1', '2'), 'Second producer count')
        events.append(check_event(log, level, 'defuse'))
        require(events[0][0] != events[1][0] and events[0][1] < events[1][1], 'Repeated or out-of-order record')
    if import_spool:
        check_import(events, level)
    return ' '.join(hashlib.sha256(raw).hexdigest() for _, _, raw in events)


def execute(work, image, mode, level, order, import_spool):
    command = [
        'docker', 'run', '--rm', '--pull=never', '--network=none', '--user=1000:1000',
        '--cap-drop=ALL', '--security-opt=no-new-privileges', '--cpus=1', '--memory=1g', '--pids-limit=128',
        '--mount', f'type=bind,source={work},target=/inputs,readonly', '--entrypoint', '/usr/bin/timeout',
        image, '--kill-after=5', '110', 'bash', '/inputs/integration.sh', mode, level, order,
    ]
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=145)
    log = result.stdout.decode('utf-8', errors='replace').replace('\r', '')
    try:
        result.check_returncode()
        return check(log, mode, level, import_spool)
    finally:
        for line in log.splitlines():
            if not line.startswith(('VAULT ', 'EVENT ', 'RESTORED ')):
                print(line[:260])


def matrix(args):
    if args.import_spool:
        require(AGENT.is_file(), 'Build the Debug GameEventAgent project first')
    with tempfile.TemporaryDirectory(prefix='solo-addon-') as name:
        work = Path(name).resolve()
        image = inputs(args, work)
        baseline = {}
        count = 0
        for mode in args.case or CASES:
            maps = MAPS if mode in ('baseline', 'private', 'off') else PRACTICE
            for level in maps:
                if args.map and args.map != level:
                    continue
                orders = ORDERS if mode in ('stop', 'handoff', 'rollback') else ORDERS[:1]
                for order in orders:
                    if args.order and args.order != order:
                        continue
                    label = f'{mode} {level} {order}'
                    print('CASE', label, flush=True)
                    proof = execute(work, image, mode, level, order, args.import_spool)
                    if mode == 'baseline':
                        baseline[level] = proof
                    if mode == 'private' and level in baseline:
                        require(proof == baseline[level], 'Cold startup drift')
                    print('PASS', label, proof if isinstance(proof, str) else 'startup', flush=True)
                    count += 1
        require(count > 0, 'No matching cases')
        print('TOTAL', count)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ('cache', 'steam-client', 'player-storage', 'team-spawns', 'yapb'):
        parser.add_argument('--' + option, type=Path, required=True)
    parser.add_argument('--case', choices=(*CASES, "rollback"), action='append')
    parser.add_argument('--map', choices=MAPS)
    parser.add_argument('--order', choices=ORDERS)
    parser.add_argument('--import-spool', action='store_true', help='Check the real agent with temporary SQLite queues.')
    matrix(parser.parse_args())
