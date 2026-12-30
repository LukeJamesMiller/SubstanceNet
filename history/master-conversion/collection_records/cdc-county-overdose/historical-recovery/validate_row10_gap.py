"""Validate the existing row 10 coverage and the bounded recovery evidence."""
import calendar
from collections import Counter
import csv
from datetime import date, datetime
import hashlib
import json
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parent
REPOSITORY = Path('/home/substancenet/SubstanceNet')
SNAPSHOT = REPOSITORY / 'snapshots/first-2025-12/row_10'
ORIGINAL = 'gb4e-yj24.csv'
EVIDENCE = WORKSPACE / 'private_quarantine'
RECEIPTS = WORKSPACE / 'receipts'
END_FIELD = 'MonthEndingDate'
DEATH_FIELD = 'Provisional Drug Overdose Deaths'
DATE_FORMAT = '%m/%d/%Y'
START_YEAR = 2017
STOP_YEAR = 2025


def digest(path):
    """Compute SHA-256 using bounded memory without changing the file."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def calendar_endings(first_year, last_year):
    """List month ends without creating observation records."""
    months = set()
    for year in range(first_year, last_year + 1):
        for month in range(1, 13):
            day = calendar.monthrange(year, month)[1]
            months.add(date(year, month, day).isoformat())
    return months


def first_day_of_window(ending):
    """Compute the documented start of the inclusive rolling 12-month window."""
    return date(ending.year - int(ending.month != 12), ending.month % 12 + 1, 1)


def validate_snapshot():
    """Verify the original hash, dates, identifiers and source-note separation."""
    manifest = json.loads((SNAPSHOT / 'manifest.json').read_bytes())
    sidecar = json.loads((SNAPSHOT / (ORIGINAL + '.sidecar.json')).read_bytes())
    issues = json.loads((SNAPSHOT / 'issues.json').read_bytes())
    source = SNAPSHOT / ORIGINAL
    checksum = digest(source)
    assert checksum == manifest['files'][ORIGINAL] == sidecar['sha256']
    assert source.stat().st_size == sidecar['file_bytes']
    published_metadata = json.loads((REPOSITORY / 'access_test/row_10/evidence/county-metadata.txt').read_bytes())
    expected_fields = [column['name'] for column in published_metadata['columns']]
    ending_counts = Counter()
    data_as_of = set()
    suppressed = Counter()
    zero_count = 0
    with source.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        assert reader.fieldnames == expected_fields
        for record in reader:
            assert None not in record and None not in record.values()
            ending = datetime.strptime(record[END_FIELD], DATE_FORMAT).date()
            assert ending.day == calendar.monthrange(ending.year, ending.month)[1]
            assert int(record['Year']) == ending.year and int(record['Month']) == ending.month
            assert all(record[field].isascii() and record[field].isdecimal()
                       for field in ('FIPS', 'STATEFIPS', 'COUNTYFIPS'))
            ending_counts[ending.isoformat()] += 1
            data_as_of.add(record['Data as of'])
            if record[DEATH_FIELD] == '':
                assert record['Footnote'], record[END_FIELD]
                suppressed[record['Footnote']] += 1
            if record[DEATH_FIELD] == '0':
                zero_count += 1
    assert ending_counts == issues['counts_by_ending_month']
    assert suppressed == issues['source_note_counts']
    assert zero_count == issues['observed_zero_count']
    assert len(data_as_of) == 1
    wanted = calendar_endings(START_YEAR, STOP_YEAR)
    missing = sorted(wanted - ending_counts.keys())
    expected_missing = calendar_endings(START_YEAR, 2019)
    assert set(missing) == expected_missing
    windows = []
    for window_end in missing:
        start = first_day_of_window(date.fromisoformat(window_end))
        windows.append({'window_start': start.isoformat(), 'window_end': window_end})
    return {'original_bytes': source.stat().st_size, 'original_sha256': checksum,
            'original_rows': sum(ending_counts.values()), 'available_ending_months': len(ending_counts),
            'in_scope_ending_months': len(wanted.intersection(ending_counts)),
            'first_window_start': first_day_of_window(date.fromisoformat(min(ending_counts))).isoformat(),
            'first_ending_month': min(ending_counts), 'last_ending_month': max(ending_counts),
            'data_as_of_verbatim': next(iter(data_as_of)), 'observed_zeros': zero_count,
            'source_suppression_footnotes': dict(suppressed),
            'missing_windows_not_observations': windows}


def validate_evidence():
    """Reconcile private response bytes and extract actionable metadata leads."""
    receipt_states = Counter()
    for path in sorted(RECEIPTS.glob('*.json')):
        receipt = json.loads(path.read_bytes())
        if receipt.get('body'):
            body = WORKSPACE / receipt['body']
            assert body.stat().st_size == receipt['bytes']
            assert digest(body) == receipt['sha256']
        receipt_states[str(receipt.get('http_status', receipt.get('outcome', 'transport error')))] += 1
    legacy = json.loads((EVIDENCE / 'cdx-legacy-download.body').read_bytes())
    assert legacy[0] == ['urlkey', 'timestamp', 'original', 'mimetype', 'statuscode', 'digest', 'length']
    archival_leads = []
    for listing in legacy[1:]:
        if listing[3] == 'text/csv':
            archival_leads.append(dict(zip(legacy[0], listing)))
    drp_index = json.loads((EVIDENCE / 'drp-catalog-index.body').read_bytes())
    exact = [entry for entry in drp_index if entry['title'] == 'VSRR Provisional County-Level Drug Overdose Death Counts']
    assert len(exact) == 1
    drp_record = (EVIDENCE / 'drp-exact-record.body').read_text()
    assert 'Jan 7, 2026' in drp_record and '0.0339 GB' in drp_record
    datalumos = json.loads((RECEIPTS / 'datalumos-exact-record.json').read_bytes())
    assert datalumos['url'] in drp_record and datalumos['http_status'] == 403
    return {'response_receipt_counts': dict(receipt_states), 'drp_index_records': len(drp_index),
            'drp_exact_index_record': exact[0], 'datalumos_project': datalumos['url'],
            'datalumos_project_http_status': datalumos['http_status'],
            'wayback_candidate_cdx_entries_not_validated_payloads': archival_leads,
            'recovered_observation_files': 0, 'recovered_observations': 0}


def main():
    """Write one machine-readable assessment for the coordinator."""
    report = {'current_snapshot_local_validation': validate_snapshot(),
              'bounded_recovery_evidence': validate_evidence()}
    destination = WORKSPACE / 'row10-gap-checks.json'
    destination.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
