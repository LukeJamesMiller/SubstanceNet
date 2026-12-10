"""Stage one complete workplace/year per invocation for subsequent Release upload."""
import argparse
import gzip
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path
from urllib.request import build_opener

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'access_test/row_56'
TRANSFER = next(EVIDENCE.glob('research_*/transfer_draft.py')).parent
SOURCE_DOC = next(EVIDENCE.glob('research_*/evidence/lehd-data.response'))
OPEN_DOC = ROOT / 'access_test/row_04/evidence/open-gov.html'
STAGING = Path.home() / 'substancenet-release-staging'
REPORT = ROOT / 'collection_records/lehd'
# Leave working space for Git, manifests and other collectors on the shared disk.
RESERVED_FREE_BYTES = 5_000_000_000
sys.path.insert(0, str(TRANSFER))
import transfer_draft as transfer

# Validate native block identifiers and integer counts without coercing identifiers.
OD_RECORD = re.compile(rb'[0-9]{15},[0-9]{15},(?:[0-9]+,){10}[0-9]{8}\r?\n?')


def initial_source():
    """Reuse approved terms for the first collection. Check current host rules."""
    source = transfer.CensusSource.__new__(transfer.CensusSource)
    source.opener = build_opener(transfer.NoRedirect())
    source.last_request = 0.0
    source.interval = transfer.INTERVAL
    source.robot_policy = source.read_rules(transfer.ROBOTS)
    source.interval = max(source.interval, source.robot_policy.crawl_delay('SubstanceNet-collector') or 0)
    rate = source.robot_policy.request_rate('SubstanceNet-collector')
    if rate:
        source.interval = max(source.interval, rate.seconds / rate.requests)
    return source


def check_capacity(group, data_root):
    """Check the next workplace against free space on the staging filesystem."""
    pending_bytes = sum(asset['bytes'] for asset in group if not (data_root / asset['filename']).exists())
    available_bytes = shutil.disk_usage(data_root).free
    if available_bytes < pending_bytes + RESERVED_FREE_BYTES:
        raise RuntimeError(f'Insufficient staging space: {pending_bytes} inventoried bytes pending; '
                           f'{available_bytes} bytes available; {RESERVED_FREE_BYTES} bytes reserved')
    return pending_bytes, available_bytes


def run(snapshot, end_month):
    """Stage the next group; never count unpublished files as snapshot assets."""
    assert snapshot == 'first-2025-12' and end_month == '2025-12', 'Refresh the inventory and terms for later snapshots'
    terms = {}
    for address, path in [(transfer.LEHD_TERMS, SOURCE_DOC), (transfer.CENSUS_TERMS, OPEN_DOC)]:
        terms[address] = {'path': str(path.relative_to(ROOT)), 'sha256': transfer.file_digest(path), 'accepted': False}
    approved = {'snapshot': snapshot, 'terms': terms, 'collector_commit': transfer.read_git(['rev-parse', 'HEAD']).decode().strip()}
    private_root = os.environ.get('SUBSTANCENET_JOB_DIR')
    staging_root = STAGING
    report_root = REPORT
    if private_root:
        workspace = Path(private_root).resolve(strict=True)
        assert not workspace.is_relative_to(ROOT) and not workspace.is_relative_to(STAGING.resolve())
        staging_root = workspace / 'staging'
        report_root = workspace / 'reports'
    groups = transfer.release_groups(transfer.source_assets(), snapshot)
    for year, assets in groups.items():
        for workplace in sorted({asset['workplace'] for asset in assets}):
            report = report_root / snapshot / f'{workplace}-{year}.json'
            if report.exists() or (REPORT / snapshot / report.name).exists():
                continue
            group = [asset for asset in assets if asset['workplace'] == workplace]
            assert len(group) == 12
            data_root, control_root = transfer.paths_for(staging_root / snapshot, year)
            for directory in (data_root, control_root, report.parent):
                directory.mkdir(parents=True, exist_ok=True)
            check_capacity(group, data_root)
            source = initial_source()
            version_url = f'{transfer.CURRENT}{workplace}/version.txt'
            version_path = control_root / f'{workplace}-version.txt'
            if not version_path.exists():
                retrieved = transfer.now().isoformat()
                version_body = source.metadata(version_url)
                transfer.safe_write(version_path, version_body)
                receipt = {'url': version_url, 'utc': retrieved, 'sha256': transfer.digest(version_body), 'bytes': len(version_body)}
                transfer.safe_write(version_path.with_suffix('.receipt.json'), (json.dumps(receipt, indent=2)+'\n').encode())
            notices = report.parent / 'source-notices' / year
            notices.mkdir(parents=True, exist_ok=True)
            version_receipt = version_path.with_suffix('.receipt.json')
            assert json.loads(version_receipt.read_text())['sha256'] == transfer.file_digest(version_path)
            for document in (version_path, version_receipt):
                transfer.safe_write(notices / document.name, document.read_bytes())
            version = version_path.read_text().strip()
            assert re.search(r'(?m)^Release Format Version 8\.\d+$', version) and f'{workplace.upper()} (' in version
            records = []
            started = time.monotonic()
            for asset in group:
                local = transfer.collect(source, asset, data_root, control_root, approved, version)
                with gzip.open(data_root / asset['filename'], 'rb') as stream:
                    next(stream)
                    count = 0
                    for line in stream:
                        assert OD_RECORD.fullmatch(line), f'Unexpected block-pair record in {asset["filename"]}'
                        count += 1
                checksum = control_root / (asset['filename'][:-3] + '.sha256sum')
                assert transfer.file_digest(checksum) == local['publisher_checksum_file_sha256']
                transfer.safe_write(notices / checksum.name, checksum.read_bytes())
                records.append({**local, 'block_pair_records': count, 'publication_status': 'staged only', 'planned_asset_url': asset['asset_url']})
                print(asset['filename'], count, 'records;', round(time.monotonic()-started), 'seconds', flush=True)
            report.write_text(json.dumps(records, indent=2)+'\n')
            return
    print('All inventoried workplace-years staged.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    run(arguments.snapshot, arguments.end_month)
