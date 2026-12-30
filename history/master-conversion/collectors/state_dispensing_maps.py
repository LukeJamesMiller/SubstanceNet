"""Collect the two approved CDC state maps from the owner's unchanged ZIP members."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import re
import subprocess
from zipfile import ZipFile

from census_gazetteer import ROOT, SNAPSHOTS, digest, save_json
from index_changed_source import index

ARCHIVE = 'SubstanceNet_Deferred_Source_Recovery.zip'
ROW = 'row_15'
DRUGS = ('buprenorphine', 'naloxone')
TERMS = Path('manual/packages/cdc-browser-20261203/BROWSER_REVIEW.md')
NOTICE = '''Source: CDC. Source for all dispensing data: IQVIA Xponent 2019–2024.
The originals are available free from CDC. The derived tables are SubstanceNet calculations. CDC and IQVIA do not endorse them.
Note: Data are subject to change with future updates. These are retail prescriptions per 100 persons at prescriber locations, not patients or doses. Census populations supply denominators. Mail-order prescriptions are excluded. Buprenorphine excludes formulations commonly prescribed for pain (Belbuca and Butrans). Naloxone excludes over-the-counter products.
'''
COLUMNS = 'geo_type geo_code geo_vintage period_start period_end variable value_as_published value value_flag source_release STATE_NAME STATE_ABBREV'.split()
JURISDICTIONS = set('AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY'.split())
YEARS = set(map(str, range(2019, 2025)))


def derive(directory, drug, payload, release):
    """Separate numerical rates from legend bins and reconstruct every source field."""
    rate = drug+'_dispensing_rate'
    legend = payload['legend']['title']
    assert legend == drug.title()+' Dispensing Rate (per 100 persons)'
    table = directory / (drug+'.csv')
    states = defaultdict(set)
    codes = {}
    with table.open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(COLUMNS)
        for record in payload['data']:
            year, code, name, abbreviation = (record[key] for key in ('YEAR','STATE_FIPS','STATE_NAME','STATE_ABBREV'))
            assert re.fullmatch(r'\d{1,2}', code) and abbreviation not in states[year]
            assert codes.setdefault(code, abbreviation) == abbreviation
            states[year].add(abbreviation)
            assert re.fullmatch(r'\d+(?:\.\d+)?', record[rate]) and record[legend].strip()
            for variable in (rate, legend):
                writer.writerow(('state',code,'',year+'-01-01',year+'-12-31',variable,record[variable],
                                 record[rate] if variable == rate else '', 'observed',release,name,abbreviation))
    assert set(states) == YEARS and len(codes) == 51 and all(group == JURISDICTIONS for group in states.values())
    with table.open(newline='') as stream:
        reader = csv.DictReader(stream)
        for original in payload['data']:
            rebuilt = {}
            for variable in (rate, legend):
                cell = next(reader)
                context = dict(YEAR=cell['period_start'][:4], STATE_FIPS=cell['geo_code'], STATE_NAME=cell['STATE_NAME'], STATE_ABBREV=cell['STATE_ABBREV'])
                assert cell['variable'] == variable and (not rebuilt or all(rebuilt[key]==text for key,text in context.items()))
                rebuilt.update(context)
                rebuilt[variable] = cell['value_as_published']
            assert rebuilt == original
        assert next(reader,None) is None
    return {rate: dict(source_name=rate, definition=legend, unit='retail prescriptions per 100 persons'),
            legend: dict(source_name=legend, definition=legend, unit='map category, not numerical rate')}


def collect(label, end_month):
    """Register receipt times as publisher request starts, not agent Drive downloads."""
    assert re.fullmatch(r'[A-Za-z0-9_-]+',label) and end_month == '2025-12'
    destination = SNAPSHOTS / label / ROW
    destination.mkdir(exist_ok=False)
    snapshot = json.loads((destination.parent/'manifest.json').read_text())
    manifest = {key:snapshot[key] for key in ('snapshot','end_month','snapshot_date')}
    assert manifest['end_month'] == end_month
    manifest['packed_originals'] = {}
    dictionary = {}
    inputs = {}
    revision = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    with ZipFile(ROOT/ARCHIVE) as archive:
        for drug in DRUGS:
            name = f'state-{drug}-dispensing.json'
            member = ROW+'/'+name
            receipt = json.loads(archive.read(member.replace('.json','.receipt.json')))
            body = archive.read(member)
            assert digest(body)==receipt['sha256'] and len(body)==receipt['file_bytes'] and receipt['http_status']==200
            payload = json.loads(body)
            release = payload['general']['title']+' (August 11, 2026 page)'
            packed = dict(archive=ARCHIVE,member=member,sha256=digest(body))
            manifest['packed_originals'][name] = packed
            inputs[drug+'.csv'] = packed
            dictionary.update(derive(destination,drug,payload,release))
            save_json(destination/(name+'.sidecar.json'), dict(source_row=15,source_name='CDC buprenorphine and naloxone dispensing rates',
                      source_address=receipt['source_url'],request='GET; no query',retrieved_utc=receipt['retrieved_utc'],sha256=digest(body),
                      file_name=name,file_bytes=len(body),release=release,status_in_source='not stated; subject to change',
                      terms_file=dict(path=str(TERMS),sha256=digest((ROOT/TERMS).read_bytes()),accepted=False,authority='Q-012; 66a696c5'),
                      native_geography='state of prescriber',native_time_step='annual',coverage_start='2019',coverage_end='2024',
                      collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=revision),snapshot=label,
                      manual_steps='Owner supplied the CDC response in the recovery ZIP. Receipt records publisher request start.',notes=NOTICE,packed_original=packed))
    save_json(destination/'variable-dictionary.json',dictionary)
    save_json(destination/'data-issues.json',dict(inputs=inputs,records_per_product=306,states_per_year=51,years=sorted(YEARS),suppressed_rate_cells=0,
              missing_rate_cells=0,geography='State FIPS as printed, including unpadded strings. Geography vintage not stated. No county observations.',
              gaps='Neither map contains 2017, 2018 or 2025. No earlier release verified.'))
    (destination/'NOTICE.md').write_text(NOTICE)
    manifest['files'] = {path.name:digest(path.read_bytes()) for path in sorted(destination.iterdir())}
    save_json(destination/'manifest.json',manifest)
    index(label,ROW)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
