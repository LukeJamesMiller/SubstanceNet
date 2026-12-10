"""Parse bounded native county partitions from staged ACS Summary File originals only."""
import argparse
from collections import Counter
import csv
from datetime import UTC, datetime
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import tarfile
import tempfile
import time
from zipfile import ZipFile

from read_acs_xls import WorkbookReader

ESTIMATES = 'All_Geographies_Not_Tracts_Block_Groups.tar.gz'
TEMPLATE = '2016_5yr_Summary_FileTemplates.zip'
GEOGRAPHY = '2016_ACS_Geography_Files.zip'
RECORDS = Path('collection_records/acs-summary-file/first-2025-12/2016')
GEO_TEMPLATE = 'templates/2016_SFGeoFileTemplate.xls'
TAR_ROOT = 'data/tab4/sumfile/prod/2012thru2016/group1'
MEMBER_PATTERN = re.compile(rf'{TAR_ROOT}/([em])20165([a-z]{{2}})([0-9]{{4}})000\.txt')
FIELD_PATTERN = re.compile(r'[BC][0-9]{5,6}[A-Z]{0,3}_[0-9]{3}')
LOGICAL_RECORD = re.compile(r'[0-9]{7}')
NUMERIC = re.compile(r'-?[0-9]+(?:\.[0-9]+)?')
MEASURE_HEADERS = ['FILEID', 'FILETYPE', 'STUSAB', 'CHARITER', 'SEQUENCE', 'LOGRECNO']
GEO_KEYS = {0: 'FILEID', 1: 'STUSAB', 2: 'SUMLEVEL', 3: 'COMPONENT', 4: 'LOGRECNO',
            9: 'STATE', 10: 'COUNTY', 48: 'GEOID'}
KINDS = ('e', 'm')
GEO_SCOPE = ('050', '00')
PARSER_FILES = ('parse_acs_2016_counties.py', 'read_acs_xls.py')
DISK_RESERVE = 5_000_000_000
PROGRESS_SECONDS = 15
MAPBOX = re.compile(rb'(?:pk|sk)\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_.-]+')


def screen(payload):
    """Reject credential indicators without revealing any match."""
    assert not MAPBOX.search(payload), 'Incidental token indicator in parser input or output'
    for name, value in os.environ.items():
        if name.endswith(('_TOKEN', '_API_KEY', '_PASSWORD')) and len(value) >= 8:
            assert value.encode() not in payload, 'Environment credential indicator in parser input or output'


def digest(path):
    """Hash a local artifact without modifying it."""
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def artifact(path):
    """Describe an artifact for integrity and handoff."""
    return dict(bytes=path.stat().st_size, sha256=digest(path))


def json_bytes(obj):
    """Serialize Unicode template labels and receipt metadata reversibly."""
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':')) + '\n').encode('utf-8')


def write_json(path, document):
    """Publish a private receipt atomically after local reconstruction."""
    payload = json_bytes(document)
    screen(payload)
    pending = path.with_suffix(path.suffix + '.pending')
    pending.write_bytes(payload)
    pending.replace(path)


def write_zip_json(path, document):
    """Write reproducible compressed JSON and verify the full dictionary round trip."""
    payload = json_bytes(document)
    screen(payload)
    pending = path.with_suffix(path.suffix + '.pending')
    with pending.open('wb') as raw, gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as compressed:
        compressed.write(payload)
    with gzip.open(pending, 'rb') as readback:
        assert json.load(readback) == document, path
    pending.replace(path)


def verify_inputs(repository, paths):
    """Rehash each immutable staged source once per executing batch."""
    provenance = {}
    for filename, location in paths.items():
        path = location.resolve(strict=True)
        assert path.name == filename
        record = RECORDS / (filename + '.json')
        receipt = json.loads((repository / record).read_bytes())
        actual = artifact(path)
        assert actual == dict(bytes=receipt['file_bytes'], sha256=receipt['sha256']), filename
        provenance[filename] = dict(**actual, source_address=receipt['source_address'],
                                    retrieved_utc=receipt['retrieved_utc'], receipt=str(record))
        print('Verified staged original', filename, actual['bytes'], flush=True)
    return provenance


