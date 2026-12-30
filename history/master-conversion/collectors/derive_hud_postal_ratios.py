"""Prepare and reconstruct HUD-USPS ZIP Code Crosswalk tables offline."""
import argparse
from calendar import monthrange
from collections import Counter, defaultdict
from contextlib import contextmanager
import csv
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from functools import lru_cache
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
from time import monotonic
from urllib.parse import parse_qs, urlsplit

ENDPOINT = 'https://www.huduser.gov/hudapi/public/usps'
SOURCE = 'HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files'
PROGRAM = 'collectors/hud_postal_ratios.py'
TERMS = Path('access_test/row_04/evidence/q002-api-terms.txt')
RECEIPTS = Path('collection_records/hud-postal-ratios')
PERIOD_PATTERN = re.compile(r'20[0-9]{2}q[1-4]')
REVISION_PATTERN = re.compile(r'[0-9a-f]{40}')
ZIP_PATTERN = re.compile(r'[0-9]{5}')
SHORT_GEOID_PATTERN = re.compile(r'[0-9]{2}')
JSON_INTEGER = re.compile(r'0|[1-9][0-9]*')
CREDENTIAL_PATTERN = re.compile(rb'''(?:["'](?:token|password|api[_-]?key|nonce|challenge|sessionid)["']\s*:\s*["'][^"']+|(?:nonce|integrity_token)\s*=\s*["'][^"']+|[?&](?:token|key|api[_-]?key|access_token|signature|password)=[^&\s"']+|Bearer\s+[A-Za-z0-9_-]{16,}|\b(?:sk|pk)\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----)''', re.I)
RATIO_COLUMNS = ('res_ratio', 'bus_ratio', 'oth_ratio', 'tot_ratio')
VARIABLE_DEFINITIONS = {
    'city': ('text', 'City label in the API record, not an allocation target.'),
    'state': ('text', 'State label in the API record, not a substitute for geoid.'),
    'res_ratio': ('fraction', 'Residential address ratio for the ZIP-to-geoid relationship.'),
    'bus_ratio': ('fraction', 'Business address ratio for the ZIP-to-geoid relationship.'),
    'oth_ratio': ('fraction', 'Other address ratio for the ZIP-to-geoid relationship.'),
    'tot_ratio': ('fraction', 'Total address ratio for the ZIP-to-geoid relationship.'),
}
LONG_COLUMNS = (
    'geo_type', 'geo_code', 'geo_vintage', 'period_start', 'period_end', 'variable',
    'value_as_published', 'value', 'value_flag', 'source_release', 'source_geoid',
    'source_record', 'source_json_type',
)
METADATA_FIELDS = {'year', 'quarter', 'input', 'crosswalk_type', 'results'}
RECEIPT_FIELDS = {'address', 'method', 'utc', 'status', 'size', 'sha256', 'notices'}
SIDECAR_FIELDS = {
    'source_row', 'source_name', 'source_address', 'request', 'retrieved_utc', 'sha256',
    'file_name', 'file_bytes', 'release', 'status_in_source', 'terms_file', 'native_geography',
    'native_time_step', 'coverage_start', 'coverage_end', 'collector', 'snapshot', 'manual_steps', 'notes',
}
NOTICE_FIELDS = {'X-RateLimit-Limit', 'X-RateLimit-Remaining', 'Retry-After'}
EARLIEST = '2016q4'
LATEST = '2025q4'
COMPRESSION_LEVEL = 1


@dataclass(frozen=True)
class NumberToken:
    """Keep the verbatim JSON numeric token without a binary-float conversion."""
    lexeme: str


def require(condition, message):
    """Report invalid source content even under optimized Python."""
    if not condition:
        raise ValueError(message)


def unique_object(pairs):
    """Reject duplicate keys instead of silently discarding a published value."""
    result = {}
    for key, value in pairs:
        require(key not in result, 'Duplicate JSON object key')
        result[key] = value
    return result


def reject_nonfinite(_token):
    """Reject nonstandard numeric constants in JSON."""
    raise ValueError('Nonfinite JSON constant')


def digest(content):
    """Return the byte digest of an already-read input."""
    return hashlib.sha256(content).hexdigest()


