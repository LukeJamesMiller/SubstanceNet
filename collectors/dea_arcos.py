"""Collect the combined DEA ARCOS reporting-year PDFs from the verified bulk inventory."""
import argparse
from datetime import date, datetime, timezone
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import time

from pypdf import PdfReader
from arcos_predecessor import collect_predecessor
from derive_arcos_zip_prefixes import derive as derive_predecessor_prefixes
from derive_arcos_state_quarters import derive as derive_predecessor_quarters
from derive_arcos_rankings import derive as derive_predecessor_rankings
from derive_arcos_buyers import REPORTS as PREDECESSOR_BUYER_REPORTS, derive as derive_predecessor_buyers
from profile_arcos_predecessor import profile as profile_predecessor
from profile_arcos_sections import profile as profile_sections
from derive_arcos_early_combined import derive as derive_early_report_two
from derive_arcos_later_combined import derive as derive_later_report_two
from derive_arcos_population_rates import derive as derive_population_rates
from derive_arcos_combined_rankings import derive as derive_combined_rankings
from derive_arcos_national_buyers import derive as derive_national_buyers
from derive_arcos_state_buyers import derive as derive_state_buyers
from derive_arcos_early_zip import derive as derive_early_zip
from derive_arcos_later_zip import derive as derive_later_zip
from census_gazetteer import ROOT, SNAPSHOTS, digest, download, save_json

EVIDENCE = ROOT / 'access_test/row_22/research_20261203T022819Z-35c5d659_13c714513598'
ROW = 'row_22'
NAME = 'DEA ARCOS retail drug summary reports'
PROGRAM = 'collectors/dea_arcos.py'
FIRST_YEAR = 2016
LAST_VERIFIED = 2025
DATE_RANGE = re.compile(r'(\d{1,2}/\d{1,2}/\d{4})\s+(?:TO|THROUGH|-)\s+(\d{1,2}/\d{1,2}/\d{4})', re.I)
NOTE = ('U.S. Department of Justice, Drug Enforcement Administration, Diversion Control Division, ARCOS Retail Drug Summary Reports. '
        'Tables describe distribution, not patient dispensing. Revisions may occur without notice. No agency endorsement implied.')


def profile_pdf(body, year):
    """Inspect title and heading pages; distinguish an unlabeled span from a full year."""
    assert body.startswith(b'%PDF-') and body.rstrip().endswith(b'%%EOF')
    document = PdfReader(BytesIO(body))
    assert len(document.pages) > 1
    text = '\n'.join(page.extract_text() for page in document.pages[:2])
    spans = set()
    for first, last in DATE_RANGE.findall(text):
        start = datetime.strptime(first, '%m/%d/%Y').date()
        end = datetime.strptime(last, '%m/%d/%Y').date()
        assert start <= end and start.year == end.year == year
        spans.add((start.isoformat(), end.isoformat()))
    assert len(spans) <= 1
    coverage = next(iter(spans), ('not verified', 'not verified'))
    return dict(pages=len(document.pages), heading_text_characters=len(text.strip()), first=coverage[0], last=coverage[1],
                pdf_created=document.metadata.get('/CreationDate', 'not stated'))


def collect(label, end_month):
    """Save each complete PDF and its actual date evidence before advancing the manifest."""
    end = date.fromisoformat(end_month + '-01')
    assert re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]*', label) and FIRST_YEAR < end.year <= LAST_VERIFIED
    destination = SNAPSHOTS / label / ROW
    if destination.exists():
        raise FileExistsError(destination)
    receipts = {entry['label']: entry for entry in map(json.loads, (EVIDENCE/'requests.jsonl').read_text().splitlines())}
    policy = receipts['justice-policy']
    policy_path = EVIDENCE / policy['file']
    assert digest(policy_path.read_bytes()) == policy['sha256']
    if any(SNAPSHOTS.glob('*/row_22/manifest.json')) and digest(download(policy['url'])) != policy['sha256']:
        raise RuntimeError('Justice policy response changed; check terms before requesting files.')
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    destination.mkdir(parents=True)
    manifest = dict(snapshot=label, end_month=end_month, snapshot_date=datetime.now(timezone.utc).date().isoformat(), files={})
    started = time.monotonic()
    for year in range(FIRST_YEAR, end.year+1):
        address = receipts[f'headers-{year}']['url']
        print(f'{time.monotonic()-started:.1f}s: collecting ARCOS {year}', flush=True)
        body = download(address)
        timestamp = datetime.now(timezone.utc).isoformat()
        profile = profile_pdf(body, year)
        filename = address.rsplit('/', 1)[1]
        (destination/filename).write_bytes(body)
        sidecar = destination/(filename+'.sidecar.json')
        save_json(sidecar, dict(source_row=22, source_name=NAME, source_address=address, request='GET; no query or form',
            retrieved_utc=timestamp, sha256=digest(body), file_name=filename, file_bytes=len(body), release=f'{year} retail drug summary reports',
            status_in_source='subject to updates and corrections', terms_file=dict(path=str(policy_path.relative_to(ROOT)), sha256=policy['sha256'], accepted=False),
            native_geography='registrant ZIP prefix, state or territory, and national', native_time_step='quarter and cumulative report period',
            coverage_start=profile['first'], coverage_end=profile['last'], collector=dict(path=PROGRAM, commit=commit), snapshot=label,
            manual_steps='none', notes=dict(citation=NOTE, profile=profile)))
        manifest['files'][filename] = digest(body)
        manifest['files'][sidecar.name] = digest(sidecar.read_bytes())
        save_json(destination/'manifest.json', manifest)
        time.sleep(1)
    collect_predecessor(label, end_month)
    profile_predecessor(label)
    derive_predecessor_prefixes(label)
    derive_predecessor_quarters(label)
    derive_predecessor_rankings(label)
    for report_number in PREDECESSOR_BUYER_REPORTS:
        derive_predecessor_buyers(label, report_number)
    profile_sections(label)
    derive_early_report_two(label)
    derive_later_report_two(label)
    derive_population_rates(label)
    derive_combined_rankings(label)
    derive_national_buyers(label)
    derive_state_buyers(label)
    derive_early_zip(label)
    derive_later_zip(label)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
