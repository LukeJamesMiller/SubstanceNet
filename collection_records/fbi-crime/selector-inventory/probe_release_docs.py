#!/usr/bin/env python3
"""Fetch only selected official FBI documentation, never a broker or archive."""
import argparse
import hashlib
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
PREVIOUS = Path('access_test/row_46/research_20261203T022819Z-35c5d659_26c5d9302160')
FBI = 'https://www.fbi.gov'
UCR = 'https://ucr.fbi.gov'
DOCUMENTS = {
    'ucr-2015': UCR + '/crime-in-the-u.s/2015/crime-in-the-u.s.-2015',
    'ucr-2016': UCR + '/crime-in-the-u.s/2016/crime-in-the-u.s.-2016',
    'ucr-nibrs-2015': UCR + '/nibrs/2015',
    'ucr-nibrs-2016': UCR + '/nibrs/2016',
    'fbi-2015-announcement': FBI + '/news/stories/2015-crime-statistics-released',
    'fbi-2016-announcement': FBI + '/news/stories/2016-crime-statistics-released',
    'fbi-2015-press-release': FBI + '/news/press-releases/fbi-releases-2015-crime-statistics',
    'fbi-nibrs-2015-press-release': FBI + '/news/press-releases/fbi-releases-2015-nibrs-crime-statistics',
    'fbi-nibrs-2016-press-release': FBI + '/news/press-releases/fbi-releases-2016-nibrs-crime-statistics',
    'fbi-2025-press-release': FBI + '/news/press-releases/fbi-releases-2025-reported-crimes-in-the-nation-statistics',
}
MAX_BYTES = 1024 * 1024
HOST_SPACING_SECONDS = 5
TIMEOUT_SECONDS = 12
SENSITIVE = re.compile(rb'(?i)(?:x-amz-(?:credential|signature|security-token)|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\b(?:sk|pk)\.eyJ[A-Za-z0-9_.-]{25,}|\bgh[pousr]_[A-Za-z0-9]{30,}|(?:api[_-]?key|access[_-]?token)\s*["\']?\s*[:=]\s*["\'][A-Za-z0-9+/_.-]{20,}|\bAIza[A-Za-z0-9_-]{35}\b)')


class NoRedirect(HTTPRedirectHandler):
    """Do not follow any redirect or persist a Location header."""

    def redirect_request(self, request, response, code, message, headers, new_url):
        """Stop before making the redirected request."""
        return None


def verify_saved_rules(repository):
    """Reuse hashed terms and both saved host-specific robots replies."""
    prior = repository / PREVIOUS
    receipts = {row['label']: row for row in map(json.loads, (prior / 'requests.jsonl').read_text().splitlines())}
    rules = {}
    for label in ('fbi-terms', 'fbi-robots', 'ucr-robots'):
        entry = receipts[label]
        raw = (prior / entry['path']).read_bytes()
        assert entry['status'] == 200 and len(raw) == entry['bytes']
        assert hashlib.sha256(raw).hexdigest() == entry['sha256']
        if label.endswith('-robots'):
            parser = RobotFileParser(entry['url'])
            parser.parse(raw.decode().splitlines())
            rules[label] = parser
    return rules


def fetch(opener, name, address, output):
    """Save a bounded HTML response and a receipt without credential-bearing headers."""
    receipt = {'url': address, 'method': 'GET', 'user_agent': USER_AGENT,
               'started_utc': datetime.now(timezone.utc).isoformat(), 'redirects_followed': False}
    try:
        with opener.open(Request(address, headers={'User-Agent': USER_AGENT, 'Accept': 'text/html'}), timeout=TIMEOUT_SECONDS) as response:
            receipt.update(status=response.status, content_type=response.headers.get_content_type())
            if receipt['content_type'] != 'text/html':
                receipt['error'] = 'Unexpected media type; body not read.'
            else:
                body = response.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    receipt['error'] = 'HTML exceeded metadata byte limit; body not saved.'
                elif SENSITIVE.search(body):
                    receipt['error'] = 'Credential pattern matched; body not saved or printed.'
                else:
                    filename = name + '.html'
                    (output / filename).write_bytes(body)
                    receipt.update(saved_file=filename, bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
    except HTTPError as error:
        receipt['status'] = error.code
        error.close()
    except (URLError, TimeoutError) as error:
        reason = getattr(error, 'reason', error)
        receipt['error'] = type(reason).__name__
    with (output / 'receipts.jsonl').open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(receipt, sort_keys=True) + '\n')
    print(name, receipt.get('status', receipt.get('error')), receipt.get('bytes', 'no saved HTML'), flush=True)


def main():
    """Request only names in the fixed documentation allowlist and collect receipts."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repository', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('documents', nargs='+', choices=DOCUMENTS)
    arguments = parser.parse_args()
    rules = verify_saved_rules(arguments.repository)
    arguments.output.mkdir(exist_ok=True)
    assert not (arguments.output / 'receipts.jsonl').exists(), 'Use a fresh output folder.'
    opener = build_opener(NoRedirect())
    for label in arguments.documents:
        address = DOCUMENTS[label]
        robot = rules['fbi-robots' if address.startswith(FBI + '/') else 'ucr-robots']
        assert robot.can_fetch(USER_AGENT, address), f'Robots does not allow {label}'
        fetch(opener, label, address, arguments.output)
        time.sleep(HOST_SPACING_SECONDS)


if __name__ == '__main__':
    main()
