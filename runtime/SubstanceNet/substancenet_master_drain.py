"""Use the existing catalog, job journal, and worker pool for unattended conversion."""
from collections import Counter, defaultdict
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import time


def _pending(work, rows):
    # Read only the coverage projection. The live journal below takes precedence
    # over an older pending flag, including jobs just recovered after shutdown.
    path = work / 'file-coverage.sqlite3'
    if not path.is_file():
        from substancenet_master_coverage import collect_file_coverage
        result = collect_file_coverage(work, force=True)
        if result.get('state') != 'measured':
            raise ValueError('Cannot select unfinished tables without the coverage index')
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=30)) as db:
        db.execute('BEGIN')
        query = """SELECT t.table_id,t.asset_id,a.source_row
            FROM tables t JOIN assets a USING(asset_id)
            LEFT JOIN journal_tables j USING(table_id)
            LEFT JOIN linked_tables l USING(table_id)
            WHERE t.schema_complete=1 AND t.identity_conflict=0
              AND NOT COALESCE(j.complete,0) AND NOT COALESCE(l.complete,0)
              AND NOT COALESCE(l.reference,0) AND a.state!='non_data_reference'"""
        if rows:
            query += " AND a.source_row IN (" + ','.join('?' for _ in rows) + ")"
        yield from db.execute(query, rows)


def _eligible(conn, task):
    for state, hold in conn.execute("""SELECT state,
            CASE WHEN state='held' THEN json_extract(payload,'$.hold_kind') END
            FROM jobs WHERE task_id=? AND family NOT LIKE '%-private-pilot'
            AND family NOT LIKE '%-private-unresolved'""", (task,)):
        if state in ('validated','failed','running','output_written','planned'):
            return False
        if state == 'held' and hold != 'resource':
            return False
    return True


def pending_catalog(stack, work, original, journal, rows, invocation, controls):
    """Limit discovery and planning to uniquely bound, still-eligible selectors.

    This temporary, metadata-only catalog is private to the planner. The worker
    reads the original catalog for each descriptor using its normal checks.
    """
    if any(type(row) is not int or row < 1 for row in rows):
        raise ValueError('Expected positive source rows')
    summary = invocation['drain'] = dict(families=0, eligible=0, excluded=0,
        missing_binding=0, no_reader=0, ambiguous=0, family_results=[])
    planner = sqlite3.connect(':memory:')
    stack.callback(planner.close)
    planner.executescript("""
        CREATE TABLE records(catalog, ordinal, identity, source_row, asset_id, payload,
                             PRIMARY KEY(catalog,identity));
        CREATE INDEX source ON records(catalog,source_row,asset_id,ordinal);
    """)
    excludes = os.environ.get('SUBSTANCENET_DEFERRED_TABLES')
    deferred = set(json.loads(Path(excludes).read_text())) if excludes and Path(excludes).is_file() else set()
    def lookup(kind, identity):
        found = original.execute("""SELECT catalog,ordinal,identity,source_row,asset_id,payload
            FROM records WHERE catalog=? AND identity=? LIMIT 2""", (kind,identity)).fetchall()
        return found[0] if len(found) == 1 else None
    with planner:
        for n,(task,asset,row) in enumerate(_pending(work, tuple(rows))):
            if n % 64 == 0 and controls.read()['action'] == 'stop':
                break
            if task in deferred or not _eligible(journal.connection,task):
                summary['excluded'] += 1
                continue
            r = lookup('tables',task)
            a = lookup('assets',asset)
            if not r or not a or r[3:5] != (row,asset) or a[3] != row:
                summary['missing_binding'] += 1
                continue
            table = json.loads(r[5])
            if (table.get('table_id') != task or table.get('asset_id') != asset
                    or table.get('row',row) != row or not table.get('schema_complete')
                    or json.loads(a[5]).get('asset_id') != asset):
                summary['missing_binding'] += 1
                continue
            # Names and types define a reusable tabular layout across files.
            # A sequence reader binds its varying width from the census instead.
            schema = lookup('schemas',table.get('schema_id'))
            if schema:
                planner.execute("INSERT OR IGNORE INTO records VALUES(?,?,?,?,?,?)",schema)
            planner.execute("INSERT OR IGNORE INTO records VALUES(?,?,?,?,?,?)",a)
            planner.execute("INSERT INTO records VALUES(?,?,?,?,?,?)",r)
    return planner


def bind_families(planner, configurations, select, invocation):
    """Use exactly the installed selector. Leave ambiguous table IDs for repair."""
    pending = defaultdict(list)
    by_row = defaultdict(list)
    for c in configurations:
        if not c['family'].endswith(('-private-pilot','-private-unresolved')):
            by_row[c['source_row']].append(c)
    summary = invocation['drain']
    for task, asset, row, payload in planner.execute(
            "SELECT identity,asset_id,source_row,payload FROM records WHERE catalog='tables'"):
        table = json.loads(payload)
        matches = [c['family'] for c in by_row[row] if select(table,c)]
        if len(matches) != 1:
            summary['ambiguous' if matches else 'no_reader'] += 1
            continue
        pending[matches[0]].append((task,asset))
        summary['eligible'] += 1
    # Prefer families covering many files. Smaller per-file jobs break ties.
    order = {family:(-len({a for _,a in pairs}),len(pairs),family)
             for family,pairs in pending.items()}
    return sorted([dict(c,table_ids=tuple(task for task,_ in pending[c['family']]))
                   for c in configurations if c['family'] in pending],
                  key=lambda c:order[c['family']])


