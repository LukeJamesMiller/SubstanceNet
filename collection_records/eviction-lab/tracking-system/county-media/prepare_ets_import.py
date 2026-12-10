"""Build a private, reconstructable candidate bundle from verified county-labeled ETS media."""
import argparse
from calendar import monthrange
from collections import Counter, defaultdict
import csv
from datetime import date, datetime, timedelta
import gzip
import io
import json
from pathlib import Path
import re
import sys

from fetch_ets_media import CASE_NAMES, MEDIA_PATH, TOKEN, git_hash, indexed_files, sha256

HERE = Path(__file__).resolve().parent
TRANSFER = HERE / 'transfers'
BUNDLE = HERE / 'candidate'
SNAPSHOT = 'first-2025-12'
BASE_HEAD = 'd0e1f3303ee3d297164705cd3af886ad8363939d'
TERMS_PATH = MEDIA_PATH + '/evidence/registered-tracking-downloads.body'
CITATION = ('Peter Hepburn, Adam Chapnik, Danny Grubbs-Donovan, Jacob Haas, Grace Hartley, Olivia Jin, '
            'Sarah Johnson, Renee Louis, Jasmine Rangel, Salar Safarkhani, and Matthew Desmond. '
            'Eviction Tracking System: Version 4.0. Princeton: Princeton University, 2026. '
            '[www.evictionlab.org](http://www.evictionlab.org)')
STANDARD = 'geo_type geo_code geo_vintage period_start period_end variable value_as_published value value_flag source_release'.split()
EXTRAS = ['source_record', 'input_sha256', 'quoted_empty_racial_majority']
NUMBER = re.compile(r'[0-9]+(?:\.[0-9]+)?')
COUNTY = re.compile(r'[0-9]{4,5}')
DATE_ZERO = date(2019, 12, 29)
EXPECTED_RECORDS = dict(zip(sorted(CASE_NAMES), (2488, 10438, 22998, 1368), strict=True))
STATE_PREFIX = {'connecticut': '09', 'delaware': '10', 'indiana': '18', 'minnesota': '27', 'missouri': '29',
                'newmexico': '35', 'pennsylvania': '42', 'rhode_island': '44', 'virginia': '51', 'wisconsin': '55'}
POSTAL_PREFIX = {'CT': '09', 'DE': '10', 'FL': '12', 'IN': '18', 'LA': '22', 'MA': '25', 'MO': '29', 'NV': '32',
                 'NM': '35', 'OH': '39', 'PA': '42', 'RI': '44', 'SC': '45', 'TN': '47', 'TX': '48', 'WI': '55'}
VINTAGES = range(2019, 2024)


def write_json(path, content):
    """Write a private machine-readable artifact and reject common credential patterns."""
    payload = (json.dumps(content, indent=2, sort_keys=True) + '\n').encode('utf-8')
    assert not TOKEN.search(payload), path.name
    path.write_bytes(payload)


def schema(name):
    """Expected source schemas; do not treat county-labeled files as interchangeable."""
    weekly = '_weekly_' in name
    pooled_sites = name.startswith('all_sites_')
    scoped = 'city' if pooled_sites else 'state'
    dates = ['week', 'week_date'] if weekly else (['month'] if pooled_sites else ['xfilemonth', 'xfileyear'])
    count = 'filings_2020' if pooled_sites else ('week_filings' if weekly else 'month_filings')
    measures = [count, 'filings_avg']
    columns = [scoped, 'type', 'GEOID', 'racial_majority'] + dates + measures + ['last_updated']
    context = [field for field in columns if field not in measures]
    return scoped, weekly, measures, columns, context


def line_for(values, quote_race=False):
    """Serialize CSV, restoring the observed optional quotes on an empty race cell."""
    buffer = io.StringIO(newline='')
    writer = csv.writer(buffer, lineterminator='\n')
    writer.writerow(values)
    raw = buffer.getvalue()
    if quote_race:
        assert values[3] == ''
        offset = len(line_for(values[:3]))
        assert raw[offset] == ','
        raw = raw[:offset] + '""' + raw[offset:]
    return raw


def periods(record, weekly):
    """Compute nominal period boundaries from printed dates without assuming complete reporting."""
    if weekly:
        start = date.fromisoformat(record['week_date'])
        assert start == DATE_ZERO + timedelta(weeks=int(record['week']) - 1)
        return start, start + timedelta(days=6)
    if 'month' in record:
        start = datetime.strptime(record['month'], '%m/%Y').date()
    else:
        start = date(int(record['xfileyear']), int(record['xfilemonth']), 1)
    return start, start.replace(day=monthrange(start.year, start.month)[1])


