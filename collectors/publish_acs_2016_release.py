"""Check, publish, or verify the pinned Q-031 draft and package row 47 metadata privately."""
import argparse
from datetime import UTC, datetime
import hashlib
import http.client
import json
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
from urllib.parse import urljoin, urlsplit

SNAPSHOT = 'first-2025-12'
ROW = 'row_47'
TAG = SNAPSHOT + '-acs-summary-2016'
TARGET = '4ceb59715d715077685fdbfa62c1860447c15f62'
BASE = '37a933213a5be91719328086dd4df0d039c1dff0'
RELEASE_ID = 476062004
REPO_SLUG = 'LukeJamesMiller/SubstanceNet'
PUBLIC_ROOT = f'https://github.com/{REPO_SLUG}/releases/download/{TAG}/'
CENSUS_ROOT = 'https://www2.census.gov/programs-surveys/acs/summary_file/2016/data/'
RECORDS = Path(f'collection_records/acs-summary-file/{SNAPSHOT}/2016')
STAGING_PATH = Path(f'{SNAPSHOT}/acs-summary-file/2016')
MANIFEST = 'manifest.json'
REMOTE_CHECK = 'public-release-verification.json'
ARCHIVE = 'All_Geographies_Not_Tracts_Block_Groups.tar.gz'
GEOGRAPHY = '2016_ACS_Geography_Files.zip'
TEMPLATES = '2016_5yr_Summary_FileTemplates.zip'
WHOLE_BYTES = 6_769_619_378
WHOLE_SHA256 = 'd2eb4f8c453823952ff52f8fc9a4fa8c11531ae7ce7684d71d4cc7bad30aec03'
REASSEMBLY = ARCHIVE + '.reassembly.json'
PRIOR = '20261209T232920Z-5be5a609'
TRANSFER_JOBS = {GEOGRAPHY: '1ed90ca52cb9', TEMPLATES: '595443455f13', ARCHIVE: '73414120930f'}
SPLIT_RUN = '20261210T013227Z-766e1203'
SPLIT_JOB = SPLIT_RUN + '-423a03beb2ac'
PARTS_JOB = PRIOR + '-04a30efd582f'
DRAFT_JOB = SPLIT_RUN + '-5b242c174860'
DRAFT_NAME = 'acs-summary-2016-draft.json'
DRAFT_HASH = '8a5d9e08846223f5d047342bcb43dd5d5b1904147db53ce85898553c8f38a6b3'
INPUT_HASHES = {
    GEOGRAPHY: ('0ba1d161e443f7e68f89ba0744c8bf38c3cb6af1b4538efb25fa7c32bae13221',
                '3ae8a7ea78fd4cc4968b73cfa5f6d58fe947905d2bc8ffef2d3f73457005c110'),
    TEMPLATES: ('11a19af52eaa2803f2769522412af98963560d37ae4e3a5ba8e02f30b022ddba',
                'daa9b25ba6b019865b5b78430248950ce5fa2403ac2425df4b939f6f7b68b1e8'),
    ARCHIVE: ('7be7591d6d9d31b35b82256049688699d83438c6fc8b8772c8c9251e742af470',
              '7a08cf27eade2ebc806b278c4c0a27cffd8260941bfa078211f6e555bcc53148'),
}
ASSET_FIELDS = ('name', 'size', 'digest', 'id', 'browser_download_url', 'state')
EXTERNAL_KEYS = ('release_asset_id', 'asset_url', 'file_bytes', 'sha256', 'source_address')
DOWNLOAD_HOSTS = {'github.com', 'objects.githubusercontent.com', 'release-assets.githubusercontent.com'}
REDIRECT_CODES = {301, 302, 303, 307, 308}
MAX_RANGE_REQUESTS = 5


def require(condition, message):
    """Keep all safety checks active even with Python optimization enabled."""
    if not condition:
        raise RuntimeError(message)


def digest(body):
    """Hash metadata bytes only; never open payloads for hashing."""
    return hashlib.sha256(body).hexdigest()


