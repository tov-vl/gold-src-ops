"""Build and validate the closed Team Spawns package, without extracting ZIP paths."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile


PLUGIN = 'goldsrcops_team_spawns.amxx'
LOADER = 'plugins-goldsrcops-team-spawns.ini'
PLUGIN_SHA256 = '76fbb9eeccde1fcb821b41922dee406d675462f8deb8a5e44614a7c0f4e6d580'
MAPS = {
    'de_dust2': '15945389528d113562ede0a2c80647ebfa799079ed1c05a25379bcf84e4e9286',
    'de_inferno': 'd5dcf0aa4d36a0d446ed22e45b841ebc0b9e9d6c8d73b0151ba0d75afd908d5b',
    'de_nuke': '85e6386ffe33a25c2283100e36db7cb5e993cfa070924322339f48725360eeaa',
    'de_train': '690fc75d9c29a847aa453448800f5dee22d4c4e1652924923c5f7ab3dc5cfa70',
    'cs_office': 'ea1ec1ccae772e26ab4e2a1472ef120fd09b5b4e9821a9cc364164d5997c737e',
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def build(plugin):
    require(digest(plugin) == PLUGIN_SHA256, 'Unexpected Team Spawns binary')
    files = {PLUGIN: plugin, LOADER: (PLUGIN + '\n').encode()}
    manifest = dict(schema=1, purpose='team-spawns', version='0.1.0', slots=32,
                    compiler='1.10.0.5481', reapi='5.24.0.300', debugLevel=1,
                    maps=MAPS, payload={name: digest(raw) for name, raw in files.items()})
    files['manifest.json'] = (json.dumps(manifest, separators=(',', ':')) + '\n').encode()
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w') as archive:
        for name, data in files.items():
            entry = zipfile.ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100640 << 16
            archive.writestr(entry, data)
    return output.getvalue()


def verify(raw, expected):
    require(len(raw) < 65536 and digest(raw) == expected, 'Unexpected archive identity')
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        require(archive.namelist() == [PLUGIN, LOADER, 'manifest.json'], 'Unexpected package members')
        require(all(0 < item.file_size < 32768 and item.compress_type == zipfile.ZIP_STORED
                    for item in archive.infolist()), 'Unexpected package encoding')
        plugin = archive.read(PLUGIN)
        require(raw == build(plugin), 'Unexpected package content')
        return plugin, archive.read(LOADER)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plugin', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    package = build(args.plugin.read_bytes())
    verify(package, digest(package))
    with args.output.open('xb') as destination:
        destination.write(package)
    print('Team Spawns ZIP SHA-256', digest(package))
