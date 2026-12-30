"""Install the HRSA receipt reader and run only the five outstanding metadata selectors."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
from zipfile import ZipFile, BadZipFile

from apply_drain import backup
from apply_format_support import Change, checked, commit, current, digest, load, stopped
from hrsa_routes import BATCH, DISPATCH, READER, extend
import run_fcc_remaining as master
from substancenet_master_hrsa import BINDINGS, FAMILY, REV
from transport_release import _require

TIMES = 'row-27-table-f2cd5001828b5786551e08d0'
TARGETS = {k:(FAMILY,1) for k in BINDINGS}
TARGETS[TIMES] = ('row-27-json',4)
BASE = 'runtime/SubstanceNet/'

PROBE = """
import json,sqlite3,sys
from pathlib import Path
stage,repo,work = map(Path,sys.argv[1:4])
sys.path[:0] = [str(stage),str(repo),str(repo.parent/'substancenet-runtime')]
from substancenet_master_dispatch import discover_configurations
from substancenet_master_batch import selected_table
from substancenet_master_hrsa import selects, BINDINGS
keys=json.loads(sys.argv[4])
db=sqlite3.connect((work/'inputs/catalog.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=30)
configs=discover_configurations(db,repo,work,source_rows=(27,),table_ids=tuple(keys))
for task, (family,count) in keys.items():
    found=db.execute("SELECT payload FROM records WHERE catalog='tables' AND source_row=27 AND identity=?",(task,)).fetchall()
    if len(found)!=1:
        raise ValueError('Expected one HRSA selector '+task)
    t=json.loads(found[0][0])
    if [cfg['family'] for cfg in configs if selected_table(t,cfg)]!=[family]:
        raise ValueError('Missing or ambiguous HRSA reader for '+task)
    if task not in BINDINGS and (t.get('asset_id')!='row-27-asset-74ea75eccd3a7a491ab85747' or
            t.get('json_container')!='reused_capture_timestamps' or t.get('row_count')!=4):
        raise ValueError('Unexpected HRSA capture report')
db.close()
"""


def tasks(work):
    with closing(sqlite3.connect((work/'parallel_batches.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=30)) as db:
        slots = ','.join('?' for _ in TARGETS)
        rows = db.execute(f"""SELECT task_id,family,state,rows,bytes FROM jobs
            WHERE task_id IN ({slots}) AND family NOT LIKE '%-private-pilot'
            AND family NOT LIKE '%-private-unresolved'""",tuple(TARGETS)).fetchall()
    seen = {}
    for task,family,state,count,size in rows:
        expected,n = TARGETS[task]
        _require(task not in seen and family==expected, 'Ambiguous HRSA journal for '+task)
        if state=='validated':
            _require(count==n and size>0, 'Unexpected validated rows or bytes for '+task)
        elif task!=TIMES or state!='failed':
            raise ValueError('Review existing '+state+' result for '+task+'. No automatic retry.')
        seen[task] = state
    return seen


def groups(seen):
    pending = [key for key in TARGETS if key not in seen]
    if pending:
        yield pending,False
    if seen.get(TIMES)=='failed':
        yield [TIMES],True


def install(home,work,package,unchanged,apply):
    repo = home/'SubstanceNet'
    updates = []
    raw = package.read('HRSA_MANIFEST.json')
    hashes = json.loads(raw)
    with tempfile.TemporaryDirectory(prefix='.sn-hrsa-',dir=home) as tmp:
        stage = Path(tmp)
        for name in (READER,BATCH,DISPATCH):
            path = checked(repo/name)
            old = current(path)
            if name==READER:
                new = package.read(name)
                _require(old in (None,new),'Existing HRSA module differs. Kept local code.')
            else:
                _require(old is not None,'Missing installed '+name)
                new = extend(name,old)
                if digest(old)==hashes[name]['before']:
                    _require(digest(new)==hashes[name]['after'],'Unexpected staged '+name)
            if name==READER:
                _require(digest(new)==hashes[name]['after'],'Unexpected HRSA reader')
            (stage/name).write_bytes(new)
            if new != old:
                mode = stat.S_IMODE(path.stat().st_mode) if old is not None else 0o600
                updates.append(Change(BASE+name,path,old,new,mode))
        args = [sys.executable,'-IB','-c',PROBE,str(stage),str(repo),str(work),json.dumps(TARGETS)]
        test = subprocess.run(args,cwd=tmp,text=True,capture_output=True,timeout=90)
        if test.returncode:
            raise ValueError('HRSA staged reader check failed. '+test.stderr[-700:])
    print(f'HRSA | 5 exact selector routes | {len(updates)} source files to update',flush=True)
    if not apply or not updates:
        return
    unchanged()
    backup(home,raw,updates)
    applied = []
    try:
        for change in updates:
            unchanged()
            commit(change)
            applied.append(change)
        _require(all(current(c.path)==c.new for c in applied),'Installed files changed')
    except BaseException:
        for change in reversed(applied):
            commit(change.reverse())
        raise


def setup(home):
    work = master.workspace(home,{})
    _require(load(work/'inputs/input_inventory.json')['evidence_revision']==REV,'Unexpected frozen census')
    todo,done = master.status(work)
    _require(not todo,'FCC still pending. Leave this command until FCC finishes.')
    return work,done


def run(home,package,apply):
    controller = str(home/'SubstanceNet/substancenet')
    with stopped(home,wait_seconds=45) as marker:
        work,done = setup(home)
        unchanged = master.checkpoint(home,marker)
        state = tasks(work)
        master.summary(home,work,done)
        if all(state.get(t)=='validated' for t in TARGETS):
            print('HRSA | all 5 metadata selectors already validated | no changes', flush=True)
            return 0
        if apply:
            _require(min(shutil.disk_usage(p).free for p in (home,work))>=640*master.MIB,
                     'Insufficient free space for a stopped reader update')
        install(home,work,package,unchanged,apply)
        if not apply:
            print('HRSA | preview only | no conversion requested')
            return 0
        unchanged()
        master.fcc_reporting.sync(home)
        unchanged()
        overrides = master.fingerprint(home/'SubstanceNet/OVERRIDES.md')
    for ids,retry in groups(state):
        with stopped(home,wait_seconds=45) as marker:
            unchanged()
            _require(master.workspace(home,{})==work and tasks(work)==state,'Run or HRSA journal changed')
            command = [controller,'convert','--workers',str(min(len(ids),4)),
                       '--target-free-gib','0','--source-row','27']
            if retry:
                command.append('--retry-failed')
            for task in ids:
                command.extend(['--table-id',task])
            print(f'HRSA | {len(ids)} selected | retry failed timestamps {retry}',flush=True)
        unchanged()
        code = subprocess.run(command,cwd=home).returncode
        if os.path.lexists(marker) or master.action(home) in ('pause','stop'):
            raise RuntimeError('Stop or pause received. No further conversion requested.')
        subprocess.run([controller,'stop'],cwd=home,check=True)
        with stopped(home,wait_seconds=45) as marker:
            _require(master.workspace(home,{})==work and
                     master.fingerprint(home/'SubstanceNet/OVERRIDES.md')==overrides,
                     'Run or owner instructions changed')
            unchanged = master.checkpoint(home,marker)
            state = tasks(work)
            missing = [task for task in ids if state.get(task)!='validated']
            if code or missing:
                master.summary(home,work,done)
                print(f'HRSA attention | exit {code} | unconfirmed {missing} | controller stopped',flush=True)
                return code or 3
    with stopped(home,wait_seconds=45):
        unchanged()
        final = tasks(work)
        _require(all(final.get(task)=='validated' for task in TARGETS),'Incomplete HRSA journal')
        master.summary(home,work,done)
        print('HRSA metadata | 4 HTTP header rows | 4 capture timestamp strings | '
              '0 designation rows added | controller stopped',flush=True)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--run',action='store_true',help='install and run pending HRSA metadata selectors')
    args = parser.parse_args()
    os.umask(0o077)
    try:
        with ZipFile(sys.argv[0]) as package:
            return run(Path.home().resolve(),package,args.run)
    except (OSError,ValueError,TypeError,KeyError,IndexError,sqlite3.Error,RuntimeError,
            SyntaxError,subprocess.SubprocessError,BadZipFile) as error:
        sys.exit('HRSA stopped. '+str(error))


if __name__ == '__main__':
    sys.exit(main())
