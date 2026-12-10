#!/usr/bin/env python3
"""Verify and combine two isolated Engine Smoke profile groups."""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import shutil

spec = importlib.util.spec_from_file_location('engine_ci', Path(__file__).with_name('engine-ci.py'))
engine = importlib.util.module_from_spec(spec)
spec.loader.exec_module(engine)


def join_groups(groups, compiled, nvault_module, output):
    cases = json.loads(engine.LOCK.read_bytes())['cases']
    commands = [case['command'] for case in cases]
    if len(commands) != 26 or len(set(commands)) != 26:
        raise ValueError('Unexpected complete gameplay plan')
    common = {
        'result': 'passed', 'network': 'none', 'publishedPorts': 0, 'cleanup': 'passed', 'containerExitCode': 0,
        'lockSha256': engine.digest(engine.LOCK), 'fixtureManifestSha256': engine.verify_fixtures(compiled),
        'runtimeSourceHashes': {path: engine.digest(engine.ROOT / path) for path in engine.RUNTIME_PATHS},
        'nvaultModuleSha256': engine.digest(nvault_module), 'compiledFixtures': len(engine.FIXTURES),
    }
    sources, combined_commands, runner_parts = [], [], []
    images = None
    output.mkdir(parents=True, exist_ok=False)
    for group in engine.PROFILE_GROUPS:
        evidence = groups / group
        grouped_cases = engine.profile_cases(cases, group)
        expected = [case['command'] for case in grouped_cases]
        if (len(expected) != (1 if group == 'round-timeout' else 25) or evidence.is_symlink()
                or any(path.is_symlink() for path in evidence.rglob('*'))):
            raise ValueError('Invalid profile group inputs: ' + group)
        receipt_path = evidence / 'result.json'
        if not 0 < receipt_path.stat().st_size <= 16384:
            raise ValueError('Invalid profile group receipt size')
        receipt = json.loads(receipt_path.read_bytes())
        expected_fields = {
            **common, 'mode': 'gameplay-profile-group', 'profileGroup': group,
            'cases': len(expected), 'caseCommands': expected,
        }
        if any(receipt.get(key) != value for key, value in expected_fields.items()):
            raise ValueError('Profile group receipt does not match: ' + group)
        if images is None:
            images = receipt['images']
            if set(images) != set(json.loads(engine.LOCK.read_bytes())['images']):
                raise ValueError('Profile group does not identify every image')
        elif receipt['images'] != images:
            raise ValueError('Profile group images differ')
        runner = (evidence / 'runner.log').read_text(encoding='utf-8')
        if (re.findall(r'^ENGINE_CASE_DISPATCH case=(\w+)$', runner, re.M) != expected
                or not runner.endswith(engine.FINAL + '\n')):
            raise ValueError('Profile group dispatch or completion differs: ' + group)
        engine.validate_evidence(evidence, grouped_cases)
        runner_parts.append(runner.removesuffix(engine.FINAL + '\n'))
        for source in evidence.rglob('*'):
            relative = source.relative_to(evidence)
            if source.is_dir() or relative.as_posix() in ('result.json', 'runner.log'):
                continue
            destination = output / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            with source.open('rb') as raw, destination.open('xb') as copy:
                shutil.copyfileobj(raw, copy)
        sources.append({'group': group, 'caseCommands': expected, 'resultSha256': engine.digest(receipt_path),
                        'durationSeconds': receipt['durationSeconds']})
        combined_commands.extend(expected)

    if combined_commands != commands:
        raise ValueError('Combined profile plan differs from the original case order')
    engine.validate_evidence(output, cases)
    (output / 'runner.log').write_text(''.join(runner_parts) + engine.FINAL + '\n', encoding='utf-8')
    result = {**common, 'mode': 'gameplay', 'images': images, 'cases': len(commands), 'profileSources': sources}
    (output / 'result.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--groups', required=True, type=Path)
    parser.add_argument('--compiled', required=True, type=Path)
    parser.add_argument('--nvault-module', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = join_groups(args.groups, args.compiled, args.nvault_module, args.output)
    print(f"ENGINE_PROFILE_JOIN=passed cases={result['cases']} groups={len(result['profileSources'])}")


if __name__ == '__main__':
    main()
