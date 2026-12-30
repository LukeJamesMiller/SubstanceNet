"""Q-024 transfer preparation. Default mode is offline and never makes writes."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, build_opener
from urllib.robotparser import RobotFileParser

from inventory import AGENT, CURRENT, INTERVAL, NoRedirect, OD_FILE, ROBOTS, ROOT, SECRET, now

INVENTORY = ROOT / 'lodes8-od-inventory.csv'
REPOSITORY_ROOT = ROOT.parents[2]
DESTINATION = 'LukeJamesMiller/SubstanceNet'
CONTROL_REF = 'refs/remotes/origin/main'
ACTIVATION = 'protocols/row_56_release_activation.json'
SPECIFICATION = 'protocols/dataset_specification.md'
QUESTIONS = 'QUESTIONS.md'
API_HOST = 'api.github.com'
UPLOAD_HOST = 'uploads.github.com'
API_PATH = '/repos/' + DESTINATION
TOKEN_ENV = 'SUBSTANCENET_RELEASE_TOKEN'
GITHUB_ACCEPT = 'application/vnd.github+json'
GITHUB_VERSION = '2022-11-28'
MAX_ASSETS = 1000
ASSET_LIMIT = 2 * 1024**3
METADATA_LIMIT = 10_000_000
CHUNK = 1024**2
TIMEOUT = 60
MUTATION_INTERVAL = 1.1
OD_HEADER = b'w_geocode,h_geocode,S000,SA01,SA02,SA03,SE01,SE02,SE03,SI01,SI02,SI03,createdate'
SNAPSHOT_LABEL = re.compile(r'[a-z0-9][a-z0-9-]{0,39}')
CHECKSUM_BODY = re.compile(rb'([0-9a-f]{64}) +\*?([^\r\n ]+)\r?\n?')
LEHD_TERMS = 'https://lehd.ces.census.gov/data/'
CENSUS_TERMS = 'https://www.census.gov/about/policies/open-gov.html'


def require(condition, message):
    """Refuse a proposed operation with a non-secret diagnostic."""
    if not condition:
        raise RuntimeError(message)


def digest(body):
    """Return a SHA-256 for exact bytes."""
    return hashlib.sha256(body).hexdigest()


def file_digest(file_path):
    """Hash a file without retaining it in memory."""
    with file_path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def source_assets():
    """Validate every inventory row and keep all job types and both parts."""
    assets = []
    known = set()
    with INVENTORY.open(newline='') as stream:
        for source in csv.DictReader(stream):
            name = source['filename']
            match = OD_FILE.fullmatch(name)
            require(match and match.groups() == tuple(source[key] for key in ('workplace', 'part', 'job_type', 'year')),
                    'Inventory filename and dimensions disagree')
            base = f'{CURRENT}{source["workplace"]}/od/'
            require(name not in known and source['url'] == base + name and
                    source['checksum_url'] == base + name[:-3] + '.sha256sum',
                    'Duplicate filename or unverified source address')
            source['bytes'] = int(source['bytes'])
            require(0 < source['bytes'] < ASSET_LIMIT, 'Inventory size outside asset limit')
            assets.append(source)
            known.add(name)
    require(assets, 'Inventory is empty')
    return assets


def release_groups(assets, snapshot):
    """Shard by job-data year without changing the selected inventory."""
    require(SNAPSHOT_LABEL.fullmatch(snapshot), 'Snapshot label is not valid')
    groups = {}
    for asset in assets:
        year = asset['year']
        groups.setdefault(year, []).append(asset)
    result = {}
    for year, rows in sorted(groups.items()):
        require(len(rows) <= MAX_ASSETS, 'Year exceeds GitHub asset cap; implement finer sharding')
        tag = f'lodes8-od-{snapshot}-{year}'
        release_url = f'https://github.com/{DESTINATION}/releases/tag/{tag}'
        for asset in rows:
            asset['release_tag'] = tag
            asset['release_url'] = release_url
            asset['asset_url'] = f'https://github.com/{DESTINATION}/releases/download/{tag}/{asset["filename"]}'
        result[year] = rows
    return result


def read_git(arguments):
    """Read the supervisor-synced Git reference without contacting a remote."""
    result = subprocess.run(['git', '-C', str(REPOSITORY_ROOT), *arguments],
                            check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    require(result.returncode == 0, 'Approved activation/ref is missing; no transfers authorized')
    return result.stdout


def read_control_path(path):
    """Use only the published control ref supplied by the supervisor sync."""
    return read_git(['show', f'{CONTROL_REF}:{path}'])


def activation(snapshot):
    """Require a separate post-ruling activation registered by the coordinator."""
    approved = json.loads(read_control_path(ACTIVATION))
    require(approved['snapshot'] == snapshot and approved['row'] == 56, 'Activation does not match snapshot/row')
    require(approved['current_inventory_sha256'] == file_digest(INVENTORY), 'Inventory differs from activation')
    require(approved['end_month'] == '2025-12', 'This prepared inventory is only for the first snapshot')
    require(approved['preceding_release_status'] == 'no_verified_original_documented_in_fixed_list',
            'Resolve the preceding release before executing; a located original needs separate edition handling')
    frozen_specification = read_control_path(SPECIFICATION).decode()
    section = re.search(r'(?ms)^## 3\. Fixed source list\n(.+?)(?=^## 4\.)', frozen_specification).group(1)
    require(digest(section.encode()) == approved['fixed_list_section_sha256'], 'Fixed list changed since activation')
    question_id = approved['fixed_list_question']
    require(re.fullmatch(r'Q-\d{3}', question_id) and question_id != 'Q-024' and question_id in section,
            'Activation must cite the actual fixed-list question, not the storage ruling')
    approved_line = approved['fixed_list_row_line']
    require(approved_line in section.splitlines() and re.match(r'^\|\s*56\s*\|', approved_line),
            'Section 3 has no pinned table row 56')
    questions = read_control_path(QUESTIONS).decode()
    question = re.search(rf'(?ms)^## {question_id} \(ruled\)\n(.+?)(?=^## |\Z)', questions)
    require(question and re.search(r'(?m)^Ruling:[ \t]*(\S|\n\S)', question[1]) and
            re.search(r'(?m)^Acted on: ', question[1]), 'Fixed-list ruling has not been registered and acted on')
    collector_commit = approved['collector_commit']
    require(re.fullmatch(r'[0-9a-f]{40}', collector_commit), 'Collector revision must be a pinned Git SHA')
    read_git(['merge-base', '--is-ancestor', collector_commit, CONTROL_REF])
    for code_file in (Path(__file__), ROOT / 'inventory.py', INVENTORY):
        relative = code_file.relative_to(REPOSITORY_ROOT).as_posix()
        tracked = read_control_path(relative)
        pinned = read_git(['show', f'{collector_commit}:{relative}'])
        require(code_file.read_bytes() == tracked == pinned, 'Local prepared work differs from pinned published code')
    return approved


def safe_write(path, body):
    """Write a receipt atomically and refuse to replace conflicting bytes."""
    if path.exists():
        require(path.read_bytes() == body, f'Conflicting local receipt: {path.name}')
        return
    temporary = path.with_suffix(path.suffix + '.part')
    temporary.write_bytes(body)
    temporary.replace(path)


class CensusSource:
    """Use the official LEHD route, no redirects, no credentials, paced serially."""

    def __init__(self, activation_record):
        """Recheck robot rules and the approved public terms before requesting data."""
        self.last_request = 0.0
        self.interval = INTERVAL
        self.opener = build_opener(NoRedirect())
        self.robot_policy = self.read_rules(ROBOTS)
        self.interval = max(self.interval, self.robot_policy.crawl_delay('SubstanceNet-collector') or 0)
        rate = self.robot_policy.request_rate('SubstanceNet-collector')
        if rate:
            self.interval = max(self.interval, rate.seconds / rate.requests)
        self.terms = activation_record['terms']
        require(set(self.terms) == {LEHD_TERMS, CENSUS_TERMS}, 'Expected approved public-use evidence for both terms pages')
        for address, terms in self.terms.items():
            body = self.metadata(address)
            require(digest(body) == terms['sha256'], f'Terms bytes changed at {address}; stop for review')

    def open(self, address):
        """Fetch a pinned URL without a redirect."""
        require(address in {ROBOTS, LEHD_TERMS, CENSUS_TERMS} or address.startswith(CURRENT), 'Unapproved Census address')
        if address == CENSUS_TERMS:
            # Refresh the independent www.census.gov robots policy before using that host.
            rules_address = 'https://www.census.gov/robots.txt'
            policy = self.read_rules(rules_address)
            require(policy.can_fetch('SubstanceNet-collector', address), 'Census website robots blocks terms refresh')
            wait = max(self.interval, policy.crawl_delay('SubstanceNet-collector') or 0)
            rate = policy.request_rate('SubstanceNet-collector')
            if rate:
                wait = max(wait, rate.seconds / rate.requests)
            time.sleep(wait)
        elif address != ROBOTS:
            require(self.robot_policy.can_fetch('SubstanceNet-collector', address), 'LEHD robots rule blocks this path')
        time.sleep(max(0.0, self.interval - (time.monotonic() - self.last_request)))
        self.last_request = time.monotonic()
        request = Request(address, headers={'User-Agent': AGENT, 'Accept-Encoding': 'identity'})
        try:
            return self.opener.open(request, timeout=TIMEOUT)
        except HTTPError as error:
            raise RuntimeError(f'Census GET {address}: HTTP {error.code}; no redirect followed') from None

    def read_rules(self, address):
        """Read only the exact verified robots locations; fail closed on connection or server errors."""
        request = Request(address, headers={'User-Agent': AGENT, 'Accept-Encoding': 'identity'})
        try:
            response = self.opener.open(request, timeout=TIMEOUT)
        except HTTPError as error:
            if not 400 <= error.code <= 499 or error.code == 429:
                raise RuntimeError(f'Census robots check returned HTTP {error.code}') from None
            status = error.code
            error.close()
            rules = b''
        else:
            with response:
                status = response.status
                rules = response.read(METADATA_LIMIT + 1)
            require(status == 200 and len(rules) <= METADATA_LIMIT and not SECRET.search(rules),
                    'Unexpected Census robots document')
        print('Census robots', address, status, 'bytes', len(rules), 'SHA-256', digest(rules), flush=True)
        parser = RobotFileParser()
        parser.parse(rules.decode().splitlines())
        self.last_request = time.monotonic()
        return parser

    def metadata(self, address):
        """Read a small policy or checksum response, protecting exact bytes."""
        with self.open(address) as response:
            require(response.status == 200, 'Unexpected Census metadata status')
            body = response.read(METADATA_LIMIT + 1)
        require(0 < len(body) <= METADATA_LIMIT and not SECRET.search(body), 'Invalid or sensitive Census metadata')
        return body

    def download(self, asset, compressed_path):
        """Stream the compressed original; never rewrite decompressed observations."""
        requested_at = now().isoformat()
        temporary = compressed_path.with_suffix('.part')
        with self.open(asset['url']) as response, temporary.open('wb') as output:
            length = response.headers.get('Content-Length', '')
            require(response.status == 200 and length.isdecimal() and
                    response.headers.get('Content-Encoding', 'identity') == 'identity', 'Unexpected archive response')
            expected = int(length)
            require(0 < expected < ASSET_LIMIT, 'Source payload exceeds release asset limit')
            if asset['size_basis'] != 'directory_rounded_estimate':
                require(expected == asset['bytes'], 'Exact inventory size changed; refresh inventory before transfer')
            actual = 0
            while block := response.read(CHUNK):
                actual += len(block)
                require(actual <= expected, 'Source sent more bytes than Content-Length')
                output.write(block)
            require(actual == expected, 'Source sent fewer bytes than Content-Length')
            modified = response.headers.get('Last-Modified', 'not stated')
        return temporary, requested_at, modified


def verify_compressed(compressed, checksum_body, filename):
    """Check gzip integrity and the publisher hash of the decompressed CSV."""
    checksum = CHECKSUM_BODY.fullmatch(checksum_body)
    require(checksum and checksum[2].decode('ascii') == filename[:-3], 'Publisher checksum names the wrong file')
    with gzip.open(compressed, 'rb') as stream:
        require(stream.readline(len(OD_HEADER) + 3).rstrip(b'\r\n') == OD_HEADER, 'Unexpected LODES8 OD header')
        stream.rewind()
        publisher_observed = hashlib.file_digest(stream, 'sha256').hexdigest()
    require(publisher_observed == checksum[1].decode('ascii'), 'Publisher checksum mismatch')
    return publisher_observed


def collect(source, asset, data_root, control_root, approved, state_version):
    """Record an original compressed archive and its source checksum and sidecar."""
    name = asset['filename']
    data_path = data_root / name
    receipt_path = control_root / f'{name}.sidecar.json'
    checksum_path = control_root / (name[:-3] + '.sha256sum')
    if receipt_path.exists():
        saved = json.loads(receipt_path.read_text())
        require(data_path.stat().st_size == saved['file_bytes'] and file_digest(data_path) == saved['sha256'],
                f'Staged archive integrity mismatch: {name}')
        require(file_digest(checksum_path) == saved['publisher_checksum_file_sha256'], 'Staged checksum integrity mismatch')
        require(saved['source_address'] == asset['url'] and saved['snapshot'] == approved['snapshot'],
                f'Staged receipt does not match current plan: {name}')
        return saved
    require(not data_path.exists(), f'Archive without receipt: {name}; quarantine/verify before resuming')
    checksum_requested = now().isoformat()
    checksum = source.metadata(asset['checksum_url'])
    temporary, fetched_at, modified = source.download(asset, data_path)
    publisher_hash = verify_compressed(temporary, checksum, name)
    stored = {'source_row': 56, 'source_name': 'LEHD origin-destination files', 'source_address': asset['url'],
              'request': 'GET, Accept-Encoding: identity; no query', 'retrieved_utc': fetched_at,
              'sha256': file_digest(temporary), 'file_name': name, 'file_bytes': temporary.stat().st_size,
              'release': state_version, 'status_in_source': 'not stated',
              'terms_file': approved['terms'], 'native_geography': 'directed census tabulation block pair',
              'native_time_step': 'annual', 'coverage_start': asset['year'] + '-01-01',
              'coverage_end': asset['year'] + '-12-31',
              'collector': {'name': 'transfer_draft.py', 'commit': approved['collector_commit']},
              'snapshot': approved['snapshot'], 'manual_steps': 'none',
              'notes': 'State directory version is not a per-file first publication date. Existing gzip bytes unchanged.',
              'last_modified': modified, 'publisher_checksum_url': asset['checksum_url'],
              'publisher_checksum_retrieved_utc': checksum_requested,
              'publisher_checksum_file_sha256': digest(checksum), 'publisher_checksum_decompressed_sha256': publisher_hash}
    temporary.replace(data_path)
    safe_write(checksum_path, checksum)
    safe_write(receipt_path, (json.dumps(stored, indent=2) + '\n').encode())
    return stored


class ReleaseService:
    """Operate only on the SubstanceNet repository with a release-write credential."""

    def __init__(self):
        """Load the credential from the environment only after the phase gate."""
        self.token = os.environ.get(TOKEN_ENV)
        require(self.token, f'{TOKEN_ENV} missing; release permission not tested')
        self.last_mutation = 0.0

    def request(self, method, route, expected, body=None, asset=None):
        """Make a bounded API call; never display raw API responses or redirects."""
        host = API_HOST if asset is None else UPLOAD_HOST
        require(route.startswith(API_PATH + '/') or route == API_PATH, 'GitHub request outside SubstanceNet')
        headers = {'Accept': GITHUB_ACCEPT, 'Authorization': 'Bearer ' + self.token,
                   'User-Agent': AGENT, 'X-GitHub-Api-Version': GITHUB_VERSION}
        if method != 'GET':
            time.sleep(max(0.0, MUTATION_INTERVAL - (time.monotonic() - self.last_mutation)))
            self.last_mutation = time.monotonic()
        if body is not None:
            body = json.dumps(body).encode()
            headers['Content-Type'] = 'application/json'
        if asset is not None:
            headers.update({'Content-Type': 'application/octet-stream', 'Content-Length': str(asset.stat().st_size)})
        connection = http.client.HTTPSConnection(host, timeout=TIMEOUT)
        try:
            if asset is None:
                connection.request(method, route, body=body, headers=headers)
            else:
                with asset.open('rb') as archive:
                    connection.request(method, route, body=archive, headers=headers)
            response = connection.getresponse()
            require(response.status in expected, f'GitHub {method} to {host} returned HTTP {response.status}; stop')
            payload = response.read(METADATA_LIMIT + 1)
            require(len(payload) <= METADATA_LIMIT, 'GitHub metadata response exceeds limit')
            if response.status == 204:
                require(not payload, 'Unexpected response body for HTTP 204')
                return {'status': 204}
            result = json.loads(payload)
            if response.status == 404:
                return {'status': response.status}
            return result
        finally:
            connection.close()

    def pages(self, route):
        """Read the bounded pages of releases or draft assets."""
        for page in range(1, 101):
            items = self.request('GET', f'{route}?per_page=100&page={page}', {200})
            yield from items
            if len(items) < 100:
                return
        raise RuntimeError('GitHub pagination safety cap reached')

    def find_release(self, tag):
        """Locate an existing draft or published release for safe resumption."""
        found = [item for item in self.pages(API_PATH + '/releases') if item['tag_name'] == tag]
        require(len(found) <= 1, 'Duplicate release tag')
        return next(iter(found), None)

    def verify_tag(self, tag, collector_commit, may_be_absent):
        """Reject tag collisions and verify the published tag's commit."""
        ref = self.request('GET', f'{API_PATH}/git/ref/tags/{tag}', {200, 404})
        if 'object' not in ref:
            require(may_be_absent and ref.get('status') in {404, '404'}, 'Release tag is missing or inaccessible')
            return
        require(ref['object']['type'] == 'commit' and ref['object']['sha'] == collector_commit,
                'Release tag resolves to an unexpected Git object')

    def draft(self, tag, collector_commit):
        """Create a draft at the pinned repository revision, never a published release."""
        found = self.find_release(tag)
        if found is not None:
            require(found['target_commitish'] == collector_commit, 'Existing release targets a different revision')
            self.verify_tag(tag, collector_commit, may_be_absent=found['draft'])
            return found
        self.verify_tag(tag, collector_commit, may_be_absent=True)
        return self.request('POST', API_PATH + '/releases', {201}, body={
            'tag_name': tag, 'target_commitish': collector_commit, 'name': tag, 'draft': True,
            'body': 'Original U.S. Census Bureau LEHD Origin-Destination Employment Statistics Gzip CSVs. '
                    'The SubstanceNet snapshot manifest and per-file provenance are in the Git repository.'})

    def list_assets(self, release):
        """Return unique named assets; these are never overwritten or deleted here."""
        found = {}
        for asset in self.pages(f'{API_PATH}/releases/{int(release["id"])}/assets'):
            require(asset['name'] not in found, 'Duplicate release asset name')
            found[asset['name']] = asset
        return found

    def upload(self, release, compressed_path):
        """Stream the exact verified local archive with no redirects or clobbering."""
        query = urlencode({'name': compressed_path.name})
        return self.request('POST', f'{API_PATH}/releases/{int(release["id"])}/assets?{query}', {201},
                            asset=compressed_path)

    def publish(self, release):
        """Publish a verified draft only when the repository is already public."""
        repository = self.request('GET', API_PATH, {200})
        require(repository['visibility'] == 'public' and repository['private'] is False,
                'SubstanceNet is not public; this program cannot change repository visibility')
        route = f'{API_PATH}/releases/{int(release["id"])}'
        if release['draft']:
            result = self.request('PATCH', route, {200}, body={'draft': False, 'make_latest': 'false'})
            require(result['draft'] is False, 'GitHub did not report a published release')


