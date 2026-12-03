#!/usr/bin/env python3
"""Reproduce row 46 selector and size findings from retained public files only."""

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from zipfile import ZipFile

ROW_DIRECTORY = Path(__file__).resolve().parent.parent
SELECTOR_EVIDENCE = ROW_DIRECTORY / 'research_20261203T022819Z-35c5d659_26c5d9302160'
TEST_EVIDENCE = ROW_DIRECTORY / 'research_20261203T193537Z-9fe6a610_dedc04fa9170'
FIRST_COLLECTION_YEAR = 2017
LAST_COLLECTION_YEAR = 2025
TEST_YEAR = 2024
TEST_JURISDICTION = 'VT'
MASTER_PRODUCT = 'asr'
ALTERNATE_PRODUCT = 'nibrs'
OTHER_LOOKUP_CODES = {'CZ', 'OT'}
TERRITORY_LOOKUP_CODES = {'AS', 'GM', 'MP', 'PR', 'VI'}
WITHHELD = '[WITHHELD SIGNED QUERY]'
BUNDLE_LOOKUP = re.compile(r"\bw=\w+\.t\(JSON\.parse\('\{" + r'"results":\[')
RANGE_HEADER = re.compile(r'bytes 0-0/([1-9][0-9]*)')


def load_receipts(path):
    """Read retained request receipts without emitting their contents."""
    return [json.loads(line) for line in path.read_text().splitlines()]


def verify_file(path, byte_count, digest):
    """Check bytes and SHA-256 before inspecting an input file."""
    payload = path.read_bytes()
    assert len(payload) == byte_count, f'Unexpected size: {path.name}'
    assert hashlib.sha256(payload).hexdigest() == digest, f'Hash mismatch: {path.name}'
    return payload


def collection_years(product):
    """Apply the saved master-file selector's inclusive year range."""
    first = max(FIRST_COLLECTION_YEAR, product['minYear'])
    last = min(LAST_COLLECTION_YEAR, product['maxYear'])
    return list(range(first, last + 1))


def selector_summary():
    """Count master year choices and the candidate incident lookup universe."""
    receipts = load_receipts(SELECTOR_EVIDENCE / 'requests.jsonl')
    receipts_by_label = {receipt['label']: receipt for receipt in receipts}
    master_receipt = receipts_by_label['masters']
    pages_receipt = receipts_by_label['pages-js']
    assert master_receipt['status'] == pages_receipt['status'] == 200
    masters = verify_file(SELECTOR_EVIDENCE / master_receipt['path'],
                          master_receipt['bytes'], master_receipt['sha256'])
    pages = verify_file(SELECTOR_EVIDENCE / pages_receipt['path'],
                         pages_receipt['bytes'], pages_receipt['sha256']).decode('utf-8')
    redactions = json.loads((SELECTOR_EVIDENCE / 'redactions.json').read_bytes())
    main_manifest, = [entry for entry in redactions if entry['label'] == 'webapp-js']
    main_receipt = receipts_by_label['webapp-js']
    assert main_receipt['status'] == 200
    assert main_manifest['original_sha256'] == main_receipt['sha256']
    assert main_manifest['url'] == main_receipt['url']
    main_bundle = verify_file(SELECTOR_EVIDENCE / main_manifest['public_path'],
                              main_manifest['public_bytes'],
                              main_manifest['public_sha256']).decode('utf-8')

    # These fragments tie the extracted data to the actual selector and file path code.
    assert 'a=this.curMasterFile.maxYear;a>=this.curMasterFile.minYear;a--' in pages
    assert 'getBaseDirFile("participation")' in pages
    assert '"united-states"!=i&&0!=e.allLocs[i].nibrs' in pages
    assert 'a["initial-year"]' in pages and 'a["no-data-years"]' in pages
    assert 'a.updateYearRange(a.publicationYear)' in pages
    assert 'i<la.c.minYear?la.c.minYear:i' in pages
    assert 'for(let c=e;c>=l;c--)s?-1==s.indexOf(c)' in pages
    assert 'Vt.y.getState(r.selectedLocation.replace(/\\-/g," "))' in pages
    assert 'getBaseDirFile(T){return this.http.get("assets/JSON/"+T+".json")}' in main_bundle
    assert 'static getState(J){const X=w;for(const W of X.results)' in main_bundle

    products = {entry['id']: entry for entry in json.loads(masters)}
    assert len(products) == len(json.loads(masters))
    product_years = collection_years(products[MASTER_PRODUCT])
    alternate_years = collection_years(products[ALTERNATE_PRODUCT])
    assert TEST_YEAR in product_years

    # Read the lookup used by getState, not the neighboring general display lookup.
    lookup_match, = list(BUNDLE_LOOKUP.finditer(main_bundle))
    lookup_start = main_bundle.index('{', lookup_match.start())
    lookup, _consumed_characters = json.JSONDecoder().raw_decode(main_bundle[lookup_start:])
    lookup_map = {entry['state_abbr']: entry['state_name'] for entry in lookup['results']}
    assert len(lookup_map) == len(lookup['results']) == 58
    states = set(lookup_map) - {'DC'} - TERRITORY_LOOKUP_CODES - OTHER_LOOKUP_CODES
    assert len(states) == 50 and lookup_map[TEST_JURISDICTION] == 'Vermont'
    in_scope_year_count = LAST_COLLECTION_YEAR - FIRST_COLLECTION_YEAR + 1

    return {
        'arrest_catalog_year_bounds': [products[MASTER_PRODUCT]['minYear'],
                                       products[MASTER_PRODUCT]['maxYear']],
        'arrest_in_scope_labels': product_years,
        'national_nibrs_flat_file_catalog_year_bounds': [products[ALTERNATE_PRODUCT]['minYear'],
                                                      products[ALTERNATE_PRODUCT]['maxYear']],
        'national_nibrs_flat_file_in_scope_labels': alternate_years,
        'incident_participation_inventory_url_not_requested':
            'https://cde.ucr.cjis.gov/LATEST/webapp/assets/JSON/participation.json',
        'incident_actual_selectable_jurisdictions': None,
        'incident_actual_selectable_jurisdiction_years': None,
        'incident_lookup_codes': dict(sorted(lookup_map.items())),
        'incident_state_codes_count': len(states),
        'incident_territory_codes': sorted(TERRITORY_LOOKUP_CODES),
        'incident_other_codes': sorted(OTHER_LOOKUP_CODES),
        'incident_states_dc_grid_ceiling': (len(states) + 1) * in_scope_year_count,
        'incident_states_dc_territories_grid_ceiling':
            (len(states) + 1 + len(TERRITORY_LOOKUP_CODES)) * in_scope_year_count,
        'incident_all_lookup_codes_grid_ceiling': len(lookup_map) * in_scope_year_count,
    }


