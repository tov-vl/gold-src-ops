"""Reconcile one signed Client Lab rotation from saved receipts without dispatching anything."""

import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import sys

from verify_updater_archive import (
    ProofError, RECORD_LIMIT, digest_text, directory_exists, operation_id, optional_file_exists,
    read_bounded, require, sha256,
)


DIGESTS = ("archiveSha256", "receiptsSha256", "snapshotSha256")
UTC = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})(?:\.([0-9]{1,7}))?Z")


def unique_fields(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "Duplicate receipt field.")
    return result


def read_record(path, pin=None):
    raw = read_bounded(path, RECORD_LIMIT)
    if pin is not None:
        require(sha256(raw) == digest_text(pin), "Rotation record changed.")
    obj = json.loads(raw, object_pairs_hook=unique_fields)
    require(isinstance(obj, dict), "Expected a receipt object.")
    return obj


def check_directory(path):
    path = path.absolute()
    for part in (*reversed(path.parents), path):
        require(directory_exists(part), "Receipt directory missing.")


def check_names(root, observed, ids):
    results = {f"{identity}.result.json" for identity in ids}
    allowed = {"rotation.json"} | results | {
        f"{identity}.{phase}.json" for identity in ids for phase in ("claim", "staged")
    }
    require(all(p.name in allowed for p in root.iterdir()), "Unexpected attempt file.")
    if observed is not None:
        require(all(p.name in results for p in observed.iterdir()), "Unexpected observation file.")


def count(value, upper):
    require(type(value) is int and 0 <= value <= upper, "Invalid counter.")
    return value


def utc(value):
    match = isinstance(value, str) and UTC.fullmatch(value)
    require(match, "Expected a UTC timestamp.")
    # Windows round-trip strings can carry seven fractional digits. Keep the final 100 ns.
    return datetime.fromisoformat(match[1]), int((match[2] or "").ljust(7, "0"))


def comparable(receipt):
    # ConvertTo-Json may trim trailing fractional zeroes when it reads a timestamp as DateTime.
    fields = receipt.copy()
    times = {key: utc(fields.pop(key)) for key in ("utc", "expiresUtc") if key in fields}
    return times, json.dumps(fields, sort_keys=True, allow_nan=False)


def read_phase(root, observed, attempt, phase, plan=None):
    identity = attempt[phase + "Id"]
    operation = phase.title() + attempt["archive"]
    claim_path = root / f"{identity}.claim.json"
    stage_path = root / f"{identity}.staged.json"
    result_path = root / f"{identity}.result.json"
    claimed = optional_file_exists(claim_path)
    staged = optional_file_exists(stage_path)
    saved = read_record(result_path) if optional_file_exists(result_path) else None

    if observed is not None:
        current = read_record(observed / result_path.name)
        require(current.get("id") == identity, "Observed ID differs.")
        if current.get("status") == "not_reported":
            require(saved is None and set(current) == {"id", "status"}, "Stored receipt is no longer reported.")
        else:
            if saved is not None:
                require(comparable(current) == comparable(saved), "Stored and observed receipts differ.")
            saved = current

    if not claimed:
        require(not staged and saved is None, "Stage or result without a local claim.")
        return "unobserved", None

    claim = read_record(claim_path)
    expected_plan = attempt["planId"] if phase == "apply" else ""
    fields = {"id", "operation", "planId", "utc", "sha256"}
    if phase == "apply" and "schema" in attempt:
        fields.add("planSha256")
        require(plan is not None and plan["status"] == "planned" and "planSha256" in claim
                and digest_text(claim["planSha256"]) == digest_text(plan["planSha256"]),
                "Claim does not match the reviewed plan.")
    require(set(claim) == fields and claim["id"] == identity
            and claim["operation"] == operation and claim["planId"] == expected_plan,
            "Claim scope differs.")
    utc(claim["utc"])
    frame = digest_text(claim["sha256"])
    if staged:
        stage = read_record(stage_path)
        require(set(stage) == {"id", "status", "sha256"} and stage["id"] == identity
                and stage["status"] == "staged" and digest_text(stage["sha256"]) == frame,
                "Stage receipt differs.")
    # A transport interruption can leave a claim without any acknowledgement.
    # A missing receipt never authorizes another dispatch.
    if saved is None:
        return "unknown", None
    require(saved["id"] == identity and saved["operation"] == operation
            and count(saved["sequence"], 2**31 - 1) == attempt["sequence"], "Result scope differs.")
    utc(saved["utc"])
    success = "applied" if phase == "apply" else "planned"
    require(saved["status"] in (success, "rejected", "blocked_reconciliation"), "Unexpected result.")
    if saved["status"] == success:
        expected = {"id", "operation", "sequence", "status", "utc", *DIGESTS}
        if phase == "plan":
            expected.update(("archived", "eligible", "inboxEntries", "planSha256", "expiresUtc"))
        else:
            expected.update(("preserved", "planId"))
        if attempt["archive"] == "Requests":
            expected.add("originalClaims")
        require(set(saved) == expected, "Unexpected success fields.")
    return saved["status"], saved


