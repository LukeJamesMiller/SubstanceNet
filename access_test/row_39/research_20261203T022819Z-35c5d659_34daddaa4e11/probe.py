"""Capture bounded, identifiable official SAIPE SNAP access-test evidence."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

EVIDENCE = Path(__file__).resolve().parent / 'evidence'
MAX_BYTES = 10_000_000
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
APPROVED_HOSTS = {'www.census.gov', 'www2.census.gov'}
SECRET_PATTERN = re.compile(rb'\b(?:[ps]k|tk)\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{10,}')
TIMEOUT = 12
QUARANTINE = Path.home() / ".substancenet-private" / "row39-34daddaa4e11"
REDACTION = b"[REDACTED INCIDENTAL WEBSITE CREDENTIAL]"


class NoRedirect(HTTPRedirectHandler):
    """Log a redirect before making any new request."""

    def redirect_request(self, request, response, status, message, headers, target):
        """Reject automatic redirect traversal."""
        return None


def capture(method, name, address):
    """Read one verified path and record the observed outcome."""
    parts = urlsplit(address)
    assert parts.scheme == 'https' and parts.netloc in APPROVED_HOSTS
    assert not parts.query and not parts.path.startswith('/search-results.html')
    assert re.fullmatch(r'[A-Za-z0-9_.-]+', name)
    response_path = EVIDENCE / name
    request_path = EVIDENCE / f'{name}.json'
    assert not request_path.exists() and not response_path.exists()
    result = {
        'address': address,
        'utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'method': method,
        'user_agent': USER_AGENT,
    }
    request = Request(address, headers={'User-Agent': USER_AGENT}, method=method)
    opener = build_opener(NoRedirect)
    try:
        try:
            response = opener.open(request, timeout=TIMEOUT)
        except HTTPError as error:
            response = error
        with response:
            result['status'] = response.status
            for field in ('Content-Length', 'Content-Type', 'Last-Modified', 'Location', 'Retry-After'):
                value = response.headers.get(field)
                if value and not SECRET_PATTERN.search(value.encode()):
                    result[field.lower()] = value
            if method == 'GET':
                body = response.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    result['error'] = 'Body crossed the 10 MB limit; not saved.'
                elif SECRET_PATTERN.search(body):
                    # Quarantine only the restricted original. Preserve its provenance privately.
                    os.umask(0o077)
                    QUARANTINE.mkdir(parents=True, exist_ok=True, mode=0o700)
                    assert QUARANTINE.stat().st_mode & 0o077 == 0
                    assert not (QUARANTINE / name).exists()
                    (QUARANTINE / name).write_bytes(body)
                    result['original_sha256'] = hashlib.sha256(body).hexdigest()
                    result['original_bytes'] = len(body)
                    redacted, count = SECRET_PATTERN.subn(REDACTION, body)
                    result['credential_pattern_matches'] = count
                    (QUARANTINE / f'{name}.json').write_text(json.dumps(result, indent=2) + '\n')
                    # Only website documentation may be sanitized; never alter data replies.
                    if name.endswith(('.html', '.htm')):
                        sanitized_name = f'sanitized-{name}'
                        (EVIDENCE / sanitized_name).write_bytes(redacted)
                        result['saved'] = sanitized_name
                        result['sanitization'] = 'Mapbox credential pattern replaced with a labeled redaction.'
                        result['bytes'] = len(redacted)
                        result['sha256'] = hashlib.sha256(redacted).hexdigest()
                    else:
                        result['error'] = 'Credential pattern matched; original quarantined and not imported.' 
                else:
                    response_path.write_bytes(body)
                    result['saved'] = name
                    result['bytes'] = len(body)
                    result['sha256'] = hashlib.sha256(body).hexdigest()
    except (URLError, TimeoutError) as error:
        result['error'] = type(error).__name__
    request_path.write_text(json.dumps(result, indent=2) + '\n')
    print(name, result.get("status"), result.get("bytes"), result.get("error"))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('method', choices=('GET', 'HEAD'))
    parser.add_argument('name')
    parser.add_argument('address')
    arguments = parser.parse_args()
    capture(arguments.method, arguments.name, arguments.address)
