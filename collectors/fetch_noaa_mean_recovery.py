"""Discover and fetch the missing NOAA mean-temperature original in a private workspace."""
import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import re
import sys
from urllib.error import HTTPError
from urllib.parse import urlparse
from urllib.request import Request, build_opener
import urllib.robotparser

REPOSITORY = Path('/home/substancenet/SubstanceNet')
sys.path.insert(0, str(REPOSITORY / 'collectors'))
from census_gazetteer import DirectOnly, USER_AGENT, digest, save_json
from census_health_insurance import screen

DIRECTORY = 'https://www.ncei.noaa.gov/monitoring-content/data/us/climdiv/monthly/current/'
EVIDENCE = next((REPOSITORY / 'access_test/row_61').glob('research*/evidence'))
POLICIES = ('metadata', 'ncei-policy', 'ncei-robots')
NAME = re.compile(rb'href="(climdiv-tmpccy-v[\d.]+-\d{8})"')
FAILED = 'climdiv-tmpccy-v1.0.0-20261105'
NETWORK = Path.cwd() / 'network'
SNAPSHOT = Path.cwd() / 'row_61'
TIMEOUT = 75
REQUEST_HEADERS = {'User-Agent': USER_AGENT, 'Cache-Control': 'no-cache', 'Accept-Encoding': 'identity'}
RETRY_REASON = 'The NOAA release calendar advertised a December 8 release after the old listing was saved. Request revalidation of the current listing to discover a changed dated input; never retry the failed November filename.'


def request_bytes(address, label):
    """Verify saved NOAA terms hashes and robots scope; record the exact new request outcome."""
    assert urlparse(address).netloc == urlparse(DIRECTORY).netloc
    receipts = {item['label']: item for item in json.loads((EVIDENCE / 'requests.json').read_text())}
    for policy in POLICIES:
        receipt = receipts[policy]
        assert receipt['status'] == 200
        assert digest((EVIDENCE.parent / receipt['file']).read_bytes()) == receipt['sha256']
    rules = urllib.robotparser.RobotFileParser()
    rules.parse((EVIDENCE / 'ncei-robots.response').read_text().splitlines())
    assert rules.can_fetch(USER_AGENT, address)
    NETWORK.mkdir(exist_ok=True)
    receipt_path = NETWORK / (label + '.json')
    assert not receipt_path.exists(), 'An attempt is already recorded; do not repeat it.'
    receipt = dict(url=address, method='GET', request_headers=REQUEST_HEADERS,
                   reason=RETRY_REASON, started_utc=datetime.now(UTC).isoformat())
    try:
        request = Request(address, headers=REQUEST_HEADERS)
        with build_opener(DirectOnly()).open(request, timeout=TIMEOUT) as response:
            receipt['status'] = response.status
            for field in ('Content-Type', 'Content-Length', 'Content-Encoding', 'Last-Modified', 'ETag', 'Date', 'Retry-After', 'Cache-Control'):
                if field in response.headers:
                    receipt.setdefault('response_headers', {})[field] = response.headers[field]
            payload = response.read()
            assert payload and receipt['status'] == 200
            assert response.headers.get('Content-Encoding', 'identity') == 'identity'
            size = response.headers.get('Content-Length')
            assert size is None or int(size) == len(payload)
        screen(payload)
        receipt.update(response_bytes=len(payload), sha256=digest(payload))
        return payload, receipt
    except HTTPError as error:
        receipt.update(status=error.code, error=error.reason)
        body = error.read()
        screen(body)
        receipt.update(response_bytes=len(body), sha256=digest(body))
        (NETWORK / (label + '.error')).write_bytes(body)
        raise
    except Exception as error:
        receipt['error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        receipt['finished_utc'] = datetime.now(UTC).isoformat()
        screen(json.dumps(receipt).encode())
        save_json(receipt_path, receipt)
        print(receipt.get('status'), receipt.get('response_bytes'), label, flush=True)


def run(stage):
    """Discover exactly one live filename before attempting the whole original."""
    listing = NETWORK / 'current-listing.response'
    if stage == 'list':
        payload, _ = request_bytes(DIRECTORY, 'current-listing')
        listing.write_bytes(payload)
    assert digest(listing.read_bytes()) == json.loads((NETWORK / 'current-listing.json').read_text())['sha256']
    matches = {match.decode() for match in NAME.findall(listing.read_bytes())}
    assert len(matches) == 1, matches
    filename = matches.pop()
    print('NOAA-listed mean-temperature original:', filename, flush=True)
    if stage == 'file':
        assert filename != FAILED, 'Listing still points to the prior failed input.'
        payload, _ = request_bytes(DIRECTORY + filename, filename)
        SNAPSHOT.mkdir(exist_ok=True)
        (SNAPSHOT / filename).write_bytes(payload)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('list', 'file'))
    run(parser.parse_args().stage)
