"""Private Steam trial only. Confirm an explicit client exit before process cleanup."""
from pathlib import Path
import re
import runpy
import stat
import time

response_after = runpy.run_path(str(Path(__file__).with_name('console_response.py')))['response_after']


def require(ok, message):
    if not ok:
        raise ValueError(message)


def lines(text, prefix):
    return [line.rstrip() for line in text.splitlines() if line.startswith(prefix)]


def verify_drop(text, visit):
    # ReHLDS may emit the cause on the drop line or on a separate line.
    # Never include the raw console (including the player name) in a failure.
    sent = f'B77_SENT visit={visit}'
    require(lines(text, 'B77_SENT') == [sent] and lines(text, 'B63_DEPART') == ['B63_DEPART'],
            'Expected one request and one disconnect callback')
    drops = lines(text, 'Dropped ')
    reasons = lines(text, 'Reason:')
    require(len(drops) == 1 and not re.search(r'\btimed out\b', text, re.I), 'Missing or ambiguous drop')
    if reasons:
        require(re.fullmatch(r'Dropped .+ from server[.]?', drops[0]) and len(reasons) == 1 and
                re.fullmatch(r"Reason: *Client sent 'drop'\.?", reasons[0]), 'Unexpected disconnect reason')
    else:
        require(re.fullmatch(r"Dropped .+ from server(?: *\(Client sent 'drop'\)|[: ]+Client sent 'drop')\.?",
                             drops[0]), 'Missing explicit disconnect reason')
    events = [line.rstrip() for line in text.splitlines()
              if line.startswith(('B77_SENT', 'B63_DEPART', 'Dropped ', 'Reason:'))]
    require(events[0] == sent and (not reasons or events.index(drops[0]) < events.index(reasons[0])),
            'Out-of-order drop')


def roster_state(text, level, humans, owner):
    # Match the entire capacity, including the case of a foreign 132-slot server.
    players = re.findall(r'^players[ \t]*:.*', text, re.M)
    maps = re.findall(r'^map[ \t]*:.*', text, re.M)
    timeout = lines(text, '"sv_timeout"')
    states = lines(text, 'B40_STATE')
    require(len(players) == 1 and re.fullmatch(rf'players\s*:\s*{humans} active\s+\(32 max\)', players[0]),
            'Wrong server occupancy or capacity')
    require(len(maps) == 1 and re.fullmatch(rf'map\s*:\s*{level}(?:\s+at:.*)?', maps[0]), 'Wrong level')
    require(len(timeout) == 1 and re.fullmatch(r'"sv_timeout" is "60(?:\.0+)?"(?: .*?)?', timeout[0]),
            'Unexpected connection timeout')
    require(len(states) == 1 and re.fullmatch(
        rf'B40_STATE t=[0-9]+\.[0-9]+ humans={humans} bots=0 walls=0 quota=0 gate=0 owner={owner} menu=[01]',
        states[0]), 'Invalid practice state')


class DepartureProbe:
    """One instance for the two visits of one fresh isolated observer."""

    def __init__(self, level, send, sample, wait, *, signals=Path('/tmp'), clock=time):
        require(level in ('de_train', 'de_dust2'), 'Unexpected trial map')
        self.level, self.send, self.sample, self.wait = level, send, sample, wait
        self.signals, self.clock = signals, clock
        self.next_visit = 1

    def _read(self, visit, label, humans=0, owner=0):
        before = self.sample()
        marker = f'CHECK_LEAVE{visit}_{label}'
        require(not lines(before, marker), 'Unexpected earlier roster check')
        self.send('sv_timeout\nstatus\nb40_read\necho ' + marker)
        log = self.wait(lambda s: response_after(s, len(before), marker) is not None, 3, marker)
        require(log.startswith(before) and lines(log, marker) == [marker], 'Roster cursor changed')
        roster_state(response_after(log, len(before), marker), self.level, humans, owner)

    def leave(self, visit):
        require(type(visit) is int and visit == self.next_visit, 'Reconcile the existing departure')
        self.next_visit = None  # Any failure is terminal, even an uncertain write.
        signal = self.signals / f'exit77-{visit}'
        before = self.wait(lambda _: signal.exists(), 44, 'post-capture readiness')
        info = signal.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_size == 0, 'Invalid readiness signal')
        require(not lines(before, f'CHECK_LEAVE{visit}_'), 'Earlier request for the same visit')
        expected = 'B40_CONTROL phase=1 ' if visit == 1 else 'B63_ORDINARY kind=4 stable=4'
        panels = lines(before, f'B40_PANEL profile={2 - visit} ')
        require(len(lines(before, expected)) == len(lines(before, 'PRACTICE_END cycle=1 ')) == 1 and
                len(panels) <= 1 and all(row.endswith('valid=1 complete=1') for row in panels),
                'Visit not ready for departure')
        self._read(visit, 'BEFORE', 1, 2 - visit)
        prefix = self.sample()
        require(prefix.startswith(before) and prefix.endswith('\n') and
                lines(prefix, 'B63_DEPART') == ['B63_DEPART'] * (visit - 1) and
                lines(prefix, 'B77_SENT') == (['B77_SENT visit=1'] if visit == 2 else []),
                'Unexpected exit before the command')
        started = self.clock.monotonic()
        self.send('b77_leave')

        def complete(log):
            require(log.startswith(prefix), 'Console changed during departure')
            fresh = log[len(prefix):log.rfind('\n') + 1]
            return 'B63_DEPART' in fresh and ('Reason:' in fresh or "Client sent 'drop'" in fresh)

        log = self.wait(complete, 7, 'explicit client exit')
        elapsed = round(1000 * (self.clock.monotonic() - started))
        require(0 < elapsed <= 7000, 'Late client exit')
        verify_drop(log[len(prefix):], visit)
        self._read(visit, 'FIRST')
        first = self.clock.monotonic()
        self.clock.sleep(0.45)
        require(round(1000 * (self.clock.monotonic() - first)) >= 450, 'Empty samples too close')
        self._read(visit, 'SECOND')
        final = self.sample()
        require(final.startswith(log), 'Exit evidence changed')
        verify_drop(final[len(prefix):], visit)
        verified = round(1000 * (self.clock.monotonic() - started))
        require(elapsed + 450 <= verified <= 14000, 'Outside the empty roster window')
        if visit == 1:
            self.next_visit = 2
        return f'B77_EMPTY visit={visit} drop=1 slots=0 samples=2 elapsedMs={elapsed} verifiedMs={verified}'
