"""Collect all county-week records from the NCHS provisional COVID-19 resource."""
import argparse
import csv
from datetime import date, datetime, timedelta, timezone
import io
import json
from pathlib import Path
import re
import subprocess
from time import monotonic, sleep
from urllib.parse import urlencode

from cdc_county_overdose import POLICY, POLICY_BODY, checked_host
from census_gazetteer import ROOT, SNAPSHOTS, digest, download, save_json

ROW = 'row_13'
SOURCE = 'NCHS provisional COVID-19 deaths by county'
EVIDENCE = ROOT/'access_test'/ROW/'evidence'
HOST = 'https://data.cdc.gov'
PROFILE = HOST+'/api/views/ite7-j2w7.json'
RESOURCE = HOST+'/resource/ite7-j2w7.csv'
BASELINE = EVIDENCE/'weekly-profile.txt'
POLICY_PATH = EVIDENCE/'works-current.txt'
PAGE_SIZE = 100000
ORDER = 'week_ending_date,fips_code'
WEEK_SPAN = timedelta(days=6)


def collect(label, end_month):
    """Use ordered pages to preserve the entire resource without oversized Git objects."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label)
    assert date.fromisoformat(end_month+'-01') >= date(2017,1,1)
    directory = SNAPSHOTS/label/ROW
    assert not directory.exists()
    checked_host('https://www.usa.gov', [POLICY], 10)
    previous, = POLICY_BODY.findall(POLICY_PATH.read_bytes())
    current, = POLICY_BODY.findall(download(POLICY))
    if previous != current:
        raise RuntimeError('USAGov policy changed; stopped before data request')
    checked_host(HOST,[PROFILE, RESOURCE],1)
    baseline = json.loads(BASELINE.read_bytes())
    profile = json.loads(download(PROFILE))
    for field in ('license','licenseId','description','attribution'):
        if profile.get(field) != baseline.get(field):
            raise RuntimeError(f'NCHS changed {field}; stopped before data request')
    expected = int(profile['columns'][0]['cachedContents']['count'])
    fields = [column['fieldName'] for column in profile['columns']]
    terms = []
    for path in (BASELINE,POLICY_PATH):
        terms.append(dict(path=str(path.relative_to(ROOT)),sha256=digest(path.read_bytes()),accepted=False))
    commit = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    directory.mkdir(parents=True)
    files = {}
    last_key = None
    started = monotonic()
    for offset in range(0,expected,PAGE_SIZE):
        query = {'$order':ORDER,'$limit':str(PAGE_SIZE),'$offset':str(offset)}
        address = RESOURCE+'?'+urlencode(query)
        sleep(1)
        body = download(address)
        retrieved = datetime.now(timezone.utc).isoformat()
        reader = csv.DictReader(io.StringIO(body.decode('utf-8-sig'),newline=''))
        assert reader.fieldnames == fields
        endings, analyses = set(), set()
        count = 0
        for record in reader:
            assert None not in record and None not in record.values()
            key = (record['week_ending_date'],int(record['fips_code']))
            assert last_key is None or last_key < key, 'Repeated or unordered county-week'
            last_key = key
            endings.add(date.fromisoformat(key[0][:10]))
            analyses.add(record['data_as_of'])
            count += 1
        assert count == min(PAGE_SIZE,expected-offset)
        analysis, = analyses
        file_name = f'ite7-j2w7-offset-{offset:06d}.csv'
        original = directory/file_name
        original.write_bytes(body)
        citation = profile['metadata']['custom_fields']['Data Quality']['Suggested Citation'].replace('[Last accessed date]',retrieved[:10])
        sidecar = directory/(file_name+'.sidecar.json')
        save_json(sidecar,dict(source_row=13,source_name=SOURCE,source_address=address,request=query,retrieved_utc=retrieved,
            sha256=digest(body),file_name=file_name,file_bytes=len(body),release='Analysis date '+analysis[:10],status_in_source='provisional',
            terms_file=terms,native_geography='county of occurrence',native_time_step='MMWR week',coverage_start=(min(endings)-WEEK_SPAN).isoformat(),coverage_end=max(endings).isoformat(),
            collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=commit),snapshot=label,manual_steps='none',notes=citation+' No federal endorsement is implied.'))
        for path in (original,sidecar):
            files[path.name] = digest(path.read_bytes())
        save_json(directory/'manifest.json',dict(snapshot=label,end_month=end_month,snapshot_date=retrieved[:10],expected_source_records=expected,files=files))
        print(f'{offset+count}/{expected} records; elapsed {monotonic()-started:.1f}s',flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
