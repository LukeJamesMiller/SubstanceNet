"""Record bounded Census County Business Patterns access probes."""
import argparse
from datetime import datetime, timezone
import hashlib
import http.client
import json
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

EVIDENCE = Path(__file__).resolve().parent / 'evidence'
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
HOSTS = ('www.census.gov', 'www2.census.gov')
OMITTED_HEADERS = {"set-cookie", "cookie", "authorization", "proxy-authorization"}
LIMIT = 10_000_000
TIMEOUT = 12
SECRET_PATTERN = re.compile(rb'(?i)(?:\bsk\.eyJ[a-z0-9_-]+\.[a-z0-9_-]+|gh[pousr]_[a-z0-9_]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b)')


class NoRedirect(HTTPRedirectHandler):
    """Require explicit inspection before following any redirected address."""
    def redirect_request(self, request, file_pointer, code, message, headers, address):
        """Disable automatic redirects."""
        return None


def fetch(name, address, method):
    """Save bytes and request provenance without following redirects."""
    parts = urlsplit(address)
    assert parts.scheme == 'https' and parts.netloc in HOSTS
    assert parts.path != '/search-results.html'
    assert re.fullmatch(r'[\w.-]+', name)
    manifest_path = EVIDENCE / (name + '.json')
    assert not manifest_path.exists()
    manifest = {'url': address, 'method': method, 'utc': datetime.now(timezone.utc).isoformat(), 'user_agent': AGENT}
    try:
        try:
            response = build_opener(NoRedirect()).open(Request(address, headers={'User-Agent': AGENT, 'Accept-Encoding': 'identity'}, method=method), timeout=TIMEOUT)
        except HTTPError as http_failure:
            response = http_failure
        with response:
            # Do not retain session or authentication headers in public metadata.
            manifest.update(status=response.code, headers={})
            for header, value in response.headers.items():
                if header.lower() in OMITTED_HEADERS:
                    manifest.setdefault('omitted_response_headers', []).append(header.lower())
                else:
                    manifest['headers'][header] = value
            if method == 'GET':
                advertised_length = response.headers.get('Content-Length')
                if advertised_length is not None and int(advertised_length) > LIMIT:
                    raise ValueError('Advertised body exceeds test cap')
                body = response.read(LIMIT + 1)
                if len(body) > LIMIT:
                    raise ValueError('Response exceeds test cap')
                if advertised_length is not None and int(advertised_length) != len(body):
                    raise ValueError('Declared and received lengths differ')
                if SECRET_PATTERN.search(body) or SECRET_PATTERN.search(json.dumps(manifest).encode()):
                    raise ValueError('Credential-like pattern detected; response not saved')
                (EVIDENCE / name).write_bytes(body)
                manifest.update(bytes=len(body), sha256=hashlib.sha256(body).hexdigest(), body=name)
    except (URLError, OSError, ValueError, http.client.HTTPException) as failure:
        manifest['error'] = str(failure)
    assert not SECRET_PATTERN.search(json.dumps(manifest).encode())
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
    print(name, manifest.get('status'), manifest.get('bytes'), manifest.get('error', ''))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('name')
    parser.add_argument('address')
    parser.add_argument('--head', action='store_true')
    arguments = parser.parse_args()
    fetch(arguments.name, arguments.address, 'HEAD' if arguments.head else 'GET')
