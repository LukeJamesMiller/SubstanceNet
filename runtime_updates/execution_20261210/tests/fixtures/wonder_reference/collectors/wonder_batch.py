"""Run finite CDC WONDER browser jobs in supervisor private production mode."""
import argparse
from collections import Counter
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from uuid import uuid4

sys.dont_write_bytecode = True

from wonder_browser import ENTRY, MIN_INTERVAL, OUTCOMES, THROTTLE_WAIT, inspect, plan, sync_directory, validate_export

ROOT = Path(__file__).resolve().parents[1]
RECORDS = ROOT / 'collection_records' / 'wonder'
PLAN = RECORDS / 'job-plan.json'
VOLUME = Path('/mnt/substancenet_data')
CONTROL = VOLUME / 'wonder-control'
WORKSPACES = VOLUME / 'production-jobs'
LEGACY_PRIVATE = Path.home() / '.substancenet-wonder'
LEGACY_COOLDOWN = RECORDS / 'next-browser-start.txt'
SNAPSHOT = Path('snapshots/first-2025-12/row_09')
COMPLETED = 'validated-private-original'
RESERVE_BYTES = 5_000_000_000
QUERY_FIELDS = ('job_id', 'database', 'outcome', 'underlying', 'multiple_cause', 'group_induced_parent',
                'frequency', 'start', 'end', 'measures', 'release_status')
PLAN_FIELDS = ('geography', 'population', 'show_zero', 'show_suppressed', 'optional_totals')
TOKEN_PATTERN = re.compile(rb'(?:[ps]k\.eyJ[A-Za-z0-9_-]+\.|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})')


def require(condition, message):
    """Stop rather than treating absent or inconsistent evidence as pending."""
    if not condition:
        raise RuntimeError(message)


def atomic_json(path, data):
    """Flush contents and directory metadata before reporting a state transition."""
    descriptor, name = tempfile.mkstemp(prefix='.pending-', dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
            json.dump(data, stream, indent=2)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(path)
        sync_directory(path.parent)
    finally:
        temporary.unlink(missing_ok=True)


def save_plan(manifest):
    """Coordinator-only compatibility hook for the existing plan split tool."""
    atomic_json(PLAN, manifest)


def utc(value):
    """Reject missing timezone information in durable pacing state."""
    stamp = datetime.fromisoformat(value)
    require(stamp.utcoffset() is not None, 'Naive durable cooldown timestamp')
    return stamp.astimezone(UTC)


def read_json(path):
    """Read an ordinary file without resolving an unexpected symbolic link."""
    require(stat.S_ISREG(path.lstat().st_mode), f'Expected an ordinary file: {path}')
    return json.loads(path.read_bytes())


def mounted():
    """Do not silently create independent production state on the root filesystem."""
    require(os.path.ismount(VOLUME), f'WONDER volume is not mounted: {VOLUME}')


def private_directory(path):
    """Check ownership and modes before saving private publisher evidence."""
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and info.st_mode & 0o077 == 0,
            f'Expected a private owned directory: {path}')


def check_space(path):
    """Keep the current production reserve on the filesystem used by Chromium."""
    require(shutil.disk_usage(path).free > RESERVE_BYTES, f'Insufficient staging reserve at {path}')


def get_workspace():
    """Require the supervisor-owned private cwd on the mounted staging volume."""
    path = Path(os.environ['SUBSTANCENET_JOB_DIR'])
    require(path.is_absolute() and path == path.resolve() and path == Path.cwd() and
            path.is_relative_to(WORKSPACES) and path.stat().st_dev == VOLUME.stat().st_dev,
            'Use the supervisor private command workspace on the mounted volume')
    private_directory(path)
    # Playwright, Chromium profiles and downloads must not use the checkout or system tmp.
    browser_tmp = path / 'tmp'
    browser_tmp.mkdir(mode=0o700, exist_ok=True)
    private_directory(browser_tmp)
    os.environ['TMPDIR'] = str(browser_tmp)
    return path


@contextmanager
def control_lock(directory):
    """Keep one stable inode locked for the full batch, independent of supervisor runs."""
    private_directory(directory)
    path = directory / 'lock'
    descriptor = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        require(stat.S_ISREG(os.fstat(descriptor).st_mode), f'Bad control lock: {path}')
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(descriptor)


