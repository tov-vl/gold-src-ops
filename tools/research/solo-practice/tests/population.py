"""Compare one public population observation across the API and RU/EN SSR pages."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
import http.client
import json
import re
import urllib.request

API = 'https://api.goldsrcops.com/api/public/server'
PAGES = {'home-ru': '/', 'home-en': '/?lang=en', 'play-ru': '/play', 'play-en': '/play?lang=en'}
LABELS = {'ru': ('Карта', 'Занято мест', 'Люди', 'Боты', 'Свободно'),
          'en': ('Map', 'Slots used', 'Humans', 'Bots', 'Free slots')}
MAPS = ('de_train', 'de_dust2')
# Expected humans and bots. A baseline can include ordinary visitors.
PHASES = {'baseline': (None, 0), 'idle': (0, 0), 'drill': (1, 1), 'handoff': (2, 0), 'stopped': (1, 0)}


class Refused(ValueError):
    """Only fixed diagnostic strings may reach the report."""


def require(condition, reason):
    if not condition:
        raise Refused(reason)


def utc(value):
    require(isinstance(value, str) and re.fullmatch(
        r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6}0?)?(?:Z|\+00:00)', value), 'invalid-utc')
    return datetime.fromisoformat(value)


def unique(pairs):
    result = dict(pairs)
    require(len(pairs) == len(result), 'duplicate-field')
    return result


class ServerPanel(HTMLParser):
    """Ignore unrelated history, fleet and leaderboard values on the same page."""

    def __init__(self, page):
        super().__init__()
        self.marker = 'data-play-status' if page.startswith('play-') else 'data-status-server'
        self.lang = page.split('-')[1]
        self.languages = []
        self.root = None
        self.stack = []
        self.times = []
        self.fields = []
        self.population = []
        self.hidden_depth = None

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == 'html':
            self.languages.append(attributes.get('lang'))
        if self.marker in attributes:
            require(self.root is None and tag == 'div', 'ambiguous-panel')
            self.root = unique(attrs)
        elif not self.stack:
            return
        void = tag in ('br', 'img', 'input', 'hr', 'wbr', 'source')
        if not void and ('hidden' in attributes or attributes.get('aria-hidden') == 'true'):
            self.hidden_depth = self.hidden_depth or len(self.stack) + 1
        if tag in ('dt', 'dd', 'time') or 'data-population' in attributes or 'dd' in self.stack:
            require(self.hidden_depth is None, 'hidden-field')
        if tag == 'time':
            self.times.append(attributes.get('datetime'))
        if tag in ('dt', 'dd'):
            self.fields.append([tag, []])
        if 'data-population' in attributes:
            require(tag == 'span' and self.stack[-1:] == ['dd'], 'misplaced-breakdown')
            self.population.append(len(self.fields) - 1)
        if not void:
            self.stack.append(tag)

    def handle_data(self, data):
        if self.stack and ('dd' in self.stack or 'dt' in self.stack):
            self.fields[-1][1].extend(data.split())

    def handle_endtag(self, tag):
        if self.stack:
            if len(self.stack) == self.hidden_depth:
                self.hidden_depth = None
            require(self.stack.pop() == tag, 'invalid-panel')

    def check(self, data):
        self.feed(data)
        self.close()
        require(self.languages == [self.lang], 'unexpected-language')
        require(self.root is not None and not self.stack, 'missing-or-incomplete-panel')
        require(self.root.get('data-state') == 'online' and self.root.get('data-failed', 'false') == 'false',
                'panel-unavailable')
        require(0 <= float(self.root['data-age-seconds']) <= 180, 'invalid-panel-age')
        require(len(self.times) == 1, 'ambiguous-observation')
        return utc(self.times[0])

    def matches(self, sample):
        map_label, occupied, humans, bots, free = LABELS[self.lang]
        used = sample['players']
        capacity = sample['maxPlayers']
        expected = [map_label, sample['map'], occupied,
                    f"{used} / {capacity} {humans} {sample['humanPlayers']} "
                    f"{bots} {sample['bots']} {free} {sample['freeSlots']}"]
        if self.marker == 'data-play-status':
            occupancy = 'empty' if not used else 'full' if used == capacity else 'partial'
            if self.root.get('data-occupancy') != occupancy:
                return False
        return (len(self.fields) == (4 if self.marker == 'data-play-status' else 6)
                and [tag for tag, _ in self.fields[:4]] == ['dt', 'dd', 'dt', 'dd']
                and [' '.join(parts) for _, parts in self.fields[:4]] == expected)


def api_counts(sample):
    require(sample.get('map') in (*MAPS, 'de_inferno', 'de_nuke', 'cs_office'), 'unexpected-map')
    counts = ('players', 'maxPlayers', 'humanPlayers', 'bots', 'freeSlots')
    require(all(key in sample for key in counts), 'missing-count-fields')
    require(all(type(sample[k]) is int and sample[k] >= 0 for k in counts), 'unknown-or-invalid-counts')
    require(sample['players'] == sample['humanPlayers'] + sample['bots']
            and sample['players'] + sample['freeSlots'] == sample['maxPlayers'] == 32, 'inconsistent-counts')
    return {key: sample[key] for key in ('map', *counts)}


def validate_window(phase, level, start, end, now):
    if phase == 'baseline':
        require(level is None and end is None and (start is None or start <= now), 'invalid-baseline')
        return
    require(phase in PHASES and level in MAPS and start and end and start < end <= now, 'invalid-window')
    if phase == 'drill':
        require(end - start <= timedelta(seconds=24), 'window-exceeds-drill')


def review(read, phase, level=None, start=None, end=None, *, clock=lambda: datetime.now(timezone.utc)):
    validate_window(phase, level, start, end, clock())
    panels = {key: ServerPanel(key) for key in PAGES}
    issues, times = {}, {}
    result = dict(phase=phase, status='blocked', issues=issues)
    if start:
        result['window'] = {'fromUtc': start.isoformat()}
        if end:
            result['window'].update(map=level, toUtc=end.isoformat())
    with ThreadPoolExecutor(max_workers=5) as pool:
        reads = {key: pool.submit(read, key) for key in ('api', *PAGES)}
        for key, task in reads.items():
            try:
                data = task.result()
                if key == 'api':
                    raw = json.loads(data, object_pairs_hook=unique)
                    require(isinstance(raw, dict) and raw.get('state') == 'online', 'api-unavailable')
                    times[key] = utc(raw['lastObservedAtUtc'])
                    sample = api_counts(raw)
                    result['counts'] = sample
                else:
                    times[key] = panels[key].check(data)
                    require(panels[key].population == [3], 'missing-or-duplicate-breakdown')
            except Refused as exc:
                issues[key] = str(exc)
            except (OSError, http.client.HTTPException):
                issues[key] = 'read-failed'
            except (KeyError, ValueError, TypeError, RecursionError, AssertionError):
                issues[key] = 'malformed-response'
    now = clock()
    result['checkedAtUtc'] = now.isoformat()
    result['observedAtUtc'] = {key: value.isoformat() for key, value in times.items()}
    if issues:
        return result
    at = times['api']
    if any(not 0 <= (now - value).total_seconds() <= 180 for value in times.values()):
        issues['observation'] = 'stale-or-future'
    elif len(set(times.values())) != 1 or (start and at < start) or (end and at >= end):
        result['status'] = 'unobserved'
        issues['observation'] = 'different-polls' if len(set(times.values())) != 1 else 'outside-window'
    else:
        humans, bots = PHASES[phase]
        if level and sample['map'] != level:
            issues['api'] = 'wrong-map'
        if sample['bots'] != bots or (humans is not None and sample['humanPlayers'] != humans):
            issues['api'] = 'wrong-roster'
        for key, panel in panels.items():
            if not panel.matches(sample):
                issues[key] = 'display-mismatch'
        if not issues:
            result['status'] = 'matched'
    return result


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise Refused('redirect')


def read_public(key):
    url = API if key == 'api' else 'https://goldsrcops.com' + PAGES[key]
    mime, limit = ('application/json', 65536) if key == 'api' else ('text/html', 524288)
    request = urllib.request.Request(url, headers={'Accept': mime, 'Cache-Control': 'no-cache'})
    with urllib.request.build_opener(NoRedirect()).open(request, timeout=6) as response:
        require(response.status == 200 and response.headers.get_content_type() == mime, 'unexpected-response')
        data = response.read(limit + 1)
        require(len(data) <= limit, 'too-large')
        return data.decode('utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--public', action='store_true', required=True, help='Read five fixed public URLs once.')
    parser.add_argument('phase', choices=PHASES)
    parser.add_argument('--map', choices=MAPS)
    parser.add_argument('--from-utc', type=utc, help='Earliest accepted server poll (UTC), optional for baseline.')
    parser.add_argument('--to-utc', type=utc)
    args = parser.parse_args()
    try:
        result = review(read_public, args.phase, args.map, args.from_utc, args.to_utc)
    except Refused as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return {'matched': 0, 'blocked': 1, 'unobserved': 3}[result['status']]


if __name__ == '__main__':
    raise SystemExit(main())
