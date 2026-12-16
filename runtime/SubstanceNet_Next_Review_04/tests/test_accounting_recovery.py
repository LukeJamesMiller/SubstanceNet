"""Offline tests against real BudgetLedger and LedgerGateway, no provider calls."""
import tempfile
from pathlib import Path
import sqlite3
import unittest
from substancenet_budget import BudgetLedger, BudgetExceeded, estimate_usage_cost
from next_agent.models import LedgerGateway, BudgetUnavailable
from next_agent.state import write, read

ASTRA='gpt-6.2-astra'; SOL='gpt-6.2-sol'; RUN='20261215T192551Z-parquet-master-118f5e67'

def lookup(ledger, rid):
    with sqlite3.connect(ledger.path) as db:
        db.row_factory=sqlite3.Row
        row=db.execute('SELECT * FROM requests WHERE request_id=?',(rid,)).fetchone()
        return dict(row) if row else None

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/'spending.sqlite3';self.side=Path(self.temp.name)/'uncertain.json'
    def ledger(self, run=RUN, run_cap=100, project_cap=200):
        return BudgetLedger(self.path,'fixture',run,run_cap,project_cap)
    def gateway(self, price=.3291, **kw):
        g=LedgerGateway(lambda:self.ledger(**kw),lambda *_:price,budget_exceeded=BudgetExceeded,lookup_request=lookup,exposure_path=self.side)
        self.addCleanup(g.close);return g
    def orphan(self, amount=.3291, **kw):
        l=self.ledger(**kw);r=l.start_request(ASTRA,'supervisor',reservation_usd=amount);l.close();return r
    def test_legacy_default_stays_strict(self):
        r=self.orphan(); l=self.ledger()
        try:
            with self.assertRaisesRegex(BudgetExceeded,'API charge remains unknown'):l.start_request(ASTRA,'supervisor',reservation_usd=.1)
            self.assertAlmostEqual(l.totals()['run_reserved_usd'],.3291)
            self.assertEqual(lookup(l,r)['state'],'pending')
        finally:l.close()
    def test_reproduce_current_exposure_and_preserve_both_caps(self):
        # Populate actual charged totals using simulated usage receipts.
        l=self.ledger(run='prior');r=l.start_request(SOL,'engineering',reservation_usd=58.5304);l.finish_request(r,{'input_tokens':0,'output_tokens':5853040},'fixture-prior');l.close()
        l=self.ledger();r=l.start_request(SOL,'engineering',reservation_usd=82.0917);l.finish_request(r,{'input_tokens':0,'output_tokens':8209170},'fixture-current');l.close()
        rid=self.orphan();g=self.gateway(price=.5)
        before=lookup(g.ledger,rid);t=g.totals();self.assertAlmostEqual(t['remaining_usd'],17.5792)
        self.assertAlmostEqual(t['unreconciled_exposure_usd'],.3291)
        new=g.reserve(ASTRA,'supervisor',1,1);t=g.totals()
        self.assertEqual(lookup(g.ledger,rid),before)
        self.assertAlmostEqual(t['run_reserved_usd'],.8291);self.assertAlmostEqual(t['project_reserved_usd'],.8291)
        self.assertAlmostEqual(t['run_usd'],82.0917);self.assertAlmostEqual(t['project_usd'],140.6221)
        self.assertAlmostEqual(t['remaining_usd'],17.0792)
        self.assertAlmostEqual(t['unreconciled_exposure_usd'],.3291)
        g.reject(new);self.assertEqual(lookup(g.ledger,rid),before)
    def test_exposure_limit_including_proposed_cost(self):
        rid=self.orphan(4.8);g=self.gateway(price=.3)
        before=g.totals()
        with self.assertRaisesRegex(BudgetUnavailable,'exceeds recovery limit'):g.reserve(ASTRA,'supervisor',1,1)
        self.assertEqual(g.totals(),before);self.assertEqual(lookup(g.ledger,rid)['state'],'pending')
    def test_current_and_orphan_exposures_are_counted_once(self):
        rid=self.orphan(2.1);g=self.gateway(price=2.0)
        current=g.reserve(ASTRA,'supervisor',1,1);g.uncertain(current);g.uncertain(current)
        self.assertAlmostEqual(g.totals()['unreconciled_exposure_usd'],4.1)
        with self.assertRaises(BudgetUnavailable):g.reserve(ASTRA,'supervisor',1,1)
        self.assertAlmostEqual(sum(read(self.side).values()),4.1)
    def test_positive_orphan_missing_sidecar_is_detected(self):
        rid=self.orphan(4.9);write(self.side,{'not-a-request':.001});g=self.gateway(price=.2)
        self.assertAlmostEqual(g.totals()['unreconciled_exposure_usd'],4.9)
        self.assertEqual(read(self.side),{rid:4.9})
        with self.assertRaises(BudgetUnavailable):g.reserve(ASTRA,'supervisor',1,1)
    def test_both_real_caps_remain_binding(self):
        self.orphan(.3291);g=self.gateway(price=.2,run_cap=.5)
        with self.assertRaisesRegex(BudgetUnavailable,'remaining allowance'):g.reserve(ASTRA,'supervisor',1,1)
        self.assertAlmostEqual(g.totals()['remaining_usd'],.1709)
    def test_project_cap_includes_orphans_from_prior_run(self):
        self.orphan(.3291,run='prior');g=self.gateway(price=.2,project_cap=.5)
        with self.assertRaisesRegex(BudgetUnavailable,'remaining allowance'):g.reserve(ASTRA,'supervisor',1,1)
        self.assertEqual(g.totals()['run_reserved_usd'],0)
        self.assertAlmostEqual(g.totals()['project_reserved_usd'],.3291)
    def test_unreserved_orphan_still_blocks(self):
        self.orphan(None);g=self.gateway(price=.01)
        with self.assertRaisesRegex(BudgetUnavailable,'Unknown or invalid reservation'):g.reserve(ASTRA,'supervisor',1,1)
    def test_known_usage_reconciles_and_clears_exposure(self):
        rid=self.orphan();g=self.gateway()
        self.assertAlmostEqual(g.totals()['unreconciled_exposure_usd'],.3291)
        self.assertEqual(g.reconcile({'reservation':rid})['state'],'liability_retained')
        receipt={'reservation':rid,'response_id':'fixture-response','usage':{'input_tokens':0,'output_tokens':1000}}
        self.assertEqual(g.reconcile(receipt)['state'],'settled');self.assertEqual(g.reconcile(receipt)['state'],'settled')
        self.assertAlmostEqual(g.totals()['run_usd'],.04);self.assertEqual(g.totals()['run_reserved_usd'],0)
        self.assertEqual(g.totals()['unreconciled_exposure_usd'],0)
    def test_fresh_normal_large_request_is_not_restricted_to_recovery_cap(self):
        g=self.gateway(price=6)
        rid=g.reserve(ASTRA,'supervisor',1,1);self.assertAlmostEqual(g.totals()['run_reserved_usd'],6);g.reject(rid)
    def test_legacy_active_reservations_can_run_concurrently(self):
        l=self.ledger(run_cap=1)
        try:
            l.start_request(SOL,'engineering',reservation_usd=.6);l.start_request(SOL,'engineering',reservation_usd=.3)
            with self.assertRaises(BudgetExceeded):l.start_request(SOL,'engineering',reservation_usd=.2)
            self.assertAlmostEqual(l.totals()['run_reserved_usd'],.9)
        finally:l.close()

if __name__=='__main__':unittest.main()