class Control:
    """Durable job claims, replay protection and publisher pacing under the one lock."""

    def __init__(self, directory):
        """Refuse an absent or malformed state instead of silently starting again."""
        self.path = directory / 'state.json'
        self.data = read_json(self.path)
        require(self.data['schema'] == 1 and isinstance(self.data['successes'], dict) and
                isinstance(self.data['resolved'], list), 'Unexpected WONDER control schema')
        utc(self.data['next_start_utc'])
        self.data['active']

    def save(self):
        """Persist the locked control state atomically."""
        atomic_json(self.path, self.data)

    def extend(self, deadline):
        """Never shorten a persisted hold, including an imported legacy cooldown."""
        self.data['next_start_utc'] = max(deadline, utc(self.data['next_start_utc'])).isoformat()
        self.save()
        return self.data['next_start_utc']

    def begin_network(self):
        """Persist the minimum interval immediately before navigation."""
        self.extend(datetime.now(UTC) + MIN_INTERVAL)

    def throttle(self, retry_after):
        """Retain CDC's 30-minute minimum or a longer valid Retry-After."""
        now = datetime.now(UTC)
        deadline = now + THROTTLE_WAIT
        if retry_after:
            try:
                if retry_after.isascii() and retry_after.isdecimal():
                    requested = now + timedelta(seconds=int(retry_after))
                else:
                    requested = parsedate_to_datetime(retry_after)
                    require(requested.utcoffset() is not None, 'Naive Retry-After')
                deadline = max(deadline, requested)
            except (ValueError, OverflowError, TypeError, RuntimeError):
                pass  # Never fall below the existing minimum for malformed publisher headers.
        return self.extend(deadline)

    def remaining_wait(self):
        """Use the durable absolute deadline across different command workspaces."""
        return (utc(self.data['next_start_utc']) - datetime.now(UTC)).total_seconds()


def git_bytes(repository, revision, relative):
    """Read a pinned Git blob; do not run working-tree hooks or write Git state."""
    return subprocess.check_output(['git', '-C', str(repository), 'show', f'{revision}:{relative}'])


def query(job):
    """Exclude only execution-state and historical evidence fields from query identity."""
    return {field: job[field] for field in QUERY_FIELDS}


def get_plan(repository, revision):
    """Read the approved split plan and verify it covers exactly the approved scope."""
    manifest = json.loads(git_bytes(repository, revision, PLAN.relative_to(ROOT)))
    template = plan()
    require(all(manifest[field] == template[field] for field in PLAN_FIELDS), 'Unexpected population or geography plan')
    windows = Counter()
    expected = Counter()
    identifiers = set()
    originals = {}
    for job in template['jobs']:
        originals[(job['database'], job['start'][:4], job['outcome'], job['frequency'])] = query(job)
        count_months(expected, job)
    for job in manifest['jobs']:
        database, year, outcome, frequency = job['database'], job['start'][:4], job['outcome'], job['frequency']
        original = originals[(database, year, outcome, frequency)]
        identifier = f'{database}-{year}-{outcome}-{frequency}-{job["start"][-2:]}'
        require(identifier == job['job_id'] and identifier not in identifiers, 'Bad or duplicate plan job identifier')
        require(job['state'] in {'pending', 'failed', COMPLETED}, f'Unexpected plan state: {identifier}')
        require(all(job[field] == original[field] for field in QUERY_FIELDS if field not in ('job_id', 'start', 'end')),
                f'Unexpected query settings: {identifier}')
        identifiers.add(identifier)
        count_months(windows, job)
    require(windows == expected, 'Plan has a missing, duplicate, or out-of-scope observation window')
    return manifest


def count_months(counts, job):
    """Expand dates for a coverage check only; do not change planned query widths."""
    start = datetime.strptime(job['start'], '%Y-%m')
    end = datetime.strptime(job['end'], '%Y-%m')
    require(start.year == end.year and start <= end and
            job['start'] == start.strftime('%Y-%m') and job['end'] == end.strftime('%Y-%m'), 'Bad plan dates')
    require(job['frequency'] != 'annual' or (start.month, end.month) == (1, 12), 'Partial annual query')
    for month in range(start.month, end.month + 1):
        counts[(job['database'], start.year, job['outcome'], job['frequency'], month)] += 1


