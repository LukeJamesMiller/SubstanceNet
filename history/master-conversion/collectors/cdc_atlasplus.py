"""Collect annual acute hepatitis C surveillance tables from CDC AtlasPlus."""
import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import re
import subprocess
import time
from urllib.request import Request, urlopen

from census_gazetteer import ROOT, SNAPSHOTS, USER_AGENT, digest, save_json
from census_health_insurance import screen

ROW = 'row_24'
API = 'https://gis.cdc.gov/api/AtlasPlus/qtOutputData'
ORIGIN = 'https://gis.cdc.gov'
PAGE = ORIGIN+'/grasp/nchhstpatlas/tables.html'
POLICY = ROOT/'access_test/row_14/evidence/notice-rights.txt'
NOTES = next((ROOT/'access_test/row_24').rglob('gis-footnotes.body'))
SELECTOR = next((ROOT/'access_test/row_24').rglob('table-choices.body'))
ROBOTS = next((ROOT/'access_test/row_24').rglob('gis-robots.body'))
INDICATOR = 212
LEVEL = 1002
START = 2017
MANIFEST = 'manifest.json'
CREDIT = 'Centers for Disease Control and Prevention. NCHHSTP AtlasPlus. Originals are available free from CDC. CDC does not endorse SubstanceNet. Derived outputs are SubstanceNet calculations.'


def evidence(path):
    """Verify a saved official response against its original receipt."""
    receipt = path.with_suffix('.json') if path.suffix == '.body' else Path(str(path)+'.json')
    metadata = json.loads(receipt.read_text())
    checksum = digest(path.read_bytes())
    assert checksum == metadata['sha256']
    return dict(path=str(path.relative_to(ROOT)),sha256=checksum,address=metadata['address'],accepted=False)


def collect(label, end_month):
    """Request all selectable state-level jurisdictions, keeping each annual JSON intact."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',label) and re.fullmatch(r'20\d\d-(0[1-9]|1[012])',end_month)
    directory = SNAPSHOTS/label/ROW
    manifest = directory/MANIFEST
    assert not any(path != manifest for path in SNAPSHOTS.glob(f'*/{ROW}/{MANIFEST}')), 'Recheck policy before a later snapshot'
    notices = [evidence(path) for path in (POLICY,ROBOTS)]
    assert json.loads(ROBOTS.with_suffix('.json').read_text())['status'] == 404
    references = [evidence(path) for path in (SELECTOR,NOTES)]
    choices = json.loads(SELECTOR.read_bytes())
    codes = {item['id']:item['fips'] for item in choices['varvals'] if item.get('geoLevel') == LEVEL}
    assert len(codes) == 58 and all(re.fullmatch(r'\d{2}',code) for code in codes.values())
    configurations = []
    for disease in choices['combo']['diseases']:
        configurations.extend(config for config in disease['combinations'] if config[0] == INDICATOR and config[-1] == LEVEL)
    assert len(configurations) == 1
    indicator, earliest, latest, race, sex, age, transmission, level = configurations[0]
    assert (race,sex,age,transmission) == (551,601,651,801)
    directory.mkdir(parents=True,exist_ok=True)
    revision = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    files = json.loads(manifest.read_text())['files'] if manifest.exists() else {}
    started = time.monotonic()
    for item in choices['varvals']:
        year = item['name']
        if item['vtid'] != 2 or not earliest <= item['id'] <= latest or not year.isdecimal() or not START <= int(year) <= int(end_month[:4]):
            continue
        path = directory/f'acute-hepatitis-c-{year}.json'
        if path.name in files:
            assert digest(path.read_bytes()) == files[path.name]
            continue
        selection = [indicator,*codes,item['id'],age,race,sex,transmission]
        query = json.dumps({'VariableIDs':','.join(map(str,selection))},separators=(',',':'))
        headers = {'User-Agent':USER_AGENT,'Content-Type':'application/json; charset=utf-8','Referer':PAGE,'Origin':ORIGIN,'X-Requested-With':'XMLHttpRequest'}
        with urlopen(Request(API,data=query.encode(),headers=headers),timeout=60) as response:
            assert response.status == 200 and response.geturl() == API
            body = response.read()
        retrieved = datetime.now(UTC).isoformat()
        screen(body)
        source = json.loads(body)
        rows = source['sourcedata']
        assert rows and all(len(record)==16 and record[:2]==[indicator,item['id']] and record[2] in codes and record[4:8]==[race,sex,age,transmission] for record in rows)
        assert len(rows) == len({record[2] for record in rows})
        assert not path.exists()
        path.write_bytes(body)
        sidecar = Path(str(path)+'.sidecar.json')
        save_json(sidecar,dict(source_row=24,source_name='CDC AtlasPlus',source_address=API,request=query,retrieved_utc=retrieved,sha256=digest(body),file_name=path.name,file_bytes=len(body),release='CDC AtlasPlus live table',status_in_source='not stated',terms_file=notices,native_geography='state or state-level jurisdiction',native_time_step='annual',coverage_start=year+'-01-01',coverage_end=year+'-12-31',collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=revision),snapshot=label,manual_steps='none',notes=CREDIT,documentation=references))
        files[path.name] = digest(body)
        files[sidecar.name] = digest(sidecar.read_bytes())
        save_json(manifest,dict(snapshot=label,end_month=end_month,snapshot_date=retrieved[:10],files=files))
        print(f'{time.monotonic()-started:.1f}s: {year}: {len(rows)} state-level records',flush=True)
        time.sleep(1.2)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
