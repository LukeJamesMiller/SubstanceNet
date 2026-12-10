"""Merge a checked 2024 ACS publication package without replacing earlier editions."""
import argparse
import json
from pathlib import Path

from census_gazetteer import SNAPSHOTS, save_json
from publish_acs_2024_release import (ARCHIVE, DRAFT_HASH, DRAFT_PATH, NAMES, RECEIPTS, STAGING_PATH,
                                     TAG, TARGET, VERIFICATION, plan, publication, transfer)

ROW = 'row_47'
MANIFEST = 'manifest.json'
LABEL = 'first-2025-12'


def register(package):
    """Reconcile every public asset with its draft, Census receipt and signed-out byte check."""
    assert __debug__ and not package.is_relative_to(SNAPSHOTS.parent.resolve())
    draft = publication.read_pinned(DRAFT_PATH, DRAFT_HASH)
    evidence = json.loads((package / VERIFICATION).read_bytes())
    assert (evidence['tag'], evidence['target'], evidence['release_id'], evidence['draft_receipt_sha256']) == (
        TAG, TARGET, draft['draft_id'], DRAFT_HASH)
    expected = plan()
    publication.verify_assets(evidence['assets'], draft, expected, transfer, public=True)
    assert evidence['download_range_checks'].keys() == expected.keys()
    for name, entry in expected.items():
        assert evidence['download_range_checks'][name] == dict(status=206, bytes_read=1,
                                                              content_range=f"bytes 0-0/{entry['file_bytes']}")
    root = SNAPSHOTS / LABEL
    row = root / ROW
    index = json.loads((root / MANIFEST).read_bytes())
    manifest_body = (row / MANIFEST).read_bytes()
    assert publication.digest(manifest_body) == index['files'][ROW + '/' + MANIFEST]
    source = json.loads(manifest_body)
    originals = {name: json.loads((RECEIPTS / (name + '.json')).read_bytes()) for name in NAMES}
    files = publication.registration_files(index, originals, expected, evidence, archive_name=ARCHIVE,
                                          verification_name=VERIFICATION, staging_path=STAGING_PATH)
    assert {path.name for path in package.iterdir()} == files.keys()
    for name, body in files.items():
        assert (package / name).read_bytes() == body
        if name != MANIFEST:
            assert not (row / name).exists() and ROW + '/' + name not in index['files']
    edition = json.loads(files.pop(MANIFEST))
    for key in ('external_originals', 'split_release_originals', 'files'):
        assert source[key].keys().isdisjoint(edition[key])
        source[key].update(edition[key])
    for name, body in files.items():
        with (row / name).open('xb') as output:
            output.write(body)
        checksum = publication.digest((row / name).read_bytes())
        assert checksum == source['files'][name]
        index['files'][ROW + '/' + name] = checksum
    save_json(row / MANIFEST, source)
    index['files'][ROW + '/' + MANIFEST] = publication.digest((row / MANIFEST).read_bytes())
    save_json(root / MANIFEST, index)
    print('Registered nine assets for three Census originals. Earlier editions unchanged.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    register(parser.parse_args().package.resolve(strict=True))
