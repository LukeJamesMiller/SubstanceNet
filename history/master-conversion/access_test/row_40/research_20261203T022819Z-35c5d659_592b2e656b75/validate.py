"""Check row 40 evidence integrity, release inventory and numerical test."""

import json
import os
from pathlib import Path
import re

from probe import EVIDENCE, MAX_BYTES, credential_spans, digest

ROOT = EVIDENCE.parent
TABLE_ROW = re.compile(r'^(?P<area>[A-Za-z].*?)[ \t]{2,}(?:\$?[\d,]+[ \t]+){4}\$?[\d,]+[ \t]*$', re.MULTILINE)
ANNUAL_DOCUMENTS = {'2016-20552', '2017-18431', '2018-19090', '2019-18608', '2020-17717',
                    '2021-16148', '2022-18905', '2023-18402', '2024-18002', '2025-16060'}
EXTRA_PATTERNS = re.compile(rb'(?i)(?:BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY|\bAKIA[A-Z0-9]{16}\b|\bgh[pousr]_[0-9A-Za-z]{30,}\b)')


def verify_evidence():
    """Check metadata addresses, times, body sizes and SHA-256 digests."""
    sidecars = sorted(EVIDENCE.glob('*.json'))
    count_requests = 0
    saved_paths = set()
    for sidecar in sidecars:
        metadata = json.loads(sidecar.read_bytes())
        if 'method' not in metadata:
            continue
        count_requests += 1
        assert metadata['address'].startswith('https://') and metadata['utc'].endswith('+00:00')
        if metadata['method'] == 'HEAD':
            assert 'saved' not in metadata and 'content-length' in metadata
            continue
        path = EVIDENCE / metadata['saved']
        saved_paths.add(path)
        body = path.read_bytes()
        assert len(body) == metadata['bytes'] <= MAX_BYTES
        assert digest(body) == metadata['sha256']
        assert metadata['original_bytes'] == metadata['bytes']
        assert metadata['original_sha256'] == metadata['sha256']
        assert 'redactions' not in metadata
    assert count_requests == 24 and len(saved_paths) == 22
    return count_requests, len(saved_paths)


def verify_findings():
    """Check annual issue identifiers, numeric rows and recorded route outcomes."""
    inventory = json.loads((EVIDENCE / 'fr-inventory.json').read_bytes())
    inventory_next = json.loads((EVIDENCE / 'fr-inventory-next.json').read_bytes())
    entries = inventory['results'] + inventory_next['results']
    assert len({entry['document_number'] for entry in entries}) == len(entries) == 106
    assert ANNUAL_DOCUMENTS <= {entry['document_number'] for entry in entries}
    revision = (EVIDENCE / 'fy2025-revision.html').read_text()
    begin = revision.index('   2025 Fair Market Rent area')
    end = revision.index('HUD has published these revised FMR values', begin)
    areas = TABLE_ROW.findall(revision[begin:end])
    assert len(areas) == len(set(areas)) == 60
    assert '762             937           1,038           1,454           1,743' in revision
    assert 'This notice corrects the effective date to be October 1, 2023.' in (
        EVIDENCE / 'fy2024-correction.html').read_text()
    workbook_reply = json.loads((EVIDENCE / 'fy2020-workbook.json').read_bytes())
    assert workbook_reply['status'] == 202 and workbook_reply['content-length'] == '0'
    gdb_reply = json.loads((EVIDENCE / 'legacy-fgdb.json').read_bytes())
    assert gdb_reply['status'] == 200 and int(gdb_reply['content-length']) > MAX_BYTES
    return len(areas)


def verify_record_and_credentials():
    """Check required record fields, local links and credential patterns."""
    record = (ROOT / 'record.md').read_text()
    table = record.split('## Annual issuances and corrections')[0]
    fields = [line.split('|')[2].strip() for line in table.splitlines() if line.startswith('| ') and not line.startswith('| Field |')]
    assert len(fields) == 24 and all(fields)
    for target in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', record):
        if '://' not in target:
            assert (ROOT / target).is_file(), target
    count_files = 0
    environment_token = os.environ.get('HUD_API_TOKEN', '').encode()
    for path in ROOT.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            body = path.read_bytes()
            assert not credential_spans(body) and not EXTRA_PATTERNS.search(body), path.name
            assert not environment_token or environment_token not in body, path.name
            count_files += 1
    return count_files


if __name__ == '__main__':
    requests, bodies = verify_evidence()
    areas = verify_findings()
    files = verify_record_and_credentials()
    print(f'PASS: {requests} requests, {bodies} original bodies, 10 annual notices, '
          f'{areas} revised rent areas, required fields and local links, and {files} scanned files.')
