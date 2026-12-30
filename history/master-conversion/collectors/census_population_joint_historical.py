"""Collect the national joint demographic estimates for the 2010-based and intercensal releases."""
import argparse
from collections import Counter
import csv
from datetime import UTC, datetime
import io
import json
from pathlib import Path
import re
import subprocess
import time

from census_population import BASE, CREDIT, MANIFEST, ROOT, ROW, SNAPSHOTS, SOURCE, USER_AGENT
from census_population import county_codes, digest, download, policies, save_json, screen
from split_original import GIT_LIMIT, PART_BYTES

YEARS = range(2015, 2021)
KEYS = ['SUMLEV','STATE','COUNTY','STNAME','CTYNAME','YEAR','AGEGRP']
PROFILE = 'joint-demographics-2010-base-coverage.json'


def profile(body, year, roster):
    """Check the full county by date by age grid, keeping each source string intact."""
    records = csv.reader(io.TextIOWrapper(io.BytesIO(body),encoding='latin1',newline=''))
    header = next(records)
    assert header[:7] == KEYS and len(header) == len(set(header)) and len(header) >= 22
    assert header[7:10] == ['TOT_POP','TOT_MALE','TOT_FEMALE'] and 'TOM_FEMALE' in header
    observed = set()
    counties = set()
    dates = set()
    ages = set()
    markers = Counter()
    for record in records:
        level,state,county,_,_,date,age = record[:7]
        assert len(record) == len(header) and level == '050'
        assert re.fullmatch('[0-9]{2}',state) and re.fullmatch('[0-9]{3}',county)
        identifier = state+county
        key = (identifier,date,age)
        assert key not in observed
        observed.add(key)
        counties.add(identifier)
        dates.add(date)
        ages.add(age)
        for text in record[7:]:
            if not text.isascii() or not text.isdecimal():
                markers[text] += 1
    assert len(dates) >= year-2010+1 and ages == set(map(str,range(19)))
    assert len(observed) == len(counties)*len(dates)*len(ages) and len(counties) > 3100
    return dict(records=len(observed), counties=len(counties), jurisdiction_count=len({code[:2] for code in counties}),
                date_codes=sorted(dates,key=int), age_codes=sorted(ages,key=int), population_fields=header[7:],
                nonnumeric_population_cells=markers, outside_vintage_roster=sorted(counties-roster))


def inventory():
    """Enumerate the national files in the verified Census county characteristics indexes."""
    for year in YEARS:
        name = f'cc-est{year}-alldata.csv'
        if year == 2020:
            name = 'CC-EST2020-ALLDATA.csv'
        yield year, name, f'{BASE}2010-{year}/counties/asrh/{name}', f'Vintage {year}'
    name = 'CC-EST2020-ALLDATA6.csv'
    yield 2020, name, f'{BASE}2010-2020/counties/asrh/{name}', 'Vintage 2020 six-race-group update'
    name = 'cc-est2020int-alldata.csv'
    yield 2020, name, f'{BASE}2010-2020/intercensal/county/asrh/{name}', '2010–2020 intercensal estimates'


def collect(label, end_month):
    """Checkpoint the complete source response, splitting only for Git storage."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',label) and end_month == '2025-12'
    directory = SNAPSHOTS/label/ROW
    manifest = directory/MANIFEST
    metadata = json.loads(manifest.read_text())
    notices,rules = policies(any(path != manifest for path in SNAPSHOTS.glob(f'*/{ROW}/{MANIFEST}')))
    revision = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    checks = json.loads((directory/PROFILE).read_text()) if PROFILE in metadata['files'] else {}
    started = time.monotonic()
    for year, name, address, release in inventory():
        if name in checks:
            continue
        assert rules.can_fetch(USER_AGENT,address)
        sidecar = directory/(name+'.sidecar.json')
        if sidecar.exists():
            receipt = json.loads(sidecar.read_text())
            parts = receipt.get('ordered_parts', [dict(file_name=name)])
            body = b''.join((directory/part['file_name']).read_bytes() for part in parts)
            assert digest(body) == receipt['sha256']
            checks[name] = profile(body,year,county_codes(SNAPSHOTS/label/'row_01'/f'all-geocodes-v{year}.xlsx'))
            save_json(directory/PROFILE,checks)
            metadata['files'][PROFILE] = digest((directory/PROFILE).read_bytes())
            save_json(manifest,metadata)
            continue
        body = download(address)
        retrieved = datetime.now(UTC).isoformat()
        screen(body)
        receipt = dict(source_row=2,source_name=SOURCE,source_address=address,request='GET; no query',
            retrieved_utc=retrieved,sha256=digest(body),file_name=name,file_bytes=len(body),release=release,
            status_in_source='not stated',terms_file=notices,native_geography='county or equivalent',
            native_time_step=('April 2010 estimates base, annual July 1 estimates, and April 2020 Census population' if 'intercensal' in release else 'estimates base and annual July 1 population'),coverage_start='2010-04-01',coverage_end='2020-04-01' if 'intercensal' in release else f'{year}-07-01',
            collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=revision),snapshot=label,manual_steps='none',
            notes=CREDIT+' Counts of residents. Hispanic origin is not a race. Date codes belong to the named release.')
        if len(body) > GIT_LIMIT:
            receipt['ordered_parts'] = []
            metadata.setdefault('split_originals',{})[name] = receipt['sha256']
            for offset in range(0,len(body),PART_BYTES):
                piece = body[offset:offset+PART_BYTES]
                part = f'{name}.part{offset//PART_BYTES+1:03}'
                (directory/part).write_bytes(piece)
                metadata['files'][part] = digest(piece)
                receipt['ordered_parts'].append(dict(file_name=part,file_bytes=len(piece),sha256=digest(piece)))
        else:
            (directory/name).write_bytes(body)
            metadata['files'][name] = receipt['sha256']
        sidecar = directory/(name+'.sidecar.json')
        save_json(sidecar,receipt)
        metadata['files'][sidecar.name] = digest(sidecar.read_bytes())
        save_json(manifest,metadata)
        checks[name] = profile(body,year,county_codes(SNAPSHOTS/label/'row_01'/f'all-geocodes-v{year}.xlsx'))
        save_json(directory/PROFILE,checks)
        metadata['files'][PROFILE] = digest((directory/PROFILE).read_bytes())
        save_json(manifest,metadata)
        print(f'{time.monotonic()-started:.1f}s {name}: {len(body)} bytes; {checks[name]["records"]} records',flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
