"""Read an offline updater snapshot and report a candidate archive return."""

import argparse
import json
from pathlib import Path
import sys

from verify_updater_archive import (
    ProofError,
    digest_text,
    operation_id,
    optional_file_exists,
    read_json,
    verify_snapshot,
)


def plan_restore(snapshot, manifest, manifest_sha):
    proof = verify_snapshot(snapshot, manifest, manifest_sha)
    frozen = read_json(manifest, manifest_sha)
    identity = operation_id(frozen["id"])
    decision = {
        "schema": 1,
        "applyId": identity,
        "manifestSha256": digest_text(manifest_sha),
        "proof": proof,
        "action": "preserve-for-reconciliation",
    }

    if proof["outcome"] != "held-awaiting-receipt":
        decision["reason"] = proof["outcome"]
        return decision

    if not proof["publishedBlocked"]:
        decision["reason"] = "published-block-unconfirmed"
        return decision

    private = snapshot / "updater" / "private"
    if proof["workerMarkerPresent"] or any(optional_file_exists(path) for path in (
        private / "active.json",
        private / "inbox-retirement-blocked.json",
        snapshot / "lab" / "maintenance-revision-07.json",
    )):
        decision["reason"] = "additional-maintenance-marker"
        return decision

    decision.update(
        action="review-held-archive-return",
        reason="verified-held-copy-without-apply-receipt",
        sourceRelative=f"updater/private/completed-packages-held-{identity}",
        destinationRelative="updater/private/completed-packages",
        requiresFreshQuiescence=True,
    )
    return decision


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    args = parser.parse_args()
    try:
        result = plan_restore(args.snapshot, args.manifest, args.manifest_sha256)
    except ProofError as error:
        print(f"Updater archive return evidence rejected: {error}", file=sys.stderr)
        return 1
    except (KeyError, TypeError):
        print("Updater archive return evidence rejected: malformed evidence record.", file=sys.stderr)
        return 1
    except OSError:
        print("Updater archive return evidence rejected: could not read the snapshot.", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
