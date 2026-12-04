"""Collect HUD notices that issue area rent schedules for distinct effective periods."""
import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import re
import subprocess
from urllib.robotparser import RobotFileParser

from census_population import ROOT, SNAPSHOTS, USER_AGENT, digest, download, save_json, screen

ROW = 'row_40'
SOURCE = 'HUD Fair Market Rents'
MANIFEST = 'manifest.json'
POLICIES = ('row_08/evidence/govinfo-robots.txt', 'row_08/evidence/govinfo-policy.html',
            'row_05/evidence/hud-pub.pdf', 'row_05/evidence/hud-govern.pdf')
BASE = 'https://www.govinfo.gov/content/pkg/FR-{date}/html/{number}.htm'
PRINT_NOTICE = '2020-04996'
PRINT_BASE = 'https://www.govinfo.gov/content/pkg/FR-{date}/pdf/{number}.pdf'
# Publication dates and document numbers from the verified Federal Register inventory.
NOTICES = [('2016-11-07','2016-26874',2017), ('2017-03-30','2017-06298',2017),
           ('2018-02-20','2018-03398',2018), ('2019-03-14','2019-04691',2019),
           ('2020-03-11','2020-04996',2020), ('2021-03-19','2021-05782',2021),
           ('2022-03-10','2022-05040',2022), ('2023-03-20','2023-05630',2023),
           ('2024-02-09','2024-02666',2024), ('2025-03-28','2025-05345',2025)]


def collect(label, end_month):
    """Save each full notice. A notice does not establish all areas' national base rents."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label) and re.fullmatch(r'20\d\d-(0[1-9]|1[012])',end_month)
    directory = SNAPSHOTS/label/ROW
    directory.mkdir(parents=True,exist_ok=True)
    manifest = directory/MANIFEST
    update = any(path != manifest for path in SNAPSHOTS.glob(f'*/{ROW}/{MANIFEST}'))
    policies = []
    rules = RobotFileParser()
    for name in POLICIES:
        path = ROOT/'access_test'/name
        receipt = json.loads(Path(str(path)+'.json').read_text())
        body = path.read_bytes()
        assert digest(body) == receipt['sha256']
        if update:
            assert download(receipt['address']) == body, 'Changed source policy; stop'
        if name == POLICIES[0]:
            rules.parse(body.decode().splitlines())
        policies.append(dict(path=str(path.relative_to(ROOT)),sha256=digest(body),accepted=False))
    revision = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    metadata = json.loads(manifest.read_text()) if manifest.exists() else dict(snapshot=label,end_month=end_month,snapshot_date=datetime.now(UTC).date().isoformat(),files={})
    assert metadata['end_month'] == end_month
    # The 2020 HTML lacks a bedroom heading. Collect its printed table to resolve the units.
    jobs = [(date, number, year, False) for date, number, year in NOTICES]
    jobs.extend((date, number, year, True) for date, number, year in NOTICES if number == PRINT_NOTICE)
    for date, number, fiscal_year, printed in jobs:
        if date[:7] > end_month:
            continue
        template = PRINT_BASE if printed else BASE
        address = template.format(date=date,number=number)
        original = directory/(number+('.pdf' if printed else '.htm'))
        if original.name in metadata['files']:
            assert digest(original.read_bytes()) == metadata['files'][original.name]
            continue
        assert not original.exists() and rules.can_fetch(USER_AGENT,address)
        body = download(address)
        retrieved = datetime.now(UTC).isoformat()
        if printed:
            assert body.startswith(b'%PDF-') and b'%%EOF' in body[-256:]
        else:
            assert ('FR Doc No: '+number).encode() in body and b'DEPARTMENT OF HOUSING AND URBAN DEVELOPMENT' in body and b'Fair Market Rent' in body
        screen(body)
        receipt = dict(source_row=40,source_name=SOURCE,source_address=address,request='GET; no query',retrieved_utc=retrieved,sha256=digest(body),file_name=original.name,file_bytes=len(body),release=f'FY {fiscal_year}, Federal Register {date}, {number}',status_in_source='published notice',terms_file=policies,native_geography='HUD rent area as named; no inferred county code',native_time_step='federal fiscal year with within-year effective date',coverage_start=f'FY {fiscal_year}; see effective date in notice',coverage_end=f'FY {fiscal_year}',collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=revision),snapshot=label,manual_steps='none',notes='Source: U.S. Department of Housing and Urban Development, Federal Register. This is not the national base schedule.')
        original.write_bytes(body)
        sidecar = Path(str(original)+'.sidecar.json')
        save_json(sidecar,receipt)
        metadata['files'][original.name] = digest(body)
        metadata['files'][sidecar.name] = digest(sidecar.read_bytes())
        save_json(manifest,metadata)
        print(date,len(body),flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
