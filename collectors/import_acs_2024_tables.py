"""Register verified 2020–2024 ACS Detailed Table partitions, without reprocessing originals."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path('snapshots/first-2025-12/row_47')
EDITION = SOURCE / '2020-2024'
PARSER = ROOT / 'collectors/parse_acs_2024_counties.py'


def digest(path):
    """Compute the exact SHA-256 of a candidate or registered file."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def register(workspace):
    """Preflight the full candidate set, then register verified copies together."""
    workspace = workspace.resolve(strict=True)
    plan = json.loads((workspace / 'integration-plan.json').read_text())
    if digest(PARSER) != plan['provenance']['parser_sha256']:
        raise ValueError('Candidate parser identity changed')
    manifest_path = ROOT / SOURCE / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    candidates = []
    for destination_name, entry in plan['candidate_files'].items():
        relative = Path(entry['relative_to_batch'])
        destination = ROOT / EDITION / relative
        original = workspace / 'batch' / relative
        if (destination_name != str(EDITION / relative) or relative.is_absolute() or '..' in relative.parts
                or not original.resolve().is_relative_to(workspace / 'batch')):
            raise ValueError('Unexpected candidate path')
        key = str(destination.relative_to(ROOT / SOURCE))
        expected = entry['sha256']
        if original.stat().st_size != entry['bytes'] or digest(original) != expected:
            raise ValueError(f'Candidate changed: {key}')
        if key in manifest['files'] and manifest['files'][key] != expected:
            raise ValueError(f'Conflicting registration: {key}')
        if destination.exists() and digest(destination) != expected:
            raise ValueError(f'Conflicting destination: {key}')
        candidates.append((original, destination, key, expected))
    for original, destination, key, expected in candidates:
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists():
            shutil.copyfile(original, destination)
        if digest(destination) != expected:
            raise ValueError(f'Copy verification failed: {key}')
        manifest['files'][key] = expected
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')
    print(f'Checked and registered {len(candidates)} candidate paths')


if __name__ == '__main__':
    arguments = argparse.ArgumentParser(description=__doc__)
    arguments.add_argument('workspace', type=Path)
    register(arguments.parse_args().workspace)
