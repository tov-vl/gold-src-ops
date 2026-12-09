import io
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch


TEMPLATES = Path(__file__).resolve().parents[1] / "templates/fixture"
steam = ModuleType("steam_admission")
path = TEMPLATES / "steam_admission.py.in"
exec(compile(path.read_bytes(), str(path), "exec"), vars(steam))
fixture = {}
path = TEMPLATES / "run_fixture.py.in"
source = path.read_text(encoding="utf-8")
for option in ("LAN_REJOIN", "STEAM_REJOIN", "MAP_CYCLE"):
    source = source.replace("{{" + option + "}}", "1")
with patch.dict(sys.modules, {"fixture_base": ModuleType("fixture_base"), "steam_admission": steam}):
    exec(compile(source, str(path), "exec"), fixture)


def steam_event(event, userid=5, account="STEAM_0:1:123"):
    return f'L 12/09/2026 - 10:00:00: "Player<{userid}><{account}><>" {event}\n'.encode()


APPROVED = steam_event("STEAM USERID validated")
ENTERED = steam_event("entered the game")
DESTINATION = b"FIXTURE_MAP_CLOCK map=de_dust2 event=loaded t=1.000\n"
JOIN = b"gso_fixture_steam_allow_join 5\n"


class MapCycleAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.pipe = io.BytesIO()
        self.server = SimpleNamespace(process=SimpleNamespace(stdin=self.pipe))
        self.status = {}
        self.admitted = set()

    def observe(self, log):
        fixture["observe_map_cycle"](self.server, log, self.status, self.admitted)

    def test_same_id_requires_fresh_entry_once_on_destination(self):
        initial = APPROVED + ENTERED
        self.observe(initial)
        self.observe(initial)
        self.observe(initial + DESTINATION)
        self.assertEqual(self.pipe.getvalue(), JOIN)
        self.assertFalse(self.status["destinationSteamReentry"])
        full = initial + DESTINATION + steam_event("entered the game", account="STEAM_1:1:123")
        self.observe(full)
        self.observe(full)
        self.assertEqual(self.pipe.getvalue(), JOIN * 2)
        self.assertEqual(self.status["steamAdmissions"], 1)
        self.assertTrue(self.status["destinationSteamReentry"])

    def test_unrelated_destination_entry_does_not_get_join(self):
        initial = APPROVED + ENTERED
        self.observe(initial)
        wrong_account = steam_event("entered the game", account="STEAM_0:1:124")
        wrong_id = steam_event("entered the game", userid=6)
        self.observe(initial + DESTINATION + wrong_account + wrong_id)
        self.assertEqual(self.pipe.getvalue(), JOIN)
        self.assertFalse(self.status["destinationSteamReentry"])

    def test_destination_requires_prior_admission(self):
        with self.assertRaisesRegex(RuntimeError, "lacks prior Steam admission"):
            self.observe(APPROVED + DESTINATION + ENTERED)
        self.assertEqual(self.pipe.getvalue(), b"")

    def test_second_approval_or_second_map_load_is_rejected(self):
        initial = APPROVED + ENTERED
        self.observe(initial)
        with self.assertRaisesRegex(RuntimeError, "requires one Steam connection"):
            self.observe(initial + DESTINATION + steam_event("STEAM USERID validated", userid=6))
        with self.assertRaisesRegex(RuntimeError, "more than one load boundary"):
            self.observe(initial + DESTINATION + DESTINATION + ENTERED)
        self.assertEqual(self.pipe.getvalue(), JOIN)
