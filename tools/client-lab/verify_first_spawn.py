"""Verify retained evidence for the isolated first-spawn MOTD scenario."""

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
import struct
import sys


FRAME_SIZE = 6_912_054
ROLES = ["welcome-before-ok", "after-welcome-ok"]
MOTD_REGIONS = (
    (354, 297, 315, 85, False, "cb9b8760f5b2940928049a850671497570e6849509df03fb9c16e4cac98a0916"),
    (350, 95, 375, 36, True, "4331cf4bcbd0a286b88ea4158f051a8669a010797f67921fd02f3cf4b35b3b69"),
    (494, 921, 46, 29, True, "61b53f5b9aec1e0bd9a4f81a5661fa098cf91242297364a381dbe58ed0adc373"),
)
SERVER_EVENTS = ("connected", "entered", "motd", "team", "disconnected")
SERVER_LOG_LINE = re.compile(rb"L (\d{2}/\d{2}/\d{4} - \d{2}:\d{2}:\d{2}): (.*)")
SERVER_PLAYER = re.compile(rb'"[^"\r\n]*<(\d+)><([^<>]*)><[^<>]*>" (.*)')
PLAYER_EVENTS = (
    ("connected", re.compile(rb'connected, address "[^"]+"')),
    ("entered", re.compile(rb"entered the game")),
    ("team", re.compile(rb'joined team "[^"]+"')),
    ("disconnected", re.compile(rb"disconnected")),
)
MOTD_MARKER = b"[fixture_vgui_guard.amxx] FIXTURE_MOTD_FINAL observed=1"
GUNS_MARKER = b"[fixture_vgui_guard.amxx] FIXTURE_GUNS_START "
GUNS_CHAT = re.compile(rb'say(?:_team)? "\s*/guns\s*"', re.IGNORECASE)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_bounded(path, count):
    require(not path.is_symlink() and path.is_file(), f"Missing or linked evidence file: {path.name}.")
    with path.open("rb") as stream:
        data = stream.read(count + 1)
    require(0 < len(data) <= count, f"Evidence exceeds size limit: {path.name}.")
    return data


def read_pinned(path, expected_sha, limit):
    require(re.fullmatch(r"[0-9a-fA-F]{64}", expected_sha), f"Invalid expected SHA-256: {path.name}.")
    raw = read_bounded(path, limit)
    require(digest(raw) == expected_sha.lower(), f"Evidence SHA-256 differs: {path.name}.")
    return raw


def read_pinned_json(path, expected_sha):
    raw = read_pinned(path, expected_sha, 65_536)
    try:
        result = json.loads(raw)
    except (ValueError, RecursionError):
        raise ValueError(f"Invalid evidence JSON: {path.name}.") from None
    require(isinstance(result, dict), f"Expected an evidence object: {path.name}.")
    return result


def matches_motd(data):
    for x, y, width, height, mask, expected in MOTD_REGIONS:
        region = bytearray()
        for row in range(y, y + height):
            position = 54 + ((1199 - row) * 1920 + x) * 3
            strip = data[position:position + width * 3]
            if mask:
                region.extend(pixel == (0, 176, 255) for pixel in zip(strip[0::3], strip[1::3], strip[2::3]))
            else:
                region.extend(strip)
        if digest(region) != expected:
            return False
    return True


def read_frame(directory, entry, number):
    data = read_bounded(directory / f"image-{number}.bin", FRAME_SIZE)
    frame_sha = digest(data)
    require(entry["number"] == number and entry["format"] == "bmp" and entry["source"] == "owned-client-dc"
            and (entry["width"], entry["height"]) == (1920, 1200) and entry["bytes"] == len(data) == FRAME_SIZE
            and frame_sha == entry["sha256"].lower(), f"Frame {number} identity, size or digest differs.")
    require(data[:2] == b"BM" and struct.unpack_from("<IIIIiiHHI", data, 2) ==
            (FRAME_SIZE, 0, 54, 40, 1920, 1200, 1, 24, 0), f"Frame {number} must be an original client-window BMP.")
    return data, frame_sha


