"""Verify row 56 staging offline or transfer one bounded annual draft batch."""
import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from contextlib import contextmanager
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
from threading import Event, Lock
import time
from urllib.parse import urlencode

# Imports must not create caches in the read-only checkout.
sys.dont_write_bytecode = True
REPOSITORY = Path(os.environ.get('SUBSTANCENET_REPO', Path(__file__).resolve().parents[1])).resolve()
sys.path.insert(0, str(REPOSITORY / 'collectors'))
from lehd_origin_destination import REPORT, STAGING, transfer

FIRST_SNAPSHOT = 'first-2025-12'
END_MONTH = '2025-12'
YEAR = '2019'
SUPPORTED_YEARS = (YEAR, '2020')
SOURCE_ROW = 56
BATCH_SIZE = 144
MAX_TRANSFERS = 2
REQUEST_INTERVAL = 1.1
# At most 450 mutation starts per hour by this uploader. Do not run it alongside
# other Release mutation jobs using the same GitHub credential.
UPLOAD_INTERVAL = 8.0
ASSET_COUNT = 600
DIGEST = re.compile(r'[0-9a-f]{64}')
COMMIT = re.compile(r'[0-9a-f]{40}')
RELEASE_ROUTE = re.compile(re.escape(transfer.API_PATH) + r'/releases/([1-9][0-9]*)/assets')
require = transfer.require


class BatchStopped(Exception):
    """A different transfer already stopped new request admission."""


class RateLimited(RuntimeError):
    """GitHub returned a throttle signal. Do not retry within the job."""


class RequestPacer:
    """Share one request-start gate across both hosts and all transfer threads."""

    def __init__(self, request_interval=REQUEST_INTERVAL, mutation_interval=UPLOAD_INTERVAL):
        """Give a resumed invocation a fresh minimum mutation cooldown."""
        self.request_interval = request_interval
        self.mutation_interval = mutation_interval
        self.last_request = None
        self.last_mutation = time.monotonic()
        self.lock = Lock()
        self.stopped = Event()

    def admit(self, mutation):
        """Reserve one start; if stopped, wake queued threads without sending."""
        while True:
            with self.lock:
                if self.stopped.is_set():
                    raise BatchStopped()
                current = time.monotonic()
                delay = 0.0
                if self.last_request is not None:
                    delay = self.last_request + self.request_interval - current
                if mutation:
                    delay = max(delay, self.last_mutation + self.mutation_interval - current)
                if delay <= 0:
                    self.last_request = current
                    if mutation:
                        self.last_mutation = current
                    return
            self.stopped.wait(delay)


def fingerprint(file_status):
    """Record inode identity and change indicators for a verified file handle."""
    return (file_status.st_dev, file_status.st_ino, file_status.st_size,
            file_status.st_mtime_ns, file_status.st_ctime_ns)


@contextmanager
def verified_archive(path, record):
    """Check size and compressed SHA-256 and keep the same stream for upload."""
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError as error:
        raise RuntimeError(f'Cannot open staged original {path.name}; errno {error.errno}') from None
    with os.fdopen(descriptor, 'rb') as archive:
        original_stat = os.fstat(archive.fileno())
        require(stat.S_ISREG(original_stat.st_mode) and original_stat.st_size == record['file_bytes'],
                f'Staged file type or size mismatch: {path.name}')
        actual = hashlib.file_digest(archive, 'sha256').hexdigest()
        require(actual == record['sha256'] and fingerprint(os.fstat(archive.fileno())) == fingerprint(original_stat),
                f'Staged digest mismatch or file changed during hashing: {path.name}')
        archive.seek(0)
        yield archive
        require(fingerprint(os.fstat(archive.fileno())) == fingerprint(original_stat),
                f'Staged original changed during upload: {path.name}')


