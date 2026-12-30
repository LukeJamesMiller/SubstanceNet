"""Write the final nine source metadata objects with the stopped master."""
import argparse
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
from fcc_space import _readonly
from profile_routes import BATCH, DISPATCH, READER, RECONCILE, extend
import run_fcc_remaining as master
from substancenet_master_profiles import BINDINGS, family, REV
from transport_release import _require

BASE = 'runtime/SubstanceNet/'
ROWS = (5,11,49,36,61)
PEERS = {
    'row-36-table-5fd6e896c35064300d3a326e':'BEA XML definitions',
    'row-36-table-e405c93e10978a063f891ec5':'BEA all-areas CSV',
    'row-61-table-4577afdf592732b99fa84146':'NOAA reviewed mean temperatures',
    'row-61-table-1cc9daebecb8280d17586a82':'NOAA mean temperatures',
}

PROBE = """
import json,sqlite3,sys
from pathlib import Path
stage,repo,work = map(Path,sys.argv[1:4])
sys.path[:0] = [str(stage),str(repo),str(repo.parent/'substancenet-runtime')]
from substancenet_master_dispatch import discover_configurations
from substancenet_master_batch import selected_table
from substancenet_master_profiles import family,BINDINGS
from substancenet_master_reconcile import matches_schema
db=sqlite3.connect((work/'inputs/catalog.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=30)
for row in sorted({b.row for b in BINDINGS.values()}):
    keys=[k for k,b in BINDINGS.items() if b.row==row]
    configs=discover_configurations(db,repo,work,source_rows=(row,),table_ids=keys)
    for task in keys:
        found=db.execute("SELECT payload FROM records WHERE catalog='tables' AND source_row=? AND identity=?",
                         (row,task)).fetchall()
        if len(found)!=1:
            raise ValueError('Expected exactly one catalog table '+task)
        t=json.loads(found[0][0])
        if [cfg['family'] for cfg in configs if selected_table(t,cfg)]!=[family(row)]:
            raise ValueError('Missing or ambiguous profile reader for '+task)
        b=BINDINGS[task]
        desc=dict(metadata=dict(census_table=t),source_occurrence_id=b.asset_id,artifact=dict(sha256=b.sha256),
                  schema_id=task+'-profile-v1' if row in (5,11,36) else b.schema_id)
        if not matches_schema(desc,task,row,b.schema_id):
            raise ValueError('Profile schema association failed for '+task)
db.close()
"""


def progress(work):
    with _readonly(work/'file-coverage.sqlite3') as db:
        counts = json.loads(db.execute("SELECT value FROM metadata WHERE key='summary'").fetchone()[0])
        todo = db.execute("""SELECT a.source_row,t.table_id,t.asset_id,t.identity_conflict FROM assets a
            JOIN tables t USING(asset_id) LEFT JOIN journal_tables j USING(table_id)
            LEFT JOIN linked_tables l USING(table_id)
            WHERE a.state IN ('pending','partial','blocked') AND NOT COALESCE(j.complete,0)
            AND NOT COALESCE(l.complete,0) AND NOT COALESCE(l.reference,0) ORDER BY a.source_row,t.table_id""").fetchall()
        peers = {key for key in PEERS if db.execute("""SELECT 1 FROM tables t LEFT JOIN journal_tables j
                 USING(table_id) LEFT JOIN linked_tables l USING(table_id)
                 WHERE t.table_id=? AND NOT t.identity_conflict AND
                 (COALESCE(j.complete,0) OR COALESCE(l.complete,0))""",(key,)).fetchone()}
    f,t = counts['files'],counts['tables']
    print(f"Files | {f['completed']:,}/{f['total']:,} complete | {f['pending']} pending "
          f"| {f['partial']} partial | {f['blocked']} blocked",flush=True)
    print(f"Tables | {t['with_output_evidence']:,} with evidence | {t['pending']} pending "
          f"| {t['blocked']} blocked",flush=True)
    for row,key,asset,conflict in todo:
        if key not in BINDINGS:
            print('Outside this conversion |',key,flush=True)
        else:
            b = BINDINGS[key]
            _require((row,asset,conflict)==(b.row,b.asset_id,0),'Unexpected catalog association for '+key)
    print(f'BEA and NOAA | {len(peers)}/4 related tables with output evidence',flush=True)
    for key in PEERS.keys()-peers:
        print('Check related data |',PEERS[key],key,flush=True)
    return {item[1] for item in todo},f['total']-f['completed'],t['pending']+t['blocked']


def accepted(work):
    slots = ','.join('?' for _ in BINDINGS)
    with _readonly(work/'parallel_batches.sqlite3') as db:
        jobs = db.execute(f"""SELECT task_id,family,state,rows,bytes FROM jobs WHERE task_id IN ({slots})
            AND family NOT LIKE '%-private-pilot' AND family NOT LIKE '%-private-unresolved'""",
            tuple(BINDINGS)).fetchall()
    done = set()
    for key,group,state,count,size in jobs:
        _require(key not in done and group==family(BINDINGS[key].row),'Conflicting journal for '+key)
        _require(state=='validated' and count==1 and size>0,
                 f'{key} has state {state} and {count} rows. No automatic retry.')
        done.add(key)
    return done


