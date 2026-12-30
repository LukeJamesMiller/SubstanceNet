"""Preflight selected artifact identities against frozen asset records (not package proof)."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sqlite3
from tempfile import NamedTemporaryFile


def run(work):
    counts = Counter()
    with sqlite3.connect((work / 'inputs/catalog.sqlite3').as_uri() + '?mode=ro', uri=True) as db:
        assets = {}
        for (payload,) in db.execute("SELECT payload FROM records WHERE catalog='assets'"):
            row = json.loads(payload)
            key = row['asset_id']
            identity = (row.get('sha256'), row.get('size_bytes'))
            if key in assets and assets[key] != identity:
                raise ValueError(f'Conflicting frozen asset identity: {key}')
            assets[key] = identity
    with NamedTemporaryFile(mode='w', dir=work, delete=False) as out:
        with (work / 'selected-candidate-builds.jsonl').open() as selections:
            for line in selections:
                row = json.loads(line)
                if not row['selected']:
                    continue
                manifest = json.loads((work / row['selected']['manifest']).read_text())
                artifact = manifest['descriptor']['artifact']
                asset = artifact.get('asset_id') or artifact['artifact_id']
                frozen = assets.get(asset)
                digest, size = artifact.get('sha256'), artifact.get('size')
                if frozen is None:
                    state = 'asset_unbound'
                elif any(a is not None and b is not None and a != b
                         for a,b in zip(frozen, (digest,size))):
                    state = 'identity_difference_requires_receipt'
                elif all(v is not None for v in (*frozen,digest,size)):
                    state = 'frozen_digest_and_size_match'
                else:
                    state = 'identity_incomplete_requires_receipt'
                counts[state] += 1
                out.write(json.dumps(dict(table_id=row['table_id'], asset_id=asset,
                                          state=state, frozen=frozen, sha256=digest, size_bytes=size)) + '\n')
    Path(out.name).replace(work / 'selected-origin-preflight.jsonl')
    return dict(counts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    print(json.dumps(run(parser.parse_args().work.resolve()), sort_keys=True))
