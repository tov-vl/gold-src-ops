#!/usr/bin/env python3
"""Build a disabled host bundle from locked compiler inputs, without a live game root."""
from pathlib import Path
import runpy
import tempfile

HERE = Path(__file__).resolve().parent
trial = runpy.run_path(str(HERE / 'package.py'))
host = runpy.run_path(str(trial['ROOT'] / 'ops/gameserver/practice_payload.py'))


def build(args, root):
    _, files = trial['prepare'](args, root)
    files['manifest.json'] = host['host_manifest'](files['manifest.json'])
    raw = trial['encode'](files)
    pin = trial['digest'](raw)
    trial['verify'](raw, pin, files)
    host['verify'](raw)
    return raw, pin


if __name__ == '__main__':
    cli = trial['parser'](__doc__)
    cli.add_argument('--output', type=Path, required=True)
    args = cli.parse_args()
    with tempfile.TemporaryDirectory(prefix='practice-host-') as name:
        raw, pin = build(args, Path(name).resolve())
    with args.output.open('xb') as stream:
        stream.write(raw)
    host['verify'](trial['read'](args.output, pin))
    print(f'{pin}  {args.output.name}')
