"""Collect local HUD Point-in-Time reports using matching annual boundary rosters."""
import csv
import gzip
import io
import json
from datetime import UTC, datetime
from pathlib import Path
import re
import subprocess
import time
from urllib.error import HTTPError

from pypdf import PdfReader
from census_population import ROOT, SNAPSHOTS, digest, download, save_json, screen

YEARS = {2023:387, 2024:387, 2025:388}
DIRECTORY = 'https://files.hudexchange.info/reports/published/'
PATTERN = 'CoC_PopSub_CoC_{code}-{year}_{state}_{year}.pdf'
MANIFEST = 'manifest.json'
INVENTORY = 'annual-report-candidates.json'
BOUNDARY = 'row_05'
REPORTS = 'row_44'
GAPS = 'local-report-failures.json'
HISTORY = 'cart-boundary-rosters.json'
HISTORICAL_COUNTS = {'2017/2017-01-01': 396, '2018/2018-01-01': 393, '2019/2019-01-01': 394,
                     '2020/2020-01-01': 384, '2021/2021-01-01': 385,
                     '2022/2022-01-01': 383, '2022/2023-01-01': 384}
MAX_FIELD = 100_000_000


def annual_inventory(base, end_month):
    """A boundary feature suggests a report address; it does not prove the report exists."""
    csv.field_size_limit(MAX_FIELD)
    result = {}
    source = base/BOUNDARY
    manifest = json.loads((source/MANIFEST).read_text())
    historical_file = source/HISTORY
    checksum = digest(historical_file.read_bytes())
    assert checksum == manifest['files'][HISTORY]
    history = json.loads(historical_file.read_text())
    for vintage, expected in HISTORICAL_COUNTS.items():
        year, boundary_date = vintage.split('/')
        if f'{year}-01' > end_month:
            continue
        codes = history[vintage]
        assert len(set(codes)) == len(codes) == expected
        assert all(re.fullmatch(r'[A-Za-z]{2}-[A-Za-z0-9]{3}', code) for code in codes)
        edition = result.setdefault(year, dict(roster_files={HISTORY: checksum}, boundary_dates=[], codes=[]))
        edition['boundary_dates'].append(boundary_date)
        # The source rosters stay distinct. Only the report request addresses are unique.
        edition['codes'] = sorted(set(edition['codes']).union(codes))
    for year, expected in YEARS.items():
        if f'{year}-01' > end_month:
            continue
        codes = []
        inputs = {}
        for part in sorted(source.glob(f'*{year}-features-*.csv.gz')):
            checksum = digest(part.read_bytes())
            assert checksum == manifest['files'][part.name]
            inputs[part.name] = checksum
            with gzip.open(part, 'rt', newline='') as stream:
                for record in csv.DictReader(stream):
                    if record['variable'] == 'COCNUM':
                        code = record['value_as_published']
                        assert code == record['geo_code'] and re.fullmatch(r'[A-Z]{2}-\d{3}',code)
                        codes.append(code)
        assert len(set(codes)) == len(codes) == expected
        result[str(year)] = dict(roster_files=inputs, codes=sorted(codes))
    return result


def collect_regional(label, end_month, batch_limit=None):
    """Checkpoint each whole report and stop on the first unexpected publisher response."""
    from hud_point_in_time import DATE, NAME, policy_inventory
    base = SNAPSHOTS/label
    directory = base/REPORTS
    manifest = directory/MANIFEST
    metadata = json.loads(manifest.read_text())
    assert metadata['end_month'] == end_month
    policies = policy_inventory(any(path != manifest for path in SNAPSHOTS.glob(f'*/{REPORTS}/{MANIFEST}')))
    revision = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    started = time.monotonic()
    inventory = annual_inventory(base,end_month)
    save_json(directory/INVENTORY,inventory)
    metadata['files'][INVENTORY] = digest((directory/INVENTORY).read_bytes())
    save_json(manifest,metadata)
    gap_file = directory/GAPS
    gaps = json.loads(gap_file.read_text()) if gap_file.exists() else {}
    count = 0
    for year, edition in inventory.items():
        for code in edition['codes']:
            name = PATTERN.format(code=code,state=code[:2],year=year)
            original = directory/name
            if name in metadata['files']:
                assert digest(original.read_bytes()) == metadata['files'][name]
                continue
            assert not original.exists()
            address = DIRECTORY+name
            if address in gaps:
                continue  # A recorded failed route requires changed input before retry.
            print(f'{time.monotonic()-started:.1f}s: {address}',flush=True)
            try:
                body = download(address)
            except HTTPError as error:
                gaps[address] = dict(status=error.code,code=code,year=year,next_action="Locate an official alternate attachment or verify changed access.")
                save_json(gap_file,gaps)
                metadata['files'][GAPS] = digest(gap_file.read_bytes())
                save_json(manifest,metadata)
                raise
            retrieved = datetime.now(UTC).isoformat()
            screen(body)
            assert body.startswith(b'%PDF-') and b'%%EOF' in body[-256:]
            page = PdfReader(io.BytesIO(body)).pages[0].extract_text(extraction_mode='layout')
            dates = DATE.findall(page)
            assert len(dates) == 1 and code in page and 'Homeless' in page
            date = datetime.strptime(dates[0],'%m/%d/%Y').date()
            # The edition and the printed count date are separate publisher fields.
            assert f'HUD {year} Continuum of Care Homeless Assistance Programs' in page
            date_note = '' if str(date.year) == year else ' The printed count year differs from the edition. Neither has been corrected.'
            receipt = dict(source_row=44,source_name=NAME,source_address=address,request='GET; no query',retrieved_utc=retrieved,sha256=digest(body),file_name=name,file_bytes=len(body),release=f'HUD {year} Continuum of Care Homeless Assistance Programs',status_in_source='not stated',terms_file=policies,native_geography='Continuum of Care: '+code,native_time_step='annual single-night count',coverage_start=str(date),coverage_end=str(date),collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=revision),snapshot=label,manual_steps='none',notes='Source: U.S. Department of Housing and Urban Development. The count date and Continuum of Care identifier are printed in the report.' + date_note)
            original.write_bytes(body)
            sidecar = Path(str(original)+'.sidecar.json')
            save_json(sidecar,receipt)
            metadata['files'][name] = receipt['sha256']
            metadata['files'][sidecar.name] = digest(sidecar.read_bytes())
            save_json(manifest,metadata)
            count += 1
            if count == batch_limit:
                return
    if gaps:
        raise RuntimeError(f"Incomplete local report inventory: see {gap_file}")
