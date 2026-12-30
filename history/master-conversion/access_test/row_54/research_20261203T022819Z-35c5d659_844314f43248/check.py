"""Verify the evidence receipts, inventory, and unmodified 2025 adjacency file."""
from collections import Counter
import csv
import hashlib
import json
import re
import sys

from probe import MAX_BYTES, POLICY_ROOT, ROOT, SECRET

EVIDENCE = ROOT / 'evidence'
POLICIES = ('census-robots.txt', 'files-robots.txt', 'policies.html',
            'open-gov.html', 'open-data.html', 'citation.html')
RELEASES = ('2010', '2023', '2024', '2025', '2026')
EXPECTED_COLUMNS = ['County Name', 'County GEOID', 'Neighbor Name', 'Neighbor GEOID', 'Length']
EXPECTED_FIELDS = ('Row', 'Source', 'Official pages', 'Routes', 'Barrier', 'Terms files',
                   'Terms result', 'Automated access', 'Attribution wording', 'Test fetch',
                   'Native geography', 'Area covered', 'Native time step', 'First and last period',
                   'Collection period held', 'Release schedule', 'Revisions', 'History kept',
                   'Suppression', 'Definition breaks', 'Size', 'Rate limits', 'Needs from Luke', 'Result')
FIPS = re.compile(r'[0-9]{5}')
EXPECTED_PREFIXES = ('01 02 04 05 06 08 09 10 11 12 13 15 16 17 18 19 20 21 22 23 24 25 '
                     '26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 44 45 46 47 48 '
                     '49 50 51 53 54 55 56 60 66 69 72 78').split()


def verify_body(path, receipt):
    """Check exact saved bytes against the receipt and phase size limit."""
    body = path.read_bytes()
    assert 0 < len(body) == receipt['bytes'] <= MAX_BYTES, path
    assert hashlib.sha256(body).hexdigest() == receipt['sha256'], path
    assert receipt['address'].startswith('https://') and receipt['utc'], path


def verify_inventory():
    """Require matching publisher inventory years and one body test for the file route."""
    receipts = {}
    body_count = 0
    for path in sorted(EVIDENCE.glob('*.json')):
        receipt = json.loads(path.read_text())
        receipts[path.stem] = receipt
        assert receipt['status'] == 200 and not receipt.get('error'), path
        assert receipt['utc'] and receipt['address'].startswith('https://'), path
        if receipt['method'] == 'GET':
            verify_body(EVIDENCE / receipt['saved'], receipt)
            body_count += 1
        else:
            assert receipt['method'] == 'HEAD' and 'saved' not in receipt, path
    assert len(receipts) == 11 and body_count == 7
    assert {path.name for path in EVIDENCE.glob('*.response')} == {
        receipt['saved'] for receipt in receipts.values() if 'saved' in receipt}
    print(f'HTTP receipts: {len(receipts)} successful; body hashes and sizes: {body_count} passed.')
    for policy in POLICIES:
        receipt = json.loads((POLICY_ROOT / f'{policy}.json').read_text())
        verify_body(POLICY_ROOT / policy, receipt)
    print(f'Reused policy and robots hashes: {len(POLICIES)} passed.')
    listing = (EVIDENCE / 'file-index.response').read_text(encoding='latin-1')
    main_page = (EVIDENCE / 'page-main.response').read_text(encoding='utf-8')
    assert tuple(re.findall(r'href="county_adjacency([0-9]{4})\.txt"', listing)) == RELEASES
    tabs = re.findall(r'county-adjacency\.([0-9]{4})\.html#list-tab-', main_page)
    assert tuple(sorted(tabs)) == RELEASES
    assert 'There was no release of this product between 2010 and 2023.' in main_page
    sizes = {}
    for year in RELEASES:
        receipt = receipts[f'file-{year}']
        assert receipt['address'].endswith(f'/county_adjacency{year}.txt')
        assert receipt['headers']['Content-Type'] == 'text/plain'
        assert receipt['method'] == ('GET' if year == '2025' else 'HEAD')
        sizes[year] = int(receipt['headers']['Content-Length'])
        assert 0 < sizes[year] <= MAX_BYTES
        page_label = 'page-main' if year == '2026' else f'page-{year}'
        page = (EVIDENCE / receipts[page_label]['saved']).read_text(encoding='utf-8')
        assert f'href="{receipt["address"]}"' in page
        if year in ('2010', '2023', '2024'):
            assert 'Every county has itself listed as a neighboring county.' in page
    print('Publisher series and file inventory match:', ', '.join(RELEASES))
    print('Bytes by edition:', json.dumps(sizes))
    print('2017–2025 bytes:', sum(sizes[year] for year in ('2023', '2024', '2025')))
    print('With preceding vintage:', sum(sizes[year] for year in RELEASES[:-1]))