def check_remote(asset, local, expected_url=None):
    """Verify server-reported identity and compressed digest, not just a file name."""
    require(asset['name'] == local['file_name'] and asset['size'] == local['file_bytes'] and
            asset['state'] == 'uploaded' and asset.get('digest') == f'sha256:{local["sha256"]}',
            f'GitHub asset size/digest/state mismatch: {local["file_name"]}; no overwrite attempted')
    if expected_url is not None:
        require(asset['browser_download_url'] == expected_url, 'Published asset URL differs from manifest plan')


def paths_for(staging_root, year):
    """Keep local originals out of the future Git manifest import directory."""
    return staging_root / 'originals' / year, staging_root / 'git-metadata' / year


def stage_year(source, service, approved, assets, staging_root):
    """Download and verify whole originals, then send them to a resumable draft."""
    tag = assets[0]['release_tag']
    year = assets[0]['year']
    data_root, control_root = paths_for(staging_root, year)
    data_root.mkdir(parents=True, exist_ok=True)
    control_root.mkdir(parents=True, exist_ok=True)
    remaining_estimate = sum(asset['bytes'] for asset in assets if not (data_root / asset['filename']).exists())
    minimum_free = remaining_estimate + 2 * max(asset['bytes'] for asset in assets)
    require(shutil.disk_usage(data_root).free >= minimum_free, 'Insufficient staging disk for this planned year')
    state_versions = {}
    for workplace in sorted({asset['workplace'] for asset in assets}):
        version_url = f'{CURRENT}{workplace}/version.txt'
        requested_at = now().isoformat()
        body = source.metadata(version_url)
        version_path = control_root / f'{workplace}-version.txt'
        previously_staged = version_path.exists()
        safe_write(version_path, body)
        if not previously_staged:
            receipt = {'url': version_url, 'utc': requested_at, 'sha256': digest(body), 'bytes': len(body)}
            safe_write(version_path.with_suffix('.receipt.json'), (json.dumps(receipt, indent=2) + '\n').encode())
        require(version_path.with_suffix('.receipt.json').exists(), 'Staged version metadata lacks a receipt')
        version = body.decode('ascii').strip()
        require(re.search(r'(?m)^Release Format Version 8\.\d+$', version) and
                re.search(rf'(?m)^{workplace.upper()} \(', version), 'Unexpected state version document')
        state_versions[workplace] = version
    collected = []
    started = time.monotonic()
    for count, asset in enumerate(assets, 1):
        local = collect(source, asset, data_root, control_root, approved, state_versions[asset['workplace']])
        if count % 25 == 0 or count == len(assets):
            print(year, 'local archives verified:', count, '/', len(assets), 'elapsed seconds:',
                  round(time.monotonic() - started), flush=True)
        collected.append(local)
    release = service.draft(tag, approved['collector_commit'])
    remote_assets = service.list_assets(release)
    require(remote_assets.keys() <= {asset['filename'] for asset in assets}, 'Unplanned asset in release')
    manifest = []
    for count, (asset, local) in enumerate(zip(assets, collected, strict=True), 1):
        name = asset['filename']
        remotely_stored = remote_assets.get(name)
        if remotely_stored is None:
            require(release['draft'], 'Never add an asset to a published release')
            remotely_stored = service.upload(release, data_root / name)
        check_remote(remotely_stored, local)
        manifest.append({**asset, 'inventory_bytes': asset['bytes'], 'bytes': local['file_bytes'],
                         'sha256': local['sha256'], 'retrieved_utc': local['retrieved_utc'],
                         'publisher_checksum_sha256': local['publisher_checksum_decompressed_sha256'],
                         'publisher_checksum_file_sha256': local['publisher_checksum_file_sha256'],
                         'github_asset_id': remotely_stored['id'], 'sidecar': f'{name}.sidecar.json'})
        if count % 25 == 0 or count == len(assets):
            print(year, 'draft assets verified:', count, '/', len(assets), 'elapsed seconds:',
                  round(time.monotonic() - started), flush=True)
    safe_write(control_root / 'manifest.json', (json.dumps(manifest, indent=2) + '\n').encode())
    return release


