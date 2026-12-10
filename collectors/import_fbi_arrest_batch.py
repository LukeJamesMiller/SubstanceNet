"""Register a checked national arrest package without repeating the broker request."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import zipfile

from census_gazetteer import save_json
from index_changed_source import index

REPOSITORY = Path(__file__).resolve().parents[1]
SNAPSHOT = 'first-2025-12'
ROW = Path('snapshots') / SNAPSHOT / 'row_46'
RECORDS = Path('collection_records/fbi-crime')
PROGRAMS = {
    Path('collectors/recover_asr.py'), Path('collectors/prepare_asr_integration.py'),
    Path('collectors/recover_legacy_asr.py'), Path('collectors/prepare_legacy_asr_integration.py'),
    Path('collectors/fbi_arrest_legacy_layout.py'),
    Path('collectors/fbi_arrest_2017_layout.py'),
    Path('collectors/prepare_fbi_asr_2017_integration.py'),
    Path('collectors/recover_fbi_asr_2017.py'),
}
CREDENTIAL_PATTERN = re.compile(rb'(?:sk|pk|tk)\.[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9]{36,}|X-Amz-Signature=[0-9a-fA-F]{64}', re.I)


def sha256(path):
    """Hash a file without loading its decompressed contents into memory."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def register(workspace, year, *, verify_only=False):
    """Validate the file mapping, native checks and inputs before changing either manifest."""
    workspace = workspace.resolve(strict=True)
    plan = json.loads((workspace / f'validated-{year}/integration-plan.json').read_text())
    assert (plan['source_row'], plan['snapshot'], plan['reporting_year']) == (46, SNAPSHOT, year)
    name = f'asr-{year}.zip'
    sources = {}
    secrets = []
    for key, value in os.environ.items():
        if len(value) > 8 and any(marker in key.upper() for marker in ('TOKEN', 'PASSWORD', 'API_KEY')):
            secrets.append(value.encode())
    additions = {}
    for target, receipt in plan['files'].items():
        target = Path(target)
        assert not target.is_absolute() and '..' not in target.parts
        permitted = (target in PROGRAMS or target.is_relative_to(RECORDS / f'asr-{year}-staging')
                     or target.is_relative_to(ROW / f'arrest-{year}') or target in (ROW / name, ROW / (name + '.sidecar.json')))
        assert permitted and (REPOSITORY / target).resolve() == REPOSITORY / target
        source = (workspace / receipt['private_file']).resolve(strict=True)
        assert source.is_relative_to(workspace) and source.is_file()
        payload = source.read_bytes()
        assert len(payload) == receipt['bytes'] and hashlib.sha256(payload).hexdigest() == receipt['sha256']
        assert not CREDENTIAL_PATTERN.search(payload) and not any(secret in payload for secret in secrets)
        destination = REPOSITORY / target
        assert not destination.exists() or sha256(destination) == receipt['sha256']
        sources[target] = source
        if target.is_relative_to(ROW):
            additions[target.relative_to(ROW).as_posix()] = receipt['sha256']
    assert additions == plan['row_manifest_additions']
    sidecar = json.loads(sources[ROW / (name + '.sidecar.json')].read_text())
    assert sidecar['sha256'] == additions[name] and sidecar['file_name'] == name
    for path, digest in sidecar['terms_file'].items():
        assert sha256(REPOSITORY / path) == digest
    rows = 0
    members = set()
    with zipfile.ZipFile(sources[ROW / name]) as archive:
        for target, source in sources.items():
            if target.name != 'checks.json':
                continue
            check = json.loads(source.read_text())
            member = check['member']
            assert member not in members and check['reporting_year'] == year
            members.add(member)
            info = archive.getinfo(member)
            assert check['member_crc32'].lower() == f'{info.CRC:08x}' and info.file_size == check['member_uncompressed_bytes']
            for filename, identity in check['outputs'].items():
                part = target.parent / filename
                assert part in sources and sources[part].stat().st_size == identity['bytes']
                assert additions[part.relative_to(ROW).as_posix()] == identity['sha256']
            verification = check['verification']
            partition = check['partition']
            assert verification['byte_equal'] and verification['saved_text_identifiers_match'] and verification['saved_context_matches']
            assert verification['saved_wide_rows'] == partition['source_lines'] and partition['start_line'] == 1
            assert verification['suppressed_by_source_flags'] == partition['source_numeric_suppression_markers']
            with archive.open(member) as stream:
                assert hashlib.file_digest(stream, 'sha256').hexdigest() == verification['reconstructed_sha256'] == partition['source_partition_sha256']
            for program, digest in check['programs'].items():
                relative = Path('collectors') / program
                assert sha256(sources.get(relative, REPOSITORY / relative)) == digest
            rows += partition['source_lines']
        assert members == set(archive.namelist()) and len(members) == 4
    assert rows == plan['validation']['record_lines_reconstructed']
    manifest_path = REPOSITORY / ROW / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    for relative, digest in additions.items():
        assert manifest['files'].get(relative, digest) == digest
    if verify_only:
        print(f'{year}: verified {len(sources)} files; {len(additions)} proposed snapshot entries; {rows:,} source lines; no writes')
        return
    for target, source in sources.items():
        destination = REPOSITORY / target
        if not destination.exists():
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
    manifest['files'].update(additions)
    manifest['files'] = dict(sorted(manifest['files'].items()))
    save_json(manifest_path, manifest)
    print(f'{year}: verified {len(sources)} files; registered {len(additions)} snapshot entries; {rows:,} source lines')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workspace', type=Path)
    parser.add_argument('years', nargs='+', type=int)
    parser.add_argument('--verify-only', action='store_true')
    arguments = parser.parse_args()
    assert len(set(arguments.years)) == len(arguments.years)
    for year in arguments.years:
        register(arguments.workspace, year, verify_only=arguments.verify_only)
    # Index once after every year in the batch has been registered.
    if not arguments.verify_only:
        index(SNAPSHOT, ROW.name)
