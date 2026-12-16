"""The existing substancenet owner CLI, routed to the replacement workflow."""
import fcntl
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

from .state import now, read, write, same_process, process_identity
from .retained import _run_totals, EPOCH
from .reporting import interval, terminal, disk_sample


def legacy_modules(repository, runtime):
    for path in (runtime, repository):
        if str(path) not in sys.path:
            sys.path.insert(0, str(path))
    import substancenet_master_control as legacy
    return legacy


def lock_held(state):
    path = Path(state) / 'supervisor.lock'
    if not path.is_file():
        return False
    with path.open('rb') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        fcntl.flock(lock, fcntl.LOCK_UN)
    return False


def coordinator_live(work, task):
    """Recognize both the tested Review 03 pool and its successor.

    Older receipts lack kernel start identity: verify the exact operation ID in
    the live coordinator environment.
    Never print the environment or treat an old PID as a current worker.
    """
    active = read(task / 'next-review03/active-conversion.json', {})
    progress = read(work / 'progress.json', {})
    pid = active.get('pid')
    operation = active.get('operation_id')
    if not pid or not operation or not process_identity(pid):
        return None, progress
    if active.get('start_identity'):
        alive = same_process(active)
    else:
        try:
            alive = ('SUBSTANCENET_MASTER_OPERATION_ID=' + operation).encode() in Path(f'/proc/{pid}/environ').read_bytes().split(b'\0')
        except OSError:
            alive = False
    return (active if alive else None), progress


def status_document(state, requested=None):
    state = Path(state)
    receipt = read(state / 'parquet-master/latest.json', {})
    if not receipt.get('work_directory'):
        return {'state': 'not_started', 'observed_utc': now()}
    task, work = Path(receipt['task_directory']), Path(receipt['work_directory'])
    controller = read(task / 'next-agent/controller.json', {})
    controller_alive = same_process(controller)
    active, progress = coordinator_live(work, task)
    held = lock_held(state)
    current = bool(active and progress.get('operation_id') == active.get('operation_id'))
    current_progress = progress if current else {}
    review = read(task / 'next-review03/STATUS.json', {})
    saved = read(task / 'next-agent/STATUS.json', {})
    # Prefer the most recent real coverage measurement, not the last run's
    # immutable checkpoint or a later heartbeat carrying older coverage.
    options = [receipt.get('file_coverage', {}), review.get('saved_file_coverage', {}), saved.get('file_coverage', {})]
    coverage = max(options, key=lambda value: str(value.get('as_of') or ''))
    resources = dict(current_progress.get('resources', {}))
    if not active:
        resources.update(active_workers=0, process_pool_workers=0)
    result = {**saved, 'observed_utc': now(), 'run_id': receipt['run_id'], 'task_key': receipt['task_key'],
              'budget_epoch': EPOCH, 'input_revision': receipt['input_revision'], 'file_coverage': coverage,
              'source_document_map': receipt.get('source_document_map', saved.get('source_document_map', {})),
              'process': {'lock_held': held, 'controller_active': controller_alive and held,
                          'conversion_active': bool(active), 'stop_requested': (state / 'parquet-master/stop.json').exists()},
              'resources': resources, 'workers': current_progress.get('workers', []),
              'worker_checkpoint_utc': progress.get('updated_utc'),
              'counts': progress.get('counts', {}), 'conversion_invocation': progress.get('invocation', {}),
              'settings': requested or receipt.get('settings', {}), 'work_directory': str(work),
              'disk_free_bytes': disk_sample(work), 'worker_activity_as_of': progress.get('updated_utc') if current else now() if not active else None,
              'issues': progress.get('issues', [])}
    session=read(task/'next-agent/sessions'/('supervisor-'+receipt['run_id'])/'session.json',{})
    if session:
        result['saved_supervisor_route']={k:session.get(k) for k in ('model','effort','state')}
    if active:
        result.update(state='running' if resources.get('action') != 'pause' else 'paused_by_owner',
                      activity=current_progress.get('activity', 'Starting deterministic conversion'),
                      conversion=active)
    elif controller_alive and held:
        result.setdefault('state', 'running')
    elif held:
        result.update(state='other_workflow_active', activity='Shared supervisor lock is held; no replacement supervisor is started.')
    else:
        result['state'] = 'stopped' if result['process']['stop_requested'] else saved.get('state', review.get('state', receipt.get('state', 'stopped')))
        if result['state'] in ('running', 'working', 'starting', 'paused_by_owner'):
            result['state'] = 'not_running'
    if not (controller_alive and held):
        result['repair_counts'] = {'active': 0, **({'ready': saved['repair_counts']['ready']} if 'ready' in saved.get('repair_counts', {}) else {})}
        result['repair_counts_as_of'] = saved.get('repair_counts_as_of') if result['repair_counts'].get('ready') is not None else None
        result['repair_activity'] = 'no replacement engineering controller running'
    ledger = state / 'parquet-master/accounting' / EPOCH / 'spending.sqlite3'
    try:
        result['spending'] = _run_totals(ledger, receipt['run_id'])
        result['spending_as_of'] = now()
    except Exception as error:
        result['spending_issue'] = str(error)
        result.pop('spending', None); result.pop('spending_as_of', None)
    return result


