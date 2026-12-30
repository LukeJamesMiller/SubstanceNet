"""Transfer the staged 2020–2024 ACS Summary File originals to a Q-031 draft."""
import argparse
import json
from pathlib import Path

from lehd_release_batch_2019 import PrivateReleaseService, REPOSITORY, receipt_path, upload_batch
from lehd_origin_destination import transfer

TAG = 'first-2025-12-acs-summary-2024'
RECEIPTS = REPOSITORY / 'collection_records/acs-summary-file/first-2025-12/2024'
DIRECTORY = Path.home() / 'substancenet-release-staging/first-2025-12/acs-summary-file/2024'
NAMES = ('5YRData.zip', 'Geos20245YR.txt', 'ACS20245YR_Table_Shells.txt')
ASSET_ROOT = f'https://github.com/LukeJamesMiller/SubstanceNet/releases/download/{TAG}/'
TARGET = '8a4f57e8'


class CensusSummaryRelease(PrivateReleaseService):
    """Label the ACS draft without altering the reviewed transfer and rate-limit logic."""
    tag_prefix = TAG
    release_body = ('U.S. Census Bureau, 2020–2024 American Community Survey 5-Year Summary File. '
                    'Rejoin the ordered parts before opening the national ZIP.')


def plan():
    """Require the recorded file identities and ordered sizes before any network request."""
    assets = {}
    for name in NAMES:
        original = json.loads((RECEIPTS / (name + '.json')).read_bytes())
        assert original['source_row'] == 47 and original['file_name'] == name
        assert original['release'] == '2020–2024 ACS 5-Year Estimates'
        entries = original.get('ordered_parts', [original])
        assert sum(entry['file_bytes'] for entry in entries) == original['file_bytes']
        for number, entry in enumerate(entries, 1):
            filename = entry['file_name']
            assert filename == (f'{name}.part{number:03}' if len(entries) > 1 else name)
            assert filename not in assets and entry['planned_asset_url'] == ASSET_ROOT + filename
            path = DIRECTORY / filename
            assert not path.is_symlink() and path.is_file() and path.stat().st_size == entry['file_bytes']
            assets[filename] = entry
    assert len(assets) == 9
    return assets


def main():
    """Check the plan offline or use the bounded draft-only uploader in a private workspace."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--upload', action='store_true')
    options = parser.parse_args()
    assets = plan()
    print(f"{len(assets)} assets; {sum(entry['file_bytes'] for entry in assets.values())} bytes", flush=True)
    if options.upload:
        revision = transfer.read_git(['rev-parse', '--verify', TARGET + '^{commit}']).decode().strip()
        receipt = receipt_path().with_name(TAG + '-draft.json')
        upload_batch(TAG, revision, DIRECTORY, assets, receipt, True, len(assets), 2, CensusSummaryRelease)


if __name__ == '__main__':
    main()
