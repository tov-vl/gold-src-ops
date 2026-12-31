"""Exact host package admission. A new build needs a new reviewed input pin."""
import hashlib
import io
import json
from pathlib import Path
import stat
import zipfile

STABLE = '64c819d7e264bb7ffc69a207bec884acbb78c1b1100b7a7ad0fe91e81ece9395'
# Includes compiler inputs, both AMXX digests, configuration, libraries and notices.
REVIEWED = 'fc89305443c5870ea8c61ffc002d898fc5cbdf97aa25f7e100a282feed17e134'
LIMIT = 4 << 20


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def host_manifest(build):
    if digest(build) != REVIEWED:
        raise ValueError('Unreviewed build inputs or payload')
    inputs = json.loads(build)
    return encode(dict(schema=1, profile='solo-practice-host-v1', startup='off', quota=0,
                       stableManifestSha256=STABLE, reviewedBuild=inputs,
                       guardSha256=digest(Path(__file__).with_name('game-event-persistent.sh').read_bytes())))


def verify(raw):
    if len(raw) > LIMIT:
        raise ValueError('Oversize practice package')
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        if archive.comment or len(archive.infolist()) != 23:
            raise ValueError('Unexpected archive shape')
        for row in archive.infolist():
            if not (row.orig_filename == row.filename and not row.extra and not row.comment
                    and row.compress_type == zipfile.ZIP_DEFLATED and row.flag_bits == 0
                    and row.external_attr >> 16 == stat.S_IFREG | 0o644 and 0 < row.file_size <= LIMIT):
                raise ValueError('Unexpected practice entry')
        info = archive.getinfo('manifest.json')
        if info.file_size > 65536:
            raise ValueError('Oversize manifest')
        manifest = archive.read(info)
        build = json.loads(manifest).get('reviewedBuild')
        if not build or manifest != host_manifest(encode(build)):
            raise ValueError('Expected the disabled host profile')
        pins = build['files']
        if archive.namelist() != sorted([*pins, 'manifest.json']):
            raise ValueError('Unexpected or duplicate entry')
        files = {}
        for name, pin in pins.items():
            body = archive.read(name)
            if digest(body) != pin:
                raise ValueError('Practice file drift')
            if name.startswith('cstrike/'):
                files[name] = body
        return build, files
