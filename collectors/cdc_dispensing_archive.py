"""Collect whole archived CDC county dispensing pages under Q-011."""
import argparse
from datetime import UTC, datetime
from importlib import import_module
import json
from pathlib import Path
import re
import subprocess
import sys

from census_gazetteer import ROOT, SNAPSHOTS, digest, download, save_json

sys.path.insert(0, str(ROOT))
TEST = import_module('access_test.row_14.research_20261203T022819Z-35c5d659_76f17483a0d7.probe_q011')
YEARS = (2017, 2018, 2020)
NOTICE = ('Source: CDC, National Center for Injury Prevention and Control; IQVIA dispensing data. '
          'Originals are available free from CDC. Derived outputs are SubstanceNet calculations. '
          'No endorsement by CDC or IQVIA is implied.')
POLICY = Path('manual/packages/cdc-browser-20261203/BROWSER_REVIEW.md')
ROW = 'row_14'


def collect(label, end_month):
    """Stage whole pages separately from the snapshot until the period labels are checked."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label) and re.fullmatch(r'20(1[7-9]|2[0-5])-12', end_month)
    if (SNAPSHOTS / label / ROW).exists():
        raise FileExistsError(label)
    if any(SNAPSHOTS.glob('*/row_14/manifest.json')):
        raise RuntimeError('First verify current CDC policy against the Q-011 browser review before an update.')
    staging = ROOT / '.git' / 'collection-staging' / label / ROW
    staging.mkdir(parents=True, exist_ok=True)
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    for year in YEARS:
        if year > int(end_month[:4]):
            continue
        address = TEST.ADDRESSES[f'archive-{year}']
        filename = address.rsplit('/', 1)[1]
        original = staging / filename
        receipt = staging / (filename + '.sidecar.json')
        if receipt.exists():
            assert digest(original.read_bytes()) == json.loads(receipt.read_text())['sha256']
            continue
        TEST.preflight(address)
        body = download(address)
        now = datetime.now(UTC).isoformat()
        assert not TEST.guard(body) and b'This page is archived' in body and b'<table' in body
        original.write_bytes(body)
        save_json(receipt, dict(source_row=14, source_name='CDC opioid dispensing rates', source_address=address,
            request='GET; no query', retrieved_utc=now, sha256=digest(body), file_name=filename, file_bytes=len(body),
            release=f'CDC Archives {year} county page', status_in_source='archived; no longer updated',
            terms_file=dict(path=str(POLICY), sha256=digest((ROOT / POLICY).read_bytes()), authority='Q-011', accepted=False),
            native_geography='county', native_time_step='annual', coverage_start=str(year), coverage_end=str(year),
            collector=dict(path=str(Path(__file__).relative_to(ROOT)), commit=revision), snapshot=label,
            manual_steps='none for the data request', notes=NOTICE))
        print(year, len(body), flush=True)
    return staging


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    from derive_dispensing_archive import finish
    finish(collect(arguments.snapshot, arguments.end_month), arguments.snapshot, arguments.end_month)
