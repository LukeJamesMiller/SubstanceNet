"""Stage and verify the unfiltered annual CMS prescriber originals under Q-030."""
import argparse
from collections import Counter
import csv
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time
from urllib.parse import urlsplit
from urllib.request import Request, build_opener

from census_gazetteer import DirectOnly, ROOT, USER_AGENT, digest, save_json
from census_health_insurance import screen
from cms_geographic_rates import CMSFiles, HOST, DELAY
from cms_provider_of_services import STAGING, RELEASE_ROOT, notices

INVENTORY = next((ROOT / 'access_test/row_18').glob('*/inventory.csv'))
REPORTS = ROOT / 'collection_records/part-d-prescribers'
SOURCE = 'CMS Medicare Part D prescribers'
PROGRAM = 'collectors/cms_part_d_prescribers.py'
BLOCK = 1024 * 1024
OVERLAP = 8192
NPI = re.compile('[0-9]{10}')
CLAIMS = 'Opioid_Tot_Clms'


def profile(path):
    """Validate complete CSV widths and NPI keys. Keep ZIPs and flag values as text."""
    states = Counter()
    zip_lengths = Counter()
    blank_or_zero = Counter()
    identifiers = set()
    flags = {}
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.reader(stream)
        fields = next(reader)
        assert len(set(fields)) == len(fields)
        positions = {field: fields.index(field) for field in ('Prscrbr_NPI','Prscrbr_State_Abrvtn','Prscrbr_Zip5',CLAIMS)}
        flag_positions = {field: fields.index(field) for field in fields if 'sprsn_flag' in field.lower()}
        for field in flag_positions:
            flags[field] = Counter()
        for record in reader:
            assert len(record) == len(fields), reader.line_num
            identifier = record[positions['Prscrbr_NPI']]
            assert NPI.fullmatch(identifier) and identifier not in identifiers
            identifiers.add(identifier)
            states[record[positions['Prscrbr_State_Abrvtn']]] += 1
            zip_lengths[len(record[positions['Prscrbr_Zip5']])] += 1
            value = record[positions[CLAIMS]]
            if not value or re.fullmatch(r'0+(?:\.0+)?', value):
                blank_or_zero[value] += 1
            for field, position in flag_positions.items():
                flags[field][record[position]] += 1
    assert identifiers and flags
    return dict(records=len(identifiers), fields=fields, records_by_state_label=states, zip_field_lengths=zip_lengths,
                opioid_claim_blank_and_zero=blank_or_zero, suppression_flag_values=flags)


def stage(label, end_month):
    """Retain complete downloads on parser errors and never publish a partial response."""
    assert (label,end_month) == ('first-2025-12','2025-12'), 'Refresh terms and inventory for later snapshots.'
    revision = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    terms = notices()
    rules = CMSFiles().rules
    with INVENTORY.open(newline='') as stream:
        rows = [row for row in csv.DictReader(stream) if row['scope_note'] == 'in-period data year']
    assert [int(row['data_year']) for row in rows] == list(range(2017,2025))
    records = REPORTS / label
    records.mkdir(exist_ok=True, parents=True)
    directory = STAGING / label / 'part-d-prescribers'
    directory.mkdir(exist_ok=True, parents=True)
    for row in rows:
        year = row['data_year']
        report = records / f'{year}.json'
        if report.exists():
            continue
        address = row['csv_address']
        assert address.startswith(HOST+'/') and rules.can_fetch(USER_AGENT,address)
        metadata = (ROOT / row['receipt_path']).with_suffix('.body').read_bytes()
        assert digest(metadata) == row['receipt_body_sha256']
        resource, = [item for item in json.loads(metadata)['data'] if item['downloadURL'] == address]
        size = int(row['advertised_csv_bytes'])
        assert size == resource['fileSize'] and year in resource['name']
        path = directory / Path(urlsplit(address).path).name
        sidecar = Path(str(path)+'.sidecar.json')
        if not sidecar.exists():
            assert not path.exists()
            temporary = Path(str(path)+'.partial')
            time.sleep(DELAY)
            started = time.monotonic()
            print('GET', year, flush=True)
            with build_opener(DirectOnly()).open(Request(address, headers={'User-Agent':USER_AGENT}), timeout=90) as response:
                assert response.status == 200
                checksum = hashlib.sha256()
                previous = b''
                with temporary.open('wb') as stream:
                    while block := response.read(BLOCK):
                        screen(previous + block)
                        previous = block[-OVERLAP:]
                        checksum.update(block)
                        stream.write(block)
                        if stream.tell() % (100 * BLOCK) == 0:
                            print(year, stream.tell(), 'bytes;', round(time.monotonic()-started),'seconds',flush=True)
                assert temporary.stat().st_size == size
            receipt = dict(source_row=18,source_name=SOURCE,source_address=address,request='GET; no query',retrieved_utc=datetime.now(UTC).isoformat(),
                sha256=checksum.hexdigest(),file_name=path.name,file_bytes=size,release=resource['name'],status_in_source='not stated',terms_file=terms,
                native_geography='prescriber address',native_time_step='annual',coverage_start=f'{year}-01-01',coverage_end=f'{year}-12-31',
                collector=dict(path=PROGRAM,commit=revision),snapshot=label,manual_steps='none',notes='Centers for Medicare & Medicaid Services. Preserve blanks, suppression flags and observed zeros. Data year is not publication year.',
                publication_status='staged only',planned_asset_url=f'{RELEASE_ROOT}{label}-part-d-prescribers/{path.name}')
            temporary.rename(path)
            save_json(sidecar,receipt)
        receipt = json.loads(sidecar.read_bytes())
        with path.open('rb') as stream:
            assert hashlib.file_digest(stream,'sha256').hexdigest() == receipt['sha256']
        assert path.stat().st_size == receipt['file_bytes'] == size
        result = profile(path)
        save_json(report,{**receipt,'csv_profile':result})
        print(year, result['records'],'records',flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    stage(arguments.snapshot,arguments.end_month)
