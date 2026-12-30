"""Link a frozen reconciliation worklist to exact validated coordinator receipts.

The output is private selection evidence, not a release manifest or a claim
that the original package, payload, or transformation has been verified.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import sqlite3
import tempfile



def checkpoint_receipt(work, record, checkpoints):
    """Verify small committed checkpoint receipts, never rehash payloads."""
    path = PurePosixPath(record['manifest'])
    if path.is_absolute() or '..' in path.parts or len(path.parts) < 2:
        raise ValueError('Unsafe candidate manifest path')
    family = path.parts[0]
    if family not in checkpoints:
        manifest = work / family / 'MANIFEST.json'
        entries = json.loads(manifest.read_text())['tables'] if manifest.is_file() else []
        checkpoints[family] = {entry['manifest']: entry for entry in entries}
        if len(entries) != len(checkpoints[family]):
            raise ValueError('Repeated checkpoint manifest path')
    entry = checkpoints[family].get(str(PurePosixPath(*path.parts[1:])))
    if entry is None:
        return 'no_validation_receipt'
    expected = (record['table_id'], record['fingerprint'], record['rows'], record['disposition'])
    actual = tuple(entry.get(key) for key in ('table_id', 'build_fingerprint', 'row_count', 'disposition'))
    if (actual != expected or entry.get('state') not in ('complete', 'complete_with_limitations')
            or hashlib.sha256((work / path).read_bytes()).hexdigest() != entry.get('manifest_sha256')):
        return 'checkpoint_conflict'
    record['checkpoint'] = family + '/MANIFEST.json'
    return 'checkpoint_bound'

def bind(work):
    stats = Counter()
    receipts = {}
    with sqlite3.connect((work / 'parallel_batches.sqlite3').as_uri() + '?mode=ro', uri=True) as db:
        for family, task, rows, disposition, payload in db.execute(
            "SELECT family,task_id,rows,disposition,payload FROM jobs WHERE state='validated'"
        ):
            record = json.loads(payload)
            relative = PurePosixPath(record['manifest'])
            if (PurePosixPath(family).parts != (family,) or family in ('.', '..')
                    or relative.is_absolute() or '..' in relative.parts):
                raise ValueError('Unsafe coordinator receipt path')
            key = (task, str(PurePosixPath(family + '-batch') / relative))
            receipts[key] = (family, rows, disposition)
    native = {}
    for family in ('population', 'geography'):
        latest = {}
        with (work / f'{family}-jobs.jsonl').open() as stream:
            for line in stream:
                row = json.loads(line)
                latest[row['task_id']] = row
        for task, row in latest.items():
            if row['state'] != 'validated':
                continue
            relative = PurePosixPath(row['manifest'])
            if relative.is_absolute() or '..' in relative.parts:
                raise ValueError('Unsafe native journal manifest path')
            native[task, str(PurePosixPath(family + '-batch') / relative)] = row
    output = work / 'validated-receipt-bindings.jsonl'
    seen = set()
    checkpoints = {}
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf8', dir=work, delete=False) as dest:
        pending = Path(dest.name)
        with (work / 'output-reconciliation.jsonl').open(encoding='utf8') as source:
            for line in source:
                record = json.loads(line)
                if record['state'] != 'candidate':
                    continue
                key = record['table_id'], record['manifest']
                receipt = receipts.get(key)
                if receipt is None:
                    state = checkpoint_receipt(work, record, checkpoints)
                    journal = native.get(key)
                    if state == 'no_validation_receipt' and journal is not None:
                        if (journal['rows'] != record['rows']
                                or journal.get('disposition', record['disposition']) != record['disposition']
                                or journal.get('build_fingerprint', record['fingerprint']) != record['fingerprint']):
                            state = 'receipt_conflict'
                        else:
                            state = 'receipt_bound'
                            record['family'] = PurePosixPath(record['manifest']).parts[0].removesuffix('-batch')
                elif receipt[1:] != (record['rows'], record['disposition']):
                    state = 'receipt_conflict'
                else:
                    state = 'receipt_bound'
                    seen.add(key)
                    record['family'] = receipt[0]
                stats[state] += 1
                record['receipt_binding'] = state
                dest.write(json.dumps(record, sort_keys=True) + '\n')
        for task, manifest in sorted(receipts.keys() - seen):
            stats['validated_receipt_not_bound'] += 1
            dest.write(json.dumps(dict(table_id=task, manifest=manifest,
                                       receipt_binding='validated_receipt_not_bound')) + '\n')
    pending.replace(output)
    return dict(stats)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    print(json.dumps(bind(parser.parse_args().work.resolve()), sort_keys=True))
