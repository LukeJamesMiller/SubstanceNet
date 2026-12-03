"""Reshape provisional county-week mortality without estimating suppressed counts."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import date, timedelta
import gzip
import io
import json

from census_gazetteer import SNAPSHOTS, digest, save_json
from check_gazetteer_codes import county_codes
from derive_gazetteer import LONG_HEADER
from nchs_weekly_covid import BASELINE, ROW, WEEK_SPAN

MEASURES = ('covid_19_deaths','total_deaths')
TABLE = 'county-week-long.csv.gz'
DICTIONARY = 'variables.json'
ISSUES = 'issues.json'
NOTE = 'One or more data cells have counts between 1-9 and have been suppressed in accordance with NCHS confidentiality standards.'


def derive(label):
    """Reconstruct the rows in source order and count suppressed cells independently."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/'manifest.json').read_bytes())
    profile = json.loads(BASELINE.read_bytes())
    context = [col['fieldName'] for col in profile['columns'] if col['fieldName'] not in MEASURES]
    variables = {}
    for column in profile['columns']:
        if column['fieldName'] in MEASURES:
            variables[column['fieldName']] = dict(source_name=column['name'],definition=column['description'],unit='deaths')
    weeks, flags, zeros, notes = Counter(), Counter(), Counter(), Counter()
    counties = defaultdict(set)
    releases, original_hashes = set(), {}
    suppressed = Counter()
    originals = sorted(directory.glob('ite7-j2w7-offset-*.csv'))
    table = directory/TABLE
    with table.open('wb') as raw, gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0,compresslevel=2) as zipped:
        with io.TextIOWrapper(zipped,encoding='utf-8',newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow([*LONG_HEADER,'source_file','source_row',*context])
            for path in originals:
                sidecar = json.loads((directory/(path.name+'.sidecar.json')).read_bytes())
                checksum = digest(path.read_bytes())
                assert checksum == sidecar['sha256'] == manifest['files'][path.name]
                original_hashes[path.name] = checksum
                releases.add(sidecar['release'])
                with path.open(newline='') as source:
                    for number,record in enumerate(csv.DictReader(source),1):
                        ending = date.fromisoformat(record['week_ending_date'][:10])
                        assert ending.weekday()==5
                        weeks[ending.isoformat()] += 1
                        identifier = record['fips_code']
                        assert identifier.isdigit() and identifier.zfill(5)==record['stfips'].zfill(2)+record['cofips'].zfill(3)
                        counties[ending.year].add(identifier)
                        note = record['footnote']
                        assert note in ('',NOTE) and bool(note)==any(not record[name] for name in MEASURES)
                        notes[note] += 1
                        for measure in MEASURES:
                            value = record[measure]
                            assert not value or value.isdigit()
                            flag = 'provisional' if value else 'suppressed_by_source'
                            flags[flag] += 1
                            zeros[measure] += value=='0'
                            writer.writerow(['county',identifier,'not stated',ending-WEEK_SPAN,ending,measure,value,value,flag,
                                sidecar['release'],path.name,number,*(record[name] for name in context)])
                print('Reshaped',path.name,flush=True)
    assert len(releases)==1 and sum(weeks.values())==manifest['expected_source_records']
    dates = sorted(map(date.fromisoformat,weeks))
    assert all(second-first==timedelta(days=7) for first,second in zip(dates,dates[1:]))
    assert len(set(weeks.values()))==1
    # Read each measure pair back from disk; compare the entire reconstructed record.
    with gzip.open(table,'rt',newline='') as stream:
        reader = csv.DictReader(stream)
        for path in originals:
            with path.open(newline='') as source:
                for number,record in enumerate(csv.DictReader(source),1):
                    rebuilt = {}
                    for measure in MEASURES:
                        cell = next(reader)
                        assert cell['source_file']==path.name and cell['source_row']==str(number)
                        assert cell['variable']==measure and measure in variables
                        assert cell['geo_code']==record['fips_code']
                        assert all(cell[name]==record[name] for name in context)
                        rebuilt.update({name:cell[name] for name in context})
                        rebuilt[measure] = cell['value_as_published']
                        withheld = record['footnote']==NOTE and record[measure]==''
                        suppressed[measure] += withheld
                        assert withheld==(cell['value_flag']=='suppressed_by_source')
                    assert rebuilt==record
            print('Reconstructed',path.name,flush=True)
        assert next(reader,None) is None
    assert sum(suppressed.values())==flags['suppressed_by_source']
    exceptions = {}
    for year, identifiers in sorted(counties.items()):
        roster = county_codes(directory.parent/'row_01'/f'all-geocodes-v{year}.xlsx')
        exceptions[str(year)] = sorted(code for code in identifiers if code.zfill(5) not in roster)
    save_json(directory/DICTIONARY,variables)
    save_json(directory/ISSUES,dict(original_sha256=original_hashes,record_counts_by_week_end=weeks,flag_counts=flags,
        reported_zeros=zeros,suppressed_cells=suppressed,rows_by_footnote=notes,county_codes_outside_week_end_year_roster=exceptions,
        geography='County of occurrence, not residence. Census roster checks pad codes only for lookup; they do not establish the national boundary vintage.',
        dates='Weeks run Sunday through Saturday. The analysis date is not the week of death.',
        release=next(iter(releases)),citation=sidecar['notes'],technical_notes=profile['description']))
    for name in (TABLE,DICTIONARY,ISSUES):
        manifest['files'][name] = digest((directory/name).read_bytes())
    save_json(directory/'manifest.json',manifest)
    print(len(weeks),flags,zeros,suppressed,exceptions,flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
