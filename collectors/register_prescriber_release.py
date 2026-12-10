"""Register a verified public Medicare Part D Release without uploading or fetching data."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from publish_provider_of_services import atomic_json
from release_original import EXTERNAL_KEYS, REMOTE_CHECK
from upload_prescriber_originals_private import (ENDPOINT, LABEL, PRODUCT, REFERENCE, ROOT, ROW,
                                                TAG, RequestPacer, metadata, plan, transfer,
                                                validate_release)

MANIFEST = 'manifest.json'
SNAPSHOT = ROOT / 'snapshots' / LABEL
DIRECTORY = SNAPSHOT / ROW
ASSET_FIELDS = ('name', 'size', 'digest', 'id', 'browser_download_url', 'state')


def register(prior_receipt, upload_ids_only):
    """Check signed-out GitHub metadata against staging and reconstruction before indexing."""
    prior = json.loads(prior_receipt.read_bytes())
    if upload_ids_only:
        # Pin release identity to the prior published verification, not the failed job.
        existing = json.loads((DIRECTORY / REMOTE_CHECK).read_bytes())
        prior = {'tag': existing['tag'], 'release_id': existing['release_id'], 'assets': prior}
    records = plan()
    revision = next(iter(records.values()))['collector']['commit']
    pacer = RequestPacer()
    reference = metadata(REFERENCE, pacer)['object']
    assert reference['type'] == 'commit' and reference['sha'] == revision
    release = metadata(ENDPOINT, pacer)
    assets = validate_release(release, revision, records)
    assert assets == prior['assets'] and records.keys() == assets.keys()
    assert (TAG, release['id']) == (prior['tag'], prior['release_id'])
    if not upload_ids_only:
        assert release['published_at'] == prior['release_published_utc']
    evidence = dict(endpoint=ENDPOINT, checked_utc=datetime.now(timezone.utc).isoformat(),
                    tag=TAG, target=revision, release_id=release['id'], assets={})
    source = json.loads((DIRECTORY / MANIFEST).read_bytes())
    snapshot = json.loads((SNAPSHOT / MANIFEST).read_bytes())
    assert snapshot['files'][ROW+'/'+MANIFEST] == transfer.file_digest(DIRECTORY / MANIFEST)
    updates = {}
    for asset in release['assets']:
        name = asset['name']
        evidence['assets'][name] = {key: asset[key] for key in ASSET_FIELDS}
        record = records[name]
        year = record['coverage_start'][:4]
        checks = json.loads((DIRECTORY / ('address-'+year) / 'verification.json').read_bytes())
        assert checks['original_sha256'] == checks['reconstructed_csv_sha256'] == record['sha256']
        assert checks['byte_reconstruction_matches_original'] and checks['records'] == record['csv_profile']['records']
        record.update(publication_status='published Release asset', asset_url=asset['browser_download_url'],
                      release_asset_id=asset['id'], release_published_utc=release['published_at'],
                      staging_path=str(Path(LABEL) / PRODUCT / name))
        external = {key: record[key] for key in EXTERNAL_KEYS}
        if name in source['external_originals']:
            assert source['external_originals'][name] == external
        else:
            source['external_originals'][name] = external
            updates[name+'.sidecar.json'] = record
    print(f'{len(updates)} new sidecars; {len(assets)} verified public assets')
    updates[REMOTE_CHECK] = evidence
    for filename, content in updates.items():
        atomic_json(DIRECTORY / filename, content)
        digest = transfer.file_digest(DIRECTORY / filename)
        source['files'][filename] = digest
        snapshot['files'][ROW+'/'+filename] = digest
    atomic_json(DIRECTORY / MANIFEST, source)
    snapshot['files'][ROW+'/'+MANIFEST] = transfer.file_digest(DIRECTORY / MANIFEST)
    atomic_json(SNAPSHOT / MANIFEST, snapshot)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('verification_receipt', type=Path)
    parser.add_argument('--upload-ids-only', action='store_true', help='Reconcile a completed upload after a failed roster check')
    arguments = parser.parse_args()
    register(arguments.verification_receipt, arguments.upload_ids_only)
