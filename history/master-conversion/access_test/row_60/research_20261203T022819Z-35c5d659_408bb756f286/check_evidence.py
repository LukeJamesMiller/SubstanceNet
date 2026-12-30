"""Verify retained row 60 artifacts and generate a safe request ledger and check report."""

import hashlib
import html
import json
import re
import sys
from urllib.parse import unquote_to_bytes, urlsplit

sys.dont_write_bytecode = True
from probe import CAP, EVIDENCE, PATTERNS, QUARANTINE, REQUEST_CAP, REUSED_EVIDENCE

ROOT = EVIDENCE.parent
RECORD_PATH = ROOT / 'record.md'
REPORT_PATH = ROOT / 'checks.json'
REUSED_RECEIPTS = ('hdx-robots', 'hdx-terms-actual', 'hdx-terms', 'ai-meta-robots', 'meta-robots')
EXPECTED_HEAD_STATUSES = {'us-counties-2020-head': 404, 'us-counties-2021-head': 404, 'us-counties-head': 302}
EXPECTED_FIELDS = (
    'Row', 'Source', 'Official pages', 'Routes', 'Barrier', 'Terms files', 'Terms result',
    'Automated access', 'Attribution wording', 'Test fetch', 'Native geography', 'Area covered',
    'Native time step', 'First and last period', 'Collection period held', 'Release schedule',
    'Revisions', 'History kept', 'Suppression', 'Definition breaks', 'Size', 'Rate limits',
    'Needs from Luke', 'Result',
)
REDACTION_LABEL = b'[REDACTED INCIDENTAL CREDENTIAL]'
SIGNED_QUERY_VALUE = re.compile(rb'(?i)(?:AWSAccessKeyId|Signature|X-Amz-Security-Token)=[^&\s<>"\']+')
CREDENTIAL_ASSIGNMENT = re.compile(
    rb'(?i)(?:api[_-]?key|access[_-]?token|client[_-]?secret)\s*[\"\']?\s*[:=]\s*[\"\']([A-Za-z0-9_.%/-]{16,})[\"\']'
)


def read_json(path):
    """Load one saved JSON receipt or response."""
    return json.loads(path.read_text())


def body_hash(content):
    """Return the lowercase SHA-256 of a binary response."""
    return hashlib.sha256(content).hexdigest()


def verify_body(directory, receipt):
    """Check a saved body against its recorded size, cap and hash."""
    assert receipt['address'].startswith('https://') and receipt['retrieved_utc']
    if not receipt['body']:
        return None
    content = (directory / receipt['body']).read_bytes()
    assert len(content) == receipt['bytes'] <= CAP
    assert body_hash(content) == receipt['sha256']
    return content


def exact_private_credentials(contents):
    """Find original matched credential bytes and query encodings without exporting them."""
    exact_values = set()
    for original_content in contents:
        for pattern in PATTERNS:
            exact_values.update(re.findall(pattern, original_content, re.I))
        decoded_html = html.unescape(original_content.decode('utf-8', errors='replace')).encode()
        for match in SIGNED_QUERY_VALUE.findall(decoded_html):
            exact_values.add(match.partition(b'=')[2])
    for value in list(exact_values):
        exact_values.add(unquote_to_bytes(value))
    assert all(len(value) >= 10 for value in exact_values)
    return exact_values


def verify_metadata(receipts):
    """Cross-check the package licence and the three county release names and sizes."""
    package = read_json(EVIDENCE / receipts['hdx-package']['body'])['result']
    license_entries = read_json(EVIDENCE / receipts['hdx-license-catalog']['body'])['result']
    license_entry = next(entry for entry in license_entries if entry['id'] == package['license_id'])
    assert license_entry['title'] == package['license_title'] == 'Public Domain / No restrictions (CC0)'
    assert package['dataset_date'] == '[2025-12-26T00:00:00 TO 2026-01-25T23:59:59]'
    for receipt_key, expected_name, expected_size, head_key in (
        ('hdx-history-775', 'county_county_Aug2020.tsv', 175639499, 'us-counties-2020-head'),
        ('hdx-history-725', 'US counties-US counties - FB Social Connectedness Index - October 2021.zip',
         49354272, 'us-counties-2021-head'),
        ('hdx-package', 'us_counties.csv', 245352210, 'us-counties-head'),
    ):
        payload = read_json(EVIDENCE / receipts[receipt_key]['body'])['result']
        if receipt_key != 'hdx-package':
            payload = payload[0]['data']['package']
        assert payload['license_id'] == license_entry['id']
        matches = [resource for resource in payload['resources'] if resource['name'] == expected_name]
        assert len(matches) == 1 and matches[0]['size'] == expected_size > CAP
        assert matches[0]['url'] == receipts[head_key]['address']
        assert '5-digit FIPS code' in matches[0]['description']
        assert receipts[receipt_key]['retrieved_utc'] < receipts[head_key]['retrieved_utc']
        if receipt_key == 'hdx-package':
            assert not matches[0]['datastore_active']


