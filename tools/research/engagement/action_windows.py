"""Read one closed Web action interval or review pinned captures offline across restarts."""
import argparse
import datetime as dt
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import checks
from metrics import STEP
from render import BUTTONS, action_block, number, stamp
import report
from sources import ACTIONS, HOUR, require, window
import transport

MAX_BYTES = 16 * 1024


def intervals(start, end, restarts):
    """Exclude exactly the named UTC hours, including adjacent restart hours."""
    window(start, end)
    require(start % HOUR == 0 and restarts == sorted(set(restarts)))
    left = start
    spans = []
    for stop in restarts:
        require(left <= stop < end and stop % HOUR == 0)
        if left < stop:
            spans.append((left, stop))
        left = stop + HOUR
    if left < end:
        spans.append((left, end))
    require(spans)
    return spans


def load_capture(raw, now):
    require(len(raw) <= MAX_BYTES)
    item = json.loads(raw, object_pairs_hook=report.unique)
    checks.exact(item, ("status", "start", "end", "received", "data"))
    start, end = item["start"], item["end"]
    hours = window(start, end)
    require(item["status"] == "aggregates" and start % HOUR == 0)
    received = dt.datetime.fromisoformat(item["received"])
    require(received.tzinfo is not None and end + 40 <= received.timestamp() <= now)
    checks.metrics(item["data"], hours)
    return (start, end), item["data"]


def capture(opt):
    start, end = report.bounds(opt.start, opt.end, time.time())
    require(start % HOUR == 0 and not opt.out.exists() and not opt.out.is_symlink())
    require(opt.out.parent.is_dir() and not opt.out.parent.is_symlink())
    require(__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode)
    data = transport.fetch(opt.profile, opt.profile_sha256, "metrics", start, end)
    item = dict(status="aggregates", start=start, end=end, data=data,
                received=dt.datetime.now(dt.timezone.utc).isoformat())
    raw = json.dumps(item, allow_nan=False, sort_keys=True, indent=2).encode() + b"\n"
    load_capture(raw, time.time())
    with opt.out.open("xb") as target:
        target.write(raw)
    require(opt.out.read_bytes() == raw)
    print("SHA-256", report.digest(raw))
    ok = checks.complete_metrics(data, window(start, end))
    print("Coverage verified" if ok else "Incomplete coverage. Estimates withheld.")
    return 0 if ok else 2


def review(start, end, restarts, saved, now):
    spans = intervals(start, end, restarts)
    require(len(saved) <= len(spans))
    groups = {}
    for location, pin in saved:
        path = Path(location)
        require(path.is_file() and not path.is_symlink() and path.stat().st_size <= MAX_BYTES)
        raw = path.read_bytes()
        require(report.digest(raw) == pin)
        span, data = load_capture(raw, now)
        require(span in spans and span not in groups)
        groups[span] = data

    lines = ["# JOIN-5. Действия по периодам работы Web", "",
             "Время московское. Prometheus учитывает отсчеты после начала интервала и до его конца включительно.",
             "Исключенные часы начинаются в " + ", ".join(map(stamp, restarts)) + ".", "",
             "| Период | Часы | Опросы Prometheus | Покрытие | " + " | ".join(BUTTONS) + " |",
             "| --- | ---: | ---: | --- |" + " ---: |" * len(ACTIONS)]
    verified = 0
    details = []
    for left, right in spans:
        hours = window(left, right)
        data = groups.get((left, right))
        expected = hours * HOUR // STEP
        estimates = ["н/д"] * len(ACTIONS)
        polls = f"план {number(expected)}"
        if data is None:
            state = "ожидается" if right + 40 > now else "нет данных"
        else:
            polls = f"{number(data['polls'])} из {number(expected)}"
            if checks.complete_metrics(data, hours):
                state = "проверено"
                verified += hours
                estimates = [number(data["series"][action]["increase"]) for action in ACTIONS]
            else:
                state = "неполное"
                details.extend(["", f"## Проверка интервала с {stamp(left)} МСК", ""])
                details.extend(action_block(data, right - left, False))
        cells = [f"{stamp(left)} - {stamp(right)}", str(hours), polls, state, *estimates]
        lines.append("| " + " | ".join(cells) + " |")

    eligible = window(start, end) - len(restarts)
    lines += ["", f"Проверено {verified} из {eligible} ч вне перезапусков. Исключено часов - {len(restarts)}.",
              "Прирост каждого счетчика показан отдельно по интервалам. Общий итог не рассчитывается.",
              "Нажатие Steam не подтверждает вход в игру. Повторные действия одного человека учитываются."]
    return "\n".join(lines + details), verified == eligible


def main(args=None):
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    modes = cli.add_subparsers(dest="mode", required=True)
    read = modes.add_parser("capture", help="read only the five action counters", allow_abbrev=False)
    read.add_argument("--profile", type=Path, required=True)
    read.add_argument("--profile-sha256", required=True)
    read.add_argument("--out", type=Path, required=True)
    offline = modes.add_parser("review", help="verify locally without contacting either host", allow_abbrev=False)
    offline.add_argument("--restart-hour", action="append", required=True)
    offline.add_argument("--saved", nargs=2, metavar=("CAPTURE", "SHA256"), action="append", required=True)
    for mode in (read, offline):
        mode.add_argument("--start", required=True)
        mode.add_argument("--end", required=True)
    opt = cli.parse_args(args)
    try:
        if opt.mode == "capture":
            return capture(opt)
        output, complete = review(report.minute(opt.start), report.minute(opt.end),
                                  [report.minute(t) for t in opt.restart_hour], opt.saved, time.time())
        print(output)
        return 0 if complete else 2
    except (*report.ERRORS, OSError, transport.Unavailable):
        print("Stopped. Check the time bounds, inputs, integrity and source availability.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
