"""Produce and verify row 11 manifest additions without updating a repository."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.robotparser import RobotFileParser

from derive_miov import CITATION, PROFILE, PROFILE_RECEIPT, RELEASE, SOURCE, SOURCE_RECEIPT, WORKBOOK, WORKBOOK_RECEIPT
from fetch_miov import SECRET

SNAPSHOT = 'first-2025-12'
ROW_DIRECTORY = Path('snapshots') / SNAPSHOT / 'row_11'
RECORD_DIRECTORY = Path('collection_records/cdc-miov')
ACCESS = Path('access_test/row_11')
ROBOTS = ACCESS / 'evidence/portal-robots.txt'
ROBOTS_RECEIPT = ACCESS / 'requests/portal-robots.json'
WORKS = ACCESS / 'evidence/works-policy.txt'
WORKS_RECEIPT = ACCESS / 'requests/works-policy.json'
COPYRIGHT = ACCESS / 'evidence/works-current.txt'
COPYRIGHT_RECEIPT = ACCESS / 'requests/works-current.json'
METHODS_BODY = RECORD_DIRECTORY / 'miov-methods-landing.body'
METHODS_RECEIPT = RECORD_DIRECTORY / 'miov-methods-landing.receipt.json'
MANIFEST_INPUT = RECORD_DIRECTORY / 'manifest-input.json'
FETCH_SCRIPT = Path('collectors/fetch_miov.py')
PROFILE_SCRIPT = RECORD_DIRECTORY / 'verify_alternate.py'
PROFILE_MODULE = RECORD_DIRECTORY / 'probe_successor.py'
MAPBOX = re.compile(rb'(?:sk|pk)\.eyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{8,}')
BASE_MANIFEST_HASH = '5a1ada283dda1d17e76ca0b7de686fed6ee419eb90172bec1d697a459959183e'
FETCH_JOB = '20261210T012602Z-f23e1ba6-b5f0ed0bc469'
PROFILE_JOB = '20261210T004613Z-80482b6d-749c50a5e07f'
NONENDORSEMENT = 'You cannot use government materials in a way that implies endorsement by a government agency, official, or employee.'


def load(path):
    """Read UTF-8 JSON."""
    return json.loads(path.read_text(encoding='utf-8'))


def sha256(path):
    """Hash a file without modifying it."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify_receipt(path, receipt):
    """Check actual bytes and hash against the original receipt."""
    assert path.stat().st_size == receipt.get('bytes', receipt.get('bytes_read')), path
    assert sha256(path) == receipt['sha256'], path


def metadata_or_verify(path, expected, verify):
    """Write a new artifact or check an existing one against expected provenance."""
    if verify:
        assert load(path) == expected, path
        return
    with path.open('x', encoding='utf-8') as stream:
        json.dump(expected, stream, indent=2)
        stream.write('\n')


