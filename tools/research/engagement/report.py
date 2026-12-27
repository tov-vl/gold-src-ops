"""Build a read-only report or verify it offline from strictly bounded aggregates."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import checks
from render import markdown
from sources import require, window
import transport

ERRORS = (ValueError, KeyError, TypeError, IndexError, OverflowError, RecursionError)
LIMIT = 512 * 1024


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique(entries):
    data = dict(entries)
    require(len(data) == len(entries))
    return data


def minute(value):
    point = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(point.tzinfo is not None and not point.second and not point.microsecond)
    return int(point.timestamp())


def bounds(start, end, now):
    left, right = minute(start), minute(end)
    window(left, right)
    require(right + 40 <= now)
    return left, right


def collect(profile, pin, start, end, fetch=transport.fetch):
    total = window(start, end)
    values = {}
    for key, check in checks.CHECKS.items():
        try:
            candidate = fetch(profile, pin, key, start, end)
            check(candidate, total)
            values[key] = candidate
        except transport.Unavailable as exc:
            values[key] = dict(error=str(exc) if str(exc) in checks.FAILURES else "invalid-output")
        except ERRORS:
            values[key] = dict(error="invalid-projection")
    result = dict(schema="engagement-1", start=start, end=end, sources=values, restoredHours=[])
    checks.validate(result)
    return result


def files(report):
    checks.validate(report)
    raw = json.dumps(report, sort_keys=True, indent=2, allow_nan=False).encode() + b"\n"
    require(len(raw) <= LIMIT)
    view = markdown(report).encode("utf-8")
    outputs = {"report.json": raw, "report.md": view}
    manifest = "".join(f"{digest(blob)}  {name}\n" for name, blob in outputs.items())
    return {**outputs, "SHA256SUMS": manifest.encode("ascii")}


def save(folder, report):
    content = files(report)
    folder.mkdir(parents=True, exist_ok=False)
    for name, payload in content.items():
        with (folder / name).open("xb") as output:
            output.write(payload)


def replay(folder):
    require(folder.is_dir() and not folder.is_symlink())
    path = folder / "report.json"
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= LIMIT)
    result = json.loads(path.read_bytes(), object_pairs_hook=unique)
    for name, payload in files(result).items():
        target = folder / name
        require(not target.is_symlink() and target.is_file() and target.stat().st_size == len(payload))
        require(target.read_bytes() == payload)
    return result


def main(args=None):
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode", required=True)
    read = modes.add_parser("read", help="collect for a closed window of 1 to 168 hours")
    read.add_argument("--profile", type=Path, required=True)
    read.add_argument("--profile-sha256", required=True)
    read.add_argument("--start", help="ISO minute with UTC offset, inclusive for events", required=True)
    read.add_argument("--end", help="ISO minute with UTC offset, exclusive for events", required=True)
    read.add_argument("--checkpoint", type=Path, help="earlier report folder starting at the same time")
    read.add_argument("--out", type=Path, required=True)
    offline = modes.add_parser("verify", help="rebuild and verify a local result without network calls")
    offline.add_argument("folder", type=Path)
    opt = cli.parse_args(args)
    step = "local verification"
    try:
        if opt.mode == "verify":
            result = replay(opt.folder)
        else:
            step = "closed time bounds"
            start, end = bounds(opt.start, opt.end, time.time())
            step = "output folder already exists"
            require(not opt.out.exists() and not opt.out.is_symlink())
            step = "checkpoint"
            previous = replay(opt.checkpoint) if opt.checkpoint else None
            if previous:
                require(previous["start"] == start and previous["end"] < end)
                require("error" not in previous["sources"]["web"])
            step = "pinned SSH profile or interpreter flags"
            require(__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode)
            transport.pinned_route(opt.profile, opt.profile_sha256)
            step = "collection"
            result = collect(opt.profile, opt.profile_sha256, start, end)
            if previous and "error" not in result["sources"]["web"]:
                step = "checkpoint overlap or integrity"
                checks.restore_hours(result, previous)
            step = "write and verify"
            save(opt.out, result)
            require(replay(opt.out) == result)
        state = checks.assess(result)
        print(" | ".join(k + " " + ("ok" if ok else result["sources"][k].get("error", "partial"))
                         for k, ok in state.items()))
        print("Verified report.json, report.md and SHA256SUMS")
        return 0 if all(state.values()) else 2
    except (*ERRORS, OSError):
        print("Stopped during " + step, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
