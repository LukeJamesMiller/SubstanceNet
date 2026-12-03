#!/usr/bin/env python3
"""Verify the saved unsigned metadata and reproduce the displayed selector choices."""

import json
import re
from collections import Counter
from datetime import datetime

from fetch_participation import (
    ADDRESSES,
    MAX_BYTES,
    PRIOR,
    RECEIPTS,
    ROOT,
    USER_AGENT,
    credential_matches,
    hash_bytes,
    verify_prior_rules,
)

FIRST_YEAR = 2017
LAST_YEAR = 2025
APPLICATION_MIN_PATTERN = re.compile(r'\bminYear:(\d{4}),apiKey:')
EXPECTED_COUNTS = (37, 43, 46, 47, 51, 51, 51, 51, 51)
SIZE_TERMS = re.compile(r'bytes?|size|length', re.IGNORECASE)
SIZE_KEY = 'file_size'
NATIONAL = 'united-states'
DISTRICT = 'district-of-columbia'
TERRITORIES = {'american-samoa', 'guam', 'mariana-islands', 'puerto-rico', 'us-virgin-islands'}
FRAGMENTS = (
    'getBaseDirFile("participation")',
    'e.allLocs=a.locations,e.publicationYear=a["publication-year"]',
    '"united-states"!=i&&0!=e.allLocs[i].nibrs&&e.nibrsLocs.push(i);e.nibrsLocs.sort()',
    'a=r.nibrs,i=parseInt(a["initial-year"]),s=a["no-data-years"],l=i<la.c.minYear?la.c.minYear:i',
    'for(let c=e;c>=l;c--)s?-1==s.indexOf(c)&&this.locationYears.push(c):this.locationYears.push(c)',
    'a.updateYearRange(a.publicationYear)',
    'this.localDataService.getDownloadsInfo(this.template)',
    'datasets={};template="downloads"',
)


def verify_new_metadata(label):
    """Check the unsigned request provenance and the unchanged saved bytes."""
    receipt = json.loads((ROOT / RECEIPTS[label]).read_bytes())
    assert receipt['url'] == ADDRESSES[label] and receipt['method'] == 'GET'
    assert receipt['user_agent'] == USER_AGENT and receipt['redirects_followed'] is False
    assert datetime.fromisoformat(receipt['time_utc']).utcoffset().total_seconds() == 0
    assert receipt['status'] == 200 and receipt['headers']['Content-Type'] == 'application/json'
    assert receipt['redactions'] == 0 and receipt['saved_file'] == f'{label}.body'
    body = (ROOT / receipt['saved_file']).read_bytes()
    assert 0 < len(body) <= MAX_BYTES
    assert len(body) == receipt['saved_bytes'] == receipt['original_bytes']
    assert len(body) == int(receipt['headers']['Content-Length'])
    assert hash_bytes(body) == receipt['saved_sha256'] == receipt['original_sha256']
    return json.loads(body)


def verify_selector_sources():
    """Tie the implementation to the hashed retained application and catalog."""
    verify_prior_rules()
    prior_rows = [json.loads(line) for line in (PRIOR / 'requests.jsonl').read_text().splitlines()]
    evidence = {row['label']: row for row in prior_rows}
    bodies = {}
    for label in ('pages-js', 'masters', 'download-resources', 'arrest-resources'):
        entry = evidence[label]
        body = (PRIOR / entry['path']).read_bytes()
        assert entry['status'] == 200 and len(body) == entry['bytes']
        assert hash_bytes(body) == entry['sha256']
        bodies[label] = body
    page_bundle = bodies.pop('pages-js').decode()
    for fragment in FRAGMENTS:
        assert fragment in page_bundle
    manifest = json.loads((PRIOR / 'redactions.json').read_bytes())
    main_row, = [entry for entry in manifest if entry['label'] == 'webapp-js']
    main_bundle = (PRIOR / main_row['public_path']).read_bytes()
    assert main_row['original_sha256'] == evidence['webapp-js']['sha256']
    assert main_row['url'] == evidence['webapp-js']['url']
    assert len(main_bundle) == main_row['public_bytes']
    assert hash_bytes(main_bundle) == main_row['public_sha256']
    main_text = main_bundle.decode()
    assert 'getBaseDirFile(T){return this.http.get("assets/JSON/"+T+".json")}' in main_text
    assert 'getDownloadsInfo(T){return this.http.get("assets/JSON/downloads/"+T+".json")}' in main_text
    minimum, = APPLICATION_MIN_PATTERN.findall(main_text)
    assert int(minimum) == 1985
    return int(minimum), {label: json.loads(body) for label, body in bodies.items()}


