#!/usr/bin/env python3
"""Collect a whole publisher Form 477 export into one private work directory."""
import argparse
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import http.client
from itertools import islice
import json
from pathlib import Path
import re
import shutil
import sys
import subprocess
import time
import urllib.error
import urllib.request

HOST = 'https://opendata.fcc.gov'
WORKSPACE = Path.cwd().resolve()
CAP_BYTES = 6_000_000_000
RESERVE_BYTES = 5_000_000_000
BUFFER_BYTES = 1024 * 1024
ROOT = Path(__file__).resolve().parents[1]
INVENTORY = ROOT / 'collection_records/fcc-form477/2017-06/inventory.json'
METADATA_MARGIN_BYTES = 2_000_000
SOCKET_SECONDS = 55
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
NAME = 'FCC broadband data'
SNAPSHOT_PATTERN = r'[A-Za-z0-9][A-Za-z0-9_.-]*'
MONTH_PATTERN = r'[0-9]{4}-(?:0[1-9]|1[0-2])'
RECEIPT_HEADERS = ('Content-Type', 'Content-Encoding', 'Content-Length',
                   'Content-Disposition', 'Last-Modified', 'ETag', 'Retry-After')
IDENTIFIER = re.compile(r'[0-9]{15}\Z')
STATE = re.compile(r'[A-Z]{2}\Z')
NUMBER = re.compile(r'(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?\Z')
FCC_FRN = re.compile(r'[0-9]{10}\Z')


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Do not follow redirects to routes whose rules have not been reviewed."""

    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def utc_now():
    """Return a timezone-qualified timestamp for a receipt."""
    return datetime.now(timezone.utc).isoformat()


def write_json(path, value):
    """Replace a receipt atomically inside the workspace."""
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    temporary.replace(path)


def hash_file(path):
    """Calculate the digest without loading the file into memory."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def transfer(release, directory, limit):
    """Stream until EOF with a disk reserve, a size cap and a socket idle timeout."""
    identifier = release['id']
    address = release['bulk_csv']
    expected_address = f'{HOST}/api/v3/views/{identifier}/export.csv?accessType=DOWNLOAD'
    if address != expected_address or not re.fullmatch(r'[a-z0-9]{4}-[a-z0-9]{4}', identifier):
        raise ValueError('Address does not match the reviewed historical FCC catalog route')
    attempt = directory / 'transfer.json'
    if attempt.exists():
        raise ValueError(f'Existing attempt: review {attempt}; do not repeat an unchanged request')
    temporary = directory / f'{identifier}.part'
    headers = {'Accept-Encoding': 'gzip', 'Accept': 'text/csv', 'User-Agent': USER_AGENT}
    request = urllib.request.Request(address, headers=headers, method='GET')
    receipt = {'address': address, 'request_headers': headers, 'method': 'GET',
               'started_utc': utc_now(), 'status': 'started', 'bytes': 0,
               'total_time_limit': 'none in collector', 'socket_idle_seconds': SOCKET_SECONDS, 'payload_limit_bytes': limit,
               'collector_sha256': hash_file(Path(__file__))}
    digest = hashlib.sha256()
    write_json(attempt, receipt)
    started = time.monotonic()
    last_progress = started
    try:
        opener = urllib.request.build_opener(NoRedirect())
        with opener.open(request, timeout=SOCKET_SECONDS) as response:
            receipt['http_status'] = response.status
            receipt['headers'] = {key: response.headers[key] for key in RECEIPT_HEADERS
                                  if key in response.headers}
            write_json(attempt, receipt)
            if response.status != 200 or response.headers.get_content_type() != 'text/csv':
                raise ValueError('Expected HTTP 200 and text/csv')
            encoding = response.headers.get('Content-Encoding', 'identity').lower()
            if encoding not in {'gzip', 'identity'}:
                raise ValueError(f'Unrecognized Content-Encoding: {encoding}')
            advertised = response.headers.get('Content-Length')
            if advertised is not None and not 0 < int(advertised) <= limit:
                raise ValueError(f'Invalid or over-cap Content-Length: {advertised}')
            with temporary.open('xb') as output:
                while chunk := response.read(BUFFER_BYTES):
                    if receipt['bytes'] + len(chunk) > limit:
                        raise ValueError('Staging cap reached; no complete original')
                    if shutil.disk_usage(directory).free - len(chunk) < RESERVE_BYTES:
                        raise ValueError('Mounted volume free-space reserve reached')
                    output.write(chunk)
                    digest.update(chunk)
                    receipt['bytes'] += len(chunk)
                    now = time.monotonic()
                    if now - last_progress >= 15:
                        last_progress = now
                        write_json(attempt, receipt)
                        print(f'{identifier}: {receipt["bytes"]:,} bytes in {now - started:.0f}s', flush=True)
            if not receipt['bytes'] or (advertised is not None and receipt['bytes'] != int(advertised)):
                raise ValueError('Empty or truncated response')
            name = f'{identifier}.csv.gz' if encoding == 'gzip' else f'{identifier}.csv'
            temporary.rename(directory / name)
            receipt.update(status='downloaded_unverified', content_encoding=encoding, file_name=name)
    except urllib.error.HTTPError as error:
        receipt['http_status'] = error.code
        receipt['headers'] = {key: error.headers[key] for key in RECEIPT_HEADERS if key in error.headers}
        # A denial is evidence of failure, not an instruction or a dataset.
        try:
            body = error.read(64 * 1024 + 1)
            if len(body) <= 64 * 1024:
                (directory / 'http-error.body.private').write_bytes(body)
                receipt['private_error_body_bytes'] = len(body)
                receipt['private_error_body_sha256'] = hashlib.sha256(body).hexdigest()
        except (TimeoutError, OSError) as body_error:
            receipt['error_body_read'] = type(body_error).__name__
        receipt.update(status='failed', error=f'HTTP {error.code}')
        raise RuntimeError(f'FCC export returned HTTP {error.code}') from None
    except (ValueError, OSError, EOFError, http.client.HTTPException) as error:
        reason = str(error) if isinstance(error, (ValueError, TimeoutError)) else type(error).__name__
        receipt.update(status='failed', error=reason)
        raise RuntimeError(f'FCC export failed: {reason}') from None
    finally:
        receipt['ended_utc'] = utc_now()
        receipt['sha256_of_saved_payload_bytes'] = digest.hexdigest()
        if temporary.exists():
            receipt['partial_file'] = temporary.name
        write_json(attempt, receipt)
    return receipt