def file_digest(path):
    """Hash a file without loading another copy into memory."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def scan(content, label):
    """Screen staged evidence for credential patterns and an available HUD credential."""
    credential = os.environ.get('HUD_API_TOKEN')
    require(not CREDENTIAL_PATTERN.search(content), f'{label}: credential pattern detected')
    require(not credential or credential.encode() not in content, f'{label}: HUD credential detected')


def write_json(path, payload):
    """Write UTF-8 metadata reproducibly without platform-dependent newlines."""
    content = (json.dumps(payload, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
    scan(content, path.name)
    with path.open('xb') as stream:
        stream.write(content)


def period_dates(period):
    """Return the quarterly observation bounds without inferring a geographic vintage."""
    require(PERIOD_PATTERN.fullmatch(period) and EARLIEST <= period <= LATEST, 'Unexpected quarter label')
    year_text, quarter_text = period.split('q')
    start_month = (int(quarter_text) - 1) * 3 + 1
    end_month = start_month + 2
    end_day = monthrange(int(year_text), end_month)[1]
    return year_text, quarter_text, f'{year_text}-{start_month:02}-01', f'{year_text}-{end_month:02}-{end_day:02}'


def verify_receipt(receipt, period, body_hash, size):
    """Verify request identity, time, response status, byte count, and hash."""
    year, quarter, _, _ = period_dates(period)
    require(set(receipt) == RECEIPT_FIELDS, 'Unexpected HUD receipt schema')
    require(receipt['method'] == 'GET' and receipt['status'] == 200, 'Not a successful GET')
    require(receipt['size'] == size and receipt['sha256'] == body_hash, f'{period}: receipt hash or size mismatch')
    require(set(receipt['notices']) <= NOTICE_FIELDS, 'Unexpected notice header')
    require(all(isinstance(notice, str) and notice for notice in receipt['notices'].values()), 'Invalid notice value')
    require(datetime.fromisoformat(receipt['utc']).utcoffset() == timedelta(0), 'Receipt time is not UTC')
    address = urlsplit(receipt['address'])
    require(address._replace(query='').geturl() == ENDPOINT, 'Unexpected HUD endpoint')
    query = parse_qs(address.query, strict_parsing=True, keep_blank_values=True)
    require(query == dict(type=['2'], query=['All'], year=[year], quarter=[quarter]), 'Wrong query')
    return query


def response_period_text(value):
    """Match typed integral vintage labels without changing their original representation."""
    if type(value) is NumberToken and JSON_INTEGER.fullmatch(value.lexeme):
        return value.lexeme
    require(type(value) is str, 'Non-integer period label')
    return value


def decode_response(body, period):
    """Check envelope identity and retain source records in publisher order."""
    parsed = json.loads(body, parse_int=NumberToken, parse_float=NumberToken,
                        parse_constant=reject_nonfinite, object_pairs_hook=unique_object)
    require(set(parsed) == {'data'}, 'Unexpected HUD envelope')
    data = parsed['data']
    require(set(data) == METADATA_FIELDS, 'Unexpected HUD data keys')
    year, quarter, _, _ = period_dates(period)
    require(response_period_text(data['year']) == year and response_period_text(data['quarter']) == quarter,
            f'{period}: response metadata has a mismatched period')
    require(type(data['input']) is str and data['input'].casefold() == 'all', 'Not a national result')
    require(data['crosswalk_type'] == 'zip-county', 'Wrong relationship type')
    require(type(data['results']) is list and data['results'], 'Empty or invalid relationship list')
    records = data.pop('results')
    for key in ('year', 'quarter'):
        if type(data[key]) is NumberToken:
            data[key] = int(data[key].lexeme)
    return data, records


@lru_cache(maxsize=262144)
def render_cell(field, raw, suppression_markers):
    """Keep numeric lexemes and typed markers; do not infer suppression from zero or null."""
    if raw is None:
        return 'null', '', 'missing_in_source', 'null'
    if type(raw) is str and raw in suppression_markers and field in RATIO_COLUMNS:
        return raw, '', 'suppressed_by_source', 'string'
    if type(raw) is str and raw == '':
        return raw, '', 'missing_in_source', 'string'
    if field in RATIO_COLUMNS:
        require(type(raw) is NumberToken, f'Unexpected nonnumeric text in {field}; verify source marker')
        require(Decimal(0) <= Decimal(raw.lexeme) <= Decimal(1), f'Out-of-range fraction in {field}')
        return raw.lexeme, raw.lexeme, 'observed', 'number'
    require(type(raw) is str, f'{field} must contain source text')
    return raw, '', 'observed', 'string'


def restore_cell(text, json_type):
    """Invert the source-cell encoding using the preserved JSON type."""
    if json_type == 'number':
        return NumberToken(text)
    if json_type == 'null':
        require(text == 'null', 'JSON null spelling was lost')
        return None
    require(json_type == 'string', 'Unknown source JSON type')
    return text


def read_county_roster(directory, manifest, year):
    """Read the same-year Census roster for diagnosis only, not for attribution."""
    name = f'annual-geographies-{year}.csv.gz'
    body = (directory / name).read_bytes()
    require(manifest['files'][name] == digest(body), 'Census reference hash mismatch')
    with io.TextIOWrapper(gzip.GzipFile(fileobj=io.BytesIO(body)), encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream)
        codes = {row['geo_code'] for row in reader if row['geo_type'] == 'county'}
    require(len(codes) >= 3000 and all(ZIP_PATTERN.fullmatch(code) for code in codes), 'Wrong Census roster shape')
    return codes, {name: manifest['files'][name]}


@contextmanager
def table_writer(path):
    """Open deterministic gzip output, or emit nothing when reusing checked bytes."""
    if path is None:
        yield None
        return
    with path.open('xb') as binary:
        with gzip.GzipFile(filename='', mode='wb', fileobj=binary, mtime=0, compresslevel=COMPRESSION_LEVEL) as compressed:
            with io.TextIOWrapper(compressed, encoding='utf-8', newline='') as text:
                writer = csv.writer(text, lineterminator='\n')
                writer.writerow(LONG_COLUMNS)
                yield writer


def write_table(path, records, quarter_bounds, release, suppression_markers):
    """Unpivot fields without adding cells for absent keys or discarding repeated records."""
    counts = Counter()
    short_codes = Counter()
    geoids = Counter()
    zip_codes = set()
    relationship_keys = set()
    schemas = Counter()
    zero_counts = Counter()
    allowed_base = {'zip', 'geoid', *RATIO_COLUMNS}
    allowed_full = allowed_base | {'city', 'state'}
    ratio_sums = defaultdict(Decimal)
    ratio_counts, one_counts, exponent_counts = Counter(), Counter(), Counter()
    observed_min, observed_max = {}, {}
    incomplete_ratios = set()
    with table_writer(path) as writer:
        for ordinal, record in enumerate(records, start=1):
            require(set(record) in (allowed_base, allowed_full), 'Unexpected relationship columns')
            schemas[','.join(record)] += 1
            zip_code, geoid = record['zip'], record['geoid']
            require(type(zip_code) is str and ZIP_PATTERN.fullmatch(zip_code), 'Invalid ZIP string')
            require(type(geoid) is str, 'Geoid was not text')
            if not ZIP_PATTERN.fullmatch(geoid):
                require(SHORT_GEOID_PATTERN.fullmatch(geoid), 'Unexpected native geoid shape')
                short_codes[geoid] += 1
            geoids[geoid] += 1
            zip_codes.add(zip_code)
            relationship_keys.add((zip_code, geoid))
            prefix = ('zip', zip_code, '', *quarter_bounds)
            for field, raw in record.items():
                if field in ('zip', 'geoid'):
                    continue
                published, numeric, flag, json_type = render_cell(field, raw, suppression_markers)
                counts[flag] += 1
                if numeric:
                    number = Decimal(numeric)
                    key = (zip_code, field)
                    ratio_sums[key] += number
                    ratio_counts[field] += 1
                    observed_max[field] = max(observed_max.get(field, number), number)
                    observed_min[field] = min(observed_min.get(field, number), number)
                    if number.is_zero():
                        zero_counts[field] += 1
                    if number == 1:
                        one_counts[field] += 1
                    if 'e' in numeric.lower():
                        exponent_counts[field] += 1
                elif field in RATIO_COLUMNS:
                    incomplete_ratios.add((zip_code, field))
                if writer is not None:
                    writer.writerow((*prefix, field, published, numeric, flag, release, geoid, ordinal, json_type))
    require(len(zip_codes) > 1, 'No multi-ZIP result')
    sum_categories = {}
    for field in RATIO_COLUMNS:
        sum_categories[field] = dict(all_zero=0, positive_lt_one=0, exactly_one=0, above_one=0,
                                     below_point_99=0, above_1_point_01=0, incomplete=0)
    for zip_code in zip_codes:
        for field in RATIO_COLUMNS:
            key = (zip_code, field)
            categories = sum_categories[field]
            if key in incomplete_ratios:
                categories['incomplete'] += 1
                continue
            total = ratio_sums[key]
            if total == 0:
                categories['all_zero'] += 1
            elif total < 1:
                categories['positive_lt_one'] += 1
                categories['below_point_99'] += total < Decimal('0.99')
            elif total == 1:
                categories['exactly_one'] += 1
            else:
                categories['above_one'] += 1
                categories['above_1_point_01'] += total > Decimal('1.01')
    return dict(relationships=len(records), distinct_zip_codes=len(zip_codes), distinct_geoids=len(geoids),
                geoids=geoids, non_five_character_geoids=dict(sorted(short_codes.items())),
                duplicate_pair_rows=len(records)-len(relationship_keys), schemas=dict(schemas),
                flags=dict(counts), zero_ratio_counts=dict(zero_counts), one_ratio_counts=dict(one_counts),
                numeric_ratio_counts=dict(ratio_counts), exponent_ratio_counts=dict(exponent_counts),
                observed_ratio_min={field: str(number) for field, number in observed_min.items()},
                observed_ratio_max={field: str(number) for field, number in observed_max.items()},
                ratio_sum_diagnostics=sum_categories,
                leading_zero_zip_codes=sum(code.startswith('0') for code in zip_codes))


def reconstruct_table(path, records, quarter_bounds, release, suppression_markers):
    """Read the saved table back and reconstruct every native relation in input order."""
    published_suppression = 0
    derived_suppression = 0
    verified_cells = 0
    with gzip.open(path, 'rt', encoding='utf-8', newline='') as stream:
        reader = csv.reader(stream, strict=True)
        require(next(reader, None) == list(LONG_COLUMNS), 'Output header mismatch')
        for ordinal, original in enumerate(records, start=1):
            reconstructed = {}
            expected_fields = [field for field in original if field not in ('zip', 'geoid')]
            expected_ordinal = str(ordinal)
            for expected_field in expected_fields:
                row = next(reader, None)
                require(row is not None and len(row) == len(LONG_COLUMNS), 'Incomplete output record')
                geo_type, zip_code, vintage, start, end, field, published, numeric, flag, label, geoid, index, json_type = row
                require((geo_type, vintage, start, end, label, index, field) ==
                        ('zip', '', *quarter_bounds, release, expected_ordinal, expected_field), 'Derived identity changed')
                reconstructed['zip'], reconstructed['geoid'] = zip_code, geoid
                require(zip_code == original['zip'] and geoid == original['geoid'], 'Identifier changed')
                reconstructed[field] = restore_cell(published, json_type)
                require(numeric == (published if json_type == 'number' else ''), 'Numeric cell changed')
                raw = original[field]
                was_suppressed = field in RATIO_COLUMNS and type(raw) is str and raw in suppression_markers
                published_suppression += was_suppressed
                derived_suppression += flag == 'suppressed_by_source'
                expected_flag = 'observed'
                if was_suppressed:
                    expected_flag = 'suppressed_by_source'
                elif raw is None or raw == '':
                    expected_flag = 'missing_in_source'
                require(flag == expected_flag, 'Cell flag changed')
                verified_cells += 1
            require(reconstructed == original, 'Native row reconstruction mismatch')
        require(next(reader, None) is None, 'Unexpected trailing output cells')
    require(published_suppression == derived_suppression, 'Suppression count mismatch')
    return dict(source_suppression_markers=published_suppression, output_suppressed_flags=derived_suppression,
                reconstructed_long_cells=verified_cells)


def make_sidecar(name, release, snapshot, receipt, query, revision, terms_hash, metadata):
    """Describe the original retrieval, not this parser execution."""
    source_notice = 'HUD-USPS ZIP Code Crosswalk, HUD User. National All query. Preserve native geoid strings without padding. No ZCTA substitution.'
    if type(metadata['quarter']) is int or type(metadata['year']) is int:
        source_notice += ' The original response uses an integer for at least one period field; the query agrees.'
    return dict(source_row=4, source_name=SOURCE, source_address=receipt['address'], request=query,
                retrieved_utc=receipt['utc'], sha256=receipt['sha256'], file_name=name,
                file_bytes=receipt['size'], release=release, status_in_source='not stated',
                terms_file=dict(path=str(TERMS), sha256=terms_hash,
                                authority='Q-006; prior owner acceptance. Saved page was empty HTTP 202.'),
                native_geography='postal ZIP to published geoid', native_time_step='quarter',
                coverage_start=release, coverage_end=release,
                collector=dict(path=PROGRAM, commit=revision), snapshot=snapshot,
                manual_steps='Owner registered and accepted HUD API terms.', notes=source_notice)


def check_sidecar(sidecar, snapshot, name, receipt, release, query, terms_hash):
    """Check nonempty required fields and their agreement with exact retrieval evidence."""
    require(set(sidecar) == SIDECAR_FIELDS and all(sidecar.values()), 'Incomplete sidecar')
    expected = dict(source_row=4, source_name=SOURCE, source_address=receipt['address'], request=query,
                    retrieved_utc=receipt['utc'], sha256=receipt['sha256'], file_name=name,
                    file_bytes=receipt['size'], release=release, coverage_start=release,
                    coverage_end=release, native_time_step='quarter', snapshot=snapshot)
    for field, value in expected.items():
        require(sidecar[field] == value, f'Original and sidecar disagree on {field}')
    collector = sidecar['collector']
    require(collector['path'] == PROGRAM and REVISION_PATTERN.fullmatch(collector['commit']), 'Invalid collector provenance')
    terms = sidecar['terms_file']
    require(terms['path'] == str(TERMS) and terms['sha256'] == terms_hash and 'Q-006' in terms['authority'],
            'Authorization record mismatch')


def find_periods(snapshot_directory, staged_directory):
    """List disjoint registered and staged periods; refuse incomplete staged directories."""
    registered = set()
    staged = set()
    for path in snapshot_directory.glob('hud-zip-county-*.json'):
        period = path.stem.removeprefix('hud-zip-county-')
        if PERIOD_PATTERN.fullmatch(period):
            registered.add(period)
    if staged_directory is not None:
        for path in staged_directory.iterdir():
            if path.is_dir() and PERIOD_PATTERN.fullmatch(path.name):
                require((path / 'response').is_file() and (path / 'receipt.json').is_file(),
                        f'Missing response or receipt: {path.name}')
                staged.add(path.name)
    require(not registered.intersection(staged), 'Registered and staged quarters overlap')
    require(registered or staged, 'No available quarters')
    return registered, staged


def prepare_quarter(period, arguments, context):
    """Validate, derive, and inventory one staged or registered original."""
    started = monotonic()
    registered = period in context['registered']
    native_name = f'hud-zip-county-{period}.json'
    sidecar_name = f'{native_name}.sidecar.json'
    receipt_name = f'{period}-receipt.json'
    if registered:
        original_path = context['snapshot_directory'] / native_name
        receipt_path = arguments.repository / RECEIPTS / receipt_name
    else:
        original_path = arguments.staged / period / 'response'
        receipt_path = arguments.staged / period / 'receipt.json'
    body, receipt_bytes = original_path.read_bytes(), receipt_path.read_bytes()
    scan(body, native_name)
    scan(receipt_bytes, receipt_name)
    body_hash = digest(body)
    receipt = json.loads(receipt_bytes, object_pairs_hook=unique_object)
    query = verify_receipt(receipt, period, body_hash, len(body))
    metadata, records = decode_response(body, period)
    year, quarter, start, end = period_dates(period)
    release = f'{year} Q{quarter}'
    if registered:
        require(context['manifest']['files'][native_name] == body_hash, 'Registered original hash mismatch')
        sidecar_path = context['snapshot_directory'] / sidecar_name
        sidecar_body = sidecar_path.read_bytes()
        scan(sidecar_body, sidecar_name)
        require(context['manifest']['files'][sidecar_name] == digest(sidecar_body), 'Registered sidecar hash mismatch')
        sidecar = json.loads(sidecar_body, object_pairs_hook=unique_object)
    else:
        sidecar_path = context['overlay'] / sidecar_name
        prior_snapshot = arguments.reuse_prepared / 'snapshot' if arguments.reuse_prepared else None
        prior_receipts = arguments.reuse_prepared / 'receipts' if arguments.reuse_prepared else None
        if prior_snapshot and (prior_snapshot / f'hud-postal-ratios-{period}.csv.gz').is_file():
            require((prior_snapshot / native_name).read_bytes() == body, 'Prepared original differs from download')
            require((prior_receipts / receipt_name).read_bytes() == receipt_bytes, 'Prepared receipt differs from download')
            sidecar_bytes = (prior_snapshot / sidecar_name).read_bytes()
            scan(sidecar_bytes, sidecar_name)
            sidecar = json.loads(sidecar_bytes, object_pairs_hook=unique_object)
            require(sidecar['collector']['commit'] == arguments.staged_revision, 'Prepared collector revision mismatch')
            with sidecar_path.open('xb') as stream:
                stream.write(sidecar_bytes)
        else:
            sidecar = make_sidecar(native_name, release, arguments.snapshot, receipt, query,
                               arguments.staged_revision, context['terms_hash'], metadata)
            write_json(sidecar_path, sidecar)
        with (context['overlay'] / native_name).open('xb') as stream:
            stream.write(body)
        require(file_digest(context['overlay'] / native_name) == body_hash, 'Prepared original changed during copying')
        with (context['receipt_overlay'] / receipt_name).open('xb') as stream:
            stream.write(receipt_bytes)
        require(file_digest(context['receipt_overlay'] / receipt_name) == digest(receipt_bytes), 'Prepared receipt changed during copying')
        context['overlay_hashes'][native_name] = body_hash
        context['overlay_hashes'][sidecar_name] = file_digest(sidecar_path)
        context['receipt_hashes'][receipt_name] = digest(receipt_bytes)
    check_sidecar(sidecar, arguments.snapshot, native_name, receipt, release, query, context['terms_hash'])
    if year not in context['rosters']:
        context['rosters'][year] = read_county_roster(context['county_directory'], context['county_manifest'], year)
    county_codes, roster_hash = context['rosters'][year]
    table_name = f'hud-postal-ratios-{period}.csv.gz'
    table_path = context['overlay'] / table_name
    prior_table = arguments.reuse_prepared / 'snapshot' / table_name if arguments.reuse_prepared else None
    reuse = prior_table is not None and prior_table.is_file()
    if reuse:
        with table_path.open('xb') as stream:
            with prior_table.open('rb') as prior_stream:
                shutil.copyfileobj(prior_stream, stream)
        require(file_digest(table_path) == file_digest(prior_table), 'Prepared table copy differs')
    profile = write_table(None if reuse else table_path, records, (start, end), release, arguments.suppression_marker)
    validation = reconstruct_table(table_path, records, (start, end), release, arguments.suppression_marker)
    context['overlay_hashes'][table_name] = file_digest(table_path)
    profile['five_character_geoids_outside_same_year_census_roster'] = {
        code: count for code, count in sorted(profile.pop('geoids').items())
        if ZIP_PATTERN.fullmatch(code) and code not in county_codes
    }
    profile.update(reused_prepared_table=reuse, input_sha256={native_name: body_hash}, byte_count=len(body),
                   source_api_metadata=metadata, table=table_name, table_sha256=context['overlay_hashes'][table_name],
                   census_roster_diagnostic_sha256=roster_hash, **validation)
    print(f'{period}: {profile["relationships"]:,} relationships, {validation["reconstructed_long_cells"]:,} '
          f'cells reconstructed; {monotonic()-started:.1f}s', flush=True)
    return profile


def reuse_registered_profiles(context, profile_directory, periods, marker_list):
    """Carry verified profiles forward when their original and table identities match the index."""
    issues_name = 'hud-postal-ratios-issues.json'
    manifest_files = context['manifest']['files']
    issue_bytes = (context['snapshot_directory'] / issues_name).read_bytes()
    require(digest(issue_bytes) == manifest_files[issues_name], 'Registered issue list hash mismatch')
    issues = json.loads(issue_bytes, object_pairs_hook=unique_object)
    require(issues['recognized_ratio_suppression_markers'] == list(marker_list), 'Changed suppression rules')
    for period in periods:
        profile = issues['periods_processed'][period]
        native_name = f'hud-zip-county-{period}.json'
        table_name = f'hud-postal-ratios-{period}.csv.gz'
        require(profile['input_sha256'] == {native_name: manifest_files[native_name]}, 'Original identity changed')
        require(profile['table'] == table_name and profile['table_sha256'] == manifest_files[table_name],
                'Registered table identity changed')
        checkpoint_path = profile_directory / f'{period}.json'
        saved = dict(profile=profile, snapshot_hashes={}, receipt_hashes={})
        if checkpoint_path.exists():
            require(json.loads(checkpoint_path.read_bytes()) == saved, 'Changed registered profile')
        else:
            write_json(checkpoint_path, saved)


def prepare(arguments):
    """Build a private overlay and fully indexed row-04 manifest without changing inputs."""
    require(re.fullmatch('[A-Za-z0-9_-]+', arguments.snapshot), 'Invalid snapshot label')
    repository = arguments.repository.resolve(strict=True)
    destination = arguments.output.resolve()
    workspace = Path.cwd().resolve()
    require(destination.is_relative_to(workspace) and destination != workspace, 'Output must be a new child of cwd')
    require(not destination.is_relative_to(repository), 'Refusing to write into the read-only repository')
    if arguments.staged is not None:
        require(not destination.is_relative_to(arguments.staged.resolve(strict=True)), 'Refusing to write into staged inputs')
        require(arguments.staged_revision and REVISION_PATTERN.fullmatch(arguments.staged_revision), 'Supply staged collector revision')
    if arguments.reuse_prepared is not None:
        require(not destination.is_relative_to(arguments.reuse_prepared.resolve(strict=True)), 'Refusing to write into prior outputs')
    require('' not in arguments.suppression_marker, 'An empty string is not a verified suppression marker')
    snapshot_directory = repository / 'snapshots' / arguments.snapshot / 'row_04'
    county_directory = snapshot_directory.with_name('row_01')
    manifest_bytes = (snapshot_directory / 'manifest.json').read_bytes()
    manifest = json.loads(manifest_bytes, object_pairs_hook=unique_object)
    require(manifest['snapshot'] == arguments.snapshot, 'Wrong snapshot manifest')
    base_files = set(manifest['files'])
    require(base_files == {path.name for path in snapshot_directory.iterdir() if path.name != 'manifest.json'},
            'Existing row-04 inventory mismatch')
    county_manifest = json.loads((county_directory / 'manifest.json').read_bytes())
    registered, staged = find_periods(snapshot_directory, arguments.staged)
    destination.mkdir(exist_ok=True)
    overlay = destination / 'snapshot'
    receipt_overlay = destination / 'receipts'
    profile_directory = destination / 'profiles'
    for directory in (overlay, receipt_overlay, profile_directory):
        directory.mkdir(exist_ok=True)
        require(directory.resolve().is_relative_to(destination), 'Output subdirectory resolves outside workspace')
    context = dict(registered=registered, snapshot_directory=snapshot_directory, overlay=overlay,
                   receipt_overlay=receipt_overlay, manifest=manifest, terms_hash=file_digest(repository / TERMS),
                   county_directory=county_directory, county_manifest=county_manifest, rosters={},
                   overlay_hashes={}, receipt_hashes={})
    all_periods = registered | staged
    identity = dict(base_manifest_sha256=digest(manifest_bytes), staged_revision=arguments.staged_revision,
                    parser_sha256=file_digest(Path(__file__)), suppression_marker=list(arguments.suppression_marker),
                    registered=sorted(registered), staged=sorted(staged))
    checkpoint = destination / 'checkpoint-identity.json'
    if checkpoint.exists():
        require(json.loads(checkpoint.read_bytes()) == identity, 'Checkpoint input identity changed')
    else:
        write_json(checkpoint, identity)
    if arguments.only_new:
        reuse_registered_profiles(context, profile_directory, registered, arguments.suppression_marker)
    if not arguments.finalize:
        requested = set(arguments.period or (staged if arguments.only_new else all_periods))
        require(not arguments.only_new or requested <= staged, 'Only new staged quarters requested')
        require(requested <= all_periods, 'Requested quarter has no original')
        for period in sorted(requested):
            checkpoint_path = profile_directory / f'{period}.json'
            require(not checkpoint_path.exists(), f'{period}: already validated; do not reprocess')
            profile = prepare_quarter(period, arguments, context)
            snapshot_hashes = {name: sha for name, sha in context['overlay_hashes'].items() if period in name}
            receipt_hashes = {name: sha for name, sha in context['receipt_hashes'].items() if period in name}
            write_json(checkpoint_path, dict(profile=profile, snapshot_hashes=snapshot_hashes, receipt_hashes=receipt_hashes))
        if arguments.period:
            return
    # Rebuild both indexes from the verified checkpoints, including those written in this invocation.
    context['overlay_hashes'].clear()
    context['receipt_hashes'].clear()
    profiles = {}
    require({path.stem for path in profile_directory.glob('*.json')} == all_periods, 'Quarter checks incomplete')
    for period in sorted(all_periods):
        saved = json.loads((profile_directory / f'{period}.json').read_bytes(), object_pairs_hook=unique_object)
        profiles[period] = saved['profile']
        for folder, category, merged in ((overlay, 'snapshot_hashes', context['overlay_hashes']),
                                         (receipt_overlay, 'receipt_hashes', context['receipt_hashes'])):
            for name, sha256 in saved[category].items():
                require(Path(name).name == name and period in name and name not in merged, 'Invalid checkpoint path')
                require(file_digest(folder / name) == sha256, 'Checked overlay bytes changed')
                merged[name] = sha256
    variables = {}
    for field, (unit, description) in VARIABLE_DEFINITIONS.items():
        variables[field] = dict(source_name=field, units=unit, description=description,
                                definition_note='SubstanceNet description of the source field; exact HUD definition not verified.')
    dictionary_name = 'hud-postal-ratios-variables.json'
    write_json(overlay / dictionary_name, variables)
    issues = dict(
        publisher='HUD User, U.S. Department of Housing and Urban Development, HUD-USPS ZIP Code Crosswalk',
        geography='geo_code is a postal ZIP, not a Census ZCTA. source_geoid is the unmodified HUD partner identifier.',
        geo_vintage='Unknown. The same-year Census county roster check is diagnostic only; no vintage or county mapping is inferred.',
        periods='The calendar quarter bounds label the API observation period, not a publication date.',
        ratios='Fractions are retained exactly. Diagnostic ZIP sums (including zero and departures from one) do not enter the tables. No normalization or allocation was performed.',
        missingness='Absent JSON fields emit no cells; explicit JSON null and empty text retain their identities.',
        suppression='No threshold is inferred. Unrecognized nonnumeric ratio text stops parsing for review.',
        recognized_ratio_suppression_markers=list(arguments.suppression_marker),
        periods_processed=profiles)
    issues_name = 'hud-postal-ratios-issues.json'
    write_json(overlay / issues_name, issues)
    for name in (dictionary_name, issues_name):
        context['overlay_hashes'][name] = file_digest(overlay / name)
    overlay_hashes = context['overlay_hashes']
    require(set(overlay_hashes) == {path.name for path in overlay.iterdir()}, 'Unindexed staged file')
    require(set(context['receipt_hashes']) == {path.name for path in receipt_overlay.iterdir()}, 'Unindexed receipt')
    for name in base_files & set(overlay_hashes):
        require(name in {dictionary_name, issues_name} or name.startswith('hud-postal-ratios-'),
                'Refusing to overwrite a native file or sidecar')
    manifest['files'].update(overlay_hashes)
    require(set(manifest['files']) == base_files | set(overlay_hashes), 'Merged row inventory mismatch')
    write_json(overlay / 'manifest.json', manifest)
    required_study = set()
    for year in range(int(EARLIEST[:4]) + 1, int(LATEST[:4]) + 1):
        for quarter in range(1, 5):
            required_study.add(f'{year}q{quarter}')
    plan = dict(snapshot=arguments.snapshot, base_manifest_sha256=digest(manifest_bytes),
                proposed_manifest_sha256=file_digest(overlay / 'manifest.json'), snapshot_overlay_sha256=overlay_hashes,
                receipt_overlay_sha256=context['receipt_hashes'], newly_staged_quarters=sorted(staged),
                previously_registered_quarters=sorted(registered), missing_study_quarters=sorted(required_study-profiles.keys()),
                relationships=sum(profile['relationships'] for profile in profiles.values()),
                long_cells=sum(profile['reconstructed_long_cells'] for profile in profiles.values()),
                staged_original_bytes=sum(profiles[period]['byte_count'] for period in staged),
                source_suppression_markers=sum(profile['source_suppression_markers'] for profile in profiles.values()),
                derived_suppressed_flags=sum(profile['output_suppressed_flags'] for profile in profiles.values()))
    write_json(destination / 'integration-plan.json', plan)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', required=True, type=Path)
    parser.add_argument('--snapshot', required=True)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--staged', type=Path)
    parser.add_argument('--staged-revision')
    parser.add_argument('--reuse-prepared', type=Path, help='Prior private snapshot and receipts to validate without regenerating tables.')
    parser.add_argument('--period', action='append', help='Prepare specified quarter(s) only; repeat for each desired quarter.')
    parser.add_argument('--only-new', action='store_true', help='Reuse previously registered quarterly validation profiles.')
    parser.add_argument('--finalize', action='store_true', help='Build manifests from completed local quarter checkpoints.')
    parser.add_argument('--suppression-marker', action='append', default=[], help='Exact externally verified source marker; optional and repeatable.')
    options = parser.parse_args()
    options.suppression_marker = tuple(options.suppression_marker)
    require(not (options.finalize and options.period), 'Choose --period or --finalize, not both')
    prepare(options)
