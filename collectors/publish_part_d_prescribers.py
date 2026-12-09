"""Publish staged Medicare Part D prescriber originals under Q-030 and Q-038."""
import argparse
import json
from pathlib import Path
from urllib.request import Request, urlopen

from cms_part_d_prescribers import REPORTS, ROOT, STAGING
from lehd_origin_destination import transfer
from publish_provider_of_services import register
from release_original import PUBLIC_ROOT

PRODUCT = 'part-d-prescribers'
ROW = 'row_18'
RELEASE_NOTE = 'Original Centers for Medicare & Medicaid Services Medicare Part D Prescribers - by Provider files.'


def publish(label, end_month):
    """Verify staging records and add missing originals without replacing an asset."""
    assert label == 'first-2025-12' and end_month == '2025-12'
    tag = f'{label}-{PRODUCT}'
    directory = STAGING / label / PRODUCT
    records = {}
    for receipt in sorted((REPORTS / label).glob('*.json')):
        record = json.loads(receipt.read_text())
        name = record['file_name']
        assert Path(name).name == name and name not in records and receipt.stem.isdigit()
        assert record['source_row'] == 18 and record['snapshot'] == label
        assert record['coverage_start'] == receipt.stem + '-01-01'
        assert record['planned_asset_url'] == PUBLIC_ROOT + tag + '/' + name
        original = directory / name
        assert original.stat().st_size == record['file_bytes'] < transfer.ASSET_LIMIT
        assert transfer.file_digest(original) == record['sha256']
        records[name] = record
    assert records
    # Pin the shared tag to the earliest staged collector. Each sidecar keeps its own revision.
    revision = next(iter(records.values()))['collector']['commit']
    service = transfer.ReleaseService()
    release = service.find_release(tag)
    service.verify_tag(tag, revision, may_be_absent=release is None or release['draft'])
    if release is None:
        release = service.request('POST', transfer.API_PATH + '/releases', {201}, body=dict(
            tag_name=tag, target_commitish=revision, name=tag, draft=True, body=RELEASE_NOTE))
    assert release['target_commitish'] == revision
    assets = service.list_assets(release)
    assert set(assets) <= records.keys()
    for name, record in records.items():
        if name not in assets:
            print('Uploading', name, record['file_bytes'], 'bytes', flush=True)
            assets[name] = service.upload(release, directory / name)
        transfer.check_remote(assets[name], record)
    service.publish(release)
    service.verify_tag(tag, revision, may_be_absent=False)
    # Verify using signed-out metadata, not another full payload transfer.
    address = f'https://{transfer.API_HOST}{transfer.API_PATH}/releases/tags/{tag}'
    request = Request(address, headers={'User-Agent': transfer.AGENT, 'Accept': transfer.GITHUB_ACCEPT})
    with urlopen(request, timeout=transfer.TIMEOUT) as response:
        public = json.load(response)
    assert not public['draft'] and public['id'] == release['id']
    assert {asset['name'] for asset in public['assets']} == records.keys()
    for asset in public['assets']:
        name = asset['name']
        record = records[name]
        address = record['planned_asset_url']
        transfer.check_remote(asset, record, address)
        record.update(publication_status='published Release asset', asset_url=address,
                      release_asset_id=asset['id'], release_published_utc=public['published_at'],
                      staging_path=str((directory / name).relative_to(STAGING)))
        register(ROOT / 'snapshots' / label, record, ROW)
        print('Verified and registered', name, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    options = parser.parse_args()
    publish(options.snapshot, options.end_month)
