#!/usr/bin/env python3
"""Stage verified 2023–2024 HRSA originals, derived tables, and manifest additions offline."""
import gzip
import hashlib
import json
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
import re
import shutil
import sys
from xml.etree import ElementTree
from zipfile import ZipFile

from recover_batch import FIRST_CHOICES, REPOSITORY, WORKSPACE

sys.path.insert(0, str(REPOSITORY / 'collectors'))
import validate_hrsa_original as validation
from parse_hrsa_sites import write_checked_table
from recover_hrsa_site_years import EVIDENCE, REGISTERED

PACKAGE = WORKSPACE / 'registration'
SNAPSHOT_FILES = PACKAGE / 'snapshot_files'
EVIDENCE_FILES = PACKAGE / 'capture_evidence'
ORIGINAL_NAME = 'Health_Center_Service_Delivery_and_LookAlike_Sites.xlsx'
EXPECTED_SHAPES = {'20230322140549': ('2023-03-22', 16773, 61),
                   '20240602031422': ('2024-05-31', 17798, 61)}
DICTIONARY_SHAPE = (62, 2)
CREDENTIAL_PATTERNS = {
    'Mapbox secret-token': re.compile(rb'(?<![A-Za-z0-9_])sk\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{8,}'),
    'GitHub token': re.compile(rb'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b'),
    'private key header': re.compile(rb'-----BEGIN (?:[A-Z0-9]+ )?PRIVATE KEY-----'),
}