def read_pinned(path, expected_hash):
    """Require the exact known receipt, not an edited lookalike."""
    body = path.read_bytes()
    require(digest(body) == expected_hash, f'Receipt hash mismatch: {path.name}')
    return json.loads(body)


def load_plan(repository, production_root, check_stage):
    """Bind the six draft assets to independent native and reassembly receipts."""
    job = production_root / SPLIT_RUN / DRAFT_JOB
    draft = read_pinned(job / DRAFT_NAME, DRAFT_HASH)
    require((draft['tag'], draft['target_commit'], draft['draft_id'], draft['status']) ==
            (TAG, TARGET, RELEASE_ID, 'draft; not published'), 'Unexpected draft identity')
    subprocess.run(['git', '-C', str(repository), 'merge-base', '--is-ancestor', TARGET, BASE], check=True)
    originals = {}
    for name, (saved_hash, native_hash) in INPUT_HASHES.items():
        filename = name + '.json'
        native_job = production_root / PRIOR / (PRIOR + '-' + TRANSFER_JOBS[name])
        native_path = native_job / 'staging' / STAGING_PATH / (name + '.sidecar.json')
        native = read_pinned(native_path, native_hash)
        saved = read_pinned(repository / RECORDS / filename, saved_hash)
        require(all(saved.get(key) == value for key, value in native.items()), f'Transfer provenance mismatch: {name}')
        suffix = name if name == TEMPLATES else '5_year_entire_sf/' + name
        require((saved['file_name'], saved['source_row'], saved['snapshot'], saved['source_address'],
                 saved['coverage_start'], saved['coverage_end']) ==
                (name, 47, SNAPSHOT, CENSUS_ROOT + suffix, '2012-01-01', '2016-12-31'),
                f'Unexpected source or edition: {name}')
        originals[name] = saved
    archive = originals[ARCHIVE]
    reassembly_path = production_root / SPLIT_RUN / SPLIT_JOB / RECORDS / (ARCHIVE + '.json')
    require(read_pinned(reassembly_path, INPUT_HASHES[ARCHIVE][0]) == archive, 'Split job record mismatch')
    require((archive['file_bytes'], archive['sha256']) == (WHOLE_BYTES, WHOLE_SHA256)
            and archive['profile']['whole_gzip_footer_checked'] is True
            and archive['split_verification']['verification'] ==
            'Byte-for-byte comparison against the staged original; verified per-part and concatenated SHA-256',
            'Missing prior archive verification')
    ordered = archive['ordered_parts']
    layout = [(f'{ARCHIVE}.part{number:03}', size) for number, size in
              enumerate((1_900_000_000, 1_900_000_000, 1_900_000_000, 1_069_619_378), 1)]
    require([(part['file_name'], part['file_bytes']) for part in ordered] == layout
            and sum(size for _, size in layout) == WHOLE_BYTES, 'Unexpected part order or size')
    entries = [originals[GEOGRAPHY], originals[TEMPLATES], *ordered]
    expected = {entry['file_name']: entry for entry in entries}
    require(expected.keys() == draft['assets'].keys() and len(expected) == 6, 'Unexpected draft asset roster')
    identities = set()
    for name, entry in expected.items():
        asset = draft['assets'][name]
        require(type(asset['id']) is int and asset['id'] > 0 and asset['id'] not in identities,
                f'Invalid or duplicate draft asset ID: {name}')
        require(type(asset['size']) is int and asset['size'] == entry['file_bytes']
                and re.fullmatch('[a-f0-9]{64}', entry['sha256'])
                and asset['digest'] == 'sha256:' + entry['sha256']
                and entry['planned_asset_url'] == PUBLIC_ROOT + name, f'Draft asset mismatch: {name}')
        identities.add(asset['id'])
    if check_stage:
        check_staged_inputs(job / 'upload-inputs', production_root, expected, layout)
    return draft, originals, expected


