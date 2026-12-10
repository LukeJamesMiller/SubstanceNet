#!/usr/bin/env python3
"""Audit row 47 storage and emit an exact allowlist for review. Never unlink files."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
from urllib.request import Request, urlopen

ROW = 'snapshots/first-2025-12/row_47'
EDITION = '2020-2024'
REFERENCE = 'refs/remotes/origin/main'
BRANCH = 'refs/heads/main'
VOLUME = Path('/mnt/substancenet_data')
STAGE = VOLUME / 'substancenet-release-staging/first-2025-12/acs-summary-file/2024'
RUN = VOLUME / 'production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5'
BATCH_ID = re.compile(r'20261210T035626Z-e35f6cf5-[0-9a-f]{12}')
TABLE_ID = re.compile(r'[BC][0-9]{5,6}[A-Z]?(?:PR)?')
ARCHIVE = '5YRData.zip'
TEXT_FILES = ('ACS20245YR_Table_Shells.txt', 'Geos20245YR.txt')
PARTS = tuple(f'{ARCHIVE}.part{ordinal:03}' for ordinal in range(1, 8))
PUBLIC = 'public-release-verification-2024.json'
TAG = 'first-2025-12-acs-summary-2024'
API = f'https://api.github.com/repos/LukeJamesMiller/SubstanceNet/releases/tags/{TAG}'
DOWNLOAD = f'https://github.com/LukeJamesMiller/SubstanceNet/releases/download/{TAG}/'
SHARED = ('county-geography.parquet', 'table-shells.parquet', 'table-catalog.json')
TOTAL = 1199
CHUNK = 4 * 1024 * 1024


def require(condition, message):
    """Fail even when Python optimization is enabled."""
    if not condition:
        raise RuntimeError(message)


def git(repository, *args):
    """Read Git state without fetching, checking out, or modifying any ref."""
    return subprocess.check_output(['git', '-C', str(repository), *args])


def published_head(repository):
    """Reject stale refs and bind Git object checks to an exact advertised revision."""
    fetched = git(repository, 'rev-parse', REFERENCE).decode().strip()
    live = git(repository, 'ls-remote', '--exit-code', 'origin', BRANCH).decode().split()
    require(live == [fetched, BRANCH], 'Fetched origin/main and live main differ; fetch at a safe checkpoint')
    return fetched


class Published:
    """Verify one manifest and stream the named Git blobs from its pinned tree."""

    def __init__(self, repository, revision):
        """Index the pinned row tree; do not consult working copies."""
        self.repository = repository
        self.tree = {}
        tree_lines = git(repository, 'ls-tree', '-r', revision, '--', ROW).decode().splitlines()
        for line in tree_lines:
            header, path = line.split('\t')
            mode, kind, oid = header.split()
            if kind == 'blob' and mode in ('100644', '100755'):
                self.tree[path.removeprefix(ROW + '/')] = oid
        self.manifest = json.loads(git(repository, 'show', f'{revision}:{ROW}/manifest.json'))

    def __enter__(self):
        """Use one foreground Git object reader rather than one process per table."""
        self.reader = subprocess.Popen(['git', '-C', str(self.repository), 'cat-file', '--batch'],
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        return self

    def __exit__(self, error_type, error, traceback):
        """Close and wait for the reader; never leave a child running."""
        if error_type:
            self.reader.terminate()
        self.reader.stdin.close()
        self.reader.stdout.close()
        result = self.reader.wait()
        if not error_type:
            require(result == 0, 'Git object reader failed')

    def checked(self, relative, keep=True, expected_size=None):
        """Hash actual committed bytes against the manifest, optionally retaining JSON bytes."""
        oid = self.tree[relative]
        self.reader.stdin.write(oid.encode() + b'\n')
        self.reader.stdin.flush()
        header = self.reader.stdout.readline().decode().split()
        require(len(header) == 3 and header[:2] == [oid, 'blob'], f'Invalid object: {relative}')
        remaining = int(header[2])
        require(expected_size is None or remaining == expected_size, f'Git size mismatch: {relative}')
        digest = hashlib.sha256()
        body = bytearray()
        while remaining:
            block = self.reader.stdout.read(min(CHUNK, remaining))
            require(bool(block), f'Truncated Git object: {relative}')
            digest.update(block)
            if keep:
                body.extend(block)
            remaining -= len(block)
        require(self.reader.stdout.read(1) == b'\n', 'Malformed Git object framing')
        require(digest.hexdigest() == self.manifest['files'][relative], f'Git SHA-256 mismatch: {relative}')
        return bytes(body)


def original_records(publication):
    """Reconcile saved anonymous checks, external records, all sidecars and ordered reassembly."""
    saved = json.loads(publication.checked(PUBLIC))
    require(saved['tag'] == TAG and saved['endpoint'] == API, 'Wrong release receipt')
    external = publication.manifest['external_originals']
    all_assets = PARTS + TEXT_FILES
    require(set(saved['assets']) == set(saved['download_range_checks']) == set(all_assets), 'Wrong asset roster')
    for name in all_assets:
        asset = saved['assets'][name]
        entry = external[name]
        sidecar = json.loads(publication.checked(name + '.sidecar.json'))
        require(all(sidecar[key] == entry[key] for key in ('sha256', 'file_bytes', 'asset_url', 'release_asset_id')),
                f'Sidecar differs: {name}')
        require(asset_identity(asset) == (entry['release_asset_id'], name, entry['file_bytes'],
                                          'sha256:' + entry['sha256'], DOWNLOAD + name, 'uploaded')
                and entry['asset_url'] == DOWNLOAD + name, f'Saved asset record differs: {name}')
        expected_range = f"bytes 0-0/{asset['size']}"
        require(saved['download_range_checks'][name] == {'status': 206, 'bytes_read': 1, 'content_range': expected_range},
                f'Saved range check differs: {name}')
    split = publication.manifest['split_release_originals'][ARCHIVE]
    require(split['reassembly_record'] == ARCHIVE + '.reassembly.json', 'Wrong reassembly path')
    reassembly = json.loads(publication.checked(split['reassembly_record']))
    require(reassembly['file_name'] == ARCHIVE and tuple(split['ordered_assets']) == PARTS and
            tuple(part['file_name'] for part in reassembly['ordered_parts']) == PARTS, 'Wrong reassembly order')
    for part in reassembly['ordered_parts']:
        entry = external[part['file_name']]
        require(all(part[key] == entry[key] for key in ('sha256', 'file_bytes', 'asset_url', 'release_asset_id')),
                'Reassembly part mismatch')
    require(reassembly['sha256'] == split['sha256'] and reassembly['file_bytes'] == split['file_bytes'] ==
            sum(external[name]['file_bytes'] for name in PARTS), 'Whole archive reassembly identity differs')
    records = {name: external[name] for name in all_assets}
    records[ARCHIVE] = split
    return saved, records


def asset_identity(asset):
    """Compare only stable asset identity fields; never include redirect URLs."""
    return tuple(asset[key] for key in ('id', 'name', 'size', 'digest', 'browser_download_url', 'state'))


def check_live_release(saved, ranges):
    """Check current anonymous release metadata, optionally opening a one-byte range per asset."""
    headers = {'User-Agent': 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)', 'Accept-Encoding': 'identity'}
    with urlopen(Request(API, headers=headers), timeout=20) as response:
        require(response.status == 200, 'Release metadata request failed')
        live = json.load(response)
    require(not live['draft'] and live['id'] == saved['release_id'] and live['tag_name'] == TAG and
            live['published_at'] == saved['release_published_utc'], 'Current release differs from saved receipt')
    require(len(live['assets']) == len(saved['assets']) and
            {asset_identity(asset) for asset in live['assets']} ==
            {asset_identity(asset) for asset in saved['assets'].values()}, 'Current Release assets differ')
    checked = []
    if ranges:
        for name, asset in sorted(saved['assets'].items()):
            expected = f"bytes 0-0/{asset['size']}"
            request = Request(DOWNLOAD + name, headers={**headers, 'Range': 'bytes=0-0'})
            with urlopen(request, timeout=20) as response:
                require(response.status == 206 and response.headers.get('Content-Range') == expected,
                        f'Unexpected range response: {name}: HTTP {response.status}')
                require(len(response.read(2)) == 1, f'Unexpected range body length: {name}')
            checked.append(name)
    return {'metadata_assets_matched': len(live['assets']), 'one_byte_ranges_matched': checked}


def edition_records(publication, originals):
    """Check the 1,199-member roster and every registered receipt/output without parsing Parquet."""
    catalog_path = f'{EDITION}/shared/table-catalog.json'
    catalog = json.loads(publication.checked(catalog_path))
    require(len(catalog) == TOTAL and all(TABLE_ID.fullmatch(name) for name in catalog), 'Unexpected catalog roster')
    groups = set(catalog) | {'shared'}
    expected = {f'{EDITION}/{name}/receipt.json' for name in groups}
    expected.update(f'{EDITION}/{name}/county.parquet' for name in catalog)
    expected.update(f'{EDITION}/shared/{name}' for name in SHARED)
    registered = {name for name in publication.manifest['files'] if name.startswith(EDITION + '/')}
    committed = {name for name in publication.tree if name.startswith(EDITION + '/')}
    require(registered == committed and registered <= expected, 'Edition Git tree and manifest disagree with catalog')
    for group in groups:
        names = SHARED if group == 'shared' else ('county.parquet',)
        group_paths = {f'{EDITION}/{group}/{name}' for name in ('receipt.json', *names)}
        require(group_paths <= registered or not group_paths & registered, f'Partial registration: {group}')
    missing = sorted(name for name in catalog if f'{EDITION}/{name}/receipt.json' not in registered)
    outputs = {}
    for group in sorted(groups - set(missing)):
        receipt = f'{EDITION}/{group}/receipt.json'
        metadata = json.loads(publication.checked(receipt))
        provenance = metadata['provenance']
        require(provenance['publication_receipt_path'] == f'{ROW}/{PUBLIC}' and
                provenance['publication_receipt_sha256'] == publication.manifest['files'][PUBLIC] and
                (provenance['period_start'], provenance['period_end'], provenance['geo_vintage']) ==
                ('2020-01-01', '2024-12-31', '2024'), f'Unexpected provenance: {group}')
        entries = provenance['originals']
        require(set(entries) == {ARCHIVE, *TEXT_FILES}, f'Wrong original roster: {group}')
        for name, entry in entries.items():
            receipt_name = originals[name].get('reassembly_record', name + '.sidecar.json')
            require((entry['bytes'], entry['sha256']) == (originals[name]['file_bytes'], originals[name]['sha256']) and
                    entry['receipt_path'] == f'{ROW}/{receipt_name}' and
                    entry['receipt_sha256'] == publication.manifest['files'][receipt_name], f'Input mismatch: {group}/{name}')
        if group != 'shared':
            require(metadata['table_id'] == group and metadata['member'] == catalog[group]['member'], f'Wrong source member: {group}')
        names = SHARED if group == 'shared' else ('county.parquet',)
        require(set(metadata['outputs']) == set(names), f'Unexpected outputs: {group}')
        for name in names:
            path = f'{EDITION}/{group}/{name}'
            record = metadata['outputs'][name]
            require(record['sha256'] == publication.manifest['files'][path], f'Output hash differs: {path}')
            publication.checked(path, keep=False, expected_size=record['bytes'])
            outputs[path] = record
    return missing, outputs


def identity(info):
    """Capture identity and allocation for unchanged-file and last-link checks."""
    return dict(device=info.st_dev, inode=info.st_ino, links=info.st_nlink, bytes=info.st_size,
                allocated_bytes=info.st_blocks * 512, ctime_ns=info.st_ctime_ns, mtime_ns=info.st_mtime_ns)


def safe_stat(path, device):
    """Exclude symlinks, mount crossings, directories and hard links."""
    require(path.resolve(strict=True) == path and path.is_relative_to(VOLUME), f'Unsafe path: {path}')
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_dev == device and info.st_nlink == 1, f'Unsafe inode: {path}')
    return identity(info)


def check_local(path, expected_size, expected_hash, device, hash_file):
    """Check an exact local copy without parsing or modifying it."""
    before = safe_stat(path, device)
    require(before['bytes'] == expected_size, f'Wrong local file size: {path}')
    if hash_file:
        digest = hashlib.sha256()
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), 'rb') as stream:
            require(identity(os.fstat(stream.fileno())) == before, f'File changed on open: {path}')
            while block := stream.read(CHUNK):
                digest.update(block)
        require(digest.hexdigest() == expected_hash, f'Wrong local SHA-256: {path}')
    require(safe_stat(path, device) == before, f'File changed during check: {path}')
    return {**before, 'path': str(path), 'sha256': expected_hash, 'sha256_verified': hash_file}


def local_inventory(publication, originals, outputs, hash_originals):
    """Select only known staged files and exact published payload copies in the assigned run."""
    device = VOLUME.stat().st_dev
    staged = []
    duplicate = []
    retained = []
    for name, record in sorted(originals.items()):
        path = STAGE / name
        if os.path.lexists(path):
            staged.append(check_local(path, record['file_bytes'], record['sha256'], device, hash_originals))
    for workspace in sorted(RUN.iterdir()):
        batch = workspace / 'batch'
        if not BATCH_ID.fullmatch(workspace.name) or not batch.is_dir():
            continue
        require(batch.resolve(strict=True) == batch, f'Noncanonical batch: {batch}')
        for group in sorted(batch.iterdir()):
            if group.name != 'shared' and not TABLE_ID.fullmatch(group.name):
                continue
            receipt = group / 'receipt.json'
            relative = f'{EDITION}/{group.name}/{receipt.name}'
            if relative not in publication.manifest['files'] or not receipt.is_file():
                retained.append({'path': str(group), 'reason': 'No matched published receipt'})
                continue
            raw = publication.checked(relative)
            require(group.resolve(strict=True) == group and receipt.resolve(strict=True) == receipt and
                    stat.S_ISREG(receipt.lstat().st_mode), f'Noncanonical receipt: {receipt}')
            if receipt.read_bytes() != raw:
                retained.append({'path': str(group), 'reason': 'Local receipt bytes differ from published receipt'})
                continue
            names = SHARED if group.name == 'shared' else ('county.parquet',)
            for name in names:
                path = group / name
                if os.path.lexists(path):
                    relative_payload = f'{EDITION}/{group.name}/{name}'
                    record = outputs[relative_payload]
                    copy = check_local(path, record['bytes'], record['sha256'], device, True)
                    copy.update(registered_output=f'{ROW}/{relative_payload}', retained_receipt=str(receipt))
                    duplicate.append(copy)
    return staged, duplicate, retained


def main():
    """Generate the report; nonempty allowlists still require coordinator review and quiescence."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, required=True)
    parser.add_argument('--remote-only', action='store_true')
    parser.add_argument('--live-ranges', action='store_true')
    parser.add_argument('--hash-originals', action='store_true')
    args = parser.parse_args()
    require(not (args.remote_only and args.hash_originals), 'Cannot hash local staged files in remote-only mode')
    revision = published_head(args.repository)
    report = {'checked_at_utc': datetime.now(timezone.utc).isoformat(), 'published_revision': revision,
              'local_inventory_run': not args.remote_only, 'files_removed': 0}
    with Published(args.repository, revision) as publication:
        saved, originals = original_records(publication)
        report['saved_range_receipt_time'] = saved['checked_utc']
        missing, outputs = edition_records(publication, originals)
        report.update(expected_tables=TOTAL, published_tables=TOTAL - len(missing), missing_tables=missing,
                      committed_derived_payloads_verified=len(outputs), originals=originals)
        report['live_release'] = check_live_release(saved, args.live_ranges)
        if not args.remote_only:
            staged, duplicates, retained = local_inventory(publication, originals, outputs, args.hash_originals)
            report.update(staged=staged, duplicates=duplicates, retained_unmatched_groups=retained)
            report['local_totals'] = {}
            for label, records in [('staged', staged), ('duplicates', duplicates)]:
                report['local_totals'][label] = {field: sum(entry[field] for entry in records)
                                                for field in ('bytes', 'allocated_bytes')}
                report['local_totals'][label]['files'] = len(records)
            capacity = os.statvfs(VOLUME)
            report['volume_available_bytes'] = capacity.f_bavail * capacity.f_frsize
            report['volume_used_bytes'] = (capacity.f_blocks - capacity.f_bfree) * capacity.f_frsize
    end_revision = published_head(args.repository)
    if end_revision != revision:
        git(args.repository, 'merge-base', '--is-ancestor', revision, end_revision)
        starting_tree = git(args.repository, 'rev-parse', f'{revision}:{ROW}')
        ending_tree = git(args.repository, 'rev-parse', f'{end_revision}:{ROW}')
        require(starting_tree == ending_tree, 'Published row 47 changed during audit; refresh before relying on this plan')
    report['published_revision_at_end'] = end_revision
    report['allowlist_for_coordinator_review'] = []
    if not (missing or args.remote_only or not args.live_ranges or not args.hash_originals):
        files = staged + duplicates
        require(len({(entry['device'], entry['inode']) for entry in files}) == len(files), 'Duplicate inode in plan')
        report['allowlist_for_coordinator_review'] = [entry['path'] for entry in files]
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
