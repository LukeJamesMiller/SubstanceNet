#!/usr/bin/env python3
"""Fetch only the unsigned Crime Data Explorer participation documentation."""

import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / 'research_20261203T022819Z-35c5d659_26c5d9302160'
ADDRESSES = {
    'participation': 'https://cde.ucr.cjis.gov/LATEST/webapp/assets/JSON/participation.json',
    'additional-datasets': 'https://cde.ucr.cjis.gov/LATEST/webapp/assets/JSON/downloads/downloads.json',
}
ROBOTS_ADDRESS = 'https://cde.ucr.cjis.gov/robots.txt'
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
MAX_BYTES = 10_000_000
TIMEOUT_SECONDS = 25
RECEIPTS = {'participation': 'receipt.json', 'additional-datasets': 'additional-datasets-receipt.json'}
QUARANTINE = Path.home() / '.substancenet-private' / f'quarantine-row46-{ROOT.name}'
REDACTION = b'REDACTED_INCIDENTAL_CREDENTIAL'
CREDENTIAL_PATTERNS = (
    re.compile(rb'(?:pk|sk)\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+'),
    re.compile(rb'(?i)\b(?:api[_-]?key|access[_-]?token|x-amz-(?:signature|credential|security-token)|client[_-]?secret)\s*["\']?\s*[:=]\s*["\']?([A-Za-z0-9_./%~+-]{16,})'),
    re.compile(rb'(?i)\bbearer\s+([A-Za-z0-9_.~+/=-]{20,})'),
    re.compile(rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b'),
)
HEADERS = ('Content-Type', 'Content-Length', 'Content-Encoding', 'Last-Modified', 'Date')


class NoRedirect(HTTPRedirectHandler):
    """Never contact a response-provided destination."""

    def redirect_request(self, request, response, code, message, headers, new_url):
        """Refuse all redirects, including unsigned redirects."""
        return None


def hash_bytes(body):
    """Return the SHA-256 digest of an exact byte string."""
    return hashlib.sha256(body).hexdigest()


def credential_matches(body):
    """Find likely credential values without printing any matches."""
    matches = set()
    for pattern in CREDENTIAL_PATTERNS:
        for match in pattern.finditer(body):
            value = match.group(1) if pattern.groups else match.group()
            if value != REDACTION:
                matches.add(value)
    return sorted(matches, key=lambda value: (-len(value), value))


def verify_prior_rules():
    """Check the retained FBI reuse policy and the matching-host robots reply."""
    rows = [json.loads(line) for line in (PRIOR / 'requests.jsonl').read_text().splitlines()]
    evidence = {row['label']: row for row in rows}
    for label in ('cde-robots', 'fbi-terms'):
        entry = evidence[label]
        body = (PRIOR / entry['path']).read_bytes()
        assert len(body) == entry['bytes'] and hash_bytes(body) == entry['sha256']
    assert evidence['cde-robots']['url'] == ROBOTS_ADDRESS
    assert evidence['cde-robots']['status'] == 403
    assert evidence['fbi-terms']['status'] == 200


def write_new(path, body):
    """Write a new file without overwriting an earlier request artifact."""
    with path.open('xb') as stream:
        stream.write(body)


def stash_original(label, body, receipt):
    """Quarantine the response byte for byte before creating any public redaction."""
    QUARANTINE.parent.mkdir(mode=0o700, exist_ok=True)
    QUARANTINE.mkdir(mode=0o700, exist_ok=True)
    for directory in (QUARANTINE.parent, QUARANTINE):
        assert not directory.is_symlink()
        assert directory.stat().st_uid == os.getuid()
        assert directory.stat().st_mode & 0o077 == 0
    assert not QUARANTINE.resolve().is_relative_to(ROOT.parent.parent.parent)
    private_body = QUARANTINE / f'{label}.original.body'
    write_new(private_body, body)
    assert private_body.stat().st_mode & 0o077 == 0
    assert private_body.read_bytes() == body
    provenance = json.dumps(receipt, indent=2).encode() + b'\n'
    write_new(QUARANTINE / f'{label}.original-receipt.json', provenance)


def preserve_response(label, body, receipt):
    """Retain an original response or an explicitly labeled minimal redaction."""
    receipt.update(original_bytes=len(body), original_sha256=hash_bytes(body))
    matches = credential_matches(body)
    count = 0
    if matches:
        stash_original(label, body, receipt)
        for value in matches:
            count += body.count(value)
            body = body.replace(value, REDACTION)
        assert not credential_matches(body)
        path = ROOT / f'{label}.sanitized.body'
        receipt['redaction_method'] = 'Exact credential-value replacement only; original and provenance held in account-only quarantine before replacement.'
    else:
        path = ROOT / f'{label}.body'
    receipt.update(saved_file=path.name, saved_bytes=len(body), saved_sha256=hash_bytes(body),
                   redactions=count)
    write_new(path, body)


def fetch(label):
    """Perform one bounded unsigned GET without auth, cookies, or redirect following."""
    receipt_path = ROOT / RECEIPTS[label]
    assert not receipt_path.exists(), 'Do not repeat the request'
    address = ADDRESSES[label]
    verify_prior_rules()
    address_parts = urlsplit(address)
    assert address_parts.scheme == 'https' and not address_parts.query and not address_parts.username
    receipt = {
        'url': address, 'method': 'GET', 'user_agent': USER_AGENT,
        'time_utc': datetime.now(timezone.utc).isoformat(), 'redirects_followed': False,
    }
    request = Request(address, headers={'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity'})
    try:
        try:
            response = build_opener(NoRedirect()).open(request, timeout=TIMEOUT_SECONDS)
        except HTTPError as denial:
            response = denial
        with response:
            receipt['status'] = response.code
            receipt['headers'] = {}
            for name in HEADERS:
                value = response.headers.get(name)
                if value and not credential_matches(value.encode()):
                    receipt['headers'][name] = value
            advertised = response.headers.get('Content-Length')
            if advertised and advertised.isdecimal() and int(advertised) > MAX_BYTES:
                receipt['error'] = 'Advertised body exceeds 10 MB. No body saved.'
            else:
                body = response.read(MAX_BYTES + 1)
                if len(body) <= MAX_BYTES:
                    preserve_response(label, body, receipt)
                else:
                    receipt['error'] = 'Response exceeds 10 MB. No body saved.'
    except (URLError, TimeoutError, OSError) as failure:
        receipt['error_type'] = type(failure).__name__
        if isinstance(failure, URLError):
            receipt['reason_type'] = type(failure.reason).__name__
    finally:
        write_new(receipt_path, json.dumps(receipt, indent=2).encode() + b'\n')
    assert receipt.get('status') == 200 and 'saved_file' in receipt, 'See the request receipt'


if __name__ == '__main__':
    os.umask(0o077)
    fetch(sys.argv[1] if len(sys.argv) > 1 else 'participation')
