"""Compare the state purchase summaries to DEA's separately printed national totals."""
import csv
from collections import Counter
from decimal import Decimal
import gzip

COUNT_LABELS = {'BUYERS', 'NUMBER OF REGISTRANT SOLD TO', 'NUMBER OF REGISTRANTS SOLD TO'}
GRAMS = 'TOTAL GRAMS'
AVERAGE = 'AVG GRAMS'


def totals(stream):
    """Group only the additive printed columns for this diagnostic, never the averages."""
    result = Counter()
    for cell in csv.DictReader(stream):
        heading = cell['source_column']
        if heading == AVERAGE:
            continue
        assert heading in COUNT_LABELS or heading == GRAMS
        measure = 'count' if heading in COUNT_LABELS else 'grams'
        result[cell['business_activity'], cell['drug_code'], measure] += Decimal(cell['value'])
    return result


def compare(path):
    """Count unequal totals without replacing the source values in either table."""
    with gzip.open(path.with_suffix('.rpt5.long.csv.gz'), 'rt', newline='') as stream:
        states = totals(stream)
    with path.with_suffix('.rpt7.long.csv').open(newline='') as stream:
        national = totals(stream)
    shared = states.keys() & national.keys()
    different = Counter()
    for key in shared:
        if states[key] != national[key]:
            different[key[-1]] += 1
    return dict(shared_positions=len(shared), state_only_positions=len(states.keys()-shared),
                national_only_positions=len(national.keys()-shared), unequal_counts=different['count'],
                unequal_total_grams=different['grams'], note='Compare sums across printed jurisdictions. Never sum or recompute published averages.')
