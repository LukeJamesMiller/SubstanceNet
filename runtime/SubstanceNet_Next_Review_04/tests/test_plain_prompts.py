"""Exercise the delivered supervisor and engineering prompts without provider requests."""
import json
from pathlib import Path
import tempfile
import unittest

from next_agent.agent import Runtime, Session
from next_agent.demo import ScriptedModel
from next_agent.state import key, read, write
from next_agent.supervisor import ASSIGNMENT, CONTINUATION, operating_contract


class PlainPrompts(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.backend = ScriptedModel({})
        self.directions = {'revision': 'owner-v1', 'current_instructions': 'Work on row 3 only.'}
        self.runtime = Runtime(
            self.root / 'state', self.root / 'repo',
            operating_contract(self.root / 'work', self.root / 'task', self.root / 'repo'),
            self.backend, supervisor_prompt=CONTINUATION,
            owner_directions=lambda: dict(self.directions))
        self.runtime.__enter__()
        self.addCleanup(self.runtime.__exit__, None, None, None)

    def test_roles_use_shared_limits_and_distinct_tools(self):
        supervisor = Session(self.runtime, 'supervisor', ASSIGNMENT)
        worker = Session(self.runtime, 'repair-test', 'Repair the workbook reader.', role='repair')
        for session in (supervisor, worker):
            prompt, context = session.state['messages'][:2]
            self.assertEqual(prompt['role'], 'developer')
            self.assertEqual(json.loads(context['content'])['current_owner_directions'], self.directions)
            for phrase in ('one source family', '15 or more', '5 or fewer', 'five failures',
                           'both spending caps', 'substancenet_master_inspect.py', 'native position'):
                self.assertIn(phrase, prompt['content'])
        self.assertEqual(supervisor.developer_prompt().count(CONTINUATION), 1)
        self.assertIn('format_coverage', supervisor.developer_prompt())
        self.assertIn('inspect_source', supervisor.developer_prompt())
        self.assertIn('resume_conversion', supervisor.developer_prompt())
        self.assertIn('Never edit shared files', worker.developer_prompt())
        self.assertNotIn('start_conversion', worker.developer_prompt())
        self.assertNotIn('format_coverage', worker.developer_prompt())

    def test_resume_keeps_identity_receipts_and_limits(self):
        session = Session(self.runtime, 'supervisor', ASSIGNMENT)
        session.state['messages'][0]['content'] = 'Previous developer instructions'
        session.state.update(model_calls=22, state='stopped')
        session.save()
        restored = Session(self.runtime, 'supervisor', ASSIGNMENT)
        restored.prepare_resume('Continue this run.', reassess_pending=True)
        self.assertEqual(restored.state['assignment'], ASSIGNMENT)
        self.assertEqual(restored.state['model_calls'], 22)
        self.assertEqual(restored.state['segment'], 1)
        self.assertEqual(restored.state['messages'][0]['content'], restored.developer_prompt())
        self.assertEqual(json.dumps(restored.state['messages']).count('## Supervisor actions'), 1)
        prior = read(next((restored.directory / 'segments').glob('*.json')))
        self.assertEqual(prior['messages'][0]['content'], 'Previous developer instructions')
        restored.maybe_rotate()
        self.assertEqual(restored.state['segment'], 1)
        self.assertEqual(self.backend.totals()['scripted_requests'], 0)

    def test_changed_worker_prompt_does_not_replay_old_actions(self):
        worker = Session(self.runtime, 'repair-test', 'Apply a fix.', role='repair')
        worker.state['messages'][0]['content'] = 'Old repair instructions'
        for name in ('existing', 'unsent'):
            call = {'type': 'function_call', 'name': 'start_local', 'call_id': name,
                    'arguments': json.dumps({'command': 'touch unexpected', 'purpose': 'test'})}
            worker.state['messages'].append(call)
            worker.state['pending'].append(call)
        receipt = worker.directory / 'calls' / (key('existing') + '.json')
        write(receipt, {'call_id': 'existing', 'name': 'start_local', 'output': '{"job_id":"original"}'})
        worker.save()
        worker.prepare_resume('Current assignment.')
        self.assertEqual(worker.state['pending'], [])
        self.assertEqual(worker.state['messages'][0]['content'], worker.developer_prompt())
        self.assertEqual(json.loads(read(receipt)['output']), {'job_id': 'original'})
        skipped = read(receipt.with_name(key('unsent') + '.json'))
        self.assertEqual(json.loads(skipped['output'])['state'], 'not_replayed')
        self.assertEqual(self.runtime.jobs.all(), [])
        self.assertEqual(self.backend.totals()['scripted_requests'], 0)


if __name__ == '__main__':
    unittest.main()
