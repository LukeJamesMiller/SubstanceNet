"""Resume a finite set of authorized county browser exports. Payloads stay private."""
import argparse
from hashlib import sha256
import json
import time

from wonder_browser import PRIVATE, RECORDS, inspect

PLAN = RECORDS / 'job-plan.json'
COMPLETED = 'validated-private-original'


def save_plan(manifest):
    """Replace job state atomically after every query, including failed queries."""
    temporary = PLAN.with_suffix('.tmp')
    temporary.write_text(json.dumps(manifest, indent=2) + '\n')
    temporary.replace(PLAN)


def run_batch(limit, frequency, outcome):
    """Skip completed jobs. Refuse to overwrite or resubmit an unregistered original."""
    manifest = json.loads(PLAN.read_text())
    started = time.monotonic()
    finished = 0
    for job in manifest['jobs']:
        if (job['database'], job['outcome'], job['frequency']) != ('D176', outcome, frequency):
            continue
        if job['state'] == COMPLETED:
            continue
        identifier = job['job_id']
        path = PRIVATE / (identifier + '.tsv')
        if path.exists():
            raise FileExistsError(f'Inspect the unregistered private original before resuming {identifier}')
        receipt = RECORDS / (identifier + '.json')
        if receipt.exists() and job['state'] == 'failed':
            # Keep the prior response when resuming a failed query after a cooldown.
            history = job.setdefault('failed_receipts', [])
            archived = receipt.with_name(receipt.stem + f'-attempt-{len(history)+1}.json')
            assert not archived.exists()
            receipt.rename(archived)
            history.append(str(archived.relative_to(RECORDS.parents[1])))
            save_plan(manifest)
        job['receipt'] = 'collection_records/wonder/' + receipt.name
        print(f'{identifier}: starting after {time.monotonic()-started:.1f}s', flush=True)
        try:
            months = (int(job['start'][-2:]), int(job['end'][-2:])) if frequency == 'monthly' else None
            inspect(job['database'], receipt, True, int(job['start'][:4]), False, months, outcome)
            evidence = json.loads(receipt.read_text())
            assert evidence['stage'] == 'validated export'
            assert path.stat().st_size == evidence['file_bytes']
            assert sha256(path.read_bytes()).hexdigest() == evidence['sha256']
        except Exception:
            job['state'] = 'failed'
            save_plan(manifest)
            raise
        job['state'] = COMPLETED
        save_plan(manifest)
        finished += 1
        print(f'{identifier}: privately staged; {finished} jobs in {time.monotonic()-started:.1f}s', flush=True)
        if finished == limit:
            break


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--limit', type=int, required=True)
    parser.add_argument('--frequency', choices=['annual','monthly'], default='annual')
    parser.add_argument('--outcome', choices=['drug-and-alcohol','suicide'], default='drug-and-alcohol')
    options = parser.parse_args()
    if options.limit < 1:
        parser.error('limit must be positive')
    run_batch(options.limit, options.frequency, options.outcome)
