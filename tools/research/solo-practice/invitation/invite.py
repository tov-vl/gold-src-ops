#!/usr/bin/env python3
"""Compute a single server-console selector. Never accept a Steam ID on the command line."""
import getpass
import hashlib
import re
import sys
import warnings


def selector(salt, steam_id):
    if not re.fullmatch('[0-9a-f]{32}', salt):
        raise ValueError('Invalid challenge')
    match = re.fullmatch(r'STEAM_[01]:([01]):(0|[1-9][0-9]{0,9})', steam_id)
    if not match or int(match[2]) > 2147483647 or match.groups() == ('0', '0'):
        raise ValueError('Invalid Steam account')
    canonical = f'v1:STEAM_0:{match[1]}:{match[2]}'
    return hashlib.sha256(f'{salt}:{canonical}'.encode('ascii')).hexdigest()


def main():
    if len(sys.argv) != 1 or not sys.stdin.isatty():
        sys.exit('Use an interactive terminal without arguments.')
    warnings.simplefilter('error', getpass.GetPassWarning)
    try:
        salt = input('PRACTICE_CHALLENGE value: ')
        digest = selector(salt, getpass.getpass('Invited Steam ID (hidden): '))
    except (ValueError, EOFError, getpass.GetPassWarning) as error:
        sys.exit(str(error) or 'Input unavailable')
    print('goldsrcops_practice_arm', digest)


if __name__ == '__main__':
    main()