def run(package, reference, verify):
    """Check the saved terms, register sidecars, and inventory staged additions."""
    row = package / ROW_DIRECTORY
    terms = []
    for body, receipt in ((WORKS, WORKS_RECEIPT), (COPYRIGHT, COPYRIGHT_RECEIPT), (ROBOTS, ROBOTS_RECEIPT)):
        provenance = load(reference / receipt)
        verify_receipt(reference / body, provenance)
        terms.append({'path': str(body), 'sha256': provenance['sha256'], 'accepted': False})
    assert NONENDORSEMENT in (reference / COPYRIGHT).read_text(encoding='utf-8')
    assert load(reference / WORKS_RECEIPT)['address'] == 'https://www.usa.gov/government-works'
    assert load(reference / COPYRIGHT_RECEIPT)['address'] == 'https://www.usa.gov/government-copyright'
    robots = RobotFileParser()
    robots.parse((reference / ROBOTS).read_text(encoding='utf-8').splitlines())
    assert robots.crawl_delay('*') == 1
    for receipt_path in (SOURCE_RECEIPT, WORKBOOK_RECEIPT, PROFILE_RECEIPT):
        assert robots.can_fetch('*', load(row / receipt_path)['address']), receipt_path
    methods = load(package / METHODS_RECEIPT)
    verify_receipt(package / METHODS_BODY, methods)
    assert methods['status'] == 403
    profile = load(row / PROFILE)
    assert profile['licenseId'] == 'USGOV_WORKS'
    terms.insert(0, {'path': str(ROW_DIRECTORY / PROFILE), 'sha256': sha256(row / PROFILE), 'accepted': False})
    historical_download = {'path': str(FETCH_SCRIPT), 'workspace_job': FETCH_JOB,
                           'script_sha256': sha256(package / FETCH_SCRIPT),
                           'commit': 'not committed when executed; exact script retained'}
    for payload, receipt_name in ((SOURCE, SOURCE_RECEIPT), (WORKBOOK, WORKBOOK_RECEIPT),
                                  (PROFILE, PROFILE_RECEIPT)):
        provenance = load(row / receipt_name)
        assert provenance['status'] == 200
        verify_receipt(row / payload, provenance)
        table = payload == SOURCE
        browser_profile = payload == PROFILE
        collector = historical_download
        if browser_profile:
            collector = {'path': str(PROFILE_SCRIPT), 'workspace_job': PROFILE_JOB,
                         'script_sha256': sha256(package / PROFILE_SCRIPT),
                         'imported_module': str(PROFILE_MODULE),
                         'imported_module_sha256': sha256(package / PROFILE_MODULE),
                         'commit': 'not committed when executed; exact scripts retained'}
        notes = 'Publisher documentation for psx4-wq38, not a separate observation product.'
        if table:
            notes = ('Whole CDC NCIPC Mapping Injury, Overdose, and Violence county export. '
                     'Annual 2019–2024 and distinct outcome-specific trailing periods in 2025–2026. No annual 2025. '
                     'Analysis dates are not verified publication dates. Not a continuation of the incumbent NCHS series.')
        sidecar = {
            'source_row': 11, 'source_name': 'NCHS model-based county overdose rates',
            'publisher_product': profile['name'], 'source_address': provenance['address'],
            'request': 'GET ' + provenance['address'],
            'retrieved_utc': provenance.get('retrieved_utc', provenance.get('retrieved_at_utc')),
            'sha256': provenance['sha256'], 'file_name': str(payload),
            'file_bytes': provenance.get('bytes', provenance.get('bytes_read')),
            'release': RELEASE if table else 'psx4-wq38 publisher documentation; version date not verified',
            'status_in_source': 'no row-level provisional or final field' if table else 'not applicable (documentation)',
            'terms_file': terms,
            'native_geography': 'county or equivalent of residence' if table else 'not applicable (documentation)',
            'native_time_step': 'annual and trailing twelve months' if table else 'not applicable (documentation)',
            'coverage_start': '2019-01-01' if table else 'not applicable (documentation)',
            'coverage_end': '2026-07-31' if table else 'not applicable (documentation)',
            'collector': collector, 'snapshot': SNAPSHOT, 'manual_steps': 'none',
            'transfer_receipt': str(ROW_DIRECTORY / receipt_name),
            'notes': notes + ' ' + CITATION,
        }
        assert all(value not in ('', None, [], {}) for value in sidecar.values())
        metadata_or_verify(row / (str(payload) + '.sidecar.json'), sidecar, verify)
    issues = load(row / 'psx4-wq38.issues.json')
    variables = load(row / 'psx4-wq38.variables.json')
    assert issues['input_sha256'] == variables['input_sha256'] == {
        str(path): sha256(row / path) for path in (SOURCE, PROFILE, WORKBOOK)}
    assert sha256(row / 'psx4-wq38.long.csv.gz') == issues['derived_sha256']
    assert sha256(reference / ROW_DIRECTORY / 'manifest.json') == BASE_MANIFEST_HASH
    baseline = load(reference / ROW_DIRECTORY / 'manifest.json')
    assert baseline['snapshot'] == SNAPSHOT and baseline['end_month'] == '2025-12'
    additions = {}
    for path in sorted(row.rglob('*')):
        if path.is_file():
            additions[str(path.relative_to(row))] = sha256(path)
    assert len(additions) == 12 and additions.keys().isdisjoint(baseline['files'])
    manifest_input = {'snapshot': SNAPSHOT, 'end_month': baseline['end_month'], 'source_row': 11,
                      'manifest_path': str(ROW_DIRECTORY / 'manifest.json'), 'base_manifest_sha256': BASE_MANIFEST_HASH,
                      'files': additions}
    metadata_or_verify(package / MANIFEST_INPUT, manifest_input, verify)
    for path in sorted(package.rglob('*')):
        if path.is_file():
            data = path.read_bytes()
            assert not (SECRET.search(data) or MAPBOX.search(data)), f'Possible credential in {path}'
    print(f'{len(additions)} new manifest entries; 3 payload sidecars and receipts; '
          'reused terms verified; methods 403 preserved; no credential-pattern matches')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package-root', required=True, type=Path)
    parser.add_argument('--reference-repository', required=True, type=Path)
    parser.add_argument('--verify', action='store_true')
    arguments = parser.parse_args()
    run(arguments.package_root, arguments.reference_repository, arguments.verify)
