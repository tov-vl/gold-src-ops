"""Verify the offline first-spawn checker with synthetic BMPs and receipts."""

import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


VERIFIER = Path(__file__).resolve().parents[1] / "verify_first_spawn.py"
spec = importlib.util.spec_from_file_location("verify_first_spawn", VERIFIER)
verifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier)
JOB_ID = "20000000-0000-4000-8000-000000000001"


class FirstSpawnEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        frame = bytearray(verifier.FRAME_SIZE)
        frame[:2] = b"BM"
        struct.pack_into("<IIIIiiHHI", frame, 2, verifier.FRAME_SIZE, 0, 54, 40, 1920, 1200, 1, 24, 0)
        cls.after = bytes(frame)
        # Two bottom-row pixels exercise the pixel and mask branches with no retained game imagery.
        frame[54:60] = b"\x12\x34\x56\x00\xb0\xff"
        cls.before = bytes(frame)
        cls.regions = ((0, 1199, 1, 1, False, verifier.digest(b"\x12\x34\x56")),
                       (1, 1199, 1, 1, True, verifier.digest(b"\x01")))
        cls.before_sha = verifier.digest(cls.before)
        cls.after_sha = verifier.digest(cls.after)

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="first-spawn-evidence-")
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        (self.directory / "image-1.bin").write_bytes(self.before)
        (self.directory / "image-2.bin").write_bytes(self.after)
        self.timing = dict(schema=1, status="frames_captured_unreviewed", connectionObservedMs=10,
                           bindingObservedMs=11, beforeFrameObservedMs=20, clickStartedMs=50,
                           clickObservedMs=150, afterFrameObservedMs=900, clickFrameSha256=self.before_sha)
        self.receipt = dict(id=JOB_ID, action="first-spawn-lan", status="autonomous_captured_unreviewed",
                            fixture=dict(map="de_dust2", players=0), launchCommandDispatched=True,
                            automaticRetryAllowed=False, acceptancePassed=False, panelVerified=False,
                            cleanupVerified=True, configCleanupVerified=True, cleanup=dict(game="verified", config="verified"),
                            labels=verifier.ROLES, diagnostics=dict(lanWelcome=self.timing),
                            gameStartedUtc="2026-01-01T14:00:00.500Z", completedUtc="2026-01-01T14:00:06Z",
                            images=[dict(number=index, width=1920, height=1200, source="owned-client-dc",
                                         format="bmp", bytes=verifier.FRAME_SIZE, sha256=sha)
                                    for index, sha in enumerate((self.before_sha, self.after_sha), 1)])
        self.server = {event: dict(count=1, timesUtc=[f"01/01/2026 - 14:00:{second:02d}"])
                       for event, second in zip(verifier.SERVER_EVENTS, (0, 2, 2, 2, 9))}
        self.server.update(gunsInvocation=dict(count=0, timesUtc=[]), pluginErrorFiles=0)
        self.log = [
            'L 01/01/2026 - 14:00:00: "UnitPlayer<7><STEAM_ID_LAN><>" connected, address "192.0.2.1:27005"',
            'L 01/01/2026 - 14:00:02: "UnitPlayer<7><STEAM_ID_LAN><>" entered the game',
            'L 01/01/2026 - 14:00:02: [fixture_vgui_guard.amxx] FIXTURE_MOTD_FINAL observed=1',
            'L 01/01/2026 - 14:00:02: "UnitPlayer<7><STEAM_ID_LAN><>" joined team "TERRORIST"',
            'L 01/01/2026 - 14:00:09: "UnitPlayer<7><STEAM_ID_LAN><TERRORIST>" disconnected',
        ]

    def write_json(self, name, value):
        raw = json.dumps(value).encode()
        (self.directory / name).write_bytes(raw)
        return verifier.digest(raw)

    def review(self, *, receipt_sha=None, server_sha=None):
        expected_receipt = self.write_json("result.json", self.receipt)
        expected_server = self.write_json("server-observation.json", self.server)
        with patch.object(verifier, "MOTD_REGIONS", self.regions):
            return verifier.review(self.directory, receipt_sha or expected_receipt, JOB_ID, server_sha or expected_server)

    def review_raw(self, *, server_log_sha=None, amxx_sha=None, error_files=0):
        receipt_sha = self.write_json("result.json", self.receipt)
        expected_amxx = self.write_json("amxx-errors.json", {"errorFiles": error_files})
        log = ("\r\n".join(self.log) + "\r\n").encode()
        (self.directory / "server-final.log").write_bytes(log)
        with patch.object(verifier, "MOTD_REGIONS", self.regions):
            return verifier.review(self.directory, receipt_sha, JOB_ID, fixture_evidence=self.directory,
                                   server_log_sha=server_log_sha or verifier.digest(log),
                                   amxx_errors_sha=amxx_sha or expected_amxx)

    def test_valid(self):
        result = self.review()
        self.assertEqual(result["framesSha256"], [self.before_sha, self.after_sha])
        self.assertTrue(result["serverObservationVerified"])
        self.assertTrue(result["visualReviewRequired"])
        self.assertFalse(result["firstSpawnAccepted"])

    def test_reversed_timing(self):
        self.timing["afterFrameObservedMs"] = 100
        with self.assertRaisesRegex(ValueError, "ordering"):
            self.review()

    def test_click_on_stale_frame(self):
        self.timing.update(clickStartedMs=1050, clickObservedMs=1150, afterFrameObservedMs=1700)
        with self.assertRaisesRegex(ValueError, "freshness"):
            self.review()

    def test_duplicate_frame(self):
        (self.directory / "image-2.bin").write_bytes(self.before)
        self.receipt["images"][1]["sha256"] = self.before_sha
        with self.assertRaisesRegex(ValueError, "post-frame"):
            self.review()

    def test_replaced_frame(self):
        (self.directory / "image-1.bin").write_bytes(self.after)
        with self.assertRaisesRegex(ValueError, "Frame 1.*digest"):
            self.review()

    def test_wrong_receipt_digest(self):
        with self.assertRaisesRegex(ValueError, r"SHA-256 differs: result\.json"):
            self.review(receipt_sha="0" * 64)

    def test_uncertain_cleanup(self):
        self.receipt["cleanupVerified"] = False
        with self.assertRaisesRegex(ValueError, "cleanup"):
            self.review()

    def test_automatic_claim_refused(self):
        self.receipt["acceptancePassed"] = True
        with self.assertRaisesRegex(ValueError, "scope"):
            self.review()

    def test_other_map(self):
        self.receipt["fixture"]["map"] = "de_inferno"
        with self.assertRaisesRegex(ValueError, "scope"):
            self.review()

    def test_other_job(self):
        self.receipt["id"] = "20000000-0000-4000-8000-000000000002"
        with self.assertRaisesRegex(ValueError, "job ID"):
            self.review()

    def test_missing_server_confirmation(self):
        del self.server["team"]
        with self.assertRaisesRegex(ValueError, "Expected one server event: team"):
            self.review()

    def test_server_confirmation_outside_run(self):
        self.server["team"]["timesUtc"][0] = "01/01/2026 - 14:00:08"
        with self.assertRaisesRegex(ValueError, "client run window"):
            self.review()

    def test_wrong_server_observation_digest(self):
        with self.assertRaisesRegex(ValueError, r"SHA-256 differs: server-observation\.json"):
            self.review(server_sha="0" * 64)

    def test_manual_guns_invocation_rejected(self):
        self.server["gunsInvocation"] = dict(count=1, timesUtc=["01/01/2026 - 14:00:03"])
        with self.assertRaisesRegex(ValueError, "zero server /guns invocations"):
            self.review()

    def test_raw_log_recreates_projection_and_keeps_identity_private(self):
        result = self.review_raw()
        self.assertTrue(result["sameServerClientVerified"])
        self.assertEqual(verifier.project_server_log(("\r\n".join(self.log)).encode(), 0), self.server)
        output = json.dumps(result)
        self.assertNotIn("UnitPlayer", output)
        self.assertNotIn("STEAM_ID_LAN", output)
        self.assertNotIn("192.0.2.1", output)

    def test_raw_log_rejects_missing_or_duplicate_team(self):
        team = self.log.pop(3)
        with self.assertRaisesRegex(ValueError, "one server event: team"):
            self.review_raw()
        self.log[3:3] = [team, team]
        with self.assertRaisesRegex(ValueError, "one server event: team"):
            self.review_raw()

    def test_raw_log_rejects_reordered_events_in_same_second(self):
        self.log[2], self.log[3] = self.log[3], self.log[2]
        with self.assertRaisesRegex(ValueError, "event ordering"):
            self.review_raw()

    def test_raw_log_rejects_events_from_another_client(self):
        self.log[3] = self.log[3].replace("<7>", "<8>")
        with self.assertRaisesRegex(ValueError, "different clients"):
            self.review_raw()

    def test_raw_log_rejects_wrong_pins(self):
        with self.assertRaisesRegex(ValueError, r"SHA-256 differs: server-final\.log"):
            self.review_raw(server_log_sha="0" * 64)
        with self.assertRaisesRegex(ValueError, r"SHA-256 differs: amxx-errors\.json"):
            self.review_raw(amxx_sha="0" * 64)

    def test_raw_log_rejects_amxx_errors(self):
        with self.assertRaisesRegex(ValueError, "zero AMXX error files"):
            self.review_raw(error_files=1)

    def test_raw_log_rejects_manual_guns_evidence(self):
        prefix = "L 01/01/2026 - 14:00:03: "
        for event in ('"UnitPlayer<7><STEAM_ID_LAN><TERRORIST>" say_team "/guns"',
                      "[fixture_vgui_guard.amxx] FIXTURE_GUNS_START mp5=1 usp=1"):
            with self.subTest(event=event):
                self.log.insert(4, prefix + event)
                try:
                    with self.assertRaisesRegex(ValueError, "zero server /guns invocations"):
                        self.review_raw()
                finally:
                    self.log.pop(4)

    def test_mixed_or_partial_server_inputs_are_refused(self):
        with self.assertRaisesRegex(ValueError, "both raw evidence digests"):
            verifier.review(self.directory, "0" * 64, JOB_ID, fixture_evidence=self.directory)
        with self.assertRaisesRegex(ValueError, "either the observation digest"):
            verifier.review(self.directory, "0" * 64, JOB_ID, "0" * 64, fixture_evidence=self.directory,
                            server_log_sha="0" * 64, amxx_errors_sha="0" * 64)

    def test_terminal_failure_is_reported_by_cli(self):
        self.receipt.update(status="uncertain_error", failureCode="lan_welcome_observation_failed")
        receipt_sha = self.write_json("result.json", self.receipt)
        command = [sys.executable, "-B", str(VERIFIER), str(self.directory), "--job-id", JOB_ID,
                   "--receipt-sha256", receipt_sha, "--server-observation-sha256", "0" * 64]
        result = subprocess.run(command, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("lan_welcome_observation_failed", result.stderr)


if __name__ == "__main__":
    unittest.main()