def throttle_response(response):
    """Report only the HTTP status and safely parsed rate-limit headers."""
    remaining = response.getheader('X-RateLimit-Remaining')
    retry_after = response.getheader('Retry-After')
    reset = response.getheader('X-RateLimit-Reset')
    if not (response.status == 429 or retry_after is not None or remaining == '0'):
        return None
    parts = [f'GitHub throttle signal (HTTP {response.status})']
    if retry_after and re.fullmatch(r'[0-9]{1,12}', retry_after):
        parts.append(f'Retry-After {retry_after} seconds')
    if reset and re.fullmatch(r'[0-9]{1,12}', reset):
        parts.append(f'rate-limit reset Unix time {reset}')
    return '; '.join(parts)


class PrivateReleaseService(transfer.ReleaseService):
    """Reuse pinned release discovery and digest checks with draft-only transport."""

    tag_prefix = 'lodes8-od-'
    release_body = ('Original U.S. Census Bureau LEHD Origin-Destination Employment Statistics Gzip CSVs. '
                    'The SubstanceNet snapshot manifest and per-file provenance are in the Git repository.')

    def __init__(self, pacer):
        """Load the existing Release credential without passing it to child processes."""
        super().__init__()
        self.pacer = pacer

    def request(self, method, route, expected, body=None, asset=None):
        """Allow only release reads and draft writes; do not follow redirects or retry."""
        try:
            return self.exchange(method, route, expected, body, asset)
        except Exception:
            self.pacer.stopped.set()
            raise

    def exchange(self, method, route, expected, body, asset):
        """Stream a checked original and read bounded JSON without logging raw responses."""
        path = route.partition('?')[0]
        if asset is not None:
            require(method == 'POST' and RELEASE_ROUTE.fullmatch(path), 'Invalid asset upload route')
            host = transfer.UPLOAD_HOST
        else:
            release_path = transfer.API_PATH + '/releases'
            tag_prefix = transfer.API_PATH + '/git/ref/tags/' + self.tag_prefix
            allowed_read = path == release_path or RELEASE_ROUTE.fullmatch(path) or path.startswith(tag_prefix)
            allowed_draft = method == 'POST' and route == release_path and body and body.get('draft') is True
            require((method == 'GET' and allowed_read) or allowed_draft, 'Refusing a non-draft operation')
            host = transfer.API_HOST
        headers = {'Accept': transfer.GITHUB_ACCEPT, 'Authorization': 'Bearer ' + self.token,
                   'User-Agent': transfer.AGENT, 'X-GitHub-Api-Version': transfer.GITHUB_VERSION}
        if asset is not None:
            body, size = asset
            headers.update({'Content-Type': 'application/octet-stream', 'Content-Length': str(size)})
        elif body is not None:
            body = json.dumps(body).encode()
            headers['Content-Type'] = 'application/json'
        connection = http.client.HTTPSConnection(host, timeout=transfer.TIMEOUT)
        try:
            self.pacer.admit(method == 'POST')
            connection.request(method, route, body=body, headers=headers)
            response = connection.getresponse()
            throttled = throttle_response(response)
            if throttled:
                self.pacer.stopped.set()
            if response.status == 403:
                raise RateLimited(throttled or 'GitHub returned HTTP 403 (permission or secondary limit); no retry')
            if response.status not in expected:
                if throttled:
                    raise RateLimited(throttled)
                raise RuntimeError(f'GitHub {method} to {host} returned HTTP {response.status}; no retry')
            payload = response.read(transfer.METADATA_LIMIT + 1)
            require(len(payload) <= transfer.METADATA_LIMIT, 'GitHub JSON payload exceeds limit')
            # A successful last request can be receipted even when the remaining quota is zero.
            if response.status == 404:
                result = {'status': 404}
            else:
                result = json.loads(payload)
            return result, throttled
        except (OSError, http.client.HTTPException, ValueError) as error:
            raise RuntimeError(f'GitHub {method} to {host} failed ({type(error).__name__}); no retry') from None
        finally:
            connection.close()

    def request_metadata(self, method, route, expected, body=None):
        """Stop on a throttle signal during discovery, even after a successful response."""
        metadata, throttled = self.request(method, route, expected, body=body)
        if throttled:
            raise RateLimited(throttled)
        return metadata

    def pages(self, route):
        """Reuse the bounded pagination contract with the shared rate gate."""
        for page in range(1, 101):
            items = self.request_metadata('GET', f'{route}?per_page=100&page={page}', {200})
            require(isinstance(items, list), 'GitHub listing did not return an array')
            yield from items
            if len(items) < 100:
                return
        raise RuntimeError('GitHub pagination safety cap reached')

    def verify_tag(self, tag, collector_commit, may_be_absent):
        """Check the tag against the pinned revision before sending any payload."""
        ref = self.request_metadata('GET', f'{transfer.API_PATH}/git/ref/tags/{tag}', {200, 404})
        if 'object' not in ref:
            require(may_be_absent and ref.get('status') == 404, 'Release tag is missing or inaccessible')
            return
        require(ref['object']['type'] == 'commit' and ref['object']['sha'] == collector_commit,
                'Release tag resolves to an unexpected Git object')

    def get_draft(self, tag, revision, create):
        """Find the exact draft or explicitly create it, but never publish it."""
        release = self.find_release(tag)
        if release is not None:
            require(release.get('draft') is True and release.get('target_commitish') == revision,
                    'Existing release is public or targets an unexpected revision')
        self.verify_tag(tag, revision, may_be_absent=True)
        if release is None:
            require(create, 'Draft does not exist; run with --create-if-missing to open it')
            release = self.request_metadata('POST', transfer.API_PATH + '/releases', {201}, body={
                'tag_name': tag, 'target_commitish': revision, 'name': tag, 'draft': True,
                'body': self.release_body})
        require(release.get('tag_name') == tag and release.get('draft') is True
                and release.get('target_commitish') == revision and type(release.get('id')) is int
                and release['id'] > 0, 'Response does not identify the expected draft')
        return release

    def upload_verified(self, release, path, record):
        """Verify the staged bytes and then validate the server's compressed digest."""
        try:
            with verified_archive(path, record) as archive:
                query = urlencode({'name': path.name})
                route = f'{transfer.API_PATH}/releases/{release["id"]}/assets?{query}'
                remote, throttled = self.request('POST', route, {201}, asset=(archive, record['file_bytes']))
                validate_asset(remote, record)
            return remote, throttled
        except BatchStopped:
            raise
        except Exception:
            self.pacer.stopped.set()
            raise


