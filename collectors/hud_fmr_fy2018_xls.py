"""Reconstruct the FY 2018 HUD base national BIFF8 schedule offline with FreeXL 2.0.0."""
import argparse
from collections import Counter, defaultdict
import csv
import ctypes
import gzip
import io
import json
import math
from pathlib import Path
import re
from struct import pack, unpack

from hud_fmr_archived_workbooks import FIELDS, NOTICE, STATE_CODES, digest, dump, make_dictionary, screen
from hud_fmr_biff_layout import HEIGHT, SHEET, WIDTH, physical_cells, workbook_stream
from read_continuum_workbooks import LIBRARY, read_xls

FILENAME = 'FY18_4050_FMRs.xls'
FREE_XL_VERSION = b'2.0.0'
HEADERS = ('fips2010', 'fmr_0', 'fmr_1', 'fmr_2', 'fmr_3', 'fmr_4', 'state', 'metro_code',
           'areaname', 'county', 'cousub', 'countyname', 'county_town_name', 'pop2010',
           'acs_2017_2', 'state_alpha', 'fmr_type', 'metro', 'fmr_pct_chg', 'fmr_dollar_chg')
RENTS = {f'fmr_{bedrooms}': bedrooms for bedrooms in range(5)}
FIELDS = tuple(field for field in FIELDS if field not in ('xlsx_type', 'formula', 'has_value_node')) + (
    'biff_type', 'biff_format_index', 'biff_value_bits')
TYPED_KEYS = ('worksheet', 'coordinate', 'value_as_published', 'biff_type',
              'style_index', 'biff_format_index', 'biff_value_bits')
LISTING_COUNT, AREA_COUNT = 4769, 2598
ABSENT_ADDRESSES = {'N1467', 'N1804'}
FISCAL_START, FISCAL_END, APPLICABILITY_DATE = '2017-10-01', '2018-09-30', '2017-10-02'
LISTING_PATTERN = re.compile(r'[0-9]{10}\Z')
AREA_PATTERN = re.compile(r'(?:METRO|NCNTY)[A-Z0-9]+\Z')


def encoded_numeric(kind, bits):
    """Decode binary numbers directly as an independent check against FreeXL."""
    payload = bytes.fromhex(bits)
    if kind == 'NUMBER':
        return unpack('<d', payload)[0]
    unsigned = unpack('<I', payload)[0]
    if unsigned & 2:
        value = float(unpack('<i', payload)[0] >> 2)
    else:
        value = unpack('<d', pack('<Q', (unsigned & 0xfffffffc) << 32))[0]
    return value / 100 if unsigned & 1 else value


def load_cells(original, body):
    """Verify all cells against BIFF coordinates, raw numeric encodings, and shared-string identity."""
    library = ctypes.CDLL(LIBRARY)
    library.freexl_version.restype = ctypes.c_char_p
    if library.freexl_version() != FREE_XL_VERSION:
        raise ValueError('Expected pinned FreeXL 2.0.0')
    stream, directory = workbook_stream(body)
    if set(directory) != {'Root Entry', 'Workbook'}:
        raise ValueError('Unexpected OLE directories')
    screen(stream, 'BIFF8 Workbook stream')
    screen(stream.decode('utf-16-le', errors='ignore').encode(), 'BIFF8 Workbook stream UTF-16LE projection')
    physical, counts = physical_cells(stream)
    decoded = read_xls(original)
    if list(decoded) != [SHEET] or len(decoded[SHEET]) != HEIGHT or tuple(decoded[SHEET][0]) != HEADERS:
        raise ValueError('FreeXL disagrees with the BIFF sheet or header layout')
    shared, absent, source_cells = {}, set(), []
    formats = defaultdict(set)
    for row_index, row in enumerate(decoded[SHEET]):
        if len(row) != WIDTH:
            raise ValueError('Unexpected row width')
        for column, value in enumerate(row):
            coordinate = f'{chr(65 + column)}{row_index + 1}'
            record = physical.get((row_index, column))
            if record is None:
                if value is not None:
                    raise ValueError(f'FreeXL yielded a value without a BIFF cell: {coordinate}')
                absent.add(coordinate)
                continue
            kind, style, format_index, bits = record
            formats[HEADERS[column]].add(format_index)
            if kind == 'LABELSST':
                string_index = unpack('<I', bytes.fromhex(bits))[0]
                if not isinstance(value, str) or NOTICE.search(value) or not 0 <= string_index < 14781:
                    raise ValueError(f'Invalid shared string or potential notice at {coordinate}')
                if shared.setdefault(string_index, value) != value:
                    raise ValueError(f'Shared string disagrees at {coordinate}')
                text = value
            else:
                raw_number = encoded_numeric(kind, bits)
                if not isinstance(value, (int, float)) or not math.isfinite(raw_number) or pack('<d', value) != pack('<d', raw_number):
                    raise ValueError(f'FreeXL disagrees with numeric bits at {coordinate}')
                # Numbers are binary; use a lossless decimal, not a display-rounded string.
                text = str(int(value)) if float(value).is_integer() and (value != 0 or math.copysign(1.0, value) > 0) else repr(value)
                if pack('<d', float(text)) != pack('<d', raw_number):
                    raise ValueError(f'Numeric decimal round trip failed at {coordinate}')
            source_cells.append((SHEET, coordinate, text, kind, str(style), str(format_index), bits))
    if len(shared) != 14781 or absent != ABSENT_ADDRESSES or len(source_cells) != WIDTH * HEIGHT - len(absent):
        raise ValueError('Incomplete BIFF reconstruction or unexpected missing coordinates')
    return decoded[SHEET], source_cells, counts, {field: sorted(values) for field, values in formats.items()}


