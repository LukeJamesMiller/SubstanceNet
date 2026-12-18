"""Exercise the installed budget ledger and a local response transport."""
from pathlib import Path
from types import SimpleNamespace
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from next_agent.models import BudgetUnavailable, ContextUnaffordable, LedgerGateway, ResponsesBackend
from next_agent.agent import Runtime, Session
from substancenet_budget import BudgetLedger, BudgetExceeded, estimate_usage_cost

ASTRA = 'gpt-6.2-astra'
SOL = 'gpt-6.2-sol'


class ReservationSizing(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.db = self.root / 'ledger.sqlite3'
        self.sent, self.approved = [], []
        self.bound = 69018

    def make(self, pending=2.712845, run=210., project=270., charges=False):
        def ledger(name='current'):
            return BudgetLedger(self.db, 'private', name, run, project)
        if charges:
            for name,output in [('other',5853050),('current',20318630)]:
                l=ledger(name)
                key=l.start_request(SOL,'repair',reservation_usd=output/100000)
                l.finish_request(key,{'input_tokens':0,'output_tokens':output},'bill-'+name)
                l.close()
        if pending != 0:
            l=ledger()
            self.old=l.start_request(ASTRA,'supervisor',reservation_usd=pending)
            l.close()
        self.g=LedgerGateway(ledger,estimate_usage_cost,budget_exceeded=BudgetExceeded)
        self.addCleanup(self.g.close)
        client=SimpleNamespace(responses=SimpleNamespace(create=self.create),with_options=lambda **k:client)
        self.backend=ResponsesBackend(self.g,client=client,input_token_bound=lambda *a:self.bound)

    def create(self, **args):
        with sqlite3.connect(self.db) as db:
            reserved=db.execute("SELECT reservation_usd FROM requests WHERE state='pending' ORDER BY rowid DESC LIMIT 1").fetchone()[0]
        tokens=args['max_output_tokens']
        self.sent.append((tokens,reserved))
        self.assertEqual(reserved, estimate_usage_cost(args['model'],dict(input_tokens=self.bound,output_tokens=tokens)))
        self.control='stop'
        return SimpleNamespace(id='response',status='completed',output=[],
            usage=SimpleNamespace(model_dump=lambda **kw:dict(input_tokens=1000,output_tokens=10)))

    def submit(self, **kw):
        return self.backend.respond([],[],ASTRA,'low','supervisor',self.approved.append,**kw)['receipt']

    def test_exact_logged_case(self):
        self.make(charges=True)
        with self.assertRaisesRegex(BudgetUnavailable, '2.712845 plus new reservation .2.380360'):
            self.g.reserve(ASTRA,'supervisor',self.bound,25000)
        before=self.g.totals()
        self.assertAlmostEqual(before['remaining_usd'],4.100855)
        receipt=self.submit()
        self.assertEqual(self.sent,[(22669,2.28712)])
        self.assertEqual(len(self.approved),1)
        self.assertEqual(receipt['max_output_tokens'],22669)
        self.assertEqual(receipt['requested_max_output_tokens'],25000)
        self.assertEqual(receipt['input_token_count'],self.bound)
        self.assertEqual(receipt['accounting_state'],'settled')
        after=self.g.totals()
        self.assertEqual(after['unreconciled_exposure_usd'],2.712845)
        self.assertAlmostEqual(before['remaining_usd']-after['remaining_usd'],receipt['cost'])
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute('SELECT state,reservation_usd FROM requests WHERE request_id=?',(self.old,)).fetchone(),('pending',2.712845))
            self.assertEqual(db.execute('SELECT COUNT(*) FROM requests').fetchone()[0],4)

    def test_no_new_reservation_for_unpriced_exposure(self):
        self.make(None)
        with self.assertRaisesRegex(BudgetUnavailable,'Unknown or invalid'):
            self.submit()
        self.assertFalse(self.sent or self.approved)

    def test_active_project_limit(self):
        self.make(0,project=2.01)
        self.submit()
        self.assertEqual(self.sent,[(15741,2.01)])

    def test_active_run_limit(self):
        self.make(0,run=2.01)
        self.submit()
        self.assertEqual(self.sent,[(15741,2.01)])

    def test_respect_owner_smaller_request(self):
        self.make()
        receipt=self.submit(output_tokens=10000)
        self.assertEqual(receipt['max_output_tokens'],10000)

    def test_no_exposure_keeps_full_request_over_five(self):
        self.make(0)
        self.bound=300000
        self.submit()
        self.assertEqual(self.sent,[(25000,13.5)])

    def test_input_too_costly_no_submission(self):
        self.make(4.75)
        with self.assertRaises(ContextUnaffordable):
            self.submit()
        self.assertFalse(self.sent or self.approved)

    def test_accounting_race_no_submission(self):
        self.make()
        reserve=self.g.reserve
        def admit(*args):
            if args[-1] < 25000:
                raise BudgetUnavailable('another request was admitted')
            return reserve(*args)
        with patch.object(self.g,'reserve',side_effect=admit) as call:
            with self.assertRaisesRegex(BudgetUnavailable,'another request'):
                self.submit()
            self.assertEqual(call.call_count,2)
        self.assertFalse(self.sent or self.approved)

    def test_stale_context_gets_one_rotation(self):
        self.make()
        self.control='run'
        def count(messages,*args):
            self.bound=200000 if len(messages)>2 else 69018
            return self.bound
        self.backend.input_token_bound=count
        with Runtime(self.root/'state',self.root/'workspace','Retain charges.',self.backend,
                     owner_action=lambda:self.control) as runtime:
            session=Session(runtime,'supervisor','Finish.',model=ASTRA)
            session.state['messages'].append({'role':'user','content':'Previous result.'})
            session.state['segment_calls']=1
            result=session.run()
            self.assertEqual((result['state'],result['segment'],result['model_calls']),('stopped',1,1))
            self.assertEqual(self.sent,[(22669,2.28712)])

if __name__=='__main__':
    unittest.main()
