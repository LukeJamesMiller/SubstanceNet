"""Reuse census spending evidence for an explicitly identified closeout run.

Prior census requests keep their original pending state and reservation. The
existing recovery ledger alone decides whether their provenance is sufficient
for covered-orphan admission. This adapter changes only validation of the
current closeout process, never the prior-request evidence or accounting.
"""
from __future__ import annotations

from datetime import datetime
import fcntl
import inspect
import json
import os
from pathlib import Path
import re
import stat


CLOSEOUT_RUN_ID = re.compile(r"\d{8}T\d{6}Z-census-closeout-[0-9a-f]{8}\Z")
STORAGE_RUN_ID = re.compile(r"\d{8}T\d{6}Z-storage-cleanup-[0-9a-f]{8}\Z")


def _closeout_lock_evidence(state_directory, run_id, supervisor_lock):
    """Verify the owning open-file description and real active closeout record."""
    try:
        if not isinstance(run_id, str) or not (CLOSEOUT_RUN_ID.fullmatch(run_id) or STORAGE_RUN_ID.fullmatch(run_id)):
            raise ValueError("The current run is not an identified census closeout")
        expected_phase = "storage_cleanup" if STORAGE_RUN_ID.fullmatch(run_id) else "census_closeout"
        directory = Path(state_directory).resolve()
        path = directory / "supervisor.lock"
        descriptor = supervisor_lock if type(supervisor_lock) is int else supervisor_lock.fileno()
        opened, current = os.fstat(descriptor), path.stat()
        if (not stat.S_ISREG(opened.st_mode) or path.is_symlink()
                or (opened.st_dev, opened.st_ino) != (current.st_dev, current.st_ino)):
            raise ValueError("The supplied descriptor is not the shared supervisor lock")
        with path.open("rb") as independent:
            try:
                fcntl.flock(independent, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                pass
            else:
                fcntl.flock(independent, fcntl.LOCK_UN)
                raise ValueError("The shared supervisor lock is not already held")
        # This succeeds only for the owning open-file description. Checking
        # merely that somebody holds the named lock would not establish owner.
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        active_path = directory / "execution/active.json"
        if active_path.is_symlink() or not active_path.is_file():
            raise ValueError("The active closeout record is not an ordinary file")
        active = json.loads(active_path.read_text(encoding="utf-8"))
        if (not isinstance(active, dict) or active.get("run_id") != run_id
                or active.get("pid") != os.getpid() or active.get("phase") != expected_phase):
            raise ValueError("The active closeout identity does not match this process and run")
        started = datetime.fromisoformat(str(active.get("started_utc")).replace("Z", "+00:00"))
        if started.tzinfo is None:
            raise ValueError("The active closeout start time must include its timezone")
        return None, active
    except (AttributeError, OSError, ValueError, TypeError) as error:
        return "Census closeout accounting cannot verify the current supervisor lock: " + str(error), {}


def create_ledger(state_directory, identity, run_id, run_budget, project_budget, *, supervisor_lock):
    """Open the installed ledger without replacing it or settling old requests.

    Reservation-capable installations retain their existing census orphan
    checks. Older sequential installations keep their stricter pending-request
    gate; this helper never claims they support orphan reservation recovery.
    """
    from substancenet_budget import BudgetExceeded, BudgetLedger

    reason, _ = _closeout_lock_evidence(state_directory, run_id, supervisor_lock)
    if reason:
        raise BudgetExceeded(reason)
    if "reservation_usd" not in inspect.signature(BudgetLedger.start_request).parameters:
        return BudgetLedger(Path(state_directory) / "spending.sqlite3", identity, run_id,
                            run_budget, project_budget)

    from substancenet_census_recovery import CensusRecoveryLedger

    class CensusCloseoutRecoveryLedger(CensusRecoveryLedger):
        def _lock_evidence(self):
            return _closeout_lock_evidence(self.state_directory, self.run_id, self.supervisor_lock)

    return CensusCloseoutRecoveryLedger(state_directory, identity, run_id, run_budget,
                                        project_budget, supervisor_lock=supervisor_lock)
