"""Register completed private workplace groups in staging, not in the snapshot."""
import argparse
import json
import os
from pathlib import Path

from lehd_origin_destination import REPORT, STAGING, transfer

SNAPSHOT = 'first-2025-12'
REPORT_ONLY = {'block_pair_records', 'publication_status', 'planned_asset_url'}


def install(source, destination, digest=None):
    """Keep an immutable staging link or a byte-identical small metadata copy."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    if digest is None:
        transfer.safe_write(destination, source.read_bytes())
    elif destination.exists():
        assert transfer.file_digest(destination) == digest
    else:
        os.link(source, destination)


def register(workspace, year):
    """Check each complete roster against the inventory before recording the group."""
    inventory = transfer.release_groups(transfer.source_assets(), SNAPSHOT)[year]
    local = workspace / 'staging' / SNAPSHOT
    reports = workspace / 'reports' / SNAPSHOT
    originals, metadata = transfer.paths_for(local, year)
    dest_originals, dest_metadata = transfer.paths_for(STAGING / SNAPSHOT, year)
    notices = Path('source-notices') / year
    groups = sorted(reports.glob(f'*-{year}.json'))
    assert groups, 'No completed workplace reports'
    for group in groups:
        workplace = group.stem.split('-')[0]
        records = json.loads(group.read_bytes())
        expected = {asset['filename']: asset for asset in inventory if asset['workplace'] == workplace}
        assert len(records) == len(expected) == 12
        assert {record['file_name'] for record in records} == expected.keys()
        version = metadata / f'{workplace}-version.txt'
        receipt = version.with_suffix('.receipt.json')
        version_record = json.loads(receipt.read_bytes())
        assert transfer.file_digest(version) == version_record['sha256']
        assert version.stat().st_size == version_record['bytes']
        documents = [receipt, version]
        for record in records:
            name = record['file_name']
            original = originals / name
            sidecar = metadata / (name + '.sidecar.json')
            checksum = metadata / (name[:-3] + '.sha256sum')
            assert record['release'] == version.read_text().strip()
            assert record['source_address'] == expected[name]['url']
            assert record['planned_asset_url'] == expected[name]['asset_url']
            assert record['snapshot'] == SNAPSHOT and record['source_row'] == 56
            assert record['publication_status'] == 'staged only' and record['block_pair_records'] >= 0
            assert json.loads(sidecar.read_bytes()) == {key: value for key, value in record.items() if key not in REPORT_ONLY}
            assert transfer.file_digest(checksum) == record['publisher_checksum_file_sha256']
            assert checksum.read_text().split() == [record['publisher_checksum_decompressed_sha256'], name[:-3]]
            assert original.stat().st_size == record['file_bytes'] and transfer.file_digest(original) == record['sha256']
            install(original, dest_originals / name, record['sha256'])
            install(sidecar, dest_metadata / sidecar.name)
            documents.append(checksum)
        for document in documents:
            assert (reports / notices / document.name).read_bytes() == document.read_bytes()
            install(document, dest_metadata / document.name)
            install(document, REPORT / SNAPSHOT / notices / document.name)
        install(group, REPORT / SNAPSHOT / group.name)
        print(group.name, len(records), sum(record['file_bytes'] for record in records),
              sum(record['block_pair_records'] for record in records))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workspace', type=Path)
    parser.add_argument('year')
    arguments = parser.parse_args()
    register(arguments.workspace, arguments.year)