def verify_server_observation(observation, result):
    started = datetime.fromisoformat(result["gameStartedUtc"].replace("Z", "+00:00"))
    completed = datetime.fromisoformat(result["completedUtc"].replace("Z", "+00:00"))
    require(started.utcoffset() == completed.utcoffset() == timedelta(0) and started < completed,
            "Expected an ordered UTC client run window.")
    moments = {}
    for name in SERVER_EVENTS:
        event = observation.get(name)
        require(isinstance(event, dict) and type(event.get("count")) is int and event["count"] == 1
                and isinstance(event.get("timesUtc"), list) and len(event["timesUtc"]) == 1
                and isinstance(event["timesUtc"][0], str), f"Expected one server event: {name}.")
        try:
            moments[name] = datetime.strptime(event["timesUtc"][0], "%m/%d/%Y - %H:%M:%S").replace(tzinfo=timezone.utc)
        except ValueError:
            raise ValueError(f"Invalid server timestamp: {name}.") from None
    # Server log timestamps have second precision. Disconnect can be logged after the client receipt.
    require(started.replace(microsecond=0) <= moments["connected"] <= moments["entered"] <= moments["team"] <= completed
            and moments["connected"] <= moments["motd"] <= completed
            and max(moments["team"], moments["motd"]) <= moments["disconnected"],
            "Server connection, MOTD, team and disconnect do not match the client run window.")
    invocation = observation.get("gunsInvocation")
    require(isinstance(invocation, dict) and type(invocation.get("count")) is int and invocation["count"] == 0
            and invocation.get("timesUtc") == [], "Expected zero server /guns invocations.")
    require(type(observation.get("pluginErrorFiles")) is int and observation["pluginErrorFiles"] == 0,
            "Expected zero AMXX error files.")


def project_server_log(raw, error_files):
    timestamps = {event: [] for event in (*SERVER_EVENTS, "gunsInvocation")}
    order = []
    clients = set()
    for line in raw.splitlines():
        entry = SERVER_LOG_LINE.fullmatch(line)
        if not entry:
            continue
        stamp, body = entry.groups()
        if body == MOTD_MARKER:
            event = "motd"
        elif body.startswith(GUNS_MARKER):
            event = "gunsInvocation"
        else:
            player = SERVER_PLAYER.fullmatch(body)
            if not player:
                continue
            slot, auth, message = player.groups()
            event = next((name for name, pattern in PLAYER_EVENTS if pattern.fullmatch(message)), None)
            if event:
                clients.add((slot, auth))
            elif GUNS_CHAT.fullmatch(message):
                event = "gunsInvocation"
            else:
                continue
        timestamps[event].append(stamp.decode("ascii"))
        if event != "gunsInvocation":
            order.append(event)
    for event in SERVER_EVENTS:
        require(len(timestamps[event]) == 1, f"Expected one server event: {event}.")
    require(len(clients) == 1, "Server events refer to different clients.")
    require(tuple(order) == SERVER_EVENTS, "Server log event ordering differs.")
    observation = {event: dict(count=len(values), timesUtc=values) for event, values in timestamps.items()}
    observation["pluginErrorFiles"] = error_files
    return observation


