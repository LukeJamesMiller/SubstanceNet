#!/usr/bin/env python3
"""Verify the saved Q-042 replay offline. Do not compare release values."""
import argparse
import base64
from calendar import monthrange
from collections import Counter, defaultdict
import csv
from datetime import date, datetime, timezone
from decimal import Decimal
from email.utils import parsedate_to_datetime
import gzip
import hashlib
import io
import json
from pathlib import Path
import re

WORKSPACE = Path(__file__).resolve().parent
RECEIPTS = WORKSPACE / 'receipts'
BASE_HEAD = '2247e840922d2209ccd45ed954e0df3979a7fdb9'
CAPTURE = '20221207211649'
PUBLISHER = 'https://data.cdc.gov/api/views/gb4e-yj24/rows.csv?accessType=DOWNLOAD'
REPLAY = f'https://web.archive.org/web/{CAPTURE}id_/{PUBLISHER}'
HISTORY = 'collection_records/cdc-county-overdose/historical-recovery'
GAP_EVIDENCE = Path(HISTORY) / 'row10-gap-checks.json'
ARCHIVE_TERMS = Path('collection_records/hrsa-sites/archive-recovery/ia-terms-metadata-response.json')
CDC_TERMS = Path('access_test/row_10/evidence/county-metadata.txt')
USAGOV_TERMS = Path('access_test/row_10/evidence/works-current.txt')
ARCHIVE_TERMS_RECEIPT = RECEIPTS / 'ia-terms-metadata.json'
ROBOTS_RECEIPT = RECEIPTS / 'robots-wayback.json'
REPLAY_RECEIPT = RECEIPTS / f'wayback-{CAPTURE}.json'
REPORT = WORKSPACE / 'q042-capture-checks.json'
MANIFEST = WORKSPACE / 'q042-evidence-manifest.json'
PARSER_PATH = Path(__file__).resolve()
FETCHER = WORKSPACE / 'archive_transport.py'
DATE_FORMAT = '%m/%d/%Y'
COUNT = 'Provisional Drug Overdose Deaths'
PENDING = 'Percentage Of Records Pending Investigation'
FIELDS = ('Data as of', 'Year', 'Month', 'ST_ABBREV', 'STATE_NAME', 'COUNTYNAME', 'FIPS',
          'STATEFIPS', 'COUNTYFIPS', 'CODE2013', COUNT, 'Footnote', PENDING,
          'HistoricalDataCompletenessNote', 'MonthEndingDate', 'Start Date', 'End Date')
SMALL_COUNT_NOTE = ('One or more data cells have counts between 1-9 and have been suppressed '
                    'in accordance with NCHS confidentiality standards.')
COMPLETENESS_NOTE = 'Completeness of provisional 2019 data under 90% after 6 months.'
CITATION = ('Ahmad FB, Anderson RN, Cisewski JA, Rossen LM, Sutton P. County-level provisional drug '
            'overdose death counts. National Center for Health Statistics. '
            'https://dx.doi.org/10.15620/cdc/20250305009. Recovered via the Internet Archive Wayback '
            'Machine. Neither CDC nor NCHS endorses SubstanceNet or its findings.')
SECRET_PATTERNS = {
    'Mapbox secret JWT': rb'(?<![A-Za-z0-9])sk\.[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}',
    'Mapbox token JWT': rb'(?<![A-Za-z0-9])(?:pk|tk)\.[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}',
    'GitHub token': rb'(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{60,})',
    'AWS access key identifier': rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b',
    'Private key header': rb'-----BEGIN [A-Z ]*PRIVATE KEY-----',
}


def load(path):
    """Read a saved JSON document."""
    return json.loads(path.read_bytes())