def generate_ledger(receipts):
    """Generate linkable public provenance from checked receipts without any signed URLs."""
    lines = [
        '# Meta Social Connectedness Index request ledger', '',
        'The receipts contain exact unsigned request addresses and response provenance.',
        'No signed storage destination was contacted.', '',
        '| Receipt | Method | Address | UTC | Status | Retained bytes | SHA-256 |',
        '|---|---|---|---|---|---|---|',
    ]
    for name, receipt in sorted(receipts.items(), key=lambda entry: entry[1]['retrieved_utc']):
        saved = str(receipt['bytes']) if receipt['body'] else 'None (HEAD)'
        fingerprint = receipt['sha256'] or 'Not applicable'
        lines.append(f"| [{name}](evidence/{name}.json) | {receipt['method']} | <{receipt['address']}> | "
                     f"{receipt['retrieved_utc']} | {receipt['status']} | {saved} | `{fingerprint}` |")
    (ROOT / 'requests.md').write_text('\n'.join(lines) + '\n')


def main():
    """Validate local evidence, check external references and scan all public artifact bytes."""
    receipts = {path.stem: read_json(path) for path in EVIDENCE.glob('*.json')}
    assert len(receipts) == REQUEST_CAP
    assert len({(entry['address'], entry['method']) for entry in receipts.values()}) == len(receipts)
    assert {name: receipt['status'] for name, receipt in receipts.items() if receipt['method'] == 'HEAD'} == EXPECTED_HEAD_STATUSES
    assert all(urlsplit(receipt['address']).hostname != 's3.us-east-1.amazonaws.com' for receipt in receipts.values())
    assert all(not receipt.get('error') for receipt in receipts.values())
    assert all(receipt['status'] in {200, 202, 302, 404} for receipt in receipts.values())
    original_contents = []
    saved_count = 0
    sanitized_locations = []
    for name, receipt in receipts.items():
        content = verify_body(EVIDENCE, receipt)
        if content is None:
            assert receipt['method'] == 'HEAD'
            continue
        assert receipt['method'] == 'GET'
        saved_count += 1
        if 'redaction_count' in receipt:
            original_path = QUARANTINE / f'{name}.body'
            assert original_path.is_file() and original_path.stat().st_mode & 0o077 == 0
            assert QUARANTINE.stat().st_mode & 0o077 == 0
            original = original_path.read_bytes()
            assert len(original) == receipt['original_bytes'] and body_hash(original) == receipt['original_sha256']
            reconstructed = original
            replacement_count = 0
            for pattern in PATTERNS:
                reconstructed, count = re.subn(pattern, REDACTION_LABEL, reconstructed, flags=re.I)
                replacement_count += count
            assert reconstructed == content
            assert replacement_count == receipt['redaction_count']
            original_contents.append(original)
            sanitized_locations.append(f"evidence/{receipt['body']}")
    for name in REUSED_RECEIPTS:
        verify_body(REUSED_EVIDENCE, read_json(REUSED_EVIDENCE / f'{name}.json'))
    verify_metadata(receipts)
    generate_ledger(receipts)
    record = RECORD_PATH.read_text()
    for field in EXPECTED_FIELDS:
        matches = re.findall(rf'^\| {re.escape(field)} \|\s*(.+?)\s*\|$', record, re.M)
        assert len(matches) == 1 and matches[0].strip(), field
    relative_link_count = 0
    for document in (RECORD_PATH, ROOT / 'citations.md', ROOT / 'requests.md'):
        for link in re.findall(r'\]\(([^\s]+)\)', document.read_text()):
            if '://' not in link and not link.startswith('#'):
                target_path = document.parent / link.partition('#')[0]
                assert target_path.exists() or target_path == REPORT_PATH, link
                relative_link_count += 1
    exact_values = exact_private_credentials(original_contents)
    artifact_paths = sorted(path for path in ROOT.rglob('*') if path.is_file() and path != REPORT_PATH)
    report = {
        'record_fields_present_and_nonempty': len(EXPECTED_FIELDS),
        'relative_links_resolved': relative_link_count,
        'request_receipts_checked': len(receipts),
        'unique_request_pairs': len(receipts),
        'saved_response_hash_and_size_checks_passed': saved_count,
        'reused_policy_receipts_and_body_hashes_checked': len(REUSED_RECEIPTS),
        'quarantined_original_hash_and_redaction_checks_passed': len(original_contents),
        'sanitized_public_paths': sorted(sanitized_locations),
        'public_artifact_files_scanned': len(artifact_paths) + 1,
        'credential_pattern_matches_in_public_paths': 0,
        'exact_quarantined_value_matches_in_public_paths': 0,
        'data_header_statuses': EXPECTED_HEAD_STATUSES,
        'data_responses_saved': 0,
        'signed_destination_requests': 0,
        'numeric_data_checks': 'Not run; no numerical file was retrieved.',
        'project_wide_inventory_and_question_checks': 'Not run by worker; coordinator owns integration.',
    }
    report_bytes = (json.dumps(report, indent=2) + '\n').encode()
    for public_path in artifact_paths + [REPORT_PATH]:
        content = report_bytes if public_path == REPORT_PATH else public_path.read_bytes()
        assert not any(re.search(pattern, content, re.I) for pattern in PATTERNS), public_path.name
        assert not CREDENTIAL_ASSIGNMENT.search(content), public_path.name
        assert not any(value in content for value in exact_values), public_path.name
    REPORT_PATH.write_bytes(report_bytes)
    print(report_bytes.decode(), end='')


if __name__ == '__main__':
    main()
