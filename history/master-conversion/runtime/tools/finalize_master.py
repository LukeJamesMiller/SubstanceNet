"""Finalize the stopped private SubstanceNet master and optionally transfer it to Drive."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import traceback
from zipfile import ZipFile

from apply_format_support import STATE, TASK, checked, load, stopped
from master_volumes import MIB, encoded, local, one_file, prepare, readonly, require, save, signature
from master_drive import deliver, drive_connection

RUN = '20261215T192551Z-parquet-master-118f5e67'
REV = '6dd302787fbf6995ac15d32c2b5fc8e37192d8e3'
FOLDER = 'SubstanceNet-Master-first-2025-12-118f5e67'
FILES,TABLES = 34976,102136


def workspace(home):
    state = home/STATE/'parquet-master'
    saved = load(state/'latest.json')
    root = Path(saved['work_directory'])
    require(saved['run_id']==RUN and saved['input_revision']==REV and saved['task_key']==TASK
            and Path(saved['task_directory'])==state/TASK and root.resolve()==root and root.name==TASK
            and root.parent.name=='parquet-master' and checked(root/'.parallel-coordinator.lock').is_file()
            and load(root/'inputs/input_inventory.json')['evidence_revision']==REV,
            'Expected the stopped, completed master for '+RUN)
    mount = root/'private-staging/home-output'
    require(mount.resolve()==mount and mount.is_mount()
            and mount.stat().st_dev==home.stat().st_dev!=root.stat().st_dev,
            'Master output volume is not mounted')
    return root


def checkpoint(home,stop,directory):
    control = stop.parent/'owner-controls.json'
    if control.is_file():
        require(load(control)['settings'].get('action')!='pause','Owner pause in effect')
    paths = [stop,control,stop.parent/'latest.json',home/'SubstanceNet/OVERRIDES.md']
    def status():
        return [signature(checked(p).stat()) if p.exists() else None for p in paths]
    previous = status()
    def active():
        require(not (directory/'PAUSE').exists(),'Transfer paused. Remove the private PAUSE file to resume.')
        require(status()==previous,'Owner controls or run changed. Transfer stopped.')
    return active


def coverage(work):
    with readonly(work/'file-coverage.sqlite3') as db:
        counts = json.loads(db.execute("SELECT value FROM metadata WHERE key='summary'").fetchone()[0])
        ids = {row[0] for row in db.execute("""SELECT t.table_id FROM tables t
              LEFT JOIN journal_tables j USING(table_id) LEFT JOIN linked_tables l USING(table_id)
              WHERE COALESCE(j.complete,0) OR COALESCE(l.complete,0)""")}
    f,t = counts['files'], counts['tables']
    require(f['completed']==f['total']==FILES and t['with_output_evidence']==len(ids)==TABLES and
            not any((f['partial'],f['pending'],f['blocked'],t['pending'],t['blocked'])),
            'Conversion coverage differs from the completed checkpoint. No transfer.')
    return ids


def fingerprint(work):
    paths = ('master-entrypoint.json','parallel_batches.sqlite3','parallel_batches.sqlite3-wal',
             'output-reconciliation.jsonl','inputs/input_inventory.json','inputs/catalog.sqlite3',
             'inputs/catalog.sqlite3-wal','fbi-archive-associations-v1.json',
             'acs-2016-alaska-county-reference.json')
    return {p:list(signature((work/p).stat())) if (work/p).exists() else None for p in paths}


def assemble(home,work,directory,sources,active):
    active()
    coverage(work)
    saved = directory/'assembled.json'
    prior = load(work/'master-entrypoint.json')
    size = sum(info['size_bytes'] for info in prior['files'].values())
    volume = shutil.disk_usage(work/'source-map').free
    print(f'Map | {prior["counts"]["tables"]:,} previous tables | {size:,} bytes | {volume:,} bytes free')
    require(min(shutil.disk_usage(path).free for path in (home,work))>768*MIB,'Low local working space')
    if saved.is_file():
        record = load(saved)
        require(record['input']==fingerprint(work) and record['generation']==prior['generation'],
                'Inputs or published map changed since assembly. Existing Drive files kept.')
        print('Map | reusing the assembled generation')
    else:
        require(volume>=size+704*MIB,'Insufficient space to replace the source map safely')
        print('Assembling the row-to-source map from existing receipts. Controller stopped.',flush=True)
        # The older implementation of verify_master_product did field tracing.
        # Never invoke that version. The portable inventory checks IDs and sizes below.
        verify = getattr(sources,'verify_master_product',None)
        use_report = verify is not None and 'trace' not in verify.__code__.co_names
        if use_report:
            report = verify(work)
            print('Assembly |',report['state'],'|',report['counts'],flush=True)
            for issue in report.get('issues',[]):
                print('Assembly issue |',str(issue)[:350])
        else:
            sources.build_source_document_map(work)
        active()
        entry = load(work/'master-entrypoint.json')
        issues = local(work,entry['files']['unresolved']['path'])
        if entry['counts']['unresolved_tables']:
            with issues.open(encoding='utf-8') as stream:
                for n,line in enumerate(stream):
                    if n>=8:
                        break
                    print('Unresolved |',line.strip()[:420])
        require(entry['result']['state']=='prepared' and entry['counts']['unresolved_tables']==0,
                'Missing row-to-document links. No Drive upload.')
        if use_report:
            require(report['state']=='master_ready' and report['input_revision']==REV and not report['missing_table_locators']
                    and not report['unavailable_members'],'Assembled master is incomplete. No Drive upload.')
        record = dict(input=fingerprint(work),generation=entry['generation'],native_report=use_report)
        save(saved,record)
    return record


def identify(objects,directory):
    h = hashlib.sha256()
    for obj in objects:
        h.update(encoded((obj.name,obj.size)))
        for member in obj.members:
            if member.path.parent==directory:
                h.update(hashlib.sha256(member.path.read_bytes()).digest())
            else:
                h.update(encoded((member.name,member.identity,member.sha256)))
    return h.hexdigest()


def finalize(home,work,directory,record,active,package,upload):
    entry = load(work/'master-entrypoint.json')
    require(entry['input_revision']==REV and entry['private'] and not entry['public_release_ready']
            and entry['generation']==record['generation'] and entry['counts']['unresolved_tables']==0,
            'Unexpected source map or input revision')
    ids = coverage(work)
    totals,objects = prepare(home,work,directory,entry,ids,active,include_report=record['native_report'])
    require(totals['mapped_catalog_ids']==TABLES,'Unexpected catalog total')
    summary = dict(run=RUN,revision=REV,generation=entry['generation'],complete_files=FILES,
                   documents=entry['counts']['documents'],**totals)
    print(f'MASTER READY | {FILES:,} files | {TABLES:,} catalog IDs | {totals["tables"]:,} scan tables '
          f'| {totals["fbi_archive_associations"]} FBI archive links | {totals["cms_occurrence_associations"]} CMS links '
          f'| {totals["rows"]:,} mapped rows',flush=True)
    for name in ('read_master.py','README.txt'):
        target = directory/name
        target.write_bytes(package.read(name))
        objects.insert(0,one_file(target))
    final = directory/'master-finalization.json'
    save(final,dict(summary,state='master_ready',public_release_ready=False,
                    map_created_utc=entry['created_utc'],unresolved_tables=0,
                    drive_members='members.csv',source_index='source-documents.sqlite3',
                    source_map_extra_files='source-map-extras.tar',folder_name=FOLDER))
    objects.insert(0,one_file(final))
    plan = identify(objects,directory)
    size = sum(obj.size for obj in objects)
    print(f'Portable master | {size:,} bytes ({size/2**30:.2f} GiB) before COMPLETE.json '
          f'| {totals["parquet_members"]:,} Parquet files | {totals["referenced_members"]:,} by reference')
    print('Local master |',work/'master-entrypoint.json')
    print('Local summary |',final,flush=True)
    def guard():
        active()
        require(fingerprint(work)==record['input'],'Source metadata changed during delivery')
    guard()
    if not upload:
        print('Local assembly complete. Drive delivery not selected.')
        return
    adapter = drive_connection(home,directory)
    deliver(adapter,directory,FOLDER,plan,objects,summary,guard)


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--drive',action='store_true',help='assemble, then copy to the approved private Drive')
    group.add_argument('--assemble-only',action='store_true',help='assemble with no network transfer')
    args = parser.parse_args()
    os.umask(0o077)
    home = Path.home().resolve()
    directory = home/'.substancenet-private'/('drive-master-'+TASK)
    directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    require(directory.resolve()==directory and directory.stat().st_uid==os.getuid() and
            not directory.stat().st_mode & 0o077,'Private state directory required')
    sys.path[1:1] = [str(home/'SubstanceNet'),str(home/'substancenet-runtime')]
    with ZipFile(sys.argv[0]) as package, stopped(home,wait_seconds=45) as marker:
        work = workspace(home)
        active = checkpoint(home,marker,directory)
        import cms_source_update
        active()
        cms_source_update.preflight(work,coverage(work),load(work/'master-entrypoint.json'))
        cms_source_update.install(home,package,active)
        import importlib
        importlib.invalidate_caches()
        import substancenet_master_sources as sources
        sources = importlib.reload(sources)
        require('cms_parts' in sources.build_source_document_map.__code__.co_varnames,
                'The updated source map module did not load')
        require(sources.EVIDENCE_REVISION==REV and hasattr(sources,'_fbi_archives'),
                'The installed source-map builder lacks the accepted FBI associations')
        record = assemble(home,work,directory,sources,active)
        with checked(work/'source-map.lock').open('rb') as lock:
            fcntl.flock(lock,fcntl.LOCK_SH)
            finalize(home,work,directory,record,active,package,args.drive)
    return 0


if __name__=='__main__':
    try:
        sys.exit(main())
    except Exception as error:
        point = traceback.extract_tb(error.__traceback__)[-1]
        print(f'STOPPED | {type(error).__name__} | {Path(point.filename).name} line {point.lineno}',flush=True)
        if isinstance(error,(ValueError,RuntimeError,KeyError,OSError,ImportError)) and 'access_token' not in str(error) and 'https://' not in str(error):
            print(str(error)[:460],flush=True)
        print('No completion claimed. Keep the local master and the transfer receipts.',flush=True)
        sys.exit(1)

