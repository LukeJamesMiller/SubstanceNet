"""Exercise WONDER transactions without contacting CDC; use existing bytes as fixtures."""
import argparse
import ast
from datetime import UTC, datetime, timedelta
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

PACKAGE = Path(__file__).resolve().parents[1] / 'collectors'
sys.path.insert(0, str(PACKAGE))
import wonder_batch as launcher


def rejected(function, message):
    """Verify a failure instead of accidentally swallowing an unexpected success."""
    try:
        function()
    except (RuntimeError, BlockingIOError, FileNotFoundError, ValueError) as error:
        if message not in str(error):
            raise AssertionError(str(error)) from error
        return
    raise AssertionError('Unexpected success: ' + message)


def check_transactions(repository, revision, sandbox):
    """Test lock contention, hold transfer, ledger recovery and staged replay protection."""
    manifest = launcher.get_plan(repository, revision)
    launcher.reconcile(repository, revision, manifest, audit_originals=True)
    print('PASS: all 371 job windows and 294 recorded original sizes and hashes')
    records = repository / launcher.PLAN.relative_to(launcher.ROOT).parent
    job = next(job for job in manifest['jobs'] if job['job_id'] == 'D176-2022-heroin-monthly-11')
    terms = launcher.get_terms(repository, revision, 'D176')
    rejected(lambda: launcher.get_terms(repository, revision, 'D77'), 'No pinned exact agreement for D77')
    fixture = json.loads((repository / job['receipt']).read_text())
    fixture_body = (repository / launcher.SNAPSHOT / fixture['file_name']).read_bytes()
    workspace = sandbox / 'work-a'
    second = sandbox / 'work-b'
    for path in (workspace, second):
        path.mkdir(mode=0o700)
    control = sandbox / 'control'
    legacy = records / 'next-browser-start.txt'
    launcher.initialize(control, legacy)
    rejected(lambda: launcher.initialize(control, legacy), 'already exists')
    with launcher.control_lock(control):
        rejected(lambda: launcher.initialize(control, legacy), 'Resource temporarily unavailable')
        ledger = launcher.Control(control)
        assert launcher.utc(ledger.data['next_start_utc']) == launcher.utc(legacy.read_text().strip())
        ledger.begin_network()
        assert ledger.remaining_wait() > 62
        hold = ledger.throttle('2400')
        assert ledger.remaining_wait() > 2397
        assert ledger.extend(datetime.now(UTC) + timedelta(seconds=1)) == hold
    with launcher.control_lock(control):
        ledger = launcher.Control(control)
        assert ledger.data['next_start_utc'] == hold
    print('PASS: second lock rejected; legacy and minimum pacing retained; longer 429 hold persists across handles')

    def mock_valid(job, attempt, terms, record, begin_network, throttle, before_request):
        """Supply the observed original in place of a live browser export."""
        begin_network()
        before_request()
        (attempt / fixture['file_name']).write_bytes(fixture_body)
        record.update(fixture)
        record['collector_commit'] = revision

    manifest['jobs'] = [dict(job, state='pending')]
    with patch.object(launcher, 'WORKSPACES', sandbox), launcher.control_lock(control):
        ledger = launcher.Control(control)
        with patch.object(launcher, 'inspect', mock_valid):
            entry = launcher.run_one(ledger, workspace, job, terms, revision)
        assert launcher.Control(control).data['active'] is None
        assert launcher.verify_ledger(ledger, repository, revision, manifest) == [entry]
        launcher.review(ledger, repository, revision, manifest, second)
        reviewed = launcher.read_json(second / 'import-candidates.json')['exports']
        assert len(reviewed) == 1 and reviewed[0]['original_sha256'] == fixture['sha256']
        with patch.object(launcher, 'inspect', side_effect=AssertionError('duplicate')):
            launcher.batch(ledger, repository, revision, manifest, second,
                           SimpleNamespace(database='D176', outcome='heroin', frequency='monthly',
                                           job_id=None, limit=1, start_window=30))
        # Simulate a crash after saving the validated receipt but before recording success.
        ledger.data['active'] = dict(entry, started_utc=datetime.now(UTC).isoformat())
        ledger.data['successes'] = {}
        ledger.save()
        rejected(lambda: launcher.resolve_attempt(ledger, repository, revision, manifest,
                 SimpleNamespace(action='acknowledge', attempt=Path(entry['attempt']).name, reason='offline')), 'exists')
        launcher.resolve_attempt(ledger, repository, revision, manifest,
                                 SimpleNamespace(action='recover', attempt=Path(entry['attempt']).name, reason='offline'))
        assert launcher.verify_ledger(ledger, repository, revision, manifest) == [entry]
        path = Path(reviewed[0]['original'])
        path.write_bytes(fixture_body + b'changed')
        rejected(lambda: launcher.verify_ledger(ledger, repository, revision, manifest), 'Original hash or size mismatch')
    print('PASS: actual locally saved fixture re-parses, review succeeds, new workspace skips it, crash recovers without replay, and tampering blocks')

    def mock_interrupt(job, attempt, terms, record, begin_network, throttle, before_request):
        """Simulate an uncatchable process exit after beginning a request."""
        begin_network()
        raise KeyboardInterrupt

    with patch.object(launcher, 'WORKSPACES', sandbox), launcher.control_lock(control):
        ledger = launcher.Control(control)
        ledger.data['successes'] = {}
        ledger.save()
        try:
            with patch.object(launcher, 'inspect', mock_interrupt):
                launcher.run_one(ledger, workspace, job, terms, revision)
        except KeyboardInterrupt:
            pass
        else:
            raise AssertionError('Expected interruption')
        attempt_id = Path(launcher.Control(control).data['active']['attempt']).name
        rejected(lambda: launcher.batch(ledger, repository, revision, manifest, second, None), 'Unresolved prior')
        launcher.resolve_attempt(ledger, repository, revision, manifest,
                                 SimpleNamespace(action='acknowledge', attempt=attempt_id, reason='Offline interruption fixture'))
        assert ledger.data['active'] is None and ledger.remaining_wait() > 1798
    (control / 'state.json').unlink()
    rejected(lambda: launcher.Control(control), 'No such file or directory')
    print('PASS: interrupted and missing durable state fail closed; reviewed unknown request retains a hold')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repository', type=Path)
    parser.add_argument('revision')
    args = parser.parse_args()
    for candidate in PACKAGE.glob('*.py'):
        ast.parse(candidate.read_bytes(), filename=str(candidate))
    with tempfile.TemporaryDirectory(dir=Path.cwd(), prefix='offline-wonder-') as temporary:
        check_transactions(args.repository, args.revision, Path(temporary))
