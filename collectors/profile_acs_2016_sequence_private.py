"""Validate staged 2016 ACS originals and prepare Q-031 release parts without extraction."""
import argparse
from collections import Counter
import csv
import fcntl
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tarfile
import time
from zipfile import ZipFile

import acs_2016_sequence_private as transfer

YEAR = transfer.YEAR
LABEL = transfer.LABEL
SOURCE = transfer.SOURCE
TEMPLATE = transfer.TEMPLATE
ESTIMATES = transfer.ESTIMATES
GEOGRAPHY = transfer.GEOGRAPHY
GEO_TEMPLATE = 'templates/2016_SFGeoFileTemplate.xls'
XLS_MAGIC = bytes.fromhex('d0cf11e0a1b11ae1')
TEMPLATE_PATTERN = re.compile(r'templates/Seq([1-9][0-9]*)\.xls')
TAR_ROOT = 'data/tab4/sumfile/prod/2012thru2016/group1'
AUXILIARY_MEMBER = TAR_ROOT + '/chip9.acs'
AUXILIARY_BYTES = 46_543
AUXILIARY_COMPARISON_MEMBER = TAR_ROOT + '/m20165wy0001000.txt'
NAME_PATTERN = re.compile(TAR_ROOT + r'/([em])20165([a-z]{2})([0-9]{4})000\.txt')
NUMBER = re.compile(r'-?[0-9]+(?:\.[0-9]+)?')
GEO_MEMBER = 'geo/g20165al.csv'
SAMPLE_STATE = 'al'
COUNTY_ROWS = 67
# Match all states, DC, Puerto Rico, and the published US national files.
JURISDICTIONS = frozenset((
    'ak al ar az ca co ct dc de fl ga hi ia id il in ks ky la ma md me mi mn '
    'mo ms mt nc nd ne nh nj nm nv ny oh ok or pa pr ri sc sd tn tx us ut va '
    'vt wa wi wv wy'
).split())
OVERLAP = 4096
SAMPLE_SEQUENCE = '0107'
MAPBOX_INDICATORS = (b'pk.eyJ', b'sk.eyJ')
RECEIPT_SUFFIX = '.sidecar.json'


def secret_needles():
    """Build private credential-match literals without printing them."""
    needles = set(MAPBOX_INDICATORS)
    for name, value in os.environ.items():
        if name.endswith(('_TOKEN', '_API_KEY', '_PASSWORD')) and len(value) >= 8:
            needles.add(value.encode())
    return tuple(needles)


def screen(payload, needles):
    """Fail closed on any credential indicator, without revealing matched bytes."""
    assert not any(needle in payload for needle in needles), 'Credential indicator found'


def paths_for(directory, name):
    """Return exactly the named original and its receipt."""
    original = directory / name
    return original, original.with_name(original.name + RECEIPT_SUFFIX)


def verify_original(directory, name):
    """Match a saved original to the transfer byte count and digest."""
    original, sidecar = paths_for(directory, name)
    document = json.loads(sidecar.read_bytes())
    assert original.stat().st_size == document['file_bytes'] and transfer.file_hash(original) == document['sha256'], name
    return original, document


def profile_templates(path):
    """Check every outer ZIP CRC and the expected 122 sequence spreadsheets."""
    with ZipFile(path) as archive:
        names = archive.namelist()
        assert len(set(names)) == len(names) and archive.testzip() is None
        assert GEO_TEMPLATE in names and 'templates/' in names
        sequence_numbers = set()
        needles = secret_needles()
        screen(archive.comment, needles)
        for member in archive.infolist():
            name = member.filename
            screen(name.encode(), needles)
            screen(member.extra, needles)
            screen(member.comment, needles)
            if name == 'templates/':
                continue
            if name != GEO_TEMPLATE:
                match = TEMPLATE_PATTERN.fullmatch(name)
                assert match, name
                sequence_numbers.add(int(match[1]))
            workbook = archive.read(name)
            assert workbook.startswith(XLS_MAGIC), name
            screen(workbook, needles)
    assert sequence_numbers == set(range(1, 123))
    return dict(member_count=len(names), workbook_count=len(names) - 1, crc_checked=len(names),
                members=names, sequence_ids=sorted(sequence_numbers), workbook_check='OLE Excel container signature; workbook cells not parsed')


