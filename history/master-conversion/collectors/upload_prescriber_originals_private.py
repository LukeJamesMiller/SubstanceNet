"""Add verified CMS originals to the existing public Q-030 Release without checkout writes."""
import argparse
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

from cms_part_d_prescribers import REPORTS, ROOT, STAGING
from lehd_release_batch_2019 import (MAX_TRANSFERS, PrivateReleaseService, RequestPacer,
                                     require, run_transfers, throttle_response, transfer)
from release_original import verify_release_original
from publish_part_d_prescribers import PRODUCT, PUBLIC_ROOT, ROW

LABEL = 'first-2025-12'
TAG = f'{LABEL}-{PRODUCT}'
REFERENCE = f'https://{transfer.API_HOST}{transfer.API_PATH}/git/ref/tags/{TAG}'
ENDPOINT = f'https://{transfer.API_HOST}{transfer.API_PATH}/releases/tags/{TAG}'
RECEIPT = 'verified-public-assets.json'


def metadata(address, pacer):
    """Read signed-out public metadata. Stop on any throttle or unexpected redirect."""
    pacer.admit(False)
    request = Request(address, headers={'User-Agent': transfer.AGENT, 'Accept': transfer.GITHUB_ACCEPT})
    with urlopen(request, timeout=transfer.TIMEOUT) as response:
        require(response.url == address and not throttle_response(response), 'Unexpected redirect or rate limit')
        payload = response.read(transfer.METADATA_LIMIT + 1)
    require(len(payload) <= transfer.METADATA_LIMIT, 'Oversized Release metadata')
    return json.loads(payload)


def plan():
    """Resolve only cataloged annual originals and verify the planned tag and target names."""
    directory = ROOT / 'snapshots' / LABEL / ROW
    manifest = json.loads((directory / 'manifest.json').read_bytes())
    records = {}
    for path in sorted((REPORTS/LABEL).glob('*.json')):
        record = json.loads(path.read_bytes())
        name = record['file_name']
        require(path.stem.isdigit() and record['coverage_start'] == path.stem+'-01-01', 'Unexpected year')
        require(Path(name).name == name and name not in records and record['source_row'] == 18, 'Invalid original')
        require(record['snapshot'] == LABEL and record['planned_asset_url'] == PUBLIC_ROOT+TAG+'/'+name,
                'Unexpected destination')
        original = STAGING / LABEL / PRODUCT / name
        require(0 < record['file_bytes'] < transfer.ASSET_LIMIT, 'Invalid recorded size')
        if original.exists():
            require(original.stat().st_size == record['file_bytes'], 'Unexpected staged size')
        else:
            published = json.loads((directory / (name+'.sidecar.json')).read_bytes())
            require((record['file_bytes'], record['sha256']) == (published['file_bytes'], published['sha256']),
                    'Published and staging records differ')
            verify_release_original(published, manifest, directory)
        records[name] = record
    return records


def validate_release(release, revision, records):
    """Authenticate the roster by public tag, asset URL, saved digest and existing asset IDs."""
    require(release['tag_name'] == TAG and release['draft'] is False and release['target_commitish'] == revision,
            'Not the expected public Release')
    registered = json.loads((ROOT/'snapshots'/LABEL/ROW/'manifest.json').read_bytes())['external_originals']
    assets = {}
    for asset in release['assets']:
        name = asset['name']
        require(name not in assets and name in records, 'Unrecognized asset')
        transfer.check_remote(asset, records[name], records[name]['planned_asset_url'])
        assets[name] = asset['id']
    require(all(assets.get(name) == entry['release_asset_id'] for name, entry in registered.items()),
            'Previously published asset is missing or changed')
    return assets


def upload():
    """Write private incremental receipts from the coordinating thread only."""
    workspace = Path(os.environ['SUBSTANCENET_JOB_DIR']).resolve(strict=True)
    require(workspace == Path.cwd() and not workspace.is_relative_to(ROOT), 'Require private workspace')
    records = plan()
    revision = next(iter(records.values()))['collector']['commit']
    pacer = RequestPacer()
    ref = metadata(REFERENCE, pacer)['object']
    require(ref['type'] == 'commit' and ref['sha'] == revision, 'Unexpected public tag target')
    release = metadata(ENDPOINT, pacer)
    assets = validate_release(release, revision, records)
    names = sorted(records.keys() - assets.keys())
    print(f'{len(assets)} published; {len(names)} uploads selected', flush=True)

    def record_success(name, asset):
        """Retain only checked IDs and known public URLs, never raw response metadata."""
        transfer.check_remote(asset, records[name], records[name]['planned_asset_url'])
        assets[name] = asset['id']
        temporary = workspace/(RECEIPT+'.tmp')
        temporary.write_text(json.dumps(assets, indent=2)+'\n')
        temporary.replace(workspace/RECEIPT)
        print(f'{name}: {len(assets)} verified public assets', flush=True)

    run_transfers(PrivateReleaseService(pacer), release, STAGING/LABEL/PRODUCT, records, names,
                  record_success, MAX_TRANSFERS)
    final = metadata(ENDPOINT, pacer)
    require(final['id'] == release['id'] and validate_release(final, revision, records) == assets
            and assets.keys() == records.keys(), 'Final signed-out roster mismatch')
    (workspace/'public-verification.json').write_text(json.dumps(dict(tag=TAG, release_id=final['id'],
        release_published_utc=final['published_at'], assets=assets), indent=2)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan-only', action='store_true')
    if parser.parse_args().plan_only:
        print(f'{len(plan())} staged originals; no GitHub request')
    else:
        upload()
