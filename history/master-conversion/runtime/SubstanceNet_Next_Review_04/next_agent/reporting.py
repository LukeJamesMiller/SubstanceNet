"""Comparable observations from existing checkpoints; no source or catalog scan.

A watch, the automatic terminal reporter and GitHub use independent baselines.
The underlying measurement timestamp is retained for every metric. A cached
coverage count is not a fresh measurement of zero progress.
"""
from datetime import datetime
import math
from pathlib import Path
import shutil

GIB = 2**30


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def seconds_between(start, end):
    try:
        return (datetime.fromisoformat(end.replace('Z', '+00:00')) -
                datetime.fromisoformat(start.replace('Z', '+00:00'))).total_seconds()
    except (AttributeError, TypeError, ValueError):
        return None


def disk_sample(work):
    result = {}
    for name, path in [('primary', Path.home()), ('data', Path(work))]:
        try:
            result[name] = shutil.disk_usage(path).free
        except OSError:
            pass
    return result


# Explicit units and scope: batch totals are not unique original-task counts.
METRICS = {
    'completed_files': ('Completed source files', 'count'),
    'coverage_percent': ('File coverage', 'pp'),
    'pending_files': ('Pending source files', 'count'),
    'partial_files': ('Partial source files', 'count'),
    'blocked_files': ('Blocked source files', 'count'),
    'validated_batches': ('Validated batch tables', 'count'),
    'output_records': ('Output records', 'count'),
    'output_bytes': ('Accounted Parquet bytes', 'gib'),
    'failed_batches': ('Failed batch tables', 'count'),
    'held_batches': ('Held batch tables', 'count'),
    'active_workers': ('Active conversion workers', 'count'),
    'active_repairs': ('Active repair agents', 'count'),
    'ready_repairs': ('Returned repairs', 'count'),
    'primary_free': ('Primary free space', 'gib'),
    'data_free': ('Data-volume free space', 'gib'),
    'run_spending': ('Run charges', 'usd'),
    'project_spending': ('Project charges', 'usd'),
    'pending_reservations': ('Pending reservations', 'usd'),
}


def measurements(document):
    """Extract only numeric observations that actually exist."""
    result = {}
    observed = document.get('observed_utc')
    coverage = document.get('file_coverage') or document.get('saved_file_coverage') or {}
    files = coverage.get('files') or {}
    worker = document.get('worker_checkpoint') or {}
    counts = document.get('counts') or worker.get('counts') or {}
    worker_time = document.get('worker_checkpoint_utc') or worker.get('updated_utc')
    resources = document.get('resources') or worker.get('resources') or {}
    spending = document.get('spending') or {}
    scope = document.get('task_key')

    def put(name, value, stamp, identity=scope):
        if number(value) and stamp:
            result[name] = {'value': value, 'as_of': stamp, 'scope': identity}

    for name in ('completed', 'pending', 'partial', 'blocked'):
        put(name+'_files', files.get(name), coverage.get('as_of'))
    if number(files.get('completed')) and number(files.get('total')) and files['total'] > 0:
        # Use unrounded coverage; 66.24 -> 66.24 may still be real advancement.
        put('coverage_percent', 100*files['completed']/files['total'], coverage.get('as_of'),
            [scope, files['total']])
    elif number(coverage.get('completed_percent')):
        put('coverage_percent', coverage['completed_percent'], coverage.get('as_of'), [scope, files.get('total')])
    if all(number(counts.get(k)) for k in ('converted_tables', 'reused_parquet_tables')):
        put('validated_batches', counts['converted_tables']+counts['reused_parquet_tables'], worker_time)
    for name, key in [('output_records','records_written'), ('output_bytes','bytes_written'),
                      ('failed_batches','failed_tables'), ('held_batches','held_tables')]:
        put(name, counts.get(key), worker_time)
    put('active_workers', resources.get('active_workers'), document.get('worker_activity_as_of') or worker_time)
    repairs = document.get('repair_counts') or {}
    put('active_repairs', repairs.get('active'), document.get('repair_counts_as_of'))
    put('ready_repairs', repairs.get('ready'), document.get('repair_counts_as_of'))
    disk = document.get('disk_free_bytes') or {}
    put('primary_free', disk.get('primary'), observed)
    put('data_free', disk.get('data'), observed)
    # The current-run baseline cannot be subtracted from a different allowance.
    put('run_spending', spending.get('run_usd'), document.get('spending_as_of') or observed, document.get('run_id'))
    put('project_spending', spending.get('project_usd'), document.get('spending_as_of') or observed,
        document.get('budget_epoch', 'parquet-master-v1'))
    put('pending_reservations', spending.get('project_pending_reservations_usd'), document.get('spending_as_of') or observed,
        document.get('budget_epoch', 'parquet-master-v1'))
    return result


