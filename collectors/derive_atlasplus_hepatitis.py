"""Reshape the released CDC AtlasPlus hepatitis C JSON, preserving every JSON number token."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

from cdc_atlasplus import CREDIT, MANIFEST, ROW, SELECTOR, SNAPSHOTS, digest, save_json, screen

MEASURES = ('Rate per 100,000','Cases','Population')
UNITS = ('reported acute cases per 100,000 population','reported acute cases','persons')
CONTEXT = ('indicator_id','year_id','geography_id','status_id','race_id','sex_id','age_id','transmission_id')
EXTRA = tuple(f'source_position_{position}' for position in range(12,17))
FIELDS = ('geo_type','geo_code','geo_vintage','period_start','period_end','variable','value_as_published','value','value_flag','source_release','original','record_number',*CONTEXT,*EXTRA)
FLAGS = {'400':'observed','408':'missing_in_source','414':'no_reported_cases'}


def derive(label):
    """Rebuild each API response from its saved long table and check geography and statuses."""
    directory = SNAPSHOTS/label/ROW
    manifest = directory/MANIFEST
    inventory = json.loads(manifest.read_bytes())
    choices = json.loads(SELECTOR.read_bytes())
    by_id = {str(item['id']):item for item in choices['varvals']}
    all_codes = {item['fips'] for item in choices['varvals'] if item.get('geoLevel') == 1002}
    inputs = {}
    counts = Counter()
    table = directory/'acute-hepatitis-c.csv'
    with table.open('w',newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(FIELDS)
        for original in sorted(directory.glob('acute-hepatitis-c-????.json')):
            meta = json.loads(Path(str(original)+'.sidecar.json').read_bytes())
            body = original.read_bytes()
            inputs[original.name] = digest(body)
            assert inputs[original.name] == meta['sha256'] == inventory['files'][original.name]
            codes = set()
            for index, record in enumerate(json.loads(body,parse_int=str,parse_float=str)['sourcedata'],1):
                code = by_id[record[2]]['fips']
                assert code not in codes and len(code)==2 and meta['coverage_start'][:4]==by_id[record[1]]['name']
                codes.add(code)
                assert len(record)==16 and record[11:]==[None]*5
                flag = FLAGS[record[3]]
                counts[flag] += 1
                for variable,token in zip(MEASURES,record[8:11],strict=True):
                    assert (token is not None) == (flag=='observed')
                    writer.writerow(['state',code,'not stated',meta['coverage_start'],meta['coverage_end'],variable,'null' if token is None else token,token,flag,meta['release'],original.name,index,*record[:8],*['null']*5])
            assert codes == all_codes
    # Read the saved table, not the parser's input rows, to reconstruct the source arrays.
    rebuilt = {name:[] for name in inputs}
    with table.open(newline='') as stream:
        records = csv.DictReader(stream)
        for row in records:
            group = [row,next(records),next(records)]
            assert tuple(member['variable'] for member in group)==MEASURES
            tokens = [row[field] for field in CONTEXT]
            tokens.extend(member['value_as_published'] for member in group)
            tokens.extend(row[field] for field in EXTRA)
            rebuilt[row['original']].append('['+','.join(tokens)+']')
    for name, records in rebuilt.items():
        assert digest(('{"sourcedata":['+','.join(records)+']}').encode())==inputs[name]
    dictionary = directory/'acute-hepatitis-c-dictionary.json'
    save_json(dictionary,dict(variables=dict(zip(MEASURES,UNITS,strict=True)),source='CDC AtlasPlus underlying data; acute viral hepatitis C. '+CREDIT))
    issues = directory/'acute-hepatitis-c-issues.json'
    save_json(issues,dict(originals=inputs,records_by_flag=counts,measures_per_record=len(MEASURES),jurisdictions_per_year=len(all_codes),notes=['Annual reported cases, not estimated infections. State-level observations, not county observations.','No reported cases (414) is a source label, not a published numeric zero. Data not available (408) is distinct. No suppression flag occurs in these responses.','Jurisdiction codes from CDC selector, including territories and freely associated states. Boundary vintage not stated. Denominator series changes in 2021.','Source positions 12 through 16 are all JSON null. No meaning was assigned.']))
    for path in (table,dictionary,issues):
        screen(path.read_bytes())
        inventory['files'][path.name] = digest(path.read_bytes())
    save_json(manifest,inventory)
    print(len(inputs),sum(len((directory/name).read_bytes()) for name in inputs),counts)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
