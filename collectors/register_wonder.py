"""Register validated national WONDER exports without a new CDC request."""
import argparse
import csv
import io
import json
import os
import re
import subprocess
from hashlib import sha256
from pathlib import Path

from index_changed_source import index

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = Path.home() / '.substancenet-wonder'
RECORDS = ROOT / 'collection_records/wonder'
PLAN = RECORDS / 'job-plan.json'
ROW = 'row_09'
MANIFEST = 'manifest.json'
TOKEN_PATTERN = re.compile(rb'(?:[ps]k\.eyJ[A-Za-z0-9_-]+\.|gh[pousr]_[A-Za-z0-9]{30,})')


def store(path, content):
    """Never overwrite a previous original or sidecar with different bytes."""
    if path.exists():
        assert path.read_bytes() == content, path.name
    else:
        path.write_bytes(content)
    return sha256(content).hexdigest()


def encode(record):
    """Serialize a sidecar or manifest deterministically."""
    return (json.dumps(record, indent=2) + '\n').encode()


def register(snapshot, end_month, original_directory=PRIVATE):
    """Join browser receipts to staged files and check the changed snapshot row."""
    directory = ROOT / 'snapshots' / snapshot
    metadata = json.loads((directory / MANIFEST).read_text())
    assert metadata['snapshot'] == snapshot and metadata['end_month'] == end_month
    destination = directory / ROW
    destination.mkdir(exist_ok=True)
    source_path = destination / MANIFEST
    manifest = {key: metadata[key] for key in ('snapshot','end_month','snapshot_date')}
    manifest['files'] = json.loads(source_path.read_text())['files'] if source_path.exists() else {}
    plan = json.loads(PLAN.read_text())
    secrets = [value.encode() for name,value in os.environ.items() if value and len(value)>=8 and re.search(r'(?:TOKEN|API_KEY|PASSWORD)$',name)]
    files = rows = size = suppressed = zeros = 0
    for job in plan['jobs']:
        if job['state'] != 'validated-private-original':
            continue
        receipt_path = ROOT / job['receipt']
        receipt = json.loads(receipt_path.read_text())
        filename = receipt['file_name']
        assert filename == job['job_id']+'.tsv' and receipt['stage'] == 'validated export'
        # Previously registered jobs keep their checked bytes and execution provenance.
        if filename in manifest['files']:
            assert manifest['files'][filename] == receipt['sha256']
            assert filename+'.sidecar.json' in manifest['files']
            continue
        content = (original_directory / filename).read_bytes()
        assert sha256(content).hexdigest() == receipt['sha256'] and len(content) == receipt['file_bytes']
        assert not TOKEN_PATTERN.search(content) and not any(secret in content for secret in secrets), filename
        data, footer = content.decode('utf-8-sig').split('"---"',1)
        assert all(marker in footer for marker in ('Suggested Citation:', 'Caveats:', 'Query Parameters:'))
        parsed = csv.DictReader(io.StringIO(data), delimiter='\t')
        count = 0
        for record in parsed:
            deaths = record['Deaths']
            assert deaths == 'Suppressed' or deaths == '0' or (deaths.isdecimal() and int(deaths) >= 10), filename
            suppressed += deaths == 'Suppressed'
            zeros += deaths == '0'
            count += 1
        assert count == receipt['rows'] and parsed.fieldnames == receipt['columns']
        terms = RECORDS / (job['database'].lower()+'-agreement.txt')
        assert sha256(terms.read_bytes()).hexdigest() == receipt['agreement_sha256']
        # Early browser logs did not record HEAD. Identify the archived execution evidence separately.
        provenance_commit = subprocess.check_output(['git','log','-1','--format=%H','--',job['receipt']], cwd=ROOT,text=True).strip()
        assert provenance_commit, 'Commit the collection receipt before snapshot registration'
        sidecar = dict(source_row=9, source_name='CDC WONDER multiple cause of death', source_address=receipt['address'],
                       request=receipt['controls'], retrieved_utc=receipt['downloaded_utc'], sha256=receipt['sha256'],
                       file_name=filename, file_bytes=len(content), release=receipt['suggested_filename'].removesuffix('.tsv'),
                       status_in_source=job['release_status'], terms_file=dict(path=str(terms.relative_to(ROOT)),
                       sha256=receipt['agreement_sha256'], accepted_utc=receipt['clicked_utc']), native_geography=plan['geography'],
                       native_time_step=job['frequency'], coverage_start=job['start'], coverage_end=job['end'],
                       collector=dict(name='collectors/wonder_browser.py',commit=receipt.get('collector_commit','Execution HEAD not logged'),
                       browser_receipt=job['receipt'],receipt_commit=provenance_commit),
                       snapshot=snapshot, manual_steps='None', notes='Public browser entry and selected controls recorded. See original footer for query settings, citations and caveats. Q-039 applies.')
        manifest['files'][filename] = store(destination / filename, content)
        manifest['files'][filename+'.sidecar.json'] = store(destination / (filename+'.sidecar.json'), encode(sidecar))
        files += 1
        rows += count
        size += len(content)
    source_path.write_bytes(encode(manifest))
    index(snapshot,ROW)
    print(f'{files} newly registered originals; {size} bytes; {rows} rows; {suppressed} suppressed deaths cells; {zeros} explicit zeros')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    parser.add_argument('--original-dir', type=Path, default=PRIVATE,
                        help='Coordinator staging directory for the originals being registered')
    options = parser.parse_args()
    register(options.snapshot, options.end_month, options.original_dir)
