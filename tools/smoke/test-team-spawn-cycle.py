"""Offline checks for the engine transcript verifier."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('cycle', Path(__file__).with_name('team-spawn-cycle.py'))
cycle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cycle)

EXPECTED = [('de_dust2', 20, 20), ('de_inferno', 16, 21), ('de_nuke', 10, 24),
            ('de_train', 12, 21), ('cs_office', 10, 21), ('de_dust2', 20, 20)]


def transcript():
    lines = []
    for level, old, new in EXPECTED:
        lines.append(f'TEAM_SPAWNS map={level} original={old} per_team={new} added={2 * (new - old)}')
        lines.append(f'SPAWN_LAYOUT map={level} sha256={cycle.LAYOUT[level]}')
        lines.append(f'SPAWN_CYCLE map={level} n=32 ct=16 t=16 alive=32 joined=32 moved=32 '
                     f'deaths=0 solid=0 rounds=1 dllCT={new} dllT={new} freeze=5')
    return lines


class CycleTests(unittest.TestCase):
    def reject(self, lines):
        with self.assertRaises(ValueError):
            cycle.validate('\n'.join(lines), cycle.ROTATION)

    def test_complete_run_and_progress(self):
        self.assertEqual(tuple(row[0] for row in EXPECTED), cycle.ROTATION)
        for end in range(1, len(EXPECTED) + 1):
            lines = transcript()[:end * 3]
            text = 'Engine ready\r\n' + '\r\n'.join(lines)
            self.assertEqual(lines, cycle.validate(text, cycle.ROTATION[:end]))

    def test_missing_return_or_missing_map(self):
        lines = transcript()
        self.reject(lines[:-3])
        self.reject(lines[:3] + lines[6:])

    def test_swapped_maps(self):
        lines = transcript()
        self.reject(lines[:3] + lines[6:9] + lines[3:6] + lines[9:])

    def test_duplicate_or_unexpected_registration(self):
        lines = transcript()
        self.reject(lines + lines[-3:])
        self.reject([lines[3]] + lines)
        self.reject(lines[1:])

    def test_dust2_needs_both_activations_without_extra_points(self):
        for index in (0, -3):
            lines = transcript()
            lines[index] = 'TEAM_SPAWNS skipped'
            self.reject(lines)

    def test_missing_duplicate_or_changed_layout(self):
        for index, (level, _, _) in enumerate(EXPECTED):
            with self.subTest(level=level, index=index):
                row = index * 3 + 1
                lines = transcript()
                self.reject(lines[:row] + lines[row + 1:])
                self.reject(lines[:row] + [lines[row]] + lines[row:])
                lines[row] = f'SPAWN_LAYOUT map={level} sha256={"0" * 64}'
                self.reject(lines)

    def test_registration_counts_and_dll_counts(self):
        for field in ('original=16', 'per_team=21', 'added=10', 'dllCT=21', 'dllT=21'):
            with self.subTest(field=field):
                self.reject([line.replace(field, field.split('=')[0] + '=0') for line in transcript()])

    def test_player_round_and_freeze_state(self):
        for field in ('n=32', 'ct=16', 't=16', 'alive=32', 'joined=32', 'moved=32',
                      'deaths=0', 'solid=0', 'rounds=1', 'freeze=5'):
            with self.subTest(field=field):
                lines = transcript()
                lines[5] = lines[5].replace(' ' + field, ' ' + field.split('=')[0] + '=9')
                self.reject(lines)

    def test_runtime_error_even_after_final_result(self):
        for error in ('[AMXX] Run time error 1', 'Load fails', 'bad load', 'ML_NOTFOUND',
                      'Host_Error', 'FATAL ERROR', 'errors=10'):
            with self.subTest(error=error):
                self.reject(transcript() + [error])


if __name__ == '__main__':
    unittest.main()
