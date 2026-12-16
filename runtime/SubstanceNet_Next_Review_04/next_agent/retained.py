"""Read-only probe of the existing SubstanceNet master; not a migration writer.

Run against the existing state directory explicitly, or resolve it using the
installed repository identity helper. No source payload reads, hashes, new
journals, API calls, Git writes, or ledger creation.
"""
import argparse
from collections import Counter
from contextlib import closing
import importlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

from .state import read, now, clipped

EPOCH = 'parquet-master-v1'
FROZEN_REVISION = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'


def readonly(path):
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(path)
    # SQLite connect(timeout) is a database lock wait, not a query deadline.
    # No progress-handler elapsed-time interrupt and no query replay.
    return closing(sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True, timeout=60))


def state_directory(repository, runtime):
    sys.path.insert(0, str(Path(runtime).resolve()))
    installed = importlib.import_module('substancenet_execution_state')
    origin = subprocess.check_output(['git', '-C', str(repository), 'remote', 'get-url', 'origin'], text=True).strip()
    identity = installed.canonical_repository_identity(origin)
    return Path(installed.state_path(identity)).expanduser().resolve()


def _run_totals(ledger, run_id):
    with readonly(ledger) as db:
        row = db.execute("""SELECT COALESCE(SUM(charge_usd),0),
            COALESCE(SUM(CASE WHEN run_id=? THEN charge_usd ELSE 0 END),0),
            COALESCE(SUM(CASE WHEN state='pending' THEN reservation_usd ELSE 0 END),0),
            COALESCE(SUM(CASE WHEN run_id=? AND state='pending' THEN reservation_usd ELSE 0 END),0)
            FROM requests""", (run_id, run_id)).fetchone()
        states = db.execute('SELECT state,COUNT(*),COALESCE(SUM(reservation_usd),0),COALESCE(SUM(charge_usd),0) FROM requests GROUP BY state').fetchall()
    return dict(zip(('project_usd', 'run_usd', 'project_pending_reservations_usd', 'run_pending_reservations_usd'), row),
                request_states={state: {'count': count, 'recorded_reservations_usd': reserved, 'charged_usd': charged}
                                for state, count, reserved, charged in states}, ledger=str(ledger))


def _journal_counts(path):
    with readonly(path) as db:
        # Count canonical task IDs, not pilot attempts. A completed task wins
        # over old failed/held attempts. Resource deferral is not a reader defect.
        rows = db.execute("""SELECT CASE WHEN MAX(state='validated') THEN 'complete'
            WHEN MAX(state='running') THEN 'running'
            WHEN MAX(state='failed') THEN 'failed'
            WHEN MAX(state='held' AND COALESCE(json_extract(payload,'$.hold_kind'),'')!='resource') THEN 'held'
            ELSE 'pending' END AS task_state
            FROM (SELECT task_id,state,payload FROM jobs
                  WHERE family NOT LIKE '%-private-pilot' AND family NOT LIKE '%-private-unresolved')
            GROUP BY task_id""").fetchall()
    return dict(Counter(state for (state,) in rows))


def _repair_view(task_directory):
    path = task_directory / 'repair-agents' / 'tasks.json'
    saved = read(path, {})
    tasks = saved.get('tasks', {})
    if not isinstance(tasks, dict):
        raise ValueError('Existing repair journal has an unexpected shape')
    ready = [task for task in tasks.values() if task.get('state') == 'ready']
    result = {'counts': dict(Counter(task.get('state', 'unknown') for task in tasks.values())),
              'saved_journal': str(path), 'ready_sample': []}
    for task in ready[:8]:
        identity = task.get('task_id')
        result['ready_sample'].append({'task_id': identity, 'activity': clipped(task.get('activity'), 240),
            'reason_code': task.get('reason_code'), 'summary': clipped(task.get('result', {}).get('summary'), 300),
            'result_path': str(path.parent / str(identity) / 'result.json')})
    return result


