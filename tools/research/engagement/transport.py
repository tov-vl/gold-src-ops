"""Read bounded aggregates over an operator-pinned SSH profile."""
import hashlib
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys


class Unavailable(Exception):
    """Only these local category names may leave the collector."""


def checked_file(path, digest):
    if not path.is_absolute() or path.is_symlink() or not path.is_file():
        raise ValueError("profile location")
    data = path.read_bytes()
    if not re.fullmatch("[0-9a-f]{64}", digest) or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("profile mismatch")
    return data


def pinned_route(path, digest):
    data = json.loads(checked_file(path, digest))
    config = data["acceptance"]
    ssh = Path(config["sshConfig"])
    checked_file(ssh, data["sshConfigSha256"].lower())
    aliases = dict(control=config["controlPlaneAlias"], game=config["gameAlias"])
    if len(set(aliases.values())) != 2 or not all(
        re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,80}", a) for a in aliases.values()
    ):
        raise ValueError("ssh alias")
    return ssh, aliases


def read_remote(profile, digest, source, start, end):
    if not (__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode):
        raise ValueError("use python -I -B")
    body = script(source, start, end)
    config, aliases = pinned_route(profile, digest)
    compile(body, "aggregate", "exec")
    # Only the local, reviewed collector and integer window bounds travel to the host.
    command = "sudo -n python3 -I -B -c " + shlex.quote(body)
    if len(command.encode()) > 27000:
        raise ValueError("collector size")
    args = ["ssh", "-4", "-F", str(config), "-n", "-tt",
            "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
            "-o", "UpdateHostKeys=no", "-o", "ClearAllForwardings=yes",
            "-o", "ConnectionAttempts=1", "-o", "ConnectTimeout=12",
            "-o", "ServerAliveInterval=8", "-o", "ServerAliveCountMax=3",
            aliases[ROLES[source]], command]
    try:
        proc = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, timeout=100)
    except subprocess.TimeoutExpired:
        raise Unavailable("timeout") from None
    except OSError:
        raise Unavailable("ssh-unavailable") from None
    if proc.returncode:
        # Never pass provider messages, logs, query output or tracebacks to the caller.
        if proc.returncode == 255:
            raise Unavailable("ssh-transport")
        raise Unavailable("remote-exit")
    if len(proc.stdout) > 251000:
        raise Unavailable("result-limit")
    try:
        payload = json.loads(proc.stdout)
    except (ValueError, RecursionError):
        raise Unavailable("invalid-output") from None
    if type(payload) is not dict:
        raise Unavailable("invalid-output")
    return payload


HERE = Path(__file__).resolve().parent
ROLES = {"web": "control", "metrics": "control", "polls": "control", "journal": "game"}


def script(source, start, end):
    from sources import window

    window(start, end)
    if source not in ROLES:
        raise ValueError("source")
    shared = (HERE / "sources.py").read_text(encoding="utf-8")
    probe = (HERE / (source + ".py")).read_text(encoding="utf-8")
    return (shared + "\nimport sys\nsys.modules['sources'] = sys.modules[__name__]\n" + probe
            + f"\nremote(collect, {start}, {end})\n")


def fetch(path, digest, source, start, end):
    payload = read_remote(path, digest, source, start, end)
    if set(payload) == {"error"} and payload["error"] in ("format", "timeout", "source"):
        raise Unavailable(payload["error"])
    if set(payload) != {"data", "start", "end"} or (payload["start"], payload["end"]) != (start, end):
        raise Unavailable("invalid-output")
    return payload["data"]
