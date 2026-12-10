"""Stage verified 2012–2016 Census Summary File assets on the approved Q-031 draft."""
import argparse
import json
import os
from pathlib import Path

from lehd_release_batch_2019 import PrivateReleaseService, REPOSITORY, receipt_path, upload_batch
from register_acs_2016_nontract import ARCHIVE, RECORD_DIR, RELEASE_ROOT, SHA256, part_layout

TAG = 'first-2025-12-acs-summary-2016'
ORIGINALS = ('2016_ACS_Geography_Files.zip', '2016_5yr_Summary_FileTemplates.zip', ARCHIVE)
ACCESSORIES = Path.home() / 'substancenet-release-staging/first-2025-12/acs-summary-file/2016'
RECEIPT = 'acs-summary-2016-draft.json'
REVISION = '4ceb5971'  # Published before the ACS batch, not a publisher release date.


class CensusSummaryRelease(PrivateReleaseService):
    """Use the same draft-only transport, with the appropriate Census product label."""
    tag_prefix = TAG
    release_body = ('U.S. Census Bureau, 2012–2016 American Community Survey 5-Year Summary File. '
                    'Rejoin the ordered raw parts before opening the national non-tract archive.')


def prepare(parts, directory):
    """Link verified inputs within the production volume; do not duplicate or modify originals."""
    directory.mkdir(exist_ok=False)
    staged = {}
    for original in ORIGINALS:
        record = json.loads((REPOSITORY / RECORD_DIR / (original + '.json')).read_text())
        assert record['file_name'] == original and record['source_row'] == 47
        assert record['publication_status'] in ('staged only', 'staged privately only')
        if original == ARCHIVE:
            entries = record['ordered_parts']
            assert record['sha256'] == SHA256
            assert [(item['file_name'], item['file_bytes']) for item in entries] == list(part_layout())
            source = parts
        else:
            entries = [record]
            source = ACCESSORIES
        for item in entries:
            name = item['file_name']
            assert item['planned_asset_url'] == RELEASE_ROOT + name and name not in staged
            path = source / name
            assert path.is_file() and not path.is_symlink() and path.stat().st_size == item['file_bytes']
            os.link(path, directory / name)
            staged[name] = item
    return staged


def main():
    """Reuse the bounded transfer pool and write only one private receipt per batch."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('parts', type=Path)
    args = parser.parse_args()
    receipt = receipt_path().with_name(RECEIPT)
    directory = receipt.parent / 'upload-inputs'
    staged = prepare(args.parts.resolve(strict=True), directory)
    from lehd_origin_destination import transfer
    revision = transfer.read_git(['rev-parse', '--verify', REVISION + '^{commit}']).decode().strip()
    upload_batch(TAG, revision, directory, staged, receipt, True, len(staged), 2, CensusSummaryRelease)


if __name__ == '__main__':
    main()
