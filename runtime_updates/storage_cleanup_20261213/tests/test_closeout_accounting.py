"""Closeout reuses verified reservations without changing their accounting."""
from datetime import datetime, timedelta, timezone
import fcntl
import json
import os
from pathlib import Path
import tempfile
import unittest

from substancenet_budget import BudgetExceeded, BudgetLedger
from substancenet_closeout_accounting import create_ledger


IDENTITY = "github.com/fixture/substancenet"


def active_record(directory, run_id, **changes):
    path = directory / "execution/active.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    value = {"run_id": run_id, "pid": os.getpid(), "phase": "census_closeout",
             "started_utc": datetime.now(timezone.utc).isoformat(), **changes}
    path.write_text(json.dumps(value))


class CloseoutAccountingTests(unittest.TestCase):
    def test_verified_orphan_stays_reserved_and_new_uncertain_closeout_request_blocks(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            prior_run = (datetime.now(timezone.utc) - timedelta(minutes=2)).strftime("%Y%m%dT%H%M%SZ") + "-census-aaaaaaaa"
            prior = BudgetLedger(directory / "spending.sqlite3", IDENTITY, prior_run, 20, 650)
            request = prior.start_request("gpt-6.2-sol", "development_worker", reservation_usd=.75)
            before = dict(prior.connection.execute("SELECT * FROM requests WHERE request_id=?", (request,)).fetchone())
            prior.close()
            (directory / "census").mkdir()
            (directory / "census" / (prior_run + ".jsonl")).write_text(json.dumps({
                "event": "api_start", "request_id": request, "run_id": prior_run,
                "model": "gpt-6.2-sol", "role": "development_worker", "reservation_usd": .75,
                "time": before["started_utc"],
            }) + "\n")
            run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-census-closeout-bbbbbbbb"
            active_record(directory, run_id)
            with (directory / "supervisor.lock").open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                ledger = create_ledger(directory, IDENTITY, run_id, 20, 650, supervisor_lock=lock)
                try:
                    summary = ledger.totals()
                    self.assertEqual(summary["covered_orphan_requests"], 1)
                    self.assertEqual(summary["project_reserved_usd"], .75)
                    self.assertEqual(summary["blocking_pending_requests"], 0)
                    ledger.check_available()
                    self.assertEqual(before, dict(ledger.connection.execute(
                        "SELECT * FROM requests WHERE request_id=?", (request,)).fetchone()))
                    current = ledger.start_request("gpt-6.2-sol", "census_closeout", reservation_usd=.2)
                    ledger.mark_request_uncertain(current)
                    with self.assertRaises(BudgetExceeded):
                        ledger.check_available()
                    current_row = dict(ledger.connection.execute(
                        "SELECT * FROM requests WHERE request_id=?", (current,)).fetchone())
                    self.assertEqual(current_row["state"], "pending")
                    self.assertEqual(current_row["role"], "census_closeout")
                    self.assertIsNone(current_row["charge_usd"])
                    self.assertAlmostEqual(ledger.totals()["project_reserved_usd"], .95)
                finally:
                    ledger.close()

    def test_requires_actual_closeout_identity_and_owning_lock_description(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-census-closeout-cccccccc"
            active_record(directory, run_id)
            with (directory / "supervisor.lock").open("a") as owner:
                with self.assertRaises(BudgetExceeded):
                    create_ledger(directory, IDENTITY, run_id, 20, 650, supervisor_lock=owner)
                fcntl.flock(owner, fcntl.LOCK_EX | fcntl.LOCK_NB)
                with (directory / "supervisor.lock").open("a") as nonowner:
                    with self.assertRaises(BudgetExceeded):
                        create_ledger(directory, IDENTITY, run_id, 20, 650, supervisor_lock=nonowner)
                active_record(directory, run_id, phase="census")
                with self.assertRaises(BudgetExceeded):
                    create_ledger(directory, IDENTITY, run_id, 20, 650, supervisor_lock=owner)
                active_record(directory, run_id, pid=os.getpid() + 1)
                with self.assertRaises(BudgetExceeded):
                    create_ledger(directory, IDENTITY, run_id, 20, 650, supervisor_lock=owner)
                active_record(directory, run_id)
                ledger = create_ledger(directory, IDENTITY, run_id, 20, 650, supervisor_lock=owner.fileno())
                try:
                    self.assertTrue(ledger.totals()["recovery_lock_verified"])
                finally:
                    ledger.close()


if __name__ == "__main__":
    unittest.main()
