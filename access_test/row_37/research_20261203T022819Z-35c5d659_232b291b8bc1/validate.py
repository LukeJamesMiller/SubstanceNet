"""Validate the preserved Census Small Area Income and Poverty Estimates evidence offline."""

from collections import Counter
from datetime import datetime
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

ARTIFACT = Path(__file__).resolve().parent
EVIDENCE = ARTIFACT / 'evidence'
ACCESS_TEST = ARTIFACT.parents[1]
POLICY_NAMES = {
    'row_01': ('policies.html', 'open-gov.html', 'open-data.html', 'citation.html',
               'census-robots.txt', 'files-robots.txt'),
    'row_02': ('api-terms.html', 'api-robots.txt'),
}
MAX_BYTES = 10_000_000
EXPECTED_OUTCOMES = {200: 22, 301: 1, 404: 1}
EXPECTED_IDENTIFIERS = {'  0': 'Delaware', '  1': 'Kent County',
                        '  3': 'New Castle County', '  5': 'Sussex County'}
TEST_NAME = 'est24-de.txt'
TEST_ADDRESS = ('https://www2.census.gov/programs-surveys/saipe/datasets/2024/'
                '2024-state-and-county/est24-de.txt')
TEST_HASH = '6371e467517b0f22daa853204c9261614eaa2cfa8e3a32bcbdece13e966dc17f'
INTERVALS = ((7, 15, 16, 24, 25, 33), (34, 38, 39, 43, 44, 48),
             (49, 57, 58, 66, 67, 75), (76, 80, 81, 85, 86, 90),
             (91, 99, 100, 108, 109, 117), (118, 122, 123, 127, 128, 132),
             (133, 139, 140, 146, 147, 153))
SECRET_PATTERNS = (
    rb'\b(?:[ps]k|tk)\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{10,}',
    rb'-----BEGIN (?:RSA |EC |OPENSSH |DSA |ENCRYPTED )?PRIVATE KEY-----',
    rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b',
    rb'\b(?:gh[pousr]_[a-zA-Z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b',
)
RECORD_FIELDS = (
    'Row', 'Source', 'Official pages', 'Routes', 'Barrier', 'Terms files', 'Terms result',
    'Automated access', 'Attribution wording', 'Test fetch', 'Native geography', 'Area covered',
    'Native time step', 'First and last period', 'Collection period held', 'Release schedule',
    'Revisions', 'History kept', 'Suppression', 'Definition breaks', 'Size', 'Rate limits',
    'Needs from Luke', 'Result',
)
EXTRA_ARCHIVE_YEARS = {1989, 1993}
FILE_EVIDENCE_COUNT = 51
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'


def check_secret_patterns(path):
    """Identify any candidate credential by path, without emitting its value."""
    body = path.read_bytes()
    for pattern in SECRET_PATTERNS:
        assert not re.search(pattern, body), f'Credential pattern in {path.name}'


def check_provenance(path):
    """Check the saved address, UTC time and exact body digest and size."""
    metadata = json.loads(path.read_text())
    if 'address' in metadata:
        address = metadata['address']
    else:
        address = metadata['url']
    assert urlsplit(address).scheme == 'https', path.name
    timestamp = metadata.get('utc') or metadata.get('retrieved_utc')
    assert datetime.fromisoformat(timestamp).utcoffset().total_seconds() == 0, path.name
    body_path = path.with_suffix('')
    body = body_path.read_bytes()
    assert sha256(body).hexdigest() == metadata['sha256'], path.name
    assert len(body) <= MAX_BYTES, path.name
    if 'bytes' in metadata:
        assert len(body) == metadata['bytes'], path.name
    return metadata


def check_test():
    """Check field widths, geography, interval ordering and two published point values."""
    provenance = check_provenance(EVIDENCE / f'{TEST_NAME}.json')
    assert provenance['address'] == TEST_ADDRESS
    assert provenance['status'] == 200
    assert provenance['content-type'] == 'text/plain'
    assert provenance['sha256'] == TEST_HASH
    body = (EVIDENCE / TEST_NAME).read_bytes()
    assert len(body) == 1060
    records = body.decode('ascii').splitlines()
    assert len(records) == len(EXPECTED_IDENTIFIERS)
    identifiers = {}
    for record in records:
        assert len(record) == 264
        assert record[0:2] == '10' and record[239:241] == 'DE'
        assert record[242:264] == 'est24-de.txt 07JAN2026'
        identifier = record[3:6]
        assert identifier not in identifiers
        identifiers[identifier] = record[193:238].rstrip()
        if identifier != '  0':
            assert record[154:192] == ' ' * 38
        for start, end, low_start, low_end, high_start, high_end in INTERVALS:
            point = Decimal(record[start:end].strip())
            lower = Decimal(record[low_start:low_end].strip())
            upper = Decimal(record[high_start:high_end].strip())
            assert 0 <= lower <= point <= upper
        if identifier == '  1':
            assert record[34:38] == '10.2'
            assert record[133:139].strip() == '78240'
    assert identifiers == EXPECTED_IDENTIFIERS
    print('County text passed: four records, three distinct county fields, intervals and blanks retained.')


def check_inventory_and_record():
    """Verify the directory-backed year claims and the 24 required fields."""
    index_text = (EVIDENCE / 'directory.html').read_text(encoding='latin1')
    listed = re.findall(r'href="((?:19|20)\d{2})/"', index_text)
    observed_years = set(map(int, listed))
    assert observed_years == EXTRA_ARCHIVE_YEARS | set(range(1995, 2025))
    county_directory = (EVIDENCE / 'directory-2024-county.html').read_text(encoding='latin1')
    states = re.findall(r'href="est24-([a-z]{2})\.txt"', county_directory)
    assert len(states) == len(set(states)) == FILE_EVIDENCE_COUNT
    assert not set(states).intersection({'as', 'gu', 'mp', 'pr', 'vi'})
    record = (ARTIFACT / 'record.md').read_text()
    matches = re.findall(r'^\| ([^|]+) \| (.+) \|$', record, flags=re.MULTILINE)
    assert matches[0] == ("Field", "Finding")
    matches = matches[1:]
    assert tuple(field for field, _ in matches[:len(RECORD_FIELDS)]) == RECORD_FIELDS
    for field, value in matches[:len(RECORD_FIELDS)]:
        assert value.strip(), field
    print('Year-directory inventory, 51 current jurisdiction files, and 24 required record fields passed.')


def main():
    """Run evidence integrity checks without issuing network requests."""
    outcomes = Counter()
    for path in sorted(EVIDENCE.glob('*.json')):
        metadata = check_provenance(path)
        assert metadata['user_agent'] == USER_AGENT
        assert metadata['saved'] == path.with_suffix('').name
        outcomes[metadata['status']] += 1
    assert outcomes == EXPECTED_OUTCOMES, outcomes
    print(f'{sum(outcomes.values())} request records and body hashes passed; statuses {dict(sorted(outcomes.items()))}.')
    for row, names in POLICY_NAMES.items():
        for name in names:
            check_provenance(ACCESS_TEST / row / 'evidence' / f'{name}.json')
    print('Eight reused policy and robots hashes and UTC timestamps passed.')
    for path in sorted(ARTIFACT.rglob('*')):
        if path.is_file():
            check_secret_patterns(path)
    print('No Mapbox, private-key, AWS access-key ID, or GitHub credential pattern matches.')
    check_test()
    check_inventory_and_record()


if __name__ == '__main__':
    main()
