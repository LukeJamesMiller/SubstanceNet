"""Upload a bounded batch of verified LEHD originals to an annual draft Release."""
import argparse
import json
import time

from lehd_origin_destination import REPORT, STAGING, transfer
from publish_provider_of_services import atomic_json

BATCH_SIZE = 24
# Stay below GitHub's general content-creation limit of 500 requests per hour.
UPLOAD_INTERVAL = 8.0
FIRST_SNAPSHOT = 'first-2025-12'
END_MONTH = '2025-12'


def upload_batch(snapshot, end_month, year):
    """Resume from the server roster. Do not publish an incomplete annual release."""
    assert snapshot == FIRST_SNAPSHOT and end_month == END_MONTH
    inventory = transfer.release_groups(transfer.source_assets(), snapshot)[year]
    tag = inventory[0]['release_tag']
    expected = {asset['filename']: asset for asset in inventory}
    staged = {}
    for path in sorted((REPORT / snapshot).glob(f'*-{year}.json')):
        for record in json.loads(path.read_text()):
            name = record['file_name']
            assert name not in staged and record['snapshot'] == snapshot and record['source_row'] == 56
            asset = expected[name]
            assert record['planned_asset_url'] == asset['asset_url'] and record['source_address'] == asset['url']
            if asset['size_basis'] != 'directory_rounded_estimate':
                assert record['file_bytes'] == asset['bytes']
            assert 0 < record['file_bytes'] < transfer.ASSET_LIMIT and record['coverage_start'] == year + '-01-01'
            staged[name] = record
    assert staged.keys() == expected.keys(), 'Year not fully staged'
    revision = staged[min(staged)]['collector']['commit']
    service = transfer.ReleaseService()
    release = service.draft(tag, revision)
    remote = service.list_assets(release)
    assert release['draft'] and remote.keys() <= staged.keys()
    for name, asset in remote.items():
        transfer.check_remote(asset, staged[name])
    directory, _ = transfer.paths_for(STAGING / snapshot, year)
    report = REPORT / 'release-drafts' / snapshot / (year + '.json')
    report.parent.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    for name in sorted(staged.keys() - remote.keys())[:BATCH_SIZE]:
        original = directory / name
        record = staged[name]
        assert original.stat().st_size == record['file_bytes'] and transfer.file_digest(original) == record['sha256']
        time.sleep(max(0.0, UPLOAD_INTERVAL - (time.monotonic() - service.last_mutation)))
        asset = service.upload(release, original)
        transfer.check_remote(asset, record)
        remote[name] = asset
        receipts = {}
        for key, item in sorted(remote.items()):
            receipts[key] = dict(id=item['id'], size=item['size'], digest=item['digest'])
        atomic_json(report, dict(tag=tag, target_commit=revision, draft_id=release['id'], status='draft; not published', assets=receipts))
        print(name, len(remote), 'of', len(staged), 'uploaded;', round(time.monotonic()-started), 'seconds', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    parser.add_argument('year')
    arguments = parser.parse_args()
    upload_batch(arguments.snapshot, arguments.end_month, arguments.year)
