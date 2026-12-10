"""Stage and reconstruct missing iQIES quarters in a private production directory."""
import argparse
from datetime import UTC, datetime
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
from urllib.error import HTTPError
from email.utils import parsedate_to_datetime
from urllib.parse import unquote, urlsplit

from cms_provider_of_services import INVENTORY, RELEASE_ROOT, REPORTS, ROOT, SOURCE, STAGING, notices, profile
from cms_geographic_rates import CMSFiles, EVIDENCE, entry
from parse_row29 import build_family, digest, screen, verify_family

SNAPSHOT = 'first-2025-12'
END_MONTH = '2025-12'
FAMILY = 'iqies'
TITLE = 'Provider of Services File - Internet Quality Improvement and Evaluation System'
CATALOG = EVIDENCE / 'legacy-catalog.txt'
RESERVE = 5_000_000_000
COOLDOWN = STAGING / SNAPSHOT / 'provider-of-services/retry-after.txt'
FALLBACK_SECONDS = 300
TRANSFER_GLOB = '*/*/cms-iqies/*/transfer.json'


def write(path, record):
    """Publish a private checkpoint atomically after credential screening."""
    payload = (json.dumps(record, indent=2, sort_keys=True) + '\n').encode()
    screen(payload)
    temporary = path.with_suffix('.tmp')
    temporary.write_bytes(payload)
    temporary.replace(path)


def plan():
    """Join CMS catalog intervals to exact data-resource identities, not filenames."""
    terms = notices()
    catalog = entry(CATALOG.read_bytes(), TITLE)
    assert (catalog['accessLevel'], catalog['accessRights'], catalog['license']) == (
        'public', 'Open', 'https://www.usa.gov/government-works')
    candidates = []
    with INVENTORY.open(newline='') as stream:
        for row in csv.DictReader(stream):
            if row['family'] != FAMILY or row['scope'] != 'in-period observation':
                continue
            quarter = row['quarter_start']
            if (REPORTS / SNAPSHOT / f'{FAMILY}-{quarter}.json').exists():
                continue
            distribution, = [item for item in catalog['distribution'] if item.get('downloadURL') == row['csv_url']]
            assert distribution['format'] == 'CSV' and distribution['temporal'] == row['observation_interval']
            metadata = ROOT / row['receipt']
            receipt = json.loads(metadata.read_bytes())
            body = metadata.with_suffix('.body')
            assert receipt['url'] == distribution['resourcesAPI'] == row['resources_url'] and receipt['status'] == 200
            assert digest(body) == receipt['sha256'] and body.stat().st_size == receipt['bytes']
            resource, = [item for item in json.loads(body.read_bytes())['data'] if item['downloadURL'] == row['csv_url']]
            assert resource['fileSize'] == int(row['advertised_bytes']) and resource['name'] == row['resource_label']
            address = urlsplit(row['csv_url'])
            assert (address.scheme, address.netloc, address.query, address.fragment) == ('https', 'data.cms.gov', '', '')
            name = unquote(Path(address.path).name)
            assert Path(name).name == name and name.lower().endswith('.csv')
            candidates.append((quarter, name, row))
    assert len({record[0] for record in candidates}) == len(candidates)
    return terms, sorted(candidates, reverse=True)