def verify_bytes(path, receipt):
    """Verify saved bytes against a validated receipt without a publisher request."""
    require(path.name == receipt['file_name'] and receipt['stage'] == 'validated export' and
            stat.S_ISREG(path.lstat().st_mode), f'Not a validated original: {path}')
    content = path.read_bytes()
    require(len(content) == receipt['file_bytes'] and sha256(content).hexdigest() == receipt['sha256'],
            f'Original hash or size mismatch: {path}')
    return content


def reconcile(repository, revision, manifest, audit_originals=False):
    """Check prior completions, refuse orphaned legacy files, and preserve all scope."""
    published = json.loads(git_bytes(repository, revision, SNAPSHOT / 'manifest.json'))['files']
    records = PLAN.relative_to(ROOT).parent
    expect = set()
    for job in manifest['jobs']:
        identifier = job['job_id']
        filename = identifier + '.tsv'
        legacy = LEGACY_PRIVATE / filename
        if job['state'] != COMPLETED:
            require(filename not in published and not os.path.lexists(legacy), f'Unregistered legacy original: {filename}')
            if job['state'] == 'pending':
                require(not os.path.lexists(repository / records / (identifier + '.json')),
                        f'Unreconciled checkout receipt for pending job: {identifier}')
            continue
        receipt_path = Path(job['receipt'])
        require(receipt_path.parent == records and receipt_path.suffix == '.json',
                f'Unexpected receipt location: {identifier}')
        receipt = json.loads(git_bytes(repository, revision, receipt_path))
        require(receipt['file_name'] == filename, f'Receipt does not name expected original: {identifier}')
        if filename in published:
            require(published[filename] == receipt['sha256'] and filename + '.sidecar.json' in published,
                    f'Published hash or sidecar mismatch: {identifier}')
            stored = repository / SNAPSHOT / filename
            if audit_originals:
                verify_bytes(stored, receipt)
            else:
                info = stored.lstat()
                require(stat.S_ISREG(info.st_mode) and info.st_size == receipt['file_bytes'],
                        f'Registered original missing or wrong size: {filename}')
        else:
            verify_bytes(legacy, receipt)
        expect.add(filename)
    require(all(name in expect for name in published if name.endswith('.tsv')), 'Published export not in job plan')


def initialize(directory, legacy_path):
    """Migrate the legacy deadline once, only after the coordinator stops old launchers."""
    directory.mkdir(mode=0o700, exist_ok=True)
    with control_lock(directory):
        state = directory / 'state.json'
        require(not os.path.lexists(state), 'Control already exists; do not reinitialize or delete it')
        require(not list(directory.glob('.pending-*')), 'Incomplete control initialization; inspect before continuing')
        legacy_bytes = legacy_path.read_bytes()
        deadline = utc(legacy_bytes.decode().strip())
        atomic_json(state, dict(schema=1, next_start_utc=deadline.isoformat(), active=None,
                                successes={}, resolved=[], legacy_cooldown_sha256=sha256(legacy_bytes).hexdigest(),
                                created_utc=datetime.now(UTC).isoformat()))


def get_terms(repository, revision, database):
    """Use the recorded exact text, never assume one database's agreement covers another."""
    path = PLAN.relative_to(ROOT).parent / f'{database.lower()}-agreement.txt'
    try:
        terms = git_bytes(repository, revision, path)
    except subprocess.CalledProcessError as error:
        raise RuntimeError(f'No pinned exact agreement for {database}; capture and review it before collection') from error
    require(bool(terms.strip()), f'Empty exact agreement: {path}')
    return terms


def validate_artifact(attempt, job, terms):
    """Revalidate one privately saved original and the receipt fields used for import."""
    receipt = read_json(attempt / 'receipt.json')
    require(receipt['job'] == query(job) and receipt['attempt_id'] == attempt.name and
            receipt['agreement_sha256'] == sha256(terms).hexdigest() and receipt['address'] == ENTRY[job['database']],
            f'Receipt attempt, query or agreement mismatch: {attempt}')
    filename = job['job_id'] + '.tsv'
    body = verify_bytes(attempt / filename, receipt)
    controls = receipt['controls']
    database = job['database']
    date_control = controls[f'F_{database}.V1']
    year = int(job['start'][:4])
    months = job['frequency'] == 'monthly'
    require(controls['B_1'] == f'{database}.V9-level2' and controls['O_show_zeros'] is True and
            controls['O_show_suppressed'] is True and controls['O_show_totals'] is False,
            f'Unexpected requested geography, zeros, suppression or totals: {attempt}')
    if months:
        expected = range(int(job['start'][-2:]), int(job['end'][-2:])+1)
        require(isinstance(date_control, list) and len(date_control) == len(expected) and
                all(re.fullmatch(fr'{year}[^0-9]?{month:02}', code) for month, code in zip(expected, date_control)),
                f'Month control differs from approved job: {attempt}')
    else:
        require(date_control == str(year), f'Year control differs from approved job: {attempt}')
    parsed = validate_export(body, year, months, job['outcome'], date_control if months else None)
    require(all(receipt[key] == value for key, value in parsed.items()), f'Export parsed metrics differ: {attempt}')
    return receipt


