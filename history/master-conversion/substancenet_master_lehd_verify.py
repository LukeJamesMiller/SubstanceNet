"""Verify frozen LEHD wide parts and journal private integration receipts."""
import json
import shutil
import sqlite3
import sys
from pathlib import Path

import pyarrow.parquet as pq
from substancenet_master_catalog import (
    ExactArtifactResolver, GitMetadataStore, RestorationIndex,
    VerifiedFileCache, atomic_json,
)


def run(repo, work):
    inputs = work / 'inputs'
    db = sqlite3.connect(inputs / 'catalog.sqlite3')
    cache = VerifiedFileCache(inputs / 'cache')
    store = GitMetadataStore(repo, cache)
    store.restoration_resolver = ExactArtifactResolver(
        store, RestorationIndex(inputs / 'restoration.sqlite3'), allow_network=True)
    journal = sqlite3.connect(work / 'lehd-wide-verification.sqlite3')
    journal.execute('CREATE TABLE IF NOT EXISTS parts (id TEXT PRIMARY KEY, receipt TEXT)')
    progress_path = work / 'progress.json'
    progress = json.loads(progress_path.read_text())
    count = size = records = 0
    issues = []
    def report():
        progress['activity'] = 'Verify frozen LEHD wide payloads and footer contracts'
        progress['workers'] = []
        progress['lehd_wide_verification'] = dict(parts=count, bytes=size, records=records, issues=issues)
        progress['resources']['disk_free_bytes'] = shutil.disk_usage(work).free
        atomic_json(progress_path, progress)

    for i, line in enumerate((work / 'lehd-wide-bindings.jsonl').open(), 1):
        part = json.loads(line)
        aid = part['asset_id']
        asset = json.loads(db.execute("SELECT payload FROM records WHERE catalog='assets' AND identity=?", (aid,)).fetchone()[0])
        try:
            path = store.file(asset['evidence_reference'], sha256=part['sha256'], size_bytes=part['size_bytes'])
            verification = cache.verification(path)
            previous = journal.execute('SELECT receipt FROM parts WHERE id=?', (aid,)).fetchone()
            if not previous or json.loads(previous[0])['verification'] != verification:
                metadata = pq.ParquetFile(path).metadata
                if metadata.num_rows != part['records'] or metadata.schema.names != part['ordered_source_fields']:
                    raise ValueError('Parquet footer differs from frozen binding')
                journal.execute('INSERT OR REPLACE INTO parts VALUES (?,?)', (aid, json.dumps(dict(part, materialization=str(path), verification=verification))))
                journal.commit()
            count += 1
            size += part['size_bytes']
            records += part['records']
        except Exception as error:
            issues.append(dict(task_id=part['table_id'], message=str(error), disposition='repair_pending'))
        if i % 25 == 0:
            report()
    report()


if __name__ == '__main__':
    run(Path(sys.argv[1]), Path(sys.argv[2]))