def check_staged_inputs(directory, production_root, expected, layout):
    """Stat the upload inputs and identify the previously verified part inodes."""
    require({path.name for path in directory.iterdir()} == expected.keys(), 'Unexpected local upload roster')
    parts_directory = production_root / PRIOR / PARTS_JOB / 'staging' / STAGING_PATH
    parts = dict(layout)
    for name, entry in expected.items():
        details = (directory / name).lstat()
        require(stat.S_ISREG(details.st_mode) and details.st_size == entry['file_bytes'],
                f'Unexpected upload input type or size: {name}')
        if name in parts:
            part = (parts_directory / name).lstat()
            require((details.st_dev, details.st_ino) == (part.st_dev, part.st_ino),
                    f'Upload input is not the checked part inode: {name}')


def validate_release(release, draft, allow_draft):
    """Pin Release identity and prevent publishing a substitute or prerelease."""
    require((release['id'], release['tag_name'], release['target_commitish'], release['prerelease']) ==
            (draft['draft_id'], draft['tag'], draft['target_commit'], False) and type(release['draft']) is bool
            and (allow_draft or release['draft'] is False), 'GitHub Release identity or state mismatch')


def verify_assets(assets, draft, expected, transfer, public):
    """Compare complete inventories, server-reported digests, IDs and published URLs."""
    require(assets.keys() == expected.keys(), 'GitHub asset roster mismatch')
    for name, asset in assets.items():
        require(type(asset['id']) is int and asset['id'] == draft['assets'][name]['id'],
                f'GitHub asset ID mismatch: {name}')
        transfer.check_remote(asset, expected[name], expected[name]['planned_asset_url'] if public else None)


def publish_if_draft(service, draft, expected, transfer):
    """Reuse the existing publisher for at most one PATCH, never create or upload."""
    route = f"{transfer.API_PATH}/releases/{draft['draft_id']}"
    release = service.request('GET', route, {200})
    validate_release(release, draft, allow_draft=True)
    service.verify_tag(draft['tag'], draft['target_commit'], may_be_absent=release['draft'])
    verify_assets(service.list_assets(release), draft, expected, transfer, public=not release['draft'])
    if release['draft']:
        service.publish(release)
        print('Existing Q-031 draft published; checking signed-out access.', flush=True)
    else:
        print('Pinned Release already published; no PATCH sent.', flush=True)


def public_json(route, transfer):
    """Request GitHub metadata signed out, with bounded reads and no redirects."""
    connection = http.client.HTTPSConnection(transfer.API_HOST, timeout=transfer.TIMEOUT)
    headers = {'Accept': transfer.GITHUB_ACCEPT, 'User-Agent': transfer.AGENT,
               'X-GitHub-Api-Version': transfer.GITHUB_VERSION}
    try:
        connection.request('GET', route, headers=headers)
        response = connection.getresponse()
        require(response.status == 200, f'Signed-out GitHub API {route}: HTTP {response.status}')
        body = response.read(transfer.METADATA_LIMIT + 1)
        require(len(body) <= transfer.METADATA_LIMIT, 'Signed-out metadata exceeds limit')
        return json.loads(body)
    finally:
        connection.close()


def check_download(asset, transfer):
    """Verify anonymous GET of one byte; do not log signed CDN redirects or read full objects."""
    url = asset['browser_download_url']
    headers = {'User-Agent': transfer.AGENT, 'Range': 'bytes=0-0', 'Accept-Encoding': 'identity'}
    name = asset['name']
    for _ in range(MAX_RANGE_REQUESTS):
        parsed = urlsplit(url)
        require(parsed.scheme == 'https' and parsed.netloc in DOWNLOAD_HOSTS and not parsed.fragment,
                f'Unexpected asset redirect destination: {name}')
        target = parsed.path + ('?' + parsed.query if parsed.query else '')
        connection = http.client.HTTPSConnection(parsed.hostname, timeout=transfer.TIMEOUT)
        try:
            try:
                connection.request('GET', target, headers=headers)
                response = connection.getresponse()
            except (OSError, ValueError, http.client.HTTPException) as error:
                raise RuntimeError(f'Signed-out asset request failed ({type(error).__name__}): {name}') from None
            if response.status in REDIRECT_CODES:
                location = response.getheader('Location')
                require(location, f'Asset redirect missing destination: {name}')
                url = urljoin(url, location)
            else:
                require(response.status == 206, f'Signed-out asset range returned HTTP {response.status}: {name}')
                content_range = response.getheader('Content-Range')
                require(content_range == f'bytes 0-0/{asset["size"]}' and len(response.read(1)) == 1,
                        f'Signed-out asset range size mismatch: {name}')
                return dict(status=206, content_range=content_range, bytes_read=1)
        finally:
            connection.close()
    raise RuntimeError(f'Asset redirect cap reached: {name}')


