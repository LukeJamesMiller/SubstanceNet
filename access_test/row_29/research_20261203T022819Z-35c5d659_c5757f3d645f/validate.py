"""Check the Provider of Services records locally without repeating requests."""

from datetime import datetime
from hashlib import sha256
import json
from zipfile import ZipFile

from probe import (CREDENTIAL_PATTERN, DIRECTORY, EVIDENCE, FAMILIES, MAX_BYTES, MAX_REQUESTS,
                   get_inventory, verified_terms)

EXPECTED_QUARTER_COUNTS = {'qies': (39, 30), 'iqies': (12, 9), 'clia': (39, 30)}
EXPECTED_SAMPLE_FIELDS = {'qies': 473, 'iqies': 130, 'clia': 103}
EXPECTED_SAMPLE_IDS = {'qies': '010001', 'iqies': '687123', 'clia': '01D0026356'}
SAMPLE_COLUMNS = ('PRVDR_NUM', 'ST_ADR', 'CITY_NAME', 'STATE_CD', 'ZIP_CD', 'FIPS_STATE_CD', 'FIPS_CNTY_CD')
EXPECTED_SIZES = {'qies': {'prior-resources': 102389369, 'resources': 51436939, 'latest-resources': 10757357,
                           'q1-resources': 84236809},
                  'iqies': {'first-resources': 13212378, 'resources': 84037163, 'latest-resources': 238101556},
                  'clia': {'prior-resources': 151594704, 'resources': 217293360, 'latest-resources': 221994249}}


def verify_replies():
    """Assert hashes, saved paths, elapsed intervals, screened content and body limits."""
    headers = sorted(EVIDENCE.glob('*.json'))
    assert len(headers) == MAX_REQUESTS
    seen_times = []
    for metadata_path in headers:
        record = json.loads(metadata_path.read_bytes())
        assert record['status'] == 200 and 'error' not in record
        seen_times.append(datetime.fromisoformat(record['retrieved_utc']))
        assert record['url'].startswith('https://data.cms.gov/')
        assert not CREDENTIAL_PATTERN.search(metadata_path.read_bytes())
        if record['method'] == 'HEAD':
            assert record['saved_body'] is None
            body = b''
        else:
            body = (EVIDENCE / record['saved_body']).read_bytes()
            assert not CREDENTIAL_PATTERN.search(body)
        assert sha256(body).hexdigest() == record['sha256']
        assert len(body) == record['bytes'] <= MAX_BYTES
    seen_times.sort()
    for first, second in zip(seen_times, seen_times[1:]):
        assert (second - first).total_seconds() >= 10
    assert len(list(EVIDENCE.glob('*.body'))) == 23
    print('24 responses, 23 saved bodies, valid hashes and sizes, no credential-pattern matches, intervals at least 10 seconds')


def verify_inventory_and_samples():
    """Verify exact license, release counts, facility rows, documentation format, and sizes."""
    inventory = get_inventory(verified_terms())
    assert json.loads((DIRECTORY / 'catalog-inventory.json').read_bytes()) == inventory
    for family, entries in inventory.items():
        releases = entries['releases']
        in_scope = sum('2017-01-01' <= period <= '2025-12-31' for period in releases)
        assert (len(releases), in_scope) == EXPECTED_QUARTER_COUNTS[family]
        assert max(releases) == '2026-07-01'
        for label, expected in EXPECTED_SIZES[family].items():
            resource = json.loads((EVIDENCE / f'{family}-{label}.body').read_bytes())
            assert resource['meta']['success'] is True
            assert resource['data'][0]['fileSize'] == expected
            published_url = resource['data'][0]['downloadURL']
            assert any(published_url == item['CSV']['downloadURL'] for item in releases.values())
        sample = json.loads((EVIDENCE / f'{family}-sample.body').read_bytes())
        assert len(sample) == 1 and len(sample[0]) == EXPECTED_SAMPLE_FIELDS[family]
        facility = {key.upper(): value for key, value in sample[0].items()}
        assert all(isinstance(facility[key], str) and facility[key] for key in SAMPLE_COLUMNS)
        assert facility['PRVDR_NUM'] == EXPECTED_SAMPLE_IDS[family]
        assert len(facility['FIPS_STATE_CD']) == 2 and facility['FIPS_STATE_CD'].isdigit()
        assert len(facility['FIPS_CNTY_CD']) == 3 and facility['FIPS_CNTY_CD'].isdigit()
        assert (EVIDENCE / f'{family}-pdf.body').read_bytes().startswith(b'%PDF-')
        dictionary = EVIDENCE / f'{family}-target-dictionary.body'
        if family == 'iqies':
            with ZipFile(dictionary) as workbook:
                assert workbook.testzip() is None and 'xl/workbook.xml' in workbook.namelist()
        else:
            assert dictionary.read_bytes().startswith(b'%PDF-')
    assert (EVIDENCE / 'qies-q1-check.body').read_bytes() == (EVIDENCE / 'qies-sample.body').read_bytes()
    assert set(inventory) == set(FAMILIES)
    print('7 reused provenance checks; 3 exact title licenses; 3 quarterly inventories, address samples and dictionaries; 10 sizes; QIES Q1 detail')


if __name__ == '__main__':
    verify_replies()
    verify_inventory_and_samples()
