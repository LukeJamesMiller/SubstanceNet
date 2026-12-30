"""Regression for the live Review 04 premature supervisor return.

Use real Session and Service lifecycle code with scripted API replies and a
local independent conversion fixture. No paid requests or production writes.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import threading
import time
import unittest

from next_agent.agent import Runtime, Session
from next_agent.demo import ScriptedModel, finish, shell_python
from next_agent.models import BudgetUnavailable
from next_agent.problem_policy import ProblemPolicy
from next_agent.supervisor import Service, supervise
from next_agent.state import key, write


class LocalClock(threading.Event):
    """Accelerate only the controller's local waits. Keep its event checks intact."""
    def __init__(self):
        super().__init__()
        self.cycles = 0

    def wait(self, timeout=None):
        self.cycles += 1
        return super().wait(min(timeout, .03) if timeout is not None else timeout)


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.work = self.root / 'work'
        self.work.mkdir()
        self.waiting = threading.Event()
        self.logs = []
        self.service = Service.__new__(Service)
        self.service.state = self.root / 'state'
        self.service.mutex = threading.RLock()
        self.service.settings = {'action': 'run', 'budget_usd': 100., 'project_budget_usd': 200.}
        self.service.directions = {'revision': 'original'}
        self.service.stop = threading.Event()
        self.service.done = LocalClock()
        self.service.work = self.work
        self.service.directory = self.root / 'session-state'
        self.service.task = self.root / 'task'
        self.service.observed_failure_groups = set()
        self.service.safe = str
        self.service.gateway = None  # No live provider or ledger access in this fixture.
        self.service.problem_policy = ProblemPolicy(self.service)
        self.service.deadline = None
        self.service.conversion = None
        self.service.conversion_call = self.root / 'conversion.json'
        self.service.agent = None
        self.service.model_state = 'starting'
        self.service.last_issue = ''
        self.service.compact_project = lambda: {'conversion_active': self.service.active_conversion(),
            'retained_work': str(self.work), 'legacy_repairs': {'counts': {'ready': 22}}}
        def log(event, **fields):
            self.logs.append((event, fields))
            if event == 'supervisor_waiting': self.waiting.set()
        self.service.log = log
        self.pool = ThreadPoolExecutor(max_workers=2)
        # A broken wakeup must fail a test rather than leave an infinite wait.
        self.watchdog = threading.Timer(18, self.service.stop.set)
        self.watchdog.start()

    def tearDown(self):
        self.watchdog.cancel()
        self.waiting.set()
        self.service.stop.set()
        self.service.done.set()
        self.pool.shutdown(wait=True)
        self.tmp.cleanup()
        self.assertFalse([item for item in self.logs if item[0] == 'problem_observation_pending'])

    def runtime(self, backend, verify=None):
        return Runtime(self.root / 'session-state', self.work, 'Fixture contract', backend,
            observe_project=self.service.compact_project, problem_service=self.service.problem_policy,
            owner_action=lambda: self.service.current()['action'], verify=verify,
            owner_directions=lambda: self.service.directions, domain_tools=[
                # Use the actual local wait tool, not a simulated API response.
                next(item for item in self.service.domain_tools() if item[0]['name']=='wait_for_work')])

    def test_blocked_while_conversion_active_wakes_after_real_completion(self):
        output = self.work / 'converted.txt'
        replies = [('finish', finish('Assembler requires conversion to finish.', outcome='blocked')),
                   ('finish', finish('No other useful decision now.', outcome='blocked')),
                   ('finish', finish('Conversion result inspected and verified.'))]
        backend = ScriptedModel({'supervisor': replies})
        def conversion():
            self.assertTrue(self.waiting.wait(5))
            # Ensure the supervisor actually waits, rather than re-polling the
            # model repeatedly while the same independent job is running.
            time.sleep(.3)
            self.assertEqual(backend.counts['supervisor'], 2)
            output.write_text('retained native values')
            return {'returncode': 0}
        self.service.conversion = self.pool.submit(conversion)
        with self.runtime(backend, lambda: {'verified': output.exists()}) as agent:
            self.service.agent = agent
            session = Session(agent, 'supervisor', 'Finish existing data')
            self.assertEqual(supervise(self.service, session), 0)
            self.assertEqual(session.state['state'], 'complete')
        self.service.conversion.result(timeout=2)
        self.assertTrue(output.is_file())
        self.assertEqual(backend.counts['supervisor'], 3)
        self.assertTrue(any(event == 'supervisor_continuing' for event, _ in self.logs))

    def test_premature_block_can_continue_independent_engineering(self):
        problem = self.service.problem_policy.register('fixture-reader', 'Unsupported layout', ['table-a'])
        child = 'repair-' + key('supervisor:supervisor-1')
        reader = self.root / 'session-state' / 'sessions' / child / 'workspace' / 'reader.py'
        integrated = self.work / 'reader-applied.txt'
        independent = self.work / 'independent.txt'
        code = 'from pathlib import Path\nPath(' + repr(str(integrated)) + ').write_text(\'corrected\')\n'
        backend = ScriptedModel({'supervisor': [
            ('finish', finish('Assembly is busy', outcome='blocked')),
            ('delegate', {'assignment':'Repair an independent reader', 'evidence': [], 'model':None, 'effort':None,
                          'problem_id': problem, 'fix_id':None}),
            ('wait', {'identity':child, 'seconds':10}),
            ('start_local', {'command':shell_python(f"import runpy; runpy.run_path({str(reader)!r})"), 'purpose':'Integrate child reader',
                             'problem_id':problem, 'fix_id':None}),
            ('wait', {'identity':key('supervisor:supervisor-3'), 'seconds':10}),
            ('review_repair', {'identity':child, 'disposition':'integrated', 'note':'Reader executed successfully', 'evidence':[str(integrated)]}),
            ('wait_for_work', {'after_revision':None}),
            ('finish', finish('Reader integrated and converted'))],
            'repair':[
                ('start_local', {'command':shell_python(f"from pathlib import Path; Path('reader.py').write_text({code!r})"), 'purpose':'Write corrected reader in child workspace'}),
                ('wait', {'identity':key(child + ':repair-0'), 'seconds':10}),
                ('finish', finish('Reader correction returned', [str(reader)]))]})
        def convert():
            until = time.monotonic() + 10
            while not integrated.exists() and time.monotonic() < until:
                time.sleep(.05)
            if integrated.exists():
                independent.write_text('independent result retained')
        self.service.conversion = self.pool.submit(convert)
        with self.runtime(backend, lambda: {'verified':integrated.exists() and independent.exists()}) as agent:
            self.service.agent = agent
            session = Session(agent, 'supervisor', 'Finish existing data')
            self.assertEqual(supervise(self.service, session), 0)
            self.assertEqual(len(agent.repair_futures), 1)
        self.assertEqual(integrated.read_text(), 'corrected')
        self.assertEqual(independent.read_text(), 'independent result retained')
        self.assertEqual(backend.counts['repair'], 3)
        record = self.service.problem_policy.book.get(problem)
        self.assertEqual(record['failures'], 0)
        self.assertEqual(record['attempts'][0]['links']['child'], child)

    def test_failure_group_events_ignore_offsets_and_resource_deferrals(self):
        self.service.conversion = self.pool.submit(lambda: self.waiting.wait(5))
        initial = {'issues':[{'family':'row-43','task_id':'one','state':'failed','message':'UnicodeDecodeError at position 123'}]}
        write(self.work/'progress.json', initial)
        baseline = self.service.work_events()
        write(self.work/'progress.json', {'issues':[{'family':'row-43','task_id':'two','state':'failed','message':'UnicodeDecodeError at position 456'},
            {'family':'row-40','state':'held','message':'Resource admission: insufficient disk'}]})
        self.assertEqual(self.service.work_events()['revision'], baseline['revision'])
        write(self.work/'progress.json', {'issues':[{'family':'row-36','task_id':'three','state':'failed','message':'Unexpected header'}]})
        self.assertNotEqual(self.service.work_events()['revision'], baseline['revision'])
        # The model observed before the new failure appeared. Waiting with that
        # observed revision must return immediately without missing the event.
        self.assertEqual(self.service.wait_for_work(baseline['revision'])['event'], 'changed')
        self.assertTrue(self.service.active_conversion())

    def wait_for_stable_cycles(self, future):
        # Observe at least two complete local polls. A thread that exited
        # prematurely must not appear to have waited for new work.
        target = self.service.done.cycles + 3
        deadline = time.monotonic() + 5
        while self.service.done.cycles < target and time.monotonic() < deadline:
            if future.done():
                self.fail(f'Supervisor exited early with {future.result()}')
            time.sleep(.01)
        self.assertGreaterEqual(self.service.done.cycles, target)
        self.assertFalse(future.done())

    def test_real_blocker_does_not_spin_on_unchanged_evidence(self):
        backend = ScriptedModel({'supervisor': [
            ('finish', finish('External access missing', outcome='blocked')),
            ('finish', finish('Owner question still open', outcome='blocked'))]})
        with self.runtime(backend) as agent:
            self.service.agent = agent
            session = Session(agent, 'supervisor', 'Finish existing data')
            future = self.pool.submit(supervise, self.service, session)
            try:
                self.assertTrue(self.waiting.wait(5))
                self.wait_for_stable_cycles(future)
                self.assertEqual(self.service.model_state, 'waiting_for_owner')
                self.assertEqual(backend.counts['supervisor'], 1)
                self.assertIn('External access', self.service.last_issue)
                # Only a real owner event should wake the session.
                self.waiting.clear()
                with self.service.mutex:
                    self.service.directions = {'revision': 'owner-reply'}
                self.assertTrue(self.waiting.wait(5))
                self.wait_for_stable_cycles(future)
                self.assertEqual(backend.counts['supervisor'], 2)
                self.assertIn('Owner question', self.service.last_issue)
            finally:
                self.service.stop.set()
                self.assertEqual(future.result(timeout=5), 130)
        self.assertEqual(backend.counts['supervisor'], 2)
        self.assertEqual(self.service.model_state, 'stopped')

    def test_budget_exhaustion_waits_for_local_work_without_rebilling(self):
        class Exhausted(ScriptedModel):
            def respond(self, *args, **kwargs):
                self.counts['supervisor'] += 1
                raise BudgetUnavailable('Owner monetary cap reached')
        backend = Exhausted({})
        release = threading.Event()
        def conversion():
            if not release.wait(5):
                raise TimeoutError('Local work was never released')
            return 'retained output'
        self.service.conversion = self.pool.submit(conversion)
        with self.runtime(backend) as agent:
            self.service.agent = agent
            session = Session(agent, 'supervisor', 'Finish existing data')
            future = self.pool.submit(supervise, self.service, session)
            try:
                self.wait_for_stable_cycles(future)
                self.assertEqual(self.service.model_state, 'budget_blocked')
                self.assertEqual(backend.counts['supervisor'], 1)
                self.assertTrue(self.service.active_conversion())
                release.set()
                self.assertEqual(self.service.conversion.result(timeout=3), 'retained output')
                # Completing a local job does not increase the paid allowance.
                self.wait_for_stable_cycles(future)
                self.assertEqual(self.service.model_state, 'budget_blocked')
                self.assertEqual(session.state['state'], 'budget_blocked')
                self.assertEqual(backend.counts['supervisor'], 1)
            finally:
                release.set()
                self.service.stop.set()
                self.assertEqual(future.result(timeout=5), 130)
        self.assertEqual(backend.counts['supervisor'], 1)
        self.assertEqual(self.service.model_state, 'stopped')

    def test_owner_stop_interrupts_local_wait_without_model_call(self):
        backend = ScriptedModel({'supervisor': [
            ('finish', finish('Waiting for conversion', outcome='blocked')),
            ('finish', finish('Waiting for conversion', outcome='blocked'))]})
        def conversion():
            self.waiting.wait(5)
            self.service.stop.set()
        self.service.conversion = self.pool.submit(conversion)
        with self.runtime(backend) as agent:
            self.service.agent = agent
            session = Session(agent, 'supervisor', 'Finish existing data')
            self.assertEqual(supervise(self.service, session), 130)
        self.assertEqual(backend.counts['supervisor'], 2)
        self.assertEqual(self.service.model_state, 'stopped')

if __name__ == '__main__':
    unittest.main()
