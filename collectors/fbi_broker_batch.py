#!/usr/bin/env python3
"""Stage selected whole FBI archives privately under Q-040; never emit signed queries."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser
import zipfile

BROKER_HOST = 'cde.ucr.cjis.gov'
DESTINATION_HOST = 'cde-prd-data.s3.us-gov-east-1.amazonaws.com'
BROKER_PATH = '/LATEST/s3/signedurl'
INVENTORY = Path('collection_records/fbi-crime/selector-inventory/inventory.json')
FINDINGS = INVENTORY.with_name('FINDINGS.md')
ARREST_HELP_KEY = 'master_files/asr/asr-help.zip'
SELECTOR_BUNDLE = Path('access_test/row_46/research_20261203T022819Z-35c5d659_26c5d9302160/pages-js.body')
RULING = Path('QUESTIONS.md')
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
CITE = 'Federal Bureau of Investigation, Uniform Crime Reporting Program, Crime Data Explorer'
QUERY_LABEL = '[WITHHELD SIGNED QUERY]'
ZIP_ROOT = Path('originals')
RECEIPT_ROOT = Path('receipts')
ROBOTS_PATH = '/robots.txt'
NETWORK_TIMEOUT = 25
FLOOR_PACING_SECONDS = 5
MAX_BROKER_BYTES = 32_768
MAX_ROBOTS_BYTES = 512_000
STREAM_CHUNK = 1024 * 1024
DISK_RESERVE = 5_000_000_000
MAX_BATCH_OBJECTS = 8
DEFAULT_BATCH_BYTES = 250_000_000
GIT_RECOMMENDED_LIMIT = 50_000_000
GIT_BLOCKING_LIMIT = 100_000_000
YEAR_RANGE = range(2017, 2026)
SAFE_HEADERS = {'Content-Length': r'[0-9]{1,15}', 'Content-Range': r'bytes 0-0/[0-9]{1,15}',
                'Last-Modified': r'[A-Za-z]{3}, [0-9]{2} [A-Za-z]{3} [0-9]{4} [0-9:]{8} GMT',
                'Content-Type': r'[A-Za-z0-9.+-]+/[A-Za-z0-9.+-]+(?:; charset=[A-Za-z0-9-]+)?',
                'Content-Encoding': r'identity', 'Retry-After': r'[0-9]{1,10}'}
SECRET_MARKERS = re.compile(rb'(?i)(?:X-Amz-(?:Signature|Credential|Security-Token)\s*[=:%]|AWSAccessKeyId=|[?&](?:Signature|api_key|apiKey)=|sk\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+|(?:AKIA|ASIA)[0-9A-Z]{16})')


class CollectionStop(Exception):
    """A controlled failure with an explicit nonsecret reason code."""


class NoRedirect(HTTPRedirectHandler):
    """Refuse all redirects; never forward a signed URL to another destination."""

    def redirect_request(self, request, response, code, message, headers, destination):
        """Leave all HTTP redirects unhandled."""
        return None


def require(condition, reason):
    """Raise a static reason rather than include response or request content."""
    if not condition:
        raise CollectionStop(reason)


def utc_time():
    """Return the current UTC timestamp."""
    return datetime.now(timezone.utc).isoformat()


def save_record(path, fields):
    """Atomically record only explicitly prepared public metadata."""
    payload = (json.dumps(fields, sort_keys=True, indent=2) + '\n').encode()
    require(not SECRET_MARKERS.search(payload), 'metadata_credential_scan_failed')
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = path.with_suffix('.part')
    temporary.write_bytes(payload)
    temporary.replace(path)


class Transport:
    """Pace requests and suppress redirection, response bodies and exception detail."""

    def __init__(self):
        """Initialize one no-redirect opener and independent host scheduling."""
        self.opener = build_opener(NoRedirect())
        self.last_request = {}
        self.delays = {}

    def get(self, address, event, *, ranged=False, broker=False):
        """Return a response while copying only narrowly formatted receipt headers."""
        host = urlsplit(address).hostname
        delay = self.delays.get(host, FLOOR_PACING_SECONDS)
        time.sleep(max(0, self.last_request.get(host, 0) + delay - time.monotonic()))
        self.last_request[host] = time.monotonic()
        event['request_start_utc'] = utc_time()
        headers = {'User-Agent': AGENT, 'Accept-Encoding': 'identity'}
        if ranged:
            headers['Range'] = 'bytes=0-0'
        if broker:
            headers['Cache-Control'] = 'no-cache'
        request = Request(address, headers=headers, method='GET')
        try:
            response = self.opener.open(request, timeout=NETWORK_TIMEOUT)
        except HTTPError as error_response:
            response = error_response
        event['http_status'] = response.code
        event['headers'] = {}
        for name, pattern in SAFE_HEADERS.items():
            value = response.headers.get(name, '')
            if re.fullmatch(pattern, value):
                event['headers'][name] = value
        return response


def safe_error(error):
    """Never serialize HTTP errors, URLs, tracebacks, headers or exception arguments."""
    if type(error) is CollectionStop:
        return error.args[0]
    return type(error).__name__


def check_robots(transport, host, actions):
    """Check exact upcoming paths against the current unsigned robots address."""
    address = f'https://{host}{ROBOTS_PATH}'
    receipt = {'public_address': address, 'method': 'GET', 'user_agent': AGENT,
               'rules_authority': 'Q-002', 'checked_paths': actions}
    try:
        with transport.get(address, receipt) as response:
            status = response.code
            require(status == 200 or 400 <= status < 500, 'robots_response_blocks_host')
            body = response.read(MAX_ROBOTS_BYTES + 1)
        require(len(body) <= MAX_ROBOTS_BYTES, 'robots_body_over_limit')
        receipt.update(response_bytes=len(body), response_sha256=hashlib.sha256(body).hexdigest())
        require(not SECRET_MARKERS.search(body), 'robots_body_credential_scan_failed')
        if status == 200:
            # Python's basic parser does not implement all RFC 9309 matching.
            # Fail closed for nontrivial files instead of guessing permissions.
            parser = RobotFileParser()
            parser.parse(body.decode('utf-8-sig').splitlines())
            directives = re.findall(r'(?im)^\s*(?:allow|disallow)\s*:\s*(.*?)\s*(?:#.*)?$', body.decode('utf-8-sig'))
            require(not any(directives), 'robots_rules_need_rfc9309_review')
            require(all(parser.can_fetch(AGENT, f'https://{host}{path}') for path in actions), 'robots_disallows_request')
            delay = parser.crawl_delay(AGENT)
            rate = parser.request_rate(AGENT)
            transport.delays[host] = max(FLOOR_PACING_SECONDS, delay or 0, rate.seconds / rate.requests if rate else 0)
        receipt['result'] = 'no_robots_rule_for_checked_paths'
        body_path = RECEIPT_ROOT / f'{host}-robots.body'
        body_path.write_bytes(body)
    except Exception as error:
        receipt['error'] = safe_error(error)
        raise
    finally:
        save_record(RECEIPT_ROOT / f'{host}-robots.json', receipt)


def load_choices(repository, requested, arrest_help):
    """Constrain all URL paths and reporting years to the saved approved inventory."""
    ruling_text = (repository / RULING).read_text()
    require('## Q-040 (ruled)' in ruling_text and 'Keep signed queries in memory only.' in ruling_text, 'q040_not_confirmed')
    raw = (repository / INVENTORY).read_bytes()
    inventory = json.loads(raw)
    items = inventory['in_period_choices']
    index = {item['object_key']: item for item in items}
    require(len(items) == len(index) == 437, 'bad_inventory_count')
    if arrest_help:
        require(not requested, 'help_document_must_be_separate_batch')
        bundle = (repository / SELECTOR_BUNDLE).read_bytes()
        require(b'this.curMasterFile.id+"-help.zip"' in bundle, 'missing_official_help_selector')
        item = {'object_key': ARREST_HELP_KEY, 'original_filename': Path(ARREST_HELP_KEY).name,
                'product': 'arrest_master_file_publisher_documentation_not_observations',
                'unsigned_broker_request': f'https://{BROKER_HOST}{BROKER_PATH}?' + urlencode({'key': ARREST_HELP_KEY}),
                'official_selector_bundle': str(SELECTOR_BUNDLE),
                'official_selector_bundle_sha256': hashlib.sha256(bundle).hexdigest()}
        return [item], hashlib.sha256(raw).hexdigest()
    require(0 < len(requested) <= MAX_BATCH_OBJECTS and len(requested) == len(set(requested)), 'batch_count_or_duplicate')
    require(all(key in index for key in requested), 'key_not_in_approved_inventory')
    for key in requested:
        item = index[key]
        year = item['reporting_year_selector_label']
        jurisdiction = item['jurisdiction']
        require(year in YEAR_RANGE, 'reporting_year_outside_scope')
        if jurisdiction is None:
            expected = f'master_files/asr/asr-{year}.zip'
            require(item['product'] == 'national_arrest_master_file', 'unexpected_inventory_product')
        else:
            require(re.fullmatch(r'[A-Z]{2}', jurisdiction), 'bad_jurisdiction')
            expected = f'nibrs/incident/{year}/{jurisdiction}-{year}.zip'
            require(item['product'] == 'jurisdiction_nibrs_incident_archive', 'unexpected_inventory_product')
        address = f'https://{BROKER_HOST}{BROKER_PATH}?' + urlencode({'key': expected})
        require(key == expected and item['unsigned_broker_request'] == address, 'inventory_path_mismatch')
        require(item['original_filename'] == Path(expected).name, 'inventory_filename_mismatch')
    return [index[key] for key in requested], hashlib.sha256(raw).hexdigest()


def get_signed_link(transport, item, stage):
    """Return a temporary URL in memory after exact host and object validation."""
    key = item['object_key']
    address = item['unsigned_broker_request']
    event = {'method': 'GET', 'unsigned_broker_request': address, 'signed_query': QUERY_LABEL}
    try:
        with transport.get(address, event, broker=True) as response:
            require(response.code == 200, 'broker_non_200')
            body = response.read(MAX_BROKER_BYTES + 1)
        require(len(body) <= MAX_BROKER_BYTES, 'broker_body_over_limit')
        payload = json.loads(body)
        require(type(payload) is dict and list(payload) == [key], 'broker_response_shape_mismatch')
        link = payload[key]
        require(type(link) is str and link.isascii() and not re.search(r'\s', link), 'unexpected_link_format')
        parsed = urlsplit(link)
        require(parsed.scheme == 'https' and parsed.netloc == DESTINATION_HOST, 'signed_host_not_approved')
        require(parsed.path == '/' + key and parsed.query and not parsed.fragment, 'signed_object_path_mismatch')
        require(link.startswith(f'https://{DESTINATION_HOST}/{key}?'), 'unexpected_link_structure')
        event.update(destination_host=DESTINATION_HOST, destination_path='/' + key)
        return link
    except Exception as error:
        event['error'] = safe_error(error)
        raise
    finally:
        save_record(stage / 'broker.json', event)


def destination_get(transport, link, stage, key, *, range_only=False, expected_size=None, target=None):
    """Size or stream a ZIP; read no storage error body and keep headers allowlisted."""
    event = {'method': 'GET', 'destination_host': DESTINATION_HOST, 'destination_path': '/' + key,
             'signed_query': QUERY_LABEL}
    receipt_path = stage / ('size.json' if range_only else 'transfer.json')
    if range_only:
        event['request_range'] = 'bytes=0-0'
    try:
        with transport.get(link, event, ranged=range_only) as response:
            require(response.headers.get('Content-Encoding', 'identity') == 'identity', 'unexpected_storage_content_encoding')
            headers = event['headers']
            if range_only:
                match = re.fullmatch(SAFE_HEADERS['Content-Range'], headers.get('Content-Range', ''))
                require(response.code == 206 and match and headers.get('Content-Length') == '1', 'storage_range_status_or_headers')
                size = int(match.group().split('/')[-1])
                require(size > 0, 'invalid_storage_size')
                event['object_bytes'] = size
                return size
            require(response.code == 200, 'storage_download_non_200')
            require(headers.get('Content-Length') == str(expected_size), 'storage_download_size_mismatch')
            require(not response.headers.get('Content-Range'), 'unexpected_partial_storage_response')
            require(shutil.disk_usage(target.parent).free >= DISK_RESERVE + expected_size, 'workspace_disk_reserve')
            digest = hashlib.sha256()
            written = 0
            with target.open('xb') as output:
                while True:
                    chunk = response.read(STREAM_CHUNK)
                    if not chunk:
                        break
                    if written == 0:
                        require(chunk.startswith(b'PK\x03\x04'), 'response_not_zip')
                    written += len(chunk)
                    require(written <= expected_size, 'oversized_storage_transfer')
                    digest.update(chunk)
                    output.write(chunk)
            require(written == expected_size == target.stat().st_size, 'incomplete_storage_transfer')
            event.update(completed_utc=utc_time(), bytes=written, sha256=digest.hexdigest())
            return event
    except Exception as error:
        event['error'] = safe_error(error)
        raise
    finally:
        save_record(receipt_path, event)


def validate_zip(path):
    """Stream every member to check CRC and scan for credential markers without extraction."""
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        require(bool(members) and len({member.filename for member in members}) == len(members), 'empty_or_duplicate_zip_members')
        for member in members:
            with archive.open(member) as source:
                tail = b''
                while True:
                    block = source.read(STREAM_CHUNK)
                    if not block:
                        break
                    combined = tail + block
                    require(not SECRET_MARKERS.search(combined), 'zip_member_credential_pattern')
                    tail = combined[-512:]
        return {'members_crc_verified': len(members), 'uncompressed_bytes': sum(member.file_size for member in members),
                'member_credential_pattern_scan': 'passed'}


def execute_object(transport, item, inventory_hash, byte_budget):
    """Stage one file and a sidecar before another original starts."""
    key = item['object_key']
    stage = RECEIPT_ROOT / Path(key).with_suffix('')
    stage.mkdir(parents=True, mode=0o700, exist_ok=False)
    final = ZIP_ROOT / key
    final.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    temporary = final.with_suffix('.partial')
    try:
        require(not final.exists() and not temporary.exists(), 'workspace_output_exists')
        link = get_signed_link(transport, item, stage)
        size = destination_get(transport, link, stage, key, range_only=True)
        require(size <= byte_budget, 'object_exceeds_remaining_batch_byte_cap')
        transfer = destination_get(transport, link, stage, key, expected_size=size, target=temporary)
        del link
        zip_checks = validate_zip(temporary)
        temporary.rename(final)
        sidecar = dict(item)
        sidecar.update(zip_checks, authority='Q-040', storage_state='private_staged_not_published',
                       size_bytes=size, path=str(final), sha256=transfer['sha256'], citation=CITE,
                       source_terms_record=str(FINDINGS), inventory_sha256=inventory_hash,
                       destination_host=DESTINATION_HOST, destination_path='/' + key, signed_query=QUERY_LABEL,
                       storage_last_modified_not_release=transfer['headers'].get('Last-Modified'),
                       publisher_retrieval_start_utc=transfer['request_start_utc'],
                       publisher_retrieval_complete_utc=transfer['completed_utc'],
                       native_validation='pending', release_date_is_not_storage_last_modified=True)
        save_record(final.with_suffix('.json'), sidecar)
        return sidecar
    except Exception as error:
        save_record(stage / 'failure.json', {'object_key': key, 'utc': utc_time(), 'error': safe_error(error)})
        raise


def main():
    """Run a bounded foreground batch from a fresh private workspace."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repository', type=Path)
    parser.add_argument('object_keys', nargs='*')
    parser.add_argument('--arrest-help', action='store_true', help='collect only the official arrest layout companion')
    parser.add_argument('--max-bytes', type=int, default=DEFAULT_BATCH_BYTES)
    arguments = parser.parse_args()
    require(not Path.cwd().is_relative_to(arguments.repository.resolve()), 'workspace_inside_repository')
    require(arguments.max_bytes > 0, 'invalid_batch_byte_cap')
    require(not RECEIPT_ROOT.exists() and not ZIP_ROOT.exists(), 'use_fresh_private_batch_directory')
    items, inventory_hash = load_choices(arguments.repository, arguments.object_keys, arguments.arrest_help)
    RECEIPT_ROOT.mkdir(mode=0o700)
    batch = {'inventory': str(INVENTORY), 'inventory_sha256': inventory_hash,
             'selected_keys': [item['object_key'] for item in items], 'max_bytes': arguments.max_bytes,
             'disk_reserve_bytes': DISK_RESERVE, 'free_bytes_at_start': shutil.disk_usage(Path.cwd()).free,
             'staged_not_published': [], 'failures': []}
    transport = Transport()
    try:
        check_robots(transport, BROKER_HOST, [BROKER_PATH])
        check_robots(transport, DESTINATION_HOST, ['/' + item['object_key'] for item in items])
        for item in items:
            key = item['object_key']
            try:
                used = sum(entry['size_bytes'] for entry in batch['staged_not_published'])
                sidecar = execute_object(transport, item, inventory_hash, arguments.max_bytes - used)
                batch['staged_not_published'].append(sidecar)
                print('Staged:', key, sidecar['size_bytes'], flush=True)
            except Exception as error:
                batch['failures'].append({'object_key': key, 'error': safe_error(error)})
                print('Stopped object:', key, safe_error(error), flush=True)
                break  # Do not continue after any unexpected response.
    except Exception as error:
        batch['failures'].append({'error': safe_error(error)})
    finally:
        sizes = [entry['size_bytes'] for entry in batch['staged_not_published']]
        batch.update(free_bytes_at_end=shutil.disk_usage(Path.cwd()).free, staged_bytes=sum(sizes),
                     max_staged_object_bytes=max(sizes, default=0),
                     staged_count_over_git_warning=sum(size >= GIT_RECOMMENDED_LIMIT for size in sizes),
                     staged_count_over_git_limit=sum(size >= GIT_BLOCKING_LIMIT for size in sizes))
        save_record(Path('batch.json'), batch)
    return 1 if batch['failures'] else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except BaseException as error:
        if type(error) is SystemExit:
            raise
        print('Collector stopped:', safe_error(error), file=sys.stderr)
        sys.exit(1)
