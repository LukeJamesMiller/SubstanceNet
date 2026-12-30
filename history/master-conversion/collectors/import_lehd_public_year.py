"""Register private publication outputs against verified staging and draft receipts."""
import argparse
import json
import shutil
from pathlib import Path

from lehd_origin_destination import ROOT, REPORT, STAGING, transfer
from lehd_release_batch_2019 import FIRST_SNAPSHOT, SUPPORTED_YEARS, YEAR, read_plan
from publish_provider_of_services import atomic_json
from release_original import EXTERNAL_KEYS

ROW = 'row_56'
MANIFEST = 'manifest.json'
SIDECAR = '.sidecar.json'
SNAPSHOT = ROOT / 'snapshots' / FIRST_SNAPSHOT
DRAFT_DIRECTORY = REPORT / 'drafts'


def register(candidate, year):
    """Validate every candidate before adding sidecars and updating the two indexes."""
    tag, revision, directory, staged = read_plan(STAGING.resolve(strict=True), year)
    draft = json.loads((DRAFT_DIRECTORY / f'release-draft-{year}.json').read_text())
    assert (tag, revision) == (draft['tag'], draft['target_commit'])
    delta = json.loads((candidate / MANIFEST).read_text())
    assert delta['external_originals'].keys() == draft['assets'].keys() == staged.keys()
    files = {name + SIDECAR for name in staged}
    assert delta['files'].keys() == files
    assert {path.name for path in candidate.iterdir()} == files | {MANIFEST}
    destination = SNAPSHOT / ROW
    manifest = json.loads((destination / MANIFEST).read_text())
    snapshot = json.loads((SNAPSHOT / MANIFEST).read_text())
    for name, record in staged.items():
        path = candidate / (name + SIDECAR)
        assert transfer.file_digest(path) == delta['files'][path.name]
        receipt = json.loads(path.read_text())
        asset = draft['assets'][name]
        assert asset['digest'] == 'sha256:' + record['sha256'] and asset['size'] == record['file_bytes']
        expected = dict(record, asset_url=record['planned_asset_url'], release_asset_id=asset['id'],
                        publication_status='published Release asset', release_published_utc=receipt['release_published_utc'],
                        staging_path=str((directory / name).relative_to(STAGING.resolve())))
        assert expected == receipt and receipt['release_published_utc'].endswith('Z')
        assert delta['external_originals'][name] == {key: receipt[key] for key in EXTERNAL_KEYS}
        if (destination / path.name).exists():
            assert transfer.file_digest(destination / path.name) == delta['files'][path.name]
    for filename, digest in delta['files'].items():
        path = destination / filename
        shutil.copyfile(candidate / filename, path)
        assert transfer.file_digest(path) == digest
        snapshot['files'][ROW + '/' + filename] = digest
    manifest['files'].update(delta['files'])
    manifest['external_originals'].update(delta['external_originals'])
    atomic_json(destination / MANIFEST, manifest)
    snapshot['files'][ROW + '/' + MANIFEST] = transfer.file_digest(destination / MANIFEST)
    atomic_json(SNAPSHOT / MANIFEST, snapshot)
    print(f'{year}: verified {len(files)} sidecars; {len(manifest["external_originals"])} registered originals')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--year', choices=SUPPORTED_YEARS, default=YEAR)
    arguments = parser.parse_args()
    register(arguments.candidate, arguments.year)
