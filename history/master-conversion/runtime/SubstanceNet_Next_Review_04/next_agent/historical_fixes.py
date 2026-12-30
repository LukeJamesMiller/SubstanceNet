"""Narrow adjudication of integrated, exact pre-worklist repair cohorts.

No caller-supplied IDs, paths, families, reference classifications or outcomes.
The retained original selector bytes establish scope, never success.
"""
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from .original_outcomes import CANONICAL_JOB
from .repair_admission import historical_originals
from .retained import FROZEN_REVISION, readonly
from .state import read

MAX_FIXES = 6
MAX_TABLES = 1500
MAX_SELECTOR_BYTES = 8 * 1024 * 1024
DDL_COUNT = 17688
DDL_KIND = 'fbi_ddl'


@dataclass(frozen=True)
class Scope:
    source: str
    selector: tuple
    field: str | None
    digest: str
    count: int
    family: str | None  # Canonical native family, not a wildcard.
    integrated_utc: str
    label: str
    kind: str = 'standard'
    source_row: int = 29  # For non-native selectors.
    native_ids: tuple = ()  # Exact accepted IDs in a mixed cohort.
    worklist_sha256: str | None = None  # Reviewed historical member/problem pairs only.
    staged_review_digest: str | None = None  # Exact prior review when integration is recorded separately.


# Reviewed against each original retained report/selector. Partial, ambiguous,
# unintegrated, superseded and unsupported fixes are absent.
REVIEWED = {}  # Site-specific mappings are held privately.


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def select(fix_ids):
    if (not isinstance(fix_ids, list) or not 1 <= len(fix_ids) <= MAX_FIXES
            or any(not isinstance(f, str) or f not in REVIEWED for f in fix_ids)
            or len(set(fix_ids)) != len(fix_ids)):
        raise ValueError(f'Select 1–{MAX_FIXES} distinct, exact reviewed historical fix IDs')
    scopes = {key: REVIEWED[key] for key in sorted(fix_ids)}
    # Only this pinned inventory may exceed ordinary original/request bounds.
    if any(s.kind == DDL_KIND for s in scopes.values()) and len(scopes) != 1:
        raise ValueError('Review the exact FBI DDL inventory on its own')
    if not any(s.kind == DDL_KIND for s in scopes.values()) and sum(s.count for s in scopes.values()) > MAX_TABLES:
        raise ValueError(f'At most {MAX_TABLES} original IDs per historical batch')
    return scopes


def selector(path, scope):
    limit = 20 * 1024 * 1024 if scope.kind == DDL_KIND else MAX_SELECTOR_BYTES
    with path.open('rb') as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit or sha256(raw).hexdigest() != scope.digest:
        raise ValueError(f'Reviewed original selector differs: {scope.label}')
    ids, items = [], {}
    prefix = (scope.family or f'row-{scope.source_row:02}').split('-')[:2]
    for line in raw.decode('utf-8').splitlines():
        item = line.strip()
        if not item:
            continue
        row = None
        if scope.field:
            row = item = json.loads(item)
            for field in scope.field.split('.'):
                item = item[field]
        if not isinstance(item, str) or not re.fullmatch('-'.join(prefix) + '-table-[0-9a-f]{24}', item):
            raise ValueError(f'Invalid original table selector: {scope.label}')
        ids.append(item)
        items[item] = row
    if len(ids) != scope.count or len(set(ids)) != scope.count:
        raise ValueError(f'Reviewed selector count or uniqueness differs: {scope.label}')
    return sorted(ids), items


def selector_ids(path, scope):
    return selector(path, scope)[0]


def _is_native(scope, table):
    return scope.family and (scope.kind != 'hud_json' or table in scope.native_ids)