def read_dictionary(path, scratch):
    """Preserve the exact sheets, labels, and physical positions for both measure kinds."""
    reader = WorkbookReader()
    dictionary = {}
    expected_names = {f'templates/Seq{sequence}.xls' for sequence in range(1, 123)} | {GEO_TEMPLATE, 'templates/'}
    with ZipFile(path) as archive:
        assert set(archive.namelist()) == expected_names and len(archive.namelist()) == len(expected_names)
        for member in sorted(expected_names - {'templates/'}):
            payload = archive.read(member)
            screen(payload)
            xls_path = scratch / Path(member).name
            xls_path.write_bytes(payload)
            sheets = reader.read_sheets(xls_path)
            xls_path.unlink()
            expected_sheets = ['geographytemplate'] if member == GEO_TEMPLATE else ['E', 'M']
            assert [sheet['name'] for sheet in sheets] == expected_sheets, member
            for sheet in sheets:
                codes, labels = sheet['rows']
                assert len(codes) == len(labels) and len(codes) > 6
                active = max(index for index, code in enumerate(codes, 1) if code is not None)
                assert all(codes[:active]), member
                assert not any(label is not None for label in labels[active:]), member
                if member == GEO_TEMPLATE:
                    assert active == 53 and all(codes[index] == name for index, name in GEO_KEYS.items())
                    assert {code: count for code, count in Counter(codes).items() if count > 1} == {'BLANK': 7}
                else:
                    assert codes[:6] == MEASURE_HEADERS and active > 6 and len(set(codes[:active])) == active
                    for code, label in zip(codes[6:active], labels[6:active], strict=True):
                        assert FIELD_PATTERN.fullmatch(code) and label, (member, code)
                sheet['active_columns'] = active
            if member != GEO_TEMPLATE:
                # Joining estimates to margins requires the same published positional field IDs.
                assert sheets[0]['rows'][0] == sheets[1]['rows'][0], member
            dictionary[member] = dict(sheets=sheets, bytes=len(payload), sha256=hashlib.sha256(payload).hexdigest())
    return dictionary


def csv_input(payload, encoding):
    """Read CSV cells as strings, preserving all leading zeros, spaces and empty strings."""
    return csv.reader(io.StringIO(payload.decode(encoding), newline=''), strict=True)


def save_rows(path, header, rows):
    """Write string-only wide CSV without changing a single cell value."""
    assert shutil.disk_usage(path.parent).free >= DISK_RESERVE
    with path.open('wb') as raw, gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as compressed:
        with io.TextIOWrapper(compressed, encoding='utf-8', newline='') as text:
            writer = csv.writer(text)
            writer.writerow(header)
            writer.writerows(rows)


def reconstruct(path, header, source_rows, width):
    """Decode the saved output and compare every retained source cell and source row order."""
    with gzip.open(path, 'rt', encoding='utf-8', newline='') as file:
        derived = csv.reader(file, strict=True)
        assert next(derived) == header, path
        count = 0
        for derived_row, source_row in zip(derived, source_rows, strict=True):
            assert len(derived_row) == width and derived_row == source_row, (path, count + 1)
            count += 1
    return count


