"""Read a complete response to a single, newly issued engine console command."""
import re


def response_after(log, start, marker):
    if not 0 <= start <= len(log) or not re.fullmatch(r'CHECK_[A-Z0-9_]+', marker):
        raise ValueError('Invalid console cursor or marker')
    match = re.compile('^' + re.escape(marker) + r'[ \t]*\r?\n', re.MULTILINE).search(log, start)
    if match is None:
        return None
    if start and log[start - 1] != '\n':
        start = log.index('\n', start) + 1
    return log[start:match.start()]
