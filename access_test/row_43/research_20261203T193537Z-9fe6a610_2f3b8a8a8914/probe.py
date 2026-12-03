"""Capture bounded, unauthenticated HUD Comprehensive Housing Affordability Strategy evidence."""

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
QUARANTINE = Path.home() / '.substancenet-runtime' / 'row43-follow-up-quarantine-2f3b8a8a8914'
MAX_BYTES = 10_000_000
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
APPROVED_HOSTS = {'www.huduser.gov', 'docs.huduser.gov', 'data.hud.gov', 'www.hud.gov', 'egis.hud.gov',
                  'www.federalregister.gov', 'www.govinfo.gov', 'catalog.data.gov', 'www.arcgis.com', 'www.census.gov', 'services.arcgis.com', 'files.hudexchange.info', 'www.hudexchange.info'}
SECRET_PATTERNS = (
    re.compile(rb'\b(?:[ps]k|tk)\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{10,}'),
    re.compile(rb'\bAIza[0-9A-Za-z_-]{35}\b'),
    re.compile(rb'(?i)(?:["\x27](?:access_token|api_key|csrf_token)["\x27]\s*[:=]\s*["\x27])([A-Za-z0-9._-]{20,})(?=["\x27])'),
)
TIMEOUT = 15


class NoRedirect(HTTPRedirectHandler):
    """Require a separate explicitly checked request at any redirect target."""

    def redirect_request(self, request, response, status, message, headers, target):
        """Disable redirect traversal."""
        return None


def digest(body):
    """Return SHA-256 for a response."""
    return hashlib.sha256(body).hexdigest()


def credential_spans(body):
    """Find credential-like values without printing them."""
    spans = set()
    for pattern in SECRET_PATTERNS:
        for match in pattern.finditer(body):
            spans.add(match.span(1 if pattern.groups else 0))
    return sorted(spans, reverse=True)


def capture(method, name, address):
    """Save response metadata and only safe public evidence."""
    parts = urlsplit(address)
    assert parts.scheme == 'https' and parts.netloc in APPROVED_HOSTS
    assert not credential_spans(address.encode())
    assert re.fullmatch(r'[a-zA-Z0-9_.-]+', name)
    EVIDENCE.mkdir(exist_ok=True)
    request_path = EVIDENCE / f'{name}.json'
    assert not request_path.exists()
    result = {'address': address, 'utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
              'method': method, 'user_agent': USER_AGENT}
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
                if value and not credential_spans(value.encode()) and not (
                    field == 'Location' and urlsplit(value).query
                ):
                    result[field.lower()] = value
            if method != 'HEAD':
                body = response.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    result['error'] = 'Body exceeded the 10 MB access-test limit; not saved.'
                else:
                    result.update(original_bytes=len(body), original_sha256=digest(body))
                    spans = credential_spans(body)
                    safe_name = name
                    if spans:
                        QUARANTINE.mkdir(mode=0o700, exist_ok=True)
                        private_file = QUARANTINE / name
                        with os.fdopen(os.open(private_file, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'wb') as output:
                            output.write(body)
                        for start, stop in spans:
                            body = body[:start] + b'[REDACTED WEBSITE CREDENTIAL]' + body[stop:]
                        assert not credential_spans(body)
                        result.update(redactions=len(spans), redaction_method='Replace matched credential values only.')
                        safe_name = f'{name}.sanitized'
                    (EVIDENCE / safe_name).write_bytes(body)
                    result.update(saved=safe_name, bytes=len(body), sha256=digest(body))
    except (URLError, TimeoutError) as error:
        result['error'] = type(error).__name__
    request_path.write_text(json.dumps(result, indent=2) + '\n')
    print(name, result.get("status"), result.get("error", ""))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('method', choices=('GET', 'HEAD'))
    parser.add_argument('name')
    parser.add_argument('address')
    arguments = parser.parse_args()
    capture(arguments.method, arguments.name, arguments.address)
