"""Single-supervisor, durable admission ledger for concrete returned changes."""
from hashlib import sha256
import re
import threading

from .state import now, read, write

HIGH, LOW = 15, 5
SOLVE, IMPLEMENT = 'solve_blockers', 'implement_fixes'


def transition(mode, count):
    if mode not in (None, SOLVE, IMPLEMENT):
        raise ValueError('Invalid retained repair mode')
    if count >= HIGH:
        return IMPLEMENT
    if count <= LOW or mode is None:
        return SOLVE
    return mode


def patch_key(data):
    """Recognize real changes and deduplicate exact patches (not prose or filenames).

    Ignore Git blob indices and shifted hunk positions, but retain paths,
    removed/added lines, context, and whitespace (significant in Python).
    """
    git = data.startswith(b'diff --git ')
    unified = data.startswith(b'--- ') and b'\n+++ ' in data
    if not (git or unified):
        return None
    raw = data.split(b'\n')
    in_hunk = change = False
    for line in raw:
        if line.startswith((b'diff --git ', b'--- ')):
            in_hunk = False
        if line.startswith(b'@@ '):
            in_hunk = True
        elif ((in_hunk and line[:1] in (b'+',b'-'))
              or line.startswith((b'GIT binary patch', b'rename to ', b'new mode '))):
            change = True
            break
    if not change:
        return None
    headers = set(raw)
    lines = []
    for line in raw:
        if re.fullmatch(rb'index [0-9a-f]+\.\.[0-9a-f]+(?: [0-7]+)?', line):
            continue
        if line.startswith(b'diff --git ') and (b'--- ' + line.split(b' ', 2)[2].split(b' ',1)[0]) in headers:
            continue  # Ordinary Git/unified diffs share the same file headers.
        lines.append(re.sub(rb'^@@ -\d+(,\d+)? \+\d+(,\d+)? @@.*$', b'@@', line))
    return 'patch-'+sha256(b'\n'.join(lines)).hexdigest()


def historical_originals(fixes):
    """An expanded fix can reopen without erasing its prior historical proof."""
    return {table for f in fixes.values()
            for event in [f.get('closed', {}), *f.get('prior_validations', [])]
            for table in event.get('historical', {}).get('tables', [])}