def geography_sample(path, receipt_path):
    """Reuse the separately staged geography, with an independent hash and Alabama identifier check."""
    receipt = json.loads(receipt_path.read_bytes())
    assert path.name == receipt['file_name'] == GEOGRAPHY
    assert path.stat().st_size == receipt['file_bytes'] and transfer.file_hash(path) == receipt['sha256']
    counties = {}
    identifiers = set()
    with ZipFile(path) as archive, archive.open(GEO_MEMBER) as raw:
        for row in csv.reader(io.TextIOWrapper(raw, encoding='latin-1', newline='')):
            assert len(row) == 53 and row[:2] == ['ACSSF', 'AL']
            if row[2:4] != ['050', '00']:
                continue
            identifier = row[9] + row[10]
            assert re.fullmatch(r'01[0-9]{3}', identifier) and row[48] == '05000US' + identifier
            assert re.fullmatch(r'[0-9]{7}', row[4]) and row[4] not in counties and identifier not in identifiers
            counties[row[4]] = identifier
            identifiers.add(identifier)
    assert len(counties) == COUNTY_ROWS and '01001' in identifiers
    return counties, dict(file_name=GEOGRAPHY, sha256=receipt['sha256'], sample_member=GEO_MEMBER)


def sample_records(payload, counties, kind, sequence):
    """Check the native AL file keys and tabulation widths without editing published cells."""
    prefix = ['ACSSF', '2016' + kind + '5', SAMPLE_STATE, '000', sequence]
    logical_records = set()
    seen_counties = set()
    literals = Counter()
    numeric_cells = 0
    width = None
    for row in csv.reader(io.StringIO(payload.decode('ascii'), newline='')):
        assert row[:5] == prefix and len(row) > 6
        if width is None:
            width = len(row)
        assert len(row) == width
        record = row[5]
        assert re.fullmatch(r'[0-9]{7}', record) and record not in logical_records
        logical_records.add(record)
        if record in counties:
            seen_counties.add(counties[record])
            for cell in row[6:]:
                if NUMBER.fullmatch(cell):
                    numeric_cells += 1
                else:
                    literals[cell] += 1
    assert seen_counties == set(counties.values())
    return logical_records, dict(native_records=len(logical_records), county_ids=sorted(seen_counties),
                                 measure_columns=width - 6, sample_county_numeric_cells=numeric_cells,
                                 sample_county_non_numeric_literals=dict(literals))


