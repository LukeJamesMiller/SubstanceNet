"""Record signed-out public Release metadata for registered CMS Provider of Services originals."""
from datetime import datetime, timezone
import json
from urllib.request import Request, urlopen

from publish_provider_of_services import ROW, ROOT, MANIFEST, atomic_json, transfer
from release_original import PUBLIC_ROOT, REMOTE_CHECK

SNAPSHOT = 'first-2025-12'
DIRECTORY = ROOT / 'snapshots' / SNAPSHOT / ROW
TAG_API = f'https://{transfer.API_HOST}{transfer.API_PATH}/releases/tags/'


def verify_public_assets():
    """Match each unsigned asset record to committed provenance without downloading its payload."""
    manifest = json.loads((DIRECTORY / MANIFEST).read_text())
    receipts = {'assets': {}, 'releases': {}}
    for name, original in sorted(manifest['external_originals'].items()):
        sidecar = json.loads((DIRECTORY / (name + '.sidecar.json')).read_text())
        family, quarter = sidecar['release'].split()
        tag = f'{SNAPSHOT}-pos-{family}-{quarter}'
        endpoint = TAG_API + tag
        expected = dict(name=name, id=original['release_asset_id'], state='uploaded',
                        size=original['file_bytes'], digest='sha256:' + original['sha256'],
                        browser_download_url=PUBLIC_ROOT + tag + '/' + name)
        assert expected['browser_download_url'] == original['asset_url']
        request = Request(endpoint, headers={'User-Agent': transfer.AGENT, 'Accept': transfer.GITHUB_ACCEPT})
        with urlopen(request, timeout=transfer.TIMEOUT) as response:
            assert response.status == 200
            release = json.load(response)
        assert release['tag_name'] == tag and not release['draft'] and len(release['assets']) == 1
        assert release['target_commitish'] == sidecar['collector']['commit']
        asset = release['assets'][0]
        observed = {key: asset[key] for key in expected}
        assert observed == expected, name
        receipts['assets'][name] = observed
        receipts['releases'][tag] = dict(endpoint=endpoint, checked_utc=datetime.now(timezone.utc).isoformat(),
                                         release_id=release['id'], target=release['target_commitish'])
    receipt_path = DIRECTORY / REMOTE_CHECK
    atomic_json(receipt_path, receipts)
    manifest['files'][REMOTE_CHECK] = transfer.file_digest(receipt_path)
    atomic_json(DIRECTORY / MANIFEST, manifest)
    print('Verified public GitHub metadata for', len(receipts['assets']), 'assets.')


if __name__ == '__main__':
    verify_public_assets()