def validate_geography(rows):
    """Verify listing identity and all five rent values at the published geography."""
    areas, listings, states = {}, set(), set()
    for row in rows[1:]:
        listing, area, state = row[0], row[7], row[15]
        if not LISTING_PATTERN.fullmatch(listing) or not AREA_PATTERN.fullmatch(area) or listing in listings:
            raise ValueError(f'Unexpected native identifier: {listing}, {area}')
        if (int(listing[:2]), int(listing[2:5]), listing[5:]) != (row[6], row[9], row[10]):
            raise ValueError(f'Native components disagree: {listing}')
        schedule = tuple(row[1:6])
        if any(not isinstance(rent, (int, float)) or rent <= 0 or int(rent) != rent for rent in schedule):
            raise ValueError(f'Invalid rent, blank, or suppression marker: {listing}')
        if areas.setdefault(area, schedule) != schedule:
            raise ValueError(f'Workbook reports conflicting rents in {area}')
        listings.add(listing)
        states.add(state)
    if len(listings) != LISTING_COUNT or len(areas) != AREA_COUNT or states != STATE_CODES:
        raise ValueError('National schedule coverage check failed')
    return states


def make_table(originals, output):
    """Build the long cell table and prove every populated BIFF coordinate round trips."""
    original = originals / FILENAME
    sidecar = json.loads(original.with_name(FILENAME + '.sidecar.json').read_bytes())
    body = original.read_bytes()
    checksum = digest(body)
    if (checksum, len(body), FILENAME) != (sidecar['sha256'], sidecar['file_bytes'], sidecar['file_name']):
        raise ValueError('Original and sidecar disagree')
    if (sidecar['coverage_start'], sidecar['coverage_end'], sidecar['base_schedule_applicability_date']) != (FISCAL_START, FISCAL_END, APPLICABILITY_DATE):
        raise ValueError('FY 2018 date metadata disagrees with selector and official notice')
    screen(body, FILENAME)
    rows, source_cells, record_counts, formats = load_cells(original, body)
    states = validate_geography(rows)
    table = output / 'fy2018-schedule-cells.csv.gz'
    rents = Counter()
    with table.open('wb') as raw:
        with gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding='utf-8', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator='\n')
                writer.writeheader()
                for cell in source_cells:
                    coordinate = cell[1]
                    row = int(coordinate[1:]) - 1
                    field = HEADERS[ord(coordinate[0]) - 65]
                    entry = dict(zip(TYPED_KEYS, cell, strict=True))
                    listing, area, geo_type, code, start, end = '', '', '', '', '', ''
                    if row == 0:
                        role = 'header'
                    else:
                        listing, area = rows[row][0], rows[row][7]
                        if field in RENTS:
                            role, geo_type, code = 'rent', 'hud_rent_area', area
                            start, end = FISCAL_START, FISCAL_END
                            rents[field] += 1
                        else:
                            role, geo_type, code = 'listing_attribute', 'hud_geographic_listing', listing
                    entry.update(geo_type=geo_type, geo_code=code, geo_vintage='', period_start=start,
                                 period_end=end, variable=field, source_field=field, cell_role=role,
                                 value=cell[2] if cell[3] != 'LABELSST' else '', value_flag='observed',
                                 source_release=sidecar['release'], source_sha256=checksum,
                                 source_listing_code=listing, hud_rent_area_code=area)
                    writer.writerow(entry)
    with gzip.open(table, 'rt', encoding='utf-8', newline='') as stream:
        reconstructed = list(csv.DictReader(stream))
    if [tuple(entry[key] for key in TYPED_KEYS) for entry in reconstructed] != source_cells or rents != dict.fromkeys(RENTS, LISTING_COUNT):
        raise ValueError('Lossless long-form reconstruction failed')
    for entry in reconstructed:
        if entry['cell_role'] == 'header':
            continue
        source_row = rows[int(entry['coordinate'][1:]) - 1]
        if (entry['source_listing_code'], entry['hud_rent_area_code']) != (source_row[0], source_row[7]):
            raise ValueError('Long-form geographic provenance mismatch')
        expected_geo = source_row[7] if entry['cell_role'] == 'rent' else source_row[0]
        if entry['geo_code'] != expected_geo:
            raise ValueError('Long-form geography mismatch')
    with gzip.open(table, 'rb') as stream:
        screen(stream.read(), table.name)
    dictionary = make_dictionary(2018, SHEET, {SHEET: HEADERS}, {}, RENTS)
    dictionary['variables']['cousub']['unit'] = 'Identifier; literal native text'
    dictionary['variables']['fmr_pct_chg']['note'] = 'Publisher-supplied fractional numeric value. The cell uses the General display format. Not recalculated.'
    dictionary['variables']['fmr_dollar_chg']['note'] = 'Publisher-supplied native value. Not recalculated.'
    dictionary.update(biff_value_bits='Stored value payload. LABELSST holds the original shared-string index; NUMBER holds the IEEE-754 bytes; RK and MULRK hold RK bytes.',
                      period_fields='Rent only. Fiscal bounds denote the named schedule, not implementation dates. The base applicability date is October 2, 2017, subject to area exceptions.',
                      style_fields='The native BIFF XF index and number-format index are retained. Binary numeric values are losslessly decoded without display rounding.')
    issues = dict(fiscal_year=2018, workbook_bytes=len(body), workbook_sha256=checksum,
                  derived_table_sha256=digest(table.read_bytes()), source_release=sidecar['release'],
                  all_physical_cells_reconstructed=len(source_cells), listing_rows=LISTING_COUNT,
                  distinct_native_listing_codes=LISTING_COUNT, distinct_hud_rent_area_codes=AREA_COUNT,
                  state_and_territory_codes=sorted(states), rent_cells_per_field=dict(rents), flags={'observed': len(source_cells)},
                  rent_unit='Gross US dollars per month', rent_blanks_or_suppression_markers=0,
                  absent_pop2010_coordinates=sorted(ABSENT_ADDRESSES), biff_cell_record_counts=record_counts,
                  workbook_format='CFB v3 / BIFF8', defined_name=SHEET, formats_by_source_field=formats,
                  period_start=FISCAL_START, period_end=FISCAL_END, base_schedule_applicability_date=APPLICABILITY_DATE,
                  period_note='Standard fiscal-year bounds are distinct from the base applicability date and do not establish local effective dates.',
                  credential_screen='Passed on original CFB, Workbook stream, UTF-16LE projection and decompressed derived table',
                  reconstruction='Complete coordinate/type/decoded value/style/raw payload check; raw number decoding independently matches FreeXL; original CFB retained.')
    dump(output / 'fy2018-schedule-dictionary.json', dictionary)
    dump(output / 'fy2018-schedule-issues.json', issues)
    return issues


def main():
    """Regenerate the checked FY 2018 outputs into an explicit output path."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--originals', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    arguments = parser.parse_args()
    arguments.output.mkdir(parents=True, exist_ok=True)
    result = make_table(arguments.originals, arguments.output)
    print(result['all_physical_cells_reconstructed'], result['listing_rows'], sum(result['rent_cells_per_field'].values()))


if __name__ == '__main__':
    main()