def display(document):
    coverage = document.get('file_coverage', {})
    files = coverage.get('files', {})
    resources = document.get('resources', {})
    settings = document.get('settings', {})
    spending = document.get('spending', {})
    print(f"MASTER {document.get('state')} | {document.get('observed_utc')}\nRun: {document.get('run_id', 'none')}")
    if files:
        print(f"Files: ~{coverage.get('completed_percent')}% ({files.get('completed'):,}/{files.get('total'):,}); pending {files.get('pending')}, partial {files.get('partial')}, blocked {files.get('blocked')} | measured {coverage.get('as_of')}")
    print(f"Workers: {resources.get('active_workers', 'unknown')} active / {settings.get('requested_workers', '?')} requested; engineering: {document.get('repair_activity', 'not running')}")
    print(f"Activity: {document.get('activity', '')}")
    if document.get('saved_supervisor_route'):
        route=document['saved_supervisor_route'];print(f"Saved supervisor route: {route.get('model')} / {route.get('effort')} ({route.get('state')}); ordinary engineering: gpt-6.2-sol")
    problem_view=document.get('problems',{})
    if problem_view:
        print('Problems: '+json.dumps(problem_view.get('counts',{}))+' | queued conversions: '+str(document.get('queued_conversion_count',0)))
        for problem in problem_view.get('deferred',[]):
            print(f"Deferred {problem['id']} | {problem.get('question_id') or 'question pending'} | {problem['failed_attempts']}/{problem['limit']} failed attempts")
    admission=document.get('repair_admission',{})
    if admission.get('mode'):
        print(f"Repair mode: {admission['mode']} | {admission.get('pending_fix_count','?')} pending fixes")
    families=problem_view.get('open_families',[])
    if families:
        print('Largest open families (linked tables, not distinct fixes): '+
              ', '.join(f"{f['family']} {f['linked_tables']}" for f in families[:4]))
    cohort=document.get('latest_cohort') or {}
    if cohort:
        family=(cohort.get('failed_cohort') or {}).get('family') or 'conversion'
        selected=cohort.get('selected_ids') or 'dispatcher selection'
        print(f"Last request: {family} | {cohort.get('state')} | selected {selected} | "
              f"{cohort.get('finished_utc') or cohort.get('started_utc') or cohort.get('requested_utc')}")
        counts=cohort.get('counts') or {}
        if counts:
            print('Request outcomes: '+', '.join(f"{k.removesuffix('_tables')} {v}" for k,v in counts.items()))
    tables=coverage.get('tables',{})
    if tables:
        print(f"Catalog tables: {tables.get('with_output_evidence','?')} with evidence, "
              f"{tables.get('blocked','?')} blocked, {tables.get('pending','?')} pending")
    accounting=document.get('accounting_recovery',{})
    if accounting.get('unreconciled_exposure_usd'):
        print(f"Unresolved request exposure: ${accounting['unreconciled_exposure_usd']:.2f}")
    if document.get('issue') or resources.get('throttling_reason'):
        print('Issue: ' + str(document.get('issue') or resources.get('throttling_reason')))
    if spending and 'run_usd' in spending:
        print(f"Budget: ${spending['run_usd']:.2f}/${settings.get('budget_usd', '?')} run; ${spending['project_usd']:.2f}/${settings.get('project_budget_usd', '?')} project; pending ${spending['project_pending_reservations_usd']:.2f}")
    if document.get('interval'):
        print(terminal(document['interval']))
    print('Process: ' + json.dumps(document.get('process', {})), flush=True)
    if document.get('publication_issue'):
        print('GitHub reporting: ' + str(document['publication_issue']))


def request_stop(legacy, repository, state):
    legacy.write_stop_request(state)
    legacy.request_changes(repository, state, {'action': 'stop'})
    print('Stop requested; completed work and spending retained.', flush=True)


