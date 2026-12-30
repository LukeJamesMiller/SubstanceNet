"""One detached, recoverable local command. No model and no elapsed cutoff."""
import os
from pathlib import Path
import signal
import subprocess
import sys

# Launched by absolute script path, even if the calling cwd is elsewhere.
from state import now, process_identity, read, write


def main(directory):
    directory = Path(directory)
    spec = read(directory / 'spec.json')
    # Only a single process may claim a particular tool-call job ID. A stale
    # claim is evidence for review, not permission to execute it again.
    try:
        claim = os.open(directory / 'claim', os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        return 0
    os.close(claim)
    interrupted = False

    def stop(signum, frame):
        nonlocal interrupted
        interrupted = True

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    write(directory / 'started.json', {
        'pid': os.getpid(), 'start_identity': process_identity(os.getpid()),
        'process_group': os.getpgrp(), 'started_utc': now()})
    if (directory / 'cancel.json').exists() or interrupted:
        write(directory / 'result.json', {'state': 'cancelled', 'exit_code': None, 'finished_utc': now()})
        return 0
    try:
        with (directory / 'output.log').open('ab', buffering=0) as output:
            os.chmod(directory / 'output.log', 0o600)
            # The subprocess joins the wrapper's process group; owner stop
            # reaches the whole job, including ordinary shell descendants.
            child = subprocess.Popen(['bash', '-c', spec['command']], cwd=spec['cwd'],
                                     stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT)
            write(directory / 'child.json', {'pid': child.pid, 'start_identity': process_identity(child.pid)})
            if interrupted or (directory / 'cancel.json').exists():
                child.terminate()
            code = child.wait()
            state = 'cancelled' if interrupted or (directory / 'cancel.json').exists() else ('completed' if code == 0 else 'failed')
            write(directory / 'result.json', {'state': state, 'exit_code': code, 'finished_utc': now()})
    except Exception as error:
        # Exception text can include a path, but never dump the environment.
        write(directory / 'result.json', {'state': 'failed', 'exit_code': None,
                                           'error_type': type(error).__name__, 'error': str(error), 'finished_utc': now()})
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1]))
