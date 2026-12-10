"""Verify private NPPES archive screen evidence without republishing NBER pages."""
import argparse
from collections import Counter
import gzip
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path

LOG = 'requests.jsonl'
EVIDENCE = 'evidence'
YEARS = range(2017, 2026)
TERMS_SENTENCE = 'The Site and all materials provided therein are provided solely for personal, non-commercial use.'


class DirectoryLinks(HTMLParser):
    """Read only link targets; do not request them."""

    def __init__(self):
        super().__init__()
        self.targets = []

    def handle_starttag(self, tag, attributes):
        """Keep directory entries in the order returned."""
        if tag == 'a':
            self.targets.append(dict(attributes).get('href', ''))


def verify(workspace):
    """Match exact bodies to the request log before inspecting directory and rights evidence."""
    receipts = [json.loads(line) for line in (workspace / LOG).read_text().splitlines()]
    pages = {}
    for receipt in receipts:
        if 'body' not in receipt:
            assert 'error' in receipt
            continue
        body = (workspace / EVIDENCE / receipt['body']).read_bytes()
        assert len(body) == receipt['saved_bytes'] == receipt['original_bytes']
        assert hashlib.sha256(body).hexdigest() == receipt['saved_sha256'] == receipt['original_sha256']
        assert receipt['redactions'] == 0
        # Some archived pages retained the publisher's HTTP gzip encoding.
        pages[receipt['label']] = gzip.decompress(body) if body.startswith(b'\x1f\x8b') else body
    index = DirectoryLinks()
    index.feed(pages['archived-zip-index'].decode())
    assert [href for href in index.targets if href[:1].isdigit()] == [f'{year}/' for year in YEARS]
    assert TERMS_SENTENCE.encode() in pages['archived-nber-terms']
    metadata = json.loads(pages['datacite-doi'])['data']['attributes']
    assert metadata['doi'] == '10.60592/bjwk-8n62' and not metadata['rightsList'] and not metadata['sizes']
    print('Verified bodies:', len(pages), 'Requests:', len(receipts))
    print('HTTP statuses:', Counter(entry.get('status', 'no response') for entry in receipts))
    print('Study-year directory links:', len(YEARS), 'Historical monthly files sized:', 0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workspace', type=Path)
    verify(parser.parse_args().workspace)