def interval(current, previous=None, *, baseline_label='previous observation'):
    """Compare identical scopes; preserve signed corrections and stale markers."""
    previous = previous or {}
    old, new = measurements(previous), measurements(current)
    elapsed = seconds_between(previous.get('observed_utc'), current.get('observed_utc'))
    valid = bool(previous and current.get('task_key') == previous.get('task_key') and elapsed is not None and elapsed >= 0)
    changes = {}
    for name, item in new.items():
        prior = old.get(name)
        change = {'current': item['value'], 'as_of': item['as_of'], 'delta': None, 'state': 'baseline'}
        if valid and prior and prior['scope'] == item['scope']:
            span = seconds_between(prior['as_of'], item['as_of'])
            change.update(previous=prior['value'], previous_as_of=prior['as_of'], measurement_seconds=span)
            if span is None or span < 0:
                change['state'] = 'out_of_order'
            elif span == 0:
                change['state'] = 'cached'
            else:
                change.update(delta=item['value']-prior['value'], state='measured')
        changes[name] = change
    return {'baseline': baseline_label, 'from_utc': previous.get('observed_utc') if valid else None,
            'to_utc': current.get('observed_utc'), 'elapsed_seconds': elapsed if valid else None,
            'metrics': changes}


def value_text(name, value, signed=False):
    if value is None:
        return '—'
    unit = METRICS[name][1]
    if unit == 'gib':
        return f'{value/GIB:+,.2f} GiB' if signed else f'{value/GIB:,.2f} GiB'
    if unit == 'usd':
        return f'{"+" if value >= 0 else "-"}${abs(value):,.4f}' if signed else f'${value:,.4f}'
    if unit == 'pp':
        return f'{value:+.4f} pp' if signed else f'{value:.2f}%'
    return f'{value:+,}' if signed else f'{value:,}'


def delta_text(name, change):
    if change['state'] == 'measured':
        return value_text(name, change['delta'], True)
    if change['state'] == 'cached':
        return 'not refreshed'
    if change['state'] == 'out_of_order':
        return 'older measurement'
    return 'baseline'


def heading(report):
    if report.get('from_utc'):
        span = report['elapsed_seconds']
        return f"Since {report['from_utc']} ({span:.1f}s; {report['baseline']})"
    return 'First observation (delta baseline established)'


def terminal(report):
    metrics = report.get('metrics', {})
    if not metrics:
        return ''
    groups = [
        (('completed_files','complete files'),('coverage_percent','coverage'),('pending_files','pending'),('partial_files','partial'),('blocked_files','blocked')),
        (('validated_batches','validated batches'),('failed_batches','failed'),('held_batches','held')),
        (('output_records','output records'),('output_bytes','accounted Parquet')),
        (('active_workers','workers'),('active_repairs','repair agents'),('ready_repairs','returned repairs')),
        (('primary_free','primary free'),('data_free','data free')),
        (('run_spending','run charges'),('project_spending','project charges'),('pending_reservations','reserved')),
    ]
    lines = [heading(report)]
    for group in groups:
        parts = [f"{label}: {value_text(name,metrics[name]['current'])} ({delta_text(name,metrics[name])})"
                 for name,label in group if name in metrics]
        if parts: lines.append('  ' + ' | '.join(parts))
    return '\n'.join(lines)


def markdown(report):
    metrics = report.get('metrics', {})
    lines = [heading(report), '', '| Metric | Current | Change | Measured UTC |', '|---|---:|---:|---|']
    for name, change in metrics.items():
        lines.append(f"| {METRICS[name][0]} | {value_text(name,change['current'])} | {delta_text(name,change)} | {change['as_of']} |")
    lines.extend(['', 'File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.'])
    return '\n'.join(lines)
