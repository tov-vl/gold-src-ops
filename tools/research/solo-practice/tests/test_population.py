"""Offline acceptance of one advertised-server observation. No sockets or game sessions."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import Mock, patch

PROBE = runpy.run_path(str(Path(__file__).with_name('population.py')))
NOW = datetime(2026, 12, 21, 12, tzinfo=timezone.utc)
SAMPLE = NOW - timedelta(seconds=10, microseconds=125000)


def responses(humans=1, bots=1, at=SAMPLE, level='de_train', *, compact=False):
    used, free = humans + bots, 32 - humans - bots
    datestring = at.isoformat(timespec='microseconds')
    result = {'api': json.dumps(dict(map=level, state='online', lastObservedAtUtc=datestring,
                                     players=used, maxPlayers=32, humanPlayers=humans, bots=bots, freeSlots=free))}
    for key in ('home-ru', 'play-ru', 'home-en', 'play-en'):
        lang = key.split('-')[1]
        heading, title, labels = ('Map', 'Slots used', ('Humans', 'Bots', 'Free slots')) if lang == 'en' else (
            'Карта', 'Занято мест', ('Люди', 'Боты', 'Свободно'))
        status = 'data-status-server data-failed="false"'
        timestamp = datestring.replace('+', '0&#x2B;')
        observed = f'<time datetime="{timestamp}">UTC</time>'
        if compact:
            marker = '' if key.startswith('play') else 'data-status-server'
            occupancy = 'empty' if not used else 'full' if not free else 'partial'
            title, people = ('Slots used', 'Players') if lang == 'en' else ('Занято', 'Игроки')
            detail = (f'<p data-population><span>{people} {humans}</span>'
                      f'<span>{labels[1]} {bots}</span></p>') if bots else ''
            result[key] = (f'<html lang="{lang}"><div data-play-status {marker} data-failed="false" data-bots="{bots}" '
                           f'data-occupancy="{occupancy}" data-state="online" data-age-seconds="10.125">'
                           f'<div>{observed}</div><dl><div><dt>{heading}</dt><dd>{level}</dd></div>'
                           f'<div><dt>{title}</dt><dd>{used} / 32</dd></div>'
                           f'<div><dt>{labels[2]}</dt><dd>{free}</dd></div></dl>{detail}</div></html>')
            continue
        if key.startswith('play'):
            status = 'data-play-status data-occupancy="{}"'.format('empty' if not used else 'full' if not free else 'partial')
        else:
            observed = f'<dt>Observed</dt><dd>{observed}</dd>'
        result[key] = f'''<html lang="{lang}"><div data-status-fleet><time datetime="ignored"></time></div>
          <div {status} data-state="online" data-age-seconds="10.125">
          <div><dt>{heading}</dt><dd>{level}</dd></div><div>
          <dt>{title}</dt><dd>{used} / 32<span data-population>
          <span>{labels[0]} {humans}</span><span>{labels[1]} {bots}</span>
          <span>{labels[2]} {free}</span></span></dd></div>{observed}</div></html>'''
    return result


def compare(payload, phase='drill', level='de_train', start=NOW - timedelta(seconds=24), end=NOW):
    args = () if phase == 'baseline' else (level, start, end)
    return PROBE['review'](payload.__getitem__, phase, *args, clock=lambda: NOW)


class PopulationTests(unittest.TestCase):
    def test_all_phases_and_both_maps(self):
        for level in ('de_train', 'de_dust2'):
            for phase, humans, bots in [('idle', 0, 0), ('drill', 1, 1), ('handoff', 2, 0), ('stopped', 1, 0)]:
                with self.subTest(level=level, phase=phase):
                    result = compare(responses(humans, bots, level=level), phase, level)
                    self.assertEqual('matched', result['status'], result)
                    self.assertEqual(5, len(result['observedAtUtc']))

    def test_compact_panels_verify_every_phase_in_both_languages(self):
        for phase, humans, bots in [('idle', 0, 0), ('drill', 1, 1), ('handoff', 2, 0),
                                    ('stopped', 1, 0), ('baseline', 32, 0)]:
            data = responses(humans, bots, level='de_dust2', compact=True)
            with self.subTest(phase=phase):
                result = compare(data, phase, 'de_dust2')
                self.assertEqual('matched', result['status'], result)

    def test_compact_panels_reject_unknown_hidden_or_inconsistent_counts(self):
        for before, after in [('data-bots="1"', ''), ('data-bots="1"', 'data-bots="0"'),
                              ('data-bots="1"', 'data-bots="2"'), ('<dd>30', '<dd>29'),
                              ('<dd>2 / 32', '<dd>3 / 32'), ('data-population', 'hidden data-population'),
                              ('<span>Игроки 1', '<span hidden>Игроки 1'), ('Боты 1', 'Боты 0'),
                              ('Игроки 1', 'Игроки 2'), ('data-population', 'data-missing'),
                              ('</p>', '</p><p data-population></p>'), ('partial', 'full')]:
            data = responses(compact=True)
            self.assertIn(before, data['home-ru'])
            data['home-ru'] = data['home-ru'].replace(before, after)
            with self.subTest(before=before, after=after):
                result = compare(data)
                self.assertEqual('blocked', result['status'])
                self.assertEqual({'home-ru'}, set(result['issues']))
        for marker in ('', 'data-bots="-1"', 'data-bots="0" data-bots="0"'):
            data = responses(2, 0, compact=True)
            data['play-en'] = data['play-en'].replace('data-bots="0"', marker)
            self.assertEqual('blocked', compare(data, 'handoff')['status'])

    def test_mixed_versions_must_still_match_the_same_roster(self):
        data = responses()
        data['play-en'] = responses(compact=True)['play-en']
        self.assertEqual('matched', compare(data)['status'])
        data['play-en'] = responses(2, 0, compact=True)['play-en']
        self.assertEqual({'play-en': 'display-mismatch'}, compare(data)['issues'])

    def test_baseline_accepts_full_ordinary_server_but_no_bot(self):
        self.assertEqual('matched', compare(responses(32, 0, level='de_nuke'), 'baseline')['status'])
        self.assertEqual('wrong-roster', compare(responses(), 'baseline')['issues']['api'])

    def test_same_total_does_not_prove_handoff_or_drill(self):
        for phase, people, bots in [('handoff', 1, 1), ('drill', 2, 0)]:
            self.assertEqual('wrong-roster', compare(responses(people, bots), phase)['issues']['api'])

    def test_wrong_map(self):
        self.assertEqual('wrong-map', compare(responses(), level='de_dust2')['issues']['api'])

    def test_unknown_counts_and_legacy_api(self):
        for key in ('bots', 'humanPlayers', 'freeSlots'):
            for missing in (True, False):
                data = responses(0, 0)
                api = json.loads(data['api'])
                if missing:
                    del api[key]
                else:
                    api[key] = None
                data['api'] = json.dumps(api)
                self.assertEqual('blocked', compare(data, 'baseline')['status'])

    def test_invalid_api(self):
        for key, value in [('players', 3), ('players', False), ('bots', True), ('bots', -1), ('humanPlayers', 1.0),
                           ('state', 'offline'), ('freeSlots', 31), ('maxPlayers', 4), ('lastObservedAtUtc', 'no')]:
            data = responses()
            data['api'] = json.dumps({**json.loads(data['api']), key: value})
            self.assertEqual('blocked', compare(data)['status'], key)

    def test_each_page_is_required(self):
        for key in ('home-ru', 'play-ru', 'home-en', 'play-en'):
            data = responses()
            data[key] = responses(2, 0)[key]
            self.assertEqual({key: 'display-mismatch'}, compare(data)['issues'])
            data[key] = ''
            self.assertEqual('blocked', compare(data)['status'])

    def test_invalid_panel(self):
        for before, after in [('data-population', 'data-obsolete'), ('de_train', 'de_dust2'), ('2 / 32', '2 / 4'),
                              ('Free slots 30', 'Free slots 31'), ('Bots 1', 'Bots ?'), ('lang="en"', 'lang="ru"'),
                              ('data-age-seconds="10.125"', 'data-age-seconds="181"'), ('partial', 'empty'),
                              ('data-state="online"', 'data-state="offline"'), ('<dd>', '<dd hidden>'),
                              ('data-population', 'data-population aria-hidden="true"'), ('</dd>', '</span>')]:
            data = responses()
            data['play-en'] = data['play-en'].replace(before, after)
            self.assertEqual('blocked', compare(data)['status'], before)

    def test_duplicate_api_keys_and_duplicate_status_rejected(self):
        data = responses()
        data['api'] = data['api'].replace('{', '{"bots":1,')
        data['home-ru'] *= 2
        self.assertEqual({'api': 'duplicate-field', 'home-ru': 'ambiguous-panel'}, compare(data)['issues'])

    def test_poll_boundary_is_not_a_wrong_roster(self):
        data = responses()
        data['home-en'] = responses(2, 0, SAMPLE + timedelta(seconds=1))['home-en']
        result = compare(data)
        self.assertEqual('unobserved', result['status'])
        self.assertEqual({'observation': 'different-polls'}, result['issues'])

    def test_window_is_half_open_and_stale_or_future_are_refused(self):
        self.assertEqual('matched', compare(responses(), start=SAMPLE)['status'])
        self.assertEqual('unobserved', compare(responses(), end=SAMPLE)['status'])
        self.assertEqual('unobserved', compare(responses(), start=NOW - timedelta(seconds=1))['status'])
        for age in (-1, 181):
            self.assertEqual('blocked', compare(responses(0, 0, NOW - timedelta(seconds=age)), 'baseline')['status'])

    def test_ru_default_and_en_paths_are_fixed(self):
        self.assertEqual({'home-ru': '/', 'home-en': '/?lang=en', 'play-ru': '/play', 'play-en': '/play?lang=en'},
                         PROBE['PAGES'])

    def test_snapshot_time_and_no_private_payload_in_refusal(self):
        data = responses()
        api = json.loads(data['api'])
        del api['bots']
        data['api'] = json.dumps({**api, 'name': 'private fixture'})
        data['home-ru'] = data['home-ru'].replace('data-population', 'data-obsolete')
        result = compare(data)
        self.assertEqual('blocked', result['status'])
        self.assertEqual({'api', 'home-ru'}, set(result['issues']))
        self.assertEqual({SAMPLE.isoformat()}, set(result['observedAtUtc'].values()))
        self.assertEqual(5, len(result['observedAtUtc']))
        self.assertNotIn('private fixture', json.dumps(result))

    def test_baseline_requires_a_poll_from_the_new_runtime_when_requested(self):
        data = responses(0, 0)
        for activation, expected in [(SAMPLE, 'matched'), (SAMPLE + timedelta(microseconds=1), 'unobserved')]:
            result = PROBE['review'](data.__getitem__, 'baseline', start=activation, clock=lambda: NOW)
            self.assertEqual(expected, result['status'])
            self.assertEqual({'fromUtc': activation.isoformat()}, result['window'])

    def test_baseline_rejects_bad_bounds_before_reading(self):
        read = Mock()
        for level, start, end in [('de_train', None, None), (None, NOW, NOW), (None, NOW + timedelta(seconds=1), None)]:
            with self.assertRaises(PROBE['Refused']):
                PROBE['review'](read, 'baseline', level, start, end, clock=lambda: NOW)
        read.assert_not_called()

    def test_bad_arguments_are_refused_before_any_request(self):
        read = Mock()
        for start, end in [(None, NOW), (SAMPLE, None), (SAMPLE, SAMPLE), (NOW - timedelta(seconds=25), NOW),
                           (SAMPLE, NOW + timedelta(seconds=1))]:
            with self.assertRaises(PROBE['Refused']):
                PROBE['review'](read, 'drill', 'de_train', start, end, clock=lambda: NOW)
        read.assert_not_called()

    def test_transport_error_does_not_leak_details(self):
        result = PROBE['review'](Mock(side_effect=TimeoutError('private fixture')), 'baseline')
        self.assertEqual('blocked', result['status'])
        self.assertNotIn('private fixture', json.dumps(result))
        self.assertEqual(5, len(result['issues']))

    def test_redirect_is_refused(self):
        with self.assertRaises(PROBE['Refused']):
            PROBE['NoRedirect']().redirect_request(None)

    def test_unexpected_content_and_oversize_response(self):
        with patch('urllib.request.build_opener') as opener:
            response = opener.return_value.open.return_value.__enter__.return_value
            response.status = 200
            response.headers.get_content_type.return_value = 'text/html'
            with self.assertRaisesRegex(PROBE['Refused'], 'unexpected-response'):
                PROBE['read_public']('api')
            response.headers.get_content_type.return_value = 'application/json'
            response.read.return_value = bytes(65537)
            with self.assertRaisesRegex(PROBE['Refused'], 'too-large'):
                PROBE['read_public']('api')
            response.read.assert_called_once_with(65537)


if __name__ == '__main__':
    unittest.main()
