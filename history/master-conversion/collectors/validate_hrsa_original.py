#!/usr/bin/env python3
"""Validate a whole HRSA site inventory without rewriting any publisher values."""
import argparse
import base64
from collections import Counter
import csv
from datetime import date, datetime, timedelta
import hashlib
import io
import json
from pathlib import Path
import re
import xml.etree.ElementTree as XML
from zipfile import ZipFile

MAIN = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
COLUMNS = {
    'center_type': 'Health Center Type',
    'site_id': 'BPHC Assigned Number',
    'state': 'Site State Abbreviation',
    'county': 'State and County Federal Information Processing Standard Code',
    'date': 'Data Warehouse Record Create Date',
    'setting': 'Health Center Service Delivery Site Location Setting Description',
    'address': 'Site Address',
    'zip': 'Site Postal Code',
}
START_DATE = date(2017, 1, 1)
END_DATE = date(2025, 12, 31)
DATE_FORMATS = ('%m/%d/%Y', '%Y-%m-%d', '%m/%d/%Y %H:%M:%S', '%m/%d/%Y %I:%M:%S %p')
REQUIRED_US_AREAS = set(('AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA '
                        'MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN '
                        'TX UT VT VA WA WV WI WY').split())


def require(condition, message):
    """Fail explicitly even when Python assertions are disabled."""
    if not condition:
        raise ValueError(message)


def xml_rows(body, sheet_number=1, interpret_date=True):
    """Read one worksheet; interpret styled refresh dates only for coverage profiling."""
    with ZipFile(io.BytesIO(body)) as workbook:
        require(workbook.testzip() is None, 'Invalid XLSX CRC')
        sheet_names = XML.fromstring(workbook.read('xl/workbook.xml')).find(MAIN + 'sheets')
        require(sheet_names is not None and len(sheet_names) >= 1, 'No workbook sheets')
        shared_strings = []
        if 'xl/sharedStrings.xml' in workbook.namelist():
            for item in XML.fromstring(workbook.read('xl/sharedStrings.xml')):
                shared_strings.append(''.join(node.text or '' for node in item.iter(MAIN + 't')))
        require(sheet_number in (1, 2), 'Unexpected worksheet number')
        sheet = XML.fromstring(workbook.read(f'xl/worksheets/sheet{sheet_number}.xml'))
        workbook_properties = XML.fromstring(workbook.read('xl/workbook.xml')).find(MAIN + 'workbookPr')
        epoch = date(1899, 12, 30)
        if workbook_properties is not None and workbook_properties.get('date1904') in ('1', 'true'):
            epoch = date(1904, 1, 1)
        date_styles = set()
        if 'xl/styles.xml' in workbook.namelist():
            styles = XML.fromstring(workbook.read('xl/styles.xml'))
            custom_formats = {}
            for style in styles.findall(MAIN + 'numFmts/' + MAIN + 'numFmt'):
                custom_formats[style.attrib['numFmtId']] = style.get('formatCode', '').casefold()
            for index, style in enumerate(styles.findall(MAIN + 'cellXfs/' + MAIN + 'xf')):
                format_id = style.get('numFmtId')
                if format_id == '14' or custom_formats.get(format_id) in ('mm/dd/yyyy', 'yyyy-mm-dd'):
                    date_styles.add(str(index))
    data = sheet.find(MAIN + 'sheetData')
    require(data is not None and len(data) > 1, 'Empty workbook')
    column_order = []
    for cell in data[0]:
        column_order.append(re.sub(r'\d+$', '', cell.attrib['r']))
    date_column = None
    for row in data:
        cells = {}
        for cell in row:
            column = re.sub(r'\d+$', '', cell.attrib['r'])
            value = cell.findtext(MAIN + 'v', '')
            if cell.get('t') == 's':
                value = shared_strings[int(value)]
            elif cell.get('t') == 'inlineStr':
                value = ''.join(node.text or '' for node in cell.iter(MAIN + 't'))
            require(cell.find(MAIN + 'f') is None, 'Unexpected formula cell')
            if interpret_date and date_column == column and cell.get('s') in date_styles and value.isdecimal():
                value = (epoch + timedelta(days=int(value))).isoformat()
            if row is data[0] and value == COLUMNS['date']:
                date_column = column
            require(column not in cells, 'Duplicate workbook column')
            cells[column] = value
        require(set(cells).issubset(column_order), 'Worksheet contains a cell outside header columns')
        yield [cells.get(column, '') for column in column_order]


def csv_rows(body):
    """Parse the publisher CSV with quoted line endings handled as data."""
    source = io.TextIOWrapper(io.BytesIO(body), encoding='utf-8-sig', newline='')
    yield from csv.reader(source, strict=True)