def profile_csv(path, release, receipt, prefix_records=None):
    """Stream the saved CSV without ever writing an extracted copy or changing identifiers."""
    opener = gzip.open if receipt['content_encoding'] == 'gzip' else open
    counts = {'rows': 0, 'leading_zero_block_rows': 0, 'malformed_block_rows': 0,
              'malformed_state_rows': 0, 'state_rows': {}, 'state_to_fips_prefixes': {},
              'malformed_frn_rows': 0, 'leading_zero_frn_rows': 0, 'technology_rows': {},
              'blank_cells': {}, 'comma_grouped_speed_cells': {}, 'non_decimal_speed_cells': {},
              'non_binary_indicator_cells': {}}
    county_prefixes = set()
    started = time.monotonic()
    last_progress = started
    with opener(path, 'rt', encoding='utf-8-sig', newline='') as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader)
        if header == release['column_labels'] or header == release['column_ids']:
            column_ids = release['column_ids']
        else:
            raise ValueError(f'Unexpected CSV header relative to FCC profile for {release["id"]}')
        counts['header'] = header
        blanks = [0] * len(header)
        block_index = column_ids.index('blockcode')
        state_index = column_ids.index('stateabbr')
        frn_index = column_ids.index('frn')
        tech_index = column_ids.index('techcode')
        speed_indices = [column_ids.index(name) for name in ('maxaddown', 'maxadup', 'maxcirdown', 'maxcirup')
                         if name in column_ids]
        flag_indices = [column_ids.index(name) for name in ('consumer', 'business') if name in column_ids]
        records = reader if prefix_records is None else islice(reader, prefix_records)
        for row in records:
            counts['rows'] += 1
            if len(row) != len(header):
                raise ValueError(f'Unexpected width at record {counts["rows"]}')
            for index, cell in enumerate(row):
                if cell == '':
                    blanks[index] += 1
            block = row[block_index]
            state = row[state_index]
            frn = row[frn_index]
            technology = row[tech_index]
            if not FCC_FRN.fullmatch(frn):
                counts['malformed_frn_rows'] += 1
            elif frn.startswith('0'):
                counts['leading_zero_frn_rows'] += 1
            if technology.isascii() and technology.isdigit() and len(technology) <= 2:
                counts['technology_rows'][technology] = counts['technology_rows'].get(technology, 0) + 1
            if not IDENTIFIER.fullmatch(block):
                counts['malformed_block_rows'] += 1
            else:
                if block.startswith('0'):
                    counts['leading_zero_block_rows'] += 1
                county_prefixes.add(block[:5])
                counts['state_to_fips_prefixes'].setdefault(state, set()).add(block[:2])
            if not STATE.fullmatch(state):
                counts['malformed_state_rows'] += 1
            else:
                counts['state_rows'][state] = counts['state_rows'].get(state, 0) + 1
            for index in speed_indices:
                cell = row[index]
                name = column_ids[index]
                if cell and not NUMBER.fullmatch(cell):
                    counts['non_decimal_speed_cells'][name] = counts['non_decimal_speed_cells'].get(name, 0) + 1
                elif ',' in cell:
                    counts['comma_grouped_speed_cells'][name] = counts['comma_grouped_speed_cells'].get(name, 0) + 1
            for index in flag_indices:
                cell = row[index]
                if cell and cell not in {'0', '1'}:
                    name = column_ids[index]
                    counts['non_binary_indicator_cells'][name] = counts['non_binary_indicator_cells'].get(name, 0) + 1
            if counts['rows'] % 100_000 == 0:
                now = time.monotonic()
                if now - last_progress >= 15:
                    last_progress = now
                    print(f'{counts["rows"]:,} records read in {now - started:.0f}s', flush=True)
    counts['blank_cells'] = dict(zip(column_ids, blanks, strict=True))
    counts['distinct_county_prefixes'] = len(county_prefixes)
    counts['state_to_fips_prefixes'] = {state: sorted(prefixes) for state, prefixes in
                                       counts['state_to_fips_prefixes'].items() if STATE.fullmatch(state)}
    counts['complete_export_profile'] = prefix_records is None
    counts['suppression'] = 'No marker documented; blank fields counted without interpretation'
    counts['expected_cached_rows'] = release['cached_rows']
    counts['period_reference_date'] = release['observation_date']
    counts['period_source'] = 'FCC catalog and profile title; no per-record date inferred'
    counts['observation_geography'] = 'Provider/technology claims at the reported census-block level'
    counts['matched_cached_rows'] = counts['rows'] == release['cached_rows']
    return counts