def county_geography(path, jurisdiction, dictionary, output):
    """Retain published 050/00 geography rows as-is and validate their native key space."""
    member = f'geo/g20165{jurisdiction}.csv'
    with ZipFile(path) as archive:
        assert archive.namelist().count(member) == 1
        payload = archive.read(member)
    screen(payload)
    codes = dictionary[GEO_TEMPLATE]['sheets'][0]['rows'][0]
    geoids = set()
    logical_records = set()
    counties = {}
    for row in csv_input(payload, 'latin-1'):
        assert len(row) == len(codes) and row[:2] == ['ACSSF', jurisdiction.upper()]
        logical_record = row[4]
        assert LOGICAL_RECORD.fullmatch(logical_record) and logical_record not in logical_records
        logical_records.add(logical_record)
        if tuple(row[2:4]) != GEO_SCOPE:
            continue
        identifier = row[9] + row[10]
        assert re.fullmatch(r'[0-9]{2}', row[9]) and re.fullmatch(r'[0-9]{3}', row[10])
        assert row[48] == '05000US' + identifier and identifier not in geoids
        counties[logical_record] = row
        geoids.add(identifier)
    assert counties, f'{jurisdiction}: no published 050/00 rows in its native geography file'
    destination = output / 'geography.csv.gz'
    headers = [f'BLANK_{index:03}' if code == 'BLANK' else code for index, code in enumerate(codes, 1)]
    save_rows(destination, headers, counties.values())
    source_rows = (row for row in csv_input(payload, 'latin-1') if tuple(row[2:4]) == GEO_SCOPE)
    count = reconstruct(destination, headers, source_rows, len(codes))
    assert count == len(counties)
    report = dict(**artifact(destination), member=member, source_bytes=len(payload),
                  source_sha256=hashlib.sha256(payload).hexdigest(), native_records=len(logical_records),
                  county_rows=count, cells_reconstructed=count * len(codes), source_encoding='latin-1 (byte-preserving)')
    return logical_records, counties, report


def parse_member(payload, member, kind, jurisdiction, sequence, template, geography, counties, destination):
    """Verify and save a single native sequence member; preserve even blank and flagged cells."""
    screen(payload)
    prefix = ['ACSSF', f'2016{kind}5', jurisdiction, '000', sequence]
    logical_records = set()
    county_rows = []
    raw_literals = Counter()
    negative_integers = Counter()
    numeric_count = 0
    sheet = template['sheets'][KINDS.index(kind)]
    active = sheet['active_columns']
    codes = sheet['rows'][0]
    width = None
    for row in csv_input(payload, 'ascii'):
        if width is None:
            width = len(row)
            assert active <= width <= len(codes), (member, active, width, len(codes))
        assert row[:5] == prefix and len(row) == width, (member, row[:6], len(row), width)
        logical_record = row[5]
        assert LOGICAL_RECORD.fullmatch(logical_record), (member, logical_record)
        assert logical_record in geography and logical_record not in logical_records, (member, logical_record)
        logical_records.add(logical_record)
        # Allow trailing workbook padding only if the delivered slots really are empty.
        assert not any(row[active:]), (member, logical_record, 'nonblank source slot without template field')
        if logical_record not in counties:
            continue
        county_rows.append(row)
        for value in row[6:active]:
            if not NUMERIC.fullmatch(value):
                raw_literals[value] += 1
            else:
                numeric_count += 1
                if re.fullmatch(r'-[0-9]+', value):
                    negative_integers[value] += 1
    assert counties.keys() <= logical_records, (member, sorted(counties.keys() - logical_records))
    assert len(county_rows) == len(counties)
    headers = codes[:active] + [f'__source_column_{index:03}' for index in range(active + 1, width + 1)]
    save_rows(destination, headers, county_rows)
    source_rows = (row for row in csv_input(payload, 'ascii') if row[5] in counties)
    assert reconstruct(destination, headers, source_rows, width) == len(counties)
    keys_sha256 = hashlib.sha256('\n'.join(sorted(logical_records)).encode('ascii')).hexdigest()
    report = dict(**artifact(destination), source_member=member, source_bytes=len(payload),
                  source_sha256=hashlib.sha256(payload).hexdigest(), native_records=len(logical_records),
                  native_record_set_sha256=keys_sha256, county_rows=len(county_rows), columns=width,
                  identified_measure_columns=active - 6, trailing_unlabeled_blank_columns=width - active,
                  county_cells_reconstructed=width * len(county_rows),
                  county_identified_measure_cells=(active - 6) * len(county_rows),
                  numeric_spelling_count=numeric_count, raw_non_numeric_literals=dict(raw_literals),
                  raw_negative_integer_spellings=dict(negative_integers),
                  worksheet=sheet['name'], template_sha256=template['sha256'])
    return report


def pair_member(jurisdiction, sequence, kind):
    """Return the canonical publisher member name without adding other archive members."""
    return f'{TAR_ROOT}/{kind}20165{jurisdiction}{sequence}000.txt'


