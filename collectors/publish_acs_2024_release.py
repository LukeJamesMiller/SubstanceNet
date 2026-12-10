"""Publish the verified 2020–2024 Summary File draft and save signed-out receipts."""
import argparse
import json
import os
from pathlib import Path

import publish_acs_2016_release as publication
from stage_acs_2024_release import NAMES, RECEIPTS, REPOSITORY, TAG, plan, transfer

DRAFT_PATH = RECEIPTS.parents[1] / 'drafts' / (TAG + '-draft.json')
DRAFT_HASH = 'da756b2f071d8cd84caa233cea52ee4f6b0daa108ab14ed040142894108092e0'
TARGET = '8a4f57e8703c8383c2841fa15a397395a26b8f6e'
VERIFICATION = 'public-release-verification-2024.json'
STAGING_PATH = Path('first-2025-12/acs-summary-file/2024')
ARCHIVE = '5YRData.zip'


def main():
    """Compare every staged asset identity before allowing the pinned draft to go public."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('check', 'publish', 'verify'))
    action = parser.parse_args().action
    assert __debug__
    draft = publication.read_pinned(DRAFT_PATH, DRAFT_HASH)
    assert draft['tag'] == TAG and draft['target_commit'] == TARGET
    assert draft['status'] == 'draft; not published' and draft['draft_id'] == 476156054
    expected = plan()
    assert expected.keys() == draft['assets'].keys()
    ids = set()
    for name, entry in expected.items():
        asset = draft['assets'][name]
        assert asset['digest'] == 'sha256:' + entry['sha256'] and asset['size'] == entry['file_bytes']
        assert asset['id'] not in ids and asset['id'] > 0
        ids.add(asset['id'])
    originals = {name: json.loads((RECEIPTS / (name + '.json')).read_bytes()) for name in NAMES}
    assert all(record['coverage_start'] == '2020-01-01' and record['coverage_end'] == '2024-12-31'
               for record in originals.values())
    print('Matched nine draft asset identities to three original receipts.', flush=True)
    if action == 'check':
        return
    workspace = Path(os.environ['SUBSTANCENET_JOB_DIR']).resolve(strict=True)
    assert not workspace.is_relative_to(REPOSITORY.resolve())
    if action == 'publish':
        publication.publish_if_draft(transfer.ReleaseService(), draft, expected, transfer)
    evidence = publication.verify_public(draft, expected, transfer, DRAFT_HASH)
    snapshot = json.loads((REPOSITORY / 'snapshots' / publication.SNAPSHOT / publication.MANIFEST).read_bytes())
    files = publication.registration_files(snapshot, originals, expected, evidence, archive_name=ARCHIVE,
                                           verification_name=VERIFICATION, staging_path=STAGING_PATH)
    destination = workspace / 'edition'
    destination.mkdir()
    for name, body in files.items():
        (destination / name).write_bytes(body)
    print('Verified nine signed-out range requests. Edition metadata:', destination, flush=True)


if __name__ == '__main__':
    main()
