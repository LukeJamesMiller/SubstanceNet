"""Check each original XLSX and calculate separate descriptive counts without rewriting it."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

from test_workbooks import FILES, LIMIT, ROOT, check_robots, screen_body

NS = {'sheet': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
EXPECTED_HEADERS = ('State', 'County', 'HPSA Discipline', 'HPSA Type', 'HPSA Name')
EXPECTED = {
    'primary-care': ('D_BCD_HPSA_H1_FederalRegister', 'Primary Care', 7687),
    'mental-health': ('F_BCD_HPSA_H7_FederalRegister', 'Mental Health', 7690),
}
EXPECTED_TYPES = {'     Facility', '     Geographic Area', '     Population Group'}
EXPECTED_STATES = set('AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY'.split())
NOTICE = ROOT / 'ODbL-NOTICE.md'
LICENSE_TEXT = ROOT.parents[1] / 'row_09/evidence/odc-plain.txt'
LICENSE_RECEIPT = Path(str(LICENSE_TEXT) + '.json')
SHEET_COLUMNS = 'ABCDE'


def read_rows(archive):
    """Decode shared strings and verify that data cells keep their five positions."""
    strings_root = ElementTree.fromstring(archive.read('xl/sharedStrings.xml'))
    strings = []
    for shared_string in strings_root:
        parts = shared_string.findall('.//sheet:t', NS)
        strings.append(''.join(part.text or '' for part in parts))
    worksheet = ElementTree.fromstring(archive.read('xl/worksheets/sheet1.xml'))
    rows = []
    for index, source_row in enumerate(worksheet.findall('./sheet:sheetData/sheet:row', NS), start=1):
        assert source_row.get('r') == str(index)
        cells = source_row.findall('sheet:c', NS)
        references = tuple(cell.get('r') for cell in cells)
        assert references == tuple(f'{column}{index}' for column in SHEET_COLUMNS)
        values = []
        for cell in cells:
            assert cell.get('t') == 's'
            assert cell.find('sheet:f', NS) is None
            raw_value = cell.findtext('sheet:v', namespaces=NS)
            assert raw_value is not None
            string_index = int(raw_value)
            assert 0 <= string_index < len(strings)
            values.append(strings[string_index])
        rows.append(tuple(values))
    return rows


def validate_one(label, address):
    """Check provenance, archive integrity, sheet shape, discipline and observed labels."""
    receipt = json.loads((ROOT / f'{label}-receipt.json').read_bytes())
    assert receipt['address'] == address and receipt['status'] == 200 and receipt['utc']
    assert receipt['Content-Type'] == 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    assert receipt['robots_sha256'] == check_robots(address)['sha256']
    raw = (ROOT / receipt['body_path']).read_bytes()
    assert 0 < len(raw) <= LIMIT
    assert len(raw) == receipt['bytes'] == int(receipt['Content-Length'])
    assert sha256(raw).hexdigest() == receipt['sha256']
    assert screen_body(raw) == receipt['credential_indicator_count'] == 0
    sheet_name, discipline, count = EXPECTED[label]
    with ZipFile(ROOT / receipt['body_path']) as archive:
        assert archive.testzip() is None
        assert 'vbaProject' not in ' '.join(archive.namelist())
        workbook = ElementTree.fromstring(archive.read('xl/workbook.xml'))
        assert [node.get('name') for node in workbook.findall('./sheet:sheets/sheet:sheet', NS)] == [sheet_name]
        table = ElementTree.fromstring(archive.read('xl/tables/table1.xml'))
        assert table.get('ref') == f'A1:E{count + 1}'
        headers, *data = read_rows(archive)
    assert headers == EXPECTED_HEADERS
    assert len(data) == count
    assert {row[2] for row in data} == {discipline}
    designation_types = Counter(row[3] for row in data)
    assert set(designation_types) == EXPECTED_TYPES
    jurisdictions = {row[0] for row in data}
    assert EXPECTED_STATES | {'DC'} <= jurisdictions
    print(f'{label}: receipt, SHA-256, size, robots, credential screening, ZIP integrity and sheet checks passed.')
    print(json.dumps({
        'sheet': sheet_name,
        'columns': headers,
        'rows_excluding_header': len(data),
        'discipline': discipline,
        'designation_type_counts_as_published': dict(sorted(designation_types.items())),
        'distinct_state_county_label_pairs': len({row[:2] for row in data}),
        'observations_by_jurisdiction_code': dict(sorted(Counter(row[0] for row in data).items())),
        'jurisdictions_in_addition_to_50_states_and_dc': sorted(jurisdictions - EXPECTED_STATES - {'DC'}),
        'blank_or_whitespace_cells_per_column': dict(zip(headers, (sum(not row[index].strip() for row in data) for index in range(len(headers))))),
        'exact_duplicate_rows_beyond_first': len(data) - len(set(data)),
    }, indent=2))


def validate_notice():
    """Verify the reused license digest and the adjacent notice's public references."""
    expected = json.loads(LICENSE_RECEIPT.read_bytes())
    assert expected['utc'] and expected['status'] == 200 and expected['address']
    data = LICENSE_TEXT.read_bytes()
    assert len(data) == expected['bytes'] and sha256(data).hexdigest() == expected['sha256']
    notice = NOTICE.read_text()
    assert 'https://healthdata.gov/d/b9j7-b9an' in notice
    assert 'https://opendatacommons.org/licenses/odbl/1.0/' in notice
    for artifact in ROOT.iterdir():
        if artifact.is_file():
            contents = artifact.read_bytes()
            assert len(contents) <= LIMIT and screen_body(contents) == 0, artifact.name
    print('ODbL text hash and notice references verified. No credential indicators in source artifact files.')


if __name__ == '__main__':
    for label, address in FILES.items():
        validate_one(label, address)
    validate_notice()
