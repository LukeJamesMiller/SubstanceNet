"""Collect the three national HUD Continuum of Care archives approved by Q-007."""
import argparse
from datetime import datetime, timezone
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import time
from zipfile import ZipFile

from census_gazetteer import ROOT, SNAPSHOTS, digest, download, save_json

ROW = 'row_05'
SOURCE = 'HUD Continuum of Care boundary files'
PROGRAM = 'collectors/hud_coc_boundaries.py'
EVIDENCE = Path('access_test/row_05/evidence')
HEADERS = ROOT / 'access_test/row_05/requests'
POLICIES = ('hud-govern.pdf', 'hud-pub.pdf')
YEARS = (2023, 2024, 2025)


def collect(label, end_month):
    """Keep each authorized national edition intact; earlier GIS layers are separate products."""
    if end_month != '2025-12' or not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]*', label):
        raise ValueError('Expected a snapshot label and the verified December 2025 inventory.')
    directory = SNAPSHOTS / label / ROW
    if directory.exists():
        raise FileExistsError(directory)
    update = any(SNAPSHOTS.glob('*/' + ROW + '/manifest.json'))
    terms = []
    for name in POLICIES:
        path = EVIDENCE / name
        receipt = json.loads((ROOT / (str(path) + '.json')).read_text())
        saved = (ROOT / path).read_bytes()
        assert digest(saved) == receipt['sha256']
        if update and download(receipt['address']) != saved:
            raise RuntimeError('HUD publication policy changed; skipped before data retrieval.')
        terms.append(dict(path=str(path), sha256=digest(saved), accepted=False, authority='Q-007'))
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    manifest = dict(snapshot=label, end_month=end_month, snapshot_date=datetime.now(timezone.utc).date().isoformat(), files={})
    start = time.monotonic()
    for year in YEARS:
        receipt = json.loads((HEADERS / f'q003-{year}.json').read_text())
        address = receipt['address']
        name = address.rsplit('/', 1)[1]
        print(f'{time.monotonic()-start:.1f}s GET {name}', flush=True)
        body = download(address)
        retrieved = datetime.now(timezone.utc).isoformat()
        with ZipFile(BytesIO(body)) as archive:
            assert archive.testzip() is None and archive.namelist()
        directory.mkdir(parents=True, exist_ok=True)
        (directory / name).write_bytes(body)
        sidecar = directory / (name + '.sidecar.json')
        save_json(sidecar, dict(source_row=5, source_name=SOURCE, source_address=address,
            request='GET; no query or form', retrieved_utc=retrieved, file_name=name, file_bytes=len(body),
            sha256=digest(body), release=name[:-4], status_in_source='not stated', terms_file=terms,
            native_geography='continuum of care', native_time_step='annual boundary edition',
            coverage_start=str(year), coverage_end=str(year), collector=dict(path=PROGRAM, commit=revision),
            snapshot=label, manual_steps='none', notes='Year in national archive label, not an inferred period of validity. HUD Exchange documentation gaps do not revoke Q-007.'))
        manifest['files'][name] = digest(body)
        manifest['files'][sidecar.name] = digest(sidecar.read_bytes())
        save_json(directory / 'manifest.json', manifest)
        time.sleep(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
