"""Record bounded ARCOS requests. Review robots and terms before data tests."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent
LOG = ROOT / 'requests.jsonl'
LIMIT = 10_000_000
TIMEOUT = 16
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
TOKEN_PATTERN = re.compile(rb'(?i)\b(?:sk|pk)\.eyJ[A-Za-z0-9_.-]{20,}|\bAKIA[A-Z0-9]{16}\b|-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----')


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Keep redirects visible and prevent unchecked cross-host requests."""

    def redirect_request(self, request, response, status, message, headers, new_address):
        """Stop at the first response, even on a redirect."""
        return None


def probe(label, address, method):
    """Save a bounded original response and its provenance, unless unsafe to attach."""
    request = urllib.request.Request(address, headers={'User-Agent': AGENT, 'Accept-Encoding': 'identity'}, method=method)
    started = datetime.now(timezone.utc).isoformat()
    result = {'label': label, 'url': address, 'utc': started, 'method': method}
    opener = urllib.request.build_opener(NoRedirect())
    try:
        try:
            response = opener.open(request, timeout=TIMEOUT)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            result['status'] = response.code
            result['headers'] = {name: response.headers[name] for name in ('Content-Type', 'Content-Length', 'Content-Disposition', 'Last-Modified', 'Location', 'Retry-After', 'ETag', 'X-Mitmproxy-Blocked-Reason') if name in response.headers}
            if method == 'GET':
                length = response.headers.get('Content-Length', '')
                if length.isdecimal() and int(length) > LIMIT:
                    raise ValueError('Advertised response exceeds limit')
                payload = response.read(LIMIT + 1)
                if len(payload) > LIMIT:
                    raise ValueError('Response exceeds limit')
                result['bytes'] = len(payload)
                result['sha256'] = sha256(payload).hexdigest()
                matches = TOKEN_PATTERN.findall(payload)
                if matches:
                    result['error'] = f'Possible incidental credential, {len(matches)} matches; not saved'
                else:
                    relative_path = Path('evidence') / (label + '.body')
                    (ROOT / relative_path).write_bytes(payload)
                    result['file'] = relative_path.as_posix()
    except (OSError, ValueError) as error:
        result['error'] = str(error)
    if TOKEN_PATTERN.search(json.dumps(result).encode()):
        raise ValueError('Possible credential in response metadata; not logged')
    with LOG.open('a', encoding='utf-8') as handle:
        handle.write(json.dumps(result) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('label')
    parser.add_argument('address')
    parser.add_argument('method', choices=('GET', 'HEAD'), default='GET', nargs='?')
    arguments = parser.parse_args()
    probe(arguments.label, arguments.address, arguments.method)