def get_attempt(entry):
    """Limit recovered artifacts to real private job directories on this volume."""
    attempt = Path(entry['attempt'])
    require(attempt.is_absolute() and attempt == attempt.resolve() and attempt.is_relative_to(WORKSPACES) and
            attempt.parent.name == 'attempts', 'Invalid journal attempt path')
    private_directory(attempt)
    return attempt


def verify_ledger(control, repository, revision, manifest):
    """Reconcile staged successes even when the next job has a different workspace."""
    jobs = {job['job_id']: job for job in manifest['jobs']}
    pending_import = []
    for identifier, entry in control.data['successes'].items():
        job = jobs[identifier]
        require(query(job) == entry['job'], f'Staged query no longer matches plan: {identifier}')
        if job['state'] == COMPLETED:
            tracked = git_bytes(repository, revision, Path(job['receipt']))
            require(sha256(tracked).hexdigest() == entry['receipt_sha256'], f'Imported receipt differs: {identifier}')
            continue
        attempt = get_attempt(entry)
        path = attempt / 'receipt.json'
        require(sha256(path.read_bytes()).hexdigest() == entry['receipt_sha256'], f'Staged receipt differs: {identifier}')
        receipt = read_json(path)
        verify_bytes(attempt / (identifier + '.tsv'), receipt)
        pending_import.append(entry)
    return pending_import


def staged_entry(attempt, job):
    """Identify a verified private receipt and original for later coordinator import."""
    return dict(attempt=str(attempt), job=query(job), receipt_sha256=sha256((attempt / 'receipt.json').read_bytes()).hexdigest())


def run_one(control, workspace, job, terms, revision):
    """Claim before the browser starts; never auto-replay a failed or interrupted claim."""
    attempts = workspace / 'attempts'
    attempts.mkdir(mode=0o700, exist_ok=True)
    private_directory(attempts)
    identifier = job['job_id']
    attempt = attempts / f'{identifier}-{uuid4().hex}'
    attempt.mkdir(mode=0o700)
    sync_directory(workspace)
    sync_directory(attempts)
    record = dict(attempt_id=attempt.name, job=query(job), collector_commit=revision)
    control.data['active'] = dict(attempt=str(attempt), job=query(job), started_utc=datetime.now(UTC).isoformat())
    control.save()

    def before_request():
        """Do not make another user-initiated request after a publisher throttle."""
        require(not record.get('throttled'), 'Publisher throttle; preserve cooldown and stop')

    try:
        inspect(job, attempt, terms, record, control.begin_network, control.throttle, before_request)
        atomic_json(attempt / 'receipt.json', record)
        validate_artifact(attempt, job, terms)
        before_request()
    except Exception as error:
        # Browser exception text and HTML may contain private session material.
        record['failure_type'] = type(error).__name__
        (attempt / 'error.txt').write_text(str(error), encoding='utf-8')
        atomic_json(attempt / 'receipt.json', record)
        raise RuntimeError(f'{identifier} stopped at {record.get("stage", "initialization")}: '
                           f'{type(error).__name__}; inspect {attempt}') from None
    entry = staged_entry(attempt, job)
    control.data['successes'][identifier] = entry
    control.data['active'] = None
    control.save()
    return entry


def check_program(repository, revision):
    """A receipt names the exact commit containing both executed source files."""
    for name in ('wonder_browser.py', 'wonder_batch.py'):
        path = Path('collectors') / name
        require((ROOT / path).read_bytes() == git_bytes(repository, revision, path),
                f'Executed code differs from pinned commit: {path}')


