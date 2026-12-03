"""Prepare offline updater archive evidence before Apply and bind its local claim."""

import argparse
import json
from pathlib import Path
import sys

from verify_updater_archive import (
    PACKAGE_LIMIT,
    RECORD_LIMIT,
    ProofError,
    digest_text,
    directory_exists,
    operation_id,
    optional_file_exists,
    plan_snapshot_digest,
    read_bounded,
    read_json,
    require,
    sha256,
)


PREDECESSOR_FIELDS = {"schema", "id", "planId", "planSha256", "sequence", "pins", "archive", "inbox"}


def inventory(directory, public, count):
    require(directory_exists(directory), f"Missing predecessor directory: {directory.name}.")
    entries = {}
    for path in directory.iterdir():
        require(len(entries) < count, f"Expected {count} packages in {directory.name}.")
        identity = operation_id(path.stem)
        require(path.name == f"{identity}.json", f"Unexpected package entry in {directory.name}.")
        package = sha256(read_bounded(path, PACKAGE_LIMIT))
        receipt = sha256(read_bounded(public / path.name, RECORD_LIMIT))
        entries[identity] = (package, receipt)
    require(len(entries) == count, f"Expected {count} packages in {directory.name}.")
    return entries


def manifest_rows(entries):
    return [
        {"id": identity, "packageSha256": package, "receiptSha256": receipt}
        for identity, (package, receipt) in sorted(entries.items())
    ]


def capture(snapshot, apply_id, plan_id, plan_sha):
    apply_id, plan_id = operation_id(apply_id), operation_id(plan_id)
    require(apply_id != plan_id, "Apply and Plan must have different identities.")
    plan_sha = digest_text(plan_sha)
    snapshot = snapshot.absolute()
    updater, lab = snapshot / "updater", snapshot / "lab"
    private, public = updater / "private", updater / "public"
    binary = updater / "bin"
    for path in (*reversed(snapshot.parents), snapshot, updater, private, public, binary, lab):
        require(directory_exists(path), "Predecessor snapshot directory is missing.")
    for path in (
        private / "active.json",
        private / "inbox-retirement-blocked.json",
        private / "archive-maintenance-active.json",
        private / f"maintenance-used-plan-{plan_id}.json",
        private / f"maintenance-request-{apply_id}.json",
        public / f"maintenance-{apply_id}.json",
        lab / "maintenance-revision-06.json",
        lab / "maintenance-revision-07.json",
    ):
        require(not optional_file_exists(path), f"Predecessor contains a maintenance record: {path.name}.")
    require(not directory_exists(private / f"completed-packages-held-{apply_id}"),
            "Predecessor contains a held archive for this Apply.")
    plan = read_json(private / f"maintenance-plan-{plan_id}.json", plan_sha)
    sequence = plan.get("sequence")
    require(plan.get("id") == plan_id and type(sequence) is int and sequence >= 0,
            "Pinned Plan identity or sequence differs.")
    status = read_json(public / "state.json")
    require(type(status.get("sequence")) is int and status["sequence"] == sequence and status.get("blocked") is False,
            "Predecessor public status is blocked or has a different sequence.")
    pins = {
        name: sha256(read_bounded(path, RECORD_LIMIT))
        for name, path in (("config", binary / "config.json"), ("state", private / "state.json"),
                           ("policy", lab / "policy.json"))
    }
    archive = inventory(private / "completed-packages", public, 128)
    inbox = inventory(updater / "inbox", public, 16)
    require(archive.keys().isdisjoint(inbox), "Archive and inbox share a package identity.")
    require(digest_text(plan.get("snapshotSha256")) == plan_snapshot_digest(pins, archive, inbox).lower(),
            "Predecessor digest differs from the pinned Plan.")
    return {
        "schema": 1,
        "id": apply_id,
        "planId": plan_id,
        "planSha256": plan_sha,
        "sequence": sequence,
        "pins": pins,
        "archive": manifest_rows(archive),
        "inbox": manifest_rows(inbox),
    }


def bind(predecessor, predecessor_sha, claim):
    manifest = read_json(predecessor, predecessor_sha)
    require(manifest.keys() == PREDECESSOR_FIELDS and type(manifest["schema"]) is int and manifest["schema"] == 1,
            "Expected an unbound predecessor manifest.")
    apply_id, plan_id = operation_id(manifest["id"]), operation_id(manifest["planId"])
    sender = read_json(claim)
    require(sender.get("id") == apply_id and sender.get("planId") == plan_id
            and sender.get("operation") == "ApplyArchiveCapacity", "Local Apply claim does not match the predecessor.")
    manifest["requestSha256"] = digest_text(sender.get("sha256"))
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    before = commands.add_parser("capture", help="Read a quiescent copy of the pre-Apply snapshot.")
    before.add_argument("snapshot", type=Path)
    before.add_argument("--apply-id", required=True)
    before.add_argument("--plan-id", required=True)
    before.add_argument("--plan-sha256", required=True)
    after = commands.add_parser("bind", help="Bind the pinned predecessor to the controller's local Apply claim.")
    after.add_argument("predecessor", type=Path)
    after.add_argument("--predecessor-sha256", required=True)
    after.add_argument("--claim", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.action == "capture":
            result = capture(args.snapshot, args.apply_id, args.plan_id, args.plan_sha256)
        else:
            result = bind(args.predecessor, args.predecessor_sha256, args.claim)
    except ProofError as error:
        print(f"Updater archive manifest rejected: {error}", file=sys.stderr)
        return 1
    except (KeyError, TypeError):
        print("Updater archive manifest rejected: malformed evidence record.", file=sys.stderr)
        return 1
    except OSError:
        print("Updater archive manifest rejected: could not read the evidence.", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