def read_plan(staging, year=YEAR):
    """Match every annual manifest entry to the fixed Census inventory and a local path."""
    inventory = transfer.release_groups(transfer.source_assets(), FIRST_SNAPSHOT)[year]
    tag = inventory[0]['release_tag']
    expected = {asset['filename']: asset for asset in inventory}
    require(len(expected) == ASSET_COUNT, 'Unexpected annual inventory count')
    staged = {}
    directory, _ = transfer.paths_for(staging / FIRST_SNAPSHOT, year)
    directory = directory.resolve(strict=True)
    require(directory.is_relative_to(staging) and not directory.is_relative_to(REPOSITORY),
            'Staging must resolve to external original storage')
    for path in sorted((REPORT / FIRST_SNAPSHOT).glob(f'*-{year}.json')):
        for record in json.loads(path.read_text()):
            name = record['file_name']
            asset = expected.get(name)
            require(asset is not None and name not in staged and path.name == f'{asset["workplace"]}-{year}.json',
                    'Unexpected, duplicate, or misfiled original in staging manifest')
            require(record['snapshot'] == FIRST_SNAPSHOT and record['source_row'] == SOURCE_ROW
                    and record['planned_asset_url'] == asset['asset_url'] and record['source_address'] == asset['url']
                    and record['publisher_checksum_url'] == asset['checksum_url']
                    and record['publication_status'] == 'staged only'
                    and record['coverage_start'] == year + '-01-01' and record['coverage_end'] == year + '-12-31'
                    and DIGEST.fullmatch(record['sha256']) and COMMIT.fullmatch(record['collector']['commit']),
                    f'Staging metadata conflicts with inventory: {name}')
            size = record['file_bytes']
            require(type(size) is int and 0 < size < transfer.ASSET_LIMIT, f'Invalid staged size: {name}')
            if asset['size_basis'] != 'directory_rounded_estimate':
                require(size == asset['bytes'], f'Staged size conflicts with inventory: {name}')
            local_stat = (directory / name).lstat()
            require(stat.S_ISREG(local_stat.st_mode) and local_stat.st_size == size,
                    f'Missing or invalid staged original: {name}')
            staged[name] = record
    require(staged.keys() == expected.keys(), 'Year not fully staged')
    # Match the existing uploader.s annual tag convention even though staging spans Git revisions.
    return tag, staged[min(staged)]['collector']['commit'], directory, staged


