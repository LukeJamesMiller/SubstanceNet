"""Reconstruct each mortality edition independently. A rate range is not a point estimate."""
import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal
import gzip
import io
import json
import re

from census_gazetteer import SNAPSHOTS, digest, save_json
from derive_gazetteer import LONG_HEADER
from nchs_modeled_rates import EVIDENCE, ROW
from check_gazetteer_codes import county_codes

RANGES = 'Estimated Age-adjusted Death Rate, 16 Categories (in ranges)'
UNITS = {'Population':'persons', RANGES:'range of age-adjusted deaths per 100,000', 'Model-based Death Rate':'age-adjusted deaths per 100,000',
         'Standard Deviation':'deaths per 100,000','Lower Confidence Limit':'deaths per 100,000','Upper Confidence Limit':'deaths per 100,000'}
VINTAGE = {'rpvx-m2md':'not stated','pbkm-d27e':'2005-2007 bridged-race geography','p56q-jrxg':'modified 2005-2007 bridged-race geography'}


def derive(label):
    """Write deterministic long tables and check them against every original row and field."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/'manifest.json').read_text())
    rosters = {}
    for path in sorted(directory.glob('*.csv')):
        code = path.stem.removesuffix('-resource')
        metadata = json.loads((EVIDENCE/(code+'.txt')).read_text())
        sidecar = json.loads((directory/(path.name+'.sidecar.json')).read_text())
        assert digest(path.read_bytes()) == sidecar['sha256'] == manifest['files'][path.name]
        table = directory/(path.stem+'.long.csv.gz')
        flags, ranges, periods, keys = Counter(), Counter(), Counter(), Counter()
        codes = defaultdict(set)
        dictionary = {}
        with path.open(encoding='utf-8-sig', newline='') as source, table.open('wb') as raw:
            reader = csv.DictReader(source)
            resource = path.stem.endswith('-resource')
            headings = {column['fieldName'] if resource else column['name']:column['name'] for column in metadata['columns']}
            assert reader.fieldnames == list(headings)
            year_field, code_field = ('year','fips') if resource else ('Year','FIPS')
            context = [name for name in reader.fieldnames if headings[name] not in UNITS]
            for name in reader.fieldnames:
                if headings[name] in UNITS:
                    dictionary[name] = dict(source_name=name,definition=headings[name],unit=UNITS[headings[name]],note='Publisher column heading. No separate column description in the profile.')
            with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0,compresslevel=4) as zipped, io.TextIOWrapper(zipped,encoding='utf-8',newline='') as stream:
                writer = csv.writer(stream)
                writer.writerow([*LONG_HEADER,'source_row_number',*context])
                for number, record in enumerate(reader,1):
                    year, identifier = record[year_field],record[code_field]
                    assert re.fullmatch(r'\d{4,5}',identifier)
                    codes[year].add(identifier)
                    keys[year,identifier] += 1
                    periods[year] += 1
                    for name in dictionary:
                        text = record[name]
                        flag = 'observed' if headings[name]=='Population' else 'modeled_by_source'
                        numeric = text.replace(',','')
                        if headings[name]==RANGES:
                            assert re.fullmatch(r'(\d+(\.\d+)?-\d+(\.\d+)?|[<>]\d+|\d+\+)',text)
                            ranges[text] += 1
                            numeric = ''
                        elif text:
                            assert Decimal(numeric).is_finite()
                        else:
                            flag = 'missing_in_source'
                        flags[flag] += 1
                        writer.writerow(('county',identifier,VINTAGE[code],year+'-01-01',year+'-12-31',name,text,numeric,flag,sidecar['release'],number,*(record[field] for field in context)))
        with path.open(encoding='utf-8-sig',newline='') as source, gzip.open(table,'rt',encoding='utf-8',newline='') as long_table:
            cells = csv.DictReader(long_table)
            for number, record in enumerate(csv.DictReader(source),1):
                reconstructed = {}
                for name in dictionary:
                    cell = next(cells)
                    assert cell['variable']==name and cell['source_row_number']==str(number) and cell['geo_code']==record[code_field]
                    assert all(cell[field]==record[field] for field in context)
                    reconstructed.update({field:cell[field] for field in context})
                    reconstructed[name] = cell['value_as_published']
                assert reconstructed==record
            assert next(cells,None) is None
        exceptions = {}
        for year, identifiers in sorted(codes.items()):
            reference = directory.parent/'row_01'/f'all-geocodes-v{year}.xlsx'
            if not reference.exists():
                exceptions[year] = 'no reference'
                continue
            if year not in rosters:
                rosters[year] = county_codes(reference)
            exceptions[year] = sorted(identifier for identifier in identifiers if identifier.zfill(5) not in rosters[year])
        issues = directory/(path.stem+'.issues.json')
        variables = directory/(path.stem+'.variables.json')
        save_json(variables,dictionary)
        save_json(issues,dict(source_sha256=sidecar['sha256'],source_notes=metadata['description'],citation=sidecar['notes'],
            records_by_year=periods,value_flags=flags,range_frequencies=ranges,duplicate_county_year_keys=sum(count>1 for count in keys.values()),
            code_check='Observation year only; padding used for comparison only. Historical bridged-race boundaries are not an annual Census roster.',
            roster_exceptions=exceptions,source_context_columns=context))
        for artifact in (issues,variables,table):
            manifest['files'][artifact.name] = digest(artifact.read_bytes())
        print(code, sum(periods.values()),flags,'duplicate keys',sum(count>1 for count in keys.values()),flush=True)
    save_json(directory/'manifest.json',manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