def geography(code):
    """Keep the original geography string, even when the county is unassigned."""
    if code in ('', 'sealed'):
        return 'undisclosed location' if code == 'sealed' else 'unknown geography'
    assert COUNTY.fullmatch(code), code
    return 'county'


def diagnostic_refs(repository):
    """Use row 1 published originals for diagnostics, not to assign geography vintages."""
    sys.path.insert(0, str(repository / 'collectors'))
    from check_gazetteer_codes import county_codes
    row_one = repository / 'snapshots' / SNAPSHOT / 'row_01'
    manifest = json.loads((row_one / 'manifest.json').read_bytes())['files']
    references = {}
    diagnostics = {}
    for year in VINTAGES:
        workbook = row_one / f'all-geocodes-v{year}.xlsx'
        digest = sha256(workbook.read_bytes())
        assert manifest[workbook.name] == digest
        references[year] = county_codes(workbook)
        diagnostics[year] = {'path': str(workbook.relative_to(repository)), 'sha256': digest,
                             'county_equivalents': len(references[year])}
    return references, diagnostics


def verify_providence(repository, inventory):
    """Validate existing registration and reuse the recorded prior reconstruction without downloading."""
    directory = repository / 'snapshots' / SNAPSHOT / 'row_45'
    name = 'providence_monthly_2020_2021.csv'
    manifest = json.loads((directory / 'manifest.json').read_bytes())['files']
    artifacts = [name, name + '.sidecar.json', 'providence-filings.csv.gz', 'providence-issues.json', 'providence-variables.json']
    for artifact in artifacts:
        assert sha256((directory / artifact).read_bytes()) == manifest[artifact]
    receipt = json.loads((repository / MEDIA_PATH / 'providence-transfer.json').read_bytes())
    sidecar = json.loads((directory / (name + '.sidecar.json')).read_bytes())
    issues = json.loads((directory / 'providence-issues.json').read_bytes())
    content = (directory / name).read_bytes()
    matches = [item['blob'] for item in inventory['downloads'] if item['site'] == 'Providence' and item['frequency'] == 'monthly']
    entry, = matches
    assert git_hash(content) == receipt['git_blob'] == entry['sha']
    assert receipt['source_address'] == entry['url'] == sidecar['source_address']
    assert len(content) == receipt['bytes'] == sidecar['file_bytes'] == entry['size']
    assert receipt['retrieved_utc'] == sidecar['retrieved_utc']
    assert manifest[name] == receipt['sha256'] == sidecar['sha256'] == issues['input_sha256']
    assert sidecar['terms_file']['sha256'] == sha256((repository / sidecar['terms_file']['path']).read_bytes())
    assert issues['source_records'] == receipt['records'] == 11972 and issues['cells'] == 35916
    assert len(issues['months']) == issues['sealed_location_records'] == 82
    return dict(hashes={key: manifest[key] for key in artifacts}, sidecar=sidecar, prior_issues=issues,
                check='Existing file hashes, original blob ID, source address, sidecar, terms and recorded issues checked locally. Prior reconstruction re-used; not rerun.')


def stats_for(record, group_field, start, end, references, totals, scope_stats):
    """Collect coverage and geography evidence without normalizing any derived code."""
    code = record['GEOID']
    scope = record[group_field]
    totals['periods'][start.isoformat()] += 1
    totals['last_updated'][record['last_updated']] += 1
    totals['geographies'][geography(code)] += 1
    totals['code_tokens'][code] += 1
    for key, value in record.items():
        if value == '':
            totals['blanks'][key] += 1
    scope_info = scope_stats[scope]
    scope_info['records'] += 1
    scope_info['codes'][code] += 1
    scope_info['periods'].add(start.isoformat())
    assert date.fromisoformat(record['last_updated'])
    if end > date.fromisoformat(record['last_updated']):
        totals['nominal_period_ends_after_last_updated'] += 1
    if not COUNTY.fullmatch(code):
        return
    # Use padded text only for this comparison; never in a snapshot value or output key.
    tested = code.zfill(5)
    if len(code) < 5:
        totals['unpadded_codes'][code] += 1
    for vintage, roster in references.items():
        if tested not in roster:
            totals['row_01_misses_by_vintage'][vintage][code] += 1
    expected = STATE_PREFIX.get(scope) if group_field == 'state' else (POSTAL_PREFIX.get(scope[-2:]) or ('12' if scope == 'Miami-Ft. Lauderdale' else None))
    if expected is not None and tested[:2] != expected:
        totals['scope_prefix_conflicts'][scope][code] += 1


