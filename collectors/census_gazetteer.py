"""Collect complete Census Gazetteer county archives for the first snapshot."""

import argparse
import hashlib
import io
import json
from datetime import date, datetime, timezone
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import time
from urllib.request import build_opener, HTTPRedirectHandler, Request
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
HEADERS = ROOT / 'access_test/row_06/file-headers.json'
EVIDENCE = Path('access_test/row_04/evidence')
POLICIES = {'open-gov.html': 'https://www.census.gov/about/policies/open-gov.html',
            'citation.html': 'https://www.census.gov/about/policies/citation.html'}
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
SNAPSHOTS = ROOT / 'snapshots'
PREDECESSOR = 2016
LAST_VERIFIED = 2025
TIMEOUT = 40
PAGE_BEGIN = b'<h1 class="cmp-title__text">'
PAGE_END = b'<footer id="data-uscb-main-footer"'


class DirectOnly(HTTPRedirectHandler):
    """Require separate review of the rules at any redirect destination."""

    def redirect_request(self, request, stream, status, message, headers, address):
        """Reject unexpected changes to the approved route."""
        raise RuntimeError('Gazetteer request redirected; review destination before continuing.')


def download(address):
    """Return successful full response bytes without changing encoding."""
    request = Request(address, headers={'User-Agent': USER_AGENT})
    with build_opener(DirectOnly()).open(request, timeout=TIMEOUT) as response:
        assert response.status == 200
        body = response.read()
        length = response.headers.get('Content-Length')
        assert body and (length is None or len(body) == int(length))
        return body


def digest(body):
    """Hash original bytes or a separately identified generated file."""
    return hashlib.sha256(body).hexdigest()


def save_json(path, content):
    """Write readable, deterministic metadata with a final newline."""
    path.write_text(json.dumps(content, indent=2, ensure_ascii=False) + '\n')


def policy_section(document):
    """Compare the entire policy body, including links, not navigation or footer scripts."""
    start = document.index(PAGE_BEGIN)
    stop = document.index(PAGE_END, start)
    return document[start:stop]


def collect(label, end_month):
    """Stage and publish an intact set of whole annual release archives."""
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label):
        raise ValueError('Invalid snapshot label')
    end_date = date.fromisoformat(end_month + '-01')
    if not 2017 <= end_date.year <= LAST_VERIFIED or end_date.month != 12:
        raise ValueError('Only verified year-end release inventories through 2025 are implemented.')
    destination = SNAPSHOTS / label / 'row_06'
    if destination.exists():
        raise FileExistsError(destination)
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    update = any(SNAPSHOTS.glob('*/row_06/manifest.json'))
    terms = []
    for filename, address in POLICIES.items():
        path = EVIDENCE / filename
        saved = (ROOT / path).read_bytes()
        if update and policy_section(download(address)) != policy_section(saved):
            raise RuntimeError(f'Changed terms page: {address}; skipped before data retrieval.')
        terms.append({'path': str(path), 'sha256': digest(saved), 'accepted': False})
    inventory = json.loads(HEADERS.read_text())
    files = [item['address'] for item in inventory if item['address'].endswith('_counties_national.zip')]
    assert len(files) == LAST_VERIFIED - PREDECESSOR + 1
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temporary:
        staging = Path(temporary) / 'row_06'
        staging.mkdir()
        manifest = {}
        for year, address in enumerate(files, PREDECESSOR):
            if year > end_date.year:
                break
            filename = address.rsplit('/', 1)[1]
            assert filename == f'{year}_Gaz_counties_national.zip'
            body = download(address)
            retrieved = datetime.now(timezone.utc).isoformat()
            with ZipFile(io.BytesIO(body)) as archive:
                assert archive.testzip() is None and len(archive.namelist()) == 1
                text = archive.read(archive.namelist()[0]); header = text.splitlines()[0]
                assert b'GEOID' in header and b'INTPTLAT' in header and b'ALAND' in header
            (staging / filename).write_bytes(body)
            sidecar = {'source_row': 6, 'source_name': 'Census Gazetteer county file',
                       'source_address': address, 'request': 'GET; no query or form',
                       'retrieved_utc': retrieved, 'sha256': digest(body), 'file_name': filename,
                       'file_bytes': len(body), 'release': str(year), 'status_in_source': 'not stated',
                       'terms_file': terms, 'native_geography': 'county', 'native_time_step': 'per vintage',
                       'coverage_start': str(year), 'coverage_end': str(year),
                       'collector': {'path': 'collectors/census_gazetteer.py', 'commit': commit},
                       'snapshot': label, 'manual_steps': 'none',
                       'notes': 'Source: U.S. Census Bureau, Gazetteer Files. Coordinates are internal points.'}
            metadata = staging / (filename + '.sidecar.json')
            save_json(metadata, sidecar)
            manifest[filename] = digest(body)
            manifest[metadata.name] = digest(metadata.read_bytes())
            print(f'{retrieved}: {year}, {len(body)} bytes', flush=True)
            time.sleep(1)
        save_json(staging / 'manifest.json', {'snapshot': label, 'end_month': end_month,
                  'snapshot_date': datetime.now(timezone.utc).date().isoformat(), 'files': manifest})
        staging.rename(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
