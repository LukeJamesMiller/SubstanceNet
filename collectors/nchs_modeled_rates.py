"""Collect three whole CDC county drug poisoning mortality tables, without splicing editions."""
import argparse
import csv
from datetime import date, datetime, timezone
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from time import sleep

from cdc_county_overdose import POLICY, POLICY_BODY, checked_host
from census_gazetteer import ROOT, SNAPSHOTS, digest, download, save_json

ROW = 'row_11'
EVIDENCE = ROOT/'access_test'/ROW/'evidence'
HOST = 'https://data.cdc.gov'
EDITIONS = ('pbkm-d27e', 'p56q-jrxg', 'rpvx-m2md')
PROFILE = HOST+'/api/views/{}.json'
EXPORT = HOST+'/api/v3/views/{}/export.csv?accessType=DOWNLOAD'
PUBLIC_POLICY = EVIDENCE/'works-current.txt'


def collect(label, end_month):
    """Verify all applicable licenses before fetching the first data file."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label)
    assert date.fromisoformat(end_month+'-01') >= date(2017, 1, 1)
    destination = SNAPSHOTS/label/ROW
    if destination.exists():
        raise FileExistsError(destination)
    policies = {}
    checked_host(HOST, [pattern.format(code) for pattern in (PROFILE, EXPORT) for code in EDITIONS], 1)
    if any(SNAPSHOTS.glob('*/row_11/manifest.json')):
        checked_host('https://www.usa.gov', [POLICY], 10)
        earlier, = POLICY_BODY.findall(PUBLIC_POLICY.read_bytes())
        current, = POLICY_BODY.findall(download(POLICY))
        if earlier != current:
            raise RuntimeError('Changed USAGov policy article. Skipped before download.')
    for code in EDITIONS:
        stored = json.loads((EVIDENCE/(code+'.txt')).read_bytes())
        sleep(1)
        profile = json.loads(download(PROFILE.format(code)))
        for field in ('license', 'licenseId', 'attribution', 'description'):
            if stored.get(field) != profile.get(field):
                raise RuntimeError(f'{code}: changed {field}. Skipped before data retrieval.')
        issued = profile['metadata']['custom_fields']['Common Core']['Issued']
        if issued[:7] <= end_month:
            policies[code] = profile
    destination.parent.mkdir(exist_ok=True, parents=True)
    commit = subprocess.check_output(['git','rev-parse','HEAD'], text=True, cwd=ROOT).strip()
    with TemporaryDirectory(dir=destination.parent) as temporary:
        directory = Path(temporary)/ROW
        directory.mkdir()
        for code, profile in policies.items():
            sleep(1)
            address = EXPORT.format(code)
            body = download(address)
            retrieved = datetime.now(timezone.utc).isoformat()
            path = directory/(code+'.csv')
            path.write_bytes(body)
            with path.open(encoding='utf-8-sig', newline='') as stream:
                reader = csv.DictReader(stream)
                assert reader.fieldnames == [column['name'] for column in profile['columns']]
                years = set()
                count = 0
                for record in reader:
                    assert None not in record and None not in record.values()
                    years.add(int(record['Year']))
                    count += 1
            assert count == int(profile['columns'][0]['cachedContents']['count'])
            custom = profile['metadata']['custom_fields']
            revision = datetime.fromtimestamp(profile['rowsUpdatedAt'], timezone.utc).date()
            citation = custom['Data Quality']['Suggested Citation'].replace('[Last accessed date]',retrieved[:10])
            terms = []
            for notice in (EVIDENCE/(code+'.txt'), PUBLIC_POLICY):
                terms.append(dict(path=str(notice.relative_to(ROOT)),sha256=digest(notice.read_bytes()),accepted=False))
            save_json(directory/(path.name+'.sidecar.json'), dict(source_row=11, source_name='NCHS model-based county overdose rates',
                source_address=address, request='GET; accessType=DOWNLOAD', retrieved_utc=retrieved, sha256=digest(body),
                file_name=path.name, file_bytes=len(body),release=f"{code}; issued {custom['Common Core']['Issued']}; rows updated {revision}",
                status_in_source='not stated',terms_file=terms,native_geography='county or equivalent',native_time_step='annual',
                coverage_start=f'{min(years)}-01-01', coverage_end=f'{max(years)}-12-31',collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=commit),
                snapshot=label,manual_steps='none',notes=citation+' No CDC or NCHS endorsement is implied.'))
            print(code, count, len(body), flush=True)
        save_json(directory/'manifest.json',dict(snapshot=label,end_month=end_month,snapshot_date=retrieved[:10],files={path.name:digest(path.read_bytes()) for path in sorted(directory.iterdir())}))
        directory.rename(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
    from nchs_resource_rates import collect_resource
    collect_resource(arguments.snapshot, arguments.end_month)