def reassemble(table, columns, context, measures, count):
    """Reconstruct the exact source CSV from derived rows, including record order and quotes."""
    rebuilt = io.StringIO(newline='')
    rebuilt.write(line_for(columns))
    with gzip.open(table, 'rt', encoding='utf-8', newline='') as source:
        reader = csv.DictReader(source, strict=True)
        assert reader.fieldnames == STANDARD + EXTRAS + context
        for position in range(1, count + 1):
            record = {}
            restoration = None
            for measure in measures:
                cell = next(reader)
                assert cell['variable'] == measure and cell['source_record'] == str(position)
                assert cell['value'] == cell['value_as_published']
                for field in context:
                    assert record.setdefault(field, cell[field]) == cell[field]
                record[measure] = cell['value_as_published']
                quote_flag = cell['quoted_empty_racial_majority']
                assert quote_flag in ('0', '1')
                assert restoration is None or quote_flag == restoration
                restoration = quote_flag
                assert cell['geo_code'] == cell['GEOID'] and cell['geo_type'] == geography(cell['GEOID'])
            rebuilt.write(line_for([record[field] for field in columns], restoration == '1'))
        assert next(reader, None) is None
    return rebuilt.getvalue().encode('utf-8')


def prepare(entry, output, references, repository):
    """Preserve original payload and write a lossless long table plus verification receipts."""
    name = Path(entry['path']).name
    terms_hash = sha256((repository / TERMS_PATH).read_bytes())
    content = (TRANSFER / name).read_bytes()
    receipt = json.loads((TRANSFER / (name + '.transfer.json')).read_bytes())
    checksum = sha256(content)
    assert receipt['verified'] and receipt['status'] == 200 and receipt['sha256'] == checksum
    assert receipt['bytes'] == len(content) == entry['size'] and git_hash(content) == entry['sha']
    assert receipt['source_address'] == entry['url'] and receipt['repository_path'] == entry['path']
    assert not TOKEN.search(content)
    group_field, weekly, measures, columns, context = schema(name)
    suffix = name.removesuffix('.csv')
    product = suffix.removesuffix('_2020_2021')
    release = f'Eviction Tracking System publisher media: {name}; exact release/version unverified'
    table = output / (suffix + '.long.csv.gz')
    lines = content.decode('utf-8').splitlines(keepends=True)
    reader = csv.reader(lines, strict=True)
    assert next(reader) == columns and lines[0] == line_for(columns)
    stats = {field: Counter() for field in ('periods', 'last_updated', 'geographies', 'code_tokens', 'blanks', 'unpadded_codes')}
    stats.update(row_01_misses_by_vintage={year: Counter() for year in references}, scope_prefix_conflicts=defaultdict(Counter),
                 nominal_period_ends_after_last_updated=0)
    measure_stats = {measure: Counter() for measure in measures}
    scopes = defaultdict(lambda: dict(records=0, codes=Counter(), periods=set()))
    keys = set()
    quote_count = 0
    with table.open('wb') as sink, gzip.GzipFile(filename='', fileobj=sink, mode='wb', mtime=0) as compressed, io.TextIOWrapper(compressed, encoding='utf-8', newline='') as text:
        writer = csv.writer(text, lineterminator='\n')
        writer.writerow(STANDARD + EXTRAS + context)
        for position, (line, values) in enumerate(zip(lines[1:], reader, strict=True), 1):
            assert len(values) == len(columns)
            record = dict(zip(columns, values, strict=True))
            assert record['type'] == 'County'
            start, end = periods(record, weekly)
            code = record['GEOID']
            key = (record[group_field], code, start)
            assert key not in keys
            keys.add(key)
            stats_for(record, group_field, start, end, references, stats, scopes)
            quote = line_for(values) != line
            if quote:
                assert line_for(values, quote_race=True) == line
            quote_count += quote
            for measure in measures:
                token = record[measure]
                assert not token or NUMBER.fullmatch(token)
                if measure == measures[0]:
                    assert token.isascii() and token.isdigit()
                flag = 'observed' if token else 'missing_in_source'
                measure_stats[measure][flag] += 1
                if token == '0':
                    measure_stats[measure]['explicit_zero'] += 1
                writer.writerow([geography(code), code, 'not stated', start, end, measure, token, token, flag,
                                 release, position, checksum, int(quote)] + [record[field] for field in context])
    count = len(keys)
    assert count == EXPECTED_RECORDS[name]
    assert sha256(reassemble(table, columns, context, measures, count)) == checksum
    (output / name).write_bytes(content)
    coverage_start, coverage_end = min(stats['periods']), max(stats['periods'])
    nominal_end = date.fromisoformat(coverage_end)
    nominal_end = nominal_end + timedelta(days=6) if weekly else nominal_end.replace(day=monthrange(nominal_end.year, nominal_end.month)[1])
    description = 'Publisher county-labeled historical media, not a national panel. Treat as a separate product from site-level/tract-level downloads, modeled estimates, proprietary county estimates and the other pooled files. No authorized pooling, padding or geographic reassignment performed.'
    sidecar = dict(source_row=45, source_name='Eviction Lab', source_address=receipt['source_address'],
                   request={'method': 'GET', 'headers': receipt['headers']}, retrieved_utc=receipt['retrieved_utc'],
                   sha256=checksum, file_name=name, file_bytes=len(content), git_blob=entry['sha'],
                   publisher_repository_path=entry['path'], release=release, status_in_source='not stated',
                   terms_file={'path': TERMS_PATH, 'sha256': terms_hash, 'accepted': False,
                               'notice': 'Publisher ETS download page requests citation; no separate license or file-specific restriction was found in reviewed material. Exact applicability to these unlisted attachments is not independently established.'},
                   native_geography='Publisher labels County; see identifier and scope exceptions in issues file.',
                   native_time_step='week' if weekly else 'month', coverage_start=coverage_start, coverage_end=coverage_end,
                   coverage_date_convention='Earliest/latest printed period starts; nominal last period end is not verified completeness.',
                   collector={'path': 'fetch_ets_media.py', 'commit': 'not committed; private candidate worker script',
                              'sha256': sha256((HERE / 'fetch_ets_media.py').read_bytes()), 'assignment_base': BASE_HEAD},
                   product_id=product, snapshot=SNAPSHOT, manual_steps='none', notes=description, citation=CITATION)
    write_json(output / (name + '.sidecar.json'), sidecar)
    variable_data = {measure: dict(source_name=measure, unit='filings',
                                 definition='Exact file-level dictionary wording not verified.',
                                 notes=('Current filings reported for the printed period, not completed evictions.' if measure != 'filings_avg' else
                                        'Publisher baseline average, not a current-period count. Baseline reference years for this attachment are unverified.')) for measure in measures}
    write_json(output / (suffix + '.variables.json'), dict(input_sha256=checksum, variables=variable_data, citation=CITATION))
    per_scope = {key: dict(records=item['records'], codes=item['codes'], first_period=min(item['periods']),
                          last_period=max(item['periods']), distinct_periods=len(item['periods'])) for key, item in scopes.items()}
    write_json(output / (suffix + '.issues.json'), dict(input_sha256=checksum, records=count, derived_cells=count * len(measures),
               fields=columns, measures=measure_stats, diagnostics=stats, scopes=per_scope, citation=CITATION,
               first_printed_period_start=coverage_start, last_printed_period_start=coverage_end,
               nominal_last_period_end=nominal_end.isoformat(), distinct_periods=len(stats['periods']),
               suppression_markers_found=0, quoted_empty_racial_majority_cells=quote_count, duplicate_scope_code_period_keys=0,
               native_vintage='not stated; row 1 vintages test identifiers only. A matching code does not establish correct attribution.',
               limitations=description, reconstruction='Exact original byte SHA-256 reproduced from long CSV.'))
    return dict(original=name, source_sha256=checksum, source_bytes=len(content), records=count, derived=table.name,
                sidecar=name + '.sidecar.json', issues=suffix + '.issues.json', variables=suffix + '.variables.json')


