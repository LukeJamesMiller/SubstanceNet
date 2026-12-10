"""Reconstruct recovered HUD Fair Market Rent workbooks offline."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
from zipfile import ZipFile
from xml.etree import ElementTree as ET

XML_REL = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
MAX_EXPANDED = 128 * 1024 * 1024
TEXT_ID = re.compile(r'[0-9]{10}\Z')
NOTICE = re.compile(r'\b(?:copyright|redistribution|license|licence|noncommercial|all rights reserved|suppressed|suppression)\b', re.I)


def rich_text(element):
    """Decode shared or inline text, retaining spaces and excluding phonetic annotations."""
    fragments = []
    for child in element:
        if child.tag.endswith('}t'):
            fragments.append(child.text or '')
        elif child.tag.endswith('}r'):
            fragments.append(child.findtext('{*}t', default=''))
    return ''.join(fragments)


def decoded_cell(cell, strings):
    """Keep typed text, cached formula text, lexical numerics and explicit empty cells distinct."""
    cell_type = cell.get('t', 'n')
    value_node = cell.find('{*}v')
    original = '' if value_node is None else value_node.text or ''
    if cell_type == 's':
        original = strings[int(original)]
    elif cell_type == 'inlineStr':
        original = rich_text(cell.find('{*}is'))
    return (original, cell_type, cell.get('s', ''), cell.findtext('{*}f', default=''),
            'yes' if value_node is not None else 'no')


def stages(archive):
    """Read workbook relationships and all physical worksheet cells in workbook order."""
    workbook = ET.fromstring(archive.read('xl/workbook.xml'))
    relations = ET.fromstring(archive.read('xl/_rels/workbook.xml.rels'))
    targets = {link.attrib['Id']: link.attrib['Target'] for link in relations}
    shared = []
    if 'xl/sharedStrings.xml' in archive.namelist():
        shared = [rich_text(item) for item in ET.fromstring(archive.read('xl/sharedStrings.xml'))]
    for sheet in workbook.findall('.//{*}sheet'):
        target = targets[sheet.attrib[XML_REL + 'id']]
        path = target.lstrip('/') if target.startswith('/') else str(PurePosixPath('xl') / target)
        tree = ET.fromstring(archive.read(path))
        rows = {}
        for row in tree.findall('.//{*}sheetData/{*}row'):
            number = int(row.attrib['r'])
            if number in rows:
                raise ValueError('Duplicate worksheet row')
            cells = {}
            for cell in row.findall('{*}c'):
                address = cell.attrib['r']
                if address in cells or not re.fullmatch(rf'[A-Z]+{number}', address):
                    raise ValueError('Duplicate or malformed worksheet coordinate')
                cells[address] = decoded_cell(cell, shared)
            rows[number] = cells
        yield sheet.attrib['name'], rows


EDITIONS = {
    2017: ('FY2017_4050_FMR.xlsx', 'EXCEL_DATA', 4769, 2598, 100164,
           'fips2010', 'Metro_code', 'state_alpha'),
    2019: ('FY19_4050_FMRs.xlsx', 'fmr19_info', 4767, 2597, 95360,
           'fips2010', 'metro_code', 'state_alpha'),
    2020: ('FY20_4050_FMRs.xlsx', 'FMR20_INFO', 4766, 2597, 95340,
           'fips2010', 'metro_code', 'state_alpha'),
    2021: ('FY21_FMRs_cbo.xlsx', 'FMR21_INFO', 4766, 2597, 95340,
           'fips2010', 'metro_code', 'state_alpha'),
    2022: ('FY22_FMRs.xlsx', 'FY22_FMRs', 4765, 2601, 66724,
           'fips2010', 'metro_code', 'state_alpha'),
    2023: ('FY23_FMRs.xlsx', 'FY23_FMRs', 4764, 2602, 66710,
           'fips', 'hud_area_code', 'state_alpha'),
    2024: ('FY24_FMRs.xlsx', 'FY24_FMRs', 4764, 2602, 66742,
           'fips', 'hud_area_code', 'stusps'),
    2025: ('FY25_FMRs.xlsx', 'FY25_FMRs', 4764, 2601, 66740,
           'fips', 'hud_area_code', 'stusps'),
    2026: ('FY26_FMRs.xlsx', 'FY26_FMRs', 4764, 2622, 66740,
           'fips', 'hud_area_code', 'stusps'),
}
SPECIAL_AREA_CODES = {2023: frozenset(('NCTNY02063N02063', 'NCTNY02066N02066'))}
STATE_CODES = set(('AK AL AR AS AZ CA CO CT DC DE FL GA GU HI IA ID IL IN KS KY LA MA MD ME MI MN '
                   'MO MP MS MT NC ND NE NH NJ NM NV NY OH OK OR PA PR RI SC SD TN TX UT VA VI VT WA WI WV WY').split())
FIELDS = ('geo_type', 'geo_code', 'geo_vintage', 'period_start', 'period_end', 'variable',
          'value_as_published', 'value', 'value_flag', 'source_release', 'source_sha256',
          'worksheet', 'coordinate', 'source_field', 'source_listing_code', 'hud_rent_area_code',
          'xlsx_type', 'style_index', 'formula', 'has_value_node', 'cell_role')
RECONSTRUCTION = ('worksheet', 'coordinate', 'value_as_published', 'xlsx_type',
                  'style_index', 'formula', 'has_value_node')
TOKEN_PATTERNS = (
    rb'\b(?:sk|pk)\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{8,}',
    rb'\b(?:ghp_|gho_|github_pat_|AIza|AKIA)[A-Za-z0-9_-]{16,}',
    rb'(?:X-Amz-Signature|X-Goog-Signature)=[0-9a-fA-F]{16,}',
)
SECRET_NAME = re.compile(r'(TOKEN|API_?KEY|PASSWORD|SECRET)', re.I)
GEOGRAPHY = {
    2017: 'fips2010 is the workbook listing field; 2010 is its labeled identifier vintage, not the HUD rent-area vintage.',
    2019: 'fips2010 is the workbook listing field. Its label does not date the HUD metro definitions.',
    2020: 'fips2010 is the workbook listing field. Its label does not date the HUD metro definitions.',
    2021: 'fips2010 is the workbook listing field. Its label does not date the HUD metro definitions.',
    2022: 'fips2010 is the workbook listing field. Its label does not date the HUD metro definitions.',
    2023: 'The composite fips field has no stated vintage in the workbook; it is not the HUD rent-area code.',
    2024: 'Composite listing uses state, county and county subdivision. No single definition year is specified by its field description.',
    2025: 'Composite listing uses state, county and county subdivision. The workbook does not identify one definition year for the listing and rent-area fields.',
    2026: 'Composite listing uses state, county and county subdivision. The notice discusses revised metro definitions and Connecticut planning regions. A single year is not assigned to both identifiers.',
}


def digest(data):
    """Hash the exact supplied bytes."""
    return hashlib.sha256(data).hexdigest()


def screen(data, label):
    """Check patterns and present credential-like environment values without exposing matches."""
    count = sum(len(re.findall(pattern, data)) for pattern in TOKEN_PATTERNS)
    for name, value in os.environ.items():
        if SECRET_NAME.search(name) and len(value) >= 12 and value.encode() in data:
            count += 1
    if count:
        raise ValueError(f'{label}: credential screening found {count} hits; matches not emitted')


def dump(path, document):
    """Write deterministic UTF-8 JSON."""
    path.write_text(json.dumps(document, indent=2, ensure_ascii=False, sort_keys=True) + '\n', encoding='utf-8')


def make_table(year, originals, output):
    """Write and reconstruct the typed physical cells of one original workbook."""
    filename, data_sheet, expected_rows, expected_areas, expected_cells, listing_field, area_field, state_field = EDITIONS[year]
    metadata = json.loads((originals / (filename + '.sidecar.json')).read_bytes())
    body = (originals / filename).read_bytes()
    checksum = digest(body)
    if (checksum, len(body), filename) != (metadata['sha256'], metadata['file_bytes'], metadata['file_name']):
        raise ValueError(f'Original does not match sidecar: {filename}')
    screen(body, filename)
    rent_fields = {f'fmr{bedrooms}' if year == 2017 else f'fmr_{bedrooms}': bedrooms for bedrooms in range(5)}
    table = output / f'fy{year}-schedule-cells.csv.gz'
    descriptions = {}
    headers_by_sheet = {}
    nonworksheet_hits = []
    source_cells = []
    flags = Counter()
    state_codes, listing_codes, rent_areas = set(), set(), set()
    by_bedroom = Counter()
    schedule_rows = 0
    config = dict(workbook_sha256=checksum, source_release=metadata['release'])
    with ZipFile(io.BytesIO(body)) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or sum(item.file_size for item in archive.infolist()) > MAX_EXPANDED:
            raise ValueError(f'Unexpected ZIP layout: {filename}')
        if archive.testzip() is not None:
            raise ValueError(f'ZIP CRC check failed: {filename}')
        for name in names:
            member = archive.read(name)
            screen(member, f'{filename}:{name}')
            if not name.startswith('xl/worksheets/') and name != 'xl/sharedStrings.xml':
                if NOTICE.search(member.decode('utf-8', errors='replace')):
                    nonworksheet_hits.append(name)
        with table.open('wb') as raw:
            with gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as compressed:
                with io.TextIOWrapper(compressed, encoding='utf-8', newline='') as stream:
                    writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator='\n')
                    writer.writeheader()
                    for sheet, rows in stages(archive):
                        is_schedule = sheet == data_sheet
                        if not is_schedule and sheet != 'Field_Descriptions':
                            raise ValueError(f'Unexpected worksheet: {sheet}')
                        headers = {coordinate.rstrip('0123456789'): record[0] for coordinate, record in rows[1].items()}
                        header_columns = {label: column for column, label in headers.items()}
                        if len(header_columns) != len(headers) or '' in header_columns:
                            raise ValueError(f'Invalid headers: {sheet}')
                        headers_by_sheet[sheet] = list(headers.values())
                        for row_number, cells in rows.items():
                            listing, area = '', ''
                            if is_schedule and row_number != 1:
                                schedule_rows += 1
                                listing_record = cells[header_columns[listing_field] + str(row_number)]
                                listing = listing_record[0]
                                area = cells[header_columns[area_field] + str(row_number)][0]
                                if not TEXT_ID.fullmatch(listing) or listing_record[1] not in ('s', 'inlineStr'):
                                    raise ValueError(f'Invalid listing identifier: {sheet}:{row_number}')
                                if not re.fullmatch(r'(?:METRO|NCNTY)[A-Z0-9]+', area) and area not in SPECIAL_AREA_CODES.get(year, ()):
                                    raise ValueError(f'Invalid rent-area identifier: {sheet}:{row_number}')
                                listing_codes.add(listing)
                                rent_areas.add(area)
                                state_codes.add(cells[header_columns[state_field] + str(row_number)][0])
                            elif not is_schedule and row_number != 1:
                                descriptions[cells[f'A{row_number}'][0]] = cells[f'B{row_number}'][0]
                            for coordinate, record in cells.items():
                                original, cell_type, style, formula, has_value = record
                                source_field = headers[coordinate.rstrip('0123456789')]
                                variable = source_field if is_schedule else 'field_descriptions_' + source_field
                                populated = has_value == 'yes' or cell_type == 'inlineStr'
                                if formula or NOTICE.search(original):
                                    raise ValueError(f'Formula or notice/suppression keyword requires review: {sheet}:{coordinate}')
                                geo_type, code, vintage, period_start, period_end = '', '', '', '', ''
                                if row_number == 1:
                                    role = 'header'
                                elif not is_schedule:
                                    role = 'field_description'
                                elif source_field in rent_fields:
                                    if cell_type != 'n' or not re.fullmatch(r'[0-9]+', original):
                                        raise ValueError(f'Unexpected rent value or marker: {sheet}:{coordinate}')
                                    role = 'rent'
                                    by_bedroom[source_field] += 1
                                    geo_type, code = 'hud_rent_area', area
                                    period_start, period_end = metadata['coverage_start'], metadata['coverage_end']
                                else:
                                    role = 'listing_attribute'
                                    geo_type, code = 'hud_geographic_listing', listing
                                flag = 'observed' if populated else 'missing_in_source'
                                flags[flag] += 1
                                source_cells.append((sheet, coordinate, *record))
                                writer.writerow(dict(geo_type=geo_type, geo_code=code, geo_vintage=vintage,
                                                     period_start=period_start, period_end=period_end, variable=variable,
                                                     value_as_published=original,
                                                     value=original if cell_type == 'n' and populated else '', value_flag=flag,
                                                     source_release=config['source_release'], source_sha256=checksum,
                                                     worksheet=sheet, coordinate=coordinate, source_field=source_field,
                                                     source_listing_code=listing, hud_rent_area_code=area,
                                                     xlsx_type=cell_type, style_index=style, formula=formula,
                                                     has_value_node=has_value, cell_role=role))
    if nonworksheet_hits:
        raise ValueError(f'{filename}: potential non-worksheet notices: {nonworksheet_hits}')
    with gzip.open(table, 'rt', encoding='utf-8', newline='') as stream:
        parsed = list(csv.DictReader(stream))
    reconstructed = [tuple(row[key] for key in RECONSTRUCTION) for row in parsed]
    if reconstructed != source_cells or len(reconstructed) != expected_cells:
        raise ValueError(f'Failed exact cell reconstruction: {filename}')
    if (schedule_rows != expected_rows or len(rent_areas) != expected_areas or state_codes != STATE_CODES
            or by_bedroom != dict.fromkeys(rent_fields, expected_rows)):
        raise ValueError(f'Failed national scope or bedroom coverage check: {filename}')
    if any(row['geo_type'] == 'hud_rent_area' and row['geo_code'] != row['hud_rent_area_code'] for row in parsed):
        raise ValueError(f'Rent-area identity failed: {filename}')
    if any(row['geo_type'] == 'hud_geographic_listing' and row['geo_code'] != row['source_listing_code'] for row in parsed):
        raise ValueError(f'Listing identity failed: {filename}')
    with gzip.open(table, 'rb') as stream:
        screen(stream.read(), table.name)
    dictionary = make_dictionary(year, data_sheet, headers_by_sheet, descriptions, rent_fields)
    if {row['variable'] for row in parsed} - set(dictionary['variables']):
        raise ValueError(f'Missing variable documentation: {filename}')
    issues = dict(**config, fiscal_year=year, workbook_bytes=len(body), derived_table_sha256=digest(table.read_bytes()),
                  all_physical_cells_reconstructed=len(reconstructed), listing_rows=schedule_rows,
                  distinct_native_listing_codes=len(listing_codes), distinct_hud_rent_area_codes=len(rent_areas),
                  state_and_territory_codes=sorted(state_codes), rent_cells_per_field=dict(by_bedroom),
                  flags=dict(flags), rent_blanks_or_suppression_markers=0, notice_keyword_matches=0,
                  identifier_note=GEOGRAPHY[year], county_crosswalk_check='Not applicable: no county geography is assigned.',
                  period_start=metadata['coverage_start'], period_end=metadata['coverage_end'],
                  period_note='Standard federal fiscal-year schedule, not a month-expanded series or proof of local effective dates.',
                  rent_unit='Gross US dollars per month', credential_screen='Passed on compressed originals, XLSX members and decompressed analytical table')
    dump(output / f'fy{year}-schedule-dictionary.json', dictionary)
    dump(output / f'fy{year}-schedule-issues.json', issues)
    return issues


def make_dictionary(year, schedule, headers_by_sheet, descriptions, rent_fields):
    """Document workbook fields with verbatim descriptions where available."""
    aliases = {'countyname': 'County_Name', 'hud_area_name': 'HUD_Area_Name'}
    unmapped = dict(descriptions)
    variables = {}
    for label in headers_by_sheet[schedule]:
        described_as = aliases.get(label, label)
        definition = unmapped.pop(described_as, None)
        bedrooms = rent_fields.get(label)
        note = 'Source header retained verbatim.'
        unit = 'Not specified'
        if definition is None:
            note += ' No workbook field description is present.'
        elif described_as != label:
            note += f' Field_Descriptions uses {described_as}.'
        if bedrooms is not None:
            unit = 'Gross US dollars per month'
            note += f' HUD Fair Market Rent for {bedrooms} bedrooms.'
        elif label.startswith('pop'):
            unit = 'Persons'
        elif label in {'fips', 'fips2010', 'fips2000', 'hud_area_code', 'Metro_code', 'metro_code', 'state', 'State', 'county', 'CouSub'}:
            unit = 'Identifier; use literal value_as_published'
        variables[label] = {'source_name': label, 'source_definition': definition, 'unit': unit, 'note': note}
    for label in headers_by_sheet.get('Field_Descriptions', []):
        variables['field_descriptions_' + label] = {'source_name': label, 'source_definition': None, 'unit': 'Text',
                                                   'note': 'Literal cell from the publisher Field_Descriptions sheet.'}
    return dict(fiscal_year=year, data_worksheet=schedule, variables=variables,
                verbatim_workbook_descriptions=descriptions, dictionary_entries_without_data_columns=unmapped,
                representation='Each physical cell appears once. Missing coordinates are not manufactured. Header and dictionary rows are metadata.',
                period_fields='Rent only: standard schedule period, not local implementation. Ancillary and metadata cells do not inherit rent observation dates.',
                geography_fields='Rent geo_code is the native HUD rent area. Listing attributes use the native listing identifier. Both identifiers remain on all schedule data cells. Blank vintage means not established.')


def main():
    """Regenerate derived tables in an explicitly supplied local output directory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--originals', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--year', action='append', type=int, choices=sorted(EDITIONS), help='Select an edition. Repeat for multiple editions.')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for year in args.year or EDITIONS:
        issues = make_table(year, args.originals, args.output)
        print(year, issues['all_physical_cells_reconstructed'], issues['listing_rows'], sum(issues['rent_cells_per_field'].values()))


if __name__ == '__main__':
    main()
