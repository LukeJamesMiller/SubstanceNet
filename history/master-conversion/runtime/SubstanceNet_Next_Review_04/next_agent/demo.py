"""Offline end-to-end demonstration of the proposed agent mechanics.

The scripted model makes predetermined decisions; this is not a test of a live
model's discretion or a substitute for testing real Parquet integration.
"""
import argparse
from collections import defaultdict
from datetime import datetime
import json
from pathlib import Path
import shlex
import sys
import threading
import time

from .agent import Runtime, Session
from .state import key, read


def shell_python(code):
    return shlex.quote(sys.executable) + ' -c ' + shlex.quote(code)


class ScriptedModel:
    """Exercise the real tool loop with no API client or paid requests."""
    def __init__(self, actions):
        self.actions = actions
        self.counts = defaultdict(int)
        self.lock = threading.Lock()

    def validate_model(self, model):
        pass

    def totals(self):
        with self.lock:
            return {'offline_fixture': True, 'paid_usd': 0, 'scripted_requests': sum(self.counts.values())}

    def respond(self, messages, tools, model, effort, role, on_reservation, **kwargs):
        with self.lock:
            index = self.counts[role]
            self.counts[role] += 1
        name, args = self.actions[role][index]
        identifier = f'{role}-{index}'
        on_reservation('offline-' + identifier)
        return {'items': [{'type': 'reasoning', 'id': 'offline-reasoning-' + identifier, 'summary': []},
                          {'type': 'function_call', 'call_id': identifier, 'name': name, 'arguments': json.dumps(args)}],
                'receipt': {'offline_fixture': True, 'id': identifier}}


def decision(situation, choice, rationale, next_action, evidence):
    return {'situation': situation, 'choice': choice, 'rationale': rationale,
            'next_action': next_action, 'evidence': evidence}


def finish(summary, evidence=(), outcome='complete'):
    return {'outcome': outcome, 'summary': summary, 'evidence': list(evidence)}


def demo(root):
    root = Path(root).resolve()
    work = root / 'fixture'
    state = root / 'review-state'
    work.mkdir(parents=True, exist_ok=False)
    (work / 'accepted.json').write_text('["retained", 123]\n')
    original = (work / 'accepted.json').read_bytes()
    (work / 'source-a.txt').write_text('001|4\n002|9\n')
    (work / 'source-b.txt').write_text('independent\n')
    # The child produces an ordinary script after a real, deliberately slow
    # SQLite read. No timeout or special SQLite escalation is required.
    reader = "import json\nfrom pathlib import Path\nrows=[line.split('|') for line in Path('source-a.txt').read_text().splitlines()]\nPath('output-a.json').write_text(json.dumps(rows))\n"
    child_id = 'repair-' + key('supervisor:supervisor-1')
    child_workspace = state / 'sessions' / child_id / 'workspace'
    slow_query = shell_python("import sqlite3,time,pathlib; db=sqlite3.connect(':memory:'); "
        "db.create_function('slow',1,lambda x:(time.sleep(.18),x)[1]); "
        "print(db.execute('WITH RECURSIVE t(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM t WHERE x<10) SELECT sum(slow(x)) FROM t').fetchone()); "
        f"pathlib.Path('reader.py').write_text({reader!r})")
    independent = shell_python("import time,pathlib; time.sleep(.35); pathlib.Path('output-b.txt').write_text(pathlib.Path('source-b.txt').read_text())")
    apply_patch = shell_python(f"import shutil,subprocess,sys; shutil.copyfile({str(child_workspace / 'reader.py')!r},'reader.py'); subprocess.run([sys.executable,'reader.py'],check=True)")
    actions = {
        'repair': [('start_local', {'command': slow_query, 'purpose': 'Inspect native delimiter with a real slow local SQLite query, then write a reader'}),
                   ('wait', {'identity': key(child_id + ':repair-0'), 'seconds': 12}),
                   ('finish', finish('Reader written; local query completed.', [str(child_workspace / 'reader.py')]))],
        'supervisor': [
            ('record_decision', decision('A needs a reader; B is independent.', 'Delegate A and convert B now.',
                                         'Local work is cheap; no reason to stop B.', 'Start independent jobs.', ['source-a.txt', 'source-b.txt'])),
            ('delegate', {'assignment': 'Implement the A reader in your own workspace.', 'evidence': [str(work / 'source-a.txt')]}),
            ('start_local', {'command': independent, 'purpose': 'Complete independent source B'}),
            ('wait', {'identity': key('supervisor:supervisor-2'), 'seconds': 12}),
            ('wait', {'identity': child_id, 'seconds': 12}),
            ('start_local', {'command': apply_patch, 'purpose': 'Integrate the child reader and retry source A'}),
            ('wait', {'identity': key('supervisor:supervisor-5'), 'seconds': 12}),
            ('review_repair', {'identity': child_id, 'disposition': 'integrated', 'note': 'Reader applied and A retry completed.', 'evidence': [str(work / 'output-a.json')]}),
            ('record_decision', decision('The SQLite operation exceeded one second but succeeded.', 'Keep ordinary local queries asynchronous.',
                                         'Slow operation is not a defect.', 'Verify fixture outputs.', [str(work / 'output-a.json')])),
            ('finish', finish('Both fixture inputs processed; prior output retained.', [str(work / 'output-a.json'), str(work / 'output-b.txt')]))]
    }
    backend = ScriptedModel(actions)
    def verify():
        valid = (json.loads((work / 'output-a.json').read_text()) == [['001', '4'], ['002', '9']] and
                 (work / 'output-b.txt').read_text() == 'independent\n' and
                 (work / 'accepted.json').read_bytes() == original)
        return {'verified': valid, 'scope': 'offline fixture values and preserved accepted output; not real Parquet'}
    contract = (Path(__file__).parents[1] / 'AGENTS.md').read_text()
    with Runtime(state, work, contract, backend, verify=verify, context_target_bytes=1800) as runtime:
        session = Session(runtime, 'supervisor', 'Complete the two pending fixture sources without rewriting accepted.json.')
        result = session.run()
        observations = runtime.observe()
    def job_duration(identity):
        path = state / 'jobs' / identity
        start = datetime.fromisoformat(read(path / 'started.json')['started_utc'])
        end = datetime.fromisoformat(read(path / 'result.json')['finished_utc'])
        return start, end
    slow_start, slow_end = job_duration(key(child_id + ':repair-0'))
    other_start, other_end = job_duration(key('supervisor:supervisor-2'))
    return {'state': result['state'], 'verification': result.get('result', {}).get('verification'),
            'slow_sqlite_seconds': (slow_end - slow_start).total_seconds(),
            'independent_worker_overlapped_query': max(slow_start, other_start) < min(slow_end, other_end),
            'prior_output_unchanged': (work / 'accepted.json').read_bytes() == original,
            'archived_context_segments': len(list((state / 'sessions' / 'supervisor' / 'segments').glob('*.json'))),
            'unreviewed_repairs': observations['unreviewed_repair_count'], 'budget': backend.totals(),
            'state_directory': str(state)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='New review fixture directory; not a production data root')
    args = parser.parse_args(argv)
    summary = demo(args.directory)
    print(json.dumps(summary, indent=2))
    return 0 if summary['state'] == 'complete' and summary['verification']['verified'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
