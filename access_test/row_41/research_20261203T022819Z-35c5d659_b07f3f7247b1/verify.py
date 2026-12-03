"""Verify response provenance and summarize the original FHFA workbook without modifying it."""
from collections import Counter, defaultdict
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as xml
from zipfile import ZipFile

from probe import LIMIT, scan

ARTIFACTS = Path(__file__).resolve().parent
MAIN_NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
HEADER = ['State', 'County', 'FIPS code', 'Year', 'Annual Change (%)', 'HPI',
          'HPI with 1990 base', 'HPI with 2000 base']
COLLECTION_YEARS = range(2017, 2026)
TERRITORY_PREFIXES = {'60', '66', '69', '72', '78'}


def verify_responses():
    """Verify each logged body against the actually saved original."""
    entries = json.loads((ARTIFACTS / 'requests.json').read_text())
    assert len({entry['name'] for entry in entries}) == len(entries)
    for entry in entries:
        assert entry['url'].startswith('https://www.fhfa.gov/') and entry['utc']
        if 'body' in entry:
            payload = (ARTIFACTS / entry['body']).read_bytes()
            assert 0 <= len(payload) == entry['bytes'] <= LIMIT
            assert hashlib.sha256(payload).hexdigest() == entry['sha256']
            assert scan(payload) == 0
    assert scan((ARTIFACTS / 'local-faq-text.txt').read_bytes()) == 0
    return {'request_count': len(entries), 'body_count': sum('body' in entry for entry in entries)}


def read_cells(row, strings):
    """Decode shared strings for reading while retaining original numeric XML text."""
    values = {}
    for cell in row:
        column = re.match(r'[A-H]', cell.attrib['r'])
        assert column is not None
        field = cell.findtext(f'{MAIN_NS}v')
        if cell.get('t') == 's':
            field = strings[int(field)]
        values[column[0]] = field
        if column[0] == "C" and int(row.attrib["r"]) >= 7:
            values["county_storage"] = "text" if cell.get("t") == "s" else "numeric"
    return values


def verify_workbook():
    """Validate workbook structure, then count actual periods, identifiers, and missing values."""
    county_keys = set()
    yearly = defaultdict(Counter)
    jurisdictions = defaultdict(set)
    sample = None
    notes = []
    county_storage = Counter()
    with ZipFile(ARTIFACTS / 'county-workbook.body') as archive:
        assert archive.testzip() is None
        for member in archive.namelist():
            assert scan(archive.read(member)) == 0, member
        workbook = xml.fromstring(archive.read('xl/workbook.xml'))
        sheets = workbook.findall(f'.//{MAIN_NS}sheet')
        assert [sheet.get('name') for sheet in sheets] == ['county']
        shared = xml.fromstring(archive.read('xl/sharedStrings.xml'))
        strings = []
        for item in shared:
            strings.append(''.join(text.text or '' for text in item.iter(f'{MAIN_NS}t')))
        with archive.open('xl/worksheets/sheet1.xml') as worksheet:
            for _, row in xml.iterparse(worksheet, events=('end',)):
                if row.tag != f'{MAIN_NS}row':
                    continue
                values = read_cells(row, strings)
                row_number = int(row.attrib['r'])
                row.clear()
                if row_number <= 5:
                    notes.append(values.get('A'))
                    continue
                if row_number == 6:
                    assert [values.get(column) for column in 'ABCDEFGH'] == HEADER
                    continue
                county = values['C']
                county_storage[values.pop("county_storage")] += 1
                assert re.fullmatch(r'[0-9]{5}', county)
                year = int(values['D'])
                assert (county, year) not in county_keys
                county_keys.add((county, year))
                jurisdictions[values['A']].add(county)
                yearly[year]['rows'] += 1
                for column in 'EFGH':
                    value = values.get(column)
                    if value is None:
                        yearly[year][f'{column}_blank'] += 1
                    elif value == '.':
                        yearly[year][f'{column}_dot'] += 1
                    else:
                        assert Decimal(value).is_finite()
                        yearly[year][f'{column}_numeric'] += 1
                if county == '01001' and year == 2025:
                    sample = values
    assert len(county_keys) == 106252
    assert set(COLLECTION_YEARS).issubset(yearly)
    assert sample is not None
    all_codes = {county for county, year in county_keys}
    totals = Counter()
    for year in COLLECTION_YEARS:
        totals.update(yearly[year])
    collection_codes = {county for county, year in county_keys if year in COLLECTION_YEARS}
    return {'rows': len(county_keys), 'first_year': min(yearly), 'last_year': max(yearly),
            'year_count': len(yearly), 'county_codes': len(all_codes),
            'jurisdictions': {name: len(codes) for name, codes in sorted(jurisdictions.items())},
            'ct_codes': sorted(jurisdictions['CT']),
            "county_storage": county_storage,
            'territory_county_codes': sorted(code for code in all_codes if code[:2] in TERRITORY_PREFIXES),
            'collection_county_codes': len(collection_codes), 'collection_totals': totals,
            'collection': {year: yearly[year] for year in COLLECTION_YEARS},
            'autauga_2025': sample, 'notes': notes, 'headers': HEADER}


if __name__ == '__main__':
    print(json.dumps({'provenance': verify_responses(), 'workbook': verify_workbook()}, indent=2))