def write_receipt(path, tag, revision, release, remote):
    """Atomically store only verified fields, in the existing publication schema."""
    receipts = {}
    for name, item in sorted(remote.items()):
        receipts[name] = {'id': item['id'], 'size': item['size'], 'digest': item['digest']}
    content = {'tag': tag, 'target_commit': revision, 'draft_id': release['id'],
               'status': 'draft; not published', 'assets': receipts}
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', prefix='.receipt-', suffix='.tmp',
                                     dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(json.dumps(content, indent=2) + '\n')
            stream.flush()
            os.fsync(stream.fileno())
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def validate_asset(asset, record):
    """Ensure the server receipt values are safe and match the staged original."""
    transfer.check_remote(asset, record)
    require(type(asset.get('id')) is int and asset['id'] > 0 and type(asset['size']) is int,
            f'Invalid GitHub receipt identity for {record["file_name"]}')


def run_transfers(service, release, directory, staged, names, on_success, workers):
    """Keep at most two transfers pending and let the caller alone record receipts."""
    failure = None
    pending = {}
    names = iter(names)
    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix='lehd-transfer') as pool:
        while True:
            while len(pending) < workers and not service.pacer.stopped.is_set():
                name = next(names, None)
                if name is None:
                    break
                future = pool.submit(service.upload_verified, release, directory / name, staged[name])
                pending[future] = name
            if not pending:
                break
            finished, _ = wait(pending, return_when=FIRST_COMPLETED)
            for future in sorted(finished, key=pending.__getitem__):
                name = pending.pop(future)
                try:
                    asset, throttled = future.result()
                except BatchStopped:
                    continue
                except Exception as error:
                    service.pacer.stopped.set()
                    if failure is None:
                        failure = (name, error)
                else:
                    try:
                        on_success(name, asset)
                    except Exception:
                        service.pacer.stopped.set()
                        raise
                    if throttled and failure is None:
                        failure = (name, RateLimited(throttled))
    if failure is not None:
        name, error = failure
        # Known runtime errors are operator messages; foreign exceptions may include raw values.
        detail = str(error) if type(error) in (RuntimeError, RateLimited) else type(error).__name__
        if isinstance(error, RateLimited):
            raise RateLimited(f'{name}: {detail}') from None
        raise RuntimeError(f'{name}: {detail}') from None
    require(not service.pacer.stopped.is_set(), 'Request admission stopped unexpectedly')


def receipt_path(year=YEAR):
    """Use a fixed output path only in the supervisor's private job workspace."""
    configured = os.environ.get('SUBSTANCENET_JOB_DIR')
    require(configured and Path(configured).is_absolute(), 'Production requires SUBSTANCENET_JOB_DIR')
    workspace = Path(configured).resolve(strict=True)
    require(workspace == Path.cwd().resolve() and not workspace.is_relative_to(REPOSITORY)
            and workspace.stat().st_uid == os.getuid() and not (workspace.stat().st_mode & 0o077),
            'Run in an owner-only private job workspace outside the checkout')
    return workspace / f'lehd-release-draft-{year}.json'