def archive_size(receipts, product, expected_key):
    """Validate a redacted broker response and reconcile it with the archive size receipt."""
    broker = receipts[(product, 'broker')]
    header = receipts[(product, 'range_headers')]
    destination = 'https://' + broker['destination_host'] + '/' + expected_key
    assert broker['status'] == 200
    assert parse_qs(urlsplit(broker['address']).query) == {'key': [expected_key]}
    body = verify_file(TEST_EVIDENCE / broker['saved_file'], broker['saved_bytes'],
                       broker['saved_sha256'])
    assert json.loads(body) == {expected_key: destination + '?' + WITHHELD}
    assert header['address'] == destination and header['query'] == WITHHELD
    assert header['status'] == 206 and header['request_headers'] == {'Range': 'bytes=0-0'}
    assert header['headers']['Content-Length'] == '1'
    assert header['headers']['Content-Type'] == 'application/zip'
    range_match = RANGE_HEADER.fullmatch(header['headers']['Content-Range'])
    assert range_match is not None, 'Unexpected Content-Range'
    return int(range_match[1]), destination


def size_summary(selectors):
    """Check the two tested objects and calculate known versus unsized counts."""
    rows = load_receipts(TEST_EVIDENCE / 'receipts.jsonl')
    receipts = {(receipt['product'], receipt['action']): receipt for receipt in rows}
    assert len(receipts) == len(rows) == 7
    arrest_key = f'master_files/{MASTER_PRODUCT}/{MASTER_PRODUCT}-{TEST_YEAR}.zip'
    incident_key = f'nibrs/incident/{TEST_YEAR}/{TEST_JURISDICTION}-{TEST_YEAR}.zip'
    arrest_bytes, _arrest_destination = archive_size(receipts, 'arrest', arrest_key)
    incident_bytes, incident_destination = archive_size(receipts, 'incident', incident_key)
    assert ('arrest', 'archive') not in receipts
    archive = receipts[('incident', 'archive')]
    assert archive['status'] == 200 and archive['address'] == incident_destination
    assert int(archive['headers']['Content-Length']) == archive['saved_bytes'] == incident_bytes
    archive_path = TEST_EVIDENCE / archive['saved_file']
    verify_file(archive_path, archive['saved_bytes'], archive['saved_sha256'])
    with ZipFile(archive_path) as incident_zip:
        assert incident_zip.testzip() is None
        assert len(incident_zip.namelist()) == 48

    return {
        'tested_arrest_file_year': TEST_YEAR,
        'tested_arrest_range_total_bytes': arrest_bytes,
        'tested_arrest_body_saved': False,
        'arrest_in_scope_year_labels_without_sizes': len(selectors['arrest_in_scope_labels']) - 1,
        'tested_incident_jurisdiction': TEST_JURISDICTION,
        'tested_incident_file_year': TEST_YEAR,
        'tested_incident_range_and_saved_total_bytes': incident_bytes,
        'tested_incident_body_saved': True,
        'tested_incident_sha256': archive['saved_sha256'],
        'tested_incident_archive_members': 48,
        'known_combined_object_bytes': arrest_bytes + incident_bytes,
        'largest_known_object_bytes': max(arrest_bytes, incident_bytes),
        'full_collection_bytes': None,
        'largest_full_collection_object_bytes': None,
    }


def main():
    """Write only offline results to standard output for reproducible comparison."""
    selectors = selector_summary()
    print(json.dumps({'selectors': selectors, 'sizes': size_summary(selectors)}, indent=2))


if __name__ == '__main__':
    main()