def save(path, document):
    """Write a deterministic local receipt."""
    path.write_text(json.dumps(document, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def sha256(payload):
    """Return a digest of the exact byte stream supplied."""
    return hashlib.sha256(payload).hexdigest()


def checked_body(receipt):
    """Match a retained response to its receipt."""
    body = (WORKSPACE / receipt['body']).read_bytes()
    assert receipt['complete'] and len(body) == receipt['bytes']
    assert sha256(body) == receipt['sha256']
    return body


def month_ends(first_year, last_year):
    """Generate calendar targets, not observations."""
    for year in range(first_year, last_year + 1):
        for month in range(1, 13):
            yield date(year, month, monthrange(year, month)[1])


def window_start(ending):
    """Compute the first day of the inclusive 12-month period."""
    return date(ending.year - int(ending.month != 12), ending.month % 12 + 1, 1)


def verify_transport(repository):
    """Verify replay scope, HTTP receipts, service terms and the encoded CDX digest."""
    replay = load(REPLAY_RECEIPT)
    assert replay['url'] == REPLAY and replay['method'] == 'GET' and replay['http_status'] == 200
    assert replay['robots_receipt'] == 'robots-wayback'
    assert replay['terms_receipts'] == ['ia-terms-metadata']
    robots = load(ROBOTS_RECEIPT)
    assert robots['url'] == 'https://web.archive.org/robots.txt' and robots['http_status'] == 404
    checked_body(robots)
    agreement = load(ARCHIVE_TERMS_RECEIPT)
    assert agreement['url'] == 'https://archive.org/metadata/ia-page-terms' and agreement['http_status'] == 200
    assert checked_body(agreement) == (repository / ARCHIVE_TERMS).read_bytes()
    headers = replay['headers']
    assert headers['Content-Type'].split(';')[0] == 'text/csv'
    assert headers['Content-Encoding'] == 'gzip'
    capture_time = datetime.strptime(CAPTURE, '%Y%m%d%H%M%S').replace(tzinfo=timezone.utc)
    assert parsedate_to_datetime(headers['Memento-Datetime']) == capture_time
    history = load(repository / GAP_EVIDENCE)['bounded_recovery_evidence']
    entries = history['wayback_candidate_cdx_entries_not_validated_payloads']
    capture, = [entry for entry in entries if (entry['timestamp'], entry['original']) == (CAPTURE, PUBLISHER)]
    assert capture['mimetype'] == 'text/csv' and capture['statuscode'] == '200'
    encoded = checked_body(replay)
    encoded_cdx_digest = base64.b32encode(hashlib.sha1(encoded).digest()).decode('ascii')
    assert encoded_cdx_digest == capture['digest']
    # gzip verifies the stream CRC and size; no decoded file replaces the original.
    decoded = gzip.decompress(encoded)
    return replay, capture_time, capture, decoded


def parse(decoded):
    """Validate all native rows and profile coverage without deriving observation values."""
    month_counts = Counter()
    missing_month_rows = Counter()
    names = defaultdict(set)
    state_pairs = set()
    keys = Counter()
    suppression = Counter()
    completeness = Counter()
    starts, ends, analysis_dates = set(), set(), set()
    requested = set(month_ends(2017, 2019))
    zeros = 0
    with io.TextIOWrapper(io.BytesIO(decoded), encoding='utf-8-sig', newline='') as source:
        reader = csv.DictReader(source, strict=True)
        assert tuple(reader.fieldnames) == FIELDS
        for record in reader:
            assert None not in record and None not in record.values()
            ending = datetime.strptime(record['MonthEndingDate'], DATE_FORMAT).date()
            assert ending.day == monthrange(ending.year, ending.month)[1]
            assert int(record['Year']) == ending.year and int(record['Month']) == ending.month
            month_counts[ending] += 1
            if ending in requested:
                missing_month_rows[ending] += 1
            county_code = record['FIPS']
            state_code = record['STATEFIPS']
            assert re.fullmatch(r'[0-9]{4,5}', county_code)
            assert re.fullmatch(r'[0-9]{2}', state_code)
            assert re.fullmatch(r'[0-9]{3}', record['COUNTYFIPS'])
            assert county_code.zfill(5) == state_code + record['COUNTYFIPS']
            assert record['COUNTYNAME'] and record['STATE_NAME']
            assert re.fullmatch(r'[A-Z]{2}', record['ST_ABBREV']) and record['ST_ABBREV'] != 'PR'
            assert record['CODE2013'] in '123456' and len(record['CODE2013']) == 1
            state_pairs.add((state_code, record['ST_ABBREV'], record['STATE_NAME']))
            names[county_code].add(record['COUNTYNAME'])
            keys[(ending, county_code)] += 1
            note = record['Footnote']
            if note:
                assert note == SMALL_COUNT_NOTE and record[COUNT] == ''
                suppression[note] += 1
            else:
                assert re.fullmatch(r'0|[1-9][0-9]*', record[COUNT])
                assert record[COUNT] == '0' or int(record[COUNT]) >= 10
            zeros += record[COUNT] == '0'
            assert re.fullmatch(r'[0-9]+\.[0-9]{2}', record[PENDING])
            assert Decimal('0') <= Decimal(record[PENDING]) <= Decimal('100')
            if record['HistoricalDataCompletenessNote']:
                assert record['HistoricalDataCompletenessNote'] == COMPLETENESS_NOTE
                completeness[COMPLETENESS_NOTE] += 1
            starts.add(record['Start Date'])
            ends.add(record['End Date'])
            analysis_dates.add(record['Data as of'])
    first, last = min(month_counts), max(month_counts)
    assert starts == {first.strftime(DATE_FORMAT)} and ends == {last.strftime(DATE_FORMAT)}
    assert analysis_dates == {'10/02/2022'}
    assert set(month_counts) == {ending for ending in month_ends(2020, 2022) if ending <= date(2022, 3, 31)}
    assert set(month_counts.values()) == {3144} and len(month_counts) == 27
    assert len(state_pairs) == len({entry[0] for entry in state_pairs}) == len({entry[1] for entry in state_pairs}) == 51
    assert len(names) == 3142
    assert not missing_month_rows
    total_records = sum(month_counts.values())
    assert (total_records, sum(suppression.values()), zeros, sum(completeness.values())) == (84888, 39807, 13093, 14715)
    duplicates = {code for (ending, code), count in keys.items() if count > 1}
    return {
        'columns': FIELDS,
        'release_as_published': next(iter(analysis_dates)),
        'archive_source_records': total_records,
        'first_window_start': window_start(first).isoformat(),
        'first_month_ending': first.isoformat(), 'last_month_ending': last.isoformat(),
        'counts_by_month_ending': {ending.isoformat(): count for ending, count in sorted(month_counts.items())},
        'state_identifier_abbreviation_name': sorted(state_pairs), 'unique_native_fips_strings': len(names),
        'repeated_county_identifiers_within_month_native_names': {code: sorted(names[code]) for code in sorted(duplicates)},
        'repeated_fips_month_key_count': sum(count > 1 for count in keys.values()),
        'observed_zeros': zeros, 'suppression_footnotes_with_empty_death_count': dict(suppression),
        'historical_completeness_notes_not_observations': dict(completeness),
        'nonempty_nonzero_death_counts': total_records - zeros - sum(suppression.values()),
        'records_for_requested_gap': sum(missing_month_rows.values()),
        'still_missing_calendar_targets_not_observations': [
            {'window_start': window_start(ending).isoformat(), 'window_end': ending.isoformat()}
            for ending in sorted(requested - missing_month_rows.keys())],
    }


def make_sidecar(repository, replay, capture_time, capture, decoded, checks):
    """Document exact byte representation, authorization and execution provenance."""
    body = WORKSPACE / replay['body']
    sidecar = body.with_name(body.name + '.sidecar.json')
    saved_terms = []
    for path, accepted in ((CDC_TERMS, False), (USAGOV_TERMS, False), (ARCHIVE_TERMS, True)):
        saved_terms.append({'path': path.as_posix(), 'sha256': sha256((repository / path).read_bytes()),
                            'accepted': accepted})
    save(sidecar, {
        'source_row': 10, 'source_name': 'CDC provisional county overdose counts',
        'source_address': REPLAY, 'publisher_address': PUBLISHER,
        'request': 'GET; timestamp 20221207211649; Wayback id_ raw replay; accessType=DOWNLOAD',
        'retrieved_utc': replay['finished_utc'], 'archive_capture_utc': capture_time.isoformat(),
        'publisher_retrieval_utc': 'Not independently verified; archive capture timestamp recorded separately.',
        'file_name': body.name, 'file_bytes': replay['bytes'], 'sha256': replay['sha256'],
        'original_content_disposition': replay['headers']['Content-Disposition'],
        'stored_representation': 'Exact HTTP response body; Content-Encoding: gzip; matches CDX digest.',
        'decoded_csv_bytes': len(decoded), 'decoded_csv_sha256': sha256(decoded), 'cdx_record': capture,
        'release': 'Data as of ' + checks['release_as_published'], 'status_in_source': 'provisional',
        'terms_file': saved_terms, 'authorization': 'Q-009 CDC reuse; Q-042 Internet Archive research access and test.',
        'native_geography': 'county of residence; source FIPS strings are unchanged',
        'native_time_step': 'rolling 12-month windows ending monthly',
        'coverage_start': checks['first_window_start'], 'coverage_end': checks['last_month_ending'],
        'collector': {'path': f'{HISTORY}/archive_transport.py', 'commit': BASE_HEAD,
                      'executed_copy': FETCHER.name, 'sha256': sha256(FETCHER.read_bytes()),
                      'receipt': REPLAY_RECEIPT.relative_to(WORKSPACE).as_posix()},
        'snapshot': 'none; Q-042 gap test, private evidence', 'manual_steps': 'none',
        'notes': ('No January 2017–December 2019 ending months. No reconstruction, cross-version comparisons, '
                  'or overlapping snapshot outputs. ' + CITATION),
    })
    return sidecar


def main():
    """Reproduce the checks and private handoff metadata without network I/O."""
    arguments = argparse.ArgumentParser(description=__doc__)
    arguments.add_argument('--repository', required=True, type=Path)
    repository = arguments.parse_args().repository
    replay, capture_time, capture, decoded = verify_transport(repository)
    checks = parse(decoded)
    sidecar = make_sidecar(repository, replay, capture_time, capture, decoded, checks)
    body = WORKSPACE / replay['body']
    scanned = {}
    for name, data in ((replay['body'], body.read_bytes()), ('gzip-decoded CSV', decoded),
                       (REPLAY_RECEIPT.name, REPLAY_RECEIPT.read_bytes()), (sidecar.name, sidecar.read_bytes())):
        scanned[name] = {label: len(re.findall(pattern, data)) for label, pattern in SECRET_PATTERNS.items()}
    assert not any(sum(counts.values()) for counts in scanned.values()), 'Unexpected credential pattern; keep private'
    checks['credential_pattern_counts'] = scanned
    checks['original_sha256'] = replay['sha256']
    checks['decoded_csv_sha256'] = sha256(decoded)
    checks['cdx_digest_matches_encoded_body'] = True
    checks['gzip_stream_integrity_verified'] = True
    save(REPORT, checks)
    evidence = (body, sidecar, REPORT, REPLAY_RECEIPT, ARCHIVE_TERMS_RECEIPT, ROBOTS_RECEIPT,
                RECEIPTS / 'cdx-legacy-download.json', PARSER_PATH, FETCHER,
                WORKSPACE / 'private_quarantine/robots-wayback.body',
                WORKSPACE / 'private_quarantine/ia-terms-metadata.body')
    files = {}
    for path in evidence:
        data = path.read_bytes()
        files[path.relative_to(WORKSPACE).as_posix()] = {'sha256': sha256(data), 'bytes': len(data)}
    save(MANIFEST, {'status': 'private gap-test evidence; not a dataset manifest', 'files': files})
    print(f"Validated {checks['archive_source_records']} archived rows; "
          f"{checks['records_for_requested_gap']} rows for the 36 missing ending months.")


if __name__ == '__main__':
    main()
