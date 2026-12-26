"""Controller-only rotation evidence. No SSH, signing key, task, game or network."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
try:
    import verify_archive_rotation as review
finally:
    sys.path.pop(0)


PLAN = "10000000-0000-4000-8000-000000000001"
APPLY = "20000000-0000-4000-8000-000000000002"
START = "2026-01-02T03:04:05.0012345Z"
END = "2026-01-02T03:05:07.0012345Z"
EXPIRY = "2026-01-02T05:04:05.0012345Z"


def write(path, obj):
    path.write_text(json.dumps(obj), encoding="utf-8")


class RotationReceiptTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name) / "attempt"
        self.observed = self.root.with_name("observed")
        self.root.mkdir()
        self.observed.mkdir()
        self.create_attempt()

    def create_attempt(self, archive="Requests", original=3, inbox=4):
        self.record = self.root / "rotation.json"
        write(self.record, dict(archive=archive, planId=PLAN, applyId=APPLY, sequence=8, originalClaims=original))
        self.pin = review.sha256(self.record.read_bytes())
        shared = dict(sequence=8, archiveSha256="A"*64, receiptsSha256="B"*64, snapshotSha256="C"*64)
        if archive == "Requests":
            shared["originalClaims"] = original
        for phase, identity in (("Plan", PLAN), ("Apply", APPLY)):
            first = phase == "Plan"
            op = phase + archive
            data = dict(id=identity, operation=op, utc=START if first else END)
            frame = "D"*64 if first else "E"*64
            write(self.root / f"{identity}.claim.json", dict(data, planId="" if first else PLAN, sha256=frame))
            write(self.root / f"{identity}.staged.json", dict(id=identity, status="staged", sha256=frame))
            proof = dict(data, **shared)
            if first:
                proof.update(archived=128, eligible=0, inboxEntries=inbox, planSha256="F"*64,
                             status="planned", expiresUtc=EXPIRY)
            else:
                proof.update(planId=PLAN, status="applied", preserved=128)
            for directory in (self.root, self.observed):
                write(directory / f"{identity}.result.json", proof)
        self.plan = self.root / f"{PLAN}.result.json"
        self.apply = self.root / f"{APPLY}.result.json"

    def review(self, observed=False):
        result = review.verify_rotation(self.root, self.pin, self.observed if observed else None)
        self.assertFalse(result["automaticRetryAllowed"])
        return result

    def run_cli(self):
        return subprocess.run([sys.executable, "-B", str(TOOLS / "verify_archive_rotation.py"),
                               str(self.root), "--rotation-sha256", self.pin], text=True,
                              capture_output=True, timeout=10, check=False)

    def test_completed_attempts_require_matching_receipts_and_do_not_mutate_evidence(self):
        for kind, original, inbox in (("Requests", 3, 4), ("Requests", 0, 0), ("Packages", 0, 16)):
            with self.subTest(kind=kind, original=original):
                self.create_attempt(kind, original, inbox)
                before = {p: p.read_bytes() for p in self.root.parent.glob("*/*")}
                report = self.review(True)
                self.assertEqual((report["outcome"], report["preserved"]), ("applied", 128))
                self.assertFalse(report["requiresReview"])
                self.assertEqual(self.run_cli().returncode, 0)
                self.assertEqual({p: p.read_bytes() for p in self.root.parent.glob("*/*")}, before)

    def test_claim_survives_lost_stage_and_apply_response(self):
        self.apply.unlink()
        (self.root / f"{APPLY}.staged.json").unlink()
        self.assertEqual(self.review()["outcome"], "apply-unknown")
        self.assertEqual(self.run_cli().returncode, 2)
        self.assertEqual(self.review(True)["outcome"], "applied")
        self.assertFalse(self.apply.exists())

    def test_absence_of_public_result_is_uncertain(self):
        self.apply.unlink()
        write(self.observed / self.apply.name, {"id": APPLY, "status": "not_reported"})
        self.assertEqual(self.review(True)["outcome"], "apply-unknown")
        for p in self.root.glob(APPLY + ".*"):
            p.unlink()
        self.assertEqual(self.review(True)["outcome"], "apply-unobserved")

    def test_plan_refusal_is_distinct_from_an_unobserved_plan(self):
        for p in self.root.glob(APPLY + ".*"):
            p.unlink()
        write(self.plan, dict(id=PLAN, operation="PlanRequests", status="rejected", sequence=8,
                              utc=START, reason="claim_missing"))
        self.assertEqual(self.review()["outcome"], "plan-rejected")
        self.plan.unlink()
        self.assertEqual(self.review()["outcome"], "plan-unknown")
        for p in self.root.glob(PLAN + ".*"):
            p.unlink()
        self.assertEqual(self.review()["outcome"], "plan-unobserved")

    def test_interruption_is_never_an_applied_receipt(self):
        for status in ("blocked_reconciliation", "rejected"):
            write(self.apply, dict(id=APPLY, operation="ApplyRequests", status=status, utc=END, sequence=8))
            result = self.review()
            self.assertTrue(result["requiresReview"])
            self.assertEqual(result["outcome"], "apply-" + status)
            self.assertIsNone(result["preserved"])

    def test_changed_evidence_fails_closed(self):
        for path, fields in (
            (self.root / f"{PLAN}.claim.json", {"operation": "PlanPackages", "planId": APPLY}),
            (self.root / f"{APPLY}.claim.json", {"planId": APPLY, "id": PLAN, "sha256": "B"*64}),
            (self.root / f"{APPLY}.staged.json", {"id": PLAN, "status": "rejected", "sha256": "A"*64}),
            (self.plan, {"archived": 127, "inboxEntries": 17, "eligible": 5, "originalClaims": 0,
                         "planSha256": "!"*64, "status": "rejected", "expiresUtc": START}),
            (self.apply, {"id": PLAN, "operation": "ApplyPackages", "preserved": 127, "originalClaims": 1,
                          "planId": APPLY, "sequence": True, "utc": EXPIRY,
                          **{k: "0"*64 for k in review.DIGESTS}}),
        ):
            original = path.read_bytes()
            for field, value in fields.items():
                with self.subTest(file=path.suffix, field=field):
                    write(path, {**json.loads(original), field: value})
                    with self.assertRaises(review.ProofError):
                        self.review()
                    path.write_bytes(original)

    def test_absent_claim_or_lost_result_cannot_contradict_saved_terminal_evidence(self):
        write(self.observed / self.apply.name, {"id": APPLY, "status": "not_reported"})
        with self.assertRaises(review.ProofError):
            self.review(True)
        with self.assertRaises(review.ProofError):
            review.verify_rotation(self.root, self.pin, self.root)
        (self.root / f"{APPLY}.claim.json").unlink()
        with self.assertRaises(review.ProofError):
            self.review()

    def test_malformed_or_ambiguous_evidence_is_not_disclosed(self):
        for raw in (b'{"id":"private","id":"duplicate"}', b"\xff", b" "*65537):
            self.plan.write_bytes(raw)
            proc = self.run_cli()
            self.assertEqual(proc.returncode, 1)
            for secret in ("private", str(self.root), PLAN, APPLY, "Traceback"):
                self.assertNotIn(secret, proc.stdout + proc.stderr)

    def test_rotation_pin_and_operation_ids_are_checked_before_result_lookup(self):
        with self.assertRaises(review.ProofError):
            review.verify_rotation(self.root, "F"*64)
        for value in ("../not-a-receipt", APPLY, "00000000-0000-0000-0000-000000000000"):
            write(self.record, dict(archive="Requests", planId=value, applyId=APPLY, sequence=8))
            with self.assertRaises(review.ProofError):
                review.verify_rotation(self.root)

    def test_fresh_results_have_to_agree_even_when_the_local_pair_matches(self):
        row = json.loads(self.apply.read_bytes())
        write(self.observed / self.apply.name, {**row, "snapshotSha256": "0"*64})
        with self.assertRaises(review.ProofError):
            self.review(True)

    def test_receipt_directories_cannot_mix_attempts_or_hide_partial_files(self):
        for directory in (self.root, self.observed):
            for name in ("30000000-0000-4000-8000-000000000003.claim.json", "partial.tmp"):
                with self.subTest(directory=directory.name, name=name):
                    extra = directory / name
                    write(extra, {})
                    with self.assertRaises(review.ProofError):
                        self.review(True)
                    extra.unlink()

    def test_no_lost_or_substituted_fresh_result(self):
        fresh = self.observed / self.apply.name
        fresh.unlink()
        with self.assertRaises(review.ProofError):
            self.review(True)
        for identity in (APPLY, PLAN):
            write(fresh, {"id": identity, "status": "not_reported"})
            with self.assertRaises(review.ProofError):
                self.review(True)

    def test_protocol_utc_precision_and_expiration_are_preserved(self):
        row = json.loads(self.apply.read_bytes())
        write(self.apply, {**row, "utc": "2026-01-02T05:04:05.0012344Z"})
        self.assertEqual(self.review()["outcome"], "applied")
        for invalid in ("2026-01-02T03:04:05.0012344Z", "2026-01-02T04:05Z",
                        "2026-01-02T04:05:06.12345678Z", "2026-01-02T04:05:06+01:00Z"):
            with self.subTest(utc=invalid), self.assertRaises(ValueError):
                write(self.apply, {**row, "utc": invalid})
                self.review()

    def test_powershell_trimming_fractional_zeroes_does_not_change_the_time(self):
        row = json.loads(self.plan.read_bytes())
        write(self.plan, {**row, "utc": START[:-2] + "0Z", "expiresUtc": EXPIRY[:19] + "Z"})
        observed = self.observed / self.plan.name
        fresh = {**row, "utc": START[:-2] + "Z", "expiresUtc": EXPIRY[:19] + ".0000000Z"}
        write(observed, fresh)
        self.assertEqual(self.review(True)["outcome"], "applied")
        for field in ("utc", "expiresUtc"):
            write(observed, {**fresh, field: fresh[field][:-2] + "9Z"})
            with self.assertRaises(review.ProofError):
                self.review(True)

    def test_success_receipt_cannot_mix_scopes_or_include_failure_metadata(self):
        self.create_attempt("Packages", 0, 0)
        for path, extra in ((self.plan, {"originalClaims": 1}), (self.plan, {"failureType": "IOError"}),
                            (self.apply, {"originalClaims": 0}), (self.apply, {"reason": "snapshot_drift"})):
            original = path.read_bytes()
            write(path, {**json.loads(original), **extra})
            with self.subTest(field=extra), self.assertRaises(review.ProofError):
                self.review()
            path.write_bytes(original)

    def test_legacy_rotation_without_original_count_remains_bounded(self):
        for kind, original in (("Requests", 0), ("Packages", 0), ("Requests", 3)):
            self.create_attempt(kind, original)
            handoff = json.loads(self.record.read_bytes())
            handoff.pop("originalClaims")
            write(self.record, handoff)
            self.pin = review.sha256(self.record.read_bytes())
            if original:
                with self.assertRaises(review.ProofError):
                    self.review()
            else:
                self.assertEqual(self.review()["outcome"], "applied")

    def test_new_attempt_binds_the_apply_claim_to_the_reviewed_plan(self):
        for kind in ("Requests", "Packages"):
            self.create_attempt(kind, 0)
            self.assertFalse(self.review()["planHashMatchesClaim"])
            handoff = {**json.loads(self.record.read_bytes()), "schema": 2}
            write(self.record, handoff)
            self.pin = review.sha256(self.record.read_bytes())
            claim_path = self.root / f"{APPLY}.claim.json"
            claim = json.loads(claim_path.read_bytes())
            for fields in ({}, {"planSha256": "1"*64}, {"planSha256": ["F"*64]}):
                write(claim_path, {**claim, **fields})
                with self.assertRaises(review.ProofError):
                    self.review(True)
            write(claim_path, {**claim, "planSha256": "F"*64})
            self.assertTrue(self.review(True)["planHashMatchesClaim"])
            self.apply.unlink()
            self.assertEqual(self.review()["outcome"], "apply-unknown")
            self.assertEqual(self.review(True)["outcome"], "applied")
            for phase in ("staged", "claim"):
                (self.root / f"{APPLY}.{phase}.json").unlink()
            result = self.review()
            self.assertFalse(result["planHashMatchesClaim"])
            self.assertEqual(result["outcome"], "apply-unobserved")

    def test_unknown_schema_cannot_be_read_as_a_historical_handoff(self):
        handoff = json.loads(self.record.read_bytes())
        for schema in (True, 1, 2.0, "2", 3, None):
            write(self.record, {**handoff, "schema": schema})
            with self.assertRaises(review.ProofError):
                review.verify_rotation(self.root)

    def test_no_external_process_needed_for_verification(self):
        with patch("subprocess.Popen", side_effect=AssertionError("unexpected child process")):
            self.assertEqual(self.review(True)["preserved"], 128)


if __name__ == "__main__":
    unittest.main()