def verify_public(draft, expected, transfer, draft_hash=DRAFT_HASH):
    """Require signed-out ref, Release metadata, and public download availability for all six assets."""
    ref_route = f"{transfer.API_PATH}/git/ref/tags/{draft['tag']}"
    release_route = f"{transfer.API_PATH}/releases/tags/{draft['tag']}"
    reference = public_json(ref_route, transfer)
    require(reference['ref'] == f"refs/tags/{draft['tag']}" and reference['object']['type'] == 'commit'
            and reference['object']['sha'] == draft['target_commit'], 'Signed-out tag target mismatch')
    public = public_json(release_route, transfer)
    validate_release(public, draft, allow_draft=False)
    published = public['published_at']
    require(isinstance(published, str) and published.endswith('Z'), 'Missing GitHub publication timestamp')
    datetime.fromisoformat(published)
    assets = {asset['name']: asset for asset in public['assets']}
    require(len(assets) == len(public['assets']), 'Duplicate signed-out asset name')
    verify_assets(assets, draft, expected, transfer, public=True)
    evidence = {}
    ranges = {}
    for name, asset in sorted(assets.items()):
        evidence[name] = {field: asset[field] for field in ASSET_FIELDS}
        ranges[name] = check_download(asset, transfer)
    api_root = 'https://' + transfer.API_HOST
    return dict(endpoint=api_root + release_route, tag_endpoint=api_root + ref_route,
                checked_utc=datetime.now(UTC).isoformat(), tag=draft['tag'], target=draft['target_commit'],
                release_id=draft['draft_id'], release_published_utc=published, draft_receipt_sha256=draft_hash,
                assets=evidence, download_range_checks=ranges)


def document(data):
    """Serialize stable metadata for hashing and publication."""
    return (json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + '\n').encode()


def registration_files(snapshot, originals, expected, evidence, *, archive_name=ARCHIVE,
                       verification_name=REMOTE_CHECK, staging_path=STAGING_PATH):
    """Build an indexer-compatible row with three originals represented by six assets."""
    require(snapshot['snapshot'] == SNAPSHOT and snapshot['end_month'] == '2025-12', 'Wrong snapshot index')
    manifest = {key: snapshot[key] for key in ('snapshot', 'end_month', 'snapshot_date')}
    manifest.update(external_originals={}, split_release_originals={})
    reassembly_name = archive_name + '.reassembly.json'
    files = {verification_name: document(evidence)}
    archive = originals[archive_name]
    part_names = [part['file_name'] for part in archive['ordered_parts']]
    for name, entry in expected.items():
        is_part = name in part_names
        original = archive if is_part else originals[name]
        if is_part:
            # Parts are raw transport segments, not six independent Census products.
            inherited = ('source_row', 'source_name', 'source_address', 'terms_file', 'snapshot', 'release',
                         'coverage_start', 'coverage_end', 'native_geography', 'native_time_step',
                         'request', 'retrieved_utc', 'collector', 'status_in_source', 'manual_steps', 'notes')
            record = {key: original[key] for key in inherited}
            record.update(entry, original_file_name=archive_name, part_number=part_names.index(name) + 1,
                          reassembly_record=reassembly_name)
        else:
            # Preserve optional empty HTTP fields in the staged receipt, not as empty sidecar fields.
            record = {key: value for key, value in original.items() if value not in (None, '', [], {})}
        asset = evidence['assets'][name]
        record.update(asset_url=asset['browser_download_url'], release_asset_id=asset['id'],
                      publication_status='published Release asset', release_published_utc=evidence['release_published_utc'],
                      staging_path=str(staging_path / name))
        manifest['external_originals'][name] = {key: record[key] for key in EXTERNAL_KEYS}
        files[name + '.sidecar.json'] = document(record)
    # Keep the original Census transfer and profile distinct from GitHub publication metadata.
    published_parts = [dict(part, asset_url=evidence['assets'][part['file_name']]['browser_download_url'],
                            release_asset_id=evidence['assets'][part['file_name']]['id'])
                       for part in archive['ordered_parts']]
    reassembly = dict(archive, ordered_parts=published_parts, publication_status=f'published as {len(part_names)} Release assets' if archive_name != ARCHIVE else 'published as four Release assets',
                      release_published_utc=evidence['release_published_utc'],
                      reassembly_program='collectors/reassemble_release_asset.py')
    files[reassembly_name] = document(reassembly)
    manifest['split_release_originals'][archive_name] = dict(file_bytes=archive['file_bytes'], sha256=archive['sha256'],
                                                         reassembly_record=reassembly_name, ordered_assets=part_names)
    manifest['files'] = {name: digest(body) for name, body in files.items()}
    files[MANIFEST] = document(manifest)
    return files


