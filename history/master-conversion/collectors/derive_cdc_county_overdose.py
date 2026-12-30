"""Reshape two county measures, retaining every source field and suppression note."""
import argparse
from calendar import monthrange
from collections import Counter, defaultdict
import csv
from datetime import date
from decimal import Decimal
import gzip
import io
import json
import re
from functools import lru_cache

from cdc_county_overdose import CITATION, EVIDENCE, ORIGINAL, ROW, source_date
from census_gazetteer import SNAPSHOTS, digest, save_json
from check_gazetteer_codes import county_codes
from derive_gazetteer import LONG_HEADER

DEATHS = 'Provisional Drug Overdose Deaths'
PENDING = 'Percentage Of Records Pending Investigation'
NOTES = {'One or more data cells have counts between 1-9 and have been suppressed in accordance with NCHS confidentiality standards.',
         'Suppressed due to data quality.'}
TABLE = 'overdose-counts.csv.gz'


@lru_cache(maxsize=None)
def interval(ending):
    """Map a published month end to its full rolling 12-month interval."""
    last = source_date(ending)
    assert last.day == monthrange(last.year, last.month)[1]
    first = date(last.year-1+(last.month==12), last.month%12+1, 1)
    return first.isoformat(), last.isoformat()


def derive(label):
    """Check every parsed record against both long cells; never infer a suppressed count."""
    snapshot = SNAPSHOTS/label
    directory = snapshot/ROW
    original = directory/ORIGINAL
    manifest = json.loads((directory/'manifest.json').read_text())
    sidecar = json.loads((directory/(ORIGINAL+'.sidecar.json')).read_text())
    checksum = digest(original.read_bytes())
    assert checksum == manifest['files'][ORIGINAL] == sidecar['sha256']
    metadata = json.loads((EVIDENCE/'county-metadata.txt').read_bytes())
    columns = [column['name'] for column in metadata['columns']]
    context = [name for name in columns if name not in (DEATHS, PENDING)]
    dictionary = {}
    for column in metadata['columns']:
        name = column['name']
        if name in (DEATHS, PENDING):
            dictionary[name] = dict(source_name=name, definition=column['description'], unit='deaths' if name==DEATHS else 'percent')
    save_json(directory/'variables.json', dictionary)
    flags, notes, pairs, months = Counter(), Counter(), Counter(), Counter()
    names, identifiers = defaultdict(set), defaultdict(set)
    zeros = completeness = 0
    with original.open(encoding='utf-8-sig', newline='') as source, (directory/TABLE).open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0,compresslevel=4) as compressed, io.TextIOWrapper(compressed,encoding='utf-8',newline='') as text:
            writer = csv.writer(text)
            writer.writerow([*LONG_HEADER, 'source_row_number', *context])
            for number, record in enumerate(csv.DictReader(source), 1):
                start, end = interval(record['MonthEndingDate'])
                code, note = record['FIPS'], record['Footnote']
                assert code.isdigit() and 4 <= len(code) <= 5
                identifiers[end[:4]].add(code)
                names[code].add(record['COUNTYNAME'])
                pairs[(code,end)] += 1
                months[end] += 1
                assert int(record['Year']) == int(end[:4]) and int(record['Month']) == int(end[5:7])
                assert (not note and re.fullmatch(r'[0-9]+|[0-9]{1,3}(,[0-9]{3})+',record[DEATHS])) or (note in NOTES and record[DEATHS]=='')
                if note:
                    notes[note] += 1
                zeros += record[DEATHS]=='0'
                completeness += bool(record['HistoricalDataCompletenessNote'])
                for measure in dictionary:
                    value = record[measure]
                    flag = 'suppressed_by_source' if measure==DEATHS and note else 'provisional'
                    numeric = value.replace(',', '') if measure==DEATHS else value
                    assert flag=='suppressed_by_source' or Decimal(numeric).is_finite()
                    flags[flag] += 1
                    writer.writerow(('county',code,'not stated',start,end,measure,value,numeric,flag,sidecar['release'],number,*(record[name] for name in context)))
    with gzip.open(directory/TABLE,'rt',encoding='utf-8',newline='') as text, original.open(encoding='utf-8-sig',newline='') as source:
        reader = csv.DictReader(text)
        for number, record in enumerate(csv.DictReader(source),1):
            reconstructed = {}
            for measure in dictionary:
                cell = next(reader)
                assert cell['source_row_number']==str(number) and cell['variable']==measure and cell['geo_code']==record['FIPS']
                assert all(cell[name]==record[name] for name in context)
                reconstructed.update({name:cell[name] for name in context})
                reconstructed[measure] = cell['value_as_published']
            assert reconstructed == record
        assert next(reader,None) is None
    assert flags['suppressed_by_source'] == sum(notes.values())
    exceptions = {}
    for year, codes in sorted(identifiers.items()):
        reference = snapshot/'row_01'/f'all-geocodes-v{year}.xlsx'
        if reference.is_file():
            roster = county_codes(reference)
            exceptions[year] = sorted(code for code in codes if code.zfill(5) not in roster)
        else:
            exceptions[year] = 'no reference'
    save_json(directory/'issues.json',dict(source_sha256=checksum, citation=CITATION, technical_notes=metadata['description'],
        records=sum(months.values()), counts_by_ending_month=dict(sorted(months.items())), source_note_counts=notes, flags=flags,
        historical_completeness_notes=completeness, observed_zero_count=zeros, repeated_code_period_pairs=sum(count>1 for count in pairs.values()),
        multiple_names={code:sorted(values) for code,values in names.items() if len(values)>1},
        roster_comparison='Ending-year comparison only. Left-pad to five digits for comparison only. Boundary vintage is not stated.',
        roster_exceptions=exceptions, table_context=context))
    for name in (TABLE,'variables.json','issues.json'):
        manifest['files'][name] = digest((directory/name).read_bytes())
    save_json(directory/'manifest.json',manifest)
    print(label, sum(months.values()), flags, notes, zeros, completeness, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
