"""Join FCC terminal metadata selectors to content-verified frozen manifests."""
import argparse
from collections import Counter
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import subprocess
from tempfile import NamedTemporaryFile

REV = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'
PREFIX = 'snapshots/first-2025-12/row_50/api-pages/'
SELECTOR = re.compile(r'(0|[1-9][0-9]*)/terminal/(response|metadata_identity)')


def bind(repo, work):
    counts = Counter()
    with sqlite3.connect((work / 'inputs/catalog.sqlite3').as_uri() + '?mode=ro', uri=True) as db:
        @lru_cache(maxsize=32)
        def manifest(asset_id):
            (payload,) = db.execute("SELECT payload FROM records WHERE catalog='assets' AND source_row=50 AND identity=?", (asset_id,)).fetchone()
            a = json.loads(payload)
            path = a['evidence_reference']
            if not re.fullmatch(re.escape(PREFIX) + r'[a-z0-9]+-[a-z0-9]+\.json', path):
                raise ValueError('Unexpected manifest path')
            blob = subprocess.check_output(['git', '-C', str(repo), 'show', f'{REV}:{path}'])
            if len(blob) != a['size_bytes'] or hashlib.sha256(blob).hexdigest() != a['sha256']:
                raise ValueError('Frozen manifest differs from catalog bytes')
            return path, a['sha256'], a['size_bytes'], json.loads(blob)

        with NamedTemporaryFile(mode='w', encoding='utf8', dir=work, delete=False) as out:
            temp = Path(out.name)
            try:
                with (work / 'remaining-table-work.jsonl').open() as candidates:
                    for line in candidates:
                        row = json.loads(line)
                        match = SELECTOR.fullmatch(row.get('name') or '')
                        if row['source_row'] != 50 or not match:
                            continue
                        index, key = match.groups()
                        ref = {k: row[k] for k in ('table_id', 'asset_id', 'schema_id', 'source_row')}
                        try:
                            path, digest, size, value = manifest(row['asset_id'])
                            partition = value['partitions'][int(index)]
                            terminal = partition['terminal']
                            metadata = terminal[key]
                            expected_keys = ({'bytes', 'content_encoding', 'ended_utc', 'headers',
                                              'http_status', 'started_utc', 'status'} if key == 'response'
                                             else {'columns', 'dataset_id', 'rowsUpdatedAt'})
                            if (not isinstance(metadata, dict) or set(metadata) != expected_keys
                                    or type(terminal['rows']) is not int or terminal['rows'] < 0):
                                raise ValueError('Unexpected terminal metadata structure')
                            ref.update(state='terminal_metadata_bound', revision=REV, path=path,
                                       sha256=digest, size_bytes=size, partition_id=partition['id'],
                                       json_pointer=f'/partitions/{index}/terminal/{key}', terminal_rows=terminal['rows'], metadata_role=key)
                        except (KeyError, IndexError, TypeError, ValueError, subprocess.CalledProcessError) as exc:
                            ref.update(state='unresolved', reason=str(exc))
                        counts[ref['state']] += 1
                        out.write(json.dumps(ref, sort_keys=True) + '\n')
                out.flush()
                temp.replace(work / 'fcc-terminal-bindings.jsonl')
            finally:
                temp.unlink(missing_ok=True)
    return dict(counts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repo', type=Path)
    parser.add_argument('work', type=Path)
    args = parser.parse_args()
    print(json.dumps(bind(args.repo.resolve(), args.work.resolve())))
