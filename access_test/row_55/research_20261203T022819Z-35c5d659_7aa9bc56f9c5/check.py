"""Check receipts, original workbook structure, and evidence import safety."""
from collections import Counter
from hashlib import sha256
import json
import re
from xml.etree import ElementTree
from zipfile import ZipFile

from probe import MAX_BYTES, POLICY_ROOT, ROOT, SECRET

EVIDENCE = ROOT / 'evidence'
WORKBOOK = EVIDENCE / 'test2020-r.response'
XML_NAMESPACE = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
MATCH_EXTRA = re.compile(rb'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----|eyJ[A-Za-z0-9_-]{6,}\.eyJ[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{12,}|AIza[0-9A-Za-z_-]{35}')
COUNTY_PATTERN = re.compile(r'\d{3}')
STATE_PATTERN = re.compile(r'\d{2}')
FILE_HASHES = {
    'census-robots.txt': '3e644e79e72fc4eb5fd91d3d35f26fee38a05c13ffb9f36918606c1ca08f3871',
    'files-robots.txt': '556079bfdc70dd9a582e93f15d6ce906c00338960ece05ef6126e29ada018627',
    'policies.html': 'adc7bdb0071b359cebe92198be11b076a8639fc1e63b113fbd1648b0515d1120',
    'open-gov.html': 'd8684ec0f949327dd39e0484ab9c006a875df6002a886a44fb8b8c1e96d4a2f7',
    'open-data.html': '6874410fc776c7291eb01a1ee7a2847930c9703d1200978c8ab67fe487d5aaf9',
    'citation.html': '799b93deac114ef8cf7388545b0b17cd9f210004ff3674cde173df33c710361c',
}


def check_import_payload(payload, label):
    """Report path and match count, never matched text."""
    matches = len(SECRET.findall(payload)) + len(MATCH_EXTRA.findall(payload))
    assert not matches, (label, matches)


def check_receipts():
    """Verify addresses, times, exact response hashes and the 10 MB cap."""
    counts = Counter()
    for receipt_path in sorted(EVIDENCE.glob('*.json')):
        receipt = json.loads(receipt_path.read_text())
        assert receipt['address'].startswith('https://')
        assert receipt['utc'].endswith('+00:00')
        assert 'error' not in receipt
        counts[(receipt['method'], receipt['status'])] += 1
        if receipt['method'] == 'HEAD':
            assert int(receipt['headers']['Content-Length']) > 0
            assert 'saved' not in receipt
            continue
        payload = (EVIDENCE / receipt['saved']).read_bytes()
        assert len(payload) == receipt['bytes'] <= MAX_BYTES
        assert receipt['sha256'] == sha256(payload).hexdigest()
    for file_name, digest in FILE_HASHES.items():
        assert sha256((POLICY_ROOT / file_name).read_bytes()).hexdigest() == digest, file_name
    assert counts == {('GET', 200): 15, ('HEAD', 200): 7, ('GET', 404): 2}
    print('HTTP results:', dict(counts))
    print('All saved body hashes and sizes and six reused policy hashes verified.')


def workbook_rows(workbook_zip):
    """Read shared text and rows directly from SpreadsheetML without converting the file."""
    shared_root = ElementTree.fromstring(workbook_zip.read('xl/sharedStrings.xml'))
    shared_strings = []
    for item in shared_root:
        shared_strings.append(''.join(item.itertext()))
    with workbook_zip.open('xl/worksheets/sheet1.xml') as sheet:
        for unused_event, element in ElementTree.iterparse(sheet, events=('end',)):
            if element.tag != XML_NAMESPACE + 'row':
                continue
            row_cells = {}
            row_types = {}
            for cell in element:
                value = cell.findtext(XML_NAMESPACE + 'v')
                if value is None:
                    continue
                column = cell.attrib['r'].rstrip('0123456789')
                cell_type = cell.attrib.get('t', 'n')
                row_types[column] = cell_type
                row_cells[column] = shared_strings[int(value)] if cell_type == 's' else value
            yield int(element.attrib['r']), row_cells, row_types
            element.clear()


