"""Shared readers for the host-local probes. Never print a raw provider response."""
import datetime as dt
import json
import re
import signal
import subprocess as sp
import time

HOUR = 3600
WEEK = 7 * 24 * HOUR
ACTIONS = ("guide_click", "steam_click", "command_copy", "invite_copy", "help_open")
SOURCES = ("none", "internal", "google", "yandex", "other_search", "cs_trackers",
           "hszn", "fragfps", "sourhost", "monwave", "other_catalog", "social", "other")
PAGES = ("home", "guide", "leaders")


def require(ok):
    if not ok:
        raise ValueError("unexpected data")


def window(start, end):
    require(type(start) == type(end) == int and 0 < start < end and end - start <= WEEK)
    require(start % 60 == 0 and (end - start) % HOUR == 0)
    return (end - start) // HOUR


def timestamp(text):
    # Docker uses UTC RFC3339Nano. Only the integer second picks the bucket.
    require(text.endswith("Z"))
    return int(dt.datetime.strptime(text[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp())


def docker(*args):
    return sp.check_output(["docker", *args], timeout=10, stderr=sp.DEVNULL).decode().strip()


def container(role):
    result = docker("ps", "--filter", "label=com.docker.compose.project=goldsrcops",
                    "--filter", "label=com.docker.compose.service=" + role, "--quiet", "--no-trunc").split()
    require(len(result) == 1 and re.fullmatch("[a-f0-9]{64}", result[0]))
    return result[0]


def started(cid):
    return timestamp(docker("inspect", "--format", "{{.State.StartedAt}}", cid))


def lines(args, *, limit, mixed=False):
    # Bound even malformed input and always reap the live reader on refusal.
    total = 0
    with sp.Popen(args, stdout=sp.PIPE, stderr=sp.STDOUT if mixed else sp.DEVNULL) as reader:
        try:
            for index in range(limit + 1):
                line = reader.stdout.readline(1024 * 1024)
                if not line:
                    break
                total += len(line)
                require(index < limit and total <= 128 * 1024 * 1024 and line.endswith(b"\n"))
                yield line
            require(reader.wait(timeout=5) == 0)
        finally:
            if reader.poll() is None:
                reader.kill()


def remote(collect, start, end):
    def deadline(*_):
        raise TimeoutError

    signal.signal(signal.SIGALRM, deadline)
    signal.alarm(80)
    try:
        window(start, end)
        require(end + 40 <= time.time())
        payload = collect(start, end)
        result = json.dumps(dict(start=start, end=end, data=payload), separators=(",", ":"), allow_nan=False)
        require(len(result) <= 250000)
    except Exception as exc:
        reason = "format"
        if isinstance(exc, (sp.TimeoutExpired, TimeoutError)):
            reason = "timeout"
        elif isinstance(exc, (OSError, sp.CalledProcessError)):
            reason = "source"
        result = json.dumps(dict(error=reason))
    finally:
        signal.alarm(0)
    print(result)