def verify_rotation(root, rotation_sha=None, observed=None):
    check_directory(root)
    if observed is not None:
        check_directory(observed)
        require(not root.samefile(observed), "Separate observations required.")
    attempt = read_record(root / "rotation.json", rotation_sha)
    fields = {"archive", "planId", "applyId", "sequence"}
    if "schema" in attempt:
        require(type(attempt["schema"]) is int and attempt["schema"] == 2, "Unexpected rotation schema.")
        fields.update(("schema", "originalClaims"))
    elif "originalClaims" in attempt:
        fields.add("originalClaims")
    require(set(attempt) == fields, "Unexpected rotation fields.")
    archive = attempt["archive"]
    require(archive in ("Requests", "Packages"), "Unexpected archive.")
    count(attempt["sequence"], 2**31 - 1)
    require(operation_id(attempt["planId"]) != operation_id(attempt["applyId"]), "Duplicate operation ID.")
    check_names(root, observed, (attempt["planId"], attempt["applyId"]))
    original = count(attempt.get("originalClaims", 0), 8 if archive == "Requests" else 0)
    plan_status, plan = read_phase(root, observed, attempt, "plan")
    apply_status, result = read_phase(root, observed, attempt, "apply", plan)
    if plan_status != "planned":
        require(apply_status == "unobserved", "Apply evidence requires a confirmed plan.")
        outcome = "plan-" + plan_status
    else:
        require(count(plan["archived"], 128) == 128, "Plan does not cover a full generation.")
        count(plan["eligible"], count(plan["inboxEntries"], 16))
        digest_text(plan["planSha256"])
        require(utc(plan["expiresUtc"]) > utc(plan["utc"]), "Plan expiration differs.")
        for field in DIGESTS:
            digest_text(plan[field])
        if archive == "Requests":
            require(count(plan["originalClaims"], 8) == original, "Original claim count differs.")
        outcome = "apply-" + apply_status
        if apply_status == "applied":
            require(result["planId"] == attempt["planId"] and count(result["preserved"], 128) == plan["archived"],
                    "Applied generation differs.")
            require(utc(plan["utc"]) <= utc(result["utc"]) < utc(plan["expiresUtc"]), "Apply outside plan window.")
            for field in DIGESTS:
                require(digest_text(result[field]) == digest_text(plan[field]), "Generation digest differs.")
            if archive == "Requests":
                require(count(result["originalClaims"], 8) == original, "Applied claim count differs.")
            outcome = "applied"
    return {
        "schema": 1,
        "archive": archive,
        "sequence": attempt["sequence"],
        "outcome": outcome,
        "preserved": result["preserved"] if outcome == "applied" else None,
        "matchesObservation": observed is not None,
        "observedReceipts": sum(item is not None for item in (plan, result)) if observed is not None else 0,
        "rotationPinned": rotation_sha is not None,
        "planHashMatchesClaim": "schema" in attempt and apply_status != "unobserved",
        "requiresReview": outcome != "applied",
        "automaticRetryAllowed": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--rotation-sha256")
    parser.add_argument("--observations", type=Path)
    args = parser.parse_args()
    try:
        report = verify_rotation(args.directory, args.rotation_sha256, args.observations)
    except (ProofError, KeyError, TypeError, ValueError, RecursionError, OSError, OverflowError):
        print("Rotation evidence is incomplete or inconsistent. Preserve all records. Do not retry.", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    return 2 if report["requiresReview"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
