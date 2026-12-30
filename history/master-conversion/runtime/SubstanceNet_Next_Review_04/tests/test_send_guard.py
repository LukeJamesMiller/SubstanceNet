"""Offline submission-boundary tests with the real session, gateway and SQLite ledger."""
import json
from pathlib import Path
import sqlite3
import tempfile
from types import SimpleNamespace
import unittest

from next_agent.agent import Runtime, Session
from next_agent.models import LedgerGateway, ResponsesBackend
from next_agent.state import read
from substancenet_budget import BudgetExceeded, BudgetLedger, estimate_usage_cost


class SubmissionControls(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.db = root / 'charges.sqlite3'
        self.gateway = LedgerGateway(lambda: BudgetLedger(self.db, 'fixture', 'same-run', 10, 20),
                                     estimate_usage_cost, budget_exceeded=BudgetExceeded)
        self.addCleanup(self.gateway.close)
        self.action = 'run'
        self.directions = {'revision': 'first'}
        self.counts, self.sends = 0, []
        self.before_count_returns = self.before_options_return = lambda: None
        client = SimpleNamespace(responses=SimpleNamespace(
            input_tokens=SimpleNamespace(count=self.count), create=self.create),
            with_options=self.configure)
        self.runtime = Runtime(root / 'state', root / 'workspace', 'offline fixture',
                               ResponsesBackend(self.gateway, client=client), retry_delay=0,
                               owner_action=self.owner_action, owner_directions=lambda: dict(self.directions))
        self.addCleanup(self.runtime.repairs.shutdown)

    def owner_action(self):
        action = self.action
        if action == 'pause':
            self.action = 'run'  # Only the next poll may resume.
        return action

    def count(self, **kwargs):
        self.counts += 1
        if self.counts == 1:
            self.before_count_returns()
        return SimpleNamespace(input_tokens=1000)

    def configure(self, **kwargs):
        self.before_options_return()
        return self.runtime.backend.client

    def create(self, **kwargs):
        self.sends.append((self.action, json.loads(kwargs['input'][1]['content'])['current_owner_directions']))
        self.action = 'stop'  # An in-flight response must still settle.
        return SimpleNamespace(id='fixture-reply', status='completed', output=[],
                               usage=SimpleNamespace(model_dump=lambda **kw: {'input_tokens': 1000, 'output_tokens': 1}))

    def ledger_states(self):
        with sqlite3.connect(self.db) as db:
            return [row[0] for row in db.execute('SELECT state FROM requests ORDER BY rowid')]

    def test_stop_before_count_is_free(self):
        self.action = 'stop'
        result = Session(self.runtime, 'supervisor', 'fixture').run()
        self.assertEqual((result['state'], self.counts, self.sends, self.ledger_states()), ('stopped', 0, [], []))

    def test_stop_during_count_preserves_other_exposure_and_same_session(self):
        old = self.gateway.reserve('gpt-6.2-sol', 'repair', 15825, 25000)
        self.gateway.uncertain(old)
        before = self.gateway.totals()
        self.before_count_returns = lambda: setattr(self, 'action', 'stop')
        session = Session(self.runtime, 'supervisor', 'fixture')
        self.assertEqual(session.run()['state'], 'stopped')
        self.assertEqual(self.sends, [])
        self.assertEqual(self.ledger_states(), ['pending', 'rejected'])
        self.assertEqual(self.gateway.totals(), before)
        saved = read(session.path)
        self.assertNotIn('request_in_flight', saved)
        self.assertEqual(saved['model_calls'], 0)
        self.action = 'run'
        resumed = Session(self.runtime, 'supervisor', 'fixture').resume()
        self.assertEqual(resumed['model_calls'], 1)
        self.assertEqual(self.ledger_states(), ['pending', 'rejected', 'completed'])
        self.assertEqual(self.gateway.totals()['run_reserved_usd'], before['run_reserved_usd'])

    def test_engineering_stop_during_client_preparation(self):
        self.before_options_return = lambda: setattr(self, 'action', 'stop')
        result = Session(self.runtime, 'repair-one', 'fixture', role='repair').run()
        self.assertEqual((result['state'], result['model_calls'], self.sends), ('stopped', 0, []))
        self.assertEqual(self.ledger_states(), ['rejected'])

    def test_pause_requires_new_admission_then_inflight_result_settles(self):
        self.before_count_returns = lambda: setattr(self, 'action', 'pause')
        result = Session(self.runtime, 'supervisor', 'fixture').run()
        self.assertEqual(self.sends, [('run', self.directions)])
        self.assertEqual(self.ledger_states(), ['rejected', 'completed'])
        self.assertEqual((self.counts, result['model_calls']), (2, 1))
        self.assertEqual(result['last_request_receipt']['accounting_state'], 'settled')
        self.assertEqual(self.gateway.totals()['run_reserved_usd'], 0)

    def test_directions_changed_during_count_refresh_context_before_sending(self):
        self.before_count_returns = lambda: self.directions.update(revision='revised')
        Session(self.runtime, 'supervisor', 'fixture').run()
        self.assertEqual(self.sends, [('run', {'revision': 'revised'})])
        self.assertEqual(self.ledger_states(), ['rejected', 'completed'])