def process(directory, terms, candidate, client, revision):
    """Keep each complete original before parsing; stop rather than skipping a failure."""
    quarter, name, row = candidate
    destination = directory / quarter
    destination.mkdir(exist_ok=True)
    original = destination / name
    attempt = destination / 'transfer.json'
    sidecar = destination / (name + '.sidecar.json')
    if not original.exists():
        assert not attempt.exists(), 'Previous request was not completed. Review before retry.'
        assert not COOLDOWN.exists() or float(COOLDOWN.read_text()) <= time.time(), 'CMS cooldown active'
        size = int(row['advertised_bytes'])
        assert shutil.disk_usage(directory).free > RESERVE + size * 3
        request = dict(source_address=row['csv_url'], started_utc=datetime.now(UTC).isoformat())
        write(attempt, request)
        try:
            payload = client.get(row['csv_url'])
        except HTTPError as error:
            request['http_status'] = error.code
            if error.code == 429:
                header = error.headers.get('Retry-After')
                deadline = time.time() + FALLBACK_SECONDS
                if header:
                    specified = time.time() + int(header) if header.isdigit() else parsedate_to_datetime(header).timestamp()
                    deadline = max(deadline, specified)
                request['cooldown_until_epoch'] = deadline
            write(attempt, request)
            raise
        timestamp = datetime.now(UTC).isoformat()
        assert len(payload) == size and not payload.lstrip().startswith(b'<')
        screen(payload)
        with original.open('xb') as stream:
            stream.write(payload)
        del payload
        first, last = row['observation_interval'].split('/')
        record = dict(source_row=29, source_name=SOURCE, source_address=row['csv_url'], request='GET; no query',
                      retrieved_utc=timestamp, sha256=digest(original), file_name=name, file_bytes=size,
                      release=f'{FAMILY} {quarter}', status_in_source='not stated', terms_file=terms,
                      native_geography='provider address', native_time_step='quarterly extract', coverage_start=first,
                      coverage_end=last, collector=dict(path='collectors/cms_iqies_batch.py', commit=revision),
                      snapshot=SNAPSHOT, manual_steps='none', publication_status='staged only',
                      planned_asset_url=f'{RELEASE_ROOT}{SNAPSHOT}-pos-{FAMILY}-{quarter}/{name}',
                      cms_resource_title=row['resource_label'], catalog_evidence=row['receipt'],
                      notes='Source: Centers for Medicare & Medicaid Services. No endorsement implied. Catalog intervals label extracts.')
        write(sidecar, record)
        write(attempt, dict(request, http_status=200, retrieved_utc=timestamp, sha256=record['sha256'], file_bytes=size))
    record = json.loads(sidecar.read_bytes())
    assert record['source_address'] == row['csv_url'] and original.stat().st_size == record['file_bytes']
    assert digest(original) == record['sha256']
    checked = destination / 'checked.json'
    if checked.exists():
        assert json.loads(checked.read_bytes())['sha256'] == record['sha256']
        return
    parsed = profile(original)
    provenance = {field: record[field] for field in ('file_name','file_bytes','sha256','source_address','release','coverage_start','coverage_end','cms_resource_title')}
    derived = destination / 'derived'
    if not derived.exists():
        build_family(original, parsed, provenance, derived, FAMILY)
    result = verify_family(original, parsed, provenance, derived)
    write(destination / f'{FAMILY}-{quarter}.json', dict(record, csv_profile=parsed))
    write(checked, dict(result, sha256=record['sha256']))
    print(quarter, parsed['records'], 'records reconstructed', flush=True)


def main():
    """Report the immutable plan offline or execute it in a row- and host-reserved job."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', choices=[SNAPSHOT])
    parser.add_argument('end_month', choices=[END_MONTH])
    parser.add_argument('--plan', action='store_true')
    options = parser.parse_args()
    assert __debug__
    terms, candidates = plan()
    for quarter, name, row in candidates:
        print(quarter, row['advertised_bytes'], name, flush=True)
    if options.plan:
        return
    directory = Path(os.environ['SUBSTANCENET_JOB_DIR']).resolve()
    assert directory == Path.cwd().resolve() and not directory.is_relative_to(ROOT)
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    # Earlier private receipts survive interruption. Do not start another request for
    # those quarters; the coordinator must review or import them before relaunch.
    production_scope = directory.parent.parent
    prior_quarters = set()
    for receipt_path in production_scope.glob(TRANSFER_GLOB):
        receipt = json.loads(receipt_path.read_bytes())
        assert receipt.get('cooldown_until_epoch', 0) <= time.time(), 'CMS private cooldown active'
        if not receipt_path.is_relative_to(directory):
            prior_quarters.add(receipt_path.parent.name)
    directory = directory / 'cms-iqies'
    directory.mkdir(exist_ok=True)
    client = CMSFiles()
    for candidate in candidates:
        assert candidate[0] not in prior_quarters, 'Review older private receipt for this quarter first'
        process(directory, terms, candidate, client, revision)


if __name__ == '__main__':
    main()
