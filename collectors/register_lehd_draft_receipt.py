"""Register an incremental annual LEHD draft receipt offline; never publish a Release."""
import argparse
import json
from pathlib import Path

from lehd_release_batch_2019 import REPORT, STAGING, YEAR, SUPPORTED_YEARS, read_plan, require, write_receipt

DRAFTS = REPORT / 'drafts'
RECEIPT_KEYS = {'tag', 'target_commit', 'draft_id', 'status', 'assets'}
ASSET_KEYS = {'id', 'size', 'digest'}
DRAFT_STATUS = 'draft; not published'


def register_receipt(candidate_path, year=YEAR):
    """Compare the entire roster to the staged plan and retain every prior verified ID."""
    tag, revision, _, staged = read_plan(STAGING.resolve(strict=True), year)
    registered = DRAFTS / f'release-draft-{year}.json'
    candidate = json.loads(candidate_path.read_text())
    require(set(candidate) == RECEIPT_KEYS, 'Unexpected receipt fields')
    require(type(candidate['draft_id']) is int and candidate['draft_id'] > 0, 'Invalid draft identity')
    prior_assets = {}
    if registered.exists():
        prior = json.loads(registered.read_text())
        for key in RECEIPT_KEYS - {'assets'}:
            require(candidate[key] == prior[key], f'Draft identity changed: {key}')
        prior_assets = prior['assets']
    require(candidate['tag'] == tag and candidate['target_commit'] == revision
            and candidate['status'] == DRAFT_STATUS, 'Receipt does not match staged draft')
    roster = candidate['assets']
    for name, asset in prior_assets.items():
        require(asset == roster.get(name), 'Previously verified draft asset changed')
    identities = set()
    size = 0
    for name, asset in roster.items():
        require(name in staged and set(asset) == ASSET_KEYS, 'Unexpected draft asset or fields')
        require(type(asset['id']) is int and asset['id'] > 0 and asset['id'] not in identities,
                'Invalid or duplicate asset ID')
        require(type(asset['size']) is int and asset['size'] == staged[name]['file_bytes']
                and asset['digest'] == 'sha256:' + staged[name]['sha256'], 'Draft asset mismatch')
        identities.add(asset['id'])
        size += asset['size']
    write_receipt(registered, tag, revision, {'id': candidate['draft_id']}, roster)
    print(f'{len(roster)} verified draft assets, {size} bytes; {len(staged) - len(roster)} missing')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate_path', type=Path)
    parser.add_argument('--year', choices=SUPPORTED_YEARS, default=YEAR)
    arguments = parser.parse_args()
    register_receipt(arguments.candidate_path, arguments.year)
