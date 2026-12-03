"""Recompute row 26 storage evidence offline from the retained first-party metadata."""
import argparse
from datetime import datetime, timedelta
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urljoin, urlsplit

from check_inventory_route import ADDITIONAL_CREDENTIALS, LINKED_DOCUMENTS, PRIOR, ROBOTS, ROOT

REQUESTS = 'requests.jsonl'
ROW_16 = ROOT.parents[1] / 'row_16'
CATALOG = 'legacy-catalog'
FIRST_YEAR = 2017
LAST_YEAR = 2025
GIT_PART_BYTES = 90 * 2**20
ASSET_CAP_BYTES = 2 * 2**30
QUARANTINE = Path.home() / '.substancenet-private-quarantine' / ROOT.name
MAPBOX = re.compile(rb'(?i)\b(?:sk|pk|tk)\.eyJ[A-Za-z0-9_.-]{20,}')
OTHER_CREDENTIALS = re.compile(rb'(?i:\b(?:csrf_token|jfwid|p_sid)=[A-Za-z0-9_-]{8,})|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\bgh[pousr]_[A-Za-z0-9_]{30,}|-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----|' + ADDITIONAL_CREDENTIALS)
HISTORICAL_LEADS = ('bulk-dec2025-v1', 'bulk-dec2025-v2', 'bulk-oct2026-v2')
CURRENT_LENGTHS = {
    'bulk-current-month': 1130479129,
    'bulk-current-week': 9425399,
    'bulk-current-deactivated': 2693475,
}
TOPIC = re.compile(r'NPPES|National Plan and Provider Enumeration System', re.IGNORECASE)
ENUMERATION_STATS = 'npi-enumeration-statistics-by-state.zip'
ENUMERATION_LABEL = 'NPI Enumeration Statistics by State / Entity Type – Updated 6/30/2016 (ZIP)'


class LinkInventory(HTMLParser):
    """Extract link destinations and visible labels without executing page scripts."""

    def __init__(self):
        """Prepare the parsed inventory."""
        super().__init__()
        self.anchors = []
        self.address = None
        self.label = []

    def handle_starttag(self, tag, attrs):
        """Record the link destination."""
        if tag == 'a':
            self.address = dict(attrs).get('href')
            self.label = []

    def handle_data(self, data):
        """Collect the link label."""
        if self.address:
            self.label.append(data)

    def handle_endtag(self, tag):
        """Store a completed link."""
        if tag == 'a' and self.address:
            label = ' '.join(' '.join(self.label).split())
            self.anchors.append((self.address.strip(), label))
            self.address = None


def read_requests(path):
    """Load request receipts and check time and request-address provenance."""
    entries = {}
    for line in path.read_text().splitlines():
        entry = json.loads(line)
        assert entry['label'] not in entries
        entries[entry['label']] = entry
        assert datetime.fromisoformat(entry['utc']).utcoffset() == timedelta(0)
        assert urlsplit(entry['address']).scheme == 'https'
    return entries


def verify_body(path, metadata):
    """Verify size and SHA-256 without changing source bytes."""
    body = path.read_bytes()
    assert len(body) == metadata['bytes'] <= 10_000_000
    assert sha256(body).hexdigest() == metadata['sha256']
    return body


def anchors(body):
    """Return parsed links for inventory inspection."""
    inventory = LinkInventory()
    inventory.feed(body.decode())
    return inventory.anchors


def zip_links(body, address):
    """Resolve only explicit ZIP links listed in documentation."""
    return {
        urljoin(address, href): label
        for href, label in anchors(body)
        if urlsplit(href).path.lower().endswith('.zip')
    }


def check_new_documentation(verify_private):
    """Confirm the documented link chain, sanitized hashes and one aggregate-only ZIP lead."""
    entries = read_requests(ROOT / REQUESTS)
    assert entries.keys() == LINKED_DOCUMENTS.keys()
    evidence = {}
    sensitive_values = []
    for label, entry in entries.items():
        assert entry['address'] == LINKED_DOCUMENTS[label][0]
        assert entry['method'] == 'GET' and entry['kind'] == 'documentation' and entry['status'] == 200
        assert entry['headers']['Content-Type'].startswith('text/html')
        assert entry['redactions'] == {'mapbox-token': 1}
        body = verify_body(ROOT / entry['published']['file'], entry['published'])
        assert entry['original']['bytes'] == entry['published']['bytes'] + 79
        assert entry['original']['sha256'] != entry['published']['sha256']
        assert entry['private_original_verified']
        if verify_private:
            private_file = QUARANTINE / (label + '.body')
            assert QUARANTINE.stat().st_mode & 0o077 == 0
            assert private_file.stat().st_mode & 0o077 == 0
            original = verify_body(private_file, entry['original'])
            sensitive_values.extend(MAPBOX.findall(original))
            assert MAPBOX.subn(b'[REDACTED]', original) == (body, 1)
        evidence[label] = body
    implementation = 'cms-npi-implementation'
    reports = 'cms-enumeration-reports'
    assert not zip_links(evidence[implementation], entries[implementation]['address'])
    assert urlsplit(entries[reports]['address']).path in dict(anchors(evidence[implementation]))
    reports_links = zip_links(evidence[reports], entries[reports]['address'])
    report_address, = reports_links
    assert urlsplit(report_address).path.endswith('/' + ENUMERATION_STATS)
    assert reports_links[report_address] == ENUMERATION_LABEL
    return report_address, sensitive_values


