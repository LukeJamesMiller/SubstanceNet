"""Collect complete CDC provisional drug class and specific-drug resources."""
import argparse
import calendar
import csv
from datetime import date, datetime, timezone
from functools import lru_cache
import io
import json
from pathlib import Path
import re
import subprocess
from time import sleep
from urllib.parse import urlencode

from cdc_county_overdose import POLICY, POLICY_BODY, checked_host
from census_gazetteer import ROOT, SNAPSHOTS, digest, download, save_json

ROW = 'row_12'
SOURCE = 'CDC provisional overdose counts by drug class'
EVIDENCE = ROOT/'access_test'/ROW/'evidence'
HOST = 'https://data.cdc.gov'
STATE = 'xkb8-kh2a'
REGION = '8hzs-zshh'
PRODUCTS = {STATE: ('year','month','period','state','indicator'),
            REGION: ('death_year','death_month','time_period','jurisdiction_occurrence','drug_involved')}
POLICY_PATH = EVIDENCE/'works-current.txt'


@lru_cache(maxsize=None)
def window(year, month):
    """Return the exact bounds of a CDC 12-month-ending observation."""
    number = list(calendar.month_name).index(month)
    year = int(year)
    return date(year-1+int(number==12), number%12+1, 1), date(year, number, calendar.monthrange(year, number)[1])


def collect(label, end_month):
    """Check terms and retain every record, not just months ending inside the window."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label)
    assert date.fromisoformat(end_month+'-01') >= date(2017,1,1)
    directory = SNAPSHOTS/label/ROW
    directory.mkdir(parents=True, exist_ok=False)
    checked_host('https://www.usa.gov', [POLICY], 10)
    previous, = POLICY_BODY.findall(POLICY_PATH.read_bytes())
    current, = POLICY_BODY.findall(download(POLICY))
    if previous != current:
        raise RuntimeError('USAGov policy changed; stopped before downloading data')
    commit = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    files = {}
    for code, fields in PRODUCTS.items():
        profile_address = f'{HOST}/api/views/{code}.json'
        resource = f'{HOST}/resource/{code}.csv'
        checked_host(HOST, [profile_address,resource], 1)
        profile = json.loads(download(profile_address))
        saved_path = EVIDENCE/(code+'.txt')
        saved = json.loads(saved_path.read_bytes())
        for field in ('license','licenseId','description','attribution'):
            if profile.get(field) != saved.get(field):
                raise RuntimeError(f'{code} changed {field}; stopped before data request')
        expected = int(profile['columns'][0]['cachedContents']['count'])
        query = {'$limit':str(expected+1)}
        address = resource+'?'+urlencode(query)
        sleep(1)
        body = download(address)
        retrieved = datetime.now(timezone.utc).isoformat()
        reader = csv.DictReader(io.StringIO(body.decode('utf-8-sig'),newline=''))
        assert reader.fieldnames == [column['fieldName'] for column in profile['columns']]
        windows = set()
        count = 0
        for record in reader:
            assert None not in record and None not in record.values() and record[fields[2]] == '12 month-ending'
            windows.add(window(record[fields[0]],record[fields[1]]))
            count += 1
        assert count == expected
        assert any('2017-01' <= ending.isoformat()[:7] <= end_month for start, ending in windows)
        original = directory/(code+'.csv')
        original.write_bytes(body)
        revision = datetime.fromtimestamp(profile['rowsUpdatedAt'],timezone.utc).date()
        terms = []
        for path in (saved_path,POLICY_PATH):
            terms.append(dict(path=str(path.relative_to(ROOT)),sha256=digest(path.read_bytes()),accepted=False))
        citation = profile['metadata']['custom_fields']['Data Quality']['Suggested Citation'].replace('[Last accessed date]',retrieved[:10])
        sidecar = directory/(original.name+'.sidecar.json')
        save_json(sidecar,dict(source_row=12,source_name=SOURCE,source_address=address,request=query,retrieved_utc=retrieved,
            sha256=digest(body),file_name=original.name,file_bytes=len(body),release=f'{code}; rows updated {revision}',
            status_in_source='provisional; retain record footnotes',terms_file=terms,native_geography='state reporting jurisdiction and national' if code==STATE else 'HHS region and national',
            native_time_step='12 months ending monthly',coverage_start=min(windows)[0].isoformat(),coverage_end=max(windows)[1].isoformat(),
            collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=commit),snapshot=label,manual_steps='none',notes=citation+' No federal endorsement is implied.'))
        for path in (original,sidecar):
            files[path.name] = digest(path.read_bytes())
        save_json(directory/'manifest.json',dict(snapshot=label,end_month=end_month,snapshot_date=retrieved[:10],files=files))
        print(code,count,len(body),len(windows),flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
