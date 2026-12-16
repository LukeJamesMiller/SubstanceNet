"""Install only the local command routing, not a new run or data migration."""
import argparse
import os
from pathlib import Path
import shlex
import shutil
import tempfile
from .state import now


def install_launcher(repository, package):
    repository, package = Path(repository).resolve(), Path(package).resolve()
    path = repository/'substancenet'
    if not path.is_file() or path.is_symlink():
        raise ValueError('Existing substancenet launcher is not an ordinary file')
    contents = ('#!/bin/sh\n# SubstanceNet replacement local launcher\n'
                'repo=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)\n'
                f'export PYTHONPATH={shlex.quote(str(package))}${{PYTHONPATH:+:"$PYTHONPATH"}}\n'
                'exec "$HOME/substancenet-runtime/.venv/bin/python" -m next_agent.owner --repo "$repo" "$@"\n')
    if path.read_text() == contents: return
    backup = package/'launcher-backups'/('substancenet-'+now().replace(':','-'))
    backup.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    shutil.copy2(path,backup)
    fd, tmp = tempfile.mkstemp(prefix='.substancenet-',dir=repository)
    try:
        with os.fdopen(fd,'w') as stream:
            stream.write(contents);stream.flush();os.fsync(stream.fileno())
        os.chmod(tmp,0o755); os.replace(tmp,path)
    finally: Path(tmp).unlink(missing_ok=True)
    print(f'Previous launcher retained: {backup}')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,default=Path.home()/'SubstanceNet')
    args=parser.parse_args()
    install_launcher(args.repo,Path(__file__).resolve().parent.parent)
    print('Installed the existing substancenet command. No process was started, stopped or billed.')

if __name__=='__main__': main()
