"""Background command receipts and explicit cancellation, independent of the LLM."""
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
import threading

from .state import key, now, process_identity, read, same_process, write, clipped


class Jobs:
    def __init__(self, directory, environment=None, repair_environment=None):
        self.directory = Path(directory).resolve()
        self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        # Explicitly supplied adapter grants complement the ordinary environment.
        # The supervisor can receive restoration/Git credentials without giving
        # every child the model API key. Values never enter the job spec.
        ordinary = {k: v for k, v in os.environ.items()
                    if not re.search('KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL|ASKPASS', k, re.I)}
        self.environment = {**ordinary, **(environment or {}), 'PYTHONUNBUFFERED': '1'}
        self.repair_environment = {**ordinary, **(repair_environment or {}), 'PYTHONUNBUFFERED': '1'}
        self.lock = threading.RLock()
        self.processes = {}

    def path(self, job_id):
        if not re.fullmatch(r'[a-f0-9]{32}', job_id):
            raise ValueError('Use an exact job ID from the current work state')
        return self.directory / job_id

    def start(self, call_key, owner, command, cwd, purpose, *, supervisor=True):
        job_id = key(call_key)
        directory = self.path(job_id)
        spec = {'job_id': job_id, 'owner': owner, 'command': command, 'cwd': str(Path(cwd).resolve()),
                'purpose': purpose}
        with self.lock:
            old = read(directory / 'spec.json')
            if old:
                if any(old[k] != v for k, v in spec.items()):
                    raise ValueError('A saved call ID refers to a different local command')
                existing = self.status(job_id)
                if existing['state'] != 'not_started':
                    return existing
                # A wrapper can execute only after obtaining the exclusive
                # claim. With no claim, an overlapping delayed launch is safe:
                # exactly one wrapper can win; the loser executes nothing.
            else:
                write(directory / 'spec.json', {**spec, 'created_utc': now()})
            try:
                process = subprocess.Popen([sys.executable, str(Path(__file__).with_name('job_worker.py')), str(directory)],
                                           cwd=spec['cwd'], env=self.environment if supervisor else self.repair_environment, stdin=subprocess.DEVNULL,
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            except OSError as error:
                write(directory / 'result.json', {'state': 'failed', 'exit_code': None,
                                                  'error_type': type(error).__name__, 'error': str(error), 'finished_utc': now()})
                return self.status(job_id)
            self.processes[job_id] = process
            write(directory / 'launch.json', {'pid': process.pid, 'start_identity': process_identity(process.pid)})
            # Reap wrappers even if their original controller object goes out
            # of scope at a budget stop. This thread never kills or runs jobs.
            threading.Thread(target=self._reap, args=(job_id, process), daemon=True,
                             name='local-job-reaper').start()
        return self.status(job_id)

    def _reap(self, job_id, process):
        process.wait()
        with self.lock:
            if self.processes.get(job_id) is process:
                self.processes.pop(job_id, None)

    def status(self, job_id):
        directory = self.path(job_id)
        spec = read(directory / 'spec.json')
        if not spec:
            raise KeyError(job_id)
        with self.lock:
            process = self.processes.get(job_id)
            if process is not None and process.poll() is not None:
                self.processes.pop(job_id, None)
        result = read(directory / 'result.json')
        started = read(directory / 'started.json') or read(directory / 'launch.json')
        child = read(directory / 'child.json')
        running = (process is not None and process.poll() is None) or same_process(started) or same_process(child)
        log = directory / 'output.log'
        # Elapsed time is information, not a failure detector. A job that
        # hasn't written stdout lately may still be doing useful CPU/I/O work.
        review = read(directory / 'review.json')
        state = ('running' if running else result['state'] if result else 'reviewed' if review else
                 'outcome_unknown' if (directory / 'claim').exists() else 'not_started')
        return {'job_id': job_id, 'owner': spec['owner'], 'purpose': clipped(spec['purpose']), 'state': state,
                'created_utc': spec['created_utc'], 'pid': started.get('pid') if started else None,
                'output_path': str(log), 'output_bytes': log.stat().st_size if log.exists() else 0,
                'output_modified_unix': log.stat().st_mtime if log.exists() else None,
                **({'result': result} if result else {}), **({'review': review} if review else {})}

    def all(self):
        return [self.status(path.parent.name) for path in sorted(self.directory.glob('*/spec.json'))]

    def review(self, job_id, requester, note, evidence, *, supervisor=False):
        directory = self.path(job_id)
        with self.lock:
            spec = read(directory / 'spec.json')
            if not spec or not (supervisor or spec['owner'] == requester):
                raise ValueError('Job not assigned to this agent')
            observed = self.status(job_id)
            if observed['state'] == 'running':
                return observed
            write(directory / 'review.json', {'note': note, 'evidence': evidence,
                'reviewed_by': requester, 'prior_state': observed['state'], 'recorded_utc': now()})
            return self.status(job_id)

    def cancel(self, job_id, requester, supervisor=False, force=False):
        directory = self.path(job_id)
        spec = read(directory / 'spec.json')
        if not spec or not (supervisor or spec['owner'] == requester):
            raise ValueError('Job not assigned to this agent')
        write(directory / 'cancel.json', {'requested_utc': now(), 'requested_by': requester})
        wrapper = read(directory / 'started.json') or read(directory / 'launch.json')
        child = read(directory / 'child.json')
        # Verify kernel identity immediately before signalling. No kill of a
        # reused PID. Descendants should not daemonize outside this job group.
        for identity in (wrapper, child):
            if same_process(identity):
                try:
                    group = os.getpgid(identity['pid'])
                    if wrapper and group == wrapper['pid'] and same_process(identity):
                        os.killpg(group, signal.SIGKILL if force else signal.SIGTERM)
                        break
                except ProcessLookupError:
                    pass
        return self.status(job_id)

    def stop_all(self, requester, grace=15):
        active = [job['job_id'] for job in self.all() if job['state'] == 'running']
        for job in active:
            self.cancel(job, requester, supervisor=True)
        deadline = time.monotonic() + grace
        while time.monotonic() < deadline:
            if not any(self.status(job)['state'] == 'running' for job in active):
                break
            time.sleep(.1)
        # Forced cancellation is an owner-stop fallback, not an execution
        # timeout. Unknown results remain visible and are never called success.
        for job in active:
            if self.status(job)['state'] == 'running':
                self.cancel(job, requester, supervisor=True, force=True)
        return self.all()