def batch(control, repository, revision, manifest, workspace, args):
    """Run a finite selector, persisting opt-in scope and one transaction per job."""
    require(control.data['active'] is None, 'Unresolved prior WONDER attempt; review or recover it before dispatch')
    selected = [job for job in manifest['jobs'] if (job['database'], job['outcome'], job['frequency']) ==
                (args.database, args.outcome, args.frequency)]
    require(selected, 'Selector matched no jobs')
    if args.job_id:
        selected = [job for job in selected if job['job_id'] == args.job_id]
        require(selected, 'Job ID does not match batch selector')
    candidates = [job for job in selected if job['state'] != COMPLETED and
                  job['job_id'] not in control.data['successes']]
    atomic_json(workspace / 'private-plan.json', dict(base_head=revision, approved_plan=manifest,
                pending_job_ids=[job['job_id'] for job in candidates], limit=args.limit))
    if not candidates:
        print('No outstanding jobs for this selector; no request made.')
        return
    terms = get_terms(repository, revision, args.database)
    started = time.monotonic()
    for job in candidates[:args.limit]:
        require(job['state'] == 'pending', 'Legacy failed state needs a reviewed plan update before replay')
        wait_seconds = max(0, control.remaining_wait())
        require(wait_seconds <= MIN_INTERVAL.total_seconds(),
                f'WONDER cooldown active until {control.data["next_start_utc"]}')
        elapsed = time.monotonic() - started
        if elapsed + wait_seconds >= args.start_window:
            print(f'No more starts allowed after {elapsed:.1f}s; resume with a new private job.')
            break
        if wait_seconds > 0:
            print(f'Waiting {wait_seconds:.1f}s for durable WONDER start interval', flush=True)
            # Recheck wall time after each sleep (including after a clock correction).
            while True:
                remaining = control.remaining_wait()
                if remaining <= 0:
                    break
                elapsed = time.monotonic() - started
                require(elapsed + remaining < args.start_window, 'Pacing exceeds start window')
                time.sleep(min(remaining, 1.0))
        check_space(workspace)
        print(f'{job["job_id"]}: starting at {time.monotonic()-started:.1f}s', flush=True)
        entry = run_one(control, workspace, job, terms, revision)
        print(f'{job["job_id"]}: validated private artifact at {entry["attempt"]}', flush=True)


def scan_export(content, path, secrets):
    """Reject detected credentials without printing any matches."""
    require(not TOKEN_PATTERN.search(content) and not any(secret in content for secret in secrets),
            f'Credential pattern or environment secret in candidate {path}; do not import')


def review(control, repository, revision, manifest, workspace):
    """Write a review list, but do not stage, commit, or write to the checkout."""
    jobs = {job['job_id']: job for job in manifest['jobs']}
    results = []
    secrets = [value.encode() for name, value in os.environ.items() if len(value) >= 8 and
               re.search(r'(?:TOKEN|API_KEY|PASSWORD)$', name)]
    for entry in verify_ledger(control, repository, revision, manifest):
        identifier = entry['job']['job_id']
        job = jobs[identifier]
        attempt = get_attempt(entry)
        terms = get_terms(repository, revision, job['database'])
        receipt = validate_artifact(attempt, job, terms)
        check_revision = receipt['collector_commit']
        require(bool(re.fullmatch(r'[0-9a-f]{40}', check_revision)), 'Invalid execution revision')
        for name in ('wonder_browser.py', 'wonder_batch.py'):
            git_bytes(repository, check_revision, Path('collectors') / name)
        original = attempt / receipt['file_name']
        receipt_path = attempt / 'receipt.json'
        scan_export(original.read_bytes(), original, secrets)
        scan_export(receipt_path.read_bytes(), receipt_path, secrets)
        results.append(dict(entry, original=str(original), receipt=str(receipt_path),
                            original_sha256=receipt['sha256'], original_bytes=receipt['file_bytes'],
                            destination_receipt=str(PLAN.relative_to(ROOT).parent / (identifier + '.json'))))
    path = workspace / 'import-candidates.json'
    atomic_json(path, dict(review_head=revision, exports=results, unresolved_attempt=control.data['active']))
    print(f'{len(results)} validated candidate exports; import instructions: {path}')


