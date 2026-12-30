"""Fetch the four pinned ETS county-labeled blobs via the public publisher Git API."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener, HTTPRedirectHandler

MEDIA_PATH = 'collection_records/eviction-lab/tracking-system'
TREE_PATH = 'access_test/row_45/research_20261203T022819Z-35c5d659_c9ed6c0211b8/website-development-tree.body'
API = 'https://api.github.com/repos/EvictionLab/eviction-lab-website/git/blobs/'
CASE_NAMES = {f'{scope}_{period}_county_2020_2021.csv' for scope in ('all_sites', 'allstates') for period in ('weekly', 'monthly')}
HEADERS = {'User-Agent': 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)',
           'Accept': 'application/vnd.github.raw+json'}
TOKEN = re.compile(rb'\b(?:sk\.[A-Za-z0-9_.-]{24,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[A-Z0-9]{16})\b')
LIMIT = 10_000_000
PAUSE = 2
TIMEOUT = 45


class NoRedirect(HTTPRedirectHandler):
    """Allow no redirects to unreviewed hosts or paths."""

    def redirect_request(self, request, response, code, message, headers, new_url):
        """Decline the redirect."""
        return None


def sha256(payload):
    """Hash original bytes."""
    return hashlib.sha256(payload).hexdigest()


def git_hash(payload):
    """Verify the publisher's Git blob identifier, not just the response size."""
    return hashlib.sha1(f'blob {len(payload)}\0'.encode() + payload).hexdigest()


def indexed_files(repository):
    """Verify prior host/terms evidence and all four entries against the saved tree."""
    media = repository / MEDIA_PATH
    inventory = json.loads((media / 'publisher-media.json').read_bytes())
    tree_raw = (repository / TREE_PATH).read_bytes()
    assert sha256(tree_raw) == inventory['tree_receipt']['sha256']
    tree = json.loads(tree_raw)
    assert tree['truncated'] is False
    tree_entries = {item['path']: item for item in tree['tree']}
    evidence = media / 'evidence'
    requests = {item['label']: item for item in map(json.loads, (evidence / 'registered-requests.jsonl').read_text().splitlines())}
    for label, code in [('github-api-robots', 404), ('tracking-downloads', 200)]:
        receipt = requests[label]
        assert receipt['status'] == code
        assert sha256((evidence / ('registered-' + receipt['path'])).read_bytes()) == receipt['sha256']
    county_files = inventory['additional_county_candidates']
    assert len(county_files) == len(CASE_NAMES)
    assert {Path(item['path']).name for item in county_files} == CASE_NAMES
    for item in county_files:
        assert item == tree_entries[item['path']]
        assert item['path'] == 'static/uploads/' + Path(item['path']).name
        assert item['type'] == 'blob' and 0 < item['size'] < LIMIT
        assert re.fullmatch(r'[0-9a-f]{40}', item['sha']) and item['url'] == API + item['sha']
    return county_files


def fetch(entry, output, opener):
    """Save one response and receipt, leaving already attempted requests untouched."""
    name = Path(entry['path']).name
    receipt_path = output / (name + '.transfer.json')
    target = output / name
    if receipt_path.exists():
        prior = json.loads(receipt_path.read_bytes())
        if prior.get('verified'):
            assert sha256(target.read_bytes()) == prior['sha256']
        return prior
    assert not target.exists()
    receipt = dict(file_name=name, source_address=entry['url'], repository_path=entry['path'],
                   git_blob=entry['sha'], expected_bytes=entry['size'], method='GET', headers=HEADERS,
                   requested_utc=datetime.now(timezone.utc).isoformat(), verified=False)
    try:
        try:
            response = opener.open(Request(entry['url'], headers=HEADERS), timeout=TIMEOUT)
        except HTTPError as error:
            response = error
        with response:
            receipt.update(status=response.code, content_type=response.headers.get('Content-Type'),
                           rate_limit_remaining=response.headers.get('X-RateLimit-Remaining'),
                           retry_after=response.headers.get('Retry-After'))
            size_bound = entry['size'] + 1 if response.code == 200 else 8192
            body = response.read(size_bound)
        receipt.update(retrieved_utc=datetime.now(timezone.utc).isoformat(), bytes=len(body), sha256=sha256(body))
        if TOKEN.search(body):
            (output / 'quarantine').mkdir(mode=0o700, exist_ok=True)
            (output / 'quarantine' / name).write_bytes(body)
            receipt['error'] = 'Credential pattern matched; restricted quarantine only.'
        elif receipt['status'] != 200 or len(body) != entry['size'] or git_hash(body) != entry['sha']:
            (output / (name + '.response')).write_bytes(body)
            receipt['error'] = 'Status, size or Git blob hash check failed.'
        else:
            target.write_bytes(body)
            receipt['verified'] = True
    except (URLError, OSError) as error:
        receipt['error'] = str(error)
    receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
    return receipt


def main():
    """Collect only scoped media; stop on host pacing signals."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repository', type=Path)
    arguments = parser.parse_args()
    output = Path.cwd() / 'transfers'
    output.mkdir(mode=0o700, exist_ok=True)
    opener = build_opener(NoRedirect())
    for entry in indexed_files(arguments.repository):
        receipt = fetch(entry, output, opener)
        print(receipt['file_name'], receipt.get('status'), receipt.get('bytes'), receipt['verified'], flush=True)
        if receipt.get('retry_after') or receipt.get('rate_limit_remaining') == '0' or receipt.get('status') in (403, 429, 503) or 'quarantine' in receipt.get('error', ''):
            raise SystemExit('Stopped on host denial, pacing, or quarantine signal.')
        time.sleep(PAUSE)


if __name__ == '__main__':
    main()
