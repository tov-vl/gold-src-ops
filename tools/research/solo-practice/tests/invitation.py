#!/usr/bin/env python3
"""Exercise the invite-only player addon with the verified practice companion, from downloaded release artifacts."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import runpy
import shutil
import tempfile

HERE = Path(__file__).resolve().parent
companion = runpy.run_path(str(HERE.parent / 'trial/companion.py'))
release, combined = companion['release'], companion['combined']
pkg, trial = combined['pkg'], combined['trial']
lab, require = trial['LAB'], pkg['require']


def prepare(args, root):
    release['verify'](args.practice)
    raw = companion['verify'](args.rounds)
    image, files = pkg['prepare'](release['inputs'](args.cache), root)
    files['manifest.json'] = combined['builder']['host']['host_manifest'](files['manifest.json'])
    pkg['verify']((args.practice / release['NAME']).read_bytes(), release['ZIP_SHA256'], files)

    work = root / 'engine'
    player = pkg['read'](root / 'compiled/player.amxx')
    require(pkg['digest'](player) == '6dbc1cf674ed00430b7ebef2b7d7c7efa1cb3e7bdb42b4aa1681ed2c7dd63acc',
            'Expected the reviewed 0.44.0 invitation binary')
    for name, body in files.items():
        if name.startswith('cstrike/'):
            target = root / 'preview' / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(body)
    package = companion['package']
    plugin, loader = package.verify(raw, companion['PIN'], practice=True)
    (work / package.PLUGIN).write_bytes(plugin)
    (work / package.LOADER).write_bytes(loader)
    adaptive = combined['rounds']['HERE']
    for path in (HERE / 'trial.sh', HERE / 'invite.sh', HERE / 'invite-tests.inc',
                 adaptive / 'adaptive.sh', adaptive / 'round-test.sma',
                 adaptive.parent / 'goldsrcops_adaptive_rounds.sma'):
        shutil.copyfile(path, work / path.name)
    print('PASS frozen pair and invitation build', pkg['digest'](player), flush=True)
    return image


def check(args, root):
    image = prepare(args, root)
    mounts = [(root / 'compiled', '/reference'), (root / 'preview', '/preview')]

    def exercise(case):
        mode, *levels = case
        if mode in ('expiry', 'cycle', 'policy-loss', 'cold', 'dedicated'):
            trial['engine'](root, image, mode, levels, rounds=mode == 'dedicated')
            return
        level, = levels
        refusal = mode not in ('handoff', 'stop')
        log = pkg['run'](image, root / 'engine', mounts, 'integration.sh', 'stop' if refusal else mode, level,
                         'player', 'combined', mode if refusal else '', timeout=130)
        if refusal:
            cycles = int(mode == 'rejoin')
            reconnect = int(mode in ('leave', 'rejoin'))
            lab['unique'](log, f'PROBE_REFUSED cycles={cycles} reconnected={reconnect} scoring=1 quota=0')
            require(log.count('PRACTICE_START ') == cycles, 'Unexpected admission')
            # Only the completed drill before a rejoin includes an explicit weapon choice.
            lab['check_storage'](log, normal=False, choice=mode == 'rejoin')
            print('PASS', mode, level, flush=True)
            return
        lab['check'](log, mode, level, False)
        if mode == 'handoff':
            lab['unique'](log, 'PROBE_AUTH pending=blocked alias=matched')
        lab['unique'](log, 'ADAPTIVE_GATE observed=1')
        lab['unique'](log, 'PROBE_VISIT owner_ru=1 guest_en=1 solo_before_bot=1 pending=0')
        require(log.count('ADAPTIVE_READY hooks=5') == log.count('ADAPTIVE_RESUME ') == 2, 'Round handoff')
        print('PASS', mode, level, flush=True)

    cases = [('dedicated', 'de_train'), ('wrong', 'de_train'), ('handoff', 'de_train'), ('rejoin', 'de_dust2'),
             ('leave', 'de_train'), ('storage', 'de_train'), ('second', 'de_train'), ('deadline', 'de_train'),
             ('expiry', 'de_train'), ('stop', 'de_dust2'),
             ('cycle', 'de_train', 'de_dust2'), ('policy-loss', 'de_train'), ('cold', 'de_dust2')]
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(exercise, cases))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('practice', 'rounds', 'cache'):
        cli.add_argument('--' + name, type=Path, required=True)
    with tempfile.TemporaryDirectory(prefix='invite-') as name:
        check(cli.parse_args(), Path(name).resolve())
