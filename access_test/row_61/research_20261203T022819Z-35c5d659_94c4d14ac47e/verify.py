"""Verify the Row 61 evidence without making any network requests."""

import collections
import hashlib
import json
import pathlib
import re

from probe import CREDENTIAL_PATTERN, DIRECTORY, LIMIT, RECEIPTS


EXTENDED_CREDENTIAL_PATTERN = re.compile(
    rb'(?:github_pat_[A-Za-z0-9_]{45,}|ASIA[A-Z0-9]{16}|'
    rb'ya29\.[A-Za-z0-9_-]{20,}|sk_live_[A-Za-z0-9]{15,}|'
    rb'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----|'
    rb'X-Goog-(?:Signature|Credential)=[^\s"&]{5,}|'
    rb'Bearer [A-Za-z0-9._-]{32,})', re.I
)
COUNTY_ID_PATTERN = re.compile(r'^[A-Z]{2}-\d{3}$')
CROSSWALK_ROW_PATTERN = re.compile(r'^(\d{5})\s+(\d{5})\s+(\d{4})$')
BULK_HEADERS = ['head-pcpncy', 'head-tmpccy', 'head-tmaxcy', 'head-tmincy']
EXPECTED_FILE_SIZE = 40_923_036
EXPECTED_SAMPLES = {
    'sample-tavg': ('Autauga County, Alabama December Average Temperature', 'Degrees Fahrenheit', 48.7),
    'sample-pcp': ('Autauga County, Alabama December Precipitation', 'Inches', 2.53),
}


def check_receipts():
    """Match every captured HTTP body to its exact receipt and check its size."""
    receipts = json.loads(RECEIPTS.read_text())
    assert len(receipts) == 24
    by_label = {}
    for receipt in receipts:
        label = receipt['label']
        assert label not in by_label
        by_label[label] = receipt
        assert receipt['url'].startswith('https://') and receipt['retrieval_utc']
        assert 'status' in receipt and 'error' not in receipt
        if receipt['method'] == 'HEAD':
            assert label in BULK_HEADERS
            assert receipt['status'] == 200
            assert int(receipt['headers']['Content-Length']) == EXPECTED_FILE_SIZE
            assert 'file' not in receipt
        else:
            body = (DIRECTORY / receipt['file']).read_bytes()
            assert len(body) == receipt['bytes'] <= LIMIT
            assert hashlib.sha256(body).hexdigest() == receipt['sha256']
    print(f'{len(receipts)} receipts: 20 bodies match hashes and size cap; four large-file headers only.')
    return by_label


def check_samples(receipts):
    """Assert one county-month, one value and the source units in each JSON export."""
    for label, expected in EXPECTED_SAMPLES.items():
        receipt = receipts[label]
        assert receipt['status'] == 200 and receipt['headers']['Content-Type'] == 'application/json'
        sample = json.loads((DIRECTORY / receipt['file']).read_bytes())
        title, units, value = expected
        assert sample == {'description': {'title': title, 'units': units}, 'data': {'202512': {'value': value}}}
    print('Two JSON exports pass checks for county, period, measure, unit, and published value.')


def check_geography(receipts):
    """Check distinct IDs in the online selector and the separate NOAA crosswalk."""
    form = (DIRECTORY / receipts['cag-time-series']['file']).read_text()
    settings = json.loads(form.split('window.cag = ', 1)[1].split(';\n</script>', 1)[0])
    constants = settings['constants']
    locations = constants['locations']
    assert len(locations) == 3142 and locations.keys() == constants['usCounties'].keys()
    assert all(COUNTY_ID_PATTERN.fullmatch(key) for key in locations)
    assert collections.Counter(entry['minYear'] for entry in locations.values()) == {1895: 3107, 1925: 30, 1991: 5}
    assert all(entry['maxYear'] == 2026 for entry in locations.values())
    assert constants['maxDate'] == 202610
    assert settings['variables']['month'] == 10
    assert locations['MD-511']['name'] == 'Washington'
    assert sum(key.startswith('CT-') for key in locations) == 8
    crosswalk = (DIRECTORY / receipts['county-crosswalk']['file']).read_text()
    data = crosswalk.split('POSTAL_FIPS_ID NCDC_FIPS_ID CLIMDIV_ID\n', 1)[1]
    rows = []
    for line in data.splitlines():
        if not line.strip():
            continue
        row = CROSSWALK_ROW_PATTERN.fullmatch(line.strip())
        assert row is not None
        rows.append(row.groups())
    assert len(rows) == len({row[0] for row in rows}) == len({row[1] for row in rows}) == 3107
    assert ('04001', '02001', '0202') in rows and ('11001', '18511', '1804') in rows
    assert sum(row[0] != row[1] for row in rows) == 3040
    print('County selector: 3,142 IDs, eight Connecticut county IDs, and separate Alaska and Hawaii start years.')
    print('Crosswalk: 3,107 distinct Postal and NCDC IDs each, 3,040 differing strings; Arizona and DC examples pass.')


def scan_artifacts():
    """Report only path names and counts if credential patterns match."""
    matches = {}
    file_count = 0
    for path in sorted(DIRECTORY.rglob('*')):
        if not path.is_file() or '__pycache__' in path.parts or path.name == 'validation.txt':
            continue
        payload = path.read_bytes()
        file_count += 1
        count = len(CREDENTIAL_PATTERN.findall(payload)) + len(EXTENDED_CREDENTIAL_PATTERN.findall(payload))
        if count:
            matches[str(path.relative_to(DIRECTORY))] = count
    assert not matches, matches
    print(f'Credential-pattern scan: {file_count} files, zero matches.')


if __name__ == '__main__':
    current_receipts = check_receipts()
    check_samples(current_receipts)
    check_geography(current_receipts)
    scan_artifacts()