def read_date(label):
    """Interpret recognized date labels only for reporting coverage."""
    for date_format in DATE_FORMATS:
        try:
            return datetime.strptime(label, date_format).date()
        except ValueError:
            continue
    raise ValueError('Unrecognized warehouse refresh date label')


def validate_original(path, file_format, expected_bytes=None, expected_sha1=None, capture=None):
    """Verify type, integrity, dimensions, completeness signals and temporal scope."""
    body = path.read_bytes()
    require(body, 'No original bytes')
    if expected_bytes is not None:
        require(len(body) == expected_bytes, 'File does not match original Content-Length')
    sha1_base32 = base64.b32encode(hashlib.sha1(body, usedforsecurity=False).digest()).decode('ascii')
    if expected_sha1:
        require(sha1_base32 == expected_sha1, 'File does not match CDX payload digest')
    if file_format == 'xlsx':
        require(body.startswith(b'PK\x03\x04'), 'Response is not an XLSX body')
        rows = xml_rows(body)
    else:
        rows = csv_rows(body)
    header = next(rows)
    require(len(header) == len(set(header)), 'Duplicate column header')
    require(set(COLUMNS.values()).issubset(header), 'Expected facility columns missing: check schema')
    # The November 2025 CSV header alone ends in a comma after the refresh date.
    # Check every data row against the named columns. Never pad or rewrite a row.
    header_delimiter = file_format == 'csv' and header[-2:] == [COLUMNS['date'], '']
    data_width = len(header) - int(header_delimiter)
    positions = {role: header.index(title) for role, title in COLUMNS.items()}
    ids = Counter()
    states = Counter()
    center_types = Counter()
    snapshots = Counter()
    county_widths = Counter()
    shelters = Counter()
    for row in rows:
        require(len(row) == data_width, 'Record is not the same width as its header')
        ids[row[positions['site_id']]] += 1
        states[row[positions['state']]] += 1
        center_types[row[positions['center_type']]] += 1
        snapshots[row[positions['date']]] += 1
        county_widths[len(row[positions['county']])] += 1
        if 'domestic violence shelter' in row[positions['setting']].casefold():
            shelters['rows'] += 1
            if not row[positions['address']]:
                shelters['blank_site_address'] += 1
            if not row[positions['zip']]:
                shelters['blank_site_zip'] += 1
    require(ids and '' not in ids and max(ids.values()) == 1, 'Blank or duplicate site identifier')
    require(len(snapshots) == 1 and '' not in snapshots, 'No single internal refresh date')
    require(REQUIRED_US_AREAS.issubset(states), 'Snapshot does not cover all states and DC')
    require(any('look-alike' in label.casefold() for label in center_types), 'No look-alike type')
    require(any('look-alike' not in label.casefold() and label for label in center_types), 'No grantee type')
    internal_date = read_date(next(iter(snapshots)))
    if capture:
        captured_at = datetime.strptime(capture, '%Y%m%d%H%M%S')
        require(internal_date <= captured_at.date(), 'Internal refresh is later than capture date')
        require(internal_date <= END_DATE, 'Internal observation date is outside the collection end date')
    classification = 'in scope' if START_DATE <= internal_date <= END_DATE else 'out of period'
    if internal_date < START_DATE:
        classification = 'candidate predecessor only; latest release unverified'
    return {'file': str(path), 'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest(),
            'sha1_base32': sha1_base32, 'verified_cdx_payload_digest': bool(expected_sha1),
            'rows': ids.total(), 'columns': data_width, 'header_cells': len(header), 'header_only_terminal_delimiter': header_delimiter, 'distinct_nonblank_site_ids': len(ids),
            'states': dict(sorted(states.items())), 'center_types': dict(sorted(center_types.items())),
            'internal_refresh_labels_interpreted_for_check': dict(snapshots), 'internal_refresh_date': internal_date.isoformat(),
            'capture_timestamp_utc': capture, 'scope': classification,
            'county_code_widths_no_recode': dict(sorted(county_widths.items())),
            'shelter_suppression_diagnostics': dict(shelters)}


def main():
    """Verify a local file and print diagnostics without moving or changing it."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path)
    parser.add_argument('format', choices=('csv', 'xlsx'))
    parser.add_argument('--expected-bytes', type=int)
    parser.add_argument('--cdx-sha1')
    parser.add_argument('--capture')
    args = parser.parse_args()
    result = validate_original(args.path, args.format, args.expected_bytes, args.cdx_sha1, args.capture)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
