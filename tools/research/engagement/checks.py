"""Validate the complete projection before saving or displaying any data."""
import math

from metrics import STEP
from polls import FIELDS
from sources import ACTIONS, HOUR, PAGES, SOURCES, require, window

FAILURES = ("ssh-transport", "ssh-unavailable", "timeout", "remote-exit", "result-limit",
            "source", "format", "invalid-output", "invalid-projection")
WEB_FIELDS = {"access", "bytes", "unparsed", "covered", "get", "non200", "automated", "other",
              "redirect", "http308", "client_error", "server_error", "other_status",
              "english", "default_ru", "unknown_lang", *PAGES,
              *("src_" + s for s in SOURCES), *("to_" + s for s in SOURCES)}


def integer(number, ceiling=10**9):
    require(type(number) is int and 0 <= number <= ceiling)


def exact(value, keys):
    require(type(value) is dict and value.keys() == set(keys))


def validate_hour(row):
    require(type(row) is dict and row.keys() <= WEB_FIELDS)
    for count in row.values():
        integer(count)

    def count(names):
        return sum(row.get(k, 0) for k in names)

    pages = count(PAGES)
    require(count(("redirect", "client_error", "server_error", "other_status")) == row.get("non200", 0))
    require(row.get("http308", 0) <= row.get("redirect", 0))
    require(pages + count(("automated", "other", "non200")) == count(("get",)))
    require(row.get("get", 0) <= row.get("access", 0))
    require(pages == count("src_" + s for s in SOURCES))
    require(row.get("guide", 0) == count("to_" + s for s in SOURCES))
    require(all(row.get("to_" + s, 0) <= row.get("src_" + s, 0) for s in SOURCES))
    require(row.get("guide", 0) == count(("english", "default_ru", "unknown_lang")))
    if "covered" in row:
        require(row["covered"] == 1 and row.get("access", 0) > 0 and not row.get("unparsed"))
        require(row.get("bytes", 0) > 0)


def web(value, hours):
    exact(value, ("hours", "standardLimits"))
    require(type(value["standardLimits"]) is bool)
    require(type(value["hours"]) is list and len(value["hours"]) == hours)
    for row in value["hours"]:
        validate_hour(row)


def metrics(value, _hours):
    exact(value, ("polls", "low", "webContinuous", "series"))
    require(type(value["webContinuous"]) is bool)
    exact(value["series"], ACTIONS)
    values = [value["polls"], value["low"]]
    for v in value["series"].values():
        exact(v, ("samples", "streams", "resets", "increase"))
        values.extend((v["samples"], v["streams"], v["resets"]))
        n = v["increase"]
        require(n is None or (type(n) in (float, int) and 0 <= n < 10**12 and math.isfinite(n)))
    for n in values:
        require(n is None or (type(n) in (float, int) and 0 <= n <= 10**9 and n == int(n)))
    require(value["low"] in (None, 0, 1))


def polls(value, hours):
    exact(value, FIELDS)
    for key in FIELDS:
        if key != "peak":
            integer(value[key])
    v = value
    require(v["sources"] <= 1 and (v["sources"] == 1) == bool(v["polls"] + v["rounds"]))
    require(v["minutes"] <= min(v["polls"], hours * 60))
    require(bool(v["minutes"]) == bool(v["polls"]))
    valid = v["good"] - v["uncertain"]
    require(v["shared"] <= v["active"] <= valid <= v["good"] <= v["polls"])
    require(v["with_bots"] <= valid)
    if valid:
        integer(v["peak"], 255)
        require((v["peak"] >= 1) == bool(v["active"]) and (v["peak"] >= 2) == bool(v["shared"]))
    else:
        require(v["peak"] is None)
    require(v["rounds_nonbot"] <= v["rounds_occupied"] <= v["rounds"])
    require(v["rounds_nonbot"] + v["rounds_unknown"] <= v["rounds"])


def journal(value, hours):
    exact(value, ("before", "after", "hours", "observed"))
    require(type(value["before"]) is type(value["after"]) is bool)
    integer(value["hours"], hours)
    integer(value["observed"], 180000)
    require(value["hours"] > 0 or value["observed"] == 0)


CHECKS = {"web": web, "metrics": metrics, "polls": polls, "journal": journal}


def validate(report):
    exact(report, ("schema", "start", "end", "sources", "restoredHours"))
    require(report["schema"] == "engagement-1")
    hours = window(report["start"], report["end"])
    exact(report["sources"], CHECKS)
    for key, check in CHECKS.items():
        data = report["sources"][key]
        if type(data) is dict and "error" in data:
            exact(data, ("error",))
            require(data["error"] in FAILURES)
        else:
            check(data, hours)
    restored = report["restoredHours"]
    require(type(restored) is list and len(restored) <= hours)
    for index in restored:
        integer(index, hours - 1)
        require(report["sources"]["web"]["hours"][index].get("covered") == 1)
    require(restored == sorted(set(restored)))


def restore_hours(report, earlier):
    """Reuse complete earlier hours only. Do not mix different reductions of overlapping data."""
    validate(report)
    validate(earlier)
    require(earlier["start"] == report["start"] and earlier["end"] < report["end"])
    current = report["sources"]["web"]
    history = earlier["sources"]["web"]
    require("error" not in current and "error" not in history)
    for i, old in enumerate(history["hours"]):
        if not old.get("covered"):
            continue
        new = current["hours"][i]
        if new.get("covered"):
            require(old == new)
        else:
            # Even a partially retained hour must be consistent with the checkpoint.
            require(all(old.get(k, 0) >= n for k, n in new.items()))
            current["hours"][i] = old.copy()
            report["restoredHours"].append(i)
    current["standardLimits"] &= history["standardLimits"]
    validate(report)


def complete_metrics(data, hours):
    """Apply the same all-or-nothing coverage test to one validated process window."""
    expected = hours * HOUR // STEP
    return (data["webContinuous"] and data["polls"] == expected and data["low"] == 1
            and all(x["samples"] == expected and x["streams"] == 1 and x["resets"] == 0
                    and x["increase"] is not None for x in data["series"].values()))


def assess(report):
    validate(report)
    sources = report["sources"]
    hours = (report["end"] - report["start"]) // HOUR
    result = {}
    for key, data in sources.items():
        if "error" in data:
            result[key] = False
        elif key == "web":
            result[key] = all(h.get("covered") for h in data["hours"])
        elif key == "polls":
            result[key] = (data["minutes"] == data["polls"] == data["good"] == hours * 60
                           and not data["uncertain"] and not data["rounds_unknown"])
        elif key == "journal":
            result[key] = data["before"] and data["after"] and data["hours"] == hours
        else:
            result[key] = complete_metrics(data, hours)
    return result
