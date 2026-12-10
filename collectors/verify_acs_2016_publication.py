"""Check the published ACS county edition from Git and saved public asset receipts, offline."""
import json
import subprocess
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
SOURCE = Path('snapshots/first-2025-12/row_47')
EDITION = SOURCE / '2012-2016'
PUBLIC_REF = 'origin/main'
EXPECTED_JURISDICTIONS = 52
EXPECTED_SEQUENCES = 122


def published_json(path):
    """Read a committed document rather than unregistered staging metadata."""
    body = subprocess.check_output(['git', 'show', f'{PUBLIC_REF}:{path}'], cwd=REPOSITORY)
    return json.loads(body)


def verify():
    """Match external identities and the complete county output roster before reclamation."""
    manifest = published_json(SOURCE / 'manifest.json')
    verification = published_json(SOURCE / 'public-release-verification.json')
    assets = manifest['external_originals']
    assert len(assets) == 6 and set(assets) == set(verification['assets'])
    for name, entry in assets.items():
        asset = verification['assets'][name]
        assert asset['digest'] == 'sha256:' + entry['sha256'] and asset['size'] == entry['file_bytes']
        assert asset['state'] == 'uploaded' and asset['id'] == entry['release_asset_id']
        assert asset['browser_download_url'] == entry['asset_url']
        assert verification['download_range_checks'][name]['content_range'] == f"bytes 0-0/{asset['size']}"
        assert verification['download_range_checks'][name]['status'] == 206
    archive_name, split = next(iter(manifest['split_release_originals'].items()))
    reassembly = published_json(SOURCE / split['reassembly_record'])
    assert reassembly['sha256'] == split['sha256'] and reassembly['file_bytes'] == split['file_bytes']
    assert [part['file_name'] for part in reassembly['ordered_parts']] == split['ordered_assets']
    for part in reassembly['ordered_parts']:
        assert part['sha256'] == assets[part['file_name']]['sha256']
    listing = subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', PUBLIC_REF, '--', str(SOURCE)], cwd=REPOSITORY, text=True)
    published = {Path(name).relative_to(SOURCE).as_posix() for name in listing.splitlines()}
    assert manifest['files'].keys() <= published
    originals = {name: entry for name, entry in assets.items() if name not in split['ordered_assets']}
    originals[archive_name] = split
    pairs = set()
    for name in sorted(published):
        if not name.startswith('2012-2016/batches/'):
            continue
        batch = published_json(SOURCE / name)
        assert set(batch['inputs']) == set(originals)
        for filename, original in originals.items():
            assert batch['inputs'][filename]['sha256'] == original['sha256']
        for jurisdiction, sequence in batch['completed']:
            assert (jurisdiction, sequence) not in pairs
            for kind in ('e', 'm'):
                assert f'2012-2016/{jurisdiction}/{sequence}/{kind}.csv.gz' in manifest['files']
            pairs.add((jurisdiction, sequence))
    assert len(pairs) == EXPECTED_JURISDICTIONS * EXPECTED_SEQUENCES
    assert len({jurisdiction for jurisdiction, sequence in pairs}) == EXPECTED_JURISDICTIONS
    assert len({sequence for jurisdiction, sequence in pairs}) == EXPECTED_SEQUENCES
    print(f'{len(assets)} public asset receipts; {len(originals)} originals; {len(pairs)} county sequence pairs on {PUBLIC_REF}')


if __name__ == '__main__':
    verify()