def check_workbook():
    """Check the directed county-pair cells, published worker measures, and geography."""
    pairs = set()
    origin_areas = set()
    work_areas = set()
    same_name_pairs = 0
    missing_workplace_codes = Counter()
    workplace_country_rows = Counter()
    low_estimate = None
    low_margin = None
    with ZipFile(WORKBOOK) as workbook_zip:
        assert workbook_zip.testzip() is None
        for member in workbook_zip.namelist():
            check_import_payload(workbook_zip.read(member), member)
        for row_number, cells, types in workbook_rows(workbook_zip):
            if not 9 <= row_number <= 122343:
                if cells:
                    print('Header or note', row_number, cells)
                continue
            assert set('ABCDGHIJ') <= set(cells), row_number
            assert types['A'] == 's' and STATE_PATTERN.fullmatch(cells['A'])
            assert types['B'] == 's' and COUNTY_PATTERN.fullmatch(cells['B'])
            origin = (cells['A'], cells['B'])
            workplace = (cells.get('E'), cells.get('F'))
            if None in workplace:
                missing_workplace_codes[workplace[0] is None] += 1
                workplace_country_rows[cells['G']] += 1
                assert not cells['H'], row_number
            else:
                for column in ('E', 'F'):
                    assert types[column] == 's' and COUNTY_PATTERN.fullmatch(cells[column])
                work_areas.add(workplace)
                if (cells['C'], cells['D']) == (cells['G'], cells['H']):
                    same_name_pairs += 1
            assert (origin, workplace) not in pairs
            pairs.add((origin, workplace))
            origin_areas.add(origin)
            assert all(types[key] == 'n' and cells[key].isdecimal() for key in ('I', 'J'))
            estimate = int(cells['I'])
            margin = int(cells['J'])
            low_estimate = estimate if low_estimate is None else min(estimate, low_estimate)
            low_margin = margin if low_margin is None else min(margin, low_margin)
            if row_number == 10:
                assert (origin, workplace, cells['I'], cells['J']) == (('01', '001'), ('001', '003'), '8', '12')
                print('Verified row 10 (raw origin codes, raw workplace codes, estimate, margin):', origin, workplace, cells['I'], cells['J'])
    assert len(pairs) == 122335
    assert len(origin_areas) == len(work_areas) == same_name_pairs == 3222
    assert sum(missing_workplace_codes.values()) == 1301
    print('Pairs, same names at both ends, origins, coded county workplaces:', len(pairs), same_name_pairs, len(origin_areas), len(work_areas))
    print('Missing workplace county codes (jurisdiction code also missing?):', dict(missing_workplace_codes))
    print('Non-county workplace labels:', dict(workplace_country_rows))
    for label, areas, state_code, puerto_rico_code in [('Residence', origin_areas, '09', '72'), ('Workplace', work_areas, '009', '072')]:
        print(label, 'jurisdiction codes:', sorted({area[0] for area in areas}))
        print(label, 'Connecticut:', sorted(area for area in areas if area[0] == state_code))
        print(label, 'Puerto Rico:', sum(area[0] == puerto_rico_code for area in areas))
    print('Minimum estimate and margin:', low_estimate, low_margin)



def check_record():
    """Verify populated record fields, source link definitions, and summary column count."""
    record = (ROOT / 'record.md').read_text()
    required = ('Row', 'Source', 'Official pages', 'Routes', 'Barrier', 'Terms files',
                'Terms result', 'Automated access', 'Attribution wording', 'Test fetch',
                'Native geography', 'Area covered', 'Native time step', 'First and last period',
                'Collection period held', 'Release schedule', 'Revisions', 'History kept',
                'Suppression', 'Definition breaks', 'Size', 'Rate limits', 'Needs from Luke', 'Result')
    lines = record.splitlines()
    fields = []
    for line in lines[lines.index('| Field | Finding |') + 2:]:
        if not line:
            break
        columns = line.split('|')
        assert len(columns) == 4 and columns[2].strip(), line
        fields.append(columns[1].strip())
    assert tuple(fields) == required
    references = set(re.findall(r'\n\[([a-z0-9-]+)\]: https://', record))
    for name in re.findall(r'\]\[([a-z0-9-]+)\]', record):
        assert name in references, name
    summary = (ROOT / 'summary-row.md').read_text().strip().split('|')[1:-1]
    assert len(summary) == 10 and all(item.strip() for item in summary)
    print('All 24 access-record fields populated; cited link definitions and ten summary columns checked.')


def check_artifacts():
    """Scan intended artifacts, including receipts and the completed access record."""
    scanned = 0
    for path in sorted(ROOT.rglob('*')):
        if not path.is_file() or '__pycache__' in path.parts:
            continue
        check_import_payload(path.read_bytes(), path.relative_to(ROOT))
        scanned += 1
    print('Credential scan: no matches in', scanned, 'artifacts or any of 12 XLSX members.')


if __name__ == '__main__':
    check_receipts()
    check_workbook()
    check_record()
    check_artifacts()
