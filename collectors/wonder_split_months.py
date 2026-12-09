"""Split remaining D176 combined monthly windows after observed multimonth failures."""
import json
from wonder_batch import COMPLETED, PLAN, RECORDS, save_plan

REASON = ('The January–June and January–March 2018 downloads timed out. The April–June '
          'query returned HTTP 400 and no export. One-month national exports succeeded.')


def split_remaining():
    """Retain the failed receipt and preserve the planned observations without overlap."""
    manifest = json.loads(PLAN.read_text())
    revised = []
    for job in manifest['jobs']:
        prefix = (job['database'], job['outcome'], job['frequency'])
        if (prefix != ('D176', 'drug-and-alcohol', 'monthly') or job['state'] == COMPLETED
                or job['start'] == job['end']):
            revised.append(job)
            continue
        if job['state'] == 'failed':
            receipt = RECORDS / (job['job_id'] + '.json')
            archived = receipt.with_name(receipt.stem + '-window-failed.json')
            assert not archived.exists()
            receipt.rename(archived)
            job['failed_window_receipt'] = str(archived.relative_to(RECORDS.parents[1]))
            del job['receipt']
        for number in range(int(job['start'][-2:]), int(job['end'][-2:])+1):
            month = f'{number:02}'
            period = job['start'][:5]+month
            revised.append(dict(job, job_id=job['job_id'][:-2]+month, state='pending',
                                start=period, end=period, split_reason=REASON))
    identifiers = {job['job_id'] for job in revised}
    assert len(identifiers) == len(revised)
    assert sum(job['database']=='D176' and job['outcome']=='drug-and-alcohol' and job['frequency']=='monthly'
               for job in revised) == 96
    manifest['jobs'] = revised
    save_plan(manifest)


if __name__ == '__main__':
    split_remaining()
