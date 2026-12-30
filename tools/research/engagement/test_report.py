"""Synthetic fixtures only. No SSH, Docker, credentials or real visitor labels."""
import copy
import contextlib
import datetime as dt
import io
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import action_windows
import checks
import journal
import metrics
import polls
import report
import transport
import web
from sources import ACTIONS, HOUR, WEEK

START = 1704067200
END = START + HOUR


def line(at, *, path="/play", agent="Mozilla/5.0", ref="", host="goldsrcops.com",
         method="GET", status=200, logger="http.log.access.log1", skew=0):
    headers = {"User-Agent": [agent], "Accept": ["text/html"], "Referer": [ref],
               "Cookie": ["SENSITIVE_SAMPLE"], "Authorization": ["SENSITIVE_SAMPLE"]}
    entry = dict(ts=at + skew, status=status, logger=logger,
                 request=dict(uri=path, method=method, host=host, headers=headers,
                              remote_ip="192.0.2.18", client_ip="192.0.2.18"))
    stamp = dt.datetime.fromtimestamp(at, dt.timezone.utc).isoformat()[:19] + ".000000000Z "
    return (stamp + json.dumps(entry) + "\n").encode()


def rows(*raw):
    return web.aggregate([line(START - 120), *raw, line(END + 180)], START, END, START - 600)[0]


def valid_polls(n=60):
    return dict(sources=1, polls=n, minutes=n, good=n, uncertain=0, active=1, shared=0,
                peak=1, with_bots=0, rounds=1, rounds_occupied=1, rounds_unknown=0, rounds_nonbot=1)


def valid(hours=1):
    sources = {
        "web": dict(standardLimits=True, hours=[dict(rows(line(START))) for _ in range(hours)]),
        "metrics": dict(polls=240 * hours, low=1, webContinuous=True,
                        series={a: dict(samples=240 * hours, streams=1, resets=0, increase=i)
                                for i, a in enumerate(ACTIONS)}),
        "polls": valid_polls(60 * hours),
        "journal": dict(observed=2, hours=hours, before=True, after=True),
    }
    return dict(schema="engagement-1", start=START, end=START + hours * HOUR, sources=sources,
                restoredHours=[])


class AccessTest(unittest.TestCase):
    def test_only_bounded_sources_and_no_private_fields(self):
        row = rows(line(START, path="/play?lang=en&ref=SENSITIVE_SAMPLE",
                        ref="https://news.google.com/search?q=SENSITIVE_SAMPLE"),
                   line(END - 1, path="/leaderboard", ref="https://www.hszn.ru/"),
                   line(END, path="/"), line(START - 1))
        checks.validate_hour(row)
        self.assertEqual((row["english"], row["leaders"], row["to_google"], row["src_hszn"]), (1, 1, 1, 1))
        self.assertEqual(row["get"], 2)
        self.assertEqual(row["covered"], 1)
        self.assertNotRegex(json.dumps(row), "SENSITIVE|192.0.2|Mozilla|https")

    def test_automation_filter_and_http(self):
        row = rows(line(START, agent="Mozilla/5.0 Googlebot"), line(START, agent="curl"),
                   line(START, agent="Mozilla/5.0 HeadlessChrome"), line(START, agent="Example"),
                   line(START, path="/play/action", method="POST"), line(START, status=308),
                   line(START, method="HEAD"), line(START, host="other.example"),
                   line(START, logger="http.log.error"), line(START, path="/?range=7d"))
        self.assertEqual([row[k] for k in ("get", "automated", "other", "non200", "home")], [6, 3, 1, 1, 1])
        checks.validate_hour(row)

    def test_missing_referrer_is_not_direct_traffic(self):
        row = rows(line(START), line(START, ref="https://goldsrcops.com/"),
                   line(START, ref="https://google.com.evil.example/"),
                   line(START, ref="https://[x"), line(START, ref="https://user@google.ru/"),
                   line(START, ref="https://www.monwave.ru/"), line(START, ref="https://m.ya.ru/"))
        self.assertEqual([row["to_" + key] for key in ("none", "internal", "other", "monwave", "yandex")],
                         [1, 1, 3, 1, 1])
        self.assertEqual(web.origin("https://www.cs-trackers.ru/"), "cs_trackers")
        checks.validate_hour(row)

    def test_redirects_errors_and_cache_are_distinct(self):
        codes = (301, 302, 307, 308, 304, 400, 503)
        row = rows(*(line(START, status=c) for c in codes))
        checks.validate_hour(row)
        self.assertEqual([row[k] for k in ("non200", "redirect", "http308", "client_error",
                                           "server_error", "other_status")], [7, 4, 1, 1, 1, 1])
        self.assertNotIn("guide", row)
        with self.assertRaises(ValueError):
            checks.validate_hour(dict(row, http308=5))

    def test_repeated_language_or_oversize_query(self):
        row = rows(line(START, path="/play?lang=en&lang=ru"), line(START, path="/play?" + "x=1&" * 110))
        self.assertEqual(row["unknown_lang"], 2)

    def test_lost_prefix_silence_and_bad_line(self):
        self.assertNotIn("covered", web.aggregate([line(START), line(END + 100)], START, END, START)[0])
        self.assertNotIn("covered", rows())
        bad = line(START).split(b" ", 1)[0] + b" invalid\n"
        self.assertNotIn("covered", rows(line(START), bad))
        with self.assertRaises(ValueError):
            rows(line(START, skew=100))

    def test_neighboring_hours_disjoint(self):
        stream = [line(START - 150), line(START), line(END), line(END + HOUR), line(END + HOUR + 120)]
        result = web.aggregate(stream, START, END + HOUR, START - 600)
        self.assertEqual([r["guide"] for r in result], [1, 1])
        self.assertTrue(all(r["covered"] for r in result))


