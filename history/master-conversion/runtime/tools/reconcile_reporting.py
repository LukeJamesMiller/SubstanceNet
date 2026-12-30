"""One-time repair of the run's main checkout. Call reconcile(home) under owner stop locks."""
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile

# These are review copies in the checkout. The active engine and controller
# live elsewhere. Never use a wildcard to move local changes out of the way.
MIRRORS = (
    'runtime/SubstanceNet/substancenet_master_batch.py',
    'runtime/SubstanceNet_Next_Review_04/next_agent/problem_policy.py',
    'runtime/SubstanceNet_Next_Review_04/next_agent/models.py',
)
CONTRACT = 'AGENTS.md'


def replace(path, expected, data, mode):
    if path.is_symlink() or path.resolve() != path or path.read_bytes() != expected:
        raise ValueError(f'Concurrent edit. Kept the working file at {path}.')
    fd, name = tempfile.mkstemp(dir=path.parent, prefix='.report-sync-')
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fchmod(stream.fileno(), mode & 0o777)
            os.fsync(stream.fileno())
        if path.is_symlink() or path.read_bytes() != expected:
            raise ValueError(f'Concurrent edit. Kept the working file at {path}.')
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def reconcile(home, *, retain_conflicting_mirrors=False):
    home = Path(home).resolve()
    repo = home/'SubstanceNet'
    if repo.is_symlink() or not (repo/'.git').is_dir():
        raise ValueError('Expected the installed SubstanceNet checkout.')
    if any(os.environ.get(k) for k in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE')):
        raise ValueError('Use the ordinary owner shell without Git path overrides.')

    def git(*args, allow_failure=False):
        result = subprocess.run(['git','-C',str(repo), *args], stdin=subprocess.DEVNULL,
            env=dict(os.environ, GIT_TERMINAL_PROMPT='0', GIT_NO_REPLACE_OBJECTS='1'),
            capture_output=True, timeout=180)
        if not allow_failure and result.returncode:
            # A URL in Git stderr may contain a credential.
            raise ValueError(f'Git {args[0]} failed. Check the local main checkout and origin.')
        return result if allow_failure else result.stdout

    def rev(ref):
        return git('rev-parse','--verify',ref).decode().strip()

    def ready():
        if git('branch','--show-current').strip() != b'main':
            raise ValueError('Expected the main branch.')
        if git('ls-files','--unmerged','-z') or git('diff','--cached','--name-only','-z'):
            raise ValueError('Kept the staged or unresolved changes. Complete the pending operation first.')
        for name in ('MERGE_HEAD','CHERRY_PICK_HEAD','REVERT_HEAD','rebase-merge','rebase-apply','sequencer','index.lock'):
            if (repo/'.git'/name).exists():
                raise ValueError(f'Pending Git operation: {name}.')

    ready()
    head = rev('HEAD')
    git('fetch','--no-tags','origin','refs/heads/main:refs/remotes/origin/main')
    remote = rev('refs/remotes/origin/main')
    base = git('merge-base',head,remote).decode().strip()
    if base == remote:
        print('GitHub main already integrated. Preserved all working files.')
        return
    incoming = set(git('diff','--no-renames','--name-only','-z',base,remote).decode().split('\0')) - {''}
    local = set(git('diff','--no-renames','--name-only','-z',base,head).decode().split('\0')) - {''}
    # This repair only integrates the published runtime, never live engine
    # modules, owner controls, datasets, or concurrent report conflicts.
    if any(not (p.startswith('runtime/') or p in (CONTRACT,'FORMAT_MANIFEST.json')) for p in incoming) or incoming & local:
        raise ValueError('Additional upstream changes. Use the regular publisher to review the merge.')
    dirty = set(git('diff','--no-renames','--name-only','-z').decode().split('\0')) - {''}
    blocked = dirty & incoming
    if blocked - set(MIRRORS) - {CONTRACT}:
        raise ValueError('Additional local working changes overlap the incoming update. Kept all changes.')
    prepared = []
    backup = None
    if blocked:
        backup = Path(tempfile.mkdtemp(prefix='substancenet-report-backup-',dir=home))
        print('Private reporting backup:', backup, flush=True)
        (backup/'history.json').write_text(json.dumps(dict(head=head, remote=remote, paths=sorted(blocked))))
    for name in sorted(blocked):
        path = repo/name
        if path.resolve() != path or not path.is_file():
            raise ValueError('Preserved missing or linked path: ' + name)
        modes = [git('ls-tree',ref,'--',name).split()[:1] for ref in (head,remote)]
        if modes[0] not in ([b'100644'],[b'100755']) or modes[1] != modes[0]:
            raise ValueError('Kept a changed file type or mode: ' + name)
        mode = stat.S_IMODE(path.stat().st_mode)
        theirs = git('cat-file','blob',remote+':'+name)
        original = git('cat-file','blob',head+':'+name)
        ours = path.read_bytes()
        pieces = []
        for label, data in [('local',ours), ('base',original), ('incoming',theirs)]:
            part = backup/label/name
            part.parent.mkdir(parents=True,exist_ok=True)
            part.write_bytes(data)
            if part.read_bytes() != data:
                raise ValueError('Backup verification failed for ' + name)
            pieces.append(str(part))
        resolved = theirs
        if ours != theirs and ours != original:
            merge = git('merge-file','-p','--',*pieces,allow_failure=True)
            if merge.returncode:
                if name == CONTRACT:
                    raise ValueError('Overlapping owner instructions. Kept the existing contract.')
                if retain_conflicting_mirrors:
                    # The merge commit uses only tracked upstream bytes. Restore
                    # this unstaged review copy exactly after integrating main.
                    resolved = ours
                    print(f'Preserving overlapping mirror edits in checkout and backup | {name}', flush=True)
                else:
                    print(f'{name}: overlapping mirror edits retained in the private backup only.')
            else:
                resolved = merge.stdout
                if name.endswith('.py'):
                    compile(resolved, name, 'exec')
        prepared.append((path,mode,original,ours,theirs,resolved))
    ready()
    if rev('HEAD') != head or rev('refs/remotes/origin/main') != remote:
        raise ValueError('The checkout changed during preparation.')
    moved = []
    try:
        for path,mode,original,ours,theirs,resolved in prepared:
            replace(path,ours,original,0o755 if git('ls-tree',head,'--',str(path.relative_to(repo))).startswith(b'100755') else 0o644)
            moved.append((path,mode,original,ours,theirs,resolved))
        # No staging of local repairs. Keep both parents if local reports diverged.
        git('merge','--no-edit','--no-autostash','--no-overwrite-ignore',
            '--ff-only' if head==base else '--no-ff',remote)
    except BaseException:
        if (repo/'.git/MERGE_HEAD').exists() and rev('MERGE_HEAD') == remote and rev('HEAD') == head:
            git('merge','--abort')
        if rev('HEAD') == head:
            for path,mode,original,ours,_,_ in reversed(moved):
                replace(path,original,ours,mode)
        raise
    for path,mode,_,_,theirs,resolved in moved:
        if resolved != theirs or stat.S_IMODE(path.stat().st_mode) != mode:
            replace(path,theirs,resolved,mode)
    ready()
    for ancestor in (head,remote):
        git('merge-base','--is-ancestor',ancestor,'HEAD')
    print('Integrated GitHub main',remote[:12], 'with local report history. No push.')
    return backup
