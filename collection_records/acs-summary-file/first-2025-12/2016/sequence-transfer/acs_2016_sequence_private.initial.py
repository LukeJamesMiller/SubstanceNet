"""Stage and check the two specified 2016 ACS Summary File originals privately."""
import argparse
from collections import Counter
import csv
from datetime import UTC, datetime
import fcntl
import gzip
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import sys
import tarfile
import time
from urllib.error import HTTPError
from urllib.request import Request, build_opener
from urllib.robotparser import RobotFileParser
from zipfile import ZipFile

YEAR = 2016
LABEL = 'first-2025-12'
SOURCE = 'acs-summary-file'
TEMPLATE = '2016_5yr_Summary_FileTemplates.zip'
ESTIMATES = 'All_Geographies_Not_Tracts_Block_Groups.tar.gz'
GEOGRAPHY = '2016_ACS_Geography_Files.zip'
PATHS = {TEMPLATE: '2016/data/', ESTIMATES: '2016/data/5_year_entire_sf/'}
SCRIPT = 'collectors/acs_2016_sequence_private.py'
BASE_HEAD = 'dd2608a4a14f63bed3f826a6ca5454f6570607ff'
RECORDS = Path('collection_records') / SOURCE
DISK_RESERVE = 5_000_000_000
PACKAGE_ALLOWANCE = 18_000_000_000
WAIT_SECONDS = 45
PROGRESS_SECONDS = 15
NAME_PATTERN = re.compile(r'group1/([em])20165([a-z]{2})(\d{4})(\d{3})\.txt')
NUMBER = re.compile(r'-?[0-9]+(?:\.[0-9]+)?')
ALABAMA = 'al'
GEO_MEMBER = 'geo/AL.csv'


def stamp():
    """Give a UTC execution timestamp."""
    return datetime.now(UTC).isoformat()


def save_json(path, document):
    """Write a private receipt atomically."""
    pending = path.with_suffix(path.suffix + '.tmp')
    pending.write_text(json.dumps(document, indent=2, sort_keys=True) + '\n')
    pending.replace(path)


def verify_evidence(repository, relative, file_name):
    """Require saved listings all the way to the actual publisher file."""
    cache = repository / RECORDS / 'listings'
    parent = ''
    for child in (*relative.strip('/').split('/'), file_name):
        if parent:
            index = cache / parent / 'index.html'
            assert index.is_file() and index.with_suffix('.json').is_file(), index
            assert child + ('/' if child != file_name else '') in listing(parent), child
        if child != file_name:
            parent += child + '/'
    receipt = json.loads(index.with_suffix('.json').read_bytes())
    return dict(path=str(index.relative_to(repository)), **receipt)


def download(path, address, deadline, metadata):
    """Resume only when the same strong entity tag and exact content range agree."""
    receipt = path.with_name(path.name + '.sidecar.json')
    partial = path.with_name(path.name + '.partial')
    checkpoint = path.with_name(path.name + '.transfer.json')
    if path.exists():
        assert receipt.is_file(), 'Original has no completed receipt'
        return json.loads(receipt.read_bytes())
    previous = json.loads(checkpoint.read_bytes()) if checkpoint.exists() else None
    offset = partial.stat().st_size if partial.exists() else 0
    headers = {'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity'}
    if offset:
        assert previous and previous['source_address'] == address
        if offset < previous['file_bytes']:
            tag = previous['etag']
            assert tag and tag.startswith('"') and tag.endswith('"'), 'Resume requires a strong ETag; partial retained'
            headers.update({'Range': f'bytes={offset}-', 'If-Range': tag})
    if not offset or offset != previous['file_bytes']:
        print('GET', address, 'offset', offset, flush=True)
        request = Request(address, headers=headers)
        with build_opener(DirectOnly()).open(request, timeout=WAIT_SECONDS) as response:
            content_length = int(response.headers['Content-Length'])
            assert content_length > 0 and response.headers.get('Content-Encoding', 'identity') == 'identity'
            if offset:
                expected = previous['file_bytes']
                assert response.status == 206, f'Resume returned HTTP {response.status}; partial retained'
                assert response.headers.get('ETag') == previous['etag'], 'Changed ETag; partial retained'
                assert response.headers.get('Content-Range') == f'bytes {offset}-{expected - 1}/{expected}'
                assert content_length == expected - offset
                transfer = previous
            else:
                assert response.status == 200
                assert 2 * content_length < PACKAGE_ALLOWANCE
                transfer = dict(**metadata, file_bytes=content_length, transfer_started_utc=stamp(),
                                etag=response.headers.get('ETag'), last_modified=response.headers.get('Last-Modified'),
                                content_type=response.headers.get('Content-Type'), http_segments=[])
            assert shutil.disk_usage(path.parent).free >= DISK_RESERVE + 2 * transfer['file_bytes'] - offset
            transfer['http_segments'].append(dict(status=response.status, offset=offset, content_length=content_length, started_utc=stamp()))
            save_json(checkpoint, transfer)
            last_log = time.monotonic()
            with partial.open('ab') as stream:
                while stream.tell() < transfer['file_bytes']:
                    if time.monotonic() >= deadline:
                        print('Paused at', stream.tell(), 'bytes', flush=True)
                        return None
                    block = response.read(min(CHUNK, transfer['file_bytes'] - stream.tell()))
                    if not block:
                        raise EOFError(f'Incomplete response at {stream.tell()} bytes')
                    stream.write(block)
                    if time.monotonic() - last_log >= PROGRESS_SECONDS:
                        print(path.name, stream.tell(), '/', transfer['file_bytes'], flush=True)
                        last_log = time.monotonic()
    else:
        transfer = previous
    assert partial.stat().st_size == transfer['file_bytes']
    assert transfer['file_bytes'] > 0
    with partial.open('rb') as stream:
        magic = stream.read(4)
    assert magic.startswith(b'PK\x03\x04' if path.name == TEMPLATE else b'\x1f\x8b\x08'), 'Response is not requested archive'
    result = dict(transfer, retrieved_utc=stamp(), sha256=file_hash(partial))
    save_json(receipt, result)
    partial.replace(path)
    return result