class RepairAdmission:
    def __init__(self, directory):
        self.path = directory/'repair-admission.json'
        self.lock = threading.RLock()

    def _read(self):
        state = read(self.path, {'version': 1, 'fixes': {}, 'mode': None})
        if state['version'] != 1 or state['mode'] not in (None, SOLVE, IMPLEMENT):
            raise ValueError('Unsupported retained repair-admission state')
        return state

    def _save(self, state, revision=None, *, preview=False):
        count = sum(not f.get('closed') for f in state['fixes'].values())
        mode = transition(state['mode'], count)
        if state['mode'] != mode:
            state.update(mode=mode, transitioned_utc=now(), transition_pending_count=count)
        if not state.get('applied_utc'):
            state['applied_utc'] = now()
        if revision and revision != state.get('directions_revision'):
            state.update(directions_revision=revision, received_utc=now())
        if not preview and read(self.path) != state:
            write(self.path, state)
        pending = sorted((k for k, f in state['fixes'].items() if not f.get('closed')),
                         key=lambda k: (-len(state['fixes'][k]['tables']), k))
        return {**state, 'pending_fix_count': count, 'pending_fix_ids': pending, 'high': HIGH, 'low': LOW,
                'constraint': ('New independent repair investigations not admitted; targeted follow-up and conversion remain eligible'
                               if mode == IMPLEMENT else '')}

    def sync(self, returned=(), revision=None, events=(), resolved=None, *, preview=False):
        """Ingest and reconcile one observation before evaluating hysteresis."""
        with self.lock:
            state = self._read()
            for change, source, scope, tables, evidence in returned:
                if not re.fullmatch(r'[a-z0-9][a-z0-9._-]{0,159}', change) or not evidence:
                    raise ValueError('A fix requires a stable change key and concrete evidence')
                f = state['fixes'].setdefault(change, {'sources':{}, 'tables':[], 'problems':[], 'returned_utc':now()})
                f['sources'].setdefault(source, list(evidence))
                if f.get("closed", {}).get("disposition") == "validated" and (
                        set(tables) - set(f["tables"]) or (scope and scope not in f["problems"])):
                    f.setdefault("prior_validations", []).append(f.pop("closed"))
                if not f.get('closed'):
                    f['tables'] = sorted(set(f['tables']) | set(tables))
                    if scope:
                        f['problems'] = sorted(set(f['problems']) | {scope})
            for source, disposition, note, evidence, date in events:
                if not note or not evidence:
                    continue
                for f in state['fixes'].values():
                    if source not in f['sources'] or f.get('closed'):
                        continue
                    event = {'disposition':disposition, 'utc':date or now(), 'note':note, 'evidence':list(evidence)}
                    if disposition == 'integrated':
                        f.setdefault('integrated',event)
                    elif disposition == 'rejected':
                        f.setdefault('rejected_sources',{})[source] = event
            for f in state['fixes'].values():
                if not f.get('closed') and f['sources'].keys() <= f.get('rejected_sources',{}).keys():
                    f['closed'] = max(f['rejected_sources'].values(), key=lambda event: event['utc'])
                elif (not f.get('closed') and f.get('integrated') and f['problems']
                      and all((resolved or {}).get(p, '') >= f['integrated']['utc'] for p in f['problems'])):
                    f['closed'] = {'disposition':'validated',
                                   'utc':max(resolved[p] for p in f['problems']),
                                   'note':'Integrated fix; all linked original problems have verified resolution',
                                   'evidence':f['problems']}
            return self._save(state, revision, preview=preview)

    def mark(self, identity, disposition, note, evidence):
        if disposition not in ('integrated','validated','rejected') or not note.strip() or not evidence:
            raise ValueError('Record a disposition, reason and concrete evidence')
        with self.lock:
            state = self._read()
            f = state['fixes'].get(identity)
            if f is None:
                raise ValueError('Use an exact recorded fix ID')
            if not f.get('closed'):
                event = {'disposition':disposition, 'utc':now(), 'note':note, 'evidence':list(evidence)}
                if disposition == 'integrated':
                    f.setdefault('integrated',event)
                else:
                    if disposition == 'validated' and not f.get('integrated'):
                        raise ValueError('Record integration before validation')
                    f['closed'] = event
            return self._save(state)

    def validate_historical(self, expected, verified, token, note):
        """Commit one prepared historical batch via a single durable replace."""
        if not expected or expected.keys() != verified.keys() or not note.strip():
            raise ValueError('Missing complete historical validation evidence')
        with self.lock:
            state = self._read()
            fixes = state['fixes']
            for key, prior in expected.items():
                if (fixes.get(key) != prior or prior.get('closed') or not prior.get('integrated')
                        or prior['tables'] or prior['problems']):
                    raise ValueError('Historical ledger changed; refresh and take a new preview')
            credited = historical_originals(fixes)
            tables = [table for r in verified.values() for table in r['tables']]
            if len(set(tables)) != len(tables) or credited.intersection(tables):
                raise ValueError('Historical originals overlap a previously credited scope or this batch')
            when = now()
            for key, record in verified.items():
                fixes[key]['tables'] = list(record['tables'])
                fixes[key]['closed'] = {
                    'disposition': 'validated', 'utc': when, 'note': note,
                    'evidence': list(record['evidence']),
                    'historical': {**record, 'preview_sha256': token},
                }
            return self._save(state)


def summary(view):
    # Never include private paths, retained proposal text, or exact task IDs
    # in machine-readable reporting committed to the repository.
    return {k: view[k] for k in ('mode','pending_fix_count','high','low','constraint',
                                  'directions_revision','received_utc','applied_utc',
                                  'transitioned_utc','transition_pending_count','issue') if k in view}


def report_line(view, previous, *, conversion='unknown', repairs='unknown', constraint=''):
    if view.get('issue'):
        return '**Repair policy not applied:** '+view['issue']+'.\n\n'
    if not view:
        return ''
    after = previous.get('observed_utc') or ''
    integrated = [k for k, f in sorted(view['fixes'].items()) if f.get('integrated', {}).get('utc','') > after]
    validated = [k for k, f in sorted(view['fixes'].items()) if f.get('closed', {}).get('disposition') == 'validated' and f['closed']['utc'] > after]
    pretty = view['mode'].replace('_',' ').capitalize()
    return (f'**Repair mode:** {pretty}; **{view["pending_fix_count"]} pending fixes** '
            f'(switch at {HIGH}, resume at {LOW}). Active workers: {conversion} conversion, {repairs} repair.\n\n'
            f'**Fixes since previous report:** {len(integrated)} integrated, {len(validated)} validated.\n\n'
            f'**Repair policy:** read directions revision {view.get("directions_revision", "unknown")} '
            f'at {view.get("received_utc", "unknown")}; first enforced {view.get("applied_utc", "unknown")}; '
            f'last transition {view.get("transitioned_utc", "unknown")}.\n\n'
            f'**Constraints:** {"; ".join(x for x in (view.get("constraint"), constraint) if x) or "None reported"}.\n\n')
