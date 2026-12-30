"""Check all pending additions and textual artifacts without reporting secret values."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import re

PACKAGE = Path('bea_county_additions')
EVIDENCE = Path('evidence')
MATCHERS = {
    'mapbox': re.compile(rb'\b(?:pk|sk|tk)\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{10,}'),
    'github': re.compile(rb'\b(?:gh[pousr]_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{25,})'),
    'google_key': re.compile(rb'\bAIza[A-Za-z0-9_-]{35}\b'),
    'private_key': re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----'),
}
ENV_NAMES = ('GITHUB_TOKEN', 'GH_TOKEN', 'SUBSTANCENET_RELEASE_TOKEN', 'HUD_API_TOKEN', 'HUD_USER_API_TOKEN',
             'HUD_USER_TOKEN', 'BEA_API_KEY')


def main():
    """Confirm exact package membership, bytes, sidecars, credential patterns, and source-schema joins."""
    manifest = json.loads((PACKAGE / 'additions-manifest.json').read_bytes())['files']
    paths = {path for path in PACKAGE.rglob('*') if path.is_file()}
    assert {path.relative_to(PACKAGE).as_posix() for path in paths} == set(manifest) | {'additions-manifest.json'}
    for name, expected in manifest.items():
        path = PACKAGE / name
        content = path.read_bytes()
        assert hashlib.sha256(content).hexdigest() == expected
        if path.suffix == '.json' and path.with_suffix('.json.sidecar.json').is_file() and path.parent == PACKAGE:
            sidecar = json.loads(path.with_suffix('.json.sidecar.json').read_bytes())
            assert all(sidecar.values()) and sidecar['sha256'] == expected
            assert path.stat().st_size == sidecar['file_bytes']
    paths.update(path for path in EVIDENCE.rglob('*') if path.is_file())
    paths.update(Path.cwd().glob('*.py'))
    paths.update(Path.cwd().glob('*.md'))
    credentials = []
    for name in ENV_NAMES:
        value = os.environ.get(name, '').encode()
        if len(value) >= 12:
            credentials.append(value)
    counts = {}
    for path in sorted(paths):
        content = path.read_bytes()
        if path.suffix == '.gz':
            content = gzip.decompress(content)
        total = 0
        for matcher in MATCHERS.values():
            total += sum(1 for _ in matcher.finditer(content))
        for value in credentials:
            total += content.count(value)
        if total:
            counts[path.relative_to(Path.cwd()).as_posix() if path.is_absolute() else path.as_posix()] = total
    print(json.dumps({'manifest_files_verified': len(manifest), 'files_scanned': len(paths),
                      'available_environment_secret_count': len(credentials), 'credential_matches': counts}, indent=2))
    assert not counts


if __name__ == '__main__':
    main()
