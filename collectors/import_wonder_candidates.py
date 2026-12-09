"""Stage only reviewed CDC WONDER exports for coordinator registration."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from register_wonder import PLAN, RECORDS, ROOT, encode, store

STAGING = Path('/mnt/substancenet_data/wonder-originals')
WORKSPACES = Path('/mnt/substancenet_data/production-jobs')
SUCCESS = 'validated-private-original'


def stage(review_path):
    """Check the approved window and verified file identities before updating its state."""
    assert review_path.resolve().is_relative_to(WORKSPACES)
    review = json.loads(review_path.read_bytes())
    assert review['unresolved_attempt'] is None and review['exports']
    plan = json.loads(PLAN.read_bytes())
    jobs = {job['job_id']: job for job in plan['jobs']}
    STAGING.mkdir(mode=0o700, exist_ok=True)
    for candidate in review['exports']:
        identifier = candidate['job']['job_id']
        job = jobs[identifier]
        assert job['state'] in ('pending', SUCCESS)
        assert all(job[key] == value for key, value in candidate['job'].items())
        directory = Path(candidate['attempt']).resolve(strict=True)
        assert directory.is_relative_to(WORKSPACES) and directory.parent.name == 'attempts'
        receipt = directory / 'receipt.json'
        original = directory / (identifier + '.tsv')
        assert original.resolve() == original == Path(candidate['original'])
        assert receipt.resolve() == receipt == Path(candidate['receipt'])
        receipt_bytes = receipt.read_bytes()
        metadata = json.loads(receipt_bytes)
        assert sha256(receipt_bytes).hexdigest() == candidate['receipt_sha256']
        content = original.read_bytes()
        assert sha256(content).hexdigest() == metadata['sha256'] == candidate['original_sha256']
        assert len(content) == metadata['file_bytes'] == candidate['original_bytes']
        assert metadata['job'] == candidate['job'] and metadata['file_name'] == original.name
        destination = RECORDS / (identifier + '.json')
        assert destination.relative_to(ROOT) == Path(candidate['destination_receipt'])
        store(STAGING / original.name, content)
        store(destination, receipt_bytes)
        job.update(state=SUCCESS, receipt=str(destination.relative_to(ROOT)))
        print(identifier, metadata['rows'], 'rows;', len(content), 'bytes')
    temporary = PLAN.with_suffix('.incoming')
    with temporary.open('xb') as stream:
        stream.write(encode(plan))
    temporary.replace(PLAN)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('review', type=Path)
    stage(parser.parse_args().review)
