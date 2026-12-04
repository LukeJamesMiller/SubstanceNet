"""Verify the existing Q-027 handoff without requests, copying, or extraction."""

import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
from html import unescape
from io import TextIOWrapper
import json
from pathlib import Path
import re
import subprocess
from xml.etree import ElementTree
from zipfile import ZipFile

ARCHIVE_NAME = 'CAINC35.zip'
UPLOAD_COMMIT = 'ed6fd841274457cb20c4381c33422c800d09ae25'
EXPECTED_COMPRESSED_BYTES = 22_604_331
MAX_TOTAL_MEMBER_BYTES = 75_000_000
MAX_MEMBER_COUNT = 65
MAX_DOCUMENT_BYTES = 20_000
READ_CHUNK_BYTES = 65_536
TABLE = 'CAINC35'
ALL_AREAS = 'CAINC35__ALL_AREAS_1969_2022.csv'
DEFINITIONS = 'CAINC35__definition.xml'
FOOTNOTES = 'CAINC35__Footnotes.html'
STATE_MEMBER_FORMAT = 'CAINC35_{}_1969_2022.csv'
JURISDICTIONS = tuple('AK AL AR AZ CA CO CT DC DE FL GA HI IA ID IL IN KS KY LA MA MD ME MI MN MO MS MT NC ND NE NH NJ NM NV NY OH OK OR PA RI SC SD TN TX UT VA VT WA WI WV WY'.split())
YEARS = tuple(range(1969, 2023))
COLLECTION_YEARS = tuple(range(2017, 2026))
METADATA_FIELDS = ('GeoFIPS', 'GeoName', 'Region', 'TableName', 'LineCode', 'IndustryClassification', 'Description', 'Unit')
EXPECTED_TRAILER = (
    'Note: See the included footnote file.',
    'CAINC35: Personal current transfer receipts ',
    'Last updated: November 16, 2023-- new statistics for 2022; revised statistics for 2013-2021.',
    'U.S. Bureau of Economic Analysis',
)
FOOTNOTE_TEXT = (
    '(NA) Not available.',
    '(NM) Not meaningful.',
    EXPECTED_TRAILER[2],
    'All dollar estimates are in thousands of current dollars (not adjusted for inflation).',
    'Estimates for 2020 forward reflect these changes.',
    'Kalawao County, Hawaii is combined with Maui County.',
    'Virginia combination areas consist of one or two independent cities',
)
GEO_PATTERN = re.compile(r' "([0-9]{5})"')
NUMBER_PATTERN = re.compile(r'-?[0-9]+')
FOOTNOTE_TAG = re.compile(r'<[^>]+>')


def verify_upload(repository, archive_path):
    # Compare the current bytes with the owner-uploaded Git blob without writing objects.
    assert archive_path.stat().st_size == EXPECTED_COMPRESSED_BYTES, 'Unexpected ZIP size'
    expected_blob = subprocess.check_output(
        ['git', 'rev-parse', f'{UPLOAD_COMMIT}:{ARCHIVE_NAME}'], cwd=repository, text=True,
    ).strip()
    actual_blob = subprocess.check_output(
        ['git', 'hash-object', '--no-filters', archive_path], cwd=repository, text=True,
    ).strip()
    assert actual_blob == expected_blob, 'Local ZIP does not match the owner-uploaded Git blob'
    with archive_path.open('rb') as archive_bytes:
        calculated_hash = hashlib.file_digest(archive_bytes, 'sha256').hexdigest()
    return expected_blob, calculated_hash


def verify_archive_integrity(archive):
    # Check the ZIP metadata before decompression, then stream each member to its CRC check.
    members = archive.infolist()
    assert len(members) <= MAX_MEMBER_COUNT
    assert len({member.filename for member in members}) == len(members)
    advertised_total = sum(member.file_size for member in members)
    assert advertised_total <= MAX_TOTAL_MEMBER_BYTES
    streamed_total = 0
    for member in members:
        assert not member.is_dir()
        streamed_member = 0
        with archive.open(member) as stream:
            for block in iter(lambda: stream.read(READ_CHUNK_BYTES), b''):
                streamed_member += len(block)
                streamed_total += len(block)
                assert streamed_member <= member.file_size
                assert streamed_total <= MAX_TOTAL_MEMBER_BYTES
        assert streamed_member == member.file_size
    assert streamed_total == advertised_total
    return len(members), streamed_total


def verify_documents(archive):
    # Read only the two small documentation members and confirm the quoted notes.
    for document in (DEFINITIONS, FOOTNOTES):
        assert archive.getinfo(document).file_size <= MAX_DOCUMENT_BYTES
    definitions = ElementTree.fromstring(archive.read(DEFINITIONS))
    assert definitions.attrib == {
        'Table': TABLE, 'Name': 'Personal Current Transfer Receipts', 'Source': 'USDOC/BEA/RD',
    }
    line_codes = {line.findtext('Code') for line in definitions.findall('LINE')}
    footnote_html = archive.read(FOOTNOTES).decode('cp1252')
    footnote_text = unescape(FOOTNOTE_TAG.sub('', footnote_html)).replace('\xa0', ' ')
    for statement in FOOTNOTE_TEXT:
        assert statement in footnote_text, statement
    return line_codes


