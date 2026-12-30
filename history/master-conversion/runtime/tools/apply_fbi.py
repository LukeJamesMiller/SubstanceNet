"""Install FBI archive associations on the stopped master and refresh file coverage."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
from zipfile import BadZipFile, ZipFile

from apply_format_support import (AGENT, STATE, TASK, Change, checked, commit, current,
                                  destination, digest, load, stopped)
from apply_drain import backup, PREFIX
from fbi_update import COVERAGE, OUTCOMES, update
from fbi_source_update import update as update_sources
from substancenet_master_fcc_bindings import BINDINGS as FCC, REV

RUN = '20261215T192551Z-parquet-master-118f5e67'
BASE = 'runtime/SubstanceNet/substancenet_master_'
SOURCES = BASE+'sources.py'
NEW = tuple(BASE+'fbi_'+suffix+'.py' for suffix in ('bindings','ordinals','links'))
KEYS = (*NEW, SOURCES, COVERAGE, OUTCOMES)
MANIFEST = 'FBI_MANIFEST.json'
FCC_PACKAGE = '30702a6c917df9586a9b5fe0e6746255c6a2da6cca3900346755122837accfab'


def workspace(home):
    master = home/STATE/'parquet-master'
    receipt = load(master/'latest.json')
    work = Path(receipt['work_directory'])
    if (receipt['run_id']!=RUN or receipt['task_key']!=TASK or receipt['input_revision']!=REV
            or Path(receipt['task_directory'])!=master/TASK or work.name!=TASK
            or work.parent.name!='parquet-master' or work.resolve()!=work):
        raise ValueError('Expected the existing Parquet master run')
    for name in ('.parallel-coordinator.lock','inputs/catalog.sqlite3','parallel_batches.sqlite3',
                 'file-coverage.sqlite3','inputs/input_inventory.json'):
        if not checked(work/name).is_file():
            raise ValueError('Missing retained workspace file '+name)
    if load(work/'inputs/input_inventory.json')['evidence_revision']!=REV:
        raise ValueError('Unexpected catalog revision')
    return work


def terminal_defer(home, remaining):
    # A measured FCC capacity deferral ends a run. Never infer it from a stop
    # between groups or a log from an earlier group with different counts.
    logs = [p for p in home.glob('substancenet-fcc.*/run.log') if p.is_file() and p.resolve()==p]
    if not logs:
        return False
    path = max(logs,key=lambda p:p.stat().st_mtime_ns)
    package = checked(path.with_name('fcc.zip'))
    if not package.is_file() or package.stat().st_size>1024**2 or digest(package.read_bytes())!=FCC_PACKAGE:
        return False
    with path.open('rb') as stream:
        stream.seek(max(0,path.stat().st_size-65536))
        tail = stream.read().decode(errors='replace').strip()
    return bool(re.fullmatch(fr'FCC deferred \| {remaining} left \| primary budget [0-9,]+ bytes '
                             r'\| smallest reservation [0-9,]+ bytes \| controller stopped',
                             tail.splitlines()[-1] if tail else ''))


def fcc_finished(home,work):
    expected = {b.identity_id:1 for b in FCC.values()}
    expected.update({b.pages_id:b.rows for b in FCC.values()})
    slots = ','.join('?' for _ in expected)
    with closing(sqlite3.connect((work/'parallel_batches.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=20)) as db:
        jobs = db.execute(f"""SELECT task_id,state,rows FROM jobs WHERE task_id IN ({slots})
            AND family NOT LIKE '%-private-pilot' AND family NOT LIKE '%-private-unresolved'""",
            tuple(expected)).fetchall()
    done = {k for k,state,rows in jobs if state=='validated' and rows==expected[k]}
    if len(done)!=len(jobs) or not all(b.identity_id in done for b in FCC.values()):
        raise ValueError('FCC has incomplete, conflicting or unexpected receipts. No files changed.')
    left = len(expected)-len(done)
    if left and not terminal_defer(home,left):
        raise ValueError(f'FCC has {left} archives outstanding. Wait for the FCC command to finish.')
    if left:
        print(f'FCC | confirmed terminal disk deferral | {left} archives stay pending',flush=True)
    else:
        print('FCC | 12 observation archives and 12 metadata tables validated',flush=True)


def fingerprint(path):
    if not os.path.lexists(path):
        return None
    info = checked(path).stat()
    return [info.st_dev,info.st_ino,info.st_mtime_ns,digest(path.read_bytes())]


def control_state(home):
    master = home/STATE/'parquet-master'
    paths = [master/'stop.json',master/'owner-controls.json',master/'latest.json',home/'SubstanceNet/OVERRIDES.md']
    state = [fingerprint(p) for p in paths]
    if not state[0] or (state[1] and load(paths[1])['settings'].get('action')=='pause'):
        raise RuntimeError('Owner pause or missing stop request. No conversion was started.')
    return state


def replacement(key,old,public):
    if key in NEW:
        if old is None or old==public:
            return public
        raise ValueError('Kept edited installed module '+key)
    if old is None:
        raise ValueError('Previous agent installation required for '+key)
    if key==SOURCES:
        return update_sources(old)
    return update(key,old,public)


def plan(archive,home,raw,rollback):
    files = json.loads(raw)
    if set(files)!=set(KEYS):
        raise ValueError('Unexpected FBI release manifest')
    if rollback:
        if rollback.parent!=home or not rollback.name.startswith(PREFIX) or rollback.resolve()!=rollback:
            raise ValueError('Use the private source backup from this ZIP')
        saved = load(rollback/'backup.json')
        if saved['manifest_sha256']!=digest(raw) or not set(saved['files']).issubset(KEYS):
            raise ValueError('Backup from a different installer')
    changes = []
    for key in reversed(KEYS) if rollback else KEYS:
        path = checked(home/destination(key))
        old = current(path)
        public = archive.read(key)
        if digest(public)!=files[key]:
            raise ValueError('Incorrect package bytes for '+key)
        if rollback:
            if key not in saved['files']:
                continue
            spec = saved['files'][key]
            new = checked(rollback/key).read_bytes() if spec['before'] else None
            if digest(new)!=spec['before'] or replacement(key,new,public)!=old or digest(old)!=spec['after']:
                raise ValueError('Changed source or invalid backup for '+key)
        else:
            new = replacement(key,old,public)
        if new==old:
            continue
        if new is not None:
            compile(new,key,'exec')
        changes.append(Change(key,path,old,new,stat.S_IMODE(path.stat().st_mode)&0o777 if old is not None else 0o600))
    return changes


PROBE = """
import sys,json
from pathlib import Path
stage,home,package=map(Path,sys.argv[1:4])
sys.path[:0]=[str(stage/'SubstanceNet'),str(home/'SubstanceNet'),str(home/'SubstanceNet_Next_Review_04'),
              str(home/'substancenet-runtime'),str(package)]
