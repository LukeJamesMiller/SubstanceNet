"""Collect the two NCHS county classification editions authorized by Q-008."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from urllib.robotparser import RobotFileParser

from census_gazetteer import ROOT, SNAPSHOTS, USER_AGENT, digest, download, save_json
from derive_nchs_classifications import build_tables

SOURCE = 'NCHS Urban-Rural Classification Scheme for Counties'
ROW = 'row_07'
BASE = 'https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/OAE/urbanrural/'
FILES = {'2013': 'NCHSURCodes2013-Past-Version.xlsx', '2023': 'NCHSUR2023_3156.csv'}
AUTHORITY = Path('protocols/dataset_specification.md')
APPROVAL_PREFIX = 'For row 7, request the CDC classification page'
EVIDENCE = Path('access_test/row_07/evidence')
DOCUMENTATION = ('q004-reuse.txt', 'q004-classification.txt', 'q004-file-robots.txt')
VERIFIED_END = '2025-12'


def collect(label, end_month):
    """Use the approved addresses only. Stage the complete checked source atomically."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label) and end_month == VERIFIED_END
    destination = SNAPSHOTS / label / ROW
    if destination.exists():
        raise FileExistsError(destination)
    approval, = [line for line in (ROOT / AUTHORITY).read_text().splitlines() if line.startswith(APPROVAL_PREFIX)]
    terms = [dict(path=str(AUTHORITY), sha256=digest((ROOT / AUTHORITY).read_bytes()),
                  authority=approval, accepted=False)]
    for filename in DOCUMENTATION:
        path = EVIDENCE / filename
        saved = (ROOT / path).read_bytes()
        receipt = json.loads((ROOT / path.with_suffix('.txt.json')).read_text())
        assert digest(saved) == receipt['sha256']
        terms.append(dict(path=str(path), sha256=receipt['sha256'], status=receipt['status'], accepted=False))
    # Neither denied page is license text. The source-specific ruling governs these two GETs.
    for previous in SNAPSHOTS.glob('*/row_07/manifest.json'):
        receipts = list(previous.parent.glob('*.sidecar.json'))
        assert receipts
        baseline = json.loads(receipts[0].read_text())['terms_file']
        if approval != baseline[0]['authority'] or terms[1:] != baseline[1:]:
            raise RuntimeError('Changed authority or documentation. Skipped source before data requests.')
    rules = RobotFileParser()
    rules.parse(download(BASE.split('/pub/')[0] + '/robots.txt').decode().splitlines())
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    destination.parent.mkdir(parents=True, exist_ok=True)
    start = monotonic()
    with TemporaryDirectory(dir=destination.parent) as temporary:
        staging = Path(temporary) / ROW
        staging.mkdir()
        for year, filename in FILES.items():
            address = BASE + filename
            assert rules.can_fetch(USER_AGENT, address), 'File no longer allowed by robots'
            sleep(1)
            body = download(address)
            retrieved = datetime.now(timezone.utc).isoformat()
            (staging / filename).write_bytes(body)
            save_json(staging / (filename + '.sidecar.json'), dict(source_row=7, source_name=SOURCE,
                source_address=address, request='GET; no query or form', retrieved_utc=retrieved,
                sha256=digest(body), file_bytes=len(body), file_name=filename, release=year,
                status_in_source='not stated', terms_file=terms, native_geography='county or county equivalent',
                native_time_step='classification edition', coverage_start='1990-based' if year == '2013' else year,
                coverage_end=year, collector=dict(path=str(Path(__file__).relative_to(ROOT)), commit=revision),
                snapshot=label, manual_steps='none', notes=f'Source: National Center for Health Statistics. '
                f'{year} NCHS Urban-Rural Classification Scheme for Counties, {filename}. Edition labels are not publication dates.'))
            print(f'{monotonic()-start:.1f}s: {filename}, {len(body)} bytes', flush=True)
        build_tables(staging, FILES, destination.parent)
        hashes = {path.name: digest(path.read_bytes()) for path in sorted(staging.iterdir())}
        save_json(staging / 'manifest.json', dict(snapshot=label, end_month=end_month,
            snapshot_date=datetime.now(timezone.utc).date().isoformat(), files=hashes))
        staging.rename(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
