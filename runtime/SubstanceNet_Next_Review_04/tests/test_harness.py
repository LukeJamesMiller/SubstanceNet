"""Focused failure-class checks. All model calls here are simulated."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest

from next_agent.agent import Runtime, Session
from next_agent.demo import ScriptedModel, demo, finish, shell_python
from next_agent.jobs import Jobs
from next_agent.models import BudgetUnavailable, ContextTooLarge, LedgerGateway, RequestUncertain, RetryableRequest, ResponsesBackend
from next_agent.retained import EPOCH, FROZEN_REVISION, inspect_existing
from next_agent.state import key, read, write


def wait_job(jobs, identity, seconds=10):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        status = jobs.status(identity)
        if status['state'] != 'running':
            return status
        time.sleep(.05)
    raise AssertionError('Fixture job did not finish within the test allowance')


class HarnessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.work = self.root / 'work'
        self.work.mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def test_end_to_end_slow_sqlite_parallel_repair_integration_and_context(self):
        summary = demo(self.root / 'demo')
        self.assertEqual(summary['state'], 'complete')
        self.assertTrue(summary['verification']['verified'])
        self.assertTrue(summary['prior_output_unchanged'])
        self.assertGreater(summary['slow_sqlite_seconds'], 1)
        self.assertTrue(summary['independent_worker_overlapped_query'])
        self.assertGreater(summary['archived_context_segments'], 0)
        self.assertEqual(summary['unreviewed_repairs'], 0)
        segments = Path(summary['state_directory']) / 'sessions/supervisor/segments'
        for path in segments.glob('*.json'):
            items = read(path)['messages']
            calls = [x['call_id'] for x in items if x.get('type') == 'function_call']
            outputs = [x['call_id'] for x in items if x.get('type') == 'function_call_output']
            self.assertEqual(calls, outputs)
            self.assertTrue(any(x.get('type') == 'reasoning' for x in items))

    def test_replayed_job_call_reuses_receipt_across_manager_restart(self):
        jobs = Jobs(self.root / 'jobs')
        command = shell_python("from pathlib import Path; p=Path('effect'); p.write_text((p.read_text() if p.exists() else '')+'x')")
        first = jobs.start('stable-call', 'supervisor', command, self.work, 'fixture')
        self.assertEqual(wait_job(jobs, first['job_id'])['state'], 'completed')
        replacement = Jobs(jobs.directory)
        repeated = replacement.start('stable-call', 'supervisor', command, self.work, 'fixture')
        self.assertEqual(repeated['job_id'], first['job_id'])
        self.assertEqual((self.work / 'effect').read_text(), 'x')
        with self.assertRaises(ValueError):
            replacement.start('stable-call', 'supervisor', 'true', self.work, 'fixture')

    def test_unclaimed_launch_resumes_and_claimed_unknown_is_reviewable(self):
        jobs = Jobs(self.root / 'jobs')
        directory = jobs.path(key('ambiguous'))
        command = 'touch should-not-exist'
        write(directory / 'spec.json', {'job_id': directory.name, 'owner': 'supervisor', 'command': command,
                                         'cwd': str(self.work), 'purpose': 'fixture', 'created_utc': 'fixture'})
        result = jobs.start('ambiguous', 'supervisor', command, self.work, 'fixture')
        self.assertEqual(wait_job(jobs, result['job_id'])['state'], 'completed')
        self.assertTrue((self.work / 'should-not-exist').exists())
        unknown = jobs.path(key('claimed'))
        write(unknown / 'spec.json', {'job_id': unknown.name, 'owner': 'supervisor', 'command': 'touch never',
            'cwd': str(self.work), 'purpose': 'fixture', 'created_utc': 'fixture'})
        (unknown / 'claim').touch()
        self.assertEqual(jobs.start('claimed', 'supervisor', 'touch never', self.work, 'fixture')['state'], 'outcome_unknown')
        self.assertEqual(jobs.review(unknown.name, 'supervisor', 'No useful side effect; superseded', [])['state'], 'reviewed')
        self.assertFalse((self.work / 'never').exists())

    def test_explicit_stop_cancels_running_job(self):
        jobs = Jobs(self.root / 'jobs')
        running = jobs.start('long', 'supervisor', shell_python('import time; time.sleep(60)'), self.work, 'fixture')
        deadline = time.monotonic() + 5
        while not (jobs.path(running['job_id']) / 'child.json').is_file() and time.monotonic() < deadline:
            time.sleep(.05)
        self.assertEqual(jobs.status(running['job_id'])['state'], 'running')
        jobs.stop_all('owner', grace=3)
        stopped = wait_job(jobs, running['job_id'])
        self.assertEqual(stopped['state'], 'cancelled')
        self.assertTrue((jobs.path(running['job_id']) / 'cancel.json').is_file())

    def test_budget_stop_does_not_kill_local_job_and_resume_does_not_duplicate(self):
        command = shell_python("import time; from pathlib import Path; time.sleep(1.4); Path('done').write_text('yes')")
        class Exhausted(ScriptedModel):
            def respond(self, *args, **kwargs):
                if self.counts['supervisor']:
                    raise BudgetUnavailable('fixture limit')
                return super().respond(*args, **kwargs)
        backend = Exhausted({'supervisor': [('start_local', {'command': command, 'purpose': 'deterministic fixture'})]})
        state = self.root / 'state'
        with Runtime(state, self.work, 'Fixture contract', backend) as runtime:
            session = Session(runtime, 'supervisor', 'Keep deterministic work')
            self.assertEqual(session.run()['state'], 'budget_blocked')
        jobs = Jobs(state / 'jobs')
        identity = key('supervisor:supervisor-0')
        self.assertEqual(wait_job(jobs, identity)['state'], 'completed')
        self.assertEqual((self.work / 'done').read_text(), 'yes')
        # Explicit resume uses retained session, no second launch. Give the
        # second scripted backend a distinct call ID to model API uniqueness.
        backend = ScriptedModel({'supervisor': [('observe', {}), ('finish', finish('verified fixture'))]})
        backend.counts['supervisor'] = 1
        with Runtime(state, self.work, 'Fixture contract', backend, verify=lambda: {'verified': True}) as runtime:
            session = Session(runtime, 'supervisor', 'Keep deterministic work')
            self.assertEqual(session.resume()['state'], 'complete')
            self.assertEqual(len(runtime.jobs.all()), 1)

    def test_real_provider_context_rejection_rotates_without_local_fatal_threshold(self):
        class ContextRejection(ScriptedModel):
            def __init__(self):
                super().__init__({'supervisor': [('finish', finish('verified'))]})
                self.rejected = False
            def respond(self, *args, **kwargs):
                if not self.rejected:
                    self.rejected = True
                    raise ContextTooLarge('fixture provider rejection')
                return super().respond(*args, **kwargs)
        backend = ContextRejection()
        with Runtime(self.root / 'state', self.work, 'contract ' * 5000, backend,
                     verify=lambda: {'verified': True}, context_target_bytes=500) as runtime:
            session = Session(runtime, 'supervisor', 'Do work')
            result = session.run()
            self.assertEqual(result['state'], 'complete')
            self.assertEqual(result['segment'], 1)
            self.assertTrue(backend.rejected)

    def test_large_observation_retrievable_without_inflating_required_context(self):
        backend = ScriptedModel({})
        with Runtime(self.root / 'state', self.work, 'Fixture contract', backend,
                     observe_project=lambda: {'history': 'x' * 200000}, context_target_bytes=3000) as runtime:
            session = Session(runtime, 'supervisor', 'Retrieve only what is relevant')
            initial = json.loads(session.state['messages'][1]['content'])
            path = initial['current_observation']['full_observation']
            self.assertEqual(len(read(path)['project']['history']), 200000)
            self.assertLess(session.state['base_bytes'], 15000)
            page = runtime.read_evidence(path, self.work, 0, 1024)
            self.assertTrue(page['more'])
            self.assertEqual(page['next_offset'], 1024)

    def test_uncertain_paid_request_does_not_stop_further_work(self):
        class Flaky(ScriptedModel):
            def __init__(self):
                super().__init__({'supervisor': [('finish', finish('verified'))]})
                self.attempted = False
            def respond(self, messages, tools, model, effort, role, on_reservation, **kwargs):
                if not self.attempted:
                    self.attempted = True
                    on_reservation('retained-reservation')
                    raise RequestUncertain('fixture transport failure')
                return super().respond(messages, tools, model, effort, role, on_reservation, **kwargs)
        backend = Flaky()
        state = self.root / 'state'
        with Runtime(state, self.work, 'Fixture contract', backend, retry_delay=.01,
                     verify=lambda: {'verified': True}) as runtime:
            session = Session(runtime, 'supervisor', 'Repair')
            self.assertEqual(session.run()['state'], 'complete')
            issue = read(next((session.directory / 'request-issues').glob('*.json')))
            self.assertEqual(issue['reservation'], 'retained-reservation')
            self.assertEqual(session.state['request_attempts'], 2)
        self.assertEqual(backend.counts['supervisor'], 1)

    def test_rate_limit_and_prose_do_not_stop_session(self):
        class Flaky(ScriptedModel):
            def __init__(self):
                super().__init__({'supervisor': [('finish', finish('verified'))]})
                self.attempts = 0
            def respond(self, messages, tools, model, effort, role, on_reservation, **kwargs):
                self.attempts += 1
                if self.attempts == 1:
                    raise RetryableRequest('fixture 429', .01)
                if self.attempts == 2:
                    return {'items': [{'role': 'assistant', 'content': 'I have a plan.'}], 'receipt': {}}
                self.assert_prose = any('Your prose response' in x.get('content', '') for x in messages)
                return super().respond(messages, tools, model, effort, role, on_reservation, **kwargs)
        backend = Flaky()
        with Runtime(self.root / 'state', self.work, 'Fixture contract', backend, retry_delay=.01,
                     verify=lambda: {'verified': True}) as runtime:
            self.assertEqual(Session(runtime, 'supervisor', 'Continue').run()['state'], 'complete')
        self.assertEqual(backend.attempts, 3)
        self.assertTrue(backend.assert_prose)

    def test_unread_page_reaches_next_model_even_when_context_rotates(self):
        (self.work / 'evidence.txt').write_text('x' * 47000 + 'LAST-UNREAD-RESULT')
        class EvidenceModel(ScriptedModel):
            def respond(self, messages, tools, model, effort, role, on_reservation, **kwargs):
                if self.counts[role] == 2:
                    self.seen = 'LAST-UNREAD-RESULT' in json.dumps(messages)
                return super().respond(messages, tools, model, effort, role, on_reservation, **kwargs)
        backend = EvidenceModel({'supervisor': [('observe', {}), ('read_evidence',
            {'path': 'evidence.txt', 'offset': 0, 'page_bytes': 48000}), ('finish', finish('verified'))]})
        with Runtime(self.root / 'state', self.work, 'Fixture contract', backend,
                     context_target_bytes=3000, verify=lambda: {'verified': True}) as runtime:
            session = Session(runtime, 'supervisor', 'Read evidence')
            self.assertEqual(session.run()['state'], 'complete')
            self.assertGreater(session.state['segment'], 0)
        self.assertTrue(backend.seen)

    def test_incomplete_reasoning_gets_more_output_without_false_completion(self):
        class Truncated(ScriptedModel):
            def __init__(self):
                super().__init__({'supervisor': [('finish', finish('verified'))]})
                self.truncated = False
            def respond(self, messages, tools, model, effort, role, on_reservation, **kwargs):
                if not self.truncated:
                    self.truncated = True
                    return {'items': [], 'receipt': {'status': 'incomplete', 'incomplete_reason': 'max_output_tokens', 'max_output_tokens': 25000}}
                self.allowance = kwargs['output_tokens']
                return super().respond(messages, tools, model, effort, role, on_reservation, **kwargs)
        backend = Truncated()
        with Runtime(self.root / 'state', self.work, 'Fixture contract', backend, verify=lambda: {'verified': True}) as runtime:
            self.assertEqual(Session(runtime, 'supervisor', 'Continue after truncation').run()['state'], 'complete')
        self.assertEqual(backend.allowance, 50000)

    def test_explicit_job_environment_and_error_detail(self):
        jobs = Jobs(self.root / 'jobs', environment={'FIXTURE_STORAGE_TOKEN': 'grant'})
        command = shell_python("import os,pathlib; pathlib.Path('env-check').write_text(str('FIXTURE_STORAGE_TOKEN' in os.environ))")
        started = jobs.start('trusted', 'supervisor', command, self.work, 'fixture')
        self.assertEqual(wait_job(jobs, started['job_id'])['state'], 'completed')
        self.assertEqual((self.work / 'env-check').read_text(), 'True')
        self.assertNotIn('grant', (jobs.path(started['job_id']) / 'spec.json').read_text())
        child = jobs.start('child', 'repair', command, self.work, 'fixture', supervisor=False)
        self.assertEqual(wait_job(jobs, child['job_id'])['state'], 'completed')
        self.assertEqual((self.work / 'env-check').read_text(), 'False')
        failed = jobs.start('missing-dir', 'supervisor', 'true', self.work / 'nonexistent', 'fixture')
        self.assertEqual(failed['state'], 'failed')
        self.assertIn('nonexistent', failed['result']['error'])

    def test_received_reply_survives_restart_without_second_inference(self):
        state = self.root / 'state'
        backend = ScriptedModel({})
        with Runtime(state, self.work, 'Fixture contract', backend,
                     verify=lambda: {'verified': True}) as runtime:
            session = Session(runtime, 'supervisor', 'Retain response')
            response_path = session.directory / 'received' / 'interrupted.json'
            write(response_path, {'items': [{'type': 'function_call', 'name': 'finish',
                   'call_id': 'saved-reply', 'arguments': json.dumps(finish('verified'))}],
                   'receipt': {'reservation': 'retained', 'accounting_state': 'pending'}})
            session.state['request_in_flight'] = {'reservation': 'retained', 'response_path': str(response_path)}
            session.save()
        with Runtime(state, self.work, 'Fixture contract', backend,
                     verify=lambda: {'verified': True}) as runtime:
            session = Session(runtime, 'supervisor', 'Retain response')
            self.assertEqual(session.resume()['state'], 'complete')
            self.assertEqual(sum(backend.counts.values()), 0)
            self.assertEqual(session.state['model_calls'], 1)

    def test_verified_product_not_blocked_by_historical_unknown_job(self):
        backend = ScriptedModel({'supervisor': [('finish', finish('verified actual fixture'))]})
        with Runtime(self.root / 'state', self.work, 'Fixture contract', backend,
                     verify=lambda: {'verified': True}) as runtime:
            unknown = runtime.jobs.path(key('historical-job'))
            write(unknown / 'spec.json', {'job_id': unknown.name, 'owner': 'supervisor',
                'command': 'true', 'cwd': str(self.work), 'purpose': 'historical', 'created_utc': 'fixture'})
            (unknown / 'claim').touch()
            state = Session(runtime, 'supervisor', 'Verify').run()
            self.assertEqual(state['state'], 'complete')
            self.assertEqual(state['result']['unresolved_local_receipts'], [unknown.name])
            self.assertEqual(runtime.jobs.status(unknown.name)['state'], 'outcome_unknown')

    def test_no_verifier_cannot_claim_supervisor_completion(self):
        backend = ScriptedModel({'supervisor': [('finish', finish('claim')), ('finish', finish('no verifier installed', outcome='blocked'))]})
        with Runtime(self.root / 'state', self.work, 'Fixture contract', backend) as runtime:
            session = Session(runtime, 'supervisor', 'Do work')
            result = session.run()
            self.assertEqual(result['state'], 'blocked')
            first = read(session.directory / 'calls' / (key('supervisor-0') + '.json'))
            self.assertEqual(json.loads(first['output'])['state'], 'not_complete')

    def test_owner_pause_and_new_directive_at_safe_boundary(self):
        control = {'action': 'pause', 'directions': {'instruction': 'old'}}
        backend = ScriptedModel({'supervisor': [('finish', finish('verified'))]})
        with Runtime(self.root / 'state', self.work, 'Fixture contract', backend,
                     owner_action=lambda: control['action'], owner_directions=lambda: control['directions'],
                     verify=lambda: {'verified': True}) as runtime:
            session = Session(runtime, 'supervisor', 'Respect owner')
            with ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(session.run)
                time.sleep(.25)
                self.assertEqual(sum(backend.counts.values()), 0)
                control['directions'] = {'instruction': 'new'}
                control['action'] = 'run'
                result = future.result(timeout=5)
            self.assertEqual(result['state'], 'complete')
            self.assertEqual(json.loads(result['messages'][1]['content'])['current_owner_directions'], {'instruction': 'new'})

    def test_owner_stop_reaches_local_job_during_model_request(self):
        control = {'action': 'run'}
        entered, release = threading.Event(), threading.Event()
        class SlowModel(ScriptedModel):
            def respond(self, messages, tools, model, effort, role, on_reservation, **kwargs):
                if self.counts[role] == 1:
                    entered.set()
                    if not release.wait(10):
                        raise AssertionError('test did not release the simulated model')
                return super().respond(messages, tools, model, effort, role, on_reservation, **kwargs)
        backend = SlowModel({'supervisor': [
            ('start_local', {'command': shell_python('import time; time.sleep(60)'), 'purpose': 'long fixture'}),
            ('observe', {})]})
        with Runtime(self.root / 'state', self.work, 'Fixture contract', backend,
                     owner_action=lambda: control['action']) as runtime:
            session = Session(runtime, 'supervisor', 'Respect explicit stop')
            with ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(session.run)
                try:
                    self.assertTrue(entered.wait(5))
                    identity = key('supervisor:supervisor-0')
                    deadline = time.monotonic() + 5
                    while not (runtime.jobs.path(identity) / 'child.json').exists() and time.monotonic() < deadline:
                        time.sleep(.05)
                    control['action'] = 'stop'
                    cancelled = wait_job(runtime.jobs, identity)
                    self.assertEqual(cancelled['state'], 'cancelled')
                    self.assertFalse(future.done())
                finally:
                    release.set()
                self.assertEqual(future.result(timeout=5)['state'], 'stopped')
        self.assertEqual(backend.counts['supervisor'], 2)

    def test_model_switch_keeps_old_reasoning_in_archive_not_new_prompt(self):
        backend = ScriptedModel({'supervisor': [('select_model', {'model': 'fixture-strong', 'effort': 'medium', 'reason': 'concrete escalation'}),
                                                ('finish', finish('verified'))]})
        with Runtime(self.root / 'state', self.work, 'Fixture contract', backend,
                     verify=lambda: {'verified': True}) as runtime:
            session = Session(runtime, 'supervisor', 'Route change')
            result = session.run()
            self.assertEqual(result['state'], 'complete')
            self.assertEqual(result['model'], 'fixture-strong')
            self.assertEqual(result['segment'], 1)
            self.assertFalse(any(x.get('id') == 'offline-reasoning-supervisor-0' for x in result['messages']))
            archived = read(next((session.directory / 'segments').glob('*.json')))['messages']
            self.assertTrue(any(x.get('id') == 'offline-reasoning-supervisor-0' for x in archived))

    def test_child_resume_preserves_workspace_and_does_not_replay_intent(self):
        backend = ScriptedModel({'repair': [('finish', finish('missing evidence', outcome='blocked')),
                                            ('finish', finish('new evidence incorporated'))]})
        with Runtime(self.root / 'state', self.work, 'Fixture contract', backend) as runtime:
            assigned = runtime.delegate('first-assignment', 'Repair fixture reader', [])
            identity = assigned['identity']
            initial = runtime.repair_futures[identity].result(timeout=5)
            self.assertEqual(initial['state'], 'blocked')
            retained = Path(assigned['workspace']) / 'partial.py'
            retained.write_text('existing repair')
            resumed = runtime.resume_repair('resume-call', identity, 'Evidence is now available')
            self.assertEqual(resumed['state'], 'resumed')
            result = runtime.repair_futures[identity].result(timeout=5)
            self.assertEqual(result['state'], 'complete')
            self.assertEqual(retained.read_text(), 'existing repair')
            runtime.resume_repair('resume-call', identity, 'Evidence is now available')
            self.assertEqual(backend.counts['repair'], 2)
            self.assertEqual(len(list((Path(assigned['result_path']).parent / 'resumes').glob('*.json'))), 1)

    def test_observation_error_is_not_a_context_failure(self):
        def unavailable():
            raise sqlite3.OperationalError('database is locked')
        backend = ScriptedModel({'supervisor': [('finish', finish('known limitation', outcome='blocked'))]})
        with Runtime(self.root / 'state', self.work, 'Fixture contract', backend, observe_project=unavailable) as runtime:
            session = Session(runtime, 'supervisor', 'Do work')
            self.assertEqual(session.run()['state'], 'blocked')
            self.assertIn('observation_issue', runtime.observe()['project'])


class RetainedProbeTests(unittest.TestCase):
    def test_read_only_metadata_and_existing_ledger_identity(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            state = root / 'state'
            task = state / 'parquet-master' / 'same-task'
            work = root / 'volume' / 'parquet-master' / 'same-task'
            (work / 'inputs').mkdir(parents=True)
            write(state / 'parquet-master/latest.json', {'task_mode': 'parquet-master', 'run_id': 'same-run',
                'task_key': 'same-task', 'budget_epoch': EPOCH, 'input_revision': FROZEN_REVISION,
                'task_directory': str(task), 'work_directory': str(work), 'snapshot': 'first-2025-12',
                'state': 'failed', 'file_coverage': {'completed_percent': 66.2}})
            write(task / 'repair-agents/tasks.json', {'tasks': {'a': {'task_id': 'a', 'activity': 'reader repair', 'state': 'ready', 'result': {'summary': 'retained'}}}})
            ledger = state / 'parquet-master/accounting' / EPOCH / 'spending.sqlite3'
            ledger.parent.mkdir(parents=True)
            with closing(sqlite3.connect(ledger)) as db, db:
                db.execute('CREATE TABLE requests(run_id TEXT,charge_usd REAL,state TEXT,reservation_usd REAL)')
                db.executemany('INSERT INTO requests VALUES(?,?,?,?)', [('old-run', 58.53, 'complete', 0), ('same-run', 16.72, 'complete', 0), ('same-run', 0, 'pending', .39), ('same-run', 0, 'uncertain', .17)])
            catalog = work / 'inputs/catalog.sqlite3'
            with closing(sqlite3.connect(catalog)) as db, db:
                db.execute('CREATE TABLE completed_catalogs(catalog TEXT, fingerprint TEXT,records INTEGER)')
                db.execute("INSERT INTO completed_catalogs VALUES('assets','fixture',3)")
            journal = work / 'parallel_batches.sqlite3'
            with closing(sqlite3.connect(journal)) as db, db:
                db.execute('CREATE TABLE jobs(family TEXT, task_id TEXT, state TEXT, payload TEXT)')
                db.executemany('INSERT INTO jobs VALUES(?,?,?,?)', [('row-1', 'a', 'validated', '{}'),
                    ('row-1-old', 'a', 'failed', '{}'), ('row-2', 'b', 'held', '{"hold_kind":"resource"}'),
                    ('row-3-private-pilot', 'c', 'validated', '{}')])
            before = {p: p.read_bytes() for p in (ledger, catalog, journal)}
            result = inspect_existing(state)
            self.assertEqual(result['run_id'], 'same-run')
            self.assertAlmostEqual(result['spending']['project_usd'], 75.25)
            self.assertAlmostEqual(result['spending']['run_pending_reservations_usd'], .39)
            self.assertEqual(result['spending']['request_states']['uncertain']['count'], 1)
            self.assertEqual(result['canonical_journal_counts'], {'complete': 1, 'pending': 1})
            self.assertEqual(result['repairs']['ready_sample'][0]['task_id'], 'a')
            self.assertEqual({p: p.read_bytes() for p in before}, before)
            self.assertEqual(result['live_process_state'], 'not established by this probe')


class AccountingTests(unittest.TestCase):
    def test_shared_gateway_reserves_and_settles_on_one_accounting_thread(self):
        # Fixture only. Deliberately thread-affine SQLite checks that calls
        # from two agent threads use the original ledger's owning thread.
        class Ledger:
            def __init__(self):
                self.db = sqlite3.connect(':memory:')
                self.db.execute('CREATE TABLE r(id INTEGER PRIMARY KEY, reserved REAL, charged REAL)')
            def check_available(self):
                pass
            def start_request(self, model, role, reservation_usd):
                total = self.db.execute('SELECT COALESCE(SUM(reserved+charged),0) FROM r').fetchone()[0]
                if total + reservation_usd > 1:
                    raise ValueError('fixture cap')
                return self.db.execute('INSERT INTO r(reserved,charged) VALUES(?,0)', (reservation_usd,)).lastrowid
            def finish_request(self, identifier, usage, response_id):
                self.db.execute('UPDATE r SET charged=?,reserved=0 WHERE id=?', (usage['cost'], identifier))
                return usage['cost']
            def totals(self):
                return self.db.execute('SELECT COALESCE(SUM(charged),0),COALESCE(SUM(reserved),0) FROM r').fetchone()
            def close(self):
                self.db.close()
        gateway = LedgerGateway(Ledger, lambda model, usage: .6, budget_exceeded=ValueError)
        try:
            def reserve():
                try:
                    return gateway.reserve('sol', 'fixture', 1, 1)
                except BudgetUnavailable:
                    return None
            with ThreadPoolExecutor(max_workers=2) as executor:
                reservations = list(executor.map(lambda _: reserve(), range(2)))
            self.assertEqual(sum(x is not None for x in reservations), 1)
            identifier = next(x for x in reservations if x is not None)
            self.assertEqual(gateway.settle(identifier, {'cost': .25}, 'fixture'), .25)
            self.assertEqual(gateway.totals(), (.25, 0))
        finally:
            gateway.close()

    def test_backend_known_rejection_and_uncertain_transport_use_distinct_accounting(self):
        class Accounting:
            def __init__(self): self.events = []
            def reserve(self, *args): self.events.append('reserve'); return 'id'
            def reject(self, identity): self.events.append('reject')
            def uncertain(self, identity): self.events.append('uncertain')
        class Client:
            def __init__(self, error): self.error = error; self.responses = self
            def with_options(self, **kwargs): return self
            def create(self, **kwargs): raise self.error
        class Rejected(Exception):
            status_code = 400
            code = 'context_length_exceeded'
        for error, expected, event in ((Rejected(), ContextTooLarge, 'reject'), (OSError('network'), RequestUncertain, 'uncertain')):
            accounting = Accounting()
            backend = ResponsesBackend(accounting, client=Client(error))
            with self.assertRaises(expected):
                backend.respond([], [], 'sol', 'low', 'supervisor', lambda value: None)
            self.assertEqual(accounting.events, ['reserve', event])

    def test_transport_recovery_reserves_each_attempt_and_reconciles_received_reply(self):
        class Limit(Exception): pass
        class Ledger:
            def __init__(self): self.rows = {}; self.once = True
            def check_available(self): pass
            def start_request(self, model, role, reservation_usd):
                total = sum(r['charge_usd'] + r['reserved'] for r in self.rows.values())
                if total + reservation_usd > .9 + 1e-10:
                    raise Limit('fixture allowance exhausted')
                identifier = len(self.rows) + 1
                self.rows[identifier] = {'state': 'pending', 'reserved': reservation_usd, 'charge_usd': 0}
                return identifier
            def reject_request(self, identifier): self.rows[identifier].update(state='rejected', reserved=0)
            def finish_request(self, identifier, usage, response_id):
                row = self.rows[identifier]
                if row['state'] != 'pending': raise AssertionError('Double settlement')
                if self.once:
                    self.once = False
                    raise OSError('temporary accounting write fault')
                row.update(state='complete', reserved=0, charge_usd=.1, response_id=response_id)
                return .1
            def totals(self):
                return {'charged': sum(r['charge_usd'] for r in self.rows.values()),
                        'reserved': sum(r['reserved'] for r in self.rows.values())}
        class RateLimit(Exception):
            status_code=429
            code='rate_limit_exceeded'
        class Item:
            def __init__(self, value): self.value = value
            def model_dump(self, **kwargs): return self.value
        class Client:
            def __init__(self): self.responses = self; self.calls = 0
            def with_options(self, **kwargs): return self
            def create(self, **kwargs):
                self.calls += 1
                if self.calls == 1: raise OSError('network interrupted')
                if self.calls == 2: raise RateLimit('fixture throttling')
                return SimpleNamespace(id='response-3', status='completed', incomplete_details=None,
                    usage=Item({'input_tokens': 12, 'output_tokens': 6}),
                    output=[Item({'type': 'function_call', 'call_id': 'done', 'name': 'finish',
                                  'arguments': json.dumps(finish('verified'))})])
        gateway = LedgerGateway(Ledger, lambda model, usage: .3, budget_exceeded=Limit,
            lookup_request=lambda ledger, identity: dict(ledger.rows[identity]))
        client = Client()
        try:
            backend = ResponsesBackend(gateway, client=client)
            with tempfile.TemporaryDirectory() as root:
                root = Path(root)
                with Runtime(root / 'state', root / 'work', 'Fixture contract', backend,
                             retry_delay=.01, verify=lambda: {'verified': True}) as runtime:
                    session = Session(runtime, 'supervisor', 'Continue despite faults')
                    self.assertEqual(session.run()['state'], 'complete')
                    self.assertEqual(client.calls, 3)
                    self.assertAlmostEqual(gateway.totals()['reserved'], .3)
                    session.reconcile_received_usage()
                    session.reconcile_received_usage()
                    self.assertAlmostEqual(gateway.totals()['reserved'], .3)
                    self.assertAlmostEqual(gateway.totals()['charged'], .1)
                    self.assertEqual(client.calls, 3)
                    self.assertEqual(len(list((session.directory / 'request-issues').glob('*.json'))), 2)
            gateway.reserve('sol', 'supervisor', 1, 1)
            with self.assertRaises(BudgetUnavailable): gateway.reserve('sol', 'supervisor', 1, 1)
        finally:
            gateway.close()



if __name__ == '__main__':
    unittest.main()
