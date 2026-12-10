"""Verify evidence and extract the publisher's announced ETS links, not observations."""
import base64
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import yaml

from probe_ets_docs import TOKEN_PATTERN

WORKSPACE = Path(__file__).resolve().parent
EVIDENCE = WORKSPACE / 'evidence'
PUBLISHER_SITE = 'https://evictionlab.org/eviction-tracking/get-the-data/'
INVENTORY = WORKSPACE / 'ets_download_inventory.csv'
HEADER = ('site', 'site_id_as_listed', 'prepandemic_baseline_years_as_listed',
          'smallest_geography_as_listed', 'weekly_url', 'monthly_url')
ALLOWED_DOCUMENTED_HOSTS = {'evictionlab.org', 'eviction-lab-data-downloads.s3.amazonaws.com'}
REGISTERED_DOWNLOADS_NAME = 'registered-tracking-downloads.body'


def matching_file(path, expected_size, expected_hash):
    """Return exact archived bytes only when provenance and scan checks pass."""
    document = path.read_bytes()
    assert len(document) == expected_size, path
    assert hashlib.sha256(document).hexdigest() == expected_hash, path
    assert not TOKEN_PATTERN.search(document), path
    return document


def verify_evidence():
    """Validate documentation integrity, safe payloads and unsuccessful HEAD."""
    recorded_addresses = set()
    verified_bodies = 0
    verified_decodes = 0
    head_count = 0
    for receipt_line in (EVIDENCE / 'requests.jsonl').read_text().splitlines():
        receipt = json.loads(receipt_line)
        request_key = (receipt.get('method', 'GET'), receipt['url'])
        assert request_key not in recorded_addresses, request_key
        recorded_addresses.add(request_key)
        if request_key[0] == 'HEAD':
            assert receipt['status'] == 403 and 'body' not in receipt, receipt
            head_count += 1
            continue
        body = matching_file(EVIDENCE / receipt['body'], receipt['bytes'], receipt['sha256'])
        verified_bodies += 1
        if 'decoded' in receipt:
            decoded_document = base64.b64decode(json.loads(body)['content'])
            assert (EVIDENCE / receipt['decoded']).read_bytes() == decoded_document, receipt
            assert hashlib.sha256(decoded_document).hexdigest() == receipt['decoded_sha256'], receipt
            assert not TOKEN_PATTERN.search(decoded_document), receipt
            verified_decodes += 1
    for receipt_line in (EVIDENCE / 'registered-requests.jsonl').read_text().splitlines():
        receipt = json.loads(receipt_line)
        matching_file(EVIDENCE / ('registered-' + receipt['path']), receipt['bytes'], receipt['sha256'])
        verified_bodies += 1
    assert (verified_bodies, verified_decodes, head_count) == (12, 4, 1)
    print(f'Evidence: {verified_bodies} matching bodies, {verified_decodes} matching decoded copies, {head_count} denied HEAD without a response body.')


def build_inventory():
    """Keep publisher site labels, baselines, geography, and exact linked routes."""
    document_record = json.loads((EVIDENCE / REGISTERED_DOWNLOADS_NAME).read_bytes())
    document_bytes = base64.b64decode(document_record['content'])
    assert not TOKEN_PATTERN.search(document_bytes)
    document = document_bytes.decode('utf-8')
    assert document.startswith('---\n')
    frontmatter = yaml.load(document.split('\n---\n', maxsplit=1)[0][4:], Loader=yaml.BaseLoader)
    site_entries = frontmatter['data']
    names = [entry['site'] for entry in site_entries]
    assert len(names) == len(set(names))
    host_counts = Counter()
    with INVENTORY.open('w', encoding='utf-8', newline='') as output:
        writer = csv.writer(output)
        writer.writerow(HEADER)
        for entry in site_entries:
            weekly_url = urljoin(PUBLISHER_SITE, entry['file'])
            monthly_url = urljoin(PUBLISHER_SITE, entry['monthfile'])
            for data_url in (weekly_url, monthly_url):
                parts = urlsplit(data_url)
                assert parts.hostname in ALLOWED_DOCUMENTED_HOSTS, data_url
                assert parts.scheme == 'https' and not parts.query and not parts.fragment, data_url
                assert parts.path.endswith('.csv'), data_url
                host_counts[parts.hostname] += 1
            writer.writerow((entry['site'], entry.get('siteid', ''), entry['years'], entry['geo'], weekly_url, monthly_url))
    print(f'Publisher list dated {frontmatter["date"]}: {len(site_entries)} entries, including {sum(name in ("All Cities", "All States") for name in names)} pooled labels. CSV link counts: {dict(host_counts)}.')
    print(f'Listed smallest geographies (not observed coverage): {dict(Counter(entry["geo"] for entry in site_entries))}.')


if __name__ == '__main__':
    verify_evidence()
    build_inventory()