def profile_estimates(path, counties, geo_provenance, prefix_only):
    """Stream the archive and read a matching native estimate/MOE pair; never extract to disk."""
    members = {}
    auxiliary = {}
    comparison_digest = None
    matched = {}
    needles = secret_needles()
    jurisdictions = Counter()
    started = time.monotonic()
    last_log = started
    sample_sequence = None
    nonnumeric_pairs = {}
    seen_directories = set()
    with gzip.open(path, 'rb') as gzip_stream, tarfile.open(fileobj=gzip_stream, mode='r|', bufsize=1024**2) as archive:
        for member in archive:
            screen(member.name.encode(), needles)
            if member.isdir():
                assert member.name == TAR_ROOT and member.name not in seen_directories
                seen_directories.add(member.name)
                continue
            # The publisher archive includes one non-sequence regular file.
            # Screen its contents but do not count it as an estimate or MOE file.
            if member.name == AUXILIARY_MEMBER:
                assert member.isfile() and member.size == AUXILIARY_BYTES and member.name not in auxiliary, member.name
                with archive.extractfile(member) as stream:
                    payload = stream.read()
                assert len(payload) == member.size, member.name
                screen(payload, needles)
                auxiliary[member.name] = dict(file_bytes=member.size, sha256=hashlib.sha256(payload).hexdigest())
                continue
            match = NAME_PATTERN.fullmatch(member.name)
            assert member.isfile() and match and member.size > 0 and member.name not in members, member.name
            kind, jurisdiction, sequence = match.groups()
            members[member.name] = member.size
            jurisdictions[jurisdiction] += 1
            stream = archive.extractfile(member)
            if jurisdiction == SAMPLE_STATE and (prefix_only or sequence == SAMPLE_SEQUENCE):
                payload = stream.read()
                assert len(payload) == member.size
                screen(payload, needles)
                matched[sequence, kind] = sample_records(payload, counties, kind, sequence)
                if (sequence, 'e') in matched and (sequence, 'm') in matched:
                    estimate_records, estimate_profile = matched[sequence, 'e']
                    margin_records, margin_profile = matched[sequence, 'm']
                    assert estimate_records == margin_records
                    assert estimate_profile['measure_columns'] == margin_profile['measure_columns']
                    if estimate_profile['sample_county_numeric_cells'] and margin_profile['sample_county_numeric_cells']:
                        sample_sequence = sequence
                        if prefix_only:
                            break
                    else:
                        nonnumeric_pairs[sequence] = dict(estimates=estimate_profile, margins_of_error=margin_profile)
            else:
                overlap = b''
                read_bytes = 0
                if member.name == AUXILIARY_COMPARISON_MEMBER:
                    comparison_digest = hashlib.sha256()
                while block := stream.read(transfer.CHUNK):
                    screen(overlap + block, needles)
                    read_bytes += len(block)
                    if member.name == AUXILIARY_COMPARISON_MEMBER:
                        comparison_digest.update(block)
                    overlap = block[-OVERLAP:]
                assert read_bytes == member.size, member.name
            if time.monotonic() - last_log >= transfer.PROGRESS_SECONDS:
                print('Streamed', len(members), 'members in', round(time.monotonic() - started), 'seconds', flush=True)
                last_log = time.monotonic()
        if not prefix_only:
            # Drain the underlying stream to verify the gzip footer and decompression integrity.
            while block := gzip_stream.read(transfer.CHUNK):
                assert not block.strip(b'\0'), 'Nonzero bytes after tar end'
    assert sample_sequence is not None, 'No matching Alabama estimate/MOE pair available'
    direct, estimate = matched[sample_sequence, 'e']
    companion, margin = matched[sample_sequence, 'm']
    assert direct == companion and estimate['measure_columns'] == margin['measure_columns']
    assert estimate['sample_county_numeric_cells'] and margin['sample_county_numeric_cells']
    if not prefix_only:
        assert seen_directories == {TAR_ROOT}
        assert auxiliary.keys() == {AUXILIARY_MEMBER} and comparison_digest is not None
        assert jurisdictions.keys() == JURISDICTIONS
        for jurisdiction in jurisdictions:
            for sequence in range(1, 123):
                for kind in ('e', 'm'):
                    assert f'{TAR_ROOT}/{kind}20165{jurisdiction}{sequence:04}000.txt' in members
        assert len(members) == len(JURISDICTIONS) * 122 * 2
    sample = dict(sequence=sample_sequence, geography=geo_provenance, county_count=COUNTY_ROWS,
                  linkage='Alabama LOGRECNO; validate published summary level 050, component 00 and five-character county codes',
                  estimates=estimate, margins_of_error=margin, estimate_moe_logical_record_keys_equal=True,
                  prior_county_pairs_without_numeric_cells=nonnumeric_pairs,
                  units='Sequence-dependent estimates and their margins of error; no conversion or imputation')
    result = dict(members_screened=len(members) + len(auxiliary), native_county_sample=sample, whole_gzip_footer_checked=not prefix_only)
    if not prefix_only:
        # Compare the single observed ambiguity without comparing source editions.
        auxiliary_profile = auxiliary[AUXILIARY_MEMBER]
        comparison_sha256 = comparison_digest.hexdigest()
        comparison = dict(canonical_member=AUXILIARY_COMPARISON_MEMBER,
                          canonical_sha256=comparison_sha256,
                          canonical_bytes=members[AUXILIARY_COMPARISON_MEMBER],
                          identical=(auxiliary_profile['file_bytes'] == members[AUXILIARY_COMPARISON_MEMBER]
                                     and auxiliary_profile['sha256'] == comparison_sha256))
        result.update(member_bytes=members, auxiliary_member_bytes={AUXILIARY_MEMBER: AUXILIARY_BYTES},
                      auxiliary_member_sha256={AUXILIARY_MEMBER: auxiliary_profile['sha256']},
                      auxiliary_comparison=comparison, directories=sorted(seen_directories),
                      files_by_jurisdiction=jurisdictions)
    return result