def metadata_for(repository, file_name, terms, rules):
    """Capture unchanged source and code provenance for this specific job."""
    relative = PATHS[file_name]
    address = BASE + relative + file_name
    evidence = verify_evidence(repository, relative, file_name)
    assert rules.can_fetch(USER_AGENT, address), address
    return dict(source_row=47, source_name='ACS 5-year county tables', source_address=address,
                request='GET; no query; conditional byte range only for a resumed transfer',
                file_name=file_name, release='2012–2016 ACS 5-Year Estimates', status_in_source='not stated',
                terms_file=terms, listing=evidence, native_geography='Multiple published ACS geographies, including counties and Puerto Rico',
                native_time_step='five-year estimate', coverage_start='2012-01-01', coverage_end='2016-12-31',
                snapshot=LABEL, collector=dict(path=SCRIPT, base_commit=BASE_HEAD, commit=None,
                                               executed_script_sha256=file_hash(Path(__file__))),
                manual_steps='none', notes='United States Census Bureau, American Community Survey five-year Summary File; sequence-based distribution.',
                publication_status='staged only')


def configure(repository):
    """Load the existing approved collector helpers without writing a bytecode cache."""
    global BASE, listing, CHUNK, PART_BYTES, RELEASE_ROOT, POLICY, notices, file_hash, USER_AGENT, DirectOnly
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(repository / 'collectors'))
    from acs_edition_inventory import BASE, listing
    from acs_summary_file import CHUNK, PART_BYTES, RELEASE_ROOT, POLICY, notices, file_hash
    from census_gazetteer import USER_AGENT, DirectOnly, ROOT
    assert ROOT == repository


def main():
    """Transfer only the named originals, resuming any retained partial safely."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repository', type=Path)
    parser.add_argument('workspace', type=Path)
    parser.add_argument('--seconds', type=int, required=True)
    parser.add_argument('--name', choices=PATHS, required=True)
    args = parser.parse_args()
    repository = args.repository.resolve(strict=True)
    workspace = args.workspace.resolve(strict=True)
    assert workspace == Path.cwd() and not workspace.is_relative_to(repository)
    configure(repository)
    destination = workspace / 'staging' / LABEL / SOURCE / str(YEAR)
    destination.mkdir(parents=True, exist_ok=True)
    assert destination.resolve() == destination
    path = destination / args.name
    rules = RobotFileParser()
    rules.parse((POLICY / 'files-robots.txt').read_text().splitlines())
    notice_records = notices()
    metadata = metadata_for(repository, args.name, notice_records, rules)
    failure = path.with_name(path.name + '.failure.json')
    with (destination / '.acs2016.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            result = download(path, metadata['source_address'], time.monotonic() + args.seconds, metadata)
        except Exception as error:
            details = dict(source_address=metadata['source_address'], attempted_utc=stamp(),
                           error_type=type(error).__name__, error=str(error))
            if isinstance(error, HTTPError):
                details['http_status'] = error.code
                details['response_headers'] = {name: error.headers[name] for name in ('Content-Length', 'Content-Type', 'Retry-After') if name in error.headers}
            save_json(failure, details)
            raise
    if result is not None:
        print('Original staged:', result['file_name'], result['file_bytes'], result['sha256'], flush=True)
    return 0 if result is not None else 75


if __name__ == '__main__':
    sys.exit(main())
