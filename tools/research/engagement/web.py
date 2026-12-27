"""Aggregate public page loads in the proxy process environment. Never inspect a client address."""
from collections import Counter
import json
import math
import re
import urllib.parse

from sources import HOUR, container, docker, lines, require, started, timestamp, window

DOMAINS = {
    "internal": ("goldsrcops.com",),
    "google": ("google.com", "google.ru"),
    "yandex": ("ya.ru", "yandex.ru", "yandex.com", "yandex.by", "yandex.kz"),
    "other_search": ("bing.com", "duckduckgo.com", "baidu.com", "yahoo.com"),
    "cs_trackers": ("cs-trackers.ru",),
    "hszn": ("hszn.ru",),
    "fragfps": ("fragfps.com",),
    "sourhost": ("sourhost.net",),
    "monwave": ("monwave.ru",),
    "other_catalog": ("cs-megaboost.ru",),
    "social": ("vk.com", "vk.ru", "t.me"),
}
AUTO = re.compile(r"bot|crawler|spider|slurp|probe|monitor|lighthouse|headless|uptime|synthetic|preview|"
                  r"httpclient|requests|curl|wget|health|goldsrcops|inspect|yandex|bingpreview|"
                  r"facebookexternalhit|validator|compatib(le|ility);|go-http")
PUBLIC = {"/": "home", "/play": "guide", "/leaderboard": "leaders"}


def origin(ref):
    if not ref:
        return "none"
    try:
        parts = urllib.parse.urlsplit(ref)
        if parts.scheme not in ("https", "http") or not parts.hostname or parts.username is not None:
            return "other"
        domain = parts.hostname.rstrip(".")
        for group, hosts in DOMAINS.items():
            if any(domain == h or domain.endswith("." + h) for h in hosts):
                return group
    except ValueError:
        pass
    return "other"


def classify(item, count):
    request = item["request"]
    if request["host"].lower().split(":")[0] != "goldsrcops.com" or request["method"] != "GET":
        return
    path, _, query = request["uri"].partition("?")
    page = PUBLIC.get(path.rstrip("/") or "/")
    if not page:
        return
    count["get"] += 1
    status = item["status"]
    require(type(status) is int and 0 <= status <= 599)
    if status != 200:
        count["non200"] += 1
        if status in (301, 302, 303, 307, 308):
            count["redirect"] += 1
            if status == 308:
                count["http308"] += 1
        elif status >= 500:
            count["server_error"] += 1
        elif status >= 400:
            count["client_error"] += 1
        else:
            count["other_status"] += 1
        return
    headers = {k.lower(): values[0] for k, values in request.get("headers", {}).items()
               if k.lower() in ("accept", "referer", "user-agent", "sec-fetch-dest")
               and isinstance(values, list) and values and isinstance(values[0], str)}
    agent = headers.get("user-agent", "").lower()
    if AUTO.search(agent):
        count["automated"] += 1
        return
    if "mozilla/5.0" not in agent or ("text/html" not in headers.get("accept", "").lower()
                                      and headers.get("sec-fetch-dest") != "document"):
        count["other"] += 1
        return
    source = origin(headers.get("referer", ""))
    count[page] += 1
    count["src_" + source] += 1
    if page != "guide":
        return
    count["to_" + source] += 1
    try:
        lang = urllib.parse.parse_qs(query, keep_blank_values=True, max_num_fields=100).get("lang", [""])
    except ValueError:
        lang = []
    count["english" if lang == ["en"] else "default_ru" if lang in ([""], ["ru"]) else "unknown_lang"] += 1


def aggregate(stream, start, end, boot):
    hours = [Counter() for _ in range(window(start, end))]
    first, last = None, None
    for raw in stream:
        clock, payload = raw.split(b" ", 1)
        when = timestamp(clock.decode("ascii"))
        first = min(first, when) if first is not None else when
        last = max(last, when) if last is not None else when
        if start <= when < end:
            # Logical payload only. The driver has its own framing and compression.
            hours[(when - start) // HOUR]["bytes"] += len(payload)
        try:
            item = json.loads(payload)
        except (ValueError, RecursionError):
            if start <= when < end:
                hours[(when - start) // HOUR]["unparsed"] += 1
            continue
        if not isinstance(item, dict) or not str(item.get("logger", "")).startswith("http.log.access"):
            continue
        ts = item.get("ts")
        if type(ts) not in (int, float) or not math.isfinite(ts) or abs(ts - when) > 60:
            if start - 60 <= when < end + 60:
                raise ValueError("unreliable timestamp")
            continue
        if start <= ts < end:
            counter = hours[(int(ts) - start) // HOUR]
            counter["access"] += 1
            classify(item, counter)
    for i, counter in enumerate(hours):
        left = start + i * HOUR
        if first is not None and boot <= left and first <= left - 60 and last >= left + HOUR + 60:
            if counter["access"] > 0 and not counter["unparsed"]:
                counter["covered"] = 1
    return [dict(row) for row in hours]


def collect(start, end):
    cid = container("caddy")
    boot = started(cid)
    policy = json.loads(docker("inspect", "--format", "{{json .HostConfig.LogConfig}}", cid))
    limits = policy["Config"]
    standard = policy["Type"] == "local" and limits.get("max-size") == "10m" and limits.get("max-file") == "5"
    limit = 300000
    feed = lines(["docker", "logs", "--since", str(start - HOUR), "--until", str(end + HOUR),
                  "--tail", str(limit + 1), "--timestamps", cid], limit=limit, mixed=True)
    hours = aggregate(feed, start, end, boot)
    require(container("caddy") == cid and started(cid) == boot)
    return dict(hours=hours, standardLimits=standard)