def verify_then_publish(service, assets, staging_root, approved):
    """Reconcile the full draft with an imported Git manifest, then publish."""
    year = assets[0]['year']
    _, control_root = paths_for(staging_root, year)
    local_manifest = (control_root / 'manifest.json').read_bytes()
    snapshot = approved['snapshot']
    manifest_path = f'snapshots/{snapshot}/row_56/{year}/manifest.json'
    require(read_control_path(manifest_path) == local_manifest, 'Staged and published Git manifests differ')
    manifest = json.loads(local_manifest)
    require([entry['filename'] for entry in manifest] == [asset['filename'] for asset in assets],
            'Manifest does not cover the approved year exactly')
    release = service.find_release(assets[0]['release_tag'])
    require(release and release['target_commitish'] == approved['collector_commit'],
            'Prepared GitHub release missing or targets a different revision')
    remote = service.list_assets(release)
    require(remote.keys() == {entry['filename'] for entry in manifest}, 'Release assets differ from Git manifest')
    for entry in manifest:
        filename = entry['filename']
        sidecar = json.loads(read_control_path(f'snapshots/{snapshot}/row_56/{year}/{filename}.sidecar.json'))
        require(entry['sha256'] == sidecar['sha256'] and entry['bytes'] == sidecar['file_bytes'],
                'Manifest size or digest differs from published sidecar')
        require(remote[filename]['id'] == entry['github_asset_id'], 'Server asset ID differs from Git manifest')
        check_remote(remote[filename], sidecar, entry['asset_url'] if not release['draft'] else None)
    tag = assets[0]['release_tag']
    service.verify_tag(tag, approved['collector_commit'], may_be_absent=release['draft'])
    service.publish(release)
    service.verify_tag(tag, approved['collector_commit'], may_be_absent=False)
    published = service.find_release(tag)
    require(published and published['draft'] is False, 'Published release not confirmed')
    published_assets = service.list_assets(published)
    require(published_assets.keys() == remote.keys(), 'Published asset roster changed')
    for entry in manifest:
        filename = entry['filename']
        expected = {'file_name': filename, 'file_bytes': entry['bytes'], 'sha256': entry['sha256']}
        check_remote(published_assets[filename], expected, entry['asset_url'])
    print(year, 'publication confirmed by GitHub asset metadata; run signed-out checks separately')


