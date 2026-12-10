"""Register an incremental 2019 LEHD draft receipt offline; never publish a Release."""
import argparse
import json
from pathlib import Path

from lehd_release_batch_2019 import REPORT, STAGING, read_plan, require, write_receipt

REGISTERED = REPORT / 'drafts' / 'release-draft-2019.json'
RECEIPT_KEYS = {'tag', 'target_commit', 'draft_id', 'status', 'assets'}
ASSET_KEYS = {'id', 'size', 'digest'}
DRAFT_STATUS = 'draft; not published'


def register_receipt(candidate_path):
    """Compare the entire roster to the staged plan and retain every prior verified ID."""
    tag, revision, _, staged = read_plan(STAGING.resolve(strict=True))
    prior = json.loads(REGISTERED.read_text())
    candidate = json.loads(candidate_path.read_text())
    require(set(candidate) == RECEIPT_KEYS, 'Unexpected receipt fields')
    for key in RECEIPT_KEYS - {'assets'}:
        require(candidate[key] == prior[key], f'Draft identity changed: {key}')
    require(candidate['tag'] == tag and candidate['target_commit'] == revision
            and candidate['status'] == DRAFT_STATUS, 'Receipt does not match staged draft')
    roster = candidate['assets']
    for name, asset in prior['assets'].items():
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
    write_receipt(REGISTERED, tag, revision, {'id': prior['draft_id']}, roster)
    print(f'{len(roster)} verified draft assets, {size} bytes; {len(staged) - len(roster)} missing')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate_path', type=Path)
    register_receipt(parser.parse_args().candidate_path)
