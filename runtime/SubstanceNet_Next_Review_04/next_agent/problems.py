"""Durable five-attempt owner policy. A problem is not a model call or a file count.

Problem identity follows the canonical unresolved table(s) and defect family.
An open attempt includes diagnosis, edits, checks, integration and scoped retry.
Only a returned unsuccessful attempt consumes a failure; resource deferrals and
interrupted work remain open. Owner release creates another five-attempt window,
never erases the prior evidence. The shared supervisor is the sole writer.
"""
from collections import Counter
import json
from pathlib import Path
import re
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


class Problems:
    def __init__(self, path, references=None):
        self.references = references
        self.path = Path(path)
        self.lock = threading.RLock()
        self.data = read(self.path, {'version': 1, 'problems': {}})
        self.records = self.data['problems']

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

    def discover(self, journal):
        """Use the complete indexed job journal, not the last 30 issue messages."""
        if not Path(journal).is_file():
            return
        with readonly(journal) as db:
            rows = db.execute(f"""SELECT family,task_id,state,json_extract(payload,'$.message'),json_extract(payload,'$.hold_kind')
                FROM jobs j WHERE state IN ('failed','held')
                AND {CANONICAL_JOB}
                AND NOT EXISTS(SELECT 1 FROM jobs v WHERE v.task_id=j.task_id AND v.state='validated'
                AND {CANONICAL_JOB})""").fetchall()
            complete = {r[0] for r in db.execute(f"SELECT DISTINCT task_id FROM jobs WHERE state='validated' AND {CANONICAL_JOB}")}
        with self.lock:
            refs = self.references or OriginalReferences(Path(journal).parent)
            unresolved = ({r[1] for r in rows} |
                          {t for p in self.records.values() for t in p['tables']}) - complete
            references = refs.resolved(unresolved, complete.__contains__)
            complete.update(references)
            by_table = {t:p['id'] for p in self.records.values() for t in p['tables']}
            by_group = {(p['family'],p['signature']):p['id'] for p in self.records.values()}
            changed = False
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
                if table not in p['tables']:
                    p['tables'].append(table); by_table[table]=identity; changed=True
                if p['state']=='resolved':
                    p['state']='deferred' if p['failures']>=LIMIT else 'open';changed=True
                    p.pop('reference_outcomes', None)
            for p in self.records.values():
                # Real canonical outcomes, not a child claiming success.
                if p['tables'] and set(p['tables']) <= complete and p['state']!='resolved':
                    a=self.active(p)
                    scoped_refs = {t: references[t] for t in sorted(p['tables']) if t in references}
                    result = ('All scoped original IDs have canonical validated jobs or explicit reference dispositions'
                              if scoped_refs else 'All scoped original table IDs validated')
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
            if resolved and p['tables']:
                raise ValueError('Table resolution requires verified canonical original-task outcomes; refresh problem evidence')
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
        """Only a new answer to this question or explicit ID-specific continuation releases it."""
        released=[]
        with self.lock:
            for p in self.records.values():
                if p['state']!='deferred' or not p.get('question_id'):continue
                q=p['question_id']; answer=str(answers.get(q,'') or '').strip()
                # A negative answer explicitly retains the deferral. A new
                # substantive answer to the exact question authorizes review.
                decline=bool(re.match(r'^(?:no(?:$|[.!?,\s])|(?:leave|keep) (?:this|the) problem deferred\b|(?:do not|don.t) (?:retry|continue|resume)\b|stop\b|defer\b|not yet\b)',answer,re.I))
                fresh=bool(answer and not decline and key(answer)!=p.get('answer_baseline'))
                # Explicit scope, not every new budget, status edit or restart.
                direct=bool(revision and revision!=p.get('question_grant_revision') and
                    re.search(r'(?:^|[\n;])\s*(?:please\s+)?(?:continue|retry|resume)\s+(?:problem\s+)?(?:'+re.escape(p['id'])+'|'+re.escape(q)+r')\b',instruction or '',re.I))
                if direct and any(g.get('instruction_digest')==key(instruction or '') for g in p['grants']):direct=False
                if fresh or direct:
                    p['grants'].append({'question_id':q,'owner_revision':revision,'answer_digest':key(answer),'source':'answer' if fresh else 'instruction','instruction_digest':key(instruction or '') if direct else None,'recorded_utc':now()})
                    p.update(state='open',failures=0,question_id=None,answer_baseline=key(answer),question_grant_revision=revision)
                    released.append(p['id'])
            if released:self.save()
        return released

    def view(self, maximum=12):
        with self.lock:
            def short(p):
                a=self.active(p)
                return {'id':p['id'],'family':p['family'],'problem':clipped(p['signature'],400),'state':p['state'],'failed_attempts':p['failures'],'limit':LIMIT,'affected_tables':len(p['tables']),'sample_tables':p['tables'][:5],'question_id':p.get('question_id'),'active_attempt':a and {'id':a['id'],'approach':clipped(a['approach'],400),'links':a['links']}}
            open_=[p for p in self.records.values() if p['state']=='open']
            deferred=[p for p in self.records.values() if p['state']=='deferred']
            return {'counts':dict(Counter(p['state'] for p in self.records.values())), 'open':[short(p) for p in open_[:maximum]], 'deferred':[short(p) for p in deferred[:maximum]],'full_worklist':str(self.path)}
