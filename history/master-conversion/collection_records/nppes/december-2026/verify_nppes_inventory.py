"""Verify retained request evidence and summarize NPPES historic route results offline."""
import argparse
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from xml.etree import ElementTree

from probe_nppes_inventory import ADDITIONAL_CREDENTIALS, PRIOR, REQUESTS, WORKSPACE

EXPECTED_HTTP = {'cms-sitemap': 200, 'cms-website-archive': 200, 'bulk-directory': 404}
ARCHIVE_HOSTS = {'us.pagefreezer.com', 'public4.pagefreezer.com', 'wayback.archive-it.org'}
DATA_HOSTS = ('download.cms.gov', 'nppes.cms.hhs.gov', 'npiregistry.cms.hhs.gov')
MAPBOX = re.compile(rb'(?i)\b(?:sk|pk|tk)\.eyJ[A-Za-z0-9_.-]{20,}')
OTHER_CREDENTIALS = re.compile(rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\bgh[pousr]_[A-Za-z0-9_]{30,}|-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----|' + ADDITIONAL_CREDENTIALS)
CURRENT_MONTHLY = 'NPPES_Data_Dissemination_November_2026_V2.zip'


class MainLinks(HTMLParser):
    """Capture links in the CMS archive page’s substantive content, not the global menu."""

    def __init__(self):
        super().__init__()
        self.in_main = False
        self.links = []

    def handle_starttag(self, tag, attributes):
        """Retain hrefs only for links inside the main landmark."""
        if tag == 'main':
            self.in_main = True
        if self.in_main and tag == 'a':
            self.links.append(dict(attributes).get('href', ''))

    def handle_endtag(self, tag):
        """Stop collecting after the main landmark."""
        if tag == 'main':
            self.in_main = False


def verify_receipts(verify_private):
    """Check exact receipt-to-file integrity and optional original-to-redaction fidelity."""
    lines = (WORKSPACE / 'requests.jsonl').read_text().splitlines()
    assert len(lines) == len(EXPECTED_HTTP)
    receipts = {}
    for line in lines:
        receipt = json.loads(line)
        label = receipt['label']
        assert label not in receipts
        assert receipt['address'] == REQUESTS[label]
        assert receipt['status'] == EXPECTED_HTTP[label]
        public = receipt['published']
        payload = (WORKSPACE / public['file']).read_bytes()
        assert len(payload) == public['bytes'] and sha256(payload).hexdigest() == public['sha256']
        if 'redactions' in receipt:
            assert receipt['redactions'] == {'mapbox-token': 1}
            if verify_private:
                original = (WORKSPACE / 'private/quarantine' / (label + '.body')).read_bytes()
                assert sha256(original).hexdigest() == receipt['original']['sha256']
                assert len(original) == receipt['original']['bytes']
                assert MAPBOX.subn(b'[REDACTED]', original) == (payload, 1)
                value = MAPBOX.search(original).group()
                assert all(value not in artifact.read_bytes() for artifact in public_artifacts())
        else:
            assert public['sha256'] == receipt['original']['sha256']
            assert public['bytes'] == receipt['original']['bytes']
        receipts[label] = payload
    return receipts


def public_artifacts():
    """Scan only proposed handoff artifacts; quarantine is excluded from integration."""
    return [*WORKSPACE.glob('*.py'), *WORKSPACE.glob('*.md'), *WORKSPACE.glob('*.json'),
            *WORKSPACE.glob('*.jsonl'), *WORKSPACE.glob('evidence/*')]


def main():
    """Check the archive link scope, prior API lead, and advertised size benchmark."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify-private', action='store_true')
    receipts = verify_receipts(parser.parse_args().verify_private)
    archive = MainLinks()
    archive.feed(receipts['cms-website-archive'].decode())
    vendor_links = [address for address in archive.links if urlsplit(address).hostname in ARCHIVE_HOSTS]
    assert len(vendor_links) == 20
    assert not any(host in address.casefold() for address in archive.links for host in DATA_HOSTS)
    sitemap = ElementTree.fromstring(receipts['cms-sitemap'])
    assert sitemap.tag.endswith('}sitemapindex')
    sitemap_count = len(sitemap.findall('.//{*}loc'))
    assert sitemap_count == 74
    prior_receipts = [json.loads(line) for line in (PRIOR / 'requests.jsonl').read_text().splitlines()]
    monthly, = [receipt for receipt in prior_receipts if receipt['address'].endswith(CURRENT_MONTHLY)]
    assert monthly['method'] == 'HEAD' and monthly['status'] == 200
    current_monthly_bytes = int(monthly['headers']['Content-Length'])
    assert current_monthly_bytes == 1_130_479_129
    registry_docs = (PRIOR / 'evidence/registry-documentation-script.sanitized.body').read_bytes()
    assert b'updated daily' in registry_docs.lower()
    assert b'maximum of 200 results' in registry_docs.lower()
    prior_zip_errors = [receipt for receipt in prior_receipts if receipt['status'] == 404
                        and 'December_2025' in receipt['address']]
    assert len(prior_zip_errors) == 2
    for artifact in public_artifacts():
        payload = artifact.read_bytes()
        assert not MAPBOX.search(payload) and not OTHER_CREDENTIALS.search(payload), artifact.name
    print(json.dumps({
        'row': 26, 'new_documentation_requests': EXPECTED_HTTP, 'cms_sitemap_shard_links': sitemap_count,
        'archive_vendor_links': len(vendor_links), 'archive_main_links_to_nppes_data_hosts': 0,
        'prior_december_2025_404s_not_retried': len(prior_zip_errors),
        'published_snapshot_files': 0, 'newly_staged_snapshot_files': 0,
        'dated_originals_verified': 0, 'historical_archive_bytes': None,
        'november_2026_out_of_period_head_bytes': current_monthly_bytes,
        'hypothetical_109_benchmark_size_archives_bytes': 109 * current_monthly_bytes,
    }, indent=2))


if __name__ == '__main__':
    main()
