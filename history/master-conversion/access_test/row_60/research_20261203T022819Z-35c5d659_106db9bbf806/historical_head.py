"""Test the October 13, 2021 county-to-county HDX link once, using HEAD only."""

from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import time
from urllib.parse import urlsplit

ARTIFACTS = Path(__file__).resolve().parent
PRIOR_ARTIFACTS = ARTIFACTS.parent / 'research_20261203T022819Z-35c5d659_408bb756f286'
PRIOR_EVIDENCE = PRIOR_ARTIFACTS / 'evidence'
PRIOR_PROBE = PRIOR_ARTIFACTS / 'probe.py'
CATALOG_RECEIPT = PRIOR_EVIDENCE / 'hdx-history-750.json'
RESOURCE_ID = '253359c5-c99b-40c3-b0a3-ab956b80f60a'
RESOURCE_NAME = 'US counties-US counties - FB Social Connectedness Index - October 2021.zip'
LICENSE_ID = 'other-pd-nr'
LICENSE_TITLE = 'Public Domain / No Restrictions'
HDX_HOST = 'data.humdata.org'
ROBOTS_RECEIPT_NAME = 'hdx-robots.json'
TEST_NAME = 'october-13-2021-counties-head'
METHOD = 'HEAD'
CHECKS_PATH = ARTIFACTS / 'checks.json'


def verified_body(receipt_path):
    """Load a retained body only after checking the recorded status, size and hash."""
    receipt = json.loads(receipt_path.read_text())
    content = (receipt_path.parent / receipt['body']).read_bytes()
    assert 200 <= receipt['status'] < 300
    assert len(content) == receipt['bytes']
    assert hashlib.sha256(content).hexdigest() == receipt['sha256']
    return content


def load_probe():
    """Reuse the prior no-redirect probe, directing new receipts to this task's prefix."""
    module_spec = importlib.util.spec_from_file_location('row60_prior_probe', PRIOR_PROBE)
    probe = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(probe)
    probe.EVIDENCE = ARTIFACTS
    return probe


def main():
    """Validate the archived record and robots evidence before the bounded HEAD."""
    probe = load_probe()
    assert not (ARTIFACTS / f'{TEST_NAME}.json').exists(), 'Historical HEAD already attempted'
    activity = json.loads(verified_body(CATALOG_RECEIPT))['result']
    historical_package = activity[0]['data']['package']
    assert activity[0]['timestamp'].startswith('2021-10-13T')
    assert historical_package['license_id'] == LICENSE_ID
    assert historical_package['license_title'] == LICENSE_TITLE
    resources = [item for item in historical_package['resources'] if item['id'] == RESOURCE_ID]
    assert len(resources) == 1
    resource = resources[0]
    assert resource['name'] == RESOURCE_NAME and resource['size'] > probe.CAP
    address = resource['url']
    parts = urlsplit(address)
    assert parts.scheme == 'https' and parts.netloc == HDX_HOST
    assert not parts.query and not parts.fragment and RESOURCE_ID in parts.path
    robots_body = verified_body(probe.REUSED_EVIDENCE / ROBOTS_RECEIPT_NAME)
    assert robots_body == b''
    prior_receipts = [json.loads(path.read_text()) for path in PRIOR_EVIDENCE.glob('*.json')]
    assert not any(receipt['address'] == address for receipt in prior_receipts)
    # Apply the same minimum spacing to the last HDX request from the first pass.
    delay = probe.host_delay(address, prior_receipts)
    last_request = max(
        datetime.fromisoformat(receipt['retrieved_utc']) for receipt in prior_receipts
        if urlsplit(receipt['address']).hostname == HDX_HOST
    )
    elapsed = (datetime.now(timezone.utc) - last_request).total_seconds()
    time.sleep(max(0, delay - elapsed))
    probe.fetch(TEST_NAME, METHOD, address)

    # Validate the public receipt without reading a response body or saving a signed URL.
    receipt_path = ARTIFACTS / f'{TEST_NAME}.json'
    receipt_bytes = receipt_path.read_bytes()
    receipt = json.loads(receipt_bytes)
    assert receipt['address'] == address and receipt['method'] == METHOD
    assert datetime.fromisoformat(receipt['retrieved_utc']).utcoffset().total_seconds() == 0
    assert receipt['body'] is None and receipt['bytes'] is None and receipt['sha256'] is None
    for key, value in receipt['response_headers'].items():
        if key.startswith('Location'):
            assert not urlsplit(value).query
    assert not probe.count_credentials(receipt_bytes)
    checks = {
        'historical_catalog_hash_and_size': 'pass',
        'resource_matches_archived_county_zip_and_license': 'pass',
        'hdx_robots_hash_size_and_path_access': 'pass',
        'prior_receipts_contain_no_request_to_tested_address': 'pass',
        'head_receipt_matches_url_method_and_utc_time': 'pass',
        'body_retained_bytes': 0,
        'credential_pattern_matches_in_receipt': 0,
        'redirect_following': 'disabled',
        'http_status': receipt['status'],
        'connection_error': receipt.get('error'),
        'receipt_sha256': hashlib.sha256(receipt_bytes).hexdigest(),
    }
    CHECKS_PATH.write_text(json.dumps(checks, indent=2) + '\n')


if __name__ == '__main__':
    main()