def check_current_metadata():
    """Count observed publisher links and distinguish successful headers from misses."""
    entries = read_requests(PRIOR / REQUESTS)
    assert len(entries) == 23
    for label in ('bulk-index', 'bulk-robots', 'cms-dissemination', 'data-readme', 'hhs-catalog'):
        assert entries[label]['method'] == 'GET'
        metadata = entries[label]['published']
        verify_body(PRIOR / metadata['file'], metadata)
    index = entries['bulk-index']
    listed = zip_links((PRIOR / index['published']['file']).read_bytes(), index['address'])
    assert len(listed) == 6 and sum('_Weekly_' in address for address in listed) == 4
    successful = {}
    for label, length in CURRENT_LENGTHS.items():
        receipt = entries[label]
        assert receipt['method'] == 'HEAD' and receipt['status'] == 200
        assert receipt['headers']['Content-Type'] == 'application/zip'
        assert int(receipt['headers']['Content-Length']) == length
        assert 'published' not in receipt and 'original' not in receipt
        address = receipt['address']
        assert address in listed
        successful[label] = {'address': address, 'label': listed[address], 'advertised_bytes': length}
    assert 'November 09, 2026' in successful['bulk-current-month']['label']
    for label in HISTORICAL_LEADS:
        receipt = entries[label]
        assert receipt['method'] == 'HEAD' and receipt['status'] == 404
        assert receipt['address'] not in listed and 'published' not in receipt
    return listed, successful


def check_catalog_and_robots():
    """Check the retained CMS catalog and robots response without fetching them again."""
    for label in (CATALOG, 'cms-robots'):
        metadata = json.loads((ROW_16 / 'requests' / (label + '.json')).read_text())
        assert metadata['status'] == 200 and metadata['address'].startswith('https://')
        assert datetime.fromisoformat(metadata['utc']).utcoffset() == timedelta(0)
        verify_body(ROW_16 / 'evidence' / (label + '.txt'), metadata)
    assert ROBOTS == ROW_16 / 'evidence' / 'cms-robots.txt'
    catalog = json.loads((ROW_16 / 'evidence' / (CATALOG + '.txt')).read_bytes())
    entries = catalog['dataset']
    topical = [item for item in entries if TOPIC.search(json.dumps(item))]
    only_topic, = topical
    assert only_topic['title'] == 'Public Reporting of Missing Digital Contact Information'
    return {'entries_checked': len(entries), 'topical_title': only_topic['title']}


def calculate_scenarios(monthly_size):
    """Size the current benchmark and two expressly hypothetical release sets."""
    in_period_years = LAST_YEAR - FIRST_YEAR + 1
    month_count = in_period_years * 12
    full_scenario_count = month_count + 1
    annual_example_count = in_period_years + 1
    git_full_parts, git_final_part = divmod(monthly_size, GIT_PART_BYTES)
    assert git_final_part
    assert monthly_size < ASSET_CAP_BYTES
    sized = {
        'monthly_zip_bytes': monthly_size,
        'git_full_90_mib_parts_per_zip': git_full_parts,
        'git_final_part_bytes': git_final_part,
        'git_parts_per_zip': git_full_parts + 1,
        'release_assets_per_zip': 1,
        'role': 'post-period benchmark only',
    }
    return {
        'benchmark': sized,
        'one_per_month_plus_baseline': {
            'zip_count': full_scenario_count,
            'bytes': full_scenario_count * monthly_size,
            'ordinary_git_parts': full_scenario_count * sized['git_parts_per_zip'],
            'release_assets': full_scenario_count,
        },
        'one_per_year_plus_baseline': {
            'zip_count': annual_example_count,
            'bytes': annual_example_count * monthly_size,
            'in_period_monthly_editions_omitted': month_count - in_period_years,
            'scenario_bytes_omitted': (month_count - in_period_years) * monthly_size,
        },
    }


def scan_public_artifacts(sensitive_values):
    """Scan the entire new footprint without writing credential values."""
    for path in ROOT.rglob('*'):
        assert not path.is_symlink()
        if path.is_file():
            body = path.read_bytes()
            assert not MAPBOX.search(body) and not OTHER_CREDENTIALS.search(body), path.name
            assert not any(value in body for value in sensitive_values), path.name


def main():
    """Emit deterministic results from the stored metadata; never use the network."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify-private', action='store_true')
    options = parser.parse_args()
    report_address, sensitive_values = check_new_documentation(options.verify_private)
    listed, successful = check_current_metadata()
    results = {
        'in_period_or_predecessor_snapshot_originals_verified': 0,
        'actual_historical_total_bytes': None,
        'largest_historical_original_bytes': None,
        'current_zip_links': len(listed),
        'current_successful_headers': successful,
        'earlier_failed_header_leads': list(HISTORICAL_LEADS),
        'linked_enumeration_statistics_not_snapshot': report_address,
        'catalog': check_catalog_and_robots(),
        'scenarios': calculate_scenarios(successful['bulk-current-month']['advertised_bytes']),
    }
    scan_public_artifacts(sensitive_values)
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