def main():
    """Default to a local plan; require explicit action, approved activation and staging for I/O."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', help='Snapshot label; dry runs may use a hypothetical label')
    operations = parser.add_mutually_exclusive_group()
    operations.add_argument('--stage-draft', action='store_true')
    operations.add_argument('--publish-draft', action='store_true')
    parser.add_argument('--year')
    parser.add_argument('--staging', type=Path)
    options = parser.parse_args()
    groups = release_groups(source_assets(), options.snapshot)
    if not (options.stage_draft or options.publish_draft):
        for year, assets in groups.items():
            print(assets[0]['release_tag'], len(assets), sum(asset['bytes'] for asset in assets),
                  dict(Counter(asset['size_basis'] for asset in assets)))
        print('Offline plan only. No Census data or GitHub API requests.')
        return
    require(options.year in groups and options.staging and options.staging.is_absolute(),
            'A staged job-data year and absolute staging path are required for live operation')
    staging_root = options.staging.resolve() / options.snapshot
    require(not staging_root.is_relative_to(REPOSITORY_ROOT), 'Originals must be staged outside the Git worktree')
    approved = activation(options.snapshot)
    service = ReleaseService()
    if options.stage_draft:
        stage_year(CensusSource(approved), service, approved, groups[options.year], staging_root)
    else:
        verify_then_publish(service, groups[options.year], staging_root, approved)


if __name__ == '__main__':
    main()
