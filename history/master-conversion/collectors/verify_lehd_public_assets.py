"""Register signed-out release metadata before reclaiming a finished LEHD edition."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import json
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.request import Request, urlopen

from lehd_origin_destination import ROOT, REPORT, transfer
from publish_provider_of_services import atomic_json
from release_original import PUBLIC_ROOT, REMOTE_CHECK, verify_release_original

API = f'https://{transfer.API_HOST}{transfer.API_PATH}/releases'
SNAPSHOT = 'first-2025-12'
ROW = 'row_56'
DIRECTORY = ROOT / 'snapshots' / SNAPSHOT / ROW
MANIFEST = 'manifest.json'
PAGE_SIZE = 100
# The parallel uploader keeps its draft receipt separate from workplace manifests.
DRAFT_PATHS = {
    '2017': REPORT / 'release-drafts' / SNAPSHOT / '2017.json',
    '2018': REPORT / 'release-drafts' / SNAPSHOT / '2018.json',
    '2019': REPORT / 'drafts' / 'release-draft-2019.json',
}


def public_json(address):
    """Read release metadata without sending a GitHub credential."""
    request = Request(address, headers={'User-Agent': transfer.AGENT, 'Accept': transfer.GITHUB_ACCEPT})
    with urlopen(request, timeout=transfer.TIMEOUT) as response:
        assert response.status == 200
        return json.load(response)


def verify(year):
    """Match the public roster to the pinned release, checked tables and original sidecars."""
    manifest_path = DIRECTORY / MANIFEST
    manifest = json.loads(manifest_path.read_bytes())
    parent_path = DIRECTORY.parent / MANIFEST
    parent = json.loads(parent_path.read_bytes())
    assert parent['files'][ROW + '/' + MANIFEST] == transfer.file_digest(manifest_path)
    draft = json.loads(DRAFT_PATHS[year].read_bytes())
    tag = draft['tag']
    endpoint = API + '/tags/' + tag
    release = public_json(endpoint)
    assert not release['draft'] and release['tag_name'] == tag
    assert (release['id'], release['target_commitish']) == (draft['draft_id'], draft['target_commit'])
    expected = {name for name in manifest['external_originals'] if name.endswith('_' + year + '.csv.gz')}
    assert expected == draft['assets'].keys() and expected
    assets = release['assets']
    if len(assets) != len(expected):
        assets = []
        for page in range(1, (len(expected) + PAGE_SIZE - 1) // PAGE_SIZE + 2):
            batch = public_json(f"{API}/{release['id']}/assets?per_page={PAGE_SIZE}&page={page}")
            assets.extend(batch)
            if len(batch) < PAGE_SIZE:
                break
    assert len(assets) == len(expected) and {asset['name'] for asset in assets} == expected
    path = DIRECTORY / REMOTE_CHECK
    receipts = {'assets': {}, 'releases': {}}
    if path.exists():
        assert transfer.file_digest(path) == manifest['files'][REMOTE_CHECK]
        receipts = json.loads(path.read_bytes())
    for asset in assets:
        name = asset['name']
        sidecar = DIRECTORY / (name + '.sidecar.json')
        assert transfer.file_digest(sidecar) == manifest['files'][sidecar.name]
        receipt = json.loads(sidecar.read_bytes())
        target = dict(name=name, size=receipt['file_bytes'], digest='sha256:' + receipt['sha256'],
                      id=receipt['release_asset_id'], browser_download_url=receipt['asset_url'], state='uploaded')
        assert receipt['asset_url'] == PUBLIC_ROOT + tag + '/' + name
        observed = {key: asset[key] for key in target}
        assert observed == target and observed['id'] == draft['assets'][name]['id']
        receipts['assets'][name] = observed
    receipts['releases'][tag] = dict(endpoint=endpoint, checked_utc=datetime.now(timezone.utc).isoformat(),
                                     release_id=release['id'], target=release['target_commitish'])
    # Exercise the same remote-only validator used by both snapshot indexes before registration.
    with TemporaryDirectory() as fixture:
        directory = Path(fixture)
        atomic_json(directory / REMOTE_CHECK, receipts)
        manifest['files'][REMOTE_CHECK] = transfer.file_digest(directory / REMOTE_CHECK)
        with patch('release_original.STAGING', directory):
            for name in sorted(expected):
                receipt = json.loads((DIRECTORY / (name + '.sidecar.json')).read_bytes())
                verify_release_original(receipt, manifest, directory)
    atomic_json(path, receipts)
    assert transfer.file_digest(path) == manifest['files'][REMOTE_CHECK]
    atomic_json(manifest_path, manifest)
    parent['files'][ROW + '/' + REMOTE_CHECK] = manifest['files'][REMOTE_CHECK]
    parent['files'][ROW + '/' + MANIFEST] = transfer.file_digest(manifest_path)
    atomic_json(parent_path, parent)
    print('Signed-out roster and remote-only validation passed:', len(expected), 'assets')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('year', choices=sorted(DRAFT_PATHS))
    verify(parser.parse_args().year)