def main(argv=None):
    # Reuse the established interface; resume retains the saved execution mode.
    argslist = list(sys.argv[1:] if argv is None else argv)
    bootstrap = __import__('argparse').ArgumentParser(add_help=False, allow_abbrev=False)
    bootstrap.add_argument('--repo', type=Path, default=Path.home()/'SubstanceNet')
    bootstrap.add_argument('--runtime', type=Path, default=Path.home()/'substancenet-runtime')
    bootstrap.add_argument('--state-dir', type=Path)
    prelim, _ = bootstrap.parse_known_args(argslist)
    repository, runtime = prelim.repo.expanduser().resolve(), prelim.runtime.expanduser().resolve()
    legacy = legacy_modules(repository, runtime)
    parser, commands = legacy.argument_parser()
    parser.allow_abbrev=False
    for command_parser in commands.values():command_parser.allow_abbrev=False
    # The existing parser returns its live name-to-parser mapping. Reuse
    # that parser and add only the replacement's deterministic commands.
    subparsers = next(action for action in parser._actions
                      if getattr(action, 'choices', None) is commands and hasattr(action, 'add_parser'))
    parser.description = 'Operate the integrated SubstanceNet replacement. Existing owner commands and accounting are retained.'
    parser.add_argument('--state-dir', type=Path)
    for name in ('start', 'resume'):
        commands[name].add_argument('--deterministic', action='store_true', help='Continue native conversion only, with zero paid inference.')
    commands['resume'].add_argument('--controller-reload',help=__import__('argparse').SUPPRESS)
    commands['resume'].add_argument('--reload-deadline',type=float,default=0,help=__import__('argparse').SUPPRESS)
    convert = subparsers.add_parser('convert', help='Run deterministic conversion without paid inference.')
    convert.add_argument('--workers', type=int)
    convert.add_argument('--target-free-gib', type=float, default=12)
    convert.add_argument('--table-id', action='append', default=[])
    convert.add_argument('--source-row', action='append', type=int, default=[])
    retry = convert.add_mutually_exclusive_group()
    retry.add_argument('--retry-held', action='store_true'); retry.add_argument('--retry-failed', action='store_true')
    subparsers.add_parser('assemble', help='Refresh source-document map without paid inference.')
    storage = subparsers.add_parser('storage', help='Preview redundant transport parts on a stopped run, without inference.')
    storage.add_argument('--release-transport', metavar='PREVIEW_SHA256',
                         help='Owner approval for this exact preview only. Verify assembled originals first.')
    args = parser.parse_args(argslist)
    if args.command in (None, 'help'):
        (commands[args.topic] if getattr(args, 'topic', None) else parser).print_help()
        return 0
    state = (args.state_dir or legacy.repository_state_directory(repository, runtime)).resolve()
    if args.command == 'storage':
        from . import production
        from .storage import transport_storage
        from substancenet_master_parallel import coordinator_lock
        marker=state/'parquet-master/stop.json'
        with production.owner_lock(state):
            if not marker.is_file():
                raise ValueError('Use the owner stop and wait for the active controller to exit.')
            _, _, _, work, task, probe = production.load_paths(repository, runtime, state)
            if coordinator_live(work,task)[0]:
                raise ValueError('An earlier conversion is still active.')
            with (task/'next-agent/controller.lock').open('rb') as lock, coordinator_lock(work):
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                report=transport_storage(repository,work,task,Path.home()/'.substancenet-runtime',
                    probe['run_id'],release=args.release_transport,allowed=marker.is_file)
        print(json.dumps(report,indent=2))
        return 0
    if args.command == 'status':
        if args.watch is not None and (not math.isfinite(args.watch) or args.watch <= 0):
            parser.error('--watch must be positive and finite')
        previous = None
        try:
            while True:
                try: requested = legacy.requested_controls(repository, state)['controls']
                except Exception: requested = None
                document = status_document(state, requested)
                document['interval'] = interval(document, previous, baseline_label='previous status poll')
                previous = document
                if args.json: print(json.dumps(document, indent=2, default=str), flush=True)
                else: display(document)
                if args.watch is None: return 0
                print(flush=True); time.sleep(args.watch)
        except KeyboardInterrupt: return 130
    if args.command == 'stop':
        request_stop(legacy, repository, state)
        return 0
    if args.command == 'pause':
        legacy.request_changes(repository, state, {'action':'pause'})
        print('Pause requested; active conversion chunks may finish.'); return 0
    if args.command in ('start', 'resume', 'convert', 'assemble', 'check'):
        from .supervisor import launch, check, RELOAD_EXIT
        if args.command == 'check':
            result = check(repository, runtime, state)
            print(json.dumps(result, indent=2, default=str)); return 0 if result['state'] == 'checked' else 1
        if getattr(args, 'minutes', 0) < 0 or not math.isfinite(getattr(args, 'minutes', 0)):
            parser.error('--minutes must be nonnegative and finite')
        if lock_held(state):
            if getattr(args,'controller_reload',None):
                print('Controller reload refused: shared lock already held.',file=sys.stderr);return 1
            if args.command != 'resume' or (state/'parquet-master/stop.json').exists() or getattr(args,'minutes',0):
                print('A workflow owns the shared lock or is stopping. No duplicate process started.', file=sys.stderr); return 1
            document = status_document(state)
            if not (document['process'].get('controller_active') or document['process'].get('conversion_active')):
                print('A different workflow owns the shared lock; use stop before switching.', file=sys.stderr); return 1
            legacy.request_changes(repository, state, {'action':'run'})
            print('Resumed the active workflow.'); return 0
        if args.command == 'resume' and not args.deterministic:
            # Resume the previous mode, rather than implicitly upgrading a
            # deterministic conversion to paid inference. Start selects paid work.
            receipt = read(state/'parquet-master/latest.json', {})
            task = Path(receipt['task_directory']) if receipt.get('task_directory') else None
            if task:
                controller = read(task/'next-agent/controller.json', {})
                review = read(task/'next-review03/active-conversion.json', {})
                if controller.get('run_id') == receipt.get('run_id'):
                    args.deterministic = controller.get('mode') == 'deterministic'
                    if args.deterministic:
                        for name, value in controller.get('conversion_options', {}).items():
                            setattr(args, name, value)
                elif review.get('run_id') == receipt.get('run_id'):
                    args.deterministic = True
        code=launch(repository, runtime, state, args, legacy)
        if code==RELOAD_EXIT:
            # The old controller and ledger are closed and both locks released.
            # The new process checks the original run and owner controls under
            # the shared lock, without writing action=run or clearing stop.
            os.execv(sys.executable,[sys.executable,'-m','next_agent.owner','--repo',str(repository),'--runtime',str(runtime),'--state-dir',str(state),'resume','--controller-reload',args.controller_reload,'--reload-deadline',str(args.reload_deadline)])
        return code
    if args.command == 'update':
        # Never delegate update --resume to the old launcher. The installed
        # updater still preserves generated reports and local code repairs.
        if lock_held(state):
            request_stop(legacy, repository, state)
            print('Waiting for the existing workflow to settle and release its lock.', flush=True)
            while lock_held(state): time.sleep(2)
        code = subprocess.call([sys.executable, str(repository/'substancenet_master_resume_parallel.py'), '--repo', str(repository), '--runtime', str(runtime), '--update-only'])
        if code: return code
        # The downloaded controller remains selected. Reinstall the same
        # launcher if an upstream fast-forward changes its tracked content.
        from .install import install_launcher
        install_launcher(repository, Path(__file__).resolve().parent.parent)
        if args.resume:
            return main(['--repo',str(repository),'--runtime',str(runtime),'--state-dir',str(state),'resume'])
        print('Repository synchronized; replacement remains installed and stopped.'); return 0
    # Reuse the original setting/answer interface rather than duplicating it.
    if args.command == 'instruct' or args.command == 'answer':
        value = legacy.owner_text(args)
        import substancenet_census_controls as controls
        receipt = controls.update_local_controls(state, retain_unreviewed=True,
            **({'instructions':value} if args.command == 'instruct' else {'answer':(args.identifier,value)}))
        label = 'Instruction' if args.command == 'instruct' else 'Answer '+args.identifier
        print(f"{label} saved [{receipt['revision'][:12]}]. Awaiting controller poll.", flush=True)
        return 0
    if args.command == 'controls':
        if args.use_github:
            legacy.request_changes(repository,state,clear_fields=legacy.CONTROL_FIELDS)
        requested=legacy.requested_controls(repository,state)
        status=status_document(state,requested['controls'])
        receipt=read(state/'parquet-master/latest.json',{})
        print(json.dumps({**requested,'last_applied':receipt.get('master_owner_controls',{}),'process':status.get('process',{}),'worker_settings':{k:status.get('resources',{}).get(k) for k in ('action','requested_workers','configured_workers')}},indent=2,default=str)); return 0
    if args.command == 'budget':
        updates = {k:v for k,v in [('budget_usd',args.run_budget),('project_budget_usd',args.project_budget)] if v is not None}
        if updates: legacy.request_changes(repository,state,updates)
        current=legacy.requested_controls(repository,state)['controls']
        print(json.dumps({'limits':{k:current.get(k) for k in ('budget_usd','project_budget_usd')},'spending':status_document(state,current).get('spending')},indent=2)); return 0
    if args.command == 'workers':
        updates={'requested_workers':args.count}
        if args.ceiling is not None: updates['max_workers']=args.ceiling
    elif args.command == 'reporting':
        updates={k:v for k,v in [('shell_seconds',args.shell_seconds),('github_seconds',args.github_seconds)] if v is not None}
        if not updates: parser.error('Supply --shell-seconds or --github-seconds')
    else: parser.error('Unknown command')
    legacy.request_changes(repository,state,updates)
    print('Saved: '+json.dumps(updates)); return 0


if __name__ == '__main__':
    try: raise SystemExit(main())
    except (ValueError, RuntimeError, OSError) as error:
        print(f'SubstanceNet: {error}', file=sys.stderr); raise SystemExit(1)
