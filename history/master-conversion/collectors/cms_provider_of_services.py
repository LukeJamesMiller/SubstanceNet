"""Stage whole CMS Provider of Services CSVs by quarter for Release publication."""
import argparse
from collections import Counter
import csv
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
import subprocess
import time
from urllib.error import HTTPError
from email.utils import parsedate_to_datetime
from urllib.parse import unquote, urlsplit

from census_gazetteer import ROOT, digest, save_json
from census_health_insurance import screen
from cms_geographic_rates import CMSFiles, EVIDENCE

STAGING = Path.home() / 'substancenet-release-staging'
REPORTS = ROOT / 'collection_records/provider-of-services'
INVENTORY = next((ROOT / 'access_test/row_29').glob('*/storage-inventory.csv'))
NOTICES = ('legacy-catalog.txt','api-faq.txt','works-current.txt','data-robots-final.txt')
UNRESOLVED_LABEL = ('qies','2025-01-01')
BACKOFF_SECONDS = 300
SOURCE = 'CMS Provider of Services file'
PROGRAM = 'collectors/cms_provider_of_services.py'
RELEASE_ROOT = 'https://github.com/LukeJamesMiller/SubstanceNet/releases/download/'


def notices():
    """Validate the applicable saved catalog, policies and host rules."""
    entries = []
    for name in NOTICES:
        path = EVIDENCE / name
        receipt = json.loads(Path(str(path)+'.json').read_bytes())
        assert digest(path.read_bytes()) == receipt['sha256']
        entries.append(dict(path=str(path.relative_to(ROOT)),sha256=receipt['sha256'],accepted=False))
    return entries


def profile(path):
    """Count facility rows without altering columns or assigning facilities to counties."""
    states = Counter()
    blank_ids = 0
    with path.open(encoding='utf-8-sig',newline='') as stream:
        reader = csv.reader(stream)
        columns = next(reader)
        lookup = [column.upper() for column in columns]
        assert len(lookup) == len(set(lookup))
        for field in ('PRVDR_NUM','STATE_CD','ST_ADR','ZIP_CD','FIPS_CNTY_CD','FIPS_STATE_CD'):
            assert field in lookup, field
        state_position = lookup.index('STATE_CD')
        id_position = lookup.index('PRVDR_NUM')
        for record in reader:
            assert len(record) == len(columns), f'Width at physical line {reader.line_num}'
            states[record[state_position]] += 1
            blank_ids += record[id_position] == ''
    assert states
    return dict(fields=columns,records=sum(states.values()),records_by_state_label=states,blank_provider_identifiers=blank_ids)


def stage(label, end_month):
    """Stage one unfinished observation quarter. Keep downloads reusable on parser failure."""
    assert (label,end_month) == ('first-2025-12','2025-12'), 'Refresh terms and catalog for later snapshots.'
    with INVENTORY.open(newline='') as stream:
        entries = [row for row in csv.DictReader(stream) if row['scope']=='in-period observation']
    assert len(entries)==69
    terms = notices()
    revision = subprocess.check_output(['git','rev-parse','HEAD'],text=True,cwd=ROOT).strip()
    cooldown = STAGING/label/'provider-of-services'/'retry-after.txt'
    if cooldown.exists() and float(cooldown.read_text()) > time.time():
        raise RuntimeError('CMS cooldown remains active; leave this source idle.')
    client = CMSFiles()
    start = time.monotonic()
    for quarter in sorted({row['quarter_start'] for row in entries},reverse=True):
        processed = False
        for row in entries:
            family = row['family']
            if row['quarter_start'] != quarter or (family,quarter) == UNRESOLVED_LABEL:
                continue
            record_path = REPORTS/label/f'{family}-{quarter}.json'
            if record_path.exists():
                continue
            processed = True
            url = row['csv_url']
            name = unquote(Path(urlsplit(url).path).name)
            directory = STAGING/label/'provider-of-services'/family/quarter
            directory.mkdir(parents=True,exist_ok=True)
            original = directory/name
            sidecar = Path(str(original)+'.sidecar.json')
            if not sidecar.exists():
                assert not original.exists()
                print(f'{time.monotonic()-start:.1f}s GET {family} {quarter}',flush=True)
                try:
                    body = client.get(url)
                except HTTPError as error:
                    if error.code != 429:
                        raise
                    # Persist the wait across invocations and stop this batch on throttling.
                    header = error.headers.get('Retry-After')
                    until = time.time() + BACKOFF_SECONDS
                    if header:
                        deadline = time.time() + int(header) if header.isdigit() else parsedate_to_datetime(header).timestamp()
                        until = max(until,deadline)
                    cooldown.write_text(str(until))
                    raise
                timestamp = datetime.now(UTC).isoformat()
                screen(body)
                assert not body.lstrip().startswith(b'<') and (not row['advertised_bytes'] or len(body)==int(row['advertised_bytes']))
                original.write_bytes(body)
                first_day,last_day = row['observation_interval'].split('/')
                receipt = dict(source_row=29,source_name=SOURCE,source_address=url,request='GET; no query',retrieved_utc=timestamp,
                    file_name=name,file_bytes=len(body),sha256=digest(body),release=f'{family} {quarter}',status_in_source='not stated',terms_file=terms,
                    native_geography='provider or laboratory address',native_time_step='quarterly extract',coverage_start=first_day,coverage_end=last_day,
                    collector=dict(path=PROGRAM,commit=revision),snapshot=label,manual_steps='none',notes='Source: Centers for Medicare & Medicaid Services. Catalog interval labels this extract, not facility operation dates.',
                    publication_status='staged only',planned_asset_url=f'{RELEASE_ROOT}{label}-pos-{family}-{quarter}/{name}')
                save_json(sidecar,receipt)
                del body
            receipt = json.loads(sidecar.read_bytes())
            with original.open('rb') as stream:
                assert hashlib.file_digest(stream,'sha256').hexdigest() == receipt['sha256']
            assert original.stat().st_size == receipt['file_bytes']
            result = profile(original)
            record_path.parent.mkdir(parents=True,exist_ok=True)
            save_json(record_path,{**receipt, 'csv_profile':result})
            print(f'{family}: {result["records"]} records, {len(result["fields"])} fields',flush=True)
        if processed:
            return
    print('No remaining unambiguous in-period CSV in the saved inventory.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    stage(arguments.snapshot, arguments.end_month)