def resume_pairs(output, paths, provenance, identity):
    """Recognize only verified, atomic pair directories with matching input and code IDs."""
    completed = {}
    for jurisdiction, sequence in paths:
        directory = output / jurisdiction / sequence
        if not directory.exists():
            continue
        receipt = json.loads((directory / 'receipt.json').read_bytes())
        assert receipt['inputs'] == provenance and receipt['parser'] == identity, directory
        assert receipt['jurisdiction'] == jurisdiction and receipt['sequence'] == sequence
        for kind in KINDS:
            result = receipt['members'][kind]
            assert result['source_member'] == pair_member(jurisdiction, sequence, kind)
            assert artifact(directory / f'{kind}.csv.gz') == {key: result[key] for key in ('bytes', 'sha256')}
        completed[jurisdiction, sequence] = receipt
    return completed


def run_pairs(path, output, pending, planned, geo_profiles, dictionary, inputs, identity, inventory, completed):
    """Stream once for the outstanding pair roster; register each verified pair immediately."""
    wanted = {}
    for jurisdiction, sequence in planned:
        if (jurisdiction, sequence) not in completed:
            for kind in KINDS:
                wanted[pair_member(jurisdiction, sequence, kind)] = (jurisdiction, sequence, kind)
    if not wanted:
        return
    reports = {}
    start = previous = time.monotonic()
    with gzip.open(path, 'rb') as source, tarfile.open(fileobj=source, mode='r|', bufsize=1024**2) as tar:
        for index, member in enumerate(tar, 1):
            if member.name in wanted:
                jurisdiction, sequence, kind = wanted.pop(member.name)
                assert member.isfile() and inventory[member.name] == member.size, member.name
                work = pending / f'{jurisdiction}-{sequence}'
                work.mkdir(exist_ok=True)
                member_stream = tar.extractfile(member)
                assert member_stream is not None
                with member_stream:
                    payload = member_stream.read()
                assert len(payload) == member.size
                base = f'templates/Seq{int(sequence)}.xls'
                geography, counties, geography_report = geo_profiles[jurisdiction]
                pair = reports.setdefault((jurisdiction, sequence), {})
                pair[kind] = parse_member(payload, member.name, kind, jurisdiction, sequence, dictionary[base],
                                          geography, counties, work / f'{kind}.csv.gz')
                if pair.keys() == set(KINDS):
                    assert pair['e']['native_record_set_sha256'] == pair['m']['native_record_set_sha256'], member.name
                    assert pair['e']['columns'] == pair['m']['columns'], member.name
                    receipt = dict(jurisdiction=jurisdiction, sequence=sequence, members=pair, inputs=inputs,
                                   parser=identity, template_member=base, county_geography=geography_report)
                    write_json(work / 'receipt.json', receipt)
                    work.replace(output / jurisdiction / sequence)
                    completed[jurisdiction, sequence] = receipt
            now = time.monotonic()
            if now - previous >= PROGRESS_SECONDS:
                print(f'{now-start:.0f}s: visited {index} archive entries; {len(completed)}/{len(planned)} pairs verified; {len(wanted)} members left', flush=True)
                previous = now
            if not wanted:
                break
    assert not wanted, sorted(wanted)