def verify_pairs():
    """Read only; verify identifier shape, blanks, symmetry and point connections."""
    county_names = {}
    pairs = {}
    isolated = set()
    neighbor_name_checks = []
    with (EVIDENCE / 'file-2025.response').open(encoding='utf-8', newline='') as input_file:
        rows = csv.reader(input_file, delimiter='|', quoting=csv.QUOTE_NONE)
        assert next(rows) == EXPECTED_COLUMNS
        for row in rows:
            assert len(row) == len(EXPECTED_COLUMNS), row
            county_name, county_code, neighbor_name, neighbor_code, length = row
            assert county_name and FIPS.fullmatch(county_code), row
            assert county_names.setdefault(county_code, county_name) == county_name, row
            assert county_code != neighbor_code, row
            if neighbor_code:
                assert FIPS.fullmatch(neighbor_code) and neighbor_name, row
                assert re.fullmatch(r'[0-9]+', length), row
                pair = (county_code, neighbor_code)
                assert pair not in pairs, row
                pairs[pair] = length
                neighbor_name_checks.append((neighbor_code, neighbor_name))
            else:
                assert not (neighbor_name or length or county_code in isolated), row
                isolated.add(county_code)
    for neighbor_code, neighbor_name in neighbor_name_checks:
        assert county_names[neighbor_code] == neighbor_name
    for origin_code, neighbor_code in pairs:
        assert pairs[(origin_code, neighbor_code)] == pairs[(neighbor_code, origin_code)]
        assert origin_code not in isolated and neighbor_code not in isolated
    assert county_names['01001'] == 'Autauga County, AL'
    jurisdiction_counts = Counter(county_code[:2] for county_code in county_names)
    assert sorted(jurisdiction_counts) == EXPECTED_PREFIXES
    assert len(pairs) == 18_958 and len(isolated) == 10 and len(county_names) == 3_235
    assert sum(value == "0" for value in pairs.values()) == 700
    assert len([code for code in county_names if code.startswith("09")]) == 9
    print('Records:', len(pairs) + len(isolated))
    print('County GEOIDs:', len(county_names), 'jurisdictions:', len(jurisdiction_counts))
    print('Territorial counts:', {prefix: jurisdiction_counts[prefix] for prefix in EXPECTED_PREFIXES[-5:]})
    print('Connecticut planning regions:', sorted(code for code in county_names if code.startswith('09')))
    print('Unique directed neighbor rows, all symmetric with matching length:', len(pairs))
    print('Self-pairs: 0; repeated directed pairs: 0; missing reverse rows: 0')
    print('Directed rows with zero boundary length:', sum(value == '0' for value in pairs.values()))
    print('Isolated GEOIDs with all three neighbor fields blank:', len(isolated), sorted(isolated))


def scan_artifacts():
    """Scan files intended for coordinator import without printing potential values."""
    count = 0
    for path in sorted(ROOT.rglob('*')):
        if path.is_file() and '__pycache__' not in path.parts:
            matches = len(SECRET.findall(path.read_bytes()))
            assert matches == 0, f'{path.relative_to(ROOT)}: {matches} credential-pattern matches'
            count += 1
    print(f'Credential-pattern scan: {count} artifacts checked; no matches.')


def verify_record():
    """Check the final record for the exact required field names and local evidence links."""
    record = (ROOT / 'record.md').read_text()
    rows = re.findall(r'^\| ([^|]+?) \| (.+) \|$', record, flags=re.M)
    actual_fields = []
    for name, value in rows:
        if name in EXPECTED_FIELDS:
            assert value.strip(), name
            actual_fields.append(name)
    assert tuple(actual_fields) == EXPECTED_FIELDS, actual_fields
    for destination in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', record):
        if not destination.startswith('https://'):
            assert (ROOT / destination).exists(), destination
    print('Final record: exactly 24 required nonempty fields; all local evidence links resolve.')


if __name__ == '__main__':
    verify_inventory()
    verify_pairs()
    if '--final' in sys.argv:
        verify_record()
    scan_artifacts()