import next_agent
next_agent.__path__.insert(0,str(stage/'SubstanceNet_Next_Review_04/next_agent'))
from apply_fbi import run_local
sys.exit(run_local(home,sys.argv[4],json.loads(sys.argv[5])))
"""


def run_local(home,mode,expected):
    from substancenet_master_coverage import collect_file_coverage, _readonly, _metadata
    from next_agent.original_outcomes import OriginalReferences
    work = workspace(home)
    def unchanged():
        if control_state(home)!=expected:
            raise RuntimeError('Owner controls or run changed. No further FBI work.')
    unchanged()
    failures = []
    if mode in ('preview','apply'):
        import pyarrow.parquet
        from fbi_inputs import Inputs
        import substancenet_master_fbi_links as links
        import substancenet_master_sources as sources
        if not hasattr(sources,'_fbi_archives'):
            raise ValueError('Source-map integration is missing')
        if mode=='preview':
            print('Checked FBI modules and retained master imports.',flush=True)
            return 0
        failures = links.associate(work,Inputs(home,work,unchanged),unchanged)
    if mode!='restore':
        unchanged()
    result = collect_file_coverage(work,force=True)
    if result.get('state')!='measured':
        raise ValueError(result.get('issue') or 'No measured file coverage')
    if mode=='apply':
        with _readonly(work/'file-coverage.sqlite3') as db:
            refs = _metadata(db,'fbi_references',{'tables':{},'documents':{}})
        accepted = set(refs['tables'])
        with _readonly(work/'parallel_batches.sqlite3') as db:
            def validated(task):
                return db.execute("SELECT 1 FROM jobs WHERE task_id=? AND state='validated' AND "
                                  +links.CANONICAL+' LIMIT 1',(task,)).fetchone() is not None
            resolved = OriginalReferences(work).resolved(accepted,validated)
        if set(resolved)!=accepted:
            raise ValueError('Controller and file coverage disagree on the accepted FBI IDs')
        mapping = links.source_links(work)
        rows = sum(r['rows'] for r in refs['tables'].values())
        count = sum(len(r['parts']) for r in refs['tables'].values())
        if count!=len(mapping) or sum(r['rows'] for r in mapping.values())!=rows:
            raise ValueError('FBI coverage and row links disagree')
        for entry in mapping.values():
            for ordinal in (1,entry['rows']):
                source = links.locate(entry,ordinal)
                if not 1<=source['source_record_number']<=links.BY_TABLE[entry['archive_table_id']].rows:
                    raise ValueError('Position outside the original archive')
        complete = (len(accepted),count,rows,len(refs['documents']))==(8,15,1103223,1)
        print('FBI map |',work/links.FILE,flush=True)
        print(f'FBI total | {len(accepted)}/8 ZIPs | {count}/15 retained parts | {rows:,} rows linked '
              f'| {len(refs["documents"])}/1 layout archive | 0 observation rows added',flush=True)
        if not complete and not failures:
            failures = ['incomplete coverage']
    f,t = result['files'],result['tables']
    print(f"Files | {f['completed']:,}/{f['total']:,} complete | {f['pending']} pending "
          f"| {f['partial']} partial | {f['blocked']} blocked",flush=True)
    print(f"Tables | {t['with_output_evidence']:,} with evidence | {t['pending']} pending "
          f"| {t['blocked']} blocked",flush=True)
    if failures:
        print('FBI pending |',', '.join(failures),'| successful associations retained',flush=True)
        return 3
    return 0


def probe(home,mode,package,state,changes=()):
    with tempfile.TemporaryDirectory(prefix='.fbi-import-',dir=home) as tmp:
        for change in changes:
            path = Path(tmp)/change.path.relative_to(home)
            path.parent.mkdir(exist_ok=True,parents=True)
            path.write_bytes(change.new)
        result = subprocess.run([sys.executable,'-IB','-X',f'pycache_prefix={tmp}/bytecode',
            '-c',PROBE,tmp,home,package,mode,json.dumps(state)],cwd=tmp,stdin=subprocess.DEVNULL)
        if result.returncode and not (mode=='apply' and result.returncode==3):
            raise RuntimeError('FBI '+mode+' failed. See preceding log.')
        return result.returncode


def deploy(home,archive,apply,rollback):
    package = Path(archive.filename).resolve(strict=True)
    raw = archive.read(MANIFEST)
    with stopped(home):
        state = control_state(home)
        work = workspace(home)
        if not rollback:
            fcc_finished(home,work)
        changes = plan(archive,home,raw,rollback)
        if not rollback:
            probe(home,'preview',package,state,changes)
        print('FBI source files to change |',len(changes),flush=True)
        if not apply:
            print('Preview only. No changes made.',flush=True)
            return 0
        for root in (home,work):
            if shutil.disk_usage(root).free < 640*1024**2:
                raise ValueError('Insufficient free space for stopped FBI update on '+str(root))
        if not rollback and changes:
            backup(home,raw,changes)
        committed = []
        try:
            for item in changes:
                if control_state(home)!=state:
                    raise RuntimeError('Owner controls changed')
                commit(item)
                committed.append(item)
            if any(current(c.path)!=c.new for c in changes):
                raise ValueError('FBI installation changed during deployment')
            code = probe(home,'rollback' if rollback else 'apply',package,state)
        except BaseException:
            for change in reversed(committed):
                commit(change.reverse())
            if committed:
                probe(home,'restore',package,state)
            raise
        print('FBI '+('rollback' if rollback else 'attention' if code else 'complete')
              +' | controller stopped | 0 model requests',flush=True)
        return code


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--apply',action='store_true',help='install and attach verified original archive row associations')
    parser.add_argument('--rollback',type=Path,metavar='BACKUP',help='restore reviewed source backup and refresh coverage')
    args = parser.parse_args()
    os.umask(0o077)
    try:
        with ZipFile(sys.argv[0]) as archive:
            rollback = args.rollback.expanduser().absolute() if args.rollback else None
            return deploy(Path.home().resolve(),archive,args.apply,rollback)
    except (BadZipFile,OSError,TypeError,ValueError,IndexError,KeyError,RuntimeError,sqlite3.Error,
            SyntaxError,subprocess.SubprocessError) as error:
        sys.exit('FBI update stopped. '+str(error))


if __name__=='__main__':
    sys.exit(main())