def size_keys(document):
    """Find archive-size-like field names without mistaking year or body sizes for ZIP sizes."""
    keys = set()
    if isinstance(document, dict):
        for field, value in document.items():
            if SIZE_TERMS.search(field):
                keys.add(field)
            keys.update(size_keys(value))
    elif isinstance(document, list):
        for value in document:
            keys.update(size_keys(value))
    return sorted(keys)


def incident_choices(document, minimum):
    """Apply the app's limits and explicit exclusions to the source location slugs."""
    assert set(document) == {'publication-year', 'locations'}
    publication_year = document['publication-year']
    assert publication_year == LAST_YEAR
    locations = document['locations']
    assert len(locations) == 52 and locations[NATIONAL]['nibrs'] is True
    years_by_location = {}
    gaps_from_source = {}
    totals = Counter()
    for location, fields in sorted(locations.items()):
        participation = fields['nibrs']
        if location == NATIONAL or participation == 0:
            continue
        assert isinstance(participation, dict) and 'initial-year' in participation
        assert set(participation) <= {'initial-year', 'no-data-years'}
        first = participation['initial-year']
        assert type(first) is int and first <= publication_year
        gaps = participation.get('no-data-years', [])
        assert all(type(gap) is int for gap in gaps) and len(gaps) == len(set(gaps))
        if gaps:
            gaps_from_source[location] = gaps
        lower = max(first, minimum, FIRST_YEAR)
        choices = [year for year in range(publication_year, lower - 1, -1) if year not in gaps]
        assert choices and choices[0] <= LAST_YEAR
        years_by_location[location] = choices
        totals.update(choices)
    assert len(years_by_location) == 51 and DISTRICT in years_by_location
    assert not set(years_by_location).intersection(TERRITORIES)
    assert set(gaps_from_source) == {'alabama', 'colorado', 'illinois'}
    assert all(max(gaps) < FIRST_YEAR for gaps in gaps_from_source.values())
    assert tuple(totals[year] for year in range(FIRST_YEAR, LAST_YEAR + 1)) == EXPECTED_COUNTS
    assert sum(totals.values()) == 428
    assert 2024 in years_by_location['vermont']
    return {
        'display_publication_year_field': publication_year,
        'application_minimum_year': minimum,
        'selector_first_and_last_year_counted': [FIRST_YEAR, LAST_YEAR],
        'jurisdiction_count': len(years_by_location),
        'displayed_jurisdictions_by_year_count': dict(sorted(totals.items())),
        'total_displayed_jurisdiction_year_choices': sum(totals.values()),
        'years_by_jurisdiction_source_slug': years_by_location,
        'explicit_no_data_years': gaps_from_source,
    }


def size_findings(participation, additional, prior_catalogs):
    """Separate documented sizes of other products from the requested archives."""
    assert len(additional) == 8
    advertised = {}
    for entry in additional:
        assert entry['title'] not in advertised and entry[SIZE_KEY]
        advertised[entry['title']] = entry[SIZE_KEY]
    assert advertised['Uniform Crime Reporting Program Participation Data'] == '175 KB'
    assert advertised['U.S. Territory Data'] == '11 KB'
    master_entries = {entry['id']: entry for entry in prior_catalogs['masters']}
    for product in ('asr', 'nibrs'):
        assert product in master_entries
        assert not size_keys(master_entries[product])
    catalogs = {'participation': participation, **prior_catalogs}
    findings = {label: size_keys(document) for label, document in catalogs.items()}
    assert not any(findings.values())
    return {
        'size_like_fields_in_other_catalogs': findings,
        'size_fields_in_additional_datasets': size_keys(additional),
        'advertised_sizes_for_separate_additional_products': advertised,
        'new_unsigned_archive_sizes_verified': 0,
        'full_archive_collection_size_bytes': None,
        'largest_archive_in_collection_size_bytes': None,
    }


def scan_artifact_files():
    """Check local publishable artifacts against the configured credential patterns."""
    for path in ROOT.iterdir():
        if path.is_file():
            assert not credential_matches(path.read_bytes()), f'Credential pattern in {path.name}'


def main():
    """Print an offline summary without fetching files or disclosing any keys."""
    minimum, prior_catalogs = verify_selector_sources()
    participation = verify_new_metadata('participation')
    additional = verify_new_metadata('additional-datasets')
    result = {
        'incident_selector': incident_choices(participation, minimum),
        'archive_sizes': size_findings(participation, additional, prior_catalogs),
    }
    scan_artifact_files()
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
