"""Collect the inventoried CDC PLACES county releases without changing the CSV exports."""
import argparse
from collections import Counter
import csv
from datetime import datetime, UTC
import io
import json
from pathlib import Path
import re
import subprocess
from time import monotonic, sleep
from urllib.robotparser import RobotFileParser

from census_gazetteer import ROOT, SNAPSHOTS, USER_AGENT, download, digest, save_json
from census_health_insurance import screen

ROW = 'row_32'
EVIDENCE = next((ROOT/'access_test'/ROW).glob('research*/evidence/profile-2020.body')).parent
ROBOTS = ROOT/'access_test/row_10/evidence/portal-robots.txt'
PAUSE = 1.1


def collect(label, end_month):
    """Fetch whole editions, checking rights and writing a receipt before parsing."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',label)
    end = datetime.strptime(end_month,'%Y-%m')
    assert end.year >= 2017
    directory = SNAPSHOTS/label/ROW
    directory.mkdir(exist_ok=True,parents=True)
    manifest = directory/'manifest.json'
    files = json.loads(manifest.read_text())['files'] if manifest.exists() else {}
    update = any(path.parent != directory for path in SNAPSHOTS.glob(f'*/{ROW}/manifest.json'))
    robots = RobotFileParser()
    rules = ROBOTS.read_bytes()
    if update and download('https://data.cdc.gov/robots.txt') != rules:
        raise RuntimeError('CDC portal robots changed; review before downloading.')
    robots.parse(rules.decode().splitlines())
    revision = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    started = monotonic()
    for path in sorted(EVIDENCE.glob('profile-*.body')):
        edition = path.stem.split('-')[-1]
        receipt = json.loads(path.with_suffix('.request.json').read_text())
        profile = json.loads(path.read_bytes())
        assert digest(path.read_bytes()) == receipt['sha256'] and profile['license']['name'] == 'Public Domain'
        year_counts = {item['item']:int(item['count']) for item in profile['columns'][0]['cachedContents']['top']}
        if int(min(year_counts)) > end.year:
            continue
        name = f"{profile['id']}-{edition}.csv"
        if name in files:
            assert digest((directory/name).read_bytes()) == files[name]
            continue
        if update:
            sleep(PAUSE)
            latest = json.loads(download(receipt['url']))
            assert latest['license'] == profile['license'] and latest['name'] == profile['name']
        address = json.loads((EVIDENCE/f'csv-{edition}.request.json').read_text())['url']
        assert robots.can_fetch(USER_AGENT,address)
        sleep(PAUSE)
        print(f'{monotonic()-started:.1f}s: requesting {name}',flush=True)
        # Retain screened bytes privately through parser failures without another GET.
        from tempfile import gettempdir
        cache = Path(gettempdir()) / ('substancenet-places-' + label)
        cache.mkdir(mode=0o700,exist_ok=True)
        staged = cache/name
        stamp = staged.with_suffix('.receipt.json')
        if staged.exists():
            body = staged.read_bytes()
            cached = json.loads(stamp.read_text())
            assert cached['address'] == address and cached['sha256'] == digest(body)
            retrieved = cached['time']
        else:
            body = download(address)
            retrieved = datetime.now(UTC).isoformat()
            screen(body)
            staged.write_bytes(body)
            save_json(stamp,dict(address=address,time=retrieved,sha256=digest(body)))
        reader = csv.DictReader(io.TextIOWrapper(io.BytesIO(body),encoding='utf-8-sig',newline=''))
        columns = [column['name'] for column in profile['columns'] if 'computationStrategy' not in column]
        assert reader.fieldnames == columns, reader.fieldnames
        years = Counter()
        for record in reader:
            assert None not in record and None not in record.values()
            if 'LocationID' in record and record['StateAbbr'] != 'US':
                assert re.fullmatch(r'\d{5}',record['LocationID'])
            assert record['Data_Value_Unit'] and record['MeasureId']
            years[record['Year']] += 1
        assert years == year_counts, years
        sidecar = directory/(name+'.sidecar.json')
        assert not sidecar.exists() and not (directory/name).exists()
        (directory/name).write_bytes(body)
        save_json(sidecar,dict(source_row=32,source_name='CDC PLACES',source_address=address,request={'accessType':'DOWNLOAD'},
            retrieved_utc=retrieved,file_name=name,file_bytes=len(body),sha256=digest(body),release=profile['name'],
            status_in_source='modeled estimates',native_geography='county and national summary records',native_time_step='survey year',
            coverage_start=min(years),coverage_end=max(years),terms_file=dict(path=str(path.relative_to(ROOT)),sha256=receipt['sha256'],accepted=False),
            collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=revision),snapshot=label,manual_steps='none',
            notes='Source: Centers for Disease Control and Prevention, PLACES. No endorsement is implied.',records_by_survey_year=years))
        files[name] = digest(body)
        files[sidecar.name] = digest(sidecar.read_bytes())
        save_json(manifest,dict(snapshot=label,snapshot_date=retrieved[:10],end_month=end_month,files=files))
        staged.unlink()
        stamp.unlink()
        print(f'{monotonic()-started:.1f}s: validated {sum(years.values())} records; {len(body)} bytes',flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
