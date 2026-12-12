#!/usr/bin/env python3
"""Exercise result rejection and, optionally, a real failing engine fixture."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Event
import unittest
import uuid
from unittest.mock import patch

SCRIPT = Path(__file__).with_name('engine-ci.py')
spec = importlib.util.spec_from_file_location('engine_ci', SCRIPT)
engine = importlib.util.module_from_spec(spec)
spec.loader.exec_module(engine)

join_spec = importlib.util.spec_from_file_location('join_engine_profile', SCRIPT.with_name('join-engine-profile.py'))
join = importlib.util.module_from_spec(join_spec)
join_spec.loader.exec_module(join)


class ResultTests(unittest.TestCase):
    def test_group_join_only_commits_evidence_after_both_groups_pass(self):
        lock = json.loads(engine.LOCK.read_bytes())
        with tempfile.TemporaryDirectory(prefix='engine-join-test-') as folder:
            root = Path(folder)
            raw_fixtures = root / 'raw-fixtures'
            raw_fixtures.mkdir()
            for name in engine.FIXTURES:
                (raw_fixtures / name).write_bytes(name.encode())
            compiled = root / 'compiled'
            engine.package_fixtures(raw_fixtures, compiled)
            module = root / 'nvault.so'
            module.write_bytes(b'isolated-nvault-fixture')
            groups = root / 'groups'
            for group in engine.PROFILE_GROUPS:
                cases = engine.profile_cases(lock['cases'], group)
                evidence = groups / group
                evidence.mkdir(parents=True)
                receipt = {
                    'result': 'passed', 'network': 'none', 'publishedPorts': 0, 'cleanup': 'passed',
                    'containerExitCode': 0, 'compiledFixtures': len(engine.FIXTURES), 'durationSeconds': 1.0,
                    'lockSha256': engine.digest(engine.LOCK),
                    'fixtureManifestSha256': engine.digest(compiled / 'manifest.json'),
                    'runtimeSourceHashes': {path: engine.digest(engine.ROOT / path) for path in engine.RUNTIME_PATHS},
                    'nvaultModuleSha256': engine.digest(module), 'images': {name: 'sha256:' + '0' * 64 for name in lock['images']},
                    'mode': 'gameplay-profile-group', 'profileGroup': group,
                    'cases': len(cases), 'caseCommands': [case['command'] for case in cases],
                }
                (evidence / 'result.json').write_text(json.dumps(receipt), encoding='utf-8')
                runner = []
                for case in cases:
                    command = case['command']
                    runner.extend([f"ENGINE_STARTUP_READY case={command} map={case['map']}",
                                   f"ENGINE_CASE_DISPATCH case={command}"])
                    (evidence / (command + '.log')).write_text(
                        ''.join(marker + '=passed failures=0\n' for marker in case['markers']), encoding='utf-8')
                    if command in engine.OBJECTIVES:
                        records = evidence / 'round-records' / command
                        records.mkdir(parents=True)
                        identity = str(uuid.uuid4())
                        event = {"type": "round.ended", "occurredAtUtc": "2026-11-16T12:00:00Z",
                                 "map": case['map'], "players": 3, "bots": 3}
                        raw = json.dumps(dict(spoolVersion=1, recordId=identity, event=event)).encode()
                        filename = identity + '.json'
                        (records / filename).write_bytes(raw)
                        records.with_suffix('.tsv').write_text(
                            f'{filename}\t{len(raw)}\t{hashlib.sha256(raw).hexdigest()}\n', encoding='utf-8')
                (evidence / 'runner.log').write_text('\n'.join(runner + [engine.FINAL, '']), encoding='utf-8')

            combined = root / 'combined'
            result = join.join_groups(groups, compiled, module, combined)
            self.assertEqual([len(item['caseCommands']) for item in result['profileSources']], [25, 1])
            self.assertEqual(result['cases'], 26)
            self.assertEqual(len(list((combined / 'round-records').rglob('*.json'))), 3)
            slow_group = groups / 'round-timeout'
            slow_receipt = slow_group / 'result.json'
            original_receipt = slow_receipt.read_bytes()
            bad_output = root / 'not-published'
            for field, replacement in (('fixtureManifestSha256', '0' * 64), ('nvaultModuleSha256', '0' * 64),
                                       ('cases', True)):
                with self.subTest(field=field):
                    bad_receipt = {**json.loads(original_receipt), field: replacement}
                    slow_receipt.write_text(json.dumps(bad_receipt), encoding='utf-8')
                    with self.assertRaisesRegex(ValueError, 'receipt does not match'):
                        join.join_groups(groups, compiled, module, bad_output)
                    self.assertFalse(bad_output.exists())
            slow_receipt.write_bytes(original_receipt)
            runner_log = slow_group / 'runner.log'
            ready, dispatch, final = runner_log.read_text(encoding='utf-8').splitlines()
            runner_log.write_text('\n'.join([dispatch, ready, final, '']), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'dispatch or completion differs'):
                join.join_groups(groups, compiled, module, bad_output)
            slow_group.rename(root / 'withheld')
            with self.assertRaisesRegex(ValueError, 'Invalid profile group inputs'):
                join.join_groups(groups, compiled, module, bad_output)
            self.assertFalse(bad_output.exists())
            self.assertEqual(list(root.glob('.engine-join-*')), [])

    def test_objective_deadlines_are_bounded_and_transferred(self):
        cases = [case for case in json.loads(engine.LOCK.read_bytes())['cases'] if case['command'] in engine.OBJECTIVES]
        self.assertEqual(len(cases), 3)
        for case in cases:
            self.assertEqual(engine.cases_tsv([case]).splitlines()[0].split('\t')[-1], str(case['timeoutSeconds']))
            for invalid in (True, 19, 211, '200'):
                with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                    engine.cases_tsv([{**case, 'timeoutSeconds': invalid}])

    def test_objectives_require_each_native_marker_and_record(self):
        cases = [case for case in json.loads(engine.LOCK.read_bytes())['cases'] if case['command'] in engine.OBJECTIVES]
        with tempfile.TemporaryDirectory(prefix='objective-result-test-') as folder:
            evidence = Path(folder)
            for case in cases:
                (evidence / (case['command'] + '.log')).write_text(''.join(marker + '=passed failures=0\n' for marker in case['markers']))
                root = evidence / 'round-records' / case['command'];root.mkdir(parents=True)
                identity = str(uuid.uuid4());raw = json.dumps(dict(spoolVersion=1,recordId=identity,event=dict(type='round.ended',occurredAtUtc='2026-11-16T12:00:00Z',map=case['map'],players=3,bots=3))).encode()
                (root / (identity + '.json')).write_bytes(raw)
                root.with_suffix('.tsv').write_text(identity + '.json\t' + str(len(raw)) + '\t' + hashlib.sha256(raw).hexdigest() + '\n')
            engine.validate_evidence(evidence, cases)
            target = next((evidence / 'round-records' / cases[0]['command']).glob('*.json'))
            original = target.read_bytes();target.write_bytes(original + b' ')
            with self.assertRaises(ValueError):engine.validate_evidence(evidence, cases)
            target.write_bytes(original)
            extra = target.with_name(str(uuid.uuid4()) + '.json');extra.write_bytes(original)
            with self.assertRaises(ValueError):engine.validate_evidence(evidence, cases)
            extra.unlink()
            receipt = target.parent.with_suffix('.tsv');original_receipt = receipt.read_text()
            value = json.loads(original);value['spoolVersion'] = True;raw = json.dumps(value).encode()
            target.write_bytes(raw)
            receipt.write_text(target.name + '\t' + str(len(raw)) + '\t' + hashlib.sha256(raw).hexdigest() + '\n')
            with self.assertRaises(ValueError):engine.validate_evidence(evidence, cases)
            target.write_bytes(original);receipt.write_text(original_receipt)
            other_root = evidence / 'round-records' / cases[1]['command']
            other = next(other_root.glob('*.json'));other_raw = other.read_bytes()
            other_receipt = other_root.with_suffix('.tsv');other_row = other_receipt.read_text()
            other.unlink();duplicate = other_root / target.name;duplicate.write_bytes(original)
            other_receipt.write_text(original_receipt)
            with self.assertRaises(ValueError):engine.validate_evidence(evidence, cases)
            duplicate.unlink();other.write_bytes(other_raw);other_receipt.write_text(other_row)
            for marker in cases[0]['markers']:
                log = evidence / (cases[0]['command'] + '.log');original_log = log.read_text()
                log.write_text(original_log.replace(marker + '=passed failures=0\n', ''))
                with self.assertRaises(ValueError):engine.validate_evidence(evidence, cases)
                log.write_text(original_log)

    def test_success(self):
        engine.validate_log('SMOKE=passed failures=0 languages=2\n', 'SMOKE')

    def test_reject_invalid_result(self):
        for text in ('', 'SMOKE=passed\n', 'SMOKE=failed failures=1\n',
                     'SMOKE=passed failures=01\n', 'SMOKE=passed failures=0\n' * 2):
            with self.subTest(text=text), self.assertRaises(ValueError):
                engine.validate_log(text, 'SMOKE')

    def test_success_marker_cannot_hide_errors(self):
        for error in ('ASSERTION_FAILED', 'Run time error', 'Load fails', 'bad load',
                      'ML_NOTFOUND', 'OTHER=failed failures=7'):
            with self.subTest(error=error), self.assertRaises(ValueError):
                engine.validate_log('SMOKE=passed failures=0\n' + error, 'SMOKE')

    def test_asset_tampering_fails_without_download(self):
        with tempfile.TemporaryDirectory(prefix='gameplay-asset-test-') as folder:
            path = Path(folder) / 'asset.zip'
            path.write_bytes(b'tampered')
            with patch.object(engine.urllib.request, 'urlopen') as network, self.assertRaises(ValueError):
                engine.download({'name':path.name,'sha256':'0'*64,'url':'https://example.invalid/asset.zip'}, path.parent)
            network.assert_not_called()

    def test_native_error_log_is_fatal(self):
        with tempfile.TemporaryDirectory(prefix='gameplay-log-test-') as folder:
            evidence = Path(folder)
            (evidence/'case.log').write_text('SMOKE=passed failures=0\n')
            (evidence/'error_20261021.log').write_text('native failure')
            with self.assertRaises(ValueError):
                engine.validate_evidence(evidence,[{'command':'case','markers':['SMOKE']}])

    def test_mutable_image_rejected(self):
        with patch.object(engine.subprocess, 'run') as process, self.assertRaises(ValueError):
            engine.ensure_image('example/game:latest')
        process.assert_not_called()

    def test_compiled_manifest_binds_payload_and_checkout(self):
        with tempfile.TemporaryDirectory(prefix='gameplay-manifest-test-') as folder:
            root = Path(folder)
            compiled = root / 'compiled'
            compiled.mkdir()
            for name in engine.FIXTURES:
                (compiled / name).write_bytes(b'fixture-bytes')
            package = root / 'package'
            engine.package_fixtures(compiled, package)
            engine.verify_fixtures(package)
            with patch.object(engine, 'source_identity', return_value={'changed': '0'*64}), self.assertRaises(ValueError):
                engine.verify_fixtures(package)
            (package / next(iter(engine.FIXTURES))).write_bytes(b'changed')
            with self.assertRaises(ValueError):
                engine.verify_fixtures(package)

    def test_map_modes_require_separate_evidence(self):
        cases = [case for case in json.loads(engine.LOCK.read_bytes())['cases']
                 if case['plugin'] == 'map_menu_smoke']
        self.assertEqual(len(cases), 2)
        self.assertNotEqual(cases[0]['command'], cases[1]['command'])
        with tempfile.TemporaryDirectory(prefix='map-mode-test-') as folder:
            evidence = Path(folder)
            for case in cases:
                (evidence / (case['command'] + '.log')).write_text(
                    ''.join(marker + '=passed failures=0\n' for marker in case['markers']))
            engine.validate_evidence(evidence, cases)
            (evidence / (cases[1]['command'] + '.log')).write_text(
                (evidence / (cases[0]['command'] + '.log')).read_text())
            with self.assertRaises(ValueError):
                engine.validate_evidence(evidence, cases)

    def test_case_plan_rejects_log_collision_or_unknown_plugin(self):
        case = next(case for case in json.loads(engine.LOCK.read_bytes())['cases']
                    if case['command'] == 'goldsrcops_map_menu_provider_smoke')
        with self.assertRaises(ValueError):
            engine.cases_tsv([case, case])
        for plugins in (['missing'], [case['plugin']]):
            with self.subTest(plugins=plugins), self.assertRaises(ValueError):
                engine.cases_tsv([{**case, 'companionPlugins': plugins}])

    def test_combat_requires_each_result(self):
        case = next(case for case in json.loads(engine.LOCK.read_bytes())['cases']
                    if case['command'] == 'goldsrcops_map_stats_smoke')
        markers = ['MAP_STATS_SMOKE', 'KILL_HEAL_SMOKE', 'KILL_AMMO_SMOKE', 'KILL_STREAK_SMOKE']
        self.assertEqual(case['markers'], markers)
        with tempfile.TemporaryDirectory(prefix='combat-result-test-') as folder:
            evidence = Path(folder)
            log = evidence / (case['command'] + '.log')
            results = {marker: marker + '=passed failures=0\n' for marker in markers}
            log.write_text(''.join(results.values()))
            engine.validate_evidence(evidence, [case])
            for marker in markers:
                for invalid in ('', marker + '=failed failures=1\n', results[marker] * 2):
                    with self.subTest(marker=marker, invalid=invalid):
                        log.write_text(''.join(invalid if name == marker else line
                                               for name, line in results.items()))
                        with self.assertRaises(ValueError):
                            engine.validate_evidence(evidence, [case])

    def test_player_menu_results_are_required(self):
        case = next(case for case in json.loads(engine.LOCK.read_bytes())['cases']
                    if case['command'] == 'goldsrcops_player_menu_smoke')
        required = ('PLAYER_RESPAWN_RULES_SMOKE', 'PLAYER_SOLO_WELCOME_SMOKE')
        for marker in required:
            self.assertIn(marker, case['markers'])
        with tempfile.TemporaryDirectory(prefix='menu-result-test-') as folder:
            evidence = Path(folder)
            log = evidence / (case['command'] + '.log')
            valid = ''.join(marker + '=passed failures=0\n' for marker in case['markers'])
            log.write_text(valid)
            engine.validate_evidence(evidence, [case])
            for marker in required:
                passed = f'{marker}=passed failures=0\n'
                for replacement in ('', f'{marker}=failed failures=1\n', passed * 2):
                    with self.subTest(marker=marker, replacement=replacement), self.assertRaises(ValueError):
                        log.write_text(valid.replace(passed, replacement))
                        engine.validate_evidence(evidence, [case])

    def test_missing_fixture_log_is_fatal(self):
        with tempfile.TemporaryDirectory(prefix='gameplay-missing-test-') as folder, self.assertRaises(FileNotFoundError):
            engine.validate_evidence(Path(folder),[{'command':'case','markers':['SMOKE']}])

    def test_multiplayer_requires_all_native_checkpoints(self):
        lock = json.loads(engine.LOCK.read_bytes())
        case = next(case for case in lock['cases'] if case['command'] == 'goldsrcops_multiplayer_smoke')
        markers = ['MULTIPLAYER_SMOKE', 'SPAWN_PROTECTION_SMOKE',
                   'AUTOMATIC_RESPAWN_SMOKE', 'MULTIPLAYER_ISOLATION_SMOKE']
        self.assertEqual(case['markers'], markers)
        negative = lock['missingSpawnProtectionCase']
        self.assertEqual(negative['plugin'], case['plugin'])
        self.assertEqual(negative['markers'], markers)
        self.assertNotEqual(negative['command'], case['command'])
        with tempfile.TemporaryDirectory(prefix='multiplayer-result-test-') as folder:
            evidence = Path(folder)
            log = evidence / (case['command'] + '.log')
            valid = {marker: marker + '=passed failures=0\n' for marker in markers}
            log.write_text(''.join(valid.values()))
            engine.validate_evidence(evidence, [case])
            for marker in markers:
                for invalid in ('', marker + '=failed failures=1\n', valid[marker] * 2):
                    with self.subTest(marker=marker, invalid=invalid):
                        log.write_text(''.join(invalid if name == marker else value
                                               for name, value in valid.items()))
                        with self.assertRaises(ValueError):
                            engine.validate_evidence(evidence, [case])

    def test_changed_native_inputs_reject_old_compiled_manifest(self):
        targets = ('tools/smoke/amxx-multiplayer.inc', 'ops/gameserver/fast-reentry-loadout-v1.cfg',
                   'tools/smoke/amxx-game-event-producer.sma',
                   'samples/amxmodx-game-event-producer/goldsrcops_game_events.sma')
        for changed in targets:
            with self.subTest(changed=changed), tempfile.TemporaryDirectory(prefix='multiplayer-source-test-') as folder:
                root = Path(folder)
                checkout = root / 'checkout'
                for name in set(engine.source_identity()) | set(targets):
                    destination = checkout / name
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes((engine.ROOT / name).read_bytes())
                compiled = root / 'compiled'
                compiled.mkdir()
                for name in engine.FIXTURES:
                    (compiled / name).write_bytes(b'fixture-bytes')
                with patch.object(engine, 'ROOT', checkout):
                    engine.package_fixtures(compiled, root / 'package')
                    engine.verify_fixtures(root / 'package')
                    target = checkout / changed
                    target.write_bytes(target.read_bytes() + b'\n// changed test input\n')
                    with self.assertRaises(ValueError):
                        engine.verify_fixtures(root / 'package')

    def test_producer_requires_each_native_checkpoint(self):
        lock = json.loads(engine.LOCK.read_bytes())
        case = next(c for c in lock['cases'] if c['command'] == 'goldsrcops_producer_smoke')
        markers = ['PRODUCER_SMOKE', 'PRODUCER_ROSTER_SMOKE',
                   'PRODUCER_LIFECYCLE_SMOKE', 'PRODUCER_SPOOL_SMOKE']
        self.assertEqual(case['markers'], markers)
        self.assertEqual(lock['disabledProducerCase']['markers'], markers)
        self.assertEqual(lock['disabledProducerCase']['plugin'], case['plugin'])
        self.assertNotEqual(lock['disabledProducerCase']['command'], case['command'])
        with tempfile.TemporaryDirectory(prefix='producer-markers-test-') as folder:
            path = Path(folder) / (case['command'] + '.log')
            valid = {name: name + '=passed failures=0\n' for name in markers}
            path.write_text(''.join(valid.values()))
            engine.validate_evidence(path.parent, [case])
            for marker in markers:
                for invalid in ('', marker + '=failed failures=1\n', valid[marker] * 2):
                    with self.subTest(marker=marker, invalid=invalid):
                        path.write_text(''.join(invalid if name == marker else value for name, value in valid.items()))
                        with self.assertRaises(ValueError):
                            engine.validate_evidence(path.parent, [case])


    def test_overlap_starts_after_shared_inputs_are_verified(self):
        lock = json.loads(engine.LOCK.read_bytes())
        objective_started = Event()
        remaining_finished = Event()
        with tempfile.TemporaryDirectory(prefix='engine-overlap-test-') as folder:
            root = Path(folder)
            cache, compiled, output = (root / name for name in ('cache', 'compiled', 'negative'))

            def objective(*args):
                self.assertEqual(args, (cache, compiled, output))
                fixtures.assert_called_once_with(compiled)
                self.assertEqual([call.args for call in archives.call_args_list],
                                 [(asset, cache) for asset in lock['assets']])
                self.assertEqual([call.args for call in images.call_args_list],
                                 [(image['reference'],) for image in lock['images'].values()])
                objective_started.set()
                self.assertTrue(remaining_finished.wait(5), 'Remaining controls did not overlap the objective')

            def remaining(*args):
                self.assertEqual(args, (cache, compiled, output))
                self.assertTrue(objective_started.wait(5), 'Blocked objective was not launched concurrently')
                remaining_finished.set()

            with (patch.object(engine, 'verify_fixtures') as fixtures,
                  patch.object(engine, 'download') as archives,
                  patch.object(engine, 'ensure_image') as images,
                  patch(__name__ + '.verify_blocked_objective', side_effect=objective) as objective_check,
                  patch(__name__ + '.verify_remaining_failures', side_effect=remaining) as remaining_checks):
                run_failure_controls(cache, compiled, output, overlap_objective=True)
            objective_check.assert_called_once()
            remaining_checks.assert_called_once()

    def test_objective_failure_fails_the_overlapping_run(self):
        with tempfile.TemporaryDirectory(prefix='engine-overlap-test-') as folder:
            root = Path(folder)
            cache, compiled, output = (root / name for name in ('cache', 'compiled', 'negative'))
            with (patch.object(engine, 'verify_fixtures'),
                  patch.object(engine, 'download'),
                  patch.object(engine, 'ensure_image'),
                  patch(__name__ + '.verify_remaining_failures') as remaining,
                  patch(__name__ + '.verify_blocked_objective', side_effect=RuntimeError('objective failed'))):
                with self.assertRaisesRegex(RuntimeError, 'objective failed'):
                    run_failure_controls(cache, compiled, output, overlap_objective=True)
            remaining.assert_called_once_with(cache, compiled, output)

    def test_corrupt_shared_archive_stops_both_controls(self):
        with tempfile.TemporaryDirectory(prefix='engine-overlap-test-') as folder:
            root = Path(folder)
            cache, compiled, output = (root / name for name in ('cache', 'compiled', 'negative'))
            with (patch.object(engine, 'verify_fixtures'),
                  patch.object(engine, 'download', side_effect=ValueError('bad archive')),
                  patch.object(engine, 'ensure_image') as images,
                  patch(__name__ + '.verify_remaining_failures') as remaining,
                  patch(__name__ + '.verify_blocked_objective') as objective):
                with self.assertRaisesRegex(ValueError, 'bad archive'):
                    run_failure_controls(cache, compiled, output, overlap_objective=True)
            images.assert_not_called()
            remaining.assert_not_called()
            objective.assert_not_called()


def verify_missing_console_readiness(cache, compiled, output):
    case = json.loads(engine.LOCK.read_bytes())['cases'][0]
    command = case['command']
    game_map = case['map']
    attempt = subprocess.run([sys.executable, '-B', str(SCRIPT), '--cache', str(cache),
                              '--output', str(output), '--compiled', str(compiled),
                              '--missing-console-ready-check'], timeout=720)
    evidence = output / 'evidence'
    outcome = json.loads((evidence / 'result.json').read_bytes())
    runner_log = (evidence / 'runner.log').read_text(encoding='utf-8')
    case_log = (evidence / (command + '.log')).read_text(errors='replace')
    if (attempt.returncode != 1 or outcome['result'] != 'failed' or outcome['cleanup'] != 'passed'
            or f'ENGINE_STARTUP_READY case={command} map={game_map}' not in runner_log.splitlines()
            or f'ENGINE_CONSOLE_NOT_READY case={command} map={game_map} status=124' not in runner_log.splitlines()
            or 'ENGINE_CASE_DISPATCH ' in runner_log
            or f'-------- Mapchange to {game_map} --------' not in case_log
            or 'Executing AMX Mod X Configuration File' not in case_log
            or f'GSO_ENGINE_CONSOLE_READY_{command}' in case_log
            or any(marker + '=' in case_log for marker in case['markers'])):
        raise RuntimeError('Missing console readiness did not stop the engine fixture before dispatch')
    print('ENGINE_CONSOLE_READINESS_GATE=passed missing_probe=rejected dispatch=none')


def verify_remaining_failures(cache, compiled, output):
    verify_missing_console_readiness(cache, compiled,
                                     output.with_name(output.name + '-console-ready'))
    attempt = subprocess.run([sys.executable,'-B',str(SCRIPT),'--cache',str(cache),
                              '--output',str(output),'--compiled',str(compiled),'--negative-check'], timeout=720)
    evidence = output/'evidence'
    outcome = json.loads((evidence/'result.json').read_bytes())
    log = (evidence/'goldsrcops_engine_failure.log').read_text(errors='replace')
    if (attempt.returncode == 0 or outcome['result'] != 'failed' or outcome['cleanup'] != 'passed'
            or 'ENGINE_ASSERTION_FAILED intentional negative fixture' not in log):
        raise RuntimeError('Real engine assertion did not fail the runner')
    print('ENGINE_FAILURE_GATE=passed intentional_assertion=rejected')
    missing = output.with_name(output.name + '-map-provider')
    attempt = subprocess.run([sys.executable,'-B',str(SCRIPT),'--cache',str(cache),
                              '--output',str(missing),'--compiled',str(compiled),
                              '--missing-map-provider-check'], timeout=720)
    outcome = json.loads((missing/'evidence/result.json').read_bytes())
    log = (missing/'evidence/goldsrcops_map_menu_provider_smoke.log').read_text(errors='replace')
    if (attempt.returncode == 0 or outcome['result'] != 'failed' or outcome['cleanup'] != 'passed'
            or 'MAP_MENU_ASSERTION_FAILED expected language provider presence' not in log):
        raise RuntimeError('Missing map provider did not fail the runner')
    print('MAP_PROVIDER_FAILURE_GATE=passed missing_provider=rejected')
    unprotected = output.with_name(output.name + '-spawn-protection')
    attempt = subprocess.run([sys.executable, '-B', str(SCRIPT), '--cache', str(cache),
                              '--output', str(unprotected), '--compiled', str(compiled),
                              '--missing-spawn-protection-check'], timeout=720)
    outcome = json.loads((unprotected/'evidence/result.json').read_bytes())
    log = (unprotected/'evidence/goldsrcops_multiplayer_unprotected.log').read_text(errors='replace')
    if (attempt.returncode == 0 or outcome['result'] != 'failed' or outcome['cleanup'] != 'passed'
            or 'MULTIPLAYER_ASSERTION_FAILED spawn protection blocks native enemy damage' not in log):
        raise RuntimeError('Disabled spawn protection did not fail the native damage fixture')
    print('SPAWN_PROTECTION_FAILURE_GATE=passed disabled_protection=rejected')
    disabled = output.with_name(output.name + '-producer')
    attempt = subprocess.run([sys.executable, '-B', str(SCRIPT), '--cache', str(cache),
                              '--output', str(disabled), '--compiled', str(compiled),
                              '--disabled-producer-check'], timeout=720)
    outcome = json.loads((disabled/'evidence/result.json').read_bytes())
    log = (disabled/'evidence/goldsrcops_producer_disabled.log').read_text(errors='replace')
    if (attempt.returncode == 0 or outcome['result'] != 'failed' or outcome['cleanup'] != 'passed'
            or 'PRODUCER_ASSERTION_FAILED native round end commits bot-only record' not in log):
        raise RuntimeError('Disabled producer did not fail native round-event acceptance')
    print('PRODUCER_FAILURE_GATE=passed disabled_producer=rejected')


def verify_blocked_objective(cache, compiled, output):
    blocked = output.with_name(output.name + '-objective')
    attempt = subprocess.run([sys.executable, '-B', str(SCRIPT), '--cache', str(cache),
                              '--output', str(blocked), '--compiled', str(compiled),
                              '--blocked-objective-check'], timeout=720)
    outcome = json.loads((blocked/'evidence/result.json').read_bytes())
    log = (blocked/'evidence/goldsrcops_bomb_blocked.log').read_text(errors='replace')
    if (attempt.returncode == 0 or outcome['result'] != 'failed' or outcome['cleanup'] != 'passed'
            or 'ROUND_OBJECTIVE_ASSERTION_FAILED natural objective completion reached before deadline' not in log
            or 'ROUND_OBJECTIVE_CONTROL plants=1 explosions=1 ends=0' not in log):
        raise RuntimeError('Blocked natural objective did not fail the round-completion fixture')
    print('ROUND_OBJECTIVE_FAILURE_GATE=passed blocked_completion=rejected')



def run_failure_controls(cache, compiled, output, *, overlap_objective):
    if not overlap_objective:
        verify_remaining_failures(cache, compiled, output)
        verify_blocked_objective(cache, compiled, output)
        return

    engine.verify_fixtures(compiled)
    cache.mkdir(parents=True, exist_ok=True)
    lock = json.loads(engine.LOCK.read_bytes())
    # Prepare the shared inputs before either runner can populate the cache.
    for asset in lock['assets']:
        engine.download(asset, cache)
    for image in lock['images'].values():
        engine.ensure_image(image['reference'])

    with ThreadPoolExecutor(max_workers=1) as pool:
        objective = pool.submit(verify_blocked_objective, cache, compiled, output)
        verify_remaining_failures(cache, compiled, output)
        objective.result()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--integration', action='store_true')
    parser.add_argument('--overlap-objective', action='store_true',
                        help='Run the blocked-objective control concurrently with the other failure controls.')
    parser.add_argument('--cache', type=Path)
    parser.add_argument('--compiled', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.overlap_objective and not args.integration:
        parser.error('--overlap-objective requires --integration')
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ResultTests))
    if not result.wasSuccessful():
        return 1
    if args.integration:
        if args.cache is None or args.output is None or args.compiled is None:
            parser.error('--integration requires --cache, --compiled and --output')
        run_failure_controls(args.cache, args.compiled, args.output, overlap_objective=args.overlap_objective)
    return 0


if __name__ == '__main__':
    sys.exit(main())