def main():
    """Keep writes in a private output directory and record an executable resume roster."""
    command = argparse.ArgumentParser(description=__doc__)
    for name in ('repository', 'archive', 'template', 'geography', 'output'):
        command.add_argument('--' + name, required=True, type=Path)
    command.add_argument('--jurisdictions', nargs='+', required=True)
    command.add_argument('--sequences', required=True, help='all or comma-separated sequence numbers')
    args = command.parse_args()
    workspace = Path.cwd().resolve(strict=True)
    repository = args.repository.resolve(strict=True)
    output = args.output.resolve()
    assert workspace != repository and not workspace.is_relative_to(repository)
    assert output != workspace and output.is_relative_to(workspace)
    assert output.parent == workspace, 'Use a direct private workspace child as output'
    output.mkdir(exist_ok=True)
    assert shutil.disk_usage(output).free >= DISK_RESERVE
    paths = {ESTIMATES: args.archive, TEMPLATE: args.template, GEOGRAPHY: args.geography}
    assert all(not path.resolve().is_relative_to(output) for path in paths.values())
    inputs = verify_inputs(repository, paths)
    identity = {}
    for name in PARSER_FILES:
        identity[name] = digest(Path(__file__).resolve().with_name(name))
    receipt = json.loads((repository / RECORDS / (ESTIMATES + '.json')).read_bytes())
    inventory = receipt['profile']['member_bytes']
    roster = sorted({(match[2], match[3]) for name in inventory if (match := MEMBER_PATTERN.fullmatch(name))})
    assert len(roster) == 53 * 122 and len(inventory) == len(roster) * 2
    assert all(pair_member(jurisdiction, sequence, kind) in inventory for jurisdiction, sequence in roster for kind in KINDS)
    sequence_numbers = set(range(1, 123)) if args.sequences == 'all' else set(map(int, args.sequences.split(',')))
    assert sequence_numbers and sequence_numbers <= set(range(1, 123))
    assert set(args.jurisdictions) <= {jurisdiction for jurisdiction, sequence in roster} - {'us'}
    planned = [(jurisdiction, sequence) for jurisdiction, sequence in roster
               if jurisdiction in args.jurisdictions and int(sequence) in sequence_numbers]
    assert len(planned) == len(set(args.jurisdictions)) * len(sequence_numbers)
    completed = resume_pairs(output, planned, inputs, identity)
    print(f'{len(completed)} verified local pairs reusable; {len(planned)-len(completed)} to parse', flush=True)
    scratch = Path(tempfile.mkdtemp(prefix='attempt-', dir=output))
    dictionary = read_dictionary(args.template, scratch)
    write_zip_json(output / 'template-dictionary.json.gz', dictionary)
    geography = {}
    for jurisdiction in sorted(set(args.jurisdictions)):
        destination = output / jurisdiction
        destination.mkdir(exist_ok=True)
        assert not destination.is_symlink()
        os.makedirs(scratch / jurisdiction)
        geography[jurisdiction] = county_geography(args.geography, jurisdiction, dictionary, scratch / jurisdiction)
        (scratch / jurisdiction / 'geography.csv.gz').replace(destination / 'geography.csv.gz')
        write_json(destination / 'geography.receipt.json', geography[jurisdiction][2])
    plan = dict(edition='2012–2016 ACS 5-Year Estimates', inputs=inputs, parser=identity,
                dictionary=artifact(output / 'template-dictionary.json.gz'),
                geography={state: profile[2] for state, profile in geography.items()},
                county_selection=dict(SUMLEVEL='050', COMPONENT='00'),
                available_county_jurisdictions=sorted({state for state, sequence in roster} - {'us'}),
                available_sequence_ids=[f'{sequence:04}' for sequence in range(1, 123)],
                excluded_from_county_plan='The native US geography CSV has no summary-level 050 rows.',
                selected=[list(pair) for pair in planned],
                remaining_at_start=[list(pair) for pair in planned if pair not in completed],
                receipts='Treat a pair as done only when both CSVs match its local receipt. Restarting a gzip scan starts at the archive beginning.',
                failed_attempt_policy='Uncommitted attempt directories are preserved on failure; no files from them are accepted as completed pairs.')
    write_json(output / 'resume-plan.json', plan)
    run_pairs(args.archive, output, scratch, planned, geography, dictionary, inputs, identity, inventory, completed)
    summary = Counter()
    literals = Counter()
    for pair in completed.values():
        for result in pair['members'].values():
            summary.update({key: result[key] for key in ('county_rows', 'county_cells_reconstructed',
                                                        'county_identified_measure_cells', 'native_records')})
            literals.update(result['raw_non_numeric_literals'])
    summary['completed_pairs'] = len(completed)
    plan.update(completed=[list(pair) for pair in sorted(completed)], remaining=[], checks=dict(summary),
                raw_non_numeric_literals=dict(literals), checked_utc=datetime.now(UTC).isoformat())
    write_json(output / 'resume-plan.json', plan)
    shutil.rmtree(scratch)
    print(json.dumps(dict(summary), sort_keys=True), flush=True)


if __name__ == '__main__':
    main()
