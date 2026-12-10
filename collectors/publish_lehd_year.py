"""Publish a fully staged LEHD workplace year and register unchanged external originals."""
import argparse
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

from index_changed_source import index
from lehd_origin_destination import REPORT, ROOT, STAGING, transfer
from lehd_release_batch import END_MONTH, FIRST_SNAPSHOT
from publish_provider_of_services import atomic_json
from release_original import EXTERNAL_KEYS

ROW = 'row_56'
MANIFEST = 'manifest.json'


def publish_year(snapshot, end_month, year):
    """Check the whole draft against Census inventory and local receipts before publication."""
    assert snapshot == FIRST_SNAPSHOT and end_month == END_MONTH
    inventory = transfer.release_groups(transfer.source_assets(), snapshot)[year]
    expected = {entry['filename']: entry for entry in inventory}
    receipt_path = REPORT / 'release-drafts' / snapshot / (year + '.json')
    if year in ('2019', '2020'):
        receipt_path = REPORT / 'drafts' / f'release-draft-{year}.json'
    receipt = json.loads(receipt_path.read_text())
    assert receipt['tag'] == inventory[0]['release_tag']
    records = {}
    for group in sorted((REPORT / snapshot).glob(f'*-{year}.json')):
        for record in json.loads(group.read_text()):
            name = record['file_name']
            assert name not in records and record['source_row'] == 56 and record['snapshot'] == snapshot
            assert record['planned_asset_url'] == expected[name]['asset_url']
            records[name] = record
    assert records.keys() == expected.keys() == receipt['assets'].keys()
    service = transfer.ReleaseService()
    tag = inventory[0]['release_tag']
    release = service.find_release(tag)
    assert release and release['id'] == receipt['draft_id'] and release['target_commitish'] == receipt['target_commit']
    service.verify_tag(tag, receipt['target_commit'], may_be_absent=release['draft'])
    assets = service.list_assets(release)
    assert assets.keys() == expected.keys()
    for name, asset in assets.items():
        transfer.check_remote(asset, records[name])
        assert receipt['assets'][name]['id'] == asset['id']
    service.publish(release)
    service.verify_tag(tag, receipt['target_commit'], may_be_absent=False)
    # Check visibility without any credential, using the public metadata route.
    address = f'https://{transfer.API_HOST}{transfer.API_PATH}/releases/tags/{tag}'
    with urlopen(Request(address, headers={'User-Agent':transfer.AGENT}), timeout=transfer.TIMEOUT) as response:
        public = json.load(response)
    assert not public['draft'] and public['id'] == release['id']
    assets = service.list_assets(public)
    assert assets.keys() == expected.keys()
    for name, asset in assets.items():
        transfer.check_remote(asset, records[name], records[name]['planned_asset_url'])
    root = ROOT / 'snapshots' / snapshot
    # Private production writes candidate sidecars only. The coordinator indexes them.
    private_root = os.environ.get('SUBSTANCENET_JOB_DIR')
    destination = Path(private_root).resolve() / ROW if private_root else root / ROW
    if private_root:
        assert not destination.is_relative_to(ROOT)
    destination.mkdir(exist_ok=True)
    path = destination / MANIFEST
    if private_root:
        manifest = {'files': {}, 'external_originals': {}}
    elif path.exists():
        manifest = json.loads(path.read_text())
    else:
        top = json.loads((root / MANIFEST).read_text())
        manifest = {key: top[key] for key in ('snapshot','end_month','snapshot_date')}
        manifest.update(files={}, external_originals={})
    directory, _ = transfer.paths_for(STAGING / snapshot, year)
    for name, record in sorted(records.items()):
        record.update(asset_url=record['planned_asset_url'], release_asset_id=assets[name]['id'],
                      publication_status='published Release asset', release_published_utc=public['published_at'],
                      staging_path=str((directory / name).relative_to(STAGING)))
        sidecar = destination / (name + '.sidecar.json')
        atomic_json(sidecar, record)
        manifest['files'][sidecar.name] = transfer.file_digest(sidecar)
        manifest['external_originals'][name] = {key: record[key] for key in EXTERNAL_KEYS}
    atomic_json(path, manifest)
    if not private_root:
        index(snapshot, ROW)
    print('Public release:', public['html_url'], len(records), 'assets')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    parser.add_argument('year')
    options = parser.parse_args()
    publish_year(options.snapshot, options.end_month, options.year)
