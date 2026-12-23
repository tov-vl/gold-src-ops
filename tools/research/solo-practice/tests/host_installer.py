#!/usr/bin/env python3
"""Rebuild the reviewed artifacts, then exercise the host installer without network or services."""
from pathlib import Path
import runpy
import shutil
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
suite = runpy.run_path(str(HERE / 'installer.py'))
builder = runpy.run_path(str(HERE.parent / 'trial/host_package.py'))
trial = builder['trial']
rounds = runpy.run_path(str(HERE.parents[1] / 'adaptive-rounds/tests/host.py'))


def prepare(args, root):
    raw, pin = builder['build'](args, root)
    trial['require'](trial['read'](args.package, pin) == raw, 'Host ZIP differs from rebuild')
    target = root / 'package'
    target.mkdir()
    with zipfile.ZipFile(args.player_storage) as pair:
        for name in pair.namelist():
            if name.startswith('pair/') and not name.endswith('/'):
                trial['require']('..' not in Path(name).parts, 'Bad storage entry')
                pair.extract(name, target)
    for name in ('baseline.loader', 'baseline.amxx'):
        shutil.copyfile(root / 'compiled' / name, target / name)
    shutil.copyfile(root / 'engine/goldsrcops_team_spawns.amxx', target / 'spawns.amxx')
    (target / 'guard').write_bytes(trial['read'](args.previous_guard, trial['PAIR']['GUARD_042']))
    (target / 'host.zip').write_bytes(raw)
    work = root / 'round-build'
    work.mkdir()
    image = rounds['prepare'](args, work)
    stock = rounds['compile_archive'](image, work)
    gated = rounds['compile_archive'](image, work, practice=True)
    trial['require'](trial['read'](args.rounds, trial['digest'](gated)) == gated, 'Wrong rounds companion')
    with zipfile.ZipFile(args.stock_rounds) as archive:
        trial['require'](args.stock_rounds.read_bytes() == stock, 'Unexpected stock rounds')
        (target / 'stock.amxx').write_bytes(archive.read('goldsrcops_adaptive_rounds.amxx'))
    (target / 'rounds.zip').write_bytes(gated)
    print('Independent rebuild matched', pin, flush=True)
    return pin


if __name__ == '__main__':
    cli = trial['parser'](__doc__)
    for name in ('runtime', 'package', 'previous-guard', 'rounds', 'stock-rounds'):
        cli.add_argument('--' + name, type=Path, required=True)
    cli.add_argument('cases', nargs='*')
    args = cli.parse_args()
    args.stock = False
    with tempfile.TemporaryDirectory(prefix='practice-install-') as name:
        work = Path(name).resolve()
        suite['test'](args, work, prepare(args, work), host=True)
