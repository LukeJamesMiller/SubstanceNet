"""Validate the owner-linked archive and prepare native row 35 import artifacts."""
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
import json
import re
import shutil
import zipfile

from fetch_qcew_2023 import DRIVE_FILENAME, IDENTIFIER, OVERRIDE, PUBLISHER, ROOT, WORKSPACE
from parse_qcew_area import GROUP, FLAGS, LIMIT, geography, quantities
from qcew_by_area import TERMS, digest
from qcew_wide_partition import frequencies, partition, read_member
import pyarrow as arrow
import pyarrow.compute as compute

ARTIFACTS = WORKSPACE / 'import'
RECEIPT = WORKSPACE / 'handoff' / 'transfers' / (IDENTIFIER + '.json')
ARCHIVE = WORKSPACE / 'originals' / IDENTIFIER / DRIVE_FILENAME
LABEL = 'first-2025-12'
EDITION = '2023'
DIRECTORY = '2023.q1-q4.by_area/'
BASE = '1c0b93a4e85fc76b0c77fa5b715e91d508e497ba'


def save(path, value):
    """Write a standalone private import artifact, not a shared manifest."""
    with path.open('x') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')


def audit(archive, schema):
    """Read every original CSV to EOF, verifying CRC, structure and period labels."""
    members = archive.infolist()
    assert len({member.filename for member in members}) == len(members)
    assert [member.filename for member in members if member.is_dir()] == [DIRECTORY]
    inventory = [member for member in members if not member.is_dir()]
    quarters, area_types, industry_widths, markers = Counter(), Counter(), Counter(), Counter()
    area_codes = set()
    for index, member in enumerate(inventory, 1):
        name = member.filename
        assert name.startswith(DIRECTORY) and name.endswith('.csv')
        assert Path(name).parent.as_posix() + '/' == DIRECTORY
        release, code, _title = Path(name).name.split(' ', 2)
        assert release == '2023.q1-q4' and re.fullmatch(r'[A-Z0-9]{5}', code)
        assert code not in area_codes
        area_codes.add(code)
        # read_member reads the entire ZIP stream. ZipExtFile checks the CRC at EOF.
        table = read_member(archive, name, schema)
        assert frequencies(table['area_fips']) == {code: table.num_rows}
        assert frequencies(table['year']) == {EDITION: table.num_rows}
        counts = frequencies(table['qtr'])
        assert set(counts) == {'1', '2', '3', '4'}, (name, counts)
        quarters.update(counts)
        area_types[geography(code)] += 1
        for width, count in frequencies(compute.utf8_length(table['industry_code'])).items():
            assert width is not None and width > 0
            industry_widths[str(width)] += count
        for group in GROUP:
            for literal, count in frequencies(table[group]).items():
                assert literal in FLAGS, (name, group, literal)
                markers[f'{group}:{literal}'] += count
        if code == '01001':
            industries = frequencies(table['industry_code'])
            sample = dict(sample=name, sample_quarter_counts=counts,
                          sample_disclosure_codes=frequencies(table['disclosure_code']),
                          sample_industries=len(industries),
                          sample_industry_codes=sorted(industries)[:12])
        if index % 500 == 0:
            print(f'{index}/{len(inventory)} ZIP CSVs verified', flush=True)
    assert {'01000', '01001', 'US000'} <= area_codes
    assert set(quarters) == {'1', '2', '3', '4'}
    assert sum(industry_widths.values()) == sum(quarters.values())
    assert sum(markers.values()) == len(GROUP) * sum(quarters.values())
    checks = dict(crc_members=len(inventory), csv_members=len(inventory),
                  zip_directory_entries=1, native_fields=len(schema),
                  uncompressed_member_bytes=sum(member.file_size for member in inventory),
                  source_rows=sum(quarters.values()), quarter_counts=quarters,
                  area_class_counts=area_types, industry_code_width_rows=industry_widths,
                  group_codes=markers, area_classes_note='Counts use existing parser code rules, not an independent county completeness crosswalk.',
                  observed_year=EDITION, **sample)
    return inventory, checks


def produce_part(archive, inventory, layout, layout_receipt, checksum):
    """Make the first contiguous production partition and its normal import hashes."""
    names, total_size = [], 0
    for member in inventory:
        if names and total_size + member.file_size > LIMIT:
            break
        names.append(member.filename)
        total_size += member.file_size
    destination = ARTIFACTS / 'partition-00'
    destination.mkdir()
    prefix = f'{EDITION}-part-00000'
    result = partition(destination, archive, names, prefix, DRIVE_FILENAME, layout)
    result.update(source_sha256=checksum, layout_sha256=layout_receipt['sha256'],
                  archive_csv_members=len(inventory), uncompressed_member_bytes=total_size)
    save(destination / (prefix + '-checks.json'), result)
    save(destination / 'partition-hashes.json', {path.name: digest(path) for path in sorted(destination.iterdir())})
    return dict(directory=str(destination.relative_to(WORKSPACE)), member_count=len(names),
                rows=result['source_rows'], reconstructed_fields=result['reconstructed_fields'])