def sha256(path):
    """Hash bytes without modifying the file."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def save_json(path, value):
    """Write explicit private metadata without replacing an existing file."""
    with path.open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def scan_bytes(data, label):
    """Raise with a pattern name and location only; never display a match."""
    for pattern_name, pattern in CREDENTIAL_PATTERNS.items():
        count = sum(1 for _match in pattern.finditer(data))
        validation.require(count == 0, f'{label}: {count} {pattern_name} matches')


def verify_capture(capture, cdx_entry):
    """Cross-check archived HTTP metadata, CDX, local bytes, and workbook profile."""
    prefix = 'sites-' + capture
    receipt_path = WORKSPACE / 'receipts' / (prefix + '.json')
    receipt = json.loads(receipt_path.read_text())
    source = WORKSPACE / receipt['body']
    validation.require(source.resolve().parent == WORKSPACE / 'private_quarantine', 'Unexpected source path')
    replay = f"https://web.archive.org/web/{capture}id_/{cdx_entry['original']}"
    captured_at = datetime.strptime(capture, '%Y%m%d%H%M%S').replace(tzinfo=timezone.utc)
    headers = receipt['headers']
    validation.require(receipt['url'] == replay and receipt['method'] == 'GET', 'Unexpected replay request')
    validation.require(receipt['http_status'] == 200 and receipt['complete'], 'Incomplete archive transfer')
    validation.require(parsedate_to_datetime(headers['Memento-Datetime']) == captured_at, 'Wrong replay timestamp')
    expected_bytes = int(headers['X-Archive-Orig-Content-Length'])
    validation.require(expected_bytes == int(headers['Content-Length']) == receipt['bytes'], 'Length discrepancy')
    validation.require(receipt['robots_receipt'] == 'robots-wayback' and
                       receipt['terms_receipts'] == ['ia-terms-metadata'], 'Wrong access evidence')
    profile = validation.validate_original(source, 'xlsx', expected_bytes, cdx_entry['digest'], capture)
    validation.require(profile['sha256'] == receipt['sha256'] and profile['scope'] == 'in scope', 'Integrity or period mismatch')
    expected_date, expected_rows, expected_width = EXPECTED_SHAPES[capture]
    validation.require((profile['internal_refresh_date'], profile['rows'], profile['columns']) ==
                       (expected_date, expected_rows, expected_width), 'Unexpected source shape or internal date')
    return source, receipt_path, receipt, profile


def stage_capture(capture, cdx_entry, manifest, sidecar_template, known_dates):
    """Preserve native site and dictionary values with byte and field checks."""
    source, receipt_path, receipt, profile = verify_capture(capture, cdx_entry)
    as_of = profile['internal_refresh_date']
    validation.require(as_of not in known_dates, 'Observation date is already registered')
    known_dates.add(as_of)
    body = source.read_bytes()
    scan_bytes(body, source.name)
    with ZipFile(source) as workbook:
        for member in workbook.namelist():
            scan_bytes(workbook.read(member), f'{source.name}/{member}')
        names = ElementTree.fromstring(workbook.read('xl/workbook.xml')).find(validation.MAIN + 'sheets')
        validation.require([sheet.get('name') for sheet in names] ==
                           ['SITE_FQHC_FQHC_LAL_DD_VX', 'Data Dictionary'], 'Unexpected workbook sheets')
    directory = SNAPSHOT_FILES / as_of
    directory.mkdir()
    target = directory / ORIGINAL_NAME
    shutil.copyfile(source, target)
    validation.require(sha256(target) == profile['sha256'], 'Staged original differs from archive response')
    sidecar = dict(sidecar_template)
    sidecar.update(source_address=receipt['url'], retrieved_utc=receipt['finished_utc'], sha256=profile['sha256'],
                   file_name=str(target.relative_to(SNAPSHOT_FILES)), file_bytes=profile['bytes'],
                   release='Warehouse refresh ' + as_of, coverage_start=as_of, coverage_end=as_of,
                   collector='recover_batch.py and build_registration.py; reuses collectors/recover_hrsa_site_years.py',
                   capture_utc=receipt['headers']['Memento-Datetime'], publisher_address=cdx_entry['original'],
                   snapshot=manifest['snapshot'])
    save_json(directory / (ORIGINAL_NAME + '.sidecar.json'), sidecar)
    table_specs = (('sites', 1, profile['rows'], profile['columns']),
                   ('dictionary', 2, *DICTIONARY_SHAPE))
    checks = []
    for name, sheet, count, width in table_specs:
        records = list(validation.xml_rows(body, sheet, False))
        table = directory / (name + '.csv.gz')
        check = write_checked_table(table, records, count, width, False)
        with gzip.open(table, 'rb') as stream:
            scan_bytes(stream.read(), str(table.relative_to(PACKAGE)))
        checks.append(dict(**check, source_sha256=profile['sha256'], refresh_date=as_of))
        if sheet == 1:
            profile['native_site_field_names'] = records[0]
    save_json(directory / 'verification.json', checks)
    shutil.copyfile(receipt_path, EVIDENCE_FILES / receipt_path.name)
    profile['file'] = str(target.relative_to(PACKAGE))
    profile['verified_workbook_member_scan'] = {label: 0 for label in CREDENTIAL_PATTERNS}
    profile['verified_cdx_entry'] = cdx_entry
    save_json(EVIDENCE_FILES / ('sites-' + capture + '-profile.json'), profile)
    print(f'{as_of}: {profile["rows"]} site records and {DICTIONARY_SHAPE[0]} dictionary records checked', flush=True)
    return {str(path.relative_to(SNAPSHOT_FILES)): sha256(path) for path in sorted(directory.iterdir())}


def main():
    """Build a registration delta, without writing to the original snapshot or its index."""
    manifest = json.loads((REGISTERED / 'manifest.json').read_text())
    sidecar_template = json.loads((REGISTERED / '2022-01-21' / (ORIGINAL_NAME + '.sidecar.json')).read_text())
    for path, digest in sidecar_template['terms_file'].items():
        validation.require(sha256(REPOSITORY / path) == digest, 'Terms evidence hash mismatch')
    cdx_body = EVIDENCE / 'cdx-xlsx-response.json'
    cdx_receipt = json.loads((EVIDENCE / 'cdx-xlsx.json').read_text())
    validation.require(sha256(cdx_body) == cdx_receipt['sha256'], 'CDX index hash mismatch')
    header, *entries = json.loads(cdx_body.read_text())
    cdx = {entry[0]: dict(zip(header, entry, strict=True)) for entry in entries}
    known_dates = set()
    for filename in manifest['files']:
        if filename.endswith('.sidecar.json'):
            item = json.loads((REGISTERED / filename).read_text())
            known_dates.add(item['coverage_start'])
    SNAPSHOT_FILES.mkdir(parents=True, exist_ok=False)
    EVIDENCE_FILES.mkdir()
    # The 2023 workbook stores this refresh label as an ordinary shared string, not a serial.
    # Only the coverage validator interprets it. The table keeps the original string.
    additions = {}
    for capture in FIRST_CHOICES:
        additions.update(stage_capture(capture, cdx[capture], manifest, sidecar_template, known_dates))
    validation.require(not additions.keys() & manifest['files'].keys(), 'Snapshot path collision')
    save_json(PACKAGE / 'manifest_additions.json', {
        'source_row': 28, 'snapshot': manifest['snapshot'], 'end_month': manifest['end_month'],
        'reviewed_base_manifest_sha256': sha256(REGISTERED / 'manifest.json'), 'files': additions})
    for path in PACKAGE.rglob('*.json'):
        scan_bytes(path.read_bytes(), str(path.relative_to(PACKAGE)))
    print(f'{len(additions)} snapshot additions; {len(list(EVIDENCE_FILES.iterdir()))} evidence files', flush=True)


if __name__ == '__main__':
    main()
