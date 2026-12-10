"""Publish staged CMS Provider of Services originals under Q-032 and Q-038."""
import argparse
import json
import re
from urllib.request import Request, urlopen

from cms_provider_of_services import REPORTS, ROOT, STAGING
from lehd_origin_destination import transfer
from release_original import EXTERNAL_KEYS, PUBLIC_ROOT, verify_release_original

MANIFEST = 'manifest.json'
FAMILIES = ('qies', 'iqies', 'clia')
ROW = 'row_29'


def atomic_json(path, content):
    """Finish writing each metadata document before replacing its previous bytes."""
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(content, indent=2) + '\n')
    temporary.replace(path)


def register(root, sidecar, row=ROW):
    """Extend only the changed row and its entries in the top-level manifest."""
    directory = root / row
    directory.mkdir(exist_ok=True)
    top = json.loads((root / MANIFEST).read_text())
    source_path = directory / MANIFEST
    if source_path.exists():
        manifest = json.loads(source_path.read_text())
    else:
        manifest = {key: top[key] for key in ('snapshot', 'end_month', 'snapshot_date')}
        manifest.update(files={}, external_originals={})
    name = sidecar['file_name']
    manifest['external_originals'][name] = {key: sidecar[key] for key in EXTERNAL_KEYS}
    verify_release_original(sidecar, manifest)
    sidecar_path = directory / (name + '.sidecar.json')
    atomic_json(sidecar_path, sidecar)
    manifest['files'][sidecar_path.name] = transfer.file_digest(sidecar_path)
    atomic_json(source_path, manifest)
    for path in (sidecar_path, source_path):
        top['files'][str(path.relative_to(root))] = transfer.file_digest(path)
    atomic_json(root / MANIFEST, top)


def publish(label, end_month):
    """Upload intact files to their inventoried tags, without clobbering assets."""
    assert label == 'first-2025-12' and end_month == '2025-12'
    service = transfer.ReleaseService()
    root = ROOT / 'snapshots' / label
    # Work from the smallest saved original to the largest.
    receipts = [json.loads(path.read_text()) for path in (REPORTS / label).glob('*.json')]
    for record in sorted(receipts, key=lambda item: item['file_bytes']):
        family, quarter = record['release'].split()
        assert family in FAMILIES and re.fullmatch(r'\d{4}-\d\d-\d\d', quarter)
        name = record['file_name']
        # Published originals may have been reclaimed after parsing. Do not stage them again.
        directory = root / ROW
        registered = directory / (name + '.sidecar.json')
        if registered.exists():
            sidecar = json.loads(registered.read_text())
            assert all(record[key] == sidecar[key] for key in ('file_name', 'file_bytes', 'sha256', 'release', 'source_address'))
            verify_release_original(sidecar, json.loads((directory / MANIFEST).read_text()), directory)
            continue
        original = STAGING / label / 'provider-of-services' / family / quarter / name
        tag = f'{label}-pos-{family}-{quarter}'
        expected_url = PUBLIC_ROOT + tag + '/' + name
        assert record['source_row'] == 29 and original.parent.name == quarter
        assert record['planned_asset_url'] == expected_url and original.stat().st_size == record['file_bytes'] < transfer.ASSET_LIMIT
        assert transfer.file_digest(original) == record['sha256']
        revision = record['collector']['commit']
        assert re.fullmatch(r'[a-f0-9]{40}', revision)
        release = service.find_release(tag)
        if release is None:
            service.verify_tag(tag, revision, may_be_absent=True)
            release = service.request('POST', transfer.API_PATH + '/releases', {201}, body=dict(
                tag_name=tag, target_commitish=revision, name=tag, draft=True,
                body='Source: Centers for Medicare & Medicaid Services. Original CMS Provider of Services file.'))
        assert release['target_commitish'] == revision
        assets = service.list_assets(release)
        assert set(assets) <= {name}
        if name not in assets:
            assert release['draft']
            print('Uploading', name, record['file_bytes'], 'bytes', flush=True)
            assets[name] = service.upload(release, original)
        transfer.check_remote(assets[name], record)
        service.publish(release)
        service.verify_tag(tag, revision, may_be_absent=False)
        # Test public availability with an unauthenticated metadata request, not a repeat download.
        address = f'https://{transfer.API_HOST}{transfer.API_PATH}/releases/tags/{tag}'
        request = Request(address, headers={'User-Agent': transfer.AGENT, 'Accept': transfer.GITHUB_ACCEPT})
        with urlopen(request, timeout=transfer.TIMEOUT) as response:
            public = json.load(response)
        assert public['id'] == release['id'] and not public['draft'] and len(public['assets']) == 1
        asset = public['assets'][0]
        transfer.check_remote(asset, record, expected_url)
        record.update(publication_status='published Release asset', asset_url=expected_url,
                      release_asset_id=asset['id'], release_published_utc=public['published_at'],
                      staging_path=str(original.relative_to(STAGING)))
        register(root, record)
        print('Verified and registered', name, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    options = parser.parse_args()
    publish(options.snapshot, options.end_month)