def main():
    """Check the staged original and emit sidecar, manifest delta and validated partition."""
    ARTIFACTS.mkdir(exist_ok=True)
    receipt = json.loads(RECEIPT.read_bytes())
    assert receipt['result'] == 'staged' and receipt['http_status'] == 200
    assert receipt['drive_file_id'] == IDENTIFIER and receipt['file_name'] == DRIVE_FILENAME
    assert ARCHIVE.stat().st_size == receipt['file_bytes'] == 436_584_340
    assert digest(ARCHIVE) == receipt['sha256']
    layout, layout_receipt = quantities()
    schema = arrow.schema([(field['variable'], arrow.string()) for field in layout])
    snapshot_source = ROOT / 'snapshots' / LABEL / 'row_35'
    prior_manifest = json.loads((snapshot_source / 'manifest.json').read_bytes())
    assert not any(name.startswith(EDITION) for name in prior_manifest['external_originals'])
    assert prior_manifest['external_originals']['naics-based-quarterly-layout-csv.csv']['sha256'] == layout_receipt['sha256']
    terms = dict(path=str(TERMS.relative_to(ROOT)), sha256=digest(TERMS), accepted=False)
    prior_sidecar = json.loads((snapshot_source / '2024_qtrly_by_area.zip.sidecar.json').read_bytes())
    assert terms == prior_sidecar['terms_file']
    with zipfile.ZipFile(ARCHIVE) as archive:
        inventory, checks = audit(archive, schema)
        checks.update(source_sha256=receipt['sha256'], layout_sha256=layout_receipt['sha256'],
                      checked_utc=datetime.now(UTC).isoformat())
        save(ARTIFACTS / '2023-archive-checks.json', checks)
        produced = produce_part(archive, inventory, layout, layout_receipt, receipt['sha256'])
    sidecar = dict(source_row=35, source_name='BLS Quarterly Census of Employment and Wages',
                   source_address=receipt['download_url'], drive_file_id=IDENTIFIER,
                   publisher_address=PUBLISHER, publisher_filename=receipt['publisher_file_name'],
                   publisher_address_note='Expected BLS archive URL from owner recovery guide and existing edition URL pattern. Not requested or independently byte-matched in this job.',
                   request='Drive attachment GET', retrieved_utc=receipt['agent_download_utc'],
                   publisher_retrieved_utc='unknown; owner downloaded moments before upload; upload time unknown',
                   file_name=DRIVE_FILENAME, file_bytes=receipt['file_bytes'], sha256=receipt['sha256'],
                   release=DRIVE_FILENAME, status_in_source='not stated', terms_file=terms,
                   publisher_license='https://creativecommons.org/publicdomain/zero/1.0/',
                   native_geography='BLS areas. Includes counties, state areas and other published aggregates.',
                   native_time_step='quarter', coverage_start='2023-01-01', coverage_end='2023-12-31',
                   collector=dict(program='collectors/drive_handoff_transfer.py', commit=BASE,
                                  sha256=digest(ROOT / 'collectors' / 'drive_handoff_transfer.py'),
                                  private_wrapper='fetch_qcew_2023.py',
                                  private_wrapper_sha256=digest(WORKSPACE / 'fetch_qcew_2023.py')),
                   snapshot=LABEL, owner_override_revision=OVERRIDE,
                   manual_steps='Owner supplied the publisher copy through the linked Google Drive file.',
                   notes='Drive serves the file with a (1) suffix. The external manifest and local path retain the observed filename. CRC and 2023 Q1–Q4 labels verified in every CSV. No direct publisher checksum was obtained.')
    save(ARTIFACTS / (DRIVE_FILENAME + '.sidecar.json'), sidecar)
    external = {key: sidecar[key] for key in ('drive_file_id', 'file_bytes', 'sha256', 'source_address')}
    import_delta = dict(snapshot=LABEL, source='row_35', external_originals={DRIVE_FILENAME: external},
                        original_workspace_path=str(ARCHIVE.relative_to(WORKSPACE)),
                        original_parser_path=str(Path.home() / '.substancenet-drive' / IDENTIFIER / DRIVE_FILENAME),
                        archive_checks_merge_key='2023', validated_first_partition=produced,
                        remaining_csv_members=len(inventory) - produced['member_count'])
    save(ARTIFACTS / 'manifest-delta.json', import_delta)
    print(json.dumps(dict(rows=checks['source_rows'], quarter_counts=checks['quarter_counts'],
                          csv_members=checks['csv_members'], area_classes=checks['area_class_counts'],
                          first_partition=produced)), flush=True)


if __name__ == '__main__':
    assert shutil.disk_usage(WORKSPACE).free > 5_000_000_000
    main()
