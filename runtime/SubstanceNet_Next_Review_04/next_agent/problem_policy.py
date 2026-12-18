"""Apply the owner attempt policy to the existing supervisor's managed tools."""
from contextlib import nullcontext
import json
from pathlib import Path
import re
import time
import threading

from . import historical_fixes
from .problems import Problems, ProblemDeferred, LIMIT, resource_hold
from .state import key, now, read, write, clipped
from .retained import readonly
from .original_outcomes import CANONICAL_JOB, OriginalReferences
from .repair_admission import IMPLEMENT, RepairAdmission, patch_key, summary


MAX_FAILED_COHORT = 64


class ProblemPolicy:
    def __init__(self, service):
        self.service = service
        self.references = OriginalReferences(service.work)
        self.book = Problems(service.directory/'problems.json', self.references)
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
                    with readonly(self.service.work/'parallel_batches.sqlite3') as db:
                        def validated(table):
                            return db.execute(f"SELECT 1 FROM jobs WHERE task_id=? AND state='validated' AND {CANONICAL_JOB} LIMIT 1", (table,)).fetchone() is not None
                        missing = {table for table in f['tables'] if not validated(table)}
                        references = self.references.resolved(missing, validated)
                    if missing.difference(references):
                        raise ValueError('Unvalidated original IDs remain; require a canonical validated job or explicit verified reference disposition for each ID')
                    if references and note.strip() and evidence:
                        note += ' (Includes canonical reference-only dispositions; not Parquet conversions.)'
                        evidence = [*evidence, str(self.service.work/'output-reconciliation.jsonl')]
                elif not f['problems'] or not all(self.book.get(p)['state']=='resolved' for p in f['problems']):
                    raise ValueError('Bind and resolve the original engineering task before closing this fix as validated')
            result=self.admission.mark(fix_id,disposition,self.service.safe(note),[self.service.safe(e) for e in evidence])
            return {'fix_id':fix_id,'mode':result['mode'],'pending_fix_count':result['pending_fix_count']}

    def adjudicate_historical_fixes(self, fix_ids, preview_sha256, note):
        """Read-only preview or atomic reviewed validation; never create attempts."""
        scopes = historical_fixes.select(fix_ids)
        commit = preview_sha256 is not None
        safe_note = self.service.safe(note.strip())
        if commit and (not re.fullmatch(r'[0-9a-f]{64}', preview_sha256) or not safe_note):
            raise ValueError('Commit requires the exact preview SHA256 and a documented review reason')
        # Use the same outer lock as conversion admission. A commit must not
        # race a new canonical retry, and current() must not invert lock order.
        guard = self.service.mutex if commit else nullcontext()
        with guard, self.repair_lock, self.book.lock:
            if commit and (self.service.current()['action'] != 'run' or self.service.active_conversion()):
                raise ValueError('Historical validation commit requires owner run mode and a settled conversion pool')
            view = self.refresh_admission(preview=True)
            bound = {}
            for p in self.book.records.values():
                for table in p['tables']:
                    bound.setdefault(table, []).append(p['id'])
            def memberships(ids):
                return [(table, p) for table in ids for p in bound.get(table, ())]
            records = historical_fixes.prepare(self.service, OriginalReferences(self.service.work), scopes,
                                              view['fixes'], worklist_conflicts=memberships,
                                              retained_patch=self._patches)
            expected = {k: view['fixes'][k] for k in scopes}
            token = historical_fixes.digest({'version': 1, 'fixes': expected, 'records': records})
            if commit:
                if token != preview_sha256:
                    raise ValueError('Historical review changed; take and review a fresh preview')
                if self.service.current()['action'] != 'run' or self.service.active_conversion():
                    raise ValueError('Owner pause/stop or active conversion; historical validation was not recorded')
                view = self.admission.validate_historical(expected, records, token, safe_note)
            return {'state': 'validated' if commit else 'preview', 'preview_sha256': token,
                    'fixes': {k: {name: value for name, value in r.items() if name not in ('tables', 'receipts')}
                              for k, r in records.items()},
                    'mode': view['mode'], 'pending_fix_count': view['pending_fix_count']}

    def sync_exclusions(self):
        tables = self.book.excluded_tables()
        if tables != self.last_exclusions:
            write(self.exclusions,tables)
            self.last_exclusions = tables

    def discover(self, force=False):
        with self.discovery_lock:
            if force or time.monotonic()-self.last_discovery>=30:
                # A broad conversion may still be admitting its first jobs.
                conversion = getattr(self.service, 'conversion', None)
                idle = conversion is None or conversion.done()
                self.book.discover(self.service.work/'parallel_batches.sqlite3', include_unadmitted=idle)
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

    def _canonical_jobs(self, tables, *, outcomes=False):
        # The native journal indexes task_id. Never use a private pilot to
        # infer an engine filter or adjudicate an original task.
        columns = 'family,task_id,state'
        if outcomes:
            columns += ',updated_utc'
        journal = self.service.work/'parallel_batches.sqlite3'
        if not journal.is_file():
            return
        with readonly(journal) as db:
            for table in tables:
                yield from db.execute(f"SELECT {columns} FROM jobs WHERE task_id=? "
                    f"AND {CANONICAL_JOB}", (table,))

    def _failed_cohort_tables(self, selector):
        """Resolve stable original signatures to a bounded list of failed IDs.

        Use the stable original error for journal failures. A census gap
        has no original job, so use its current native failure. The ordinary
        exact-ID preflight still checks all canonical job states.
        """
        if not isinstance(selector, dict) or selector.keys() != {'family','error_literals','limit'}:
            raise ValueError('failed_cohort needs family, error_literals and limit')
        family, literals, limit = (selector[k] for k in ('family','error_literals','limit'))
        if (not isinstance(family, str) or not family.strip()
                or not isinstance(literals, list) or not 1 <= len(literals) <= 8
                or any(not isinstance(s, str) or not s.strip() for s in literals)
                or type(limit) is not int or not 1 <= limit <= MAX_FAILED_COHORT):
            raise ValueError(f'Use an exact family, 1–8 nonblank signature literals and limit 1–{MAX_FAILED_COHORT}')
        # Apply the limit *after* excluding already-bound and deferred
        # problems. Never substitute another scope for an explicit ID request.
        candidates = set()
        for p in self.book.records.values():
            if p['state'] != 'open' or p['failures'] >= LIMIT:
                continue
            attempt = self.book.active(p)
            if attempt and attempt['links'].get('conversion'):
                continue
            if p.get('coverage_gap'):
                for table in p['tables']:
                    error = self.book.live_failures.get(table, {}).get(family)
                    if error and all(s in error for s in literals):
                        candidates.add(table)
            elif p['family'] == family and all(s in p['signature'] for s in literals):
                candidates.update(p['tables'])
        tables = []
        for job_family, table, state in self._canonical_jobs(sorted(candidates)):
            if job_family == family and state == 'failed':
                tables.append(table)
                if len(tables) == limit:
                    break
        if not tables:
            raise ValueError('No unqueued, open canonical failures match this family and literal signature')
        return tables

    def prepare_retry(self, session, call, args):
        selector = args.get('failed_cohort')
        # Older tool replays and ordinary callers can omit the nullable field.
        args = {k:v for k,v in args.items() if k != 'failed_cohort'}
        if selector is not None and (args.get('table_ids') or args.get('source_rows')
                or args.get('problem_id') is not None or args.get('retry') not in (None,'--retry-failed')):
            raise ValueError('failed_cohort is an alternative to table_ids, source_rows and problem_id; use null retry or --retry-failed')
        self.discover(force=True)
        if selector is None:
            return self._prepare_exact_retry(call, args)
        with self.repair_lock, self.book.lock:
            tables = self._failed_cohort_tables(selector)
            prepared = self._prepare_exact_retry(call, {**args,'table_ids':tables,'retry':'--retry-failed'})
            return {**prepared, 'failed_cohort':selector}

    def _prepare_exact_retry(self, call, args):
        requested=sorted(set(args.get('table_ids',[])))
        scope=args.get('problem_id')
        known=self.book.for_tables(requested)
        retry=args.get('retry')
        if retry not in (None,'--retry-failed','--retry-held'):
            raise ValueError('Use --retry-failed, --retry-held, or null to infer an exact scoped retry')
        # A precise retry of a resource-only hold is ordinary work, not a
        # failed engineering cycle. Do not require a synthetic problem ID.
        if retry == '--retry-held' and requested and not scope and not known:
            with readonly(self.service.work/'parallel_batches.sqlite3') as db:
                states=[row for table in requested for row in db.execute(f"SELECT task_id,json_extract(payload,'$.message'),json_extract(payload,'$.hold_kind') FROM jobs WHERE task_id=? AND state='held' AND {CANONICAL_JOB}",(table,))]
            if {row[0] for row in states} == set(requested) and all(resource_hold(message,kind) for _,message,kind in states):
                return {**args,'source_rows':[],'problem_id':None,'attempt_id':None}
        if not (retry or scope or known):
            return {**args,'problem_id':None,'attempt_id':None}
        if not (scope or known):
            raise ValueError('Engineering retries require exact original table IDs or a problem ID')
        if args.get('source_rows'):
            raise ValueError('Use exact original table IDs, not source_rows, for a scoped retry')
        if scope and any(p != scope for p in known):
            raise ValueError('A problem_id limits retry to that problem; use null with exact table_ids to batch multiple problems')
        with self.repair_lock, self.book.lock:
            problems=[self.book.require(identity) for identity in ([scope] if scope else sorted(known))]
            if not requested:
                requested=sorted(problems[0]['tables'])
                if problems[0].get('coverage_gap'):
                    # For an implicit family selection keep only unresolved IDs.
                    # Preserve explicit selections and the original problem scope.
                    remaining = set(requested) - self.book.completed_tables
                    first = self.book.gap_tables.intersection(remaining)
                    requested = sorted(first if first and retry is None else remaining)
            if not requested:
                raise ValueError('Register the exact native table IDs for this conversion retry')
            owners={}
            for p in problems:
                for table in set(requested).intersection(p['tables']):
                    if table in owners:
                        raise ValueError(f'{table} has an ambiguous original problem scope')
                    owners[table]=p['id']
            if set(requested) != owners.keys():
                raise ValueError('Every retry table must belong to a selected original problem')
            # 'null' was previously rejected even for an exact failed ACS
            # table. Infer only from uniform, canonical failed/held evidence;
            # mixed cohorts must be selected with exact IDs in separate calls.
            states={t:set() for t in requested}
            for _,table,state in self._canonical_jobs(requested):
                states[table].add(state)
            if not retry:
                labels={next(iter(x)) if len(x)==1 else None for x in states.values()}
                if labels=={'failed'}:retry='--retry-failed'
                elif labels=={'held'}:retry='--retry-held'
            first_admission = (retry is None and not any(states.values())
                               and set(requested) <= self.book.gap_tables)
            if not first_admission and (not retry or any(
                    x != {retry.removeprefix('--retry-')} for x in states.values())):
                raise ValueError('Use null retry for unadmitted originals. Split mixed states into uniform original, failed or held groups.')
            receipt=str(self.service.directory/'conversion-calls'/(key(call)+'.json'))
            for p in problems:
                a=self.book.active(p)
                if a and a['links'].get('conversion') not in (None,receipt):
                    raise ValueError(f"{p['id']} already has a queued conversion; use its retained receipt")
            scopes={}
            for p in problems:
                identity=p['id']
                # Deterministic conversion (unlike a new investigation) is
                # admitted in both repair modes, still under each exact cap.
                approach = 'First native conversion of census tables' if first_admission else 'Canonical retry after engineering work'
                a=self.book.begin(identity,call+':'+identity,approach)
                scopes[identity]={'attempt_id':a['id'],'table_ids':[t for t in requested if owners[t]==identity]}
        lead=next(iter(scopes)) if len(scopes)==1 else None
        return {**args,'retry':retry,'source_rows':[],'table_ids':requested,'problem_id':lead,
                'attempt_id':scopes[lead]['attempt_id'] if lead else None,'retry_scopes':scopes}

    @staticmethod
    def conversion_scopes(record):
        if record.get('retry_scopes'):
            return record['retry_scopes']
        if record.get('problem_id'):
            return {record['problem_id']:{'attempt_id':record.get('attempt_id'),
                                         'table_ids':record.get('table_ids',[])}}
        return {}

    def bind_conversion(self, record, *, allow_stale=False):
        """Attach one intent to each original attempt, with no partial bind."""
        bound={}
        receipt=record['receipt']
        with self.book.lock:
            for identity, part in self.conversion_scopes(record).items():
                try:p=self.book.require(identity)
                except ValueError:
                    if allow_stale:continue
                    raise
                a=self.book.active(p)
                if not a or a['id']!=part['attempt_id']:
                    if allow_stale:continue
                    raise ValueError(f'{identity}: no matching active attempt')
                if a['links'].get('conversion') not in (None,receipt):
                    raise ValueError(f'{identity} already has a queued conversion; use its retained receipt')
                bound[identity]=a
            if any(a['links'].get('conversion')!=receipt for a in bound.values()):
                for a in bound.values():a['links']['conversion']=receipt
                self.book.save()
        return list(bound)

    def capture_conversion_outcomes(self, record):
        """Snapshot exact native rows changed during this serialized invocation.

        Aggregate counts alone cannot attribute a failure to a member of a
        batch. A no-op retains its older journal stamp and is not evidence.
        """
        tables=record.get('executed_table_ids',[])
        if not tables or not record.get('retry_scopes') or not record.get('operation_id'):
            return record
        record['table_outcomes']={}
        for family,table,state,stamp in self._canonical_jobs(tables,outcomes=True):
            if record['started_utc'] <= stamp <= record['finished_utc']:
                record['table_outcomes'].setdefault(table,[]).append(
                    {'family':family,'state':state,'updated_utc':stamp})
        return record

    def conversion_outcome(self,record,result):
        self.discover(force=True)
        with self.book.lock:
            changed=False
            for identity,part in self.conversion_scopes(record).items():
                p=self.book.get(identity)
                a=next((a for a in p['attempts'] if a['id']==part['attempt_id']),None)
                if not a:continue
                # Retain the receipt even if canonical validation resolved this
                # member during discovery. No automatic failure accounting.
                receipt=record.get('receipt')
                if receipt and receipt not in a.setdefault('prior_conversions',[]):
                    a['prior_conversions'].append(receipt);changed=True
                if a['links'].get('conversion')==receipt:
                    a['links'].pop('conversion');changed=True
            if changed:self.book.save()
        self.sync_exclusions()

    def _settled_interventions(self, session, identity, attempt):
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
            # A successful inspection or an interrupted child is not failure
            # evidence. The supervisor must still establish scope and cause.
            code=job.get('result',{}).get('exit_code')
            if job['state']=='failed' and isinstance(code,int) and code>0:
                receipts.add(str(session.runtime.jobs.path(job_id)/'result.json'))
                receipts.add(job['output_path'])
        for child in filter(None, children):
            path=self.service.directory/'sessions'/child/'session.json'
            rec=read(path,{})
            # A model call or bare blocked report is not a repair. A concrete
            # returned result must name retained evidence and have been reviewed.
            review=read(path.parent/'review.json',{})
            if (rec.get('state')=='complete' and rec.get('result',{}).get('evidence')
                    and review.get('disposition')=='needs_followup'
                    and review.get('recorded_utc','') >= rec.get('updated_utc','')):
                receipts.add(str(path));receipts.update(rec['result']['evidence'])
        for name in filter(None, [links.get('conversion'), *attempt.get('prior_conversions',[])]):
            rec=read(name,{})
            if rec.get('state') in ('queued','running','scheduled'):
                raise ValueError('Await the queued canonical retry before judging this attempt')
            scoped=self.conversion_scopes(rec).get(identity,{})
            if scoped.get('attempt_id')!=attempt['id'] or rec.get('state')!='returned':continue
            result=rec.get('outcome_evidence',{});checkpoint=result.get('worker_checkpoint',{})
            inv=checkpoint.get('invocation',{});resources=checkpoint.get('resources',{})
            # A real failed native batch may support a concluded repair. A
            # launch failure, hold, no-op or interruption is insufficient.
            if rec.get('retry_scopes'):
                tables=scoped['table_ids']; outcomes=rec.get('table_outcomes',{})
                exact_failure=bool(tables) and all(
                    len(outcomes.get(t,[]))==1 and outcomes[t][0]['state']=='failed' for t in tables)
            else:
                exact_failure=not any(inv.get(k) for k in ('validated_tables','adopted_tables','recovered_tables'))
            if (exact_failure and inv.get('failed_tables',0) and not inv.get('interrupted_tables')
                    and not resources.get('stopped') and not resources.get('resource_deferred')):
                receipts.add(str(name))
                if result.get('log'):receipts.add(result['log'])
        return receipts

    def finish_attempt(self, session, identity, outcome, summary, evidence):
        if outcome not in ('resolved','failed','inconclusive') or not str(summary).strip() or not evidence:
            raise ValueError('Record an explicit scoped outcome, explanation and concrete evidence')
        with self.book.lock:
            p=self.book.get(identity);a=self.book.active(p)
            if not a:return {'problem_id':identity,'state':p['state'],'failed_attempts':p['failures']}
            receipts=self._settled_interventions(session,identity,a)
            if outcome=='resolved' and (p['tables'] or p.get('assets')):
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
        if outcome=='resolved' and (p['tables'] or p.get('assets')):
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
