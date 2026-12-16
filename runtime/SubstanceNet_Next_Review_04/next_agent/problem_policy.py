"""Apply the owner attempt policy to the existing supervisor's managed tools."""
import json
from pathlib import Path
import re
import time
import threading

from .problems import Problems, ProblemDeferred, LIMIT, resource_hold
from .state import key, now, read, write, clipped
from .retained import readonly
from .repair_admission import IMPLEMENT, RepairAdmission, patch_key, summary


class ProblemPolicy:
    def __init__(self, service):
        self.service = service
        self.book = Problems(service.directory/'problems.json')
        self.exclusions = service.directory/'deferred-tables.json'
        self.legacy_reviews = service.directory/'legacy-repair-reviews.json'
        self.last_discovery = 0.0
        self.discovery_lock=threading.RLock()
        self.last_exclusions = None
        self.legacy = read(self.legacy_reviews,{})
        self.admission = RepairAdmission(service.directory)
        self.repair_lock = threading.RLock()
        self.patch_cache = {}
        self.sync_exclusions()

    def _retained(self, path):
        stat = path.stat() if path.is_file() else None
        stamp = (stat.st_ino, stat.st_mtime_ns, stat.st_size) if stat else None
        if path not in self.patch_cache or self.patch_cache[path][0] != stamp:
            self.patch_cache[path] = (stamp, read(path, {}))
        return self.patch_cache[path][1]

    def _patches(self, session_path, record):
        directory = session_path.parent/'workspace'
        for item in (record.get('result') or {}).get('evidence', []):
            if not isinstance(item, str) or not item.endswith(('.patch','.diff')):
                continue
            # Established finish receipts use absolute, workspace-relative,
            # and session-relative `workspace/...` evidence paths.
            file = (directory/ item.removeprefix('workspace/')).resolve()
            if not file.is_relative_to(directory.resolve()) or not file.is_file():
                continue
            stat = file.stat()
            if stat.st_size > 16*1024*1024:
                continue  # Oversized/nonstandard artifacts use explicit classification.
            stamp = stat.st_ino, stat.st_mtime_ns, stat.st_size
            if file not in self.patch_cache or self.patch_cache[file][0] != stamp:
                self.patch_cache[file] = (stamp, patch_key(file.read_bytes()))
            change = self.patch_cache[file][1]
            if change:
                yield change, [str(file), str(session_path)]

    def refresh_admission(self, *, preview=False):
        with self.repair_lock:
            revision = getattr(self.service, 'directions', {}).get('revision')
            returned, events = [], []
            with self.book.lock:
                scopes = {child: (p['id'], list(p['tables'])) for p in self.book.records.values()
                          for a in p['attempts'] for child in
                          [a['links'].get('child'), *a.get('prior_children', [])] if child}
            def event(source, review, evidence):
                disposition = {'integrated':'integrated','superseded':'rejected'}.get(review.get('disposition'))
                if disposition and review.get('note'):
                    events.append((source, disposition, review['note'], [str(evidence)], review.get('recorded_utc')))
            for path in sorted((self.service.directory/'sessions').glob('repair-*/session.json')):
                source = path.parent.name
                record = self._retained(path)
                review = path.parent/'review.json'
                decision = self._retained(review)
                if decision.get('recorded_utc','') < record.get('resumed_utc',''):
                    decision = {}
                if record.get('state') == 'complete' and decision.get('disposition') != 'superseded':
                    scope, tables = scopes.get(source, (None, []))
                    # Earlier sessions may not have a problem binding. Count the
                    # actual artifact, but require binding for targeted work.
                    returned.extend((change,source,scope,tables,evidence) for change,evidence in self._patches(path,record))
                event(source,decision,review)
            path = self.service.task/'repair-agents/tasks.json'
            tasks = self._retained(path).get('tasks', {})
            for source, task in sorted(tasks.items()):
                review = self.legacy.get(source,{})
                scope = review.get('problem_id')
                with self.book.lock:
                    tables = list(self.book.records.get(scope,{}).get('tables',[]))
                result = task.get('result') or {}
                patch = result.get('patch')
                if (task.get('state') in ('ready','accepted') and review.get('disposition') != 'superseded'
                        and result.get('outcome') == 'patch_ready' and isinstance(patch,str)):
                    change = patch_key(patch.encode())
                    if change:
                        returned.append((change,source,scope,tables,[str(path.parent/source/'result.json')]))
                event(source,review,self.legacy_reviews)
            with self.book.lock:
                resolved = {p['id']:p['resolved_utc'] for p in self.book.records.values()
                            if p['state']=='resolved' and p.get('resolved_utc')}
            return self.admission.sync(returned, revision, events, resolved, preview=preview)

    def admission_view(self):
        try:
            return self.refresh_admission()
        except (OSError, ValueError, KeyError, TypeError) as error:
            return {'issue': self.service.safe(f'{type(error).__name__}: {error}')+
                    '; inspect the retained repair ledger or result and restore valid evidence before admitting new investigations'}

    def admission_observation(self):
        view = self.admission_view()
        return {**summary(view), 'ledger': str(self.admission.path),
                'pending_sample': [{'fix_id': k, 'problem_ids': view['fixes'][k]['problems'],
                                    'table_count': len(view['fixes'][k]['tables']),
                                    'sources': sorted(view['fixes'][k]['sources'])[:5],
                                    'integrated': bool(view['fixes'][k].get('integrated'))}
                                   for k in view.get('pending_fix_ids',[])[:12]]}

    def _admit(self, scope, fix_id=None, continuing=False):
        view = self.refresh_admission()
        if fix_id:
            f = view['fixes'].get(fix_id, {})
            if f.get('closed') or scope not in f.get('problems', []):
                raise ValueError('Targeted follow-up requires an exact pending fix linked to this problem')
        elif view['mode'] == IMPLEMENT and not continuing and not self.infrastructure(scope):
            raise ValueError('Implement fixes mode: integrate/validate pending fixes or give a linked pending fix ID for targeted follow-up')
        return view

    def infrastructure(self, scope):
        p = self.book.get(scope)
        return not p['tables'] and p['family'] in ('infrastructure', 'conversion-runtime')

    def classify_fix(self, source, problem_id, change, table_ids, evidence):
        """Bind a retained report to exact scope, including non-patch actions."""
        if not evidence or not all(item.strip() for item in evidence):
            raise ValueError('Provide concrete evidence of the returned change')
        with self.repair_lock:
            p = self.book.get(problem_id)
            if (p['tables'] and not table_ids) or not set(table_ids) <= set(p['tables']):
                raise ValueError('Provide the exact original IDs inside this problem scope')
            view = self.refresh_admission()
            candidates = {k for k, f in view['fixes'].items() if source in f['sources']}
            if candidates and change not in candidates:
                raise ValueError('Reuse the existing content-keyed fix ID from this report')
            path = self.service.task/'repair-agents/tasks.json'
            legacy = self._retained(path).get('tasks',{}).get(source)
            if legacy:
                if legacy['state'] not in ('ready','accepted') or self.legacy.get(source,{}).get('disposition') == 'superseded' or (legacy.get('result') or {}).get('outcome') not in ('patch_ready','diagnosis_ready'):
                    raise ValueError('Select a retained legacy result proposing an actual fix, not a blocked or superseded result')
            else:
                if not re.fullmatch(r'repair-[a-f0-9]{32}', source):
                    raise ValueError('Select a retained returned report')
                path = self.service.directory/'sessions'/source/'session.json'
                if self._retained(path).get('state') != 'complete' or self._retained(path.parent/'review.json').get('disposition') == 'superseded':
                    raise ValueError('Select a retained complete, non-superseded engineering result')
                if self.child_scope(source) not in (None, problem_id):
                    raise ValueError('The report belongs to another problem')
            safe_evidence = [self.service.safe(item) for item in evidence]+[str(path)]
            self.admission.sync([(change,source,problem_id,table_ids,safe_evidence)])
            return {'fix_id':change,'problem_id':problem_id}

    def dispose_fix(self, fix_id, disposition, note, evidence):
        with self.repair_lock:
            view = self.refresh_admission()
            f = view['fixes'].get(fix_id)
            if f is None:
                raise ValueError('Use an exact recorded fix ID')
            if disposition == 'validated' and not f.get('closed'):
                if f['tables']:
                    # The repository writer records canonical validated jobs;
                    # exclude private pilots, which never validate an original.
                    with readonly(self.service.work/'parallel_batches.sqlite3') as db:
                        if any(not db.execute("SELECT 1 FROM jobs WHERE task_id=? AND state='validated' AND family NOT LIKE '%-private-pilot' AND family NOT LIKE '%-private-unresolved' LIMIT 1", (table,)).fetchone() for table in f['tables']):
                            raise ValueError('Unvalidated original IDs remain; a private pilot is not canonical validation')
                elif not f['problems'] or not all(self.book.get(p)['state']=='resolved' for p in f['problems']):
                    raise ValueError('Bind and resolve the original engineering task before closing this fix as validated')
            result=self.admission.mark(fix_id,disposition,self.service.safe(note),[self.service.safe(e) for e in evidence])
            return {'fix_id':fix_id,'mode':result['mode'],'pending_fix_count':result['pending_fix_count']}

    def sync_exclusions(self):
        tables = self.book.excluded_tables()
        if tables != self.last_exclusions:
            write(self.exclusions,tables)
            self.last_exclusions = tables

    def discover(self, force=False):
        with self.discovery_lock:
            if force or time.monotonic()-self.last_discovery>=30:
                self.book.discover(self.service.work/'parallel_batches.sqlite3')
                self.last_discovery=time.monotonic()
            self.sync_exclusions()

    def legacy_ready(self):
        path = self.service.task/'repair-agents/tasks.json'
        tasks = read(path,{}).get('tasks',{})
        return [dict(task_id=i,activity=clipped(t.get('activity'),300),summary=clipped(t.get('result',{}).get('summary'),400),result_path=str(path.parent/i/'result.json'))
                for i,t in tasks.items() if t.get('state')=='ready' and i not in self.legacy]

    def review_legacy(self, identity, problem_id, disposition, note, evidence):
        if identity not in {t['task_id'] for t in self.legacy_ready()} and identity not in self.legacy:
            raise ValueError('Select an exact retained legacy repair report')
        self.book.get(problem_id)
        with self.repair_lock:
            self.legacy[identity]={'problem_id':problem_id,'disposition':disposition,'note':self.service.safe(note),'evidence':[self.service.safe(e) for e in evidence],'recorded_utc':now()}
            write(self.legacy_reviews,self.legacy)
            self.refresh_admission()
        return {'reviewed':identity,'problem_id':problem_id,'note':'Review is not canonical conversion completion.'}

    def register(self, family, defect, table_ids):
        if not str(family).strip() or not str(defect).strip():raise ValueError('Use a concrete defect and stable source/work scope')
        if resource_hold(defect):raise ValueError('Resource admission is deferred work, not a reader attempt')
        return self.book.register(family,defect,table_ids)

    def begin(self, session, problem_id, call, approach, fix_id=None, *, retry=False):
        if not problem_id:
            raise ValueError('Select a concrete problem ID from observe, or register the defect before attempting a repair')
        with self.repair_lock:
            p=self.book.require(problem_id)
            if not retry:
                self._admit(problem_id,fix_id,continuing=bool(self.book.active(p)))
            a=self.book.begin(problem_id,call,self.service.safe(approach))
        session.state['focused_problem']=problem_id
        session.save()
        return a

    def child_scope(self, identity):
        with self.book.lock:
            for p in self.book.records.values():
                for a in reversed(p['attempts']):
                    if a['links'].get('child')==identity or identity in a.get('prior_children',[]):return p['id']
        return None

    def child_deferred(self, identity):
        scope=self.child_scope(identity)
        return scope is not None and self.book.get(scope)['state']=='deferred'

    def authorize_local(self, session, call, args):
        if session.role=='repair':
            scope=self.child_scope(session.identity)
            if scope:
                p=self.book.require(scope);a=self.book.active(p)
                if a:
                    fingerprint='child-local:'+key(args.get('command',''))
                    previous=a['links'].get(fingerprint)
                    if previous and previous!=key(call):
                        try:job=session.runtime.jobs.status(previous)
                        except KeyError:job={}
                        if job.get('state')=='failed':
                            raise ValueError('This command already failed. Inspect its evidence and change approach or return an engineering result; this is not automatically a failed attempt.')
                    with self.book.lock:a['links'][fingerprint]=key(call);self.book.save()
            return
        scope=args.get('problem_id')
        if scope:
            a=self.begin(session,scope,call,args.get('purpose','Local engineering'),args.get('fix_id'))
            fingerprint=key(args.get('command',''))
            previous=a['links'].get('local:'+fingerprint)
            if previous and previous!=key(call):
                try:job=session.runtime.jobs.status(previous)
                except KeyError:job={}
                if job.get('state')=='failed':
                    raise ValueError('This command already failed within the active attempt. Inspect its retained result; change approach or explicitly conclude the scoped intervention.')
            with self.book.lock:
                active=self.book.active(self.book.require(scope))
                active['links']['local:'+fingerprint]=key(call);self.book.save()
        # Generic shell is intentionally cooperative, not a security sandbox.
        # Do not let exact deferred IDs be retried through another managed tool.
        text=str(args.get('command',''))+' '+str(args.get('purpose',''))
        with self.book.lock:
            for p in self.book.records.values():
                if p['state']=='deferred' and (p['id'] in text or any(t in text for t in p['tables'])):
                    # Read-only evidence is available through read_evidence / observe.
                    raise ProblemDeferred(p['id']+' is deferred. Retrieve its retained evidence, but do not attempt another repair until owner release.')

    def delegate_problem(self, session, call, args):
        scope=args.get('problem_id')
        identity='repair-'+key(call)
        with self.repair_lock:
            record=self.service.directory/'sessions'/identity/'session.json'
            if record.exists():  # retained delegate call, not new admission
                return session.runtime.delegate(call,args['assignment'],args['evidence'],args.get('model'),args.get('effort'))
            if (check := getattr(session.runtime,'repair_slot',None)) and not check():
                return {'state':'not_started','reason':'Repair worker ceiling reached; no investigation queued'}
            self.poll_children()
            fix_id=args.get('fix_id')
            self._admit(scope,fix_id)
            a=self.begin(session,scope,call,args['assignment'],fix_id)
            if fix_id:
                with self.book.lock:
                    live=self.book.active(self.book.require(scope))
                    child=live['links'].get('child')
                    if child:
                        record=self._retained(self.service.directory/'sessions'/child/'session.json')
                        if record.get('state') not in ('complete','blocked','stopped','budget_blocked','request_uncertain','returned_text','request_rejected'):
                            raise ValueError('Existing investigation is not returned; continue it before launching follow-up')
                        live.setdefault('prior_children',[]).append(live['links'].pop('child'))
                        self.book.save()
            self.book.attach(scope,a['id'],'child',identity)
            return session.runtime.delegate(call,args['assignment'],args['evidence'],args.get('model'),args.get('effort'))

    def resume_problem(self, session, call, args):
        if not re.fullmatch(r'repair-[a-f0-9]{32}',args['identity']):
            raise ValueError('Use an exact retained engineering assignment identity')
        scope=self.child_scope(args['identity']) or args.get('problem_id')
        with self.repair_lock:
            self.poll_children()
            p=self.book.require(scope)
            active=self.book.active(p)
            original=self._retained(self.service.directory/'sessions'/args['identity']/'session.json')
            if not original:
                raise ValueError('No retained assignment with that identity')
            if original.get('state')=='complete':
                return {'identity':args['identity'],'state':'complete','note':'Use targeted delegation for follow-up'}
            if (check := getattr(session.runtime,'repair_slot',None)) and not check():
                return {'state':'not_started','reason':'Repair worker ceiling reached; no investigation queued'}
            continuing=bool(active and active['links'].get('child')==args['identity'] and original.get('state')
                            in ('working','blocked','stopped','budget_blocked','request_uncertain','request_rejected'))
            self._admit(scope,args.get('fix_id'),continuing=continuing)
            a=self.begin(session,scope,call,args['note'],args.get('fix_id'))
            self.book.attach(scope,a['id'],'child',args['identity'])
            return session.runtime.resume_repair(call,args['identity'],args['note'],args.get('model'),args.get('effort'))

    def review_problem(self,args):
        # Review is not a concluded unsuccessful intervention. A returned
        # patch or investigation remains pending until the supervisor reviews
        # its actual scope/evidence and explicitly concludes the attempt.
        self.sync_exclusions()

    def poll_children(self):
        # A child can return blocked for an unrelated shared prerequisite,
        # provider issue, or incomplete investigation. Leave its attempt and
        # receipt intact for the supervisor. Polling never consumes a failure.
        self.sync_exclusions()

    def prepare_retry(self, session, call, args):
        self.discover(force=True)
        requested=list(args.get('table_ids',[])); scope=args.get('problem_id')
        known=self.book.for_tables(requested)
        retry=args.get('retry')
        if not scope and len(known)==1:scope=known[0]
        # A precise retry of a resource-only hold is ordinary work, not a
        # failed engineering cycle. Do not require a synthetic problem ID.
        if retry == '--retry-held' and requested and not scope and not known:
            with readonly(self.service.work/'parallel_batches.sqlite3') as db:
                states=[row for table in requested for row in db.execute("SELECT task_id,json_extract(payload,'$.message'),json_extract(payload,'$.hold_kind') FROM jobs WHERE task_id=? AND state='held'",(table,))]
            if {row[0] for row in states} == set(requested) and all(resource_hold(message,kind) for _,message,kind in states):
                return {**args,'source_rows':[],'problem_id':None,'attempt_id':None}
        if retry or scope or known:
            if not scope or len(known)>1:raise ValueError('Select one exact engineering problem for a scoped retry; broad ordinary conversion uses null retry and no problem_id')
            p=self.book.require(scope)
            if not p['tables']:raise ValueError('Register the exact native table IDs for this conversion retry')
            if requested and not set(requested)<=set(p['tables']):raise ValueError('Retry must stay within the recorded problem scope')
            if not requested:requested=list(p['tables'])
            # Retry selection is explicit. Known failed tables otherwise remain
            # skipped by the deterministic engine. The supervisor can choose a
            # subset when failed and held tables require separate invocations.
            if not retry:raise ValueError('Specify --retry-failed or --retry-held for a repair-directed retry')
            a=self.begin(session,scope,call,'Canonical retry after engineering work',retry=True)
            args={**args,'source_rows':[],'table_ids':requested,'problem_id':scope,'attempt_id':a['id']}
        else:args={**args,'problem_id':None,'attempt_id':None}
        return args

    def conversion_outcome(self,record,result):
        scope=record.get('problem_id')
        self.discover(force=True)
        if not scope:return
        with self.book.lock:
            p=self.book.get(scope);a=self.book.active(p)
            if not a or a['id']!=record.get('attempt_id'):return
            # The recorded intent and canonical journal are evidence, not a
            # finding that a particular engineering approach failed. Retain
            # the receipt for explicit adjudication (also when partially
            # successful, held, interrupted, or a coordinator returns no work).
            receipt=record.get('receipt')
            if receipt and receipt not in a.setdefault('prior_conversions',[]):
                a['prior_conversions'].append(receipt)
            if a['links'].get('conversion')==receipt:
                a['links'].pop('conversion',None)
            self.book.save()
        self.sync_exclusions()

    def _settled_interventions(self, session, attempt):
        """Return retained evidence of executed, settled work, not mere intent.

        Relevance and interpretation of that evidence are the supervisor's
        engineering judgment. Missing prerequisites, no-op and partial returns
        do not automatically become failures.
        """
        links=attempt['links']; receipts=set()
        children=[links.get('child'), *attempt.get('prior_children',[])]
        for child in filter(None, children):
            future=session.runtime.repair_futures.get(child)
            if future is not None and not future.done():
                raise ValueError('Review the active engineering result before ending this attempt')
        for name, job_id in links.items():
            if not name.startswith(('local:','child-local:')):continue
            try: job=session.runtime.jobs.status(job_id)
            except KeyError: continue
            if job['state']=='running':raise ValueError('Await the scoped local job before concluding this attempt')
            if job['state'] in ('completed','failed') and job.get('result',{}).get('exit_code') is not None:
                receipts.add(str(session.runtime.jobs.path(job_id)/'result.json'))
                receipts.add(job['output_path'])
        for child in filter(None, children):
            path=self.service.directory/'sessions'/child/'session.json'
            rec=read(path,{})
            # A model call or bare blocked report is not a repair. A concrete
            # returned result must name retained evidence and have been reviewed.
            if (rec.get('state') in ('complete','blocked') and rec.get('result',{}).get('evidence')
                    and read(path.parent/'review.json',{}).get('recorded_utc','') >= rec.get('updated_utc','')):
                receipts.add(str(path));receipts.update(rec['result']['evidence'])
        for name in filter(None, [links.get('conversion'), *attempt.get('prior_conversions',[])]):
            rec=read(name,{})
            if rec.get('state') in ('queued','running','scheduled'):
                raise ValueError('Await the queued canonical retry before judging this attempt')
            if rec.get('attempt_id')!=attempt['id'] or rec.get('state')!='returned':continue
            result=rec.get('outcome_evidence',{});checkpoint=result.get('worker_checkpoint',{})
            inv=checkpoint.get('invocation',{});resources=checkpoint.get('resources',{})
            # A real failed native batch may support a concluded repair. A
            # launch failure, hold, no-op or interruption is insufficient.
            if (inv.get('failed_tables',0) and not inv.get('interrupted_tables')
                    and not resources.get('stopped') and not resources.get('resource_deferred')
                    and not any(inv.get(k) for k in ('validated_tables','adopted_tables','recovered_tables'))):
                receipts.add(str(name))
                if result.get('log'):receipts.add(result['log'])
        return receipts

    def finish_attempt(self, session, identity, outcome, summary, evidence):
        if outcome not in ('resolved','failed','inconclusive') or not str(summary).strip() or not evidence:
            raise ValueError('Record an explicit scoped outcome, explanation and concrete evidence')
        with self.book.lock:
            p=self.book.get(identity);a=self.book.active(p)
            if not a:return {'problem_id':identity,'state':p['state'],'failed_attempts':p['failures']}
            receipts=self._settled_interventions(session,a)
            if outcome=='resolved' and p['tables']:
                # Canonical verification below is done outside the book lock.
                pass
            elif outcome=='failed':
                if not receipts.intersection(evidence):
                    raise ValueError('A failed attempt requires a linked, settled intervention receipt. Explain why the executed intervention failed this exact scope; shared prerequisites, no-op, holds and partial/unvalidated work remain inconclusive.')
                self.book.finish(identity,a['id'],result=self.service.safe(summary),evidence=evidence)
            elif outcome=='inconclusive':
                self.book.finish(identity,a['id'],inconclusive=True,result=self.service.safe(summary),evidence=evidence)
            else:
                self.book.finish(identity,a['id'],resolved=True,result=self.service.safe(summary),evidence=evidence)
        if outcome=='resolved' and p['tables']:
            self.discover(force=True)
            if p['state']!='resolved':raise ValueError('The original table outcomes do not yet establish resolution')
        self.sync_exclusions()
        return {'problem_id':identity,'state':p['state'],'failed_attempts':p['failures'],'question_id':p.get('question_id')}

    def blocked(self,session,summary,active):
        # A supervisor's generic blocked return neither proves a source
        # intervention failed nor authorizes selecting another problem.
        self.discover(force=not active)
        self.poll_children()
        return None

    def view(self):
        result=self.book.view()
        result['attempt_accounting_corrections']=self.book.data.get('attempt_accounting_corrections',[])
        result['legacy_returned_count']=len(self.legacy_ready())
        result['legacy_returned_sample']=self.legacy_ready()[:8]
        return result