def upload_batch(tag, revision, directory, staged, receipt, create, limit, workers, service_class=PrivateReleaseService):
    """Reconcile the draft and transfer only the first bounded set of missing assets."""
    ancestry = subprocess.run(
        ['git', '-C', str(REPOSITORY), 'merge-base', '--is-ancestor', revision, transfer.CONTROL_REF],
        env={'PATH': os.defpath, 'LC_ALL': 'C', 'GIT_OPTIONAL_LOCKS': '0'},
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
    )
    require(ancestry.returncode == 0, 'Draft revision is not an ancestor of the fetched origin/main')
    service = service_class(RequestPacer())
    release = service.get_draft(tag, revision, create)
    remote = service.list_assets(release)
    require(remote.keys() <= staged.keys(), 'Draft contains assets outside the authorized inventory')
    seen_ids = set()
    for name, asset in remote.items():
        validate_asset(asset, staged[name])
        require(asset['id'] not in seen_ids, 'Duplicate GitHub asset ID on roster')
        seen_ids.add(asset['id'])
    names = sorted(staged.keys() - remote.keys())[:limit]
    write_receipt(receipt, tag, revision, release, remote)
    print(f'{tag}: verified {len(remote)} of {len(staged)} assets on the draft; selected {len(names)}', flush=True)
    started = time.monotonic()

    def record_success(name, asset):
        """Append only checked results; run on the main thread after each success."""
        require(asset['id'] not in seen_ids, 'Duplicate GitHub asset ID returned by upload')
        seen_ids.add(asset['id'])
        remote[name] = asset
        write_receipt(receipt, tag, revision, release, remote)
        elapsed = round(time.monotonic() - started)
        print(f'{name}: verified {len(remote)} of {len(staged)} draft assets; {elapsed} seconds', flush=True)

    run_transfers(service, release, directory, staged, names, record_success, workers)
    print(f'{tag}: {len(remote)} verified draft assets; {len(staged) - len(remote)} remaining; not published', flush=True)


def main():
    """Verify all staged bytes offline unless the coordinator explicitly requests upload."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', choices=(FIRST_SNAPSHOT,))
    parser.add_argument('end_month', choices=(END_MONTH,))
    parser.add_argument('year', choices=SUPPORTED_YEARS)
    parser.add_argument('--staging', type=Path, default=STAGING)
    parser.add_argument('--upload', action='store_true')
    parser.add_argument('--create-if-missing', action='store_true')
    parser.add_argument('--limit', type=int, default=BATCH_SIZE, choices=range(1, BATCH_SIZE + 1), metavar=f'1–{BATCH_SIZE}')
    parser.add_argument('--workers', type=int, default=MAX_TRANSFERS, choices=range(1, MAX_TRANSFERS + 1))
    options = parser.parse_args()
    if options.create_if_missing and not options.upload:
        parser.error('--create-if-missing requires --upload')
    try:
        staging = options.staging.resolve(strict=True)
        tag, revision, directory, staged = read_plan(staging, options.year)
        if options.upload:
            upload_batch(tag, revision, directory, staged, receipt_path(options.year), options.create_if_missing,
                         options.limit, options.workers)
        else:
            for name, record in sorted(staged.items()):
                with verified_archive(directory / name, record):
                    pass
            size = sum(record['file_bytes'] for record in staged.values())
            print(f'{tag}: verified {len(staged)} staged originals, {size} bytes, against compressed SHA-256 receipts')
            print(f'Draft target revision: {revision}; offline (no GitHub or Census requests)')
    except RateLimited as error:
        parser.exit(75, f'{error}; stop and honor cooldown before reconciling the draft\n')
    except RuntimeError as error:
        parser.exit(1, f'{error}\n')
    except Exception as error:
        parser.exit(1, f'LEHD batch failed ({type(error).__name__}); no automatic retry\n')


if __name__ == '__main__':
    main()
