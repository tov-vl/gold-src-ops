"""Reduce one fixed Prometheus interval without exporting any individual samples."""
import json
import math
import urllib.parse

from sources import ACTIONS, container, docker, require, started, window

SELECTOR = 'goldsrcops_web_play_actions_total{job="goldsrcops",service_name="GoldSrcOps.Web"}'
STEP = 15


def vector(query, expr, end, grouped=False):
    result = {}
    for sample in query(expr, end):
        labels = sample["metric"]
        if grouped:
            require(set(labels) == {"action"} and labels["action"] in ACTIONS)
            key = labels["action"]
        else:
            require(labels.get("job") == "goldsrcops")
            key = "target"
        require(key not in result and sample["value"][0] == end)
        number = float(sample["value"][1])
        require(math.isfinite(number) and number >= 0)
        result[key] = number
    return result


def aggregate(query, start, end, web_continuous):
    hours = window(start, end)
    suffix = f"[{hours}h]"
    up = 'up{job="goldsrcops"}' + suffix
    series = SELECTOR + suffix
    low = vector(query, f"min_over_time({up})", end).get("target")
    polls = vector(query, f"count_over_time({up})", end).get("target")
    data = {action: {} for action in ACTIONS}
    for key, op, func in (("samples", "sum", "count_over_time"), ("streams", "count", "count_over_time"),
                          ("resets", "sum", "resets"), ("increase", "sum", "increase")):
        values = vector(query, f"{op} by (action) ({func}({series}))", end, True)
        for action in ACTIONS:
            data[action][key] = values.get(action)
    return dict(polls=polls, low=low, webContinuous=web_continuous, series=data)


def collect(start, end):
    prom = container("prometheus")
    web = container("web")
    before = started(web)

    def query(expr, stop):
        params = urllib.parse.urlencode(dict(query=expr, time=stop, timeout="6s"))
        url = "http://127.0.0.1:9090/api/v1/query?" + params
        payload = json.loads(docker("exec", prom, "/bin/wget", "-qO-", url))
        require(payload["status"] == "success" and not payload.get("warnings"))
        require(payload["data"]["resultType"] == "vector")
        return payload["data"]["result"]

    report = aggregate(query, start, end, before <= start)
    require(prom == container("prometheus") and web == container("web") and started(web) == before)
    return report
