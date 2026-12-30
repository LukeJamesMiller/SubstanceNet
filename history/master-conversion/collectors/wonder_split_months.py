"""Split remaining D176 combined monthly windows after observed multimonth failures."""
import argparse
import json
from wonder_browser import OUTCOMES
from wonder_batch import COMPLETED, PLAN, RECORDS, save_plan

REASON = ('The January–June and January–March 2018 downloads timed out. The April–June '
          'query returned HTTP 400 and no export. One-month national exports succeeded.')


def split_remaining(outcome):
    """Retain the failed receipt and preserve the planned observations without overlap."""
    manifest = json.loads(PLAN.read_text())
    revised = []
    width = 1 if outcome == 'drug-and-alcohol' else 2
    reason = ('The nationwide 2018 monthly suicide year returned HTTP 400 and did not '
              'produce a download within 180 seconds.') if outcome == 'suicide' else REASON
    if OUTCOMES[outcome][1]:
        reason = ('The nationwide January–December 2018 monthly any-opioid query returned '
                  'HTTP 400. No TSV was delivered within 180 seconds. All single-drug '
                  'series use the same county-month grouping with zeros and suppression shown. '
                  'Changing the multiple-cause filter does not reduce the requested dimensions.')
    for job in manifest['jobs']:
        prefix = (job['database'], job['outcome'], job['frequency'])
        if (prefix != ('D176', outcome, 'monthly') or job['state'] == COMPLETED
                or int(job['end'][-2:]) - int(job['start'][-2:]) < width):
            revised.append(job)
            continue
        if job['state'] == 'failed':
            receipt = RECORDS / (job['job_id'] + '.json')
            archived = receipt.with_name(receipt.stem + '-window-failed.json')
            assert not archived.exists()
            receipt.rename(archived)
            job['failed_window_receipt'] = str(archived.relative_to(RECORDS.parents[1]))
            del job['receipt']
        for number in range(int(job['start'][-2:]), int(job['end'][-2:])+1, width):
            month = f'{number:02}'
            period = job['start'][:5]+month
            revised.append(dict(job, job_id=job['job_id'][:-2]+month, state='pending',
                                start=period, end=job['start'][:5]+f'{min(number+width-1,int(job["end"][-2:])):02}', split_reason=reason))
    identifiers = {job['job_id'] for job in revised}
    assert len(identifiers) == len(revised)
    assert sum(job['database']=='D176' and job['outcome']==outcome and job['frequency']=='monthly'
               for job in revised) == 96 // width
    manifest['jobs'] = revised
    save_plan(manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--outcome', choices=list(OUTCOMES), default='drug-and-alcohol')
    split_remaining(parser.parse_args().outcome)
