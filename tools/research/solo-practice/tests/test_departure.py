"""Drive the same private observer as the Steam lab, without a network or client."""
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

probe = runpy.run_path(str(Path(__file__).with_name('departure.py')))
SENT = 'B77_SENT visit=1\n'
DEPART = 'B63_DEPART\n'
DROP = "Dropped guest from server\nReason: Client sent 'drop'\n"
EXIT = SENT + DEPART + DROP
EMPTY = ('"sv_timeout" is "60"\nplayers : 0 active (32 max)\nmap : de_train\n'
         'B40_STATE t=2.1 humans=0 bots=0 walls=0 quota=0 gate=0 owner=0 menu=1\n')


class Server:
    def __init__(self, path, level='de_train'):
        self.seconds = 0.0
        self.delay = 0.2
        self.log = 'PRACTICE_END cycle=1 reason=down\nB40_CONTROL phase=1 t=2\n'
        self.exit, self.empty = EXIT, EMPTY.replace('de_train', level)
        self.mutate = lambda label, output: output
        self.commands = []
        self.probe = probe['DepartureProbe'](level, self.send, lambda: self.log, self.wait, signals=path, clock=self)

    def send(self, command):
        self.commands.append(command)
        if command == 'b77_leave':
            self.seconds += self.delay
            self.log += self.exit
            return
        marker = command.removeprefix('sv_timeout\nstatus\nb40_read\necho ')
        assert marker.startswith('CHECK_LEAVE')
        self.seconds += 0.05
        state = self.empty
        if marker.endswith('BEFORE'):
            state = state.replace('0 active', '1 active').replace('humans=0', 'humans=1')
            if marker == 'CHECK_LEAVE1_BEFORE':
                state = state.replace('owner=0', 'owner=1')
        self.log += self.mutate(marker, state + marker + ' \n')

    def wait(self, ready, budget, label):
        if not ready(self.log):
            raise TimeoutError(label)
        return self.log

    def monotonic(self):
        return self.seconds

    def sleep(self, seconds):
        self.seconds += seconds


class DepartureTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        for visit in (1, 2):
            (self.path / f'exit77-{visit}').touch()

    def test_two_visits_both_maps_and_both_reason_formats(self):
        for level in ('de_train', 'de_dust2'):
            server = Server(self.path, level)
            for visit in (1, 2):
                if visit == 2:
                    server.log += 'B63_ORDINARY kind=4 stable=4\n'
                    server.exit = "B77_SENT visit=2\nDropped guest from server (Client sent 'drop')\n" + DEPART
                self.assertEqual(server.probe.leave(visit),
                                 f'B77_EMPTY visit={visit} drop=1 slots=0 samples=2 elapsedMs=200 verifiedMs=750')
                with self.assertRaises(ValueError):
                    server.probe.leave(visit)
            self.assertEqual(server.commands.count('b77_leave'), 2)
            self.assertEqual(len(server.commands), 8)

    def test_explicit_cause_and_unique_order(self):
        for transcript in (EXIT + EXIT, EXIT + SENT, EXIT + DROP, EXIT + DEPART,
                           EXIT.replace('visit=1', 'visit=2'), EXIT.replace('guest from server', 'guest'),
                           EXIT.replace("Client sent 'drop'", 'Timed out'), EXIT + 'Reason: kicked\n',
                           EXIT.replace(DEPART, ''), SENT + DEPART, DEPART + SENT + DROP, DROP + SENT + DEPART):
            with self.subTest(transcript=transcript), self.assertRaises(ValueError):
                probe['verify_drop'](transcript, 1)

    def test_single_consistent_roster(self):
        for bad in [EMPTY + EMPTY, EMPTY + 'B40_STATE invalid\n', EMPTY + 'map : de_train\n'] + [
                EMPTY.replace(key + '=0', key + '=1') for key in ('humans', 'quota', 'owner', 'bots', 'walls', 'gate')
        ] + [EMPTY.replace(a, b) for a, b in [('60', '30'), ('32', '132'), ('0 active', '1 active'),
                                             ('de_train', 'de_dust2')]]:
            with self.subTest(state=bad), self.assertRaises(ValueError):
                probe['roster_state'](bad, 'de_train', 0, 0)

    def test_no_command_before_capture_or_on_wrong_session(self):
        for extra in (DEPART, SENT, 'B40_PANEL profile=1 valid=0 complete=1\n', 'CHECK_LEAVE1_FIRST\n'):
            server = Server(self.path)
            server.log += extra
            with self.assertRaises(ValueError):
                server.probe.leave(1)
            self.assertNotIn('b77_leave', server.commands)
        server = Server(self.path)
        with self.assertRaises(ValueError):
            server.probe.leave(2)
        (self.path / 'exit77-1').write_bytes(b'old')
        with self.assertRaises(ValueError):
            server.probe.leave(1)
        (self.path / 'exit77-1').unlink()
        with self.assertRaises(TimeoutError):
            Server(self.path).probe.leave(1)
        self.assertEqual(server.commands, [])

    def test_uncertain_signal_timeout_or_late_duplicate_never_retries(self):
        for fault in ('timeout', 'late', 'partial', 'duplicate', 'occupied', 'stale', 'spacing', 'late-empty'):
            server = Server(self.path)
            if fault == 'timeout':
                server.exit = ''
            elif fault == 'late':
                server.delay = 7.1
            elif fault == 'partial':
                server.exit = EXIT.rstrip()
            elif fault == 'spacing':
                server.sleep = lambda seconds: None
            elif fault == 'late-empty':
                server.sleep = lambda seconds: setattr(server, 'seconds', 15)
            else:
                def mutate(marker, reply):
                    if marker.endswith('SECOND'):
                        if fault == 'duplicate':
                            return reply + DEPART
                        if fault == 'occupied':
                            return reply.replace('0 active', '1 active')
                        return marker + '\n'
                    return reply
                server.mutate = mutate
            with self.subTest(fault=fault):
                with self.assertRaises((ValueError, TimeoutError)):
                    server.probe.leave(1)
                for visit in (1, 2):
                    with self.assertRaises(ValueError):
                        server.probe.leave(visit)
                self.assertEqual(server.commands.count('b77_leave'), 1)


class EngineUserTest(unittest.TestCase):
    def test_engine_uses_non_root_runner_identity_for_private_staging(self):
        run = runpy.run_path(str(Path(__file__).with_name('run.py')))['run']
        lock = {'images': {'engine': {'reference': 'fixture'}}}
        for system, uid, gid, expected in (('posix', 1001, 120, '1001:120'),
                                           ('posix', 0, 0, '1000:1000'), ('nt', None, None, '1000:1000')):
            platform = SimpleNamespace(name=system, getuid=lambda: uid, getgid=lambda: gid)
            with self.subTest(system=system, uid=uid), tempfile.TemporaryDirectory() as name, \
                    patch.dict(run.__globals__, os=platform, stage_engine=lambda *_: (lock, [])), \
                    patch('subprocess.run', side_effect=TimeoutError) as docker:
                with self.assertRaises(TimeoutError):
                    run(None, None, Path(name), None)
                command = docker.call_args.args[0]
                self.assertEqual([x for x in command if x.startswith('--user=')], ['--user=' + expected])
                self.assertIn('--network=none', command)
                self.assertIn('--cap-drop=ALL', command)
                self.assertIn('--security-opt=no-new-privileges', command)
                self.assertIn(f'type=bind,source={Path(name)},target=/inputs,readonly', command)


if __name__ == '__main__':
    unittest.main()