def pending(work):
    open_ids,files,tables = progress(work)
    done = accepted(work)
    remaining = set(BINDINGS)-done
    _require(open_ids.intersection(BINDINGS)==remaining,
             'Coverage and profile receipts differ. No completed data will be overwritten.')
    print(f'Profile records | {len(done)}/9 validated | {len(remaining)} remaining',flush=True)
    return remaining,files,tables


def source_map_status(home,work):
    """Read only the active manifest and filesystem counters. Do not build a new map."""
    print(f'Free bytes | primary {shutil.disk_usage(home).free:,} | data {shutil.disk_usage(work).free:,}',flush=True)
    try:
        manifest = load(work/'master-entrypoint.json')
        files = manifest['files']
        size = sum(files[key]['size_bytes'] for key in ('index','documents','documents_csv','locators','unresolved'))
        print(f"Existing source map | {manifest['created_utc']} | {manifest['counts']['tables']:,} tables "
              f"| {size:,} bytes | map volume free {shutil.disk_usage(work/'source-map').free:,} bytes",flush=True)
    except (OSError,ValueError,KeyError,TypeError):
        print('Existing source map size unavailable. No assembly requested.',flush=True)


def install(home,work,package,unchanged,apply):
    repo = home/'SubstanceNet'
    updates = []
    raw = package.read('PROFILE_MANIFEST.json')
    hashes = json.loads(raw)
    with tempfile.TemporaryDirectory(prefix='.sn-profiles-',dir=home) as tmp:
        stage = Path(tmp)
        for name in (READER,BATCH,DISPATCH,RECONCILE):
            path = checked(repo/name)
            old = current(path)
            if name==READER:
                new = package.read(name)
                _require(old in (None,new),'Existing profile module differs. Kept local code.')
            else:
                _require(old is not None,'Missing installed '+name)
                new = extend(name,old)
                if digest(old)==hashes[name]['before']:
                    _require(digest(new)==hashes[name]['after'],'Unexpected staged '+name)
            if name==READER:
                _require(digest(new)==hashes[name]['after'],'Unexpected profile reader')
            (stage/name).write_bytes(new)
            if new != old:
                mode = stat.S_IMODE(path.stat().st_mode) if old is not None else 0o600
                updates.append(Change(BASE+name,path,old,new,mode))
        args = [sys.executable,'-IB','-c',PROBE,str(stage),str(repo),str(work)]
        test = subprocess.run(args,cwd=tmp,text=True,capture_output=True,timeout=90)
        if test.returncode:
            raise ValueError('profile staged reader check failed. '+test.stderr[-700:])
    print(f'Profiles | 9 exact selector routes | {len(updates)} source files to update',flush=True)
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


def run(home,package,apply):
    controller = str(home/'SubstanceNet/substancenet')
    with stopped(home,wait_seconds=45) as marker:
        work = master.workspace(home,{})
        unchanged = master.checkpoint(home,marker)
        _require(load(work/'inputs/input_inventory.json')['evidence_revision']==REV,'Unexpected frozen census')
        remaining,files,tables = pending(work)
        if not remaining:
            source_map_status(home,work)
            print('No unconverted profile objects. Controller stopped.',flush=True)
            return 3 if files or tables else 0
        if apply:
            _require(min(shutil.disk_usage(p).free for p in (home,work))>=640*master.MIB,
                     'Insufficient free space for a stopped reader update')
        install(home,work,package,unchanged,apply)
        if not apply:
            print('Preview only. No conversion requested.')
            return 0
        unchanged()
        master.fcc_reporting.sync(home)
        unchanged()
        overrides = master.fingerprint(home/'SubstanceNet/OVERRIDES.md')
    for row in ROWS:
        keys = sorted(key for key in remaining if BINDINGS[key].row==row)
        if not keys:
            continue
        with stopped(home,wait_seconds=45) as marker:
            unchanged()
            _require(master.workspace(home,{})==work and set(BINDINGS)-accepted(work)==remaining,
                     'Run or profile journal changed between groups')
            command = [controller,'convert','--workers',str(len(keys)),'--target-free-gib','0',
                       '--source-row',str(row)]
            for task in keys:
                command.extend(['--table-id',task])
            print(f'Profile source {row:02d} | {len(keys)} selected | {len(remaining)} remaining',flush=True)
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
            now = set(BINDINGS)-accepted(work)
            if code or now!=remaining-set(keys):
                progress(work)
                print(f'Profile attention | exit {code} | remaining {sorted(now)} | controller stopped',flush=True)
                return code or 3
            remaining = now
            print(f'Profile source {row:02d} | {len(keys)} metadata rows validated',flush=True)
    with stopped(home,wait_seconds=45):
        unchanged()
        remaining,files,tables = pending(work)
        source_map_status(home,work)
        if remaining or files or tables:
            print('Conversion coverage incomplete. Controller stopped.',flush=True)
            return 3
        print('Profiles | 9 metadata rows | 0 observation rows added | controller stopped',flush=True)
        print('Conversion coverage complete. Final master and source map assembly not requested.',flush=True)
        return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--run',action='store_true',help='install the reader and convert only outstanding profiles')
    args = parser.parse_args()
    os.umask(0o077)
    try:
        with ZipFile(sys.argv[0]) as package:
            return run(Path.home().resolve(),package,args.run)
    except (OSError,ValueError,TypeError,KeyError,IndexError,sqlite3.Error,RuntimeError,
            SyntaxError,subprocess.SubprocessError,BadZipFile) as error:
        sys.exit('Profiles stopped. '+str(error))


if __name__ == '__main__':
    sys.exit(main())
