"""Register whole FBI ZIPs from a reviewed private broker batch without refetching."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

from census_gazetteer import save_json
from index_changed_source import index

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOTS = ROOT / 'snapshots'
TERMS = (
    'access_test/row_46/research_20261203T022819Z-35c5d659_26c5d9302160/fbi-terms.body',
    'access_test/row_22/research_20261203T022819Z-35c5d659_13c714513598/evidence/justice-policy.body',
)
ROW = 'row_46'
MANIFEST = 'manifest.json'
HELP = 'arrest_master_file_publisher_documentation_not_observations'
ARREST = 'national_arrest_master_file'
GIT_LIMIT = 100_000_000


def digest(path):
    """Hash the exact bytes of a retained file."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def register(arguments):
    """Match broker, range, transfer and ZIP identities before updating the inventory."""
    records = arguments.records.resolve()
    batch = json.loads((records / 'batch.json').read_bytes())
    assert not batch['failures'] and batch['inventory_sha256'] == digest(ROOT / batch['inventory'])
    destination = SNAPSHOTS / arguments.snapshot / ROW
    destination.mkdir(exist_ok=True)
    manifest_path = destination / MANIFEST
    existing = json.loads((destination.parent / MANIFEST).read_bytes())
    source = {key: existing[key] for key in ('snapshot', 'end_month', 'snapshot_date')}
    source['files'] = {}
    if manifest_path.exists():
        source = json.loads(manifest_path.read_bytes())
    for entry in batch['staged_not_published']:
        key = entry['object_key']
        original = arguments.staging / 'originals' / key
        receipts = records / 'receipts' / Path(key).with_suffix('')
        broker = json.loads((receipts / 'broker.json').read_bytes())
        size = json.loads((receipts / 'size.json').read_bytes())
        transfer = json.loads((receipts / 'transfer.json').read_bytes())
        assert broker['http_status'] == transfer['http_status'] == 200 and size['http_status'] == 206
        assert broker['unsigned_broker_request'] == entry['unsigned_broker_request']
        for receipt in (broker, size, transfer):
            assert receipt['destination_host'] == entry['destination_host'] and receipt['destination_path'] == '/' + key
        assert original.stat().st_size == size['object_bytes'] == transfer['bytes'] == entry['size_bytes'] < GIT_LIMIT
        assert digest(original) == transfer['sha256'] == entry['sha256']
        with zipfile.ZipFile(original) as archive:
            assert len(archive.infolist()) == entry['members_crc_verified'] and entry['member_credential_pattern_scan'] == 'passed'
        name = original.name
        product = entry['product']
        is_data = product != HELP
        period = str(entry['reporting_year_selector_label']) if is_data else 'Not applicable: layout documentation'
        target = destination / name
        if target.exists():
            assert digest(target) == entry['sha256']
        else:
            shutil.copyfile(original, target)
        sidecar = dict(source_row=46, source_name='FBI Crime Data Explorer', source_address=broker['unsigned_broker_request'],
                       request={'method': 'GET', 'key': key, 'destination_host': broker['destination_host'],
                                'destination_path': broker['destination_path'], 'query': broker['signed_query']},
                       retrieved_utc=transfer['completed_utc'], file_name=name, file_bytes=transfer['bytes'], sha256=entry['sha256'],
                       release=period if is_data else 'Arrest Master File layout companion', status_in_source='not stated',
                       terms_file={path: digest(ROOT / path) for path in TERMS}, terms_acceptance='No agreement accepted; Q-040',
                       native_geography='reporting agency' if is_data else 'Not applicable: documentation',
                       native_time_step=('monthly and summarized' if product == ARREST else 'incident and reporting month') if is_data else 'Not applicable: documentation',
                       coverage_start=period, coverage_end=period, snapshot=arguments.snapshot, collector=arguments.acquisition,
                       manual_steps='None', notes=entry['citation'] + '. No FBI endorsement. Reporting labels are not publication dates.',
                       provenance=str(receipts.relative_to(ROOT)))
        metadata = target.with_name(name + '.sidecar.json')
        if metadata.exists():
            assert json.loads(metadata.read_bytes()) == sidecar
        else:
            save_json(metadata, sidecar)
        source['files'][name] = entry['sha256']
        source['files'][metadata.name] = digest(metadata)
    save_json(manifest_path, source)
    index(arguments.snapshot, ROW)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('records', type=Path)
    parser.add_argument('staging', type=Path)
    parser.add_argument('acquisition', help='Executed collector and revision or private job identity')
    register(parser.parse_args())