def layout_key(planner, config, task):
    """Choose a pilot within the actual family and input structure."""
    raw, = planner.execute("SELECT payload FROM records WHERE catalog='tables' AND identity=?",
                           (task,)).fetchone()
    table = json.loads(raw)
    sample = table.get('sampling') or {}
    member = table.get('archive_member') or ''
    binding = table.get('schema_id')
    if table.get('native_partitions') and table.get('row') == 47:
        # ACS estimate and margin sequences use different variable names and
        # widths, read from the exact sequence schema for every job.
        binding = ('acs',table.get('edition'),str(table.get('name',''))[:1])
    else:
        record = planner.execute("SELECT payload FROM records WHERE catalog='schemas' AND identity=?",
                                 (binding,)).fetchone()
        fields = json.loads(record[0]).get('fields') if record else None
        if fields:
            binding = [[f.get(k) for k in ('name','position','data_type','type','width','candidate_header')] for f in fields]
    parts = [config['family'],table.get('format'),Path(member).suffix.lower(),
             table.get('json_container'),sample.get('delimiter'),sample.get('encoding'),binding]
    return hashlib.sha256(json.dumps(parts,sort_keys=True).encode()).hexdigest()


def drain_families(planners, chunks, execute, controls, invocation, report, planner_db, journal, checks, rejected):
    """Run one layout pilot before releasing its peers to the bounded worker pool."""
    summary = invocation['drain']
    summary.update(pilots=0, pilot_deferred=0, review_layouts=0)
    total = Counter(workers_spawned=0, submitted_groups=0, completed_groups=0,
                    interrupted_groups=0, resource_deferred=0)
    peak, stopped, reason = 0, False, None

    def allowed():
        nonlocal stopped
        while not stopped and controls.read()['action'] == 'pause':
            report('Paused before admitting more work')
            time.sleep(0.5)
        stopped = stopped or controls.read()['action'] != 'run'
        return not stopped

    def process(group,phase):
        nonlocal peak, stopped, reason
        if not group or not allowed():
            return
        summary['phase'] = phase
        report(phase + ' for ' + summary['current'])
        # The pool buffers a bounded number of jobs. If a sample fails, keep
        # jobs it already holds and skip unissued peers of the same layout.
        def remaining():
            for chunk in group:
                task = chunk['jobs'][0]['task_id']
                if checks[task]['layout'] in blocked or checks[task]['layout'] in review:
                    summary['pilot_deferred'] += 1
                    continue
                yield chunk
        result = execute(remaining())
        for k in total:
            total[k] += result.get(k,0)
        peak = max(peak,result.get('peak_active_workers',0))
        reason = result.get('deferred_reason') or reason
        stopped = result['stopped']

    # A check that exposed a mismatch stays visible across launches until a
    # scoped repair resolves it. No automatic retry of an affected layout.
    blocked = {key for key, in journal.connection.execute(
        """SELECT json_extract(payload,'$.batch_check.layout') FROM jobs
           WHERE state IN ('held','failed')
           AND (json_extract(payload,'$.hold_kind')='quality_check'
                OR (json_extract(payload,'$.batch_check.sample')='pilot'
                    AND COALESCE(json_extract(payload,'$.hold_kind'),'')!='resource'))""") if key}
    review = rejected
    for config, planner in planners:
        if not allowed():
            break
        started = time.monotonic()
        base = {k:invocation[k] for k in ('validated_tables','failed_tables','held_tables')}
        family = config['family']
        groups = defaultdict(list)
        for chunk in chunks([(config,planner)]):
            if len(chunk['jobs']) != 1:
                raise ValueError('Batch checks require one table per admission decision')
            task = chunk['jobs'][0]['task_id']
            layout = layout_key(planner_db,config,task)
            checks[task].update(layout=layout, asset=chunk['asset_id'], row=config['source_row'])
            if layout in blocked:
                review.add(layout)
                summary['pilot_deferred'] += 1
                continue
            groups[layout].append((task,chunk))
        if not groups:
            continue
        summary['families'] += 1
        summary['current'] = family
        summary['family_size'] = sum(map(len,groups.values()))
        summary['starting_validated'] = invocation['validated_tables']
        pilots = []
        for batch in groups.values():
            # Prefer a pilot that is likely to fit even under a tight disk limit.
            batch.sort(key=lambda t:(t[1]['disk_bytes']+t[1].get('input_bytes',0), t[0]))
            task, chunk = batch[0]
            checks[task]['sample'] = 'pilot'
            pilots.append(chunk)
        summary['pilots'] += len(pilots)
        process(pilots,'Checking pilots')
        if not allowed():
            break
        peers = []
        for batch in groups.values():
            pilot = journal.get(family,batch[0][0]) or {}
            if pilot.get('state') != 'validated' or pilot.get('batch_check',{}).get('passed') is not True:
                summary['pilot_deferred'] += len(batch)-1
                review.add(checks[batch[0][0]]['layout'])
                continue
            # One reproducible selection per group of at most 20 later outputs.
            for start in range(1,len(batch),20):
                window = batch[start:start+20]
                chosen = min(window,key=lambda pair:hashlib.sha256(pair[0].encode()).digest())[0]
                checks[chosen]['sample'] = 'spot'
                peers.extend(chunk for _,chunk in window)
        process(peers,'Converting and spot-checking')
        review.update(blocked.intersection(groups))
        summary['family_results'].append(dict(family=family,
            seconds=round(time.monotonic()-started,3),
            **{k:invocation[k]-base[k] for k in base}))
        summary['current'] = None
    summary.update(review_layouts=len(review), resource_deferred=total['resource_deferred'])
    return dict(total,peak_active_workers=peak,stopped=stopped or controls.read()['action']=='stop',
                deferred_reason=reason)
