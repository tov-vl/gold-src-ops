"""Disjoint adaptive rounds packages for the stock and gated 32-slot profiles."""
import io
import json
import zipfile

from team_spawn_package import digest, require

PLUGIN = 'goldsrcops_adaptive_rounds.amxx'
LOADER = 'plugins-goldsrcops-rounds.ini'
BINARY = '7753952a2c4ab89adfdb990599317b7ef30f705973ab7f661c6c9e712352215b'
GATED_BINARY = '8d9beb636a4551ca330c735e3ac03282f5cff00d8e8583826783654f2b809afe'
PRACTICE_ZIP = 'e538982b3dfa9643ff4821193102e8e49090c213f40e07a2a4bd4b92f8f116e1'
PRACTICE_BASE_WEAPONS = 'a983be7a344a3d8741182cb9d5c129619ce115dfdf71f83fe52453d4da60e026'
# Keep the original stock installer and signed archive bound to 0.42.0.
WEAPONS = '76d4223379bfcfa66f94c2b9f3daec8211657e8d318319afce5e103dd8e54298'
NVAULT = 'e6a24a81b205410e9b5eb62ca3b1e2bb8f49a0480d5e84b177d7a57c512a0af6'


def build(plugin, *, practice=False):
    require(digest(plugin) == (GATED_BINARY if practice else BINARY), 'Expected the reviewed host binary')
    files = {PLUGIN: plugin, LOADER: (PLUGIN + '\n').encode()}
    manifest = dict(schema=1, purpose='adaptive-rounds', version='0.1.0', slots=32,
                    playerStorage='0.45.0' if practice else '0.42.0',
                    teamSpawns='0.1.1' if practice else '0.1.0', practice=practice,
                    compiler='1.10.0.5481', reapi='5.24.0.300', debugLevel=1,
                    payload={name: digest(raw) for name, raw in files.items()})
    if practice:
        manifest.update(purpose='adaptive-rounds-practice', requiresPracticeSha256=PRACTICE_ZIP,
                        scoringGate='goldsrcops_practice_gate_v1')
    files['manifest.json'] = (json.dumps(manifest, separators=(',', ':')) + '\n').encode()
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w') as archive:
        for name, raw in files.items():
            entry = zipfile.ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100640 << 16
            archive.writestr(entry, raw)
    return output.getvalue()


def verify(raw, expected, *, practice=False):
    require(len(raw) < 65536 and digest(raw) == expected, 'Unexpected archive identity')
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        require(archive.namelist() == [PLUGIN, LOADER, 'manifest.json'], 'Unexpected members')
        require(all(0 < item.file_size == item.compress_size < 32768 and item.compress_type == zipfile.ZIP_STORED
                    for item in archive.infolist()), 'Unexpected entry')
        plugin = archive.read(PLUGIN)
        require(raw == build(plugin, practice=practice), 'Noncanonical archive')
        return plugin, archive.read(LOADER)
