"""Restore one ACS original from the frozen, audited Release route index."""
import argparse
import json
from pathlib import Path

from substancenet_master_catalog import (
    EVIDENCE_REVISION, ExactArtifactResolver, GitMetadataStore, VerifiedFileCache,
)


def split_receipt(original):
    return {
        'sha256': original['sha256'], 'size_bytes': original['bytes'],
        'destination': {'kind': 'github_split', 'parts': [
            {'kind': 'github_release', 'asset_id': part['release_asset_id'],
             'sha256': part['sha256'], 'size_bytes': part['file_bytes']}
            for part in original['ordered_members']
        ]},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--routes', type=Path, required=True)
    parser.add_argument('--original', required=True)
    args = parser.parse_args()
    routes = json.loads(args.routes.read_text())
    if (routes['input_revision'] != EVIDENCE_REVISION or
            routes['state'] != 'frozen_routes_bound_payloads_unverified'):
        parser.error('Expected audited frozen ACS routes')
    original = routes['originals'][args.original]
    cache = VerifiedFileCache(args.cache)
    resolver = ExactArtifactResolver(GitMetadataStore(args.repo, cache), None, allow_network=True)
    try:
        path = resolver.restore(split_receipt(original))
        print(json.dumps({'original': args.original, 'sha256': original['sha256'],
                          'size_bytes': original['bytes'], 'cache_path': str(path),
                          'state': 'restored_verified'}))
    finally:
        resolver.close()


if __name__ == '__main__':
    main()
