"""Durable five-attempt owner policy. A problem is not a model call or a file count.

Problem identity follows the canonical unresolved table(s) and defect family.
An open attempt includes diagnosis, edits, checks, integration and scoped retry.
Only a returned unsuccessful attempt consumes a failure; resource deferrals and
interrupted work remain open. Owner release creates another five-attempt window,
never erases the prior evidence. The shared supervisor is the sole writer.
"""
from collections import Counter
from contextlib import nullcontext
import json
from pathlib import Path
import re
import sqlite3
import threading

from .state import key, now, read, write, clipped
from .retained import readonly
from .original_outcomes import CANONICAL_JOB, OriginalReferences

LIMIT = 5


class ProblemDeferred(ValueError):
    """Owner-authorized attempt ceiling reached for this exact problem."""


def resource_hold(message, kind=None):
    return kind == 'resource' or str(message or '').startswith('Resource admission:') or 'Restoration admission held:' in str(message or '')


def signature(message):
    return re.sub(r'\b(position|record|line|offset) \d+', r'\1 <n>', str(message or 'Unclassified engineering defect'))


def _format_family(catalog, table_id):
    """Read two small fields by indexed identity. Do not open the original."""
    if catalog is None:
        return "unknown"
    row = catalog.execute("""
        SELECT json_extract(payload,'$.format'), json_extract(payload,'$.archive_member')
        FROM records WHERE catalog='tables' AND identity=? LIMIT 1
    """, (table_id,)).fetchone()
    if not row:
        return "unknown"
    fmt, member = row
    fmt = str(fmt or "unknown").lower()
    if re.fullmatch(r"\d+-\d{8}", fmt):
        fmt = "fixed-width"
    if member:
        fmt += "-" + (Path(str(member)).suffix.lstrip(".").lower() or "member")
    return re.sub(r"[^-a-z0-9.]+", "-", fmt)[:48]


def _coverage_rows(db, work):
    """Read the untruncated exact gap list once per measured coverage snapshot."""
    catalog = work / 'inputs/catalog.sqlite3'
    tables = {}
    assets = {}
    rows = db.execute("""
        SELECT t.table_id, a.source_row, t.schema_complete,
               (t.identity_conflict OR a.asset_id IS NULL)
        FROM tables t LEFT JOIN assets a ON a.asset_id=t.asset_id
                      LEFT JOIN journal_tables j ON j.table_id=t.table_id
                      LEFT JOIN linked_tables l ON l.table_id=t.table_id
        WHERE j.table_id IS NULL AND NOT COALESCE(l.complete,0)
              AND NOT COALESCE(l.reference,0)
        ORDER BY a.source_row,t.table_id
    """)
    with readonly(catalog) if catalog.is_file() else nullcontext(None) as records:
        for table, source, complete, missing in rows:
            prefix = f"census-row-{source:02d}" if source is not None else "census-unbound"
            fmt = _format_family(records, table)
            if missing:
                kind, issue = "source-binding", "Identify the original file for this table."
            elif complete != 1:
                kind, issue = "reader", "The schema is incomplete. Check the reader or reference binding."
            else:
                kind, issue = "unadmitted", "No conversion job exists. Check dispatch and run the original IDs."
            tables[table] = (f"{prefix}-{fmt}-{kind}", issue, kind)
    for asset, source in db.execute("""
        SELECT asset_id, source_row FROM assets WHERE table_count=0
        AND NOT reference_without_tables AND state!='non_data_reference' ORDER BY asset_id
    """):
        family = f"census-row-{source:02d}-table-mapping" if source is not None else "census-unbound-table-mapping"
        assets.setdefault(family, []).append(asset)
    return tables, assets