def _journal(path, groups):
    snapshots = {}
    with readonly(path) as db:
        db.execute('BEGIN')
        for identity, (scope, tables, items) in groups.items():
            entries = []
            for table in tables:
                rows = db.execute(f'SELECT family,state,updated_utc,payload FROM jobs '
                                  f'WHERE task_id=? AND {CANONICAL_JOB} ORDER BY family', (table,)).fetchall()
                alias_rows = []
                if scope.kind == 'lehd_namespaces':
                    alias = items[table]['task_id']
                    alias_rows = db.execute('SELECT family,state,updated_utc,payload FROM jobs '
                                            'WHERE task_id=? AND family=?', (alias, 'lehd')).fetchall()
                    item = items[table]
                    for candidates, family, task, manifest, root in (
                        (rows, 'row-56-parquet', table, item['canonical_manifest'], item['canonical_output_root']),
                        (alias_rows, 'lehd', alias, item['manifest'], 'vertical-aggregate'),
                    ):
                        exact = [r for r in candidates if r[0] == family]
                        if len(exact) != 1 or exact[0][1] != 'validated':
                            raise ValueError(f'{scope.label}: expected both canonical pair receipts for {table}')
                        job = json.loads(exact[0][3])
                        if (job.get('task_id'), job.get('state'), job.get('manifest'), job.get('output_root'),
                            job.get('rows'), job.get('build_fingerprint')) != (
                                task, 'validated', manifest, root, item['rows'], Path(manifest).parent.name):
                            raise ValueError(f'{scope.label}: changed paired receipt for {table}')
                        if family == 'lehd' and job.get('request_fingerprint') != item['request_fingerprint']:
                            raise ValueError(f'{scope.label}: changed relink request for {table}')
                    entries.append((table, rows, alias_rows))
                elif _is_native(scope, table):
                    exact = [r for r in rows if r[0] == scope.family]
                    if len(exact) != 1 or exact[0][1] != 'validated':
                        raise ValueError(f'{scope.label}: expected a validated canonical job for {table} in {scope.family}')
                    family, state, stamp, payload = exact[0]
                    job = json.loads(payload)
                    if (job.get('task_id') != table or job.get('state') != state
                            or not all(isinstance(job.get(k), str) and job[k] for k in
                                       ('manifest', 'build_fingerprint', 'request_fingerprint'))):
                        raise ValueError(f'{scope.label}: invalid journal receipt for {table}')
                    entries.append((family, table, stamp, job))
                else:
                    if any(r[1] not in ('failed', 'held', 'interrupted') for r in rows):
                        raise ValueError(f'{scope.label}: reference conflicts with current canonical work for {table}')
                    entries.append((table, rows))
            snapshots[identity] = entries
    return snapshots


def _verify_native(service, requests):
    if not requests:
        return {}
    proofs = _engine(service, requests)
    found = {(p['family'], p['task_id']): p for p in proofs}
    if len(proofs) != len(requests) or found.keys() != {(p['family'], p['task_id']) for p in requests}:
        raise ValueError('Canonical output verification did not return every exact original job')
    return found


def _engine(service, request, *args):
    # Use the live engine's read-only verifier in a fresh Parquet process. Do
    # not invoke the writer/adoption helper or import an old runtime overlay.
    interpreter = Path.home()/'substancenet-parquet/bin/python'
    package = Path(__file__).resolve().parent.parent
    env = {'PATH': os.defpath, 'PYTHONPATH': os.pathsep.join(map(str, (service.repository, package)))}
    done = subprocess.run([str(interpreter), '-B', '-m', 'next_agent.historical_fixes', str(service.work), *args],
                          input=json.dumps(request), capture_output=True, text=True, cwd=service.repository, env=env)
    if done.returncode:
        raise ValueError('Canonical output verification failed: ' + (done.stderr.strip().split('\n')[-1] or f'exit {done.returncode}')[:600])
    return json.loads(done.stdout)

