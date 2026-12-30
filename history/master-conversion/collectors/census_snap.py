"""Collect both Census SAIPE county recipient time-series files unchanged."""
import argparse
import csv
from datetime import date, datetime, timezone
import io
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from census_gazetteer import ROOT, SNAPSHOTS, POLICIES, download, policy_section, save_json, digest
from read_continuum_workbooks import read_xls

ROW = 'row_39'
SOURCE = 'Census SNAP recipient estimates'
FOLDER = 'https://www2.census.gov/programs-surveys/saipe/datasets/time-series/model-tables/'
NAMES = ('cntysnap.csv', 'cntysnap.xls')
TERMS = Path('access_test/row_01/evidence')
PROGRAM = 'collectors/census_snap.py'


def collect(label, end_month):
    """Keep both time series whole, including periods outside the snapshot window."""
    assert re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]*', label)
    assert date.fromisoformat(end_month + '-01').year >= 2017
    destination = SNAPSHOTS / label / ROW
    if destination.exists():
        raise FileExistsError(destination)
    update = any(SNAPSHOTS.glob('*/row_39/manifest.json'))
    policies = []
    for name, address in POLICIES.items():
        path = TERMS / name
        saved = (ROOT / path).read_bytes()
        if update and policy_section(download(address)) != policy_section(saved):
            raise RuntimeError(f'Changed terms at {address}; skipped before data retrieval.')
        policies.append(dict(path=str(path), sha256=digest(saved), accepted=False))
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temporary:
        staging = Path(temporary) / ROW
        staging.mkdir()
        manifest = {}
        for name in NAMES:
            address = FOLDER + name
            body = download(address)
            retrieved = datetime.now(timezone.utc).isoformat()
            original = staging / name
            original.write_bytes(body)
            if name.endswith('.csv'):
                rows = list(csv.reader(io.StringIO(body.decode('ascii'), newline='')))
            else:
                worksheets = read_xls(original)
                assert len(worksheets) == 1, worksheets.keys()
                rows = next(iter(worksheets.values()))
            assert len(rows) > 3100
            header = next(row for row in rows[:10] if 'State FIPS code' in row)
            print(name, len(rows), header[:5], header[-1], flush=True)
            periods = []
            for value in header[3:]:
                match = re.fullmatch(r'Jul(?:y)?[- ](\d{4})', str(value), flags=re.I)
                if match:
                    periods.append(int(match.group(1)))
                elif re.fullmatch(r'\d{4}-07-01', str(value)):
                    periods.append(int(str(value)[:4]))
                else:
                    raise ValueError(f'Unrecognized SNAP period: {value!r}')
            citation = next(str(row[0]) for row in rows[:4] if 'U.S. Census Bureau' in str(row[0]))
            sidecar = staging / (name + '.sidecar.json')
            save_json(sidecar, dict(source_row=39, source_name=SOURCE, source_address=address,
                request='GET; no query or form', retrieved_utc=retrieved, sha256=digest(body), file_name=name,
                file_bytes=len(body), release=citation, status_in_source='not stated', terms_file=policies,
                native_geography='state and county', native_time_step='annual July reference',
                coverage_start=f'{min(periods)}-07', coverage_end=f'{max(periods)}-07',
                collector=dict(path=PROGRAM, commit=revision), snapshot=label, manual_steps='none',
                notes='See the separate release-date line in the original. Edition dates and observation dates differ.'))
            manifest[name] = digest(body)
            manifest[sidecar.name] = digest(sidecar.read_bytes())
        save_json(staging / 'manifest.json', dict(snapshot=label, end_month=end_month,
            snapshot_date=datetime.now(timezone.utc).date().isoformat(), files=manifest))
        staging.rename(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