class CoverageTest(unittest.TestCase):
    def test_first_complete_week(self):
        t = report.bounds("2026-12-28T00:00:00+03:00", "2027-01-03T21:00:00Z", 1800000000)
        self.assertEqual(t[1] - t[0], WEEK)
        self.assertEqual(t[0], report.minute("2026-12-27T21:00:00Z"))
        left, right = report.bounds("2026-12-19T21:40+03:00", "2026-12-26T21:40+03:00", 1800000000)
        self.assertEqual(right - left, WEEK)
        for a, b in [("2026-12-28T00:00", "2026-12-28T01:00Z"),
                     ("2026-12-28T00:30Z", "2026-12-28T01:00Z"),
                     ("2026-12-28T00:00Z", "2027-01-05T00:00Z")]:
            with self.assertRaises(ValueError):
                report.bounds(a, b, 1800000000)
        with self.assertRaises(ValueError):
            report.bounds("2026-12-28T00:00Z", "2026-12-28T01:00Z", t[0])

    def test_metrics_use_fixed_time_and_extrapolate_each_series_before_sum(self):
        calls = []

        def reader(q, stop):
            self.assertIn("[168h]", q)
            self.assertEqual(stop, START + WEEK)
            calls.append(q)
            if "up{" in q:
                return [dict(metric={"job": "goldsrcops"}, value=[stop, "1" if q.startswith("min") else "40320"])]
            value = "40320" if "sum by (action) (count_over_time" in q else "1" if q.startswith("count") else "0"
            return [dict(metric={"action": a}, value=[stop, value]) for a in ACTIONS]
        m = metrics.aggregate(reader, START, START + WEEK, True)
        self.assertEqual(len(calls), 6)
        self.assertIn("sum by (action) (increase(", calls[-1])
        r = valid(168)
        r["sources"]["metrics"] = m
        self.assertTrue(all(checks.assess(r).values()))

    def test_missing_data_resets_replacements_and_real_zero(self):
        r = valid()
        self.assertIn("Переход к инструкции | 240 | 1 | 0 | 0 |", report.markdown(r))
        for field, number in (("samples", 239), ("streams", 2), ("resets", 1), ("increase", None)):
            test = copy.deepcopy(r)
            test["sources"]["metrics"]["series"]["help_open"][field] = number
            self.assertFalse(checks.assess(test)["metrics"])
            self.assertIn("Переход к инструкции | 240 | 1 | 0 | н/д |", report.markdown(test))
        for field, value in (("low", 0), ("polls", 239), ("webContinuous", False)):
            test = copy.deepcopy(r)
            test["sources"]["metrics"][field] = value
            self.assertFalse(checks.assess(test)["metrics"])

    def test_unexpected_and_duplicate_labels_and_time(self):
        ok = dict(metric={"action": ACTIONS[0]}, value=[END, 2])
        for series in ([ok, ok], [dict(ok, metric={"action": "new"})],
                       [dict(ok, metric={"action": ACTIONS[0], "extra": "private"})],
                       [dict(ok, value=[END + 1, 0])], [dict(ok, value=[END, "NaN"])]):
            with self.assertRaises(ValueError):
                metrics.vector(lambda *_: series, "expr", END, True)

    def test_rejected_cross_server_and_inconsistent_totals(self):
        for updates in (dict(sources=2), dict(peak=3), dict(shared=2), dict(good=True), dict(rounds_nonbot=3)):
            with self.assertRaises(ValueError):
                checks.polls(dict(valid_polls(), **updates), 1)
        with self.assertRaises(ValueError):
            checks.validate_hour(dict(rows(line(START)), guide=4))

    def test_duplicate_minute_does_not_cancel_missing_minute(self):
        r = valid()
        r["sources"]["polls"].update(minutes=59)
        self.assertFalse(checks.assess(r)["polls"])
        self.assertIn("Пропущено 1", report.markdown(r))
        self.assertIn("в минуту получено 1", report.markdown(r))
        r["sources"]["polls"].update(minutes=60, good=59, uncertain=1)
        self.assertFalse(checks.assess(r)["polls"])
        self.assertIn("состав неизвестен", report.markdown(r))

    def test_query_is_bounded_and_read_only(self):
        sql = polls.query(START, END)
        self.assertIn("READ ONLY", sql)
        self.assertIn("ROLLBACK;", sql)
        self.assertEqual(sql.count(">= to_timestamp"), 2)
        self.assertEqual(sql.count("< to_timestamp"), 2)
        self.assertNotRegex(sql, r"(?i)\b(update|insert|delete|create|drop|copy|alter|commit)\b")
        with self.assertRaises(ValueError):
            polls.query("0; select 1", END)

    def test_log_markers_and_truncated_window(self):
        lines = [f"{i}.030000 server[1]: Dropped SENSITIVE_SAMPLE from server\n".encode()
                 for i in (START - 1, START, END - 1, END)]
        j = journal.aggregate(lines, START, END)
        self.assertEqual(j, dict(before=True, after=True, observed=2, hours=1))
        r = valid()
        r["sources"]["journal"] = journal.aggregate(lines[1:], START, END)
        self.assertFalse(checks.assess(r)["journal"])
        self.assertNotIn("SENSITIVE_SAMPLE", report.markdown(r))