class Problems:
    def __init__(self, path, references=None):
        self.references = references
        self.path = Path(path)
        self.lock = threading.RLock()
        self.data = read(self.path, {'version': 1, 'problems': {}})
        self.records = self.data['problems']
        self._coverage_cache = None
        self.gap_tables = set()
        self.completed_tables = set()
        self.live_failures = {}
        self.coverage_issue = None

    def save(self):
        write(self.path, self.data)

    def register(self, family, message, tables=()):
        """Use a stable explicit group for non-table defects; table aliases survive error changes."""
        family, message = str(family), signature(message)
        tables = sorted(set(map(str, tables)))
        with self.lock:
            exact=[p for p in self.records.values() if set(p['tables']).intersection(tables)]
            existing=exact or [p for p in self.records.values() if p['family']==family and p['signature']==message]
            # Do not collapse previously independent groups into one merely
            # because a new symptom has appeared. Existing table scopes win.
            if len(existing) > 1 and tables:
                exact = [p for p in existing if set(p['tables']).intersection(tables)]
                if len(exact) > 1:
                    raise ValueError('Use one existing problem scope, not several independent problems')
                existing = exact or existing[:1]
            if existing:
                p = existing[0]
                merged = sorted(set(p['tables']) | set(tables))
                if merged != p['tables']:
                    p['tables'] = merged
                    if p['state'] == 'resolved':
                        p['state'] = 'deferred' if p['failures']>=LIMIT else 'open'
                        p.pop('reference_outcomes', None)
                    self.save()
                return p['id']
            identity = 'P-' + key(family + '\0' + message)[:12]
            self.records[identity] = {'id':identity,'family':family,'signature':message,
                'tables':tables,'state':'open','attempts':[],'grants':[],'failures':0,'created_utc':now()}
            self.save()
            return identity

    def _coverage_gaps(self, work):
        with self.lock:
            tracked = {a for p in self.records.values() if p['state'] != 'resolved'
                       for a in p.get('assets', ())}
        path = work / "file-coverage.sqlite3"
        self.coverage_issue = None
        if not path.is_file():
            self._coverage_cache = None
            return {}, {}, {}
        try:
            with readonly(path) as db:
                db.execute("BEGIN")
                row = db.execute("SELECT value FROM metadata WHERE key='summary'").fetchone()
                summary = json.loads(row[0]) if row else {}
                if summary.get("state") != "measured" or not summary.get("as_of"):
                    raise ValueError("No measured coverage snapshot")
                stamp = (path, summary["as_of"])
                if not self._coverage_cache or self._coverage_cache[0] != stamp:
                    self._coverage_cache = (stamp, _coverage_rows(db, work))
                # Disappearance from the worklist does not prove completion.
                # An asset must still exist with a table mapping or reference.
                mapped = {}
                for asset in tracked:
                    outcome = db.execute("""SELECT state,table_count FROM assets WHERE asset_id=?
                        AND (state='non_data_reference' OR (state='completed' AND table_count>0))""",
                        (asset,)).fetchone()
                    if outcome:
                        mapped[asset] = {'state': outcome[0], 'table_count': outcome[1],
                                         'as_of': summary['as_of']}
                return (*self._coverage_cache[1], mapped)
        except (sqlite3.Error, OSError, ValueError) as error:
            self.coverage_issue = "Cannot read the coverage index: " + type(error).__name__
            self._coverage_cache = None
            return {}, {}, {}

    def discover(self, journal, *, include_unadmitted=True):
        """Join current canonical jobs with gaps in saved, measured file coverage."""
        journal = Path(journal)
        gaps, missing_assets, mapped = self._coverage_gaps(journal.parent)
        if not journal.is_file() and not (gaps or missing_assets or mapped):
            self.gap_tables = set()
            self.completed_tables = set()
            self.live_failures = {}
            return
        # A conversion can enter the journal before the next coverage refresh.
        # A live job takes precedence, including running and resource-held jobs.
        admitted = set()
        rows, complete = [], set()
        if journal.is_file():
            with readonly(journal) as db:
                db.execute("BEGIN")
                ids = list(gaps)
                for start in range(0, len(ids), 500):
                    batch = ids[start:start + 500]
                    query = f"SELECT task_id FROM jobs WHERE task_id IN ({','.join('?' for _ in batch)}) AND {CANONICAL_JOB}"
                    admitted.update(r[0] for r in db.execute(query, batch))
                rows = db.execute(f"""SELECT family,task_id,state,json_extract(payload,'$.message'),json_extract(payload,'$.hold_kind')
                    FROM jobs j WHERE state IN ('failed','held')
                    AND {CANONICAL_JOB}
                    AND NOT EXISTS(SELECT 1 FROM jobs v WHERE v.task_id=j.task_id AND v.state='validated'
                    AND {CANONICAL_JOB})""").fetchall()
                complete = {r[0] for r in db.execute(f"SELECT DISTINCT task_id FROM jobs WHERE state='validated' AND {CANONICAL_JOB}")}
        with self.lock:
            refs = self.references or OriginalReferences(Path(journal).parent)
            unresolved = ({r[1] for r in rows} | gaps.keys() |
                          {t for p in self.records.values() for t in p['tables']}) - complete
            references = refs.resolved(unresolved, complete.__contains__)
            complete.update(references)
            by_table = {t:p['id'] for p in self.records.values() for t in p['tables']}
            by_group = {(p['family'],p['signature']):p['id'] for p in self.records.values()}
            changed = False
            self.gap_tables = gaps.keys() - admitted - complete
            self.completed_tables = by_table.keys() & complete
            # A gap can become a real reader failure. Keep the original problem
            # and its attempt window, but select retries by the native job.
            self.live_failures = {}
            for family, table, state, message, kind in rows:
                if state == 'failed' and table not in complete and not resource_hold(message, kind):
                    self.live_failures.setdefault(table, {})[family] = signature(message)
            for table in sorted(self.gap_tables):
                family, message, kind = gaps[table]
                if kind == 'unadmitted' and not include_unadmitted:
                    continue
                # Existing table assignments take precedence over new group labels.
                if table not in by_table:
                    rows.append((family, table, 'census', message, kind))
            for family, asset_ids in missing_assets.items():
                message = "These files have no table mapping. Check the source and register its native tables or reference disposition."
                identity = 'P-' + key(family+'\0'+message)[:12]
                if identity not in self.records:
                    self.records[identity] = {'id':identity,'family':family,'signature':message,
                        'tables':[],'assets':[],'state':'open','attempts':[],'grants':[],'failures':0,'created_utc':now()}
                p = self.records[identity]
                merged = sorted(set(p['assets']).union(asset_ids))
                if merged != p['assets']:
                    p['assets'] = merged
                    if p['state'] == 'resolved':
                        p['state'] = 'deferred' if p['failures'] >= LIMIT else 'open'
                    changed = True
            for family, table, state, message, kind in rows:
                if table in complete or resource_hold(message,kind): continue
                sig = signature(message)
                identity = by_table.get(table) or by_group.get((family,sig))
                if not identity:
                    identity = 'P-' + key(family+'\0'+sig)[:12]
                    self.records[identity] = {'id':identity,'family':family,'signature':sig,'tables':[], 'state':'open','attempts':[],'grants':[],'failures':0,'created_utc':now()}
                    by_group[(family,sig)] = identity
                    changed = True
                p = self.records[identity]
                if state == 'census':
                    p['coverage_gap'] = kind
                if table not in p['tables']:
                    p['tables'].append(table); by_table[table]=identity; changed=True
                if p['state']=='resolved':
                    p['state']='deferred' if p['failures']>=LIMIT else 'open';changed=True
                    p.pop('reference_outcomes', None)
            for p in self.records.values():
                # Real canonical outcomes, not a child claiming success.
                if p['state'] == 'resolved':
                    continue
                if p.get('assets'):
                    if not set(p['assets']) <= mapped.keys():
                        continue
                    p['mapping_outcomes'] = {a: mapped[a] for a in p['assets']}
                if (p['tables'] or p.get('assets')) and set(p['tables']) <= complete:
                    a=self.active(p)
                    scoped_refs = {t: references[t] for t in sorted(p['tables']) if t in references}
                    result = ('All scoped original IDs have canonical validated jobs or explicit reference dispositions'
                              if scoped_refs else 'All scoped original table IDs validated')
                    if p.get('assets'):
                        result = 'Coverage records a completed source mapping or reference for each asset'
                    if scoped_refs:
                        p['reference_outcomes'] = scoped_refs
                    if a:
                        a.update(state='resolved',finished_utc=now(),result=result)
                        if scoped_refs:
                            a['reference_outcomes'] = scoped_refs
                    p['state']='resolved';p['resolved_utc']=now();changed=True
            if changed:self.save()

    @staticmethod
    def active(p):
        return next((a for a in reversed(p['attempts']) if a['state']=='active'),None)

    def get(self, identity):
        if identity not in self.records: raise ValueError('Use an exact problem ID from the current worklist')
        return self.records[identity]

    def for_tables(self, tables):
        tables=set(tables)
        with self.lock:
            return [p['id'] for p in self.records.values() if tables.intersection(p['tables'])]

    def excluded_tables(self):
        with self.lock:
            return sorted({t for p in self.records.values() if p['state']=='deferred' for t in p['tables']})

    def begin(self, identity, attempt_key, approach):
        with self.lock:
            p=self.get(identity)
            if p['state']=='deferred' or p['failures']>=LIMIT:
                raise ProblemDeferred(f"{identity}: five unsuccessful attempts; deferred until owner answers {p.get('question_id') or 'the pending question'} or explicitly instructs continuation")
            if p['state']=='resolved': raise ValueError(identity+' already has verified resolution')
            a=self.active(p)
            if a:return dict(a)
            previous=next((a for a in p['attempts'] if a['id']==key(attempt_key)),None)
            if previous:return dict(previous)
            a={'id':key(attempt_key),'approach':str(approach),'state':'active','started_utc':now(),'links':{}}
            p['attempts'].append(a);self.save();return dict(a)

    def require(self, identity):
        with self.lock:
            p=self.get(identity)
            if p['state']=='deferred' or p['failures']>=LIMIT:raise ProblemDeferred(identity+' deferred; only owner release permits another attempt')
            if p['state']=='resolved':raise ValueError(identity+' resolved')
            return p

    def attach(self, identity, attempt, kind, value):
        with self.lock:
            a=self.active(self.require(identity))
            if not a or a['id']!=attempt:raise ValueError('No matching active attempt')
            old=a['links'].get(kind)
            if old and old!=value:raise ValueError('This attempt already has a '+kind+'; review its outcome before retrying')
            a['links'][kind]=value;self.save()

    def finish(self, identity, attempt, *, resolved=False, inconclusive=False, result='', evidence=()):
        with self.lock:
            p=self.get(identity)
            a=next((a for a in p['attempts'] if a['id']==attempt),None)
            if a is None:raise ValueError('Unknown attempt')
            if a['state']!='active':return dict(p)
            if resolved and (p['tables'] or p.get('assets')):
                raise ValueError('Table or asset resolution requires canonical outcomes. Refresh problem evidence.')
            a.update(state='resolved' if resolved else 'inconclusive' if inconclusive else 'failed',finished_utc=now(),result=str(result),evidence=list(evidence))
            if resolved:p.update(state='resolved',resolved_utc=now())
            elif not inconclusive:
                p['failures']+=1
                if p['failures']>=LIMIT:p.update(state='deferred',deferred_utc=now(),question_id=None,answer_baseline='',question_grant_revision=None)
            self.save();return dict(p)

    def question(self, identity, question_id, answer, revision):
        with self.lock:
            p=self.get(identity)
            if p['state']=='deferred' and not p.get('question_id'):
                p.update(question_id=question_id,answer_baseline=key(answer or ''),question_grant_revision=revision)
                self.save()

    def apply_owner(self, answers, instruction, revision):
        """Require an affirmative answer or a new, explicit scoped continuation."""
        released=[]
        # Work with complete owner commands. A question, condition or discussion
        # about continuing a problem is not permission to spend another window.
        command = r'(?:please\s+)?(?:continue|retry|resume)\s+(?:problem\s+)?(P-[a-f0-9]{12}|Q-\d{3,})[.!]?'
        scopes=set()
        fence=None
        for line in re.sub(r'<!--.*?(?:-->|$)', '', instruction or '', flags=re.S).splitlines():
            marker=re.match(r'^\s*(`{3,}|~{3,})',line)
            if marker:
                token=marker.group(1)
                if not fence:fence=token
                elif token.startswith(fence):fence=None
                continue
            if fence:continue
            for part in line.split(';'):
                match=re.fullmatch(command,part.strip(),re.I)
                if match:scopes.add(match[1].casefold())
        changed=False
        with self.lock:
            for p in self.records.values():
                q=p.get('question_id')
                targets={p['id'].casefold(),(q or '').casefold()}
                # An unrelated edit changes the planning revision. Track the
                # actual command targets so a retained instruction is consumed
                # once, and can be withdrawn and explicitly reissued later.
                selected=scopes & targets
                previous=set(p.get('observed_continuations',[]))
                if revision and selected!=previous:
                    p['observed_continuations']=sorted(selected)
                    changed=True
                if p['state']!='deferred' or not q:continue
                answer=str(answers.get(q,'') or '').strip()
                # Preserve the supplied answer verbatim for review. Unstructured
                # corrections can resolve the original task without granting retries.
                normalized=re.sub(r'^yes[,.!]?(?:\s+|$)', '', ' '.join(answer.split()),flags=re.I)
                scoped=re.fullmatch(command,normalized,re.I)
                positive=(scoped and scoped[1].casefold() in targets) or re.fullmatch(
                    r'(?:please )?(?:continue|retry|resume|(?:I )?authorize (?:continuation|another (?:five|5) attempts))[.!]?',
                    normalized,re.I)
                fresh=bool(positive and key(answer)!=p.get('answer_baseline'))
                direct=bool(revision and revision!=p.get('question_grant_revision')
                    and selected - previous
                    and not any('continuation_scopes' not in g and
                                g.get('instruction_digest')==key(instruction or '') for g in p['grants']))
                if fresh or direct:
                    p['grants'].append({'question_id':q,'owner_revision':revision,'answer_digest':key(answer),'source':'answer' if fresh else 'instruction','instruction_digest':key(instruction or '') if direct else None,'recorded_utc':now()})
                    if selected:p['grants'][-1]['continuation_scopes']=sorted(selected)
                    p.update(state='open',failures=0,question_id=None,answer_baseline=key(answer),question_grant_revision=revision)
                    released.append(p['id'])
            if released or changed:self.save()
        return released

    def view(self, maximum=12):
        with self.lock:
            def short(p):
                a=self.active(p)
                extra = {}
                if p.get('assets'):
                    extra.update(affected_assets=len(p['assets']), sample_assets=p['assets'][:5])
                if p.get('coverage_gap'):
                    pending = sorted(self.gap_tables.intersection(p['tables']))
                    remaining = sorted(set(p['tables']) - self.completed_tables)
                    extra.update(coverage_gap=p['coverage_gap'], unadmitted_count=len(pending),
                                 sample_unadmitted=pending[:5], remaining_count=len(remaining),
                                 sample_remaining=remaining[:5])
                    failures = [(t, f, m) for t in remaining for f,m in self.live_failures.get(t, {}).items()]
                    if failures:
                        table, family, message = failures[0]
                        extra.update(current_failed_jobs=len(failures), sample_failure={
                            'table_id':table, 'family':family, 'signature':clipped(message, 240)})
                return {**extra,'id':p['id'],'family':p['family'],'problem':clipped(p['signature'],400),'state':p['state'],'failed_attempts':p['failures'],'limit':LIMIT,'affected_tables':len(p['tables']),'sample_tables':p['tables'][:5],'question_id':p.get('question_id'),'active_attempt':a and {'id':a['id'],'approach':clipped(a['approach'],400),'links':a['links']}}
            open_=[p for p in self.records.values() if p['state']=='open']
            deferred=[p for p in self.records.values() if p['state']=='deferred']
            # Repeated member-specific errors can fill the entire observation.
            # Show breadth and scale without assuming a common root cause or
            # merging any original problem, intervention or owner permission.
            families={}
            for p in open_:
                families.setdefault(p['family'],[]).append(p)
            ranked=sorted(families.items(),key=lambda item:-sum(len(p['tables']) for p in item[1]))
            totals=[{'family':family,'problems':len(group),
                     'linked_tables':len({t for p in group for t in p['tables']})}
                    for family,group in ranked[:maximum]]
            sample=[group[0] for _,group in ranked[:maximum]]
            if len(sample)<maximum:
                sample.extend(p for _,group in ranked for p in group[1:])
            return {**({'coverage_issue':self.coverage_issue} if self.coverage_issue else {}),
                    'counts':dict(Counter(p['state'] for p in self.records.values())),
                    'open':[short(p) for p in sample[:maximum]],'open_families':totals,
                    'open_family_count':len(families),
                    'deferred':[short(p) for p in deferred[:maximum]],'full_worklist':str(self.path)}
