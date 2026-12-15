"""Link a frozen reconciliation worklist to exact validated coordinator receipts.

The output is private selection evidence, not a release manifest or a claim
that the original package, payload, or transformation has been verified.
"""
import argparse
from collections import Counter
import json
from pathlib import Path, PurePosixPath
import sqlite3
import tempfile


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
    output = work / 'validated-receipt-bindings.jsonl'
    seen = set()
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
                    state = 'no_parallel_receipt'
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