def main():
    """Materialize and validate a clean private bundle for coordinator review, never shared edit."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repository', type=Path)
    repository = parser.parse_args().repository.resolve()
    inventory = json.loads((repository / MEDIA_PATH / 'publisher-media.json').read_bytes())
    providence = verify_providence(repository, inventory)
    references, diagnostics = diagnostic_refs(repository)
    output = BUNDLE
    output.mkdir(mode=0o700)
    entries = indexed_files(repository)
    results = []
    for entry in entries:
        results.append(prepare(entry, output, references, repository))
    hashes = {item.name: sha256(item.read_bytes()) for item in sorted(output.iterdir())}
    assert len(hashes) == 20
    assert all((output / item['original']).stat().st_size == item['source_bytes'] for item in results)
    assert all(not TOKEN.search(item.read_bytes()) for item in output.iterdir() if item.suffix != '.gz')
    for item in output.glob('*.gz'):
        assert not TOKEN.search(gzip.decompress(item.read_bytes())), item.name
    write_json(output / 'candidate-manifest.json', dict(snapshot=SNAPSHOT, end_month='2025-12', source_row=45,
               status='private candidate; no shared snapshot edits or release mutations', files=hashes,
               diagnostics_reference_files=diagnostics, providence_existing=providence, products=results,
               programs={name: sha256((HERE / name).read_bytes()) for name in ('prepare_ets_import.py', 'fetch_ets_media.py')}))
    print('Validated existing Providence registration and prepared', len(results), 'private products with', sum(item['records'] for item in results), 'records.')


if __name__ == '__main__':
    main()
