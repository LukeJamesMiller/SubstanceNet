"""Collect whole Census county population estimates from the approved public file route."""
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
from urllib.robotparser import RobotFileParser

from census_gazetteer import ROOT, SNAPSHOTS, USER_AGENT, digest, download, policy_section, save_json
from census_health_insurance import EVIDENCE, POLICIES, screen
from check_gazetteer_codes import county_codes

ROW = 'row_02'
SOURCE = 'Census county population estimates'
BASE = 'https://www2.census.gov/programs-surveys/popest/datasets/'
YEARS = range(2015, 2026)
ROBOTS = 'files-robots.txt'
KEYS = ['SUMLEV', 'REGION', 'DIVISION', 'STATE', 'COUNTY', 'STNAME', 'CTYNAME']
MANIFEST = 'manifest.json'
PROFILE = 'national-components-coverage.json'
CREDIT = 'Source: U.S. Census Bureau, Population Division.'
NUMBER = re.compile(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?')


def policies(update):
    """Check the bulk route only. Do not contact the Census Data API."""
    notices = []
    for name in (*POLICIES, ROBOTS):
        path = EVIDENCE/name
        body = path.read_bytes()
        receipt = json.loads(path.with_suffix(path.suffix+'.json').read_text())
        assert digest(body) == receipt['sha256']
        if update:
            current = download(receipt['address'])
            if name == ROBOTS:
                assert current == body, 'Changed Census file-host rules'
            else:
                assert policy_section(current) == policy_section(body), 'Changed Census bulk-file policy'
        notices.append(dict(path=str(path.relative_to(ROOT)), sha256=digest(body), accepted=False))
    rules = RobotFileParser()
    rules.parse((EVIDENCE/ROBOTS).read_text().splitlines())
    return notices, rules


def inspect(payload, year, base, roster):
    """Validate observation years, record widths and identifiers without converting measures."""
    records = csv.reader(io.StringIO(payload.decode('latin1'), newline=''))
    fields = next(records)
    assert fields[:len(KEYS)] == KEYS and len(set(fields)) == len(fields), fields[:7]
    assert all(f'POPESTIMATE{date}' in fields for date in range(base,year+1))
    assert f'ESTIMATESBASE{base}' in fields
    levels = Counter()
    markers = Counter()
    codes = set()
    states = set()
    for record in records:
        assert len(record) == len(fields)
        level, _, _, state, county = record[:5]
        assert re.fullmatch(r'\d{2}',state) and re.fullmatch(r'\d{3}',county)
        assert level in ('040','050') and (county == '000') == (level == '040')
        if level == '050':
            assert state+county not in codes
            codes.add(state+county)
        states.add(state)
        levels[level] += 1
        for column, text in zip(fields[len(KEYS):], record[len(KEYS):], strict=True):
            if not NUMBER.fullmatch(text.strip()):
                markers[(column, text)] += 1
    assert levels['040'] == len(states) == 51 and len(codes) > 3100
    return dict(summary_levels=levels, state_codes=sorted(states), fields=len(fields),
                county_codes_outside_vintage_roster=sorted(codes-roster),
                nonnumeric_cells=[dict(field=field,text=text,count=count) for (field,text),count in sorted(markers.items())])


def collect(label, end_month):
    """Checkpoint each intact national components file and profile the distinct vintage geography."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',label) and end_month == '2025-12'
    directory = SNAPSHOTS/label/ROW
    directory.mkdir(parents=True,exist_ok=True)
    manifest = directory/MANIFEST
    notices, rules = policies(any(path != manifest for path in SNAPSHOTS.glob(f'*/{ROW}/{MANIFEST}')))
    revision = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    files = json.loads(manifest.read_text())['files'] if manifest.exists() else {}
    profiles = {}
    started = time.monotonic()
    for year in YEARS:
        base = 2010 if year <= 2020 else 2020
        name = f'co-est{year}-alldata.csv'
        address = f'{BASE}{base}-{year}/counties/totals/{name}'
        assert rules.can_fetch(USER_AGENT,address)
        path = directory/name
        if name not in files:
            assert not path.exists()
            payload = download(address)
            retrieved = datetime.now(UTC).isoformat()
            screen(payload)
            assert payload.startswith(b'SUMLEV,'), 'Not a national county estimates CSV'
            path.write_bytes(payload)
            sidecar = directory/(name+'.sidecar.json')
            save_json(sidecar,dict(source_row=2,source_name=SOURCE,source_address=address,request='GET; no query',
                retrieved_utc=retrieved,sha256=digest(payload),file_name=name,file_bytes=len(payload),
                release=f'Vintage {year}',status_in_source='not stated',terms_file=notices,
                native_geography='state and county or equivalent',native_time_step='annual estimates and components',
                coverage_start=f'{base}-04-01',coverage_end=f'{year}-07-01',collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=revision),
                snapshot=label,manual_steps='none',notes=CREDIT+' Population stocks, changes and component rates use different units and reference intervals.'))
            files[name] = digest(payload)
            files[sidecar.name] = digest(sidecar.read_bytes())
            save_json(manifest,dict(snapshot=label,end_month=end_month,snapshot_date=retrieved[:10],files=files))
        payload = path.read_bytes()
        assert digest(payload) == files[name]
        roster = county_codes(SNAPSHOTS/label/'row_01'/f'all-geocodes-v{year}.xlsx')
        profiles[name] = inspect(payload,year,base,roster)
        print(f'{time.monotonic()-started:.1f}s {year}: {len(payload)} bytes, {profiles[name]["summary_levels"]}',flush=True)
    save_json(directory/PROFILE,profiles)
    metadata = json.loads(manifest.read_text())
    metadata['files'][PROFILE] = digest((directory/PROFILE).read_bytes())
    save_json(manifest,metadata)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
