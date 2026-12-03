"""Verify interrupted updater archive evidence on a synthetic copy."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


MODULE = Path(__file__).resolve().parents[1] / "verify_updater_archive.py"
CAPTURE = MODULE.with_name("capture_updater_archive_manifest.py")
RESTORE_PLAN = MODULE.with_name("plan_updater_archive_restore.py")
spec = importlib.util.spec_from_file_location("verify_updater_archive", MODULE)
archive_review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(archive_review)

APPLY_ID = "20000000-0000-4000-8000-000000000001"
PLAN_ID = "20000000-0000-4000-8000-000000000002"


class UpdaterArchiveReconciliationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="updater-archive-reconciliation-")
        self.addCleanup(temporary.cleanup)
        self.snapshot = Path(temporary.name)
        self.updater = self.snapshot / "updater"
        self.private = self.updater / "private"
        self.public = self.updater / "public"
        self.inbox = self.updater / "inbox"
        self.archive = self.private / "completed-packages"
        self.held = self.private / f"completed-packages-held-{APPLY_ID}"
        self.worker_marker = self.snapshot / "lab" / "maintenance-revision-06.json"
        self.apply_receipt = self.public / f"maintenance-{APPLY_ID}.json"
        self.manifest_path = self.snapshot / "expected-snapshot.json"
        for directory in (self.archive, self.public, self.inbox, self.updater / "bin", self.worker_marker.parent):
            directory.mkdir(parents=True, exist_ok=True)
        pinned = {
            "config": self.write_json(self.updater / "bin" / "config.json", {"enabled": True}),
            "state": self.write_json(self.private / "state.json", {"sequence": 142}),
            "policy": self.write_json(self.worker_marker.parent / "policy.json", {"fixture": True}),
        }
        archive = [self.write_package(number, self.archive) for number in range(1, 129)]
        inbox = [self.write_package(number, self.inbox) for number in range(129, 145)]
        snapshot = {name: digest.upper() for name, digest in pinned.items()}
        for label, rows in (("archive", archive), ("inbox", inbox)):
            normalized = [{**row, "packageSha256": row["packageSha256"].upper(),
                           "receiptSha256": row["receiptSha256"].upper()} for row in rows]
            snapshot[label] = self.compact_hash(normalized)
        plan_hash = self.write_json(self.private / f"maintenance-plan-{PLAN_ID}.json",
                                    {"id": PLAN_ID, "sequence": 142, "snapshotSha256": self.compact_hash(snapshot)})
        request_hash = "F" * 64
        self.binding = {"id": APPLY_ID, "planId": PLAN_ID, "planSha256": plan_hash.upper()}
        self.target_claim = self.private / f"maintenance-request-{APPLY_ID}.json"
        self.used_plan = self.private / f"maintenance-used-plan-{PLAN_ID}.json"
        self.active_record = self.private / "archive-maintenance-active.json"
        self.write_json(self.target_claim,
                        {"id": APPLY_ID, "requestSha256": request_hash})
        self.write_json(self.used_plan, self.binding)
        self.write_json(self.active_record, self.binding)
        self.write_json(self.worker_marker, self.binding)
        self.write_json(self.public / "state.json", {"sequence": 142, "blocked": True})
        self.manifest = {
            "schema": 1,
            "id": APPLY_ID,
            "planId": PLAN_ID,
            "planSha256": plan_hash,
            "requestSha256": request_hash,
            "sequence": 142,
            "pins": pinned,
            "archive": archive,
            "inbox": inbox,
        }

    @staticmethod
    def compact_hash(value):
        return archive_review.sha256(json.dumps(value, separators=(",", ":")).encode("utf-8")).upper()

    @staticmethod
    def write_json(path, value):
        raw = json.dumps(value).encode("utf-8")
        path.write_bytes(raw)
        return archive_review.sha256(raw)

    def write_package(self, number, directory):
        identity = f"30000000-0000-4000-8000-{number:012}"
        raw = f'{{"synthetic": {number}}}'.encode("ascii")
        name = f"{identity}.json"
        (directory / name).write_bytes(raw)
        package_hash = archive_review.sha256(raw)
        receipt_hash = self.write_json(self.public / name, {"id": identity, "sha256": package_hash})
        return {"id": identity, "packageSha256": package_hash, "receiptSha256": receipt_hash}

    def move_archive(self):
        self.archive.rename(self.held)
        self.worker_marker.unlink()

    def verify(self, manifest_hash=None):
        digest = self.write_json(self.manifest_path, self.manifest)
        return archive_review.verify_snapshot(self.snapshot, self.manifest_path, manifest_hash or digest)

    def prepare_predecessor(self):
        for path in (self.target_claim, self.used_plan, self.active_record, self.worker_marker):
            path.unlink()
        self.write_json(self.public / "state.json", {"sequence": 142, "blocked": False})

    @staticmethod
    def run_capture(*arguments):
        return subprocess.run([sys.executable, "-B", str(CAPTURE), *map(str, arguments)],
                              capture_output=True, text=True, timeout=30)

    def take_inventory(self, plan_sha=None):
        return self.run_capture("capture", self.snapshot, "--apply-id", APPLY_ID, "--plan-id", PLAN_ID,
                                "--plan-sha256", plan_sha or self.manifest["planSha256"])

    def run_restore_plan(self):
        digest = self.write_json(self.manifest_path, self.manifest)
        return subprocess.run(
            [sys.executable, "-B", str(RESTORE_PLAN), str(self.snapshot),
             "--manifest", str(self.manifest_path), "--manifest-sha256", digest],
            capture_output=True, text=True, timeout=30,
        )

    def get_restore_plan(self):
        result = self.run_restore_plan()
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def prepare_binding(self):
        self.prepare_predecessor()
        result = self.take_inventory()
        self.assertEqual(result.returncode, 0, result.stderr)
        manifest_path = self.snapshot / "predecessor.json"
        manifest_sha = self.write_json(manifest_path, json.loads(result.stdout))
        claim_path = self.snapshot / "sender.claim.json"
        sender = {"id": APPLY_ID, "planId": PLAN_ID, "operation": "ApplyArchiveCapacity", "sha256": "F" * 64}
        self.write_json(claim_path, sender)
        return manifest_path, manifest_sha, claim_path, sender

    def test_archive_in_place(self):
        proof = self.verify()
        self.assertEqual(proof["outcome"], "archive-in-place")
        self.assertTrue(proof["requiresOperatorReconciliation"])
        self.assertTrue(proof["publishedBlocked"])
        self.assertEqual(proof["heldArchiveBytes"], 0)
        self.assertEqual(proof["packageReceiptsVerified"], 144)

    def test_held_archive_without_receipt(self):
        self.move_archive()
        proof = self.verify()
        self.assertEqual(proof["outcome"], "held-awaiting-receipt")
        self.assertEqual(proof["heldArchiveBytes"], sum(path.stat().st_size for path in self.held.iterdir()))
        self.assertEqual(proof["applyReceipt"], "missing")

    def test_applied_receipt_still_requires_reconciliation(self):
        self.move_archive()
        self.write_json(self.apply_receipt, {"id": APPLY_ID, "planId": PLAN_ID, "sequence": 142,
                                             "operation": "ApplyArchiveCapacity", "status": "applied",
                                             "preserved": 128})
        proof = self.verify()
        self.assertEqual(proof["outcome"], "held-with-applied-receipt")
        self.assertTrue(proof["requiresOperatorReconciliation"])

    def test_changed_package_is_rejected(self):
        identity = self.manifest["archive"][0]["id"]
        (self.archive / f"{identity}.json").write_bytes(b"changed")
        with self.assertRaisesRegex(archive_review.ProofError, f"Package SHA-256 differs: {identity}"):
            self.verify()

    def test_missing_receipt_is_rejected(self):
        identity = self.manifest["archive"][0]["id"]
        (self.public / f"{identity}.json").unlink()
        with self.assertRaisesRegex(archive_review.ProofError, f"Missing evidence file: {identity}"):
            self.verify()

    def test_both_archive_locations_are_rejected(self):
        self.held.mkdir()
        with self.assertRaisesRegex(archive_review.ProofError, "exactly one archive location"):
            self.verify()

    def test_mismatched_active_record_is_rejected(self):
        self.write_json(self.private / "archive-maintenance-active.json", {})
        with self.assertRaisesRegex(archive_review.ProofError, "Maintenance record binding differs"):
            self.verify()

    def test_unpinned_manifest_is_rejected(self):
        with self.assertRaisesRegex(archive_review.ProofError, "SHA-256 differs: expected-snapshot"):
            self.verify("A" * 64)

    def test_self_consistent_manifest_for_another_predecessor_is_rejected(self):
        self.manifest["pins"]["policy"] = self.write_json(self.worker_marker.parent / "policy.json", {"changed": True})
        with self.assertRaisesRegex(archive_review.ProofError, "Predecessor digest differs from the pinned plan"):
            self.verify()

    def test_capture_bind_and_verify_after_interruption(self):
        manifest_path, manifest_sha, claim_path, _ = self.prepare_binding()
        result = self.run_capture("bind", manifest_path, "--predecessor-sha256", manifest_sha, "--claim", claim_path)
        self.assertEqual(result.returncode, 0, result.stderr)
        actual = json.loads(result.stdout)
        self.assertEqual(actual, {**self.manifest, "requestSha256": "f" * 64})
        self.write_json(self.target_claim, {"id": APPLY_ID, "requestSha256": "F" * 64})
        for path in (self.used_plan, self.active_record, self.worker_marker):
            self.write_json(path, self.binding)
        self.write_json(self.public / "state.json", {"sequence": 142, "blocked": True})
        self.move_archive()
        self.manifest = actual
        self.assertEqual(self.verify()["outcome"], "held-awaiting-receipt")

    def test_capture_rejects_snapshot_taken_after_apply_started(self):
        result = self.take_inventory()
        self.assertEqual(result.returncode, 1)
        self.assertIn("contains a maintenance record", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_capture_rejects_pending_package_maintenance(self):
        self.prepare_predecessor()
        self.write_json(self.private / "active.json", {"id": APPLY_ID})
        result = self.take_inventory()
        self.assertEqual(result.returncode, 1)
        self.assertIn("contains a maintenance record: active.json", result.stderr)

    def test_capture_rejects_unpinned_plan(self):
        self.prepare_predecessor()
        result = self.take_inventory("A" * 64)
        self.assertEqual(result.returncode, 1)
        self.assertIn("SHA-256 differs: maintenance-plan", result.stderr)

    def test_capture_rejects_drift_after_plan(self):
        self.prepare_predecessor()
        identity = self.manifest["archive"][0]["id"]
        (self.archive / f"{identity}.json").write_bytes(b"changed")
        result = self.take_inventory()
        self.assertEqual(result.returncode, 1)
        self.assertIn("Predecessor digest differs from the pinned Plan", result.stderr)

    def test_bind_rejects_claim_for_another_plan(self):
        manifest_path, manifest_sha, claim_path, sender = self.prepare_binding()
        self.write_json(claim_path, {**sender, "planId": APPLY_ID})
        result = self.run_capture("bind", manifest_path, "--predecessor-sha256", manifest_sha, "--claim", claim_path)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Local Apply claim does not match the predecessor", result.stderr)

    def test_bind_rejects_changed_predecessor(self):
        manifest_path, manifest_sha, claim_path, _ = self.prepare_binding()
        changed = json.loads(manifest_path.read_bytes())
        self.write_json(manifest_path, {**changed, "sequence": 143})
        result = self.run_capture("bind", manifest_path, "--predecessor-sha256", manifest_sha, "--claim", claim_path)
        self.assertEqual(result.returncode, 1)
        self.assertIn("SHA-256 differs: predecessor.json", result.stderr)

    def test_bind_rejects_incomplete_predecessor(self):
        manifest_path, _, claim_path, _ = self.prepare_binding()
        incomplete = json.loads(manifest_path.read_bytes())
        del incomplete["archive"]
        digest = self.write_json(manifest_path, incomplete)
        result = self.run_capture("bind", manifest_path, "--predecessor-sha256", digest, "--claim", claim_path)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Expected an unbound predecessor manifest", result.stderr)

    def test_return_plan_names_only_the_verified_held_directory(self):
        self.move_archive()
        decision = self.get_restore_plan()
        self.assertEqual(decision["action"], "review-held-archive-return")
        self.assertTrue(decision["requiresFreshQuiescence"])
        self.assertEqual(decision["sourceRelative"], f"updater/private/completed-packages-held-{APPLY_ID}")
        self.assertEqual(decision["destinationRelative"], "updater/private/completed-packages")
        self.assertFalse(self.archive.exists())
        self.assertTrue(self.held.is_dir())
        self.assertTrue(self.active_record.is_file())

    def test_return_plan_preserves_in_place_archive(self):
        decision = self.get_restore_plan()
        self.assertEqual(decision["action"], "preserve-for-reconciliation")
        self.assertEqual(decision["reason"], "archive-in-place")
        self.assertNotIn("sourceRelative", decision)

    def test_return_plan_preserves_applied_archive_and_receipt(self):
        self.move_archive()
        self.write_json(self.apply_receipt, {"id": APPLY_ID, "planId": PLAN_ID, "sequence": 142,
                                             "operation": "ApplyArchiveCapacity", "status": "applied",
                                             "preserved": 128})
        decision = self.get_restore_plan()
        self.assertEqual(decision["action"], "preserve-for-reconciliation")
        self.assertEqual(decision["reason"], "held-with-applied-receipt")
        self.assertNotIn("destinationRelative", decision)

    def test_return_plan_preserves_held_archive_with_active_worker_marker(self):
        self.move_archive()
        self.write_json(self.worker_marker, self.binding)
        decision = self.get_restore_plan()
        self.assertEqual(decision["action"], "preserve-for-reconciliation")
        self.assertEqual(decision["reason"], "additional-maintenance-marker")

    def test_return_plan_preserves_held_archive_with_another_updater_lock(self):
        self.move_archive()
        self.write_json(self.private / "active.json", {})
        decision = self.get_restore_plan()
        self.assertEqual(decision["action"], "preserve-for-reconciliation")
        self.assertEqual(decision["reason"], "additional-maintenance-marker")

    def test_return_plan_requires_published_block(self):
        self.move_archive()
        self.write_json(self.public / "state.json", {"sequence": 142, "blocked": False})
        decision = self.get_restore_plan()
        self.assertEqual(decision["action"], "preserve-for-reconciliation")
        self.assertEqual(decision["reason"], "published-block-unconfirmed")

    def test_return_plan_rejects_both_archive_locations(self):
        self.move_archive()
        self.archive.mkdir()
        result = self.run_restore_plan()
        self.assertEqual(result.returncode, 1)
        self.assertIn("exactly one archive location", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_return_plan_rejects_mismatched_receipt(self):
        self.move_archive()
        self.write_json(self.apply_receipt, {"id": APPLY_ID, "planId": APPLY_ID, "sequence": 142,
                                             "operation": "ApplyArchiveCapacity", "status": "applied",
                                             "preserved": 128})
        result = self.run_restore_plan()
        self.assertEqual(result.returncode, 1)
        self.assertIn("Public apply receipt does not match", result.stderr)
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