def review(directory, receipt_sha, job, server_sha=None, *, fixture_evidence=None, server_log_sha=None,
           amxx_errors_sha=None):
    raw_args = (fixture_evidence, server_log_sha, amxx_errors_sha)
    require((server_sha and not any(raw_args)) or (not server_sha and all(raw_args)),
            "Supply either the observation digest or the fixture evidence directory and both raw evidence digests.")
    require(re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", job), "Invalid expected job ID.")
    result = read_pinned_json(directory / "result.json", receipt_sha)
    require(result["id"] == job and result["action"] == "first-spawn-lan", "Receipt job ID or action differs.")
    failure_code = result.get("failureCode")
    if result["status"] != "autonomous_captured_unreviewed":
        code = failure_code if isinstance(failure_code, str) and re.fullmatch(r"[a-z0-9_]{1,80}", failure_code) else "unknown"
        raise ValueError(f"Receipt did not reach the two-frame capture stage ({code}).")
    require(result["fixture"]["map"] == "de_dust2" and type(result["fixture"]["players"]) is int
            and result["fixture"]["players"] == 0 and result["launchCommandDispatched"] is True
            and result["automaticRetryAllowed"] is False and result["acceptancePassed"] is False
            and result["panelVerified"] is False and result["cleanupVerified"] is True
            and result["configCleanupVerified"] is True and result["cleanup"] == {"game": "verified", "config": "verified"},
            "Terminal LAN scope or cleanup differs.")
    require(result["labels"] == ROLES and len(result["images"]) == 2, "Two ordered owned frames required.")
    evidence = result["diagnostics"]["lanWelcome"]
    require(evidence["schema"] == 1 and evidence["status"] == "frames_captured_unreviewed", "Unexpected evidence stage.")
    moments = [evidence[key] for key in ("connectionObservedMs", "bindingObservedMs", "beforeFrameObservedMs",
                                        "clickStartedMs", "clickObservedMs", "afterFrameObservedMs")]
    require(all(type(value) is int and 0 <= value < 70000 for value in moments) and moments == sorted(moments)
            and moments[-1] >= moments[-2] + 500 and moments[3] - moments[2] <= 1000
            and moments[3] < 69000, "Frame ordering or freshness differs.")
    (before, before_sha), (after, after_sha) = [
        read_frame(directory, entry, number) for number, entry in enumerate(result["images"], 1)]
    require(before_sha == evidence["clickFrameSha256"].lower() and before_sha != after_sha,
            "Click frame digest or post-frame identity differs.")
    require(matches_motd(before) and not matches_motd(after), "Expected exact MOTD only in the first frame.")
    if fixture_evidence:
        raw_log = read_pinned(fixture_evidence / "server-final.log", server_log_sha, 1_048_576)
        amxx = read_pinned_json(fixture_evidence / "amxx-errors.json", amxx_errors_sha)
        observation = project_server_log(raw_log, amxx.get("errorFiles"))
        server_proof = dict(serverLogSha256=server_log_sha.lower(), amxxErrorsSha256=amxx_errors_sha.lower(),
                            sameServerClientVerified=True)
    else:
        observation = read_pinned_json(directory / "server-observation.json", server_sha)
        server_proof = dict(serverObservationSha256=server_sha.lower())
    verify_server_observation(observation, result)
    return dict(jobId=job, receiptSha256=receipt_sha.lower(), framesSha256=[before_sha, after_sha],
                clickBoundToBeforeFrame=True, matchedMotdBefore=True, matchedMotdAfter=False,
                timesMs=dict(connectionObserved=moments[0], before=moments[2], clickStarted=moments[3],
                             clickObserved=moments[4], after=moments[5]),
                serverObservationVerified=True, visualReviewRequired=True, firstSpawnAccepted=False,
                **server_proof)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--job-id", required=True)
    parser.add_argument("--receipt-sha256", required=True)
    parser.add_argument("--server-observation-sha256")
    parser.add_argument("--fixture-evidence", type=Path)
    parser.add_argument("--server-log-sha256")
    parser.add_argument("--amxx-errors-sha256")
    args = parser.parse_args()
    try:
        result = review(args.directory, args.receipt_sha256, args.job_id, args.server_observation_sha256,
                        fixture_evidence=args.fixture_evidence, server_log_sha=args.server_log_sha256,
                        amxx_errors_sha=args.amxx_errors_sha256)
    except ValueError as error:
        print(f"First-spawn evidence rejected: {error}", file=sys.stderr)
        return 1
    except (AttributeError, KeyError, TypeError):
        print("First-spawn evidence rejected: malformed receipt or server observation.", file=sys.stderr)
        return 1
    except OSError:
        print("First-spawn evidence rejected: could not read the evidence files.", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