def resolve_attempt(control, repository, revision, manifest, args):
    """Record coordinator review of a single failed or interrupted request."""
    active = control.data['active']
    require(active is not None, 'No attempt to resolve')
    attempt = get_attempt(active)
    require(attempt.name == args.attempt and args.reason.strip(), 'Exact attempt and review reason required')
    job = next(job for job in manifest['jobs'] if job['job_id'] == active['job']['job_id'])
    require(job['state'] != COMPLETED and query(job) == active['job'], 'Active query differs from approved plan')
    if args.action == 'recover':
        terms = get_terms(repository, revision, job['database'])
        validate_artifact(attempt, job, terms)
        control.data['successes'][job['job_id']] = staged_entry(attempt, job)
    else:
        # Never allow a retry over a recognized export, including a crash after save but before receipt.
        require(not list(attempt.rglob('*.tsv')) and not list(attempt.rglob('*.incoming')) and
                not any(path.is_file() for path in (attempt / 'browser-downloads').rglob('*')),
                'Original or incomplete browser download exists; recover or inspect it first')
        path = attempt / 'receipt.json'
        receipt = read_json(path) if path.exists() else None
        if receipt is not None:
            require(receipt['stage'] != 'validated export', 'Validated receipt exists; recover it instead')
        if receipt is None or (receipt.get('throttled') and not receipt.get('cooldown_until_utc')):
            # An abrupt exit or a write error may have interrupted recording of the publisher's hold.
            control.throttle(None)
    control.data['resolved'].append(dict(active, action=args.action, reason=args.reason, reviewed_utc=datetime.now(UTC).isoformat()))
    control.data['active'] = None
    control.save()
    print(f'{args.action}: {attempt.name}; next permitted start {control.data["next_start_utc"]}')


def main():
    """Expose deterministic private collection and offline coordinator operations."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['initialize', 'batch', 'review', 'recover', 'acknowledge', 'audit'])
    parser.add_argument('--revision', required=True, help='Exact Git commit with approved plan and executed code')
    parser.add_argument('--database', choices=ENTRY)
    parser.add_argument('--outcome', choices=OUTCOMES)
    parser.add_argument('--frequency', choices=('annual', 'monthly'))
    parser.add_argument('--limit', type=int)
    parser.add_argument('--start-window', type=int, help='Seconds during which a new request may start')
    parser.add_argument('--job-id')
    parser.add_argument('--attempt')
    parser.add_argument('--reason')
    args = parser.parse_args()
    require(__debug__ and not os.environ.get('PYTHONOPTIMIZE'), 'Browser validation requires Python assertions')
    require(bool(re.fullmatch(r'[0-9a-f]{40}', args.revision)), 'An exact 40-character commit is required')
    repository = Path(os.environ['SUBSTANCENET_REPO']).resolve(strict=True)
    if args.action != 'audit':
        check_program(repository, args.revision)
    manifest = get_plan(repository, args.revision)
    reconcile(repository, args.revision, manifest, audit_originals=args.action in ('audit', 'initialize'))
    if args.action == 'audit':
        print(f'Offline legacy reconciliation: {Counter(job["state"] for job in manifest["jobs"])}')
        return
    mounted()
    legacy_path = repository / LEGACY_COOLDOWN.relative_to(ROOT)
    if args.action == 'initialize':
        check_space(VOLUME)
        initialize(CONTROL, legacy_path)
        print(f'Initialized durable control at {CONTROL}; legacy cooldown retained')
        return
    workspace = get_workspace() if args.action in ('batch', 'review') else None
    with control_lock(CONTROL):
        control = Control(CONTROL)
        require(sha256(legacy_path.read_bytes()).hexdigest() == control.data['legacy_cooldown_sha256'],
                'Legacy cooldown changed after cutover; stop and investigate old launchers')
        if args.action == 'review':
            review(control, repository, args.revision, manifest, workspace)
        else:
            verify_ledger(control, repository, args.revision, manifest)
            if args.action == 'batch':
                require(all((args.database, args.outcome, args.frequency, args.limit, args.start_window)) and
                        args.limit > 0 and args.start_window > 0, 'Explicit finite selector, limit and start window required')
                batch(control, repository, args.revision, manifest, workspace, args)
            else:
                require(args.attempt and args.reason, 'An exact attempt and reason are required')
                resolve_attempt(control, repository, args.revision, manifest, args)


if __name__ == '__main__':
    main()