def inspect_existing(state):
    state = Path(state).expanduser().resolve()
    latest = state / 'parquet-master' / 'latest.json'
    receipt = read(latest)
    if not isinstance(receipt, dict) or receipt.get('task_mode') != 'parquet-master':
        raise ValueError('No identified existing Parquet master; refusing to invent a new run')
    if receipt.get('budget_epoch') != EPOCH or receipt.get('input_revision') != FROZEN_REVISION:
        raise ValueError('Existing receipt identifies a different ledger or collection; inspect it before migration')
    run_id, task_key = receipt.get('run_id'), receipt.get('task_key')
    if not run_id or not task_key or not receipt.get('task_directory') or not receipt.get('work_directory'):
        raise ValueError('Existing receipt lacks its identity or exact paths')
    task = Path(receipt['task_directory']).resolve()
    work = Path(receipt['work_directory']).resolve()
    if task != state / 'parquet-master' / task_key or work.name != task_key or work.parent.name != 'parquet-master':
        raise ValueError('Existing task paths do not match the retained identity')
    ledger = state / 'parquet-master' / 'accounting' / EPOCH / 'spending.sqlite3'
    catalog, journal = work / 'inputs' / 'catalog.sqlite3', work / 'parallel_batches.sqlite3'
    paths = {'latest_receipt': latest, 'task_receipt': task / 'task.json', 'work': work, 'catalog': catalog,
             'restoration_index': work / 'inputs' / 'restoration.sqlite3', 'batch_journal': journal,
             'coverage_index': work / 'file-coverage.sqlite3', 'source_map': work / 'master-entrypoint.json',
             'spending_ledger': ledger, 'legacy_repair_tasks': task / 'repair-agents' / 'tasks.json',
             'update_repairs': state / 'parquet-master' / 'update-repairs', 'supervisor_lock': state / 'supervisor.lock'}
    result = {'observed_utc': now(), 'scope': 'read-only retained-work inspection',
              'run_id': run_id, 'task_key': task_key, 'input_revision': receipt['input_revision'],
              'snapshot': receipt.get('snapshot'), 'recorded_state': receipt.get('state'),
              'saved_checkpoint_utc': receipt.get('updated_utc'), 'live_process_state': 'not established by this probe',
              'paths': {name: {'path': str(path), 'exists': path.exists()} for name, path in paths.items()},
              'last_file_coverage': {k: receipt.get('file_coverage', {}).get(k) for k in ('completed_percent', 'as_of', 'files', 'basis')},
              'last_source_map': receipt.get('source_document_map', {}),
              'saved_owner_settings': {k: receipt.get('settings', {}).get(k) for k in ('action', 'budget_usd', 'project_budget_usd', 'requested_workers', 'max_workers')},
              'issues': []}
    # Read existing SQLite metadata only. Do not instantiate an old controller,
    # recreate a ledger, or force the expensive coverage recomputation here.
    for name, path, getter in [('spending', ledger, lambda: _run_totals(ledger, run_id)),
                               ('canonical_journal_counts', journal, lambda: _journal_counts(journal)),
                               ('catalog_counts', catalog, lambda: _catalog_counts(catalog)),
                               ('repairs', paths['legacy_repair_tasks'], lambda: _repair_view(task))]:
        if not path.is_file():
            result['issues'].append(f'{name}: retained evidence unavailable at {path}')
            continue
        try:
            result[name] = getter()
        except (OSError, ValueError, sqlite3.Error) as error:
            result['issues'].append(f'{name}: {type(error).__name__}: {error}')
    return result


def _catalog_counts(path):
    with readonly(path) as db:
        return dict(db.execute('SELECT catalog,records FROM completed_catalogs').fetchall())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state-dir', type=Path, help='Exact existing repository state directory')
    parser.add_argument('--repo', type=Path, default=Path.home() / 'SubstanceNet')
    parser.add_argument('--runtime', type=Path, default=Path.home() / 'substancenet-runtime')
    args = parser.parse_args(argv)
    state = args.state_dir or state_directory(args.repo, args.runtime)
    print(json.dumps(inspect_existing(state), indent=2, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
