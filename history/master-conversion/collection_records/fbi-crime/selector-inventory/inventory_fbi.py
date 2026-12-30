#!/usr/bin/env python3
"""Emit row 46's exact dated selector inventory from retained FBI evidence only."""
import argparse
import hashlib
import importlib.util
import json
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

ROW = Path('access_test/row_46')
CATALOG = 'research_20261203T022819Z-35c5d659_26c5d9302160'
PARTICIPATION = 'research_20261203T193537Z-9fe6a610_616231054810'
STORAGE = 'research_20261203T193537Z-9fe6a610_b68a704a5bb7'
TESTS = 'research_20261203T193537Z-9fe6a610_dedc04fa9170'
FIRST_YEAR = 2017
LAST_YEAR = 2025
BASELINE_LEAD = 2015
APPLICATION_MINIMUM = 1985
TEST_YEAR = 2024
TEST_JURISDICTION = 'VT'
BROKER = 'https://cde.ucr.cjis.gov/LATEST/s3/signedurl'
ARREST_TEMPLATE = 'master_files/asr/asr-{year}.zip'
INCIDENT_TEMPLATE = 'nibrs/incident/{year}/{code}-{year}.zip'
KNOWN_COUNTS = [37, 43, 46, 47, 51, 51, 51, 51, 51]
EXPECTED_DOCS = {
    'fbi-2015-press-release.html': '2016-09-26',
    'fbi-2016-announcement.html': '2017-09-25',
    'fbi-2024.body': '2025-08-05',
    'fbi-2025-press-release.html': '2026-08-14',
    'ucr-2015.html': '2016/05/03',
    'ucr-2016.html': '2017/05/08',
    'ucr-nibrs-2015.html': '2016/11/15',
    'ucr-nibrs-2016.html': '2017/11/20',
}


def load_storage_module(root):
    """Reuse the retained verifier; disable cache writes even without python -B."""
    sys.dont_write_bytecode = True
    module_path = root / STORAGE / 'assess_storage.py'
    module_spec = importlib.util.spec_from_file_location('prior_fbi_storage', module_path)
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    return module


def checked_bytes(path, length, digest):
    """Assert saved length and SHA-256 before parsing."""
    payload = path.read_bytes()
    assert len(payload) == length, path.name
    assert hashlib.sha256(payload).hexdigest() == digest, path.name
    return payload


def make_choice(product, year, object_key, jurisdiction=None):
    """Construct an unsigned broker request, not a download or an object existence assertion."""
    unsigned_url = BROKER + '?' + urlencode({'key': object_key})
    assert parse_qs(urlsplit(unsigned_url).query) == {'key': [object_key]}
    return {'product': product, 'reporting_year_selector_label': year,
            'jurisdiction': jurisdiction, 'original_filename': object_key.rsplit('/', 1)[-1],
            'unsigned_broker_request': unsigned_url, 'object_key': object_key,
            'exact_original_publication_date': None, 'size_bytes': None,
            'object_evidence': 'selector_only', 'size_provenance': None}


def list_incident_choices(participation, lookup, first_year, last_year):
    """Apply the app filters and lookup; never make a request."""
    jurisdictions = {label.lower(): code for code, label in lookup.items()}
    assert len(jurisdictions) == len(lookup)
    choices = []
    upper = min(last_year, participation['publication-year'])
    for slug, location in sorted(participation['locations'].items()):
        details = location['nibrs']
        if slug == 'united-states' or details == 0:
            continue
        code = jurisdictions[slug.replace('-', ' ')]
        lower = max(APPLICATION_MINIMUM, first_year, details['initial-year'])
        for year in range(lower, upper + 1):
            if year not in details.get('no-data-years', []):
                choices.append(make_choice('jurisdiction_nibrs_incident_archive', year,
                                           INCIDENT_TEMPLATE.format(year=year, code=code), code))
    return sorted(choices, key=lambda choice: (choice['reporting_year_selector_label'], choice['jurisdiction']))


def apply_size_receipts(root, choices, sizes):
    """Match the two retained header and archive results to their exact inventory objects."""
    receipts = [json.loads(line) for line in (root / TESTS / 'receipts.jsonl').read_text().splitlines()]
    for product, size_field, evidence, code in (
        ('arrest', 'tested_arrest_range_total_bytes', 'range_headers_only', None),
        ('incident', 'tested_incident_range_and_saved_total_bytes', 'complete_access_test_zip_not_snapshot', TEST_JURISDICTION),
    ):
        target, = [choice for choice in choices if choice['jurisdiction'] == code
                   and choice['reporting_year_selector_label'] == TEST_YEAR]
        broker, = [receipt for receipt in receipts if receipt['product'] == product and receipt['action'] == 'broker']
        header, = [receipt for receipt in receipts if receipt['product'] == product and receipt['action'] == 'range_headers']
        assert target['unsigned_broker_request'] == broker['address']
        size = sizes[size_field]
        assert header['headers']['Content-Range'] == f'bytes 0-0/{size}'
        target.update(size_bytes=size, object_evidence=evidence,
                      size_provenance={'time_utc': header['time_utc'], 'method': header['method'],
                                       'status': header['status'], 'content_range': header['headers']['Content-Range'],
                                       'destination_host': header['destination_host'],
                                       'destination_path': header['destination_path'],
                                       'storage_last_modified_not_release': header['headers']['Last-Modified']})
        if code == TEST_JURISDICTION:
            target['access_test_archive_sha256'] = sizes['tested_incident_sha256']