def prepare(service, references, scopes, fixes, *, worklist_conflicts, retained_patch):
    work = service.work
    if read(work/'inputs/input_inventory.json', {}).get('evidence_revision') != FROZEN_REVISION:
        raise ValueError('Historical review is restricted to the frozen master inventory')
    groups, retained, retained_reports, selectors = {}, {}, {}, {}
    all_tables = historical_originals(fixes)
    for identity, scope in scopes.items():
        f = fixes.get(identity, {})
        if (not f or f.get('closed') or f['tables'] or f['problems']
                or set(f['sources']) != {scope.source} or f.get('rejected_sources')
                or f.get('integrated', {}).get('utc') != scope.integrated_utc):
            raise ValueError(f'{scope.label}: needs the exact pending integrated historical fix; use ordinary adjudication for bound work')
        report = service.directory/'sessions'/scope.source
        review_path, session_path = report/'review.json', report/'session.json'
        review = read(review_path, {})
        session = read(session_path, {})
        direct_review = (review.get('disposition') == 'integrated'
                         and review.get('recorded_utc') == scope.integrated_utc)
        # The publisher session retained its pre-admission review; the later
        # integration is independently recorded in the admission ledger above.
        staged_review = (scope.staged_review_digest and review.get('disposition') == 'needs_followup'
                         and f['integrated'].get('disposition') == 'integrated'
                         and sha256(review_path.read_bytes()).hexdigest() == scope.staged_review_digest)
        if (review.get('identity') != scope.source or not (direct_review or staged_review)
                or session.get('state') != 'complete'
                or (session.get('resumed_utc') or '') > scope.integrated_utc):
            raise ValueError(f'{scope.label}: missing or changed retained integration review')
        patch_evidence = next((evidence for change, evidence in retained_patch(session_path, session)
                               if change == identity), None)
        if not patch_evidence:
            raise ValueError(f'{scope.label}: exact retained patch is missing or changed')
        where, relative = scope.selector
        root = (work if where == 'work' else report if where == 'report'
                else service.directory/'sessions'/where)
        path = (root/relative).resolve()
        if not path.is_relative_to(root.resolve()):
            raise ValueError(f'{scope.label}: original selector escapes its retained root')
        ids, items = selector(path, scope)
        overlap = sorted(worklist_conflicts(ids))
        expected_overlap = scope.worklist_sha256 if scope.worklist_sha256 is not None else digest([])
        if all_tables.intersection(ids) or digest(overlap) != expected_overlap:
            raise ValueError(f'{scope.label}: overlapping originals or current worklist binding; review separately')
        all_tables.update(ids)
        if scope.native_ids and (len(set(scope.native_ids)) != len(scope.native_ids) or not set(scope.native_ids) <= set(ids)):
            raise ValueError(f'{scope.label}: protected native IDs differ from the exact selector')
        groups[identity] = (scope, ids, items)
        selectors[identity] = path
        retained[identity] = list(dict.fromkeys([*patch_evidence, str(session_path), str(review_path), str(path)]))
        retained_reports[identity] = [session, review, overlap]

    journal = work/'parallel_batches.sqlite3'
    snapshots = _journal(journal, groups)
    requests = [{'family': r[0], 'task_id': r[1]} for rows in snapshots.values() for r in rows if len(r) == 4]
    physical = _verify_native(service, requests) if requests else {}
    records = {}
    for identity, (scope, ids, _) in groups.items():
        evidence = retained[identity]
        native_rows = [r for r in snapshots[identity] if len(r) == 4]
        proof = [physical[(family, table)] for family, table, _, _ in native_rows]
        for item, (_, table, _, job) in zip(proof, native_rows):
            if (item['state'] != 'validated' or item['physical_status'] != 'complete'
                    or item['build_fingerprint'] != job['build_fingerprint']
                    or item.get('request_fingerprint') != job['request_fingerprint']
                    or item.get('manifest') != job['manifest']
                    or item.get('output_root') != job.get('output_root', scope.family+'-batch')
                    or item.get('association_receipt') != job.get('association_receipt')):
                raise ValueError(f'{scope.label}: verified output and canonical job disagree for {table}')
        evidence.append(str(journal))
        counts = dict(canonical_validated=len(proof))
        if scope.kind != 'standard':
            from .historical_special import EVIDENCE, KINDS
            special = _engine(service, {'selector': str(selectors[identity]), 'kind': scope.kind}, '--special')
            verified_ids = [t for t in ids if not _is_native(scope, t)]
            if special.get('count') != len(verified_ids) or special.get('ids_sha256') != digest(verified_ids):
                raise ValueError(f'{scope.label}: special verifier did not return every exact original ID')
            evidence.extend(str(work/name) for name in EVIDENCE[scope.kind])
            if scope.kind == 'lehd_namespaces':
                evidence.append(str(work/special['source_index']))
            kind = KINDS[scope.kind]
            counts.update({kind if scope.kind != 'hud_json' else 'verified_reference_only': len(verified_ids)})
            proof = dict(native=proof, special=special)
        elif scope.family:
            kind = 'canonical_validated'
        else:
            # CMS POS sidecars need an exact private reference disposition;
            # neither a convertible table nor a different reference kind is a substitute.
            proof = references.cms_pos_sidecars(ids)
            if set(proof) != set(ids) or any(p.get('reference_kind') != 'cms_pos_sidecar' for p in proof.values()):
                raise ValueError(f'{scope.label}: verified canonical reference dispositions {len(proof)}/{len(ids)}')
            evidence.extend(str(work/name) for name in ('output-reconciliation.jsonl', 'inputs/catalog.sqlite3'))
            kind = 'verified_reference_only'
            counts[kind] = len(proof)
        records[identity] = {'label': scope.label, 'source': scope.source, 'kind': kind, 'count': len(ids),
                             'outcome_counts': {k: v for k, v in counts.items() if v},
                             'family': scope.family, 'selector_sha256': scope.digest, 'tables': ids,
                             'proof_sha256': digest([snapshots[identity], proof, retained_reports[identity]]),
                             'evidence': evidence, 'receipts': proof}
    if snapshots != _journal(journal, groups):
        raise ValueError('Canonical jobs changed during verification; take a new preview after they settle')
    return records