def write_package(workspace, snapshot, originals, expected, evidence):
    """Produce an atomic private package or verify the existing package without replacing it."""
    directory = workspace / ROW
    if directory.exists() or directory.is_symlink():
        require(directory.is_dir() and not directory.is_symlink(), 'Unsafe registration directory')
        paths = list(directory.iterdir())
        require(all(path.is_file() and not path.is_symlink() for path in paths), 'Unsafe registration entry')
        saved = json.loads((directory / REMOTE_CHECK).read_bytes())
        require(saved == dict(evidence, checked_utc=saved['checked_utc']), 'Existing public evidence differs')
        files = registration_files(snapshot, originals, expected, saved)
        require({path.name for path in paths} == files.keys() and
                all((directory / name).read_bytes() == body for name, body in files.items()),
                'Existing registration package differs; refusing replacement')
        return directory
    files = registration_files(snapshot, originals, expected, evidence)
    with tempfile.TemporaryDirectory(prefix='.acs-registration-', dir=workspace) as temporary:
        package = Path(temporary) / ROW
        package.mkdir()
        for name, body in files.items():
            with (package / name).open('xb') as stream:
                stream.write(body)
        package.rename(directory)
    return directory


def main():
    """Separate offline checking, guarded publication, and signed-out verification."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('check', 'publish', 'verify'))
    parser.add_argument('--repository', type=Path, required=True)
    parser.add_argument('--production-root', type=Path, required=True)
    args = parser.parse_args()
    repository = args.repository.resolve(strict=True)
    production_root = args.production_root.resolve(strict=True)
    draft, originals, expected = load_plan(repository, production_root, check_stage=args.action == 'check')
    total = sum(entry['file_bytes'] for entry in expected.values())
    print(f'{TAG} at {TARGET}: {len(expected)} assets, {total:,} bytes match three original receipts.', flush=True)
    if args.action == 'check':
        for name, asset in sorted(draft['assets'].items()):
            print(f'{name}  {asset["id"]}  {asset["size"]}  {asset["digest"]}')
        print('All four staged part hard links and six sizes matched. No payload reads or GitHub calls.')
        return
    workspace = Path.cwd().resolve()
    require(workspace.is_relative_to(production_root) and workspace != production_root
            and not workspace.is_relative_to(repository), 'Run live actions from a private production job directory')
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(repository / 'collectors'))
    from lehd_origin_destination import transfer
    require(transfer.DESTINATION == REPO_SLUG, 'Release service targets an unexpected repository')
    snapshot = json.loads((repository / 'snapshots' / SNAPSHOT / MANIFEST).read_bytes())
    require(snapshot['snapshot'] == SNAPSHOT and snapshot['end_month'] == '2025-12', 'Wrong snapshot index')
    if args.action == 'publish':
        publish_if_draft(transfer.ReleaseService(), draft, expected, transfer)
    evidence = verify_public(draft, expected, transfer)
    directory = write_package(workspace, snapshot, originals, expected, evidence)
    print(f'Checked six signed-out range responses and registered private metadata: {directory}')


if __name__ == '__main__':
    main()
