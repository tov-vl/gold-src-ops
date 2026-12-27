"""Count generic slot releases without copying messages or identifying players."""
import re

from sources import HOUR, lines, window


def aggregate(stream, start, end):
    activity = [0] * window(start, end)
    before = after = False
    drops = 0
    for row in stream:
        if not re.match(rb"^\d+\.\d+ ", row):
            if row.startswith(b"-- "):
                continue
            raise ValueError("unrecognized journal time")
        t = int(row.split(b".", 1)[0])
        if t < start:
            before = True
        elif t >= end:
            after = True
        else:
            activity[(t - start) // HOUR] += 1
            if re.search(rb"\bdropped .+ from server\b", row.split(b"]: ", 1)[-1], re.I):
                drops += 1
    return dict(observed=drops, hours=sum(bool(x) for x in activity), before=before, after=after)


def collect(start, end):
    limit = 180000
    feed = lines(["journalctl", "--no-pager", "--utc", "-u", "goldsrcops-gameserver.service",
                  "--since", "@" + str(start - 2 * HOUR), "--until", "@" + str(end + 2 * HOUR),
                  "-n", str(limit + 1), "-o", "short-unix"], limit=limit)
    return aggregate(feed, start, end)
