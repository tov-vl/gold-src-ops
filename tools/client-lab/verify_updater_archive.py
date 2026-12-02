"""Verify an offline snapshot of one interrupted updater archive operation."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import stat
import sys


PACKAGE_LIMIT = 1_048_576
RECORD_LIMIT = 65_536
ID_PATTERN = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
HASH_PATTERN = re.compile(r"[0-9a-fA-F]{64}")


class ProofError(ValueError):
    """A missing or inconsistent part of the archive proof."""


def require(condition, reason):
    if not condition:
        raise ProofError(reason)


def file_metadata(path):
    info = path.lstat()
    require(not stat.S_ISLNK(info.st_mode) and not
            (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT),
            f"Linked evidence path: {path.name}.")
    return info


def directory_exists(path):
    try:
        info = file_metadata(path)
    except FileNotFoundError:
        return False
    require(stat.S_ISDIR(info.st_mode), f"Expected an evidence directory: {path.name}.")
    return True


def optional_file_exists(path):
    try:
        info = file_metadata(path)
    except FileNotFoundError:
        return False
    require(stat.S_ISREG(info.st_mode), f"Expected a regular evidence file: {path.name}.")
    return True


def read_bounded(path, limit):
    try:
        info = file_metadata(path)
    except FileNotFoundError:
        raise ProofError(f"Missing evidence file: {path.name}.") from None
    require(stat.S_ISREG(info.st_mode) and 0 < info.st_size <= limit,
            f"Invalid evidence file or size: {path.name}.")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    require(len(raw) == info.st_size, f"Evidence size changed during read: {path.name}.")
    return raw


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical_digest(value):
    return sha256(json.dumps(value, separators=(",", ":")).encode("utf-8")).upper()


def plan_snapshot_digest(pins, archive, inbox):
    snapshot = {name: pins[name].upper() for name in ("config", "state", "policy")}
    for label, entries in (("archive", archive), ("inbox", inbox)):
        rows = [
            {"id": identity, "packageSha256": package.upper(), "receiptSha256": receipt.upper()}
            for identity, (package, receipt) in sorted(entries.items())
        ]
        snapshot[label] = canonical_digest(rows)
    return canonical_digest(snapshot)


def digest_text(value):
    require(isinstance(value, str) and HASH_PATTERN.fullmatch(value), "Expected a SHA-256 digest.")
    return value.lower()


def operation_id(value):
    require(isinstance(value, str) and ID_PATTERN.fullmatch(value)
            and value != "00000000-0000-0000-0000-000000000000", "Expected an updater operation ID.")
    return value


def read_json(path, expected=None):
    raw = read_bounded(path, RECORD_LIMIT)
    if expected is not None:
        require(sha256(raw) == digest_text(expected), f"SHA-256 differs: {path.name}.")
    try:
        result = json.loads(raw)
    except (ValueError, RecursionError):
        raise ProofError(f"Invalid evidence JSON: {path.name}.") from None
    require(isinstance(result, dict), f"Expected an evidence object: {path.name}.")
    return result


def verify_entries(directory, public, entries, count, label):
    require(isinstance(entries, list) and len(entries) == count, f"Expected {count} manifest entries for {label}.")
    expected = {}
    for entry in entries:
        identity = operation_id(entry["id"])
        require(identity not in expected, f"Duplicate manifest identity: {identity}.")
        expected[identity] = (digest_text(entry["packageSha256"]), digest_text(entry["receiptSha256"]))
    filenames = {f"{identity}.json" for identity in expected}
    for path in directory.iterdir():
        require(path.name in filenames, f"Unexpected package entry in {label}.")
    total = 0
    for identity, (package_hash, receipt_hash) in expected.items():
        name = f"{identity}.json"
        package = read_bounded(directory / name, PACKAGE_LIMIT)
        require(sha256(package) == package_hash, f"Package SHA-256 differs: {identity}.")
        receipt = read_bounded(public / name, RECORD_LIMIT)
        require(sha256(receipt) == receipt_hash, f"Receipt SHA-256 differs: {identity}.")
        total += len(package)
    return expected, total


def verify_snapshot(snapshot, manifest, manifest_sha):
    snapshot = snapshot.absolute()
    for path in (*reversed(snapshot.parents), snapshot):
        require(directory_exists(path), "Snapshot directory is missing.")
    frozen = read_json(manifest, manifest_sha)
    require(type(frozen.get("schema")) is int and frozen["schema"] == 1, "Unsupported manifest schema.")
    identity = operation_id(frozen["id"])
    plan_id = operation_id(frozen["planId"])
    sequence = frozen["sequence"]
    require(identity != plan_id and type(sequence) is int and sequence >= 0, "Manifest operation binding differs.")
    plan_hash = digest_text(frozen["planSha256"])
    request_hash = digest_text(frozen["requestSha256"])
    updater = snapshot / "updater"
    private = updater / "private"
    public = updater / "public"
    inbox = updater / "inbox"
    lab = snapshot / "lab"
    for path in (updater, private, public, inbox, updater / "bin", lab):
        require(directory_exists(path), f"Missing snapshot directory: {path.name}.")
    pins = {}
    for name, path in (("config", updater / "bin" / "config.json"), ("state", private / "state.json"),
                       ("policy", lab / "policy.json")):
        pins[name] = sha256(read_bounded(path, RECORD_LIMIT))
        require(pins[name] == digest_text(frozen["pins"][name]),
                f"Predecessor SHA-256 differs: {name}.")
    plan = read_json(private / f"maintenance-plan-{plan_id}.json", plan_hash)
    require(plan.get("id") == plan_id and type(plan.get("sequence")) is int and plan["sequence"] == sequence,
            "Pinned plan identity or sequence differs.")
    claim = read_json(private / f"maintenance-request-{identity}.json")
    require(claim.get("id") == identity and digest_text(claim.get("requestSha256")) == request_hash,
            "Apply request claim differs.")
    binding = {"id": identity, "planId": plan_id, "planSha256": plan_hash.upper()}
    for path in (private / "archive-maintenance-active.json", private / f"maintenance-used-plan-{plan_id}.json"):
        require(read_json(path) == binding, f"Maintenance record binding differs: {path.name}.")
    current = read_json(public / "state.json")
    require(current.get("sequence") == sequence and isinstance(current.get("blocked"), bool),
            "Public updater status differs from the predecessor.")
    archive = private / "completed-packages"
    held = private / f"completed-packages-held-{identity}"
    is_active, is_held = directory_exists(archive), directory_exists(held)
    require(is_active != is_held, "Expected exactly one archive location.")
    archive_entries, archive_bytes = verify_entries(held if is_held else archive, public, frozen["archive"], 128, "archive")
    inbox_entries, inbox_bytes = verify_entries(inbox, public, frozen["inbox"], 16, "inbox")
    require(archive_entries.keys().isdisjoint(inbox_entries), "Archive and inbox share a package identity.")
    require(digest_text(plan.get("snapshotSha256")) == plan_snapshot_digest(pins, archive_entries, inbox_entries).lower(),
            "Predecessor digest differs from the pinned plan.")
    marker = lab / "maintenance-revision-06.json"
    worker_marker = optional_file_exists(marker)
    if worker_marker:
        require(read_json(marker) == binding, "Worker marker binding differs.")
    terminal = public / f"maintenance-{identity}.json"
    receipt_present = optional_file_exists(terminal)
    if receipt_present:
        receipt = read_json(terminal)
        require(is_held and not worker_marker and receipt.get("id") == identity and receipt.get("planId") == plan_id
                and receipt.get("sequence") == sequence and receipt.get("operation") == "ApplyArchiveCapacity"
                and receipt.get("status") == "applied" and receipt.get("preserved") == 128,
                "Public apply receipt does not match the held archive.")
    if is_active:
        require(worker_marker and not receipt_present, "Archive in place has inconsistent maintenance records.")
        outcome = "archive-in-place"
    else:
        outcome = "held-with-applied-receipt" if receipt_present else "held-awaiting-receipt"
    return {
        "schema": 1,
        "outcome": outcome,
        "publishedBlocked": current["blocked"],
        "requiresOperatorReconciliation": True,
        "archivePackages": len(archive_entries),
        "archiveBytes": archive_bytes,
        "heldArchiveBytes": archive_bytes if is_held else 0,
        "inboxPackages": len(inbox_entries),
        "inboxBytes": inbox_bytes,
        "packageReceiptsVerified": len(archive_entries) + len(inbox_entries),
        "applyReceipt": "applied" if receipt_present else "missing",
        "workerMarkerPresent": worker_marker,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    args = parser.parse_args()
    try:
        result = verify_snapshot(args.snapshot, args.manifest, args.manifest_sha256)
    except ProofError as error:
        print(f"Updater archive evidence rejected: {error}", file=sys.stderr)
        return 1
    except (KeyError, TypeError):
        print("Updater archive evidence rejected: malformed evidence record.", file=sys.stderr)
        return 1
    except OSError:
        print("Updater archive evidence rejected: could not read the snapshot.", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
