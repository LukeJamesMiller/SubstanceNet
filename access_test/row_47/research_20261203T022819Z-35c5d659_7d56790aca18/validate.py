"""Check retained ACS evidence and report county records without changing them."""

from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re

from probe import EVIDENCE, LIMIT, MAX_REQUESTS, credential_matches

COUNTY_ID = re.compile(r'0500000US([0-9]{2})([0-9]{3})')
TABLE = 'B08503'
EXPECTED_IDENTIFIERS = {'0500000US01001', '0500000US11001', '0500000US72001'}
NEGATIVE_MARKER = re.compile(r'-([0-9])\1{8}')
RECORD = Path(__file__).with_name('record.md')


def validate_evidence():
    """Verify body hashes, metadata fields and retained content sizes."""
    manifests = sorted(EVIDENCE.glob('*.json'))
    assert len(manifests) == MAX_REQUESTS
    responses = set()
    for manifest in manifests:
        metadata = json.loads(manifest.read_text())
        assert metadata['request'].startswith('https://')
        assert metadata['retrieved_utc']
        assert metadata['status'] in {200, 404}
        assert not credential_matches(manifest.read_bytes())
        if metadata['body'] is None:
            assert metadata['method'] == 'HEAD'
            continue
        path = EVIDENCE / metadata['body']
        contents = path.read_bytes()
        assert len(contents) == metadata['bytes'] <= LIMIT
        assert hashlib.sha256(contents).hexdigest() == metadata['sha256']
        assert not credential_matches(contents)
        responses.add(path)
    assert responses == set(EVIDENCE.glob('*.body'))
    print(f'{len(manifests)} request manifests; {len(responses)} bodies pass hashes, size cap and configured credential scan')


def validate_sample():
    """Check the table schema, county codes and released estimate cells."""
    expected_columns = ['GEO_ID']
    for line_number in range(1, 8):
        expected_columns.extend([f'{TABLE}_E{line_number:03}', f'{TABLE}_M{line_number:03}'])
    identifiers = set()
    jurisdiction_counts = Counter()
    markers = Counter()
    row_count = 0
    with (EVIDENCE / 'sample.body').open(newline='') as sample:
        reader = csv.reader(sample, delimiter='|')
        assert next(reader) == expected_columns
        for row in reader:
            row_count += 1
            assert len(row) == len(expected_columns)
            county = COUNTY_ID.fullmatch(row[0])
            if not county:
                continue
            assert row[0] not in identifiers
            identifiers.add(row[0])
            jurisdiction_counts[county[1]] += 1
            for value in row[1:]:
                if not value or NEGATIVE_MARKER.fullmatch(value):
                    markers[value] += 1
                else:
                    assert float(value) >= 0
    assert EXPECTED_IDENTIFIERS.issubset(identifiers)
    assert sum(jurisdiction_counts.values()) == 3199
    assert len(jurisdiction_counts) == 52
    print(f'{row_count} geographic rows; {len(identifiers)} distinct counties and county equivalents')
    print('County rows by jurisdiction:', sorted(jurisdiction_counts.items()))
    print('Connecticut:', sorted(code for code in identifiers if code.startswith('0500000US09')))
    print('County cell markers:', sorted(markers.items()))


def validate_record():
    """Check the record's expected number of nonempty fields and reference labels."""
    text = RECORD.read_text()
    table = text.split('| Field | Finding |', 1)[1].split('\n\n', 1)[0]
    fields = [line for line in table.splitlines() if line.startswith('| ') and not line.startswith('| ---')]
    assert len(fields) == 24
    for field in fields:
        assert field.split('|', maxsplit=2)[2].strip().rstrip('|').strip()
    references = set(re.findall(r'^\[([^]]+)\]: ', text, re.MULTILINE))
    for reference in re.findall(r'\[[^]\n]+\]\[([^]\n]+)\]', text):
        assert reference in references, reference
    print('24 populated fields; reference labels resolve')


if __name__ == '__main__':
    validate_evidence()
    validate_sample()
    if '| Field | Finding |' in RECORD.read_text():
        validate_record()
