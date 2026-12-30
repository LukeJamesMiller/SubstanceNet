"""Test one current CDC state dispensing map under SubstanceNet ruling Q-012."""

import argparse
import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener

from access_test.row_09.probe import AGENT, HEADERS, LIMIT, NoRedirect
from access_test.row_10.probe import check_robots, sensitive, write_new
from access_test.row_15.probe import HOST_RULES, RESOURCES, ROOT

OUTPUT = Path(__file__).resolve().parent
PROJECT = ROOT.parents[1]
MEDICINES = ('buprenorphine', 'naloxone')
TIMEOUT_SECONDS = 20
ROBOT_NAME = 'web-robots'
POLICY_NAME = 'notice-rights'
AUTHORIZATION = 'I authorize access, analysis, machine-learning use, and redistribution of CDC’s published state buprenorphine and naloxone dispensing aggregates for SubstanceNet.'
MAPBOX_PATTERN = re.compile(rb'\b(?:sk|pk|tk)\.eyJ[A-Za-z0-9_-]{8,}(?:\.[A-Za-z0-9_-]{8,})?')


def preflight(address):
    """Check the owner's recorded approval and the preserved host policy evidence first."""
    questions = (PROJECT / 'QUESTIONS.md').read_text(encoding='utf-8')
    entry = questions.split('## Q-012 (', maxsplit=1)[1].split('\n## Q-', maxsplit=1)[0]
    assert AUTHORIZATION in entry.split('Ruling:', maxsplit=1)[1]
    for name in (ROBOT_NAME, POLICY_NAME):
        reply = json.loads((ROOT / 'requests' / (name + '.json')).read_bytes())
        evidence = (ROOT / 'evidence' / (name + '.txt')).read_bytes()
        assert reply['address'] == RESOURCES[name][1]
        assert reply['sha256'] == hashlib.sha256(evidence).hexdigest()
    check_robots(ROOT, address, HOST_RULES, RESOURCES)


def run_test(medicine):
    """Request the known table-bearing page with no cookies, credentials or redirects."""
    address = RESOURCES[medicine + '-map'][1]
    log_path = OUTPUT / (medicine + '-get.json')
    body_path = OUTPUT / (medicine + '-get.html')
    if log_path.exists() or body_path.exists():
        raise FileExistsError('Preserve the original test. Do not repeat this request here.')
    preflight(address)
    result = dict(address=address, method='GET', user_agent=AGENT, authority='Q-012',
                  utc=datetime.now(UTC).isoformat(timespec='seconds'), status=None, body_saved=False)
    request = Request(address, method='GET', headers=HEADERS)
    try:
        try:
            response = build_opener(NoRedirect()).open(request, timeout=TIMEOUT_SECONDS)
        except HTTPError as error:
            # Keep the actual HTTP status. Never treat an HTTP denial as a table.
            response = error
        with response:
            result.update(status=response.status, content_type=response.headers.get('Content-Type'),
                          content_length=response.headers.get('Content-Length'))
            advertised_length = result['content_length']
            if advertised_length is not None and int(advertised_length) > LIMIT:
                result['error'] = 'Advertised body exceeds 10 MB. Only headers retained.'
            else:
                content = response.read(LIMIT + 1)
                if len(content) > LIMIT:
                    result['error'] = 'Body exceeds 10 MB. Body not saved.'
                else:
                    result.update(bytes=len(content), sha256=hashlib.sha256(content).hexdigest())
                    if sensitive(content) or MAPBOX_PATTERN.search(content):
                        result['error'] = 'Credential pattern detected. No body placed in publishable artifacts.'
                    else:
                        write_new(body_path, content)
                        result['body_saved'] = True
    except (URLError, TimeoutError) as error:
        result['error'] = 'Request failed: ' + type(error).__name__
    finally:
        result['finished_utc'] = datetime.now(UTC).isoformat(timespec='seconds')
        encoded = (json.dumps(result, indent=2) + '\n').encode()
        assert not sensitive(encoded) and not MAPBOX_PATTERN.search(encoded)
        write_new(log_path, encoded)
    print(medicine, 'HTTP', result['status'], 'body saved:', result['body_saved'])
    if result['status'] != 200 or not result['body_saved']:
        raise SystemExit('No successful table response. See the request record.')


def main():
    """Run the bounded access test for the named medicine only."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('medicine', choices=MEDICINES)
    options = parser.parse_args()
    run_test(options.medicine)


if __name__ == '__main__':
    main()