def sidecar_decoded_digest(path, receipt):
    """Hash the exact decoded CSV bytes without creating a disk copy."""
    if receipt['content_encoding'] == 'identity':
        return {'sha256': receipt['sha256_of_saved_payload_bytes'], 'bytes': receipt['bytes']}
    digest = hashlib.sha256()
    decoded_size = 0
    with gzip.open(path, 'rb') as stream:
        while chunk := stream.read(BUFFER_BYTES):
            digest.update(chunk)
            decoded_size += len(chunk)
    return {'sha256': digest.hexdigest(), 'bytes': decoded_size}


def main():
    """Run exactly one reviewed release, or verify saved bytes locally without contacting FCC."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    parser.add_argument('--release', default='9r8r-g7ut')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--verify-only', action='store_true')
    mode.add_argument('--profile-prefix-records', type=int)
    mode.add_argument('--preflight-only', action='store_true')
    parser.add_argument('--download-only', action='store_true')
    args = parser.parse_args()
    if args.profile_prefix_records is not None and args.profile_prefix_records <= 0:
        parser.error('Prefix record limit must be positive')
    if args.download_only and (args.verify_only or args.profile_prefix_records is not None):
        parser.error('Download-only cannot be combined with local verification')
    if not re.fullmatch(SNAPSHOT_PATTERN, args.snapshot) or not re.fullmatch(MONTH_PATTERN, args.end_month):
        parser.error('Expected a safe snapshot label and an end month YYYY-MM')
    inventory = json.loads(INVENTORY.read_text(encoding='utf-8'))
    matches = [release for release in inventory['releases'] if release['id'] == args.release]
    if len(matches) != 1 or not matches[0]['eligible_for_pass']:
        parser.error('Release has not been selected for this bounded collection pass')
    release = matches[0]
    if release['observation_date'][:7] > args.end_month:
        parser.error('Release is later than snapshot end month')
    for notice in inventory['terms']:
        if hash_file(ROOT / notice['path']) != notice['sha256']:
            raise ValueError('Saved FCC notice hash mismatch')
    if args.preflight_only:
        print(release['title'], release['cached_rows'], 'catalog rows; saved notices verified; no request')
        return
    if WORKSPACE.is_relative_to(ROOT):
        parser.error('Use a private workspace outside the checkout')
    directory = WORKSPACE / 'originals' / args.snapshot / release['id']
    if any(path.is_symlink() for path in (directory, directory.parent, directory.parent.parent)):
        parser.error('Output directories must not be symlinks')
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    if args.verify_only or args.profile_prefix_records is not None:
        receipt = json.loads((directory / 'transfer.json').read_text(encoding='utf-8'))
    else:
        used = sum(path.stat().st_size for path in WORKSPACE.rglob('*') if path.is_file())
        limit = min(CAP_BYTES - used, shutil.disk_usage(directory).free - RESERVE_BYTES)
        limit -= METADATA_MARGIN_BYTES
        if limit <= 0:
            raise ValueError('Insufficient remaining workspace capacity or free-space reserve')
        receipt = transfer(release, directory, limit)
        if args.download_only:
            return
    if args.profile_prefix_records is not None:
        if receipt['status'] != 'failed' or not receipt.get('partial_file'):
            raise ValueError('No recorded partial payload')
        path = directory / receipt['partial_file']
        if path.stat().st_size != receipt['bytes'] or hash_file(path) != receipt['sha256_of_saved_payload_bytes']:
            raise ValueError('Partial payload size or SHA-256 does not match the transfer receipt')
        receipt['content_encoding'] = receipt['headers'].get('Content-Encoding', 'identity').lower()
        counts = profile_csv(path, release, receipt, args.profile_prefix_records)
        counts['partial_payload_sha256'] = receipt['sha256_of_saved_payload_bytes']
        counts['request_outcome'] = receipt['status']
        write_json(directory / 'partial-prefix-profile.json', counts)
        return
    if receipt['status'] != 'downloaded_unverified':
        raise ValueError('No completed payload available to verify')
    path = directory / receipt['file_name']
    if path.stat().st_size != receipt['bytes'] or hash_file(path) != receipt['sha256_of_saved_payload_bytes']:
        raise ValueError('Saved payload failed the byte count or SHA-256 check')
    counts = profile_csv(path, release, receipt)
    write_json(directory / 'profile.json', counts)
    if (not counts['matched_cached_rows'] or counts['malformed_block_rows']
            or counts['malformed_state_rows'] or counts['malformed_frn_rows']):
        raise ValueError('Profile did not match the FCC cached row count or identifier expectations')
    if counts['non_decimal_speed_cells'] or counts['non_binary_indicator_cells']:
        raise ValueError('Review unexpected published speed or service tokens before registration')
    # For an HTTP content coding, record the checksum of the decoded CSV without staging it.
    decoded_digest = sidecar_decoded_digest(path, receipt)
    collector_digest = hash_file(Path(__file__))
    sidecar = {'source_row': 50, 'source_name': NAME, 'source_address': receipt['address'],
               'request': {'method': 'GET', 'query': {'accessType': 'DOWNLOAD'}, 'headers': receipt['request_headers']},
               'retrieved_utc': receipt['ended_utc'], 'sha256': receipt['sha256_of_saved_payload_bytes'],
               'file_name': path.name, 'file_bytes': receipt['bytes'], 'release': release['title'],
               'decoded_csv': decoded_digest,
               'status_in_source': 'Not marked provisional or final in reviewed profile',
               'terms_file': inventory['terms'], 'native_geography': '2010 Census block',
               'native_time_step': 'Semiannual point-in-time reference date',
               'coverage_start': release['observation_date'], 'coverage_end': release['observation_date'],
               'collector': {'name': Path(__file__).name, 'code_sha256': collector_digest,
                             'repository_evidence_commit': inventory['evidence_commit'], 'collector_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                             'transfer_code_sha256': receipt.get('collector_sha256')},
               'snapshot': args.snapshot, 'manual_steps': 'none', 'notes': {
                   'catalog_issue_date': release['catalog_issue_date'], 'content_encoding': receipt['content_encoding'],
                   'storage': 'Private staged publisher response, not published',
                   'representation': 'HTTP entity as served, before Content-Encoding decoding',
                   'attribution': inventory['attribution'], 'coverage_profile': 'profile.json'}}
    sidecar_path = path.with_name(path.name + '.sidecar.json')
    write_json(sidecar_path, sidecar)
    manifest = {'source_row': 50, 'snapshot': args.snapshot, 'end_month': args.end_month,
                'state': 'partially collected; private pilot release only',
                'files': [{'path': path.name, 'sha256': sidecar['sha256'], 'bytes': sidecar['file_bytes'],
                           'sidecar': sidecar_path.name, 'sidecar_sha256': hash_file(sidecar_path)}]}
    write_json(directory / 'manifest.json', manifest)


if __name__ == '__main__':
    main()
