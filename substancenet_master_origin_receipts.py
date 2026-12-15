"""Bind unhashed selected census occurrences to exact cleanup receipt identities."""
import argparse
from collections import Counter
import json
from pathlib import Path, PurePosixPath
import sqlite3
from tempfile import NamedTemporaryFile


def run(work):
    counts = Counter()
    def db(name):
        return sqlite3.connect((work / 'inputs' / (name + '.sqlite3')).as_uri() + '?mode=ro', uri=True)
    with db('catalog') as catalog, db('restoration') as restoration, (
            work / 'selected-origin-preflight.jsonl').open() as rows, NamedTemporaryFile(
                mode='w', dir=work, delete=False) as out:
        for line in rows:
            row = json.loads(line)
            if row['state'] != 'identity_incomplete_requires_receipt':
                continue
            assets = [json.loads(p) for p, in catalog.execute(
                "SELECT payload FROM records WHERE catalog='assets' AND asset_id=?", (row['asset_id'],))]
            paths = {asset.get('evidence_reference') for asset in assets if asset.get('acquired')}
            ids = []
            if len(paths) == 1:
                source = next(iter(paths))
                if (source and source.startswith(('private-production/execution/', 'private-production/production-jobs/'))
                        and '..' not in PurePosixPath(source).parts):
                    path = '/mnt/substancenet_data/' + source.removeprefix('private-production/')
                    receipts = list(restoration.execute('SELECT receipt_id,sha256 FROM receipts '
                        'WHERE path=? AND size_bytes=? ORDER BY receipt_id', (path, row['size_bytes'])))
                    if {digest for _, digest in receipts} == {row['sha256']}:
                        ids = [receipt_id for receipt_id, _ in receipts]
            state = 'private_cleanup_receipt_bound' if ids else 'unresolved'
            counts[state] += 1
            out.write(json.dumps(dict(row, state=state, receipt_ids=ids)) + '\n')
    Path(out.name).replace(work / 'selected-origin-receipts.jsonl')
    return dict(counts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    print(json.dumps(run(parser.parse_args().work.resolve()), sort_keys=True))