def main():
    """Execute one bounded local verification, packaging, or manifest preparation step."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repository', type=Path)
    parser.add_argument('workspace', type=Path)
    parser.add_argument('operation', choices=('templates', 'prefix', 'profile', 'release-parts'))
    parser.add_argument('--geography', type=Path)
    parser.add_argument('--geography-receipt', type=Path)
    args = parser.parse_args()
    workspace = args.workspace.resolve(strict=True)
    repository = args.repository.resolve(strict=True)
    assert workspace == Path.cwd() and not workspace.is_relative_to(repository)
    transfer.configure(repository)
    from acs_summary_file import parts
    from reassemble_release_asset import restore
    staged = workspace / 'staging' / LABEL / SOURCE / str(YEAR)
    reports = workspace / transfer.RECORDS / LABEL / str(YEAR)
    reports.mkdir(parents=True, exist_ok=True)
    assert staged.resolve() == staged and reports.resolve() == reports
    release = transfer.RELEASE_ROOT + f'{LABEL}-acs-summary-{YEAR}/'
    with (staged / '.acs2016.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.operation == 'templates':
            path, receipt = verify_original(staged, TEMPLATE)
            document = dict(receipt, planned_asset_url=release + path.name, profile=profile_templates(path))
            output = reports / (TEMPLATE + '.json')
        elif args.operation in ('prefix', 'profile'):
            assert args.geography and args.geography_receipt
            counties, evidence = geography_sample(args.geography, args.geography_receipt)
            prefix_only = args.operation == 'prefix'
            if prefix_only:
                path = staged / (ESTIMATES + '.partial')
                receipt = dict(file_bytes=path.stat().st_size, sha256=transfer.file_hash(path), file_name=path.name)
                output = workspace / 'execution-provenance' / 'estimates-prefix-check.json'
                output.parent.mkdir(exist_ok=True)
            else:
                path, receipt = verify_original(staged, ESTIMATES)
                output = staged / (ESTIMATES + '.profile.json')
            document = dict(receipt, profile=profile_estimates(path, counties, evidence, prefix_only))
        else:
            path, receipt = verify_original(staged, ESTIMATES)
            validated = json.loads((staged / (ESTIMATES + '.profile.json')).read_bytes())
            assert validated['sha256'] == receipt['sha256'] and validated['profile']['whole_gzip_footer_checked']
            assert shutil.disk_usage(staged).free >= transfer.DISK_RESERVE + receipt['file_bytes']
            document = dict(validated, ordered_parts=parts(path, release))
            restore(document, staged, None)
            output = reports / (ESTIMATES + '.json')
        document['validation_utc'] = transfer.stamp()
        document['validation_script_sha256'] = transfer.file_hash(Path(__file__))
        transfer.save_json(output, document)
        print('Verified', output.relative_to(workspace), flush=True)


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    main()
