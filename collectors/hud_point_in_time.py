"""Collect the verified annual District of Columbia Continuum of Care reports."""
import argparse
from datetime import UTC, datetime
import io
import json
from pathlib import Path
import re
import subprocess
from urllib.error import HTTPError

from pypdf import PdfReader
from census_population import ROOT, SNAPSHOTS, digest, download, save_json, screen

ROW = 'row_44'
NAME = 'HUD Point-in-Time counts'
EVIDENCE = ROOT/'access_test/row_44/research_20261203T022819Z-35c5d659_f03954fab8a2/evidence'
POLICIES = ROOT/'access_test/row_05/evidence'
NOTICES = ('hud-pub.pdf', 'hud-govern.pdf', 'q003-file-robots.txt')
YEARS = range(2017, 2026)
DATE = re.compile(r'Point.in.Time Date:\s*(\d{1,2}/\d{1,2}/\d{4})', re.I)


def policy_inventory(update):
    """Verify saved terms, including the 404 robots receipt. Recheck on updates."""
    result = []
    for name in NOTICES:
        path = POLICIES/name
        receipt = json.loads(Path(str(path)+'.json').read_text())
        body = path.read_bytes()
        assert digest(body) == receipt['sha256']
        if update:
            try:
                current = download(receipt['address'])
            except HTTPError as error:
                assert receipt['status'] == error.code == 404
            else:
                assert receipt['status'] == 200 and current == body, 'Changed policy; stop'
        result.append(dict(path=str(path.relative_to(ROOT)),sha256=digest(body),accepted=False))
    return result


def collect(label, end_month):
    """Use the count date printed in each edition; do not assume January 31."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label) and re.fullmatch(r'20\d\d-(0[1-9]|1[012])',end_month)
    directory = SNAPSHOTS/label/ROW
    directory.mkdir(parents=True,exist_ok=True)
    manifest = directory/'manifest.json'
    policies = policy_inventory(any(path != manifest for path in SNAPSHOTS.glob(f'*/{ROW}/manifest.json')))
    revision = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    metadata = json.loads(manifest.read_text()) if manifest.exists() else dict(snapshot=label,end_month=end_month,snapshot_date=datetime.now(UTC).date().isoformat(),files={})
    assert metadata['end_month'] == end_month
    for year in YEARS:
        if f'{year}-01' > end_month:
            continue
        header = json.loads((EVIDENCE/f'dc-{year}-report-head.json').read_text())
        address = header['address']
        original = directory/address.split('/')[-1]
        if original.name in metadata['files']:
            assert digest(original.read_bytes()) == metadata['files'][original.name]
            continue
        assert header['status'] == 200 and not original.exists()
        body = download(address)
        retrieved = datetime.now(UTC).isoformat()
        screen(body)
        assert body.startswith(b'%PDF-') and b'%%EOF' in body[-256:]
        reader = PdfReader(io.BytesIO(body))
        page = reader.pages[0].extract_text(extraction_mode='layout')
        assert 'DC-500' in page and 'Homeless' in page
        dates = DATE.findall(page)
        assert len(dates) == 1, repr([line.strip() for line in page.splitlines() if 'Date' in line])
        date = datetime.strptime(dates[0],'%m/%d/%Y').date()
        assert date.year == year
        receipt = dict(source_row=44,source_name=NAME,source_address=address,request='GET; no query',retrieved_utc=retrieved,sha256=digest(body),file_name=original.name,file_bytes=len(body),release=f'HUD {year} Continuum of Care Homeless Assistance Programs',status_in_source='not stated',terms_file=policies,native_geography='Continuum of Care: DC-500',native_time_step='annual single-night count',coverage_start=str(date),coverage_end=str(date),collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=revision),snapshot=label,manual_steps='none',notes='Source: U.S. Department of Housing and Urban Development. Preserve report-specific notes and categories; this is not a county count.')
        original.write_bytes(body)
        sidecar = Path(str(original)+'.sidecar.json')
        save_json(sidecar,receipt)
        metadata['files'][original.name] = digest(body)
        metadata['files'][sidecar.name] = digest(sidecar.read_bytes())
        save_json(manifest,metadata)
        print(year,date,len(body),flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
    from hud_pit_regional import collect_regional
    collect_regional(arguments.snapshot,arguments.end_month)