def document_dates(root, workspace):
    """Verify new receipt/body pairs and separate news publication from legacy page metadata."""
    output = {}
    for folder in ('release-evidence', 'release-announcements'):
        evidence = workspace / folder
        for line in (evidence / 'receipts.jsonl').read_text().splitlines():
            receipt = json.loads(line)
            if 'saved_file' not in receipt:
                assert receipt['status'] in (404, 503)
                continue
            filename = receipt['saved_file']
            content = checked_bytes(evidence / filename, receipt['bytes'], receipt['sha256'])
            output[filename] = extract_date(filename, receipt['url'], content)
    previous = [json.loads(line) for line in (root / CATALOG / 'requests.jsonl').read_text().splitlines()]
    previous_announcement, = [receipt for receipt in previous if receipt['label'] == 'fbi-2024']
    filename = previous_announcement['path']
    content = checked_bytes(root / CATALOG / filename, previous_announcement['bytes'], previous_announcement['sha256'])
    output[filename] = extract_date(filename, previous_announcement['url'], content)
    assert set(output) == set(EXPECTED_DOCS)
    return output


def extract_date(filename, url, payload):
    """Check publisher date text without interpreting it as a ZIP creation date."""
    is_legacy_page = filename.startswith('ucr-')
    pattern = r'<meta name="publicationDate" content="([^"]+)"' if is_legacy_page else r'"datePublished"\s*:\s*"([^"]+)"'
    publication_date, = re.findall(pattern, payload.decode('utf-8'))
    assert publication_date.startswith(EXPECTED_DOCS[filename]), filename
    return {'url': url, 'date_as_published': publication_date,
            'date_kind': 'legacy_report_page_metadata' if is_legacy_page else 'annual_report_announcement_not_zip_release'}


def inventory(repository, workspace):
    """Build dated and predecessor-lead manifests while retaining unknowns as null."""
    root = repository / ROW
    storage = load_storage_module(root)
    selectors = storage.selector_summary()
    sizes = storage.size_summary(selectors)
    participation_directory = root / PARTICIPATION
    participation_receipt = json.loads((participation_directory / 'receipt.json').read_bytes())
    participation = json.loads(checked_bytes(participation_directory / participation_receipt['saved_file'],
                                            participation_receipt['saved_bytes'], participation_receipt['saved_sha256']))
    pages = (root / CATALOG / 'pages-js.body').read_text(encoding='utf-8')
    assert 's="nibrs/incident/"+r.selectedYear+"/"+i.state_abbr+"-"+e+".zip"' in pages
    assert 'this.downloadLink="master_files/"+this.curMasterFile.id+"/"+this.curMasterFile.id+"-"+e+".zip"' in pages
    arrest = [make_choice('national_arrest_master_file', year, ARREST_TEMPLATE.format(year=year))
              for year in selectors['arrest_in_scope_labels']]
    assert len(arrest) == 9
    lookup = selectors['incident_lookup_codes']
    incidents = list_incident_choices(participation, lookup, FIRST_YEAR, LAST_YEAR)
    counts = Counter(choice['reporting_year_selector_label'] for choice in incidents)
    assert list(counts.values()) == KNOWN_COUNTS
    assert len({choice['jurisdiction'] for choice in incidents}) == 51
    dated = arrest + incidents
    apply_size_receipts(root, dated, sizes)
    assert len({choice['object_key'] for choice in dated}) == len(dated) == 437
    predecessor_leads = list_incident_choices(participation, lookup, BASELINE_LEAD, BASELINE_LEAD)
    predecessor_leads.insert(0, make_choice('national_arrest_master_file', BASELINE_LEAD,
                                           ARREST_TEMPLATE.format(year=BASELINE_LEAD)))
    return {'scope': {'reporting_years': [FIRST_YEAR, LAST_YEAR],
                      'selector_upper_bound_not_publication_date': participation['publication-year'],
                      'incident_choices_by_year': dict(counts), 'in_period_choices': len(dated),
                      'in_period_size_verified': 2, 'in_period_size_unknown': len(dated) - 2,
                      'known_object_bytes_only': sizes['known_combined_object_bytes'],
                      'collection_total_bytes': None, 'collection_largest_object_bytes': None,
                      'national_nibrs_flat_file_separate_not_enqueued': selectors['national_nibrs_flat_file_in_scope_labels']},
            'release_date_documentation': document_dates(root, workspace),
            'in_period_choices': dated, 'unverified_predecessor_selector_leads_only': predecessor_leads}


def main():
    """Write the inventory to standard output and nothing to the checkout."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repository', type=Path)
    arguments = parser.parse_args()
    findings = inventory(arguments.repository, Path(__file__).resolve().parent)
    print(json.dumps(findings, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
