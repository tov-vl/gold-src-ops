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
COMPACT_LABELS = {'ru': ('Карта', 'Занято', 'Свободно', 'Игроки', 'Боты'),
                  'en': ('Map', 'Slots used', 'Free slots', 'Players', 'Bots')}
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
        self.compact = False
        self.breakdown = []
        self.in_breakdown = False
        self.hidden_depth = None

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == 'html':
            self.languages.append(attributes.get('lang'))
        if self.marker in attributes:
            require(self.root is None and tag == 'div', 'ambiguous-panel')
            self.root = unique(attrs)
            self.compact = 'data-occupancy' in self.root and 'data-failed' in self.root
            if self.compact:
                require(('data-status-server' in self.root) == (self.marker == 'data-status-server'),
                        'unexpected-panel')
        elif not self.stack:
            return
        void = tag in ('br', 'img', 'input', 'hr', 'wbr', 'source')
        if not void and ('hidden' in attributes or attributes.get('aria-hidden') == 'true'):
            self.hidden_depth = self.hidden_depth or len(self.stack) + 1
        if tag in ('dt', 'dd', 'time') or 'data-population' in attributes or 'dd' in self.stack or self.in_breakdown:
            require(self.hidden_depth is None, 'hidden-field')
        if tag == 'time':
            self.times.append(attributes.get('datetime'))
        if tag in ('dt', 'dd'):
            self.fields.append([tag, []])
        if 'data-population' in attributes:
            if self.compact:
                require(tag == 'p' and self.stack == ['div'], 'misplaced-breakdown')
                self.in_breakdown = True
            else:
                require(tag == 'span' and self.stack[-1:] == ['dd'], 'misplaced-breakdown')
            self.population.append(len(self.fields) - 1)
        if not void:
            self.stack.append(tag)

    def handle_data(self, data):
        if self.in_breakdown:
            self.breakdown.extend(data.split())
        elif self.stack and ('dd' in self.stack or 'dt' in self.stack):
            self.fields[-1][1].extend(data.split())

    def handle_endtag(self, tag):
        if self.stack:
            if self.in_breakdown and tag == 'p':
                self.in_breakdown = False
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

    def check_breakdown(self):
        if self.compact:
            # Zero bots is explicit in the panel. A missing breakdown alone proves nothing.
            require(self.root.get('data-bots') in {str(n) for n in range(33)}, 'unknown-or-invalid-counts')
            require(self.population == ([] if self.root['data-bots'] == '0' else [5]),
                    'missing-or-duplicate-breakdown')
        else:
            require(self.population == [3], 'missing-or-duplicate-breakdown')

    def matches(self, sample):
        used = sample['players']
        capacity = sample['maxPlayers']
        if self.compact or self.marker == 'data-play-status':
            occupancy = 'empty' if not used else 'full' if used == capacity else 'partial'
            if self.root.get('data-occupancy') != occupancy:
                return False
        if self.compact:
            map_label, occupied, free, humans, bots = COMPACT_LABELS[self.lang]
            expected = [map_label, sample['map'], occupied, f"{used} / {capacity}", free, str(sample['freeSlots'])]
            detail = [humans, str(sample['humanPlayers']), bots, str(sample['bots'])] if sample['bots'] else []
            return (self.root['data-bots'] == str(sample['bots']) and self.breakdown == detail
                    and [tag for tag, _ in self.fields] == ['dt', 'dd'] * 3
                    and [' '.join(parts) for _, parts in self.fields] == expected)

        map_label, occupied, humans, bots, free = LABELS[self.lang]
        expected = [map_label, sample['map'], occupied,
                    f"{used} / {capacity} {humans} {sample['humanPlayers']} "
                    f"{bots} {sample['bots']} {free} {sample['freeSlots']}"]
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
                    panels[key].check_breakdown()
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