def _engine_main():
    # The engine helper binds frozen catalog/source/immutable TABLE and READY,
    # coordinator acceptance and unchanged output file stats without rereads.
    # Keep the exact manifest identity in the preview digest as well as build ID.
    from substancenet_master_outcomes import _job, _output_evidence, _read_json, _within

    work = Path(sys.argv[1])
    requests = json.load(sys.stdin)
    if not 1 <= len(requests) <= MAX_TABLES:
        raise ValueError('Invalid historical verification size')
    result = []
    with readonly(work/'parallel_batches.sqlite3') as db:
        db.execute('BEGIN')
        for request in requests:
            family, table = request['family'], request['task_id']
            if family.endswith(('-private-pilot', '-private-unresolved')):
                raise ValueError('Private runs are not canonical historical evidence')
            job = _job(db, family, table)
            if job['state'] != 'validated':
                raise ValueError(f'Expected a validated canonical job: {family}/{table}')
            proof = _output_evidence(work, job.get('output_root', family+'-batch'), job['manifest'], table)
            association = job.get('association_receipt')
            if association:
                receipt, _ = _read_json(_within(work, association))
                if any(receipt.get(k) != v for k, v in dict(
                        family=family, task_id=table, manifest_sha256=proof['manifest_sha256'],
                        ready_sha256=proof['ready_sha256'], build_fingerprint=proof['build_fingerprint']).items()):
                    raise ValueError(f'Canonical association receipt differs: {family}/{table}')
            compact = ('physical_status', 'manifest', 'output_root', 'manifest_sha256',
                       'ready_sha256', 'build_fingerprint', 'request_fingerprint')
            result.append(dict(family=family, task_id=table, state='validated', association_receipt=association,
                               **{k: proof[k] for k in compact}))
    print(json.dumps(result))


if __name__ == '__main__':
    if sys.argv[2:] == ['--special']:
        from .historical_special import engine_main
        engine_main(Path(sys.argv[1]), json.load(sys.stdin))
    else:
        _engine_main()