def scan_observations(archive, member_name, defined_lines):
    # Count original records and flags. Geographic codes stay text and no values are saved.
    geographies = {}
    observed_pairs = set()
    markers = Counter()
    years_with_in_scope_county_numbers = Counter()
    coded_lines = set()
    units = set()
    trailer = []
    with archive.open(member_name) as raw_member:
        with TextIOWrapper(raw_member, encoding='cp1252', newline='') as text_member:
            reader = csv.reader(text_member, strict=True)
            header = tuple(next(reader))
            assert header == METADATA_FIELDS + tuple(str(year) for year in YEARS)
            for row in reader:
                if len(row) == 1:
                    trailer.append(row[0])
                    continue
                assert not trailer and len(row) == len(header), (member_name, reader.line_num)
                geography_match = GEO_PATTERN.fullmatch(row[0])
                assert geography_match and row[3] == TABLE, (member_name, reader.line_num)
                geography_code = geography_match.group(1)
                line_code = row[4]
                assert line_code in defined_lines
                assert (geography_code, line_code) not in observed_pairs
                observed_pairs.add((geography_code, line_code))
                assert geographies.setdefault(geography_code, row[1]) == row[1]
                coded_lines.add(line_code)
                units.add(row[7])
                for year, value in zip(YEARS, row[len(METADATA_FIELDS):]):
                    numeric = NUMBER_PATTERN.fullmatch(value)
                    if not numeric:
                        markers[value] += 1
                    if numeric and line_code == '1000' and year in COLLECTION_YEARS and not geography_code.endswith('000'):
                        years_with_in_scope_county_numbers[year] += 1
    assert tuple(trailer) == EXPECTED_TRAILER, member_name
    assert set(markers) <= {'(NA)', '(NM)'}, member_name
    return geographies, len(observed_pairs), markers, years_with_in_scope_county_numbers, coded_lines, units


def verify_geographies(archive, defined_lines, all_geographies, all_lines):
    # Use state and DC files to corroborate the all-areas roster and identify county-like codes.
    state_area_codes = set()
    county_area_codes = set()
    county_counts = Counter()
    for jurisdiction in JURISDICTIONS:
        member_name = STATE_MEMBER_FORMAT.format(jurisdiction)
        geographies, _, _, county_numbers, lines, _ = scan_observations(archive, member_name, defined_lines)
        aggregate_codes = [code for code in geographies if code.endswith('000')]
        assert len(aggregate_codes) == 1 and lines == all_lines, member_name
        aggregate_code = aggregate_codes[0]
        assert aggregate_code not in state_area_codes, member_name
        state_area_codes.add(aggregate_code)
        for code, name in geographies.items():
            assert all_geographies[code] == name and code.startswith(aggregate_code[:2]), member_name
            if code != aggregate_code:
                assert code not in county_area_codes
                county_area_codes.add(code)
        county_counts.update(county_numbers)
    assert all_geographies['11001'] == 'District of Columbia, DC'
    assert all_geographies['15901'] == 'Maui + Kalawao, HI*'
    assert all_geographies['09001'] == 'Fairfield, CT'
    return state_area_codes, county_area_codes, county_counts


def main():
    # Report only integrity evidence and coverage metadata from the in-place handoff.
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, default=Path.cwd())
    repository = parser.parse_args().repository.resolve()
    archive_path = repository / 'manual/row_36' / ARCHIVE_NAME
    blob, archive_hash = verify_upload(repository, archive_path)
    with ZipFile(archive_path) as archive:
        member_count, uncompressed_bytes = verify_archive_integrity(archive)
        defined_lines = verify_documents(archive)
        geographies, rows, markers, _, lines, units = scan_observations(archive, ALL_AREAS, defined_lines)
        state_codes, county_codes, counts = verify_geographies(archive, defined_lines, geographies, lines)
        additional_codes = sorted(geographies.keys() - county_codes - state_codes)
        assert all(code.endswith('000') for code in additional_codes)
        report = {
            'checked_at_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
            'upload_commit': UPLOAD_COMMIT,
            'git_blob': blob,
            'sha256': archive_hash,
            'compressed_bytes': archive_path.stat().st_size,
            'members_crc_checked': member_count,
            'uncompressed_bytes_streamed_for_crc': uncompressed_bytes,
            'largest_uncompressed_member_bytes': max(member.file_size for member in archive.infolist()),
            'members_by_extension': Counter(Path(name).suffix for name in archive.namelist()),
            'all_areas_year_columns': [min(YEARS), max(YEARS)],
            'all_areas_year_count': len(YEARS),
            'all_areas_record_count': rows,
            'all_areas_geography_count': len(geographies),
            'all_areas_line_count': len(lines),
            'all_areas_units': sorted(units),
            'all_areas_nonnumeric_cell_counts': markers,
            'state_and_dc_aggregate_count': len(state_codes),
            'county_and_equivalent_code_count_including_historical_and_combined_units': len(county_codes),
            'additional_aggregate_count': len(additional_codes),
            'territory_member_count': sum(
                STATE_MEMBER_FORMAT.format(territory) in archive.namelist()
                for territory in ('AS', 'GU', 'MP', 'PR', 'VI')
            ),
            'county_and_equivalent_codes_with_numeric_total_by_in_scope_year_column': dict(sorted(counts.items())),
            'in_scope_years_without_columns': sorted(set(COLLECTION_YEARS) - set(YEARS)),
            'release_note': EXPECTED_TRAILER[2],
        }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
