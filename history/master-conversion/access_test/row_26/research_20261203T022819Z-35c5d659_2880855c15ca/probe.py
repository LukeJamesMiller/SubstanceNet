"""Issue a single bounded request after reviewing the host rules and product terms."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent
LOG = ROOT / 'requests.jsonl'
LIMIT = 10_000_000
TIMEOUT = 16
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
QUARANTINE = Path.home() / '.substancenet-private-quarantine' / ROOT.name
BODY_PATTERNS = {
    'mapbox-token': re.compile(rb'(?i)\b(?:sk|pk|tk)\.eyJ[A-Za-z0-9_.-]{20,}'),
    'website-session-parameter': re.compile(rb'(?i)(?<=csrf_token=)(?!\[REDACTED\])[^"&#\s]+|(?<=jfwid=)(?!\[REDACTED\])[^"&#\s]+|(?<=p_sid=)(?!\[REDACTED\])[^"&#\s]+'),
}
OTHER_PATTERN = re.compile(rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\bgh[pousr]_[A-Za-z0-9_]{30,}|-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----')
HEADER_NAMES = ('Content-Type', 'Content-Length', 'Content-Encoding', 'Content-Disposition', 'Last-Modified', 'Location', 'Retry-After', 'ETag', 'X-Mitmproxy-Blocked-Reason')
REDACTION = b'[REDACTED]'


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Do not follow redirects until robots and destination are checked."""

    def redirect_request(self, request, response, status, message, headers, new_address):
        """Stop at the redirect response."""
        return None


def safe_value(value):
    """Detect credential shapes without leaking their values."""
    return not (OTHER_PATTERN.search(value) or any(pattern.search(value) for pattern in BODY_PATTERNS.values()))


def write_body(label, payload, result):
    """Preserve byte-for-byte originals or quarantine and label minimal redactions."""
    result['original'] = {'bytes': len(payload), 'sha256': sha256(payload).hexdigest()}
    public = payload
    counts = {}
    for name, pattern in BODY_PATTERNS.items():
        public, count = pattern.subn(REDACTION, public)
        if count:
            counts[name] = count
    other = bool(OTHER_PATTERN.search(public))
    if counts or other:
        QUARANTINE.mkdir(parents=True, mode=0o700, exist_ok=True)
        QUARANTINE.parent.chmod(0o700)
        private = QUARANTINE / (label + '.body')
        with open(private, 'xb', opener=lambda filename, flags: os.open(filename, flags, 0o600)) as handle:
            handle.write(payload)
        assert sha256(private.read_bytes()).hexdigest() == result['original']['sha256']
        result['private_original_verified'] = True
    if other:
        result['error'] = 'Unclassified credential shape; do not import this original.'
        return
    suffix = '.sanitized.body' if counts else '.body'
    relative = Path('evidence') / (label + suffix)
    (ROOT / relative).write_bytes(public)
    result['published'] = {'file': relative.as_posix(), 'bytes': len(public), 'sha256': sha256(public).hexdigest()}
    if counts:
        result['redactions'] = counts
        result['redaction_method'] = 'Replace only matched incidental website token values with [REDACTED].'


def probe(label, address, method, kind):
    """Save original evidence with request provenance, after size and credential checks."""
    assert re.fullmatch('[a-z0-9-]+', label)
    assert safe_value(address.encode())
    if LOG.exists():
        assert label not in {json.loads(line)['label'] for line in LOG.read_text().splitlines()}
    request = urllib.request.Request(address, headers={'User-Agent': AGENT, 'Accept-Encoding': 'identity'}, method=method)
    result = {'label': label, 'address': address, 'utc': datetime.now(timezone.utc).isoformat(), 'method': method, 'kind': kind, 'user_agent': AGENT}
    opener = urllib.request.build_opener(NoRedirect())
    try:
        try:
            response = opener.open(request, timeout=TIMEOUT)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            result['status'] = response.code
            result['headers'] = {}
            for name in HEADER_NAMES:
                value = response.headers.get(name)
                if value is not None:
                    result['headers'][name] = value if safe_value(value.encode()) else '[REDACTED]'
            if method == 'GET':
                length = response.headers.get('Content-Length', '')
                assert not length.isdecimal() or int(length) <= LIMIT, 'Advertised response exceeds limit'
                payload = response.read(LIMIT + 1)
                assert len(payload) <= LIMIT, 'Response exceeds limit'
                write_body(label, payload, result)
    except (OSError, AssertionError) as error:
        result['error'] = str(error) if isinstance(error, AssertionError) else type(error).__name__
    with LOG.open('a', encoding='utf-8') as handle:
        handle.write(json.dumps(result) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('label')
    parser.add_argument('address')
    parser.add_argument('method', choices=('GET', 'HEAD'))
    parser.add_argument('kind', choices=('robots', 'documentation', 'data'))
    arguments = parser.parse_args()
    probe(arguments.label, arguments.address, arguments.method, arguments.kind)
