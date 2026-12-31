#!/usr/bin/env python3
"""Verify the frozen Solo Practice ZIP, then exercise and export its Adaptive Rounds companion."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import runpy
import shutil
import tempfile

HERE = Path(__file__).resolve().parent
rounds = runpy.run_path(str(HERE.parents[1] / 'adaptive-rounds/tests/host.py'))
trial = runpy.run_path(str(HERE / 'trial.py'))
builder = runpy.run_path(str(HERE.parent / 'trial/host_package.py'))
pkg = trial['PKG']
require = pkg['require']


def verify_visit(log, mode, level):
    invites = {'stop': 0, 'handoff': 1}[mode]
    clip = {'de_train': 6, 'de_dust2': 5}[level] if invites else 0
    expected = (f'PROBE_VISIT owner_ru=1 guest_en=1 solo_before_bot={invites} pending=0 '
                f'help_ru=4/5 help_en=4/5 hint_clip={clip}')
    require(re.findall(r'^PROBE_VISIT\b.*$', log, re.M) == [expected], 'Incorrect first-visit evidence')


def check(args, root, *, downloaded=None):
    image, files = pkg['prepare'](args, root)
    package = rounds['package']
    files['manifest.json'] = builder['host']['host_manifest'](files['manifest.json'])
    solo = pkg['read'](args.package, package.PRACTICE_ZIP)
    builder['host']['verify'](solo)
    for name, body in pkg['verify'](solo, package.PRACTICE_ZIP, files).items():
        target = root / 'preview' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)
    work = root / 'engine'
    for source in (HERE / 'trial.sh', HERE / 'invite.sh', HERE / 'invite-tests.inc',
                   rounds['HERE'] / 'host.sh', rounds['HERE'] / 'admin.sh',
                   rounds['HERE'] / 'round-test.sma', rounds['HERE'] / 'adaptive.sh',
                   rounds['HERE'] / 'admin-test.sma', rounds['HERE'].parent / 'goldsrcops_adaptive_rounds.sma'):
        shutil.copyfile(source, work / source.name)

    stock = rounds['compile_archive'](image, work)
    require(args.stock_rounds.read_bytes() == stock, 'Stock artifact drift')
    gated = rounds['compile_archive'](image, work, practice=True)
    if downloaded is not None:
        require(downloaded == gated, 'Downloaded companion differs from independent rebuild')
        gated = downloaded
    plugin, loader = package.verify(gated, pkg['digest'](gated), practice=True)
    (work / package.PLUGIN).write_bytes(plugin)
    (work / package.LOADER).write_bytes(loader)
    rounds['run'](image, work, 'missing-gate')
    print('PASS missing scoring gate refused', flush=True)
    trial['engine'](root, image, 'dedicated', trial['LAB']['MAPS'], rounds=True)

    mounts = [(root / 'compiled', '/reference'), (root / 'preview', '/preview')]

    def match(level):
        log = pkg['run'](image, work, mounts, 'admin.sh', 'combined', level, timeout=115)
        for marker in ('ADAPTIVE_READY hooks=5', 'ADAPTIVE_ADMIN complete=1'):
            trial['LAB']['unique'](log, marker)
        require(log.count('ADAPTIVE_STEP ') == log.count('ADAPTIVE_COMBAT ') == 5, 'Incomplete match')
        print('PASS', level, *(s for s in log.splitlines() if s.startswith('ADAPTIVE_')), flush=True)

    def drill(case):
        level, mode = case
        log = pkg['run'](image, work, mounts, 'integration.sh', mode, level, 'player', 'combined', timeout=130)
        trial['LAB']['check'](log, mode, level, False)
        trial['LAB']['unique'](log, 'ADAPTIVE_GATE observed=1')
        verify_visit(log, mode, level)
        require(log.count('ADAPTIVE_READY hooks=5') == log.count('ADAPTIVE_RESUME ') == 2, 'Round handoff')
        require(re.findall(r'^ADAPTIVE_WIN event=(\d+)$', log, re.M)
                == ['8' if level == 'de_train' else '9', '7'], 'Ordinary event order')
        pause = trial['LAB']['unique'](log, r'ADAPTIVE_SKIP event=7 delay=(\d+\.\d+)')
        require(abs(float(pause) - (0.65 if mode == 'stop' else 0.60)) < 0.001, 'Training restart changed')
        print('PASS', level, mode, *(s for s in log.splitlines() if s.startswith(('ADAPTIVE_', 'PROBE_VISIT '))), flush=True)

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(drill, [(level, mode) for mode in ('handoff', 'stop') for level in trial['LAB']['PRACTICE']]))
        list(pool.map(match, trial['LAB']['PRACTICE']))
    if downloaded is None:
        with args.output.open('xb') as output:
            output.write(gated)
        package.verify(args.output.read_bytes(), pkg['digest'](gated), practice=True)
    print('Practice companion SHA-256', pkg['digest'](gated))


if __name__ == '__main__':
    cli = pkg['parser'](__doc__)
    for name in ('package', 'stock-rounds', 'output'):
        cli.add_argument('--' + name, type=Path, required=True)
    opts = cli.parse_args()
    require(not opts.output.exists(), 'Choose a new ZIP path')
    with tempfile.TemporaryDirectory(prefix='rounds-practice-') as name:
        check(opts, Path(name).resolve())
