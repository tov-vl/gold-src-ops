"""Closed, deterministic package for the ordinary, observation-off host profile."""
import io
import json
import zipfile

from player_storage_pair import native_names
from team_spawn_package import digest, require

PLUGIN = 'goldsrcops_visits.amxx'
LOADER = 'plugins-goldsrcops-visits.ini'
BINARY = 'e8ebb24499fc46644f435695f33492f65af78ee0b25cf1bbce23b163812d835c'
# The observer archive still specifies Player Storage 0.43.0, independent of practice.
BASE_WEAPONS = '436edf69fd310cc5015ca46cfc8ffe625847e1bb6f81eebb98800ea9a633e5a3'
SOCKETS = 'a0301afe95d7e13f5ef53db73775aeb298f4ec8b156dff66bc0da12d762c4fa2'
NAME = 'gameplay-visits-v0.1.0-rc.1.zip'
ARCHIVE = '8069b205d435deb8f621f26c0991cd136fe2ca3f5204e0dbe33ca277e84cf45a'
INSTALLER = (
    'gameplay-visits-install.py', 'gameplay_visits_package.py', 'team-spawn-install.py',
    'team_spawn_package.py', 'adaptive_rounds_package.py', 'player_storage_pair.py', 'player_data_schedule.py',
    'player_data_manual.py', 'player_data_reconciliation.py', 'addon-upgrade-guard.sh',
    'player-data-schedule-guard.sh', 'game-event-persistent.sh',
)
NATIVES = frozenset('''register_plugin RegisterHookChain set_fail_state register_srvcmd get_cvar_string
    get_cvar_num equal cvar_exists get_playersnum server_print get_systime floatround get_gametime floatmul
    set_task remove_task formatex is_user_connected is_user_bot is_user_hltv get_user_userid get_member_s
    get_member_game is_user_alive floatcmp socket_open socket_is_readable socket_is_writable socket_send
    socket_recv socket_close read_argc arrayset add strlen'''.split())


def inventory(read):
    return ''.join(f'{digest(read(name))}  ops/gameserver/{name}\n' for name in INSTALLER).encode()


def build(plugin):
    require(digest(plugin) == BINARY, 'Expected the reviewed pilot binary')
    require(native_names(plugin, expected_version='0.1.0') == NATIVES, 'Unexpected observer imports')
    files = {PLUGIN: plugin, LOADER: (PLUGIN + '\n').encode()}
    manifest = dict(schema=1, purpose='gameplay-visits', version='0.1.0', enabled=False,
                    slots=32, playerStorage='0.43.0', teamSpawns='0.1.0', adaptiveRounds='0.1.0',
                    practice=False, windowSeconds=900, socketsSha256=SOCKETS,
                    compiler='1.10.0.5481', reapi='5.24.0.300', debugLevel=1,
                    payload={name: digest(raw) for name, raw in files.items()})
    files['manifest.json'] = (json.dumps(manifest, separators=(',', ':')) + '\n').encode()
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w') as archive:
        for name, raw in files.items():
            entry = zipfile.ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100640 << 16
            archive.writestr(entry, raw)
    return output.getvalue()


def verify(raw, expected):
    require(len(raw) < 65536 and digest(raw) == expected == ARCHIVE, 'Unexpected visit archive identity')
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        require(archive.namelist() == [PLUGIN, LOADER, 'manifest.json'], 'Unexpected archive members')
        require(all(0 < item.file_size == item.compress_size < 32768 and item.compress_type == zipfile.ZIP_STORED
                    for item in archive.infolist()), 'Unexpected entry encoding')
        plugin = archive.read(PLUGIN)
        require(raw == build(plugin), 'Noncanonical archive')
        return plugin, archive.read(LOADER)
