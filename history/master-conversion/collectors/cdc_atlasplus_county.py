"""Collect the all-races, both-sexes, all-transmission slice of county HIV diagnoses."""
import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import re
import subprocess
import time
from urllib.request import Request, urlopen

from cdc_atlasplus import (API, CREDIT, MANIFEST, NOTES, ORIGIN, PAGE, POLICY, ROBOTS,
                           ROOT, ROW, SELECTOR, SNAPSHOTS, START, USER_AGENT, digest,
                           evidence, save_json, screen)

INDICATOR = 203
LEVEL = 1003
GROUP = [551, 601, 650, 801]
LIMIT = 254
# Start with small jurisdictions. Never send more than the CDC county limit.
BATCH_WIDTH = 32
HEADERS = {'User-Agent': USER_AGENT, 'Content-Type': 'application/json; charset=utf-8',
           'Referer': PAGE, 'Origin': ORIGIN, 'X-Requested-With': 'XMLHttpRequest'}


def collect(label, end_month):
    """Batch only by geography and request every in-scope year for the selected slice."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label)
    assert re.fullmatch(r'20\d\d-(0[1-9]|1[012])', end_month)
    directory = SNAPSHOTS/label/ROW
    manifest = directory/MANIFEST
    assert not any(path != manifest for path in SNAPSHOTS.glob(f'*/{ROW}/{MANIFEST}')), 'Check policy before updating'
    notices = [evidence(path) for path in (POLICY, ROBOTS)]
    assert json.loads(ROBOTS.with_suffix('.json').read_bytes())['status'] == 404
    references = [evidence(path) for path in (SELECTOR, NOTES)]
    selector = json.loads(SELECTOR.read_bytes())
    counties = sorted(item['id'] for item in selector['varvals'] if item.get('geoLevel') == LEVEL)
    assert len(counties) == len(set(counties)) == 3241
    jurisdictions = {}
    for item in selector['varvals']:
        if item.get('geoLevel') == LEVEL:
            jurisdictions.setdefault(item['fips'][:2], []).append(item['id'])
    blocks = []
    for members in sorted(jurisdictions.values(), key=len):
        members.sort()
        for start in range(0,len(members),BATCH_WIDTH):
            blocks.append(members[start:start+BATCH_WIDTH])
    assert sum(map(len,blocks)) == len(counties) and BATCH_WIDTH <= LIMIT
    configurations = []
    for disease in selector['combo']['diseases']:
        configurations.extend(config for config in disease['combinations'] if config[0] == INDICATOR and config[3:] == [*GROUP, LEVEL])
    assert len(configurations) == 1
    earliest, latest = configurations[0][1:3]
    years = {item['id']:item['name'] for item in selector['varvals'] if item['vtid'] == 2 and earliest <= item['id'] <= latest and str(START) <= item['name'] <= end_month[:4]}
    inventory = json.loads(manifest.read_bytes())
    assert inventory['end_month'] == end_month
    revision = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    started = time.monotonic()
    # Annual requests bound the server work for this high-dimensional table.
    for year_id in sorted(years):
        for offset, block in enumerate(blocks):
            path = directory/f'hiv-diagnoses-overall-{years[year_id]}-counties-{offset:04}.json'
            if path.name in inventory['files']:
                assert digest(path.read_bytes()) == inventory['files'][path.name]
                continue
            assert not path.exists()
            race, sex, age, transmission = GROUP
            selection = [INDICATOR,*block,year_id,age,race,sex,transmission]
            query = json.dumps({'VariableIDs':','.join(map(str,selection))},separators=(',',':'))
            with urlopen(Request(API,data=query.encode(),headers=HEADERS),timeout=90) as response:
                assert response.status == 200 and response.geturl() == API
                body = response.read()
            retrieved = datetime.now(UTC).isoformat()
            screen(body)
            rows = json.loads(body)['sourcedata']
            assert rows and all(len(record)==16 and record[0]==INDICATOR and record[1] == year_id and record[2] in block and record[4:8]==GROUP for record in rows)
            assert len(rows) == len({(record[1],record[2]) for record in rows})
            periods = {years[record[1]] for record in rows}
            path.write_bytes(body)
            sidecar = Path(str(path)+'.sidecar.json')
            save_json(sidecar,dict(source_row=24,source_name='CDC AtlasPlus',source_address=API,request=query,retrieved_utc=retrieved,sha256=digest(body),file_name=path.name,file_bytes=len(body),release='CDC AtlasPlus live table',status_in_source='See year-specific technical notes; not uniform.',terms_file=notices,native_geography='county or county equivalent',native_time_step='annual',coverage_start=min(periods)+'-01-01',coverage_end=max(periods)+'-12-31',collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=revision),snapshot=label,manual_steps='none',notes=CREDIT,documentation=references))
            for saved in (path,sidecar):
                inventory['files'][saved.name] = digest(saved.read_bytes())
            save_json(manifest,inventory)
            print(f'{time.monotonic()-started:.1f}s: offset {offset}, {len(rows)} records',flush=True)
            time.sleep(1.2)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