class ReportTest(unittest.TestCase):
    def test_week_of_all_referrer_groups_and_status_buckets(self):
        hits = [line(START, ref="https://" + group[0]) for group in web.DOMAINS.values()]
        hits += [line(START, ref="https://elsewhere.example"), line(START, path="/play?lang=en"),
                 line(START, path="/play?lang=xx"), line(START, path="/"), line(START, path="/leaderboard"),
                 line(START, agent="curl"), line(START, agent="unknown")]
        hits += [line(START, status=s) for s in (308, 401, 503, 304)]
        row = rows(*hits)
        record = valid(168)
        record["sources"]["web"]["hours"] = [dict(row) for _ in range(168)]
        outputs = report.files(record)
        self.assertLess(len(json.dumps(record["sources"]["web"], separators=(",", ":"))), 250000)
        text = outputs["report.md"].decode()
        self.assertIn("к поиску 504 запросов, к каталогам - 1008", text)
        self.assertIn("| HSZN | 168 | 168 |", text)
        self.assertNotRegex(b"".join(outputs.values()).decode(), "SENSITIVE|192.0.2|Mozilla|https")

    def test_pinned_route_detects_modified_config_before_first_request(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(sp, "run", side_effect=AssertionError):
            folder = Path(temp)
            ssh = folder / "route.conf"
            ssh.write_bytes(b"")
            profile = folder / "route.json"
            data = dict(sshConfigSha256=report.digest(b""), acceptance=dict(
                controlPlaneAlias="one", gameAlias="two", sshConfig=str(ssh)))
            profile.write_bytes(json.dumps(data).encode())
            pin = report.digest(profile.read_bytes())
            self.assertEqual(transport.pinned_route(profile, pin)[0], ssh)
            ssh.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                transport.fetch(profile, pin, "web", START, END)
            ssh.write_bytes(b"")
            with self.assertRaises(ValueError):
                transport.fetch(profile, pin, "shell", START, END)

    def test_partial_web_hour_and_statuses_are_visible(self):
        record = valid(2)
        record["sources"]["web"]["hours"] = [
            {}, rows(*(line(START, status=s) for s in (200, 307, 308, 404, 502, 304)))]
        text = report.markdown(record)
        self.assertIn("Первый начинается 01.01.2024 03:00 МСК", text)
        self.assertIn("Перенаправлений 2 (в том числе HTTP 308 - 1)", text)
        self.assertIn("Ответов 4xx - 1, 5xx - 1", text)
        self.assertIn("| Инструкция /play | 1 |", text)

    def test_corrupt_or_unexpected_output_cannot_look_like_zero(self):
        for reply in (b"{}", b"[]", b"failure SENSITIVE_SAMPLE", b"x" * 251001,
                      b'{"start":1,"end":2,"data":{}}'):
            proc = sp.CompletedProcess([], 0, stdout=reply)
            route = ("unused", {"control": "first", "game": "second"})
            with patch.object(transport, "pinned_route", return_value=route), \
                    patch.object(sp, "run", return_value=proc) as ssh:
                result = report.collect(None, None, START, END)
            self.assertEqual(ssh.call_count, 4)
            expected = "result-limit" if len(reply) > 251000 else "invalid-output"
            self.assertTrue(all(source == {"error": expected} for source in result["sources"].values()))
            self.assertFalse(any(checks.assess(result).values()))
            self.assertNotIn("SENSITIVE_SAMPLE", report.markdown(result))
            self.assertEqual(report.markdown(result).count("Нет данных"), 4)

    def test_cli_partial_result_and_verified_checkpoint(self):
        with tempfile.TemporaryDirectory() as temp, contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            root = Path(temp)
            checkpoint = root / "earlier"
            report.save(checkpoint, valid())
            output = root / "report"
            args = ["read", "--profile", "unused", "--profile-sha256", "0" * 64,
                    "--start", "2024-01-01T00:00Z", "--end", "2024-01-01T02:00Z",
                    "--out", str(output), "--checkpoint", str(checkpoint)]
            current = valid(2)
            current["sources"]["web"]["hours"][0] = {}
            current["sources"]["journal"] = dict(error="timeout")
            with patch.object(transport, "pinned_route"), patch.object(report, "collect", return_value=current):
                self.assertEqual(report.main(args), 2)
            with patch.object(sp, "run", side_effect=AssertionError):
                self.assertEqual(report.main(["verify", str(output)]), 2)
                self.assertEqual(report.replay(output)["restoredHours"], [0])
                self.assertEqual(report.main(args), 1)
                (checkpoint / "report.md").write_bytes(b"edited")
                args[args.index(str(output))] = str(root / "forbidden")
                self.assertEqual(report.main(args), 1)
                self.assertFalse((root / "forbidden").exists())

    def test_checkpoint_matches_and_recovers_only_missing_hours(self):
        x, y = valid(2), valid(3)
        y["sources"]["web"]["hours"][0] = {}
        self.assertFalse(checks.assess(y)["web"])
        checks.restore_hours(y, x)
        self.assertTrue(checks.assess(y)["web"])
        self.assertEqual(y["restoredHours"], [0])
        self.assertIn("| Инструкция /play | 3 |", report.markdown(y))
        with self.assertRaises(ValueError):
            checks.restore_hours(x, y)

    def test_checkpoint_disagreement_or_shift_is_rejected(self):
        for covered in (True, False):
            x, y = valid(), valid(2)
            hour = rows(line(START), line(START))
            if not covered:
                del hour["covered"]
            y["sources"]["web"]["hours"][0] = dict(hour)
            with self.assertRaises(ValueError):
                checks.restore_hours(y, x)
        with self.assertRaises(ValueError):
            checks.restore_hours(valid(3), dict(valid(), start=END, end=END + HOUR))

    def test_missing_source_and_private_error_never_leak(self):
        def fake(_path, _pin, key, *_):
            if key == "journal":
                raise transport.Unavailable("PRIVATE-ID")
            return valid()["sources"][key]
        r = report.collect(None, None, START, END, fake)
        self.assertEqual(r["sources"]["journal"], {"error": "invalid-output"})
        self.assertTrue(checks.assess(r)["web"])
        self.assertNotIn("PRIVATE-ID", json.dumps(r))
        self.assertNotIn("сообщений об отключении", report.markdown(r))
        r["sources"]["web"]["hours"][0]["client"] = "PRIVATE-ID"
        with self.assertRaises(ValueError):
            report.files(r)

    def test_replay_is_offline_and_byte_identical(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / "complete"
            r = valid(168)
            report.save(p, r)
            with patch.object(sp, "run", side_effect=AssertionError):
                self.assertEqual(report.replay(p), r)
            with self.assertRaises(FileExistsError):
                report.save(p, r)
            for name in report.files(r):
                file = p / name
                old = file.read_bytes()
                file.write_bytes(old + b"\n")
                with self.assertRaises(ValueError):
                    report.replay(p)
                file.write_bytes(old)

    def test_preflight_guards_run_before_ssh(self):
        with tempfile.TemporaryDirectory() as temp:
            f = Path(temp) / "route.json"
            f.write_bytes(b"{}")
            with patch.object(sp, "run", side_effect=AssertionError):
                with self.assertRaises(ValueError):
                    transport.read_remote(f, "0" * 64, "metrics", START, END)
        for role in transport.ROLES:
            body = transport.script(role, START, END)
            compile(body, role, "exec")
            self.assertLess(len(body), 26000)
        with self.assertRaises(ValueError):
            transport.script("../other", START, END)


class ActionWindowsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.stop = START + WEEK
        self.skips = [START + i * HOUR for i in (39, 46, 65)]
        self.spans = [(START + a * HOUR, START + b * HOUR) for a, b in ((0, 39), (40, 46), (47, 65), (66, 168))]
        self.now = self.stop + 1800

    def item(self, start, end):
        hours = (end - start) // HOUR
        data = valid(hours)["sources"]["metrics"]
        received = dt.datetime.fromtimestamp(end + 60, dt.timezone.utc).isoformat()
        return dict(start=start, end=end, data=data, received=received, status="aggregates")

    def save(self, item):
        raw = json.dumps(item).encode()
        pin = report.digest(raw)
        path = self.folder / pin
        path.write_bytes(raw)
        return path, pin

    def snapshot(self, span):
        return self.save(self.item(*span))

    def test_exact_week_and_disjoint_boundaries(self):
        start = report.minute("2026-12-28T00:00:00+03:00")
        end = report.minute("2027-01-03T21:00:00Z")
        skips = [report.minute(t + "+03:00") for t in
                 ("2026-12-29T15:00", "2026-12-29T22:00", "2026-12-30T17:00")]
        spans = action_windows.intervals(start, end, skips)
        self.assertEqual([(a - start, b - start) for a, b in spans],
                         [(a - START, b - START) for a, b in self.spans])
        self.assertEqual([b - a for a, b in spans], [n * HOUR for n in (39, 6, 18, 102)])
        self.assertEqual(action_windows.intervals(START, START + 4 * HOUR, [END, END + HOUR]),
                         [(START, END), (END + 2 * HOUR, END + 3 * HOUR)])
        for cuts in ([END, END], [END, START], [START - HOUR], [self.stop], [END + 60]):
            with self.subTest(cuts=cuts), self.assertRaises(ValueError):
                action_windows.intervals(START, self.stop, cuts)

    def test_offline_review_never_adds_actions_or_requires_hosts(self):
        saved = [self.snapshot(span) for span in reversed(self.spans)]
        with patch.object(transport, "fetch", side_effect=AssertionError):
            text, ok = action_windows.review(START, self.stop, self.skips, saved, self.now)
        self.assertTrue(ok)
        self.assertIn("165 из 165", text)
        self.assertIn("24 480 из 24 480", text)
        self.assertEqual(text.count("| проверено | 0 | 1 | 2 | 3 | 4 |"), 4)
        self.assertNotIn(" | 16 |", text)
        for wait, label in ((self.stop - HOUR, "ожидается"), (self.now, "нет данных")):
            text, ok = action_windows.review(START, self.stop, self.skips, saved[1:], wait)
            self.assertFalse(ok)
            self.assertIn("63 из 165", text)
            self.assertIn("| " + label + " |" + " н/д |" * 5, text)

    def test_one_bad_metric_withholds_all_five_in_only_its_window(self):
        saved = self.snapshot(self.spans[0])
        for key, value in (("webContinuous", False), ("polls", 1439), ("low", 0), ("streams", 2),
                           ("resets", 1), ("samples", 1439), ("samples", 1441), ("increase", None)):
            item = self.item(*self.spans[1])
            data = item["data"]
            row = data if key in data else data["series"]["help_open"]
            row[key] = value
            with self.subTest(key=key, value=value):
                text, ok = action_windows.review(START, self.stop, self.skips, [saved, self.save(item)], self.now)
                self.assertFalse(ok)
                self.assertIn("39 из 165", text)
                self.assertIn("| неполное |" + " н/д |" * 5, text)
                self.assertIn("| проверено | 0 | 1 | 2 | 3 | 4 |", text)

    def test_rejects_reuse_shifted_bounds_and_cross_restart_rollups(self):
        saved = self.snapshot(self.spans[0])
        for bad in ([saved, saved], [self.snapshot((START, self.stop))], [self.snapshot((END, self.skips[0]))],
                    [self.snapshot((self.skips[0], self.skips[0] + HOUR))], [(saved[0], "0" * 64)]):
            with self.assertRaises(ValueError):
                action_windows.review(START, self.stop, self.skips, bad, self.now)

    def test_capture_schema_and_collection_time(self):
        item = self.item(*self.spans[0])
        for change in (dict(status="error"), dict(extra="private"), dict(received="2024-01-01T04:00"),
                       dict(received="2024-01-01T00:00:00Z"), dict(received="2030-01-01T00:00:00Z")):
            with self.assertRaises(ValueError):
                action_windows.load_capture(json.dumps(item | change).encode(), self.now)
        for raw in (b'{"status": "aggregates", ' + json.dumps(item).encode()[1:],
                    b" " * action_windows.MAX_BYTES + json.dumps(item).encode()):
            with self.assertRaises(ValueError):
                action_windows.load_capture(raw, self.now)

    def test_collect_only_metrics_then_review_without_overwriting(self):
        out = self.folder / "result.json"
        args = ["capture", "--start", "2024-01-03T18:00Z", "--end", "2024-01-08T00:00Z",
                "--profile", "profile.json", "--profile-sha256", "0" * 64, "--out", str(out)]
        with patch.object(transport, "fetch", return_value=self.item(*self.spans[-1])["data"]) as fetch, \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            with patch.object(action_windows.time, "time", return_value=self.stop + 39):
                self.assertEqual(action_windows.main(args), 1)
            fetch.assert_not_called()
            self.assertEqual(action_windows.main(args), 0)
            raw = out.read_bytes()
            self.assertEqual(action_windows.main(args), 1)
            fetch.assert_called_once_with(Path("profile.json"), "0" * 64, "metrics", *self.spans[-1])
            self.assertEqual(out.read_bytes(), raw)
        self.assertEqual(action_windows.load_capture(raw, dt.datetime.now().timestamp())[0], self.spans[-1])

    def test_partial_capture_is_reviewable_but_all_its_estimates_stay_hidden(self):
        out = self.folder / "result.json"
        data = valid()["sources"]["metrics"]
        data["series"]["help_open"]["increase"] = 844
        data["series"]["guide_click"]["streams"] = 2
        args = ["capture", "--start", "2024-01-01T00:00Z", "--end", "2024-01-01T01:00Z",
                "--profile", "profile.json", "--profile-sha256", "0" * 64, "--out", str(out)]
        with patch.object(transport, "fetch", return_value=data), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(action_windows.main(args), 2)
        args = ["review", "--start", "2024-01-01T03:00+03:00", "--end", "2024-01-01T06:00+03:00",
                "--restart-hour", "2024-01-01T04:00+03:00", "--saved", str(out), report.digest(out.read_bytes())]
        output = io.StringIO()
        with patch.object(sp, "run", side_effect=AssertionError), contextlib.redirect_stdout(output):
            self.assertEqual(action_windows.main(args), 2)
        self.assertIn("240 | 2 | 0 | н/д", output.getvalue())
        self.assertNotIn("844", output.getvalue())
        out.write_bytes(out.read_bytes() + b"\n")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(action_windows.main(args), 1)

    def test_invalid_source_never_saves_private_content(self):
        out = self.folder / "invalid.json"
        args = ["capture", "--start", "2024-01-01T00:00Z", "--end", "2024-01-01T01:00Z",
                "--profile", "profile.json", "--profile-sha256", "0" * 64, "--out", str(out)]
        errors = io.StringIO()
        with patch.object(transport, "fetch", return_value={"provider": "SENSITIVE_SAMPLE"}), \
                contextlib.redirect_stderr(errors):
            self.assertEqual(action_windows.main(args), 1)
        self.assertFalse(out.exists())
        self.assertNotIn("SENSITIVE_SAMPLE", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
