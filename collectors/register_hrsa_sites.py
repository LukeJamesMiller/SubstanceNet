"""Register checked historical HRSA site originals and their native address tables offline."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

from index_changed_source import index
from parse_hrsa_sites import EDITIONS, EVIDENCE

ROOT = Path(__file__).resolve().parents[1]
ROW = 'row_28'
PUBLISHER_NOTICE = Path('access_test/row_27/research_20261203T022819Z-35c5d659_5e9d2f028225/evidence/download-index.sanitized.body')
ARCHIVE_TERMS = EVIDENCE / 'ia-terms-metadata-response.json'
FETCH_PROGRAM = 'collection_records/hrsa-sites/archive-recovery/hrsa_archive.py'
PRESERVED_PROGRAM_REVISION = 'bb265b67fbedd3ea439d542d4d0cf3b0813ae043'
TABLE_RECEIPT = EVIDENCE / 'parsed-table-checks.json'
STAGING = Path('/mnt/substancenet_data/hrsa-sites')
PARSED = STAGING / 'parsed-20261210'


def digest(path):
    """Return the hash of the complete saved file."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def save(path, record):
    """Write a readable metadata record."""
    path.write_text(json.dumps(record, indent=2) + '\n')


def register(label, end_month):
    """Import the two verified acquisitions; never infer historical sites from a later file."""
    directory = ROOT / 'snapshots' / label / ROW
    directory.mkdir(exist_ok=False)
    terms = {}
    for path in (ROOT / PUBLISHER_NOTICE, ARCHIVE_TERMS):
        terms[str(path.relative_to(ROOT))] = digest(path)
    for receipt_name, date, rows, fields in EDITIONS:
        profile = json.loads((EVIDENCE / (receipt_name + '-profile.json')).read_text())
        receipt = json.loads((EVIDENCE / (receipt_name + '.json')).read_text())
        assert date[:7] <= end_month and date == profile['internal_refresh_date']
        assert receipt['complete'] and profile['rows'] == rows and profile['columns'] == fields
        target = directory / profile['file']
        shutil.copyfile(STAGING / label / date / target.name, target)
        assert digest(target) == profile['sha256'] == receipt['sha256']
        assert target.stat().st_size == receipt['bytes'] == profile['bytes']
        sidecar = dict(source_row=28, source_name='HRSA health center sites', source_address=receipt['url'],
                       request='GET; no form values', retrieved_utc=receipt['finished_utc'], sha256=receipt['sha256'],
                       file_name=target.name, file_bytes=receipt['bytes'], release='Warehouse refresh ' + date,
                       status_in_source='not stated', terms_file=terms, terms_acceptance='Q-041; owner accepted archive access conditions',
                       native_geography='site address', native_time_step='as of warehouse refresh', coverage_start=date,
                       coverage_end=date, collector=FETCH_PROGRAM + '; private acquisition program preserved at ' + PRESERVED_PROGRAM_REVISION,
                       snapshot=label, manual_steps='None', notes='HRSA Bureau of Primary Health Care. Recovered through Internet Archive.',
                       capture_utc=receipt['headers']['Memento-Datetime'], publisher_address=receipt['url'].split('id_/', 1)[1])
        save(directory / (target.name + '.sidecar.json'), sidecar)
    assert TABLE_RECEIPT.read_bytes() == (PARSED / 'verification.json').read_bytes()
    for table in json.loads(TABLE_RECEIPT.read_text()):
        target = directory / table['file']
        shutil.copyfile(PARSED / target.name, target)
        assert digest(target) == table['sha256'] and target.stat().st_size == table['bytes']
    shutil.copyfile(TABLE_RECEIPT, directory / 'verification.json')
    files = {path.name: digest(path) for path in sorted(directory.iterdir())}
    save(directory / 'manifest.json', dict(snapshot=label, end_month=end_month, snapshot_date='2026-12-10', files=files))
    index(label, ROW)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    register(arguments.snapshot, arguments.end_month)
