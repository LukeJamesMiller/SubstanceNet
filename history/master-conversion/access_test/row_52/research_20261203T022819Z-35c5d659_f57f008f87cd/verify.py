"""Verify original row 52 artifacts and inspect the XLSX without changing values."""

from collections import Counter
from datetime import datetime
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ElementTree
from urllib.parse import urlsplit
from zipfile import ZipFile

from probe import CAP, count_credentials

DIRECTORY = Path(__file__).resolve().parent
EVIDENCE = DIRECTORY / 'evidence'
WORKBOOK = EVIDENCE / 'workbook.body'
WORKSHEETS = ('Contents', 'State Index', 'County Index', 'State Index Indicators',
              'County Index Indicators', 'State Indicators Not Used',
              'County Indicators Not Used', 'State Benchmarks', 'County Benchmarks')
JURISDICTIONS = set('AK AL AR AZ CA CO CT DC DE FL GA HI IA ID IL IN KS KY LA MA MD ME MI MN MO MS MT NC ND NE NH NJ NM NV NY OH OK OR PA RI SC SD TN TX UT VA VT WA WI WV WY'.split())
RECORD_FIELDS = ('Row', 'Source', 'Official pages', 'Routes', 'Barrier', 'Terms files',
                 'Terms result', 'Automated access', 'Attribution wording', 'Test fetch',
                 'Native geography', 'Area covered', 'Native time step',
                 'First and last period', 'Collection period held', 'Release schedule',
                 'Revisions', 'History kept', 'Suppression', 'Definition breaks', 'Size',
                 'Rate limits', 'Needs from Luke', 'Result')


def check_requests():
    """Check hashes, limits, request metadata and common credential signatures."""
    result = Counter()
    times_by_host = {}
    paired_bodies = set()
    for request_path in sorted(EVIDENCE.glob('*.json')):
        log_content = request_path.read_bytes()
        assert count_credentials(log_content) == 0, request_path
        request = json.loads(log_content)
        assert request['address'].startswith('https://') and request['retrieved_utc']
        assert request['status'] is not None and not request.get('error'), request_path
        host = urlsplit(request['address']).hostname
        times_by_host.setdefault(host, []).append(datetime.fromisoformat(request['retrieved_utc']))
        result['requests'] += 1
        if request['method'] == 'HEAD':
            assert request['body'] is None
            result['header replies'] += 1
            continue
        body_path = EVIDENCE / request['body']
        paired_bodies.add(body_path)
        content = body_path.read_bytes()
        assert len(content) == request['bytes'] <= CAP, request_path
        assert hashlib.sha256(content).hexdigest() == request['sha256'], request_path
        assert count_credentials(content) == 0, request_path
        result['original bodies verified'] += 1
    assert set(EVIDENCE.glob('*.body')) == paired_bodies
    for times in times_by_host.values():
        times.sort()
        for earlier, later in zip(times, times[1:]):
            assert (later - earlier).total_seconds() >= 1
    assert result['requests'] == 24
    return result


def sheet_rows(workbook, filename, shared_strings):
    """Read native worksheet cell strings, keeping empty cells absent."""
    for row in ElementTree.fromstring(workbook.read(filename)).findall('.//{*}row'):
        cells = {}
        for cell in row.findall('{*}c'):
            cell_value = cell.findtext('{*}v')
            if cell_value is None:
                continue
            if cell.get('t') == 's':
                cell_value = shared_strings[int(cell_value)]
            column = re.match(r'[A-Z]+', cell.get('r')).group()
            cells[column] = cell_value
        yield int(row.get('r')), cells


def check_workbook():
    """Check the published county observations, identifiers, and missing scores."""
    with ZipFile(WORKBOOK) as workbook:
        assert workbook.testzip() is None
        assert all(count_credentials(workbook.read(part)) == 0 for part in workbook.infolist())
        sheets = ElementTree.fromstring(workbook.read('xl/workbook.xml')).findall('.//{*}sheet')
        assert tuple(sheet.get('name') for sheet in sheets) == WORKSHEETS
        strings = []
        for item in ElementTree.fromstring(workbook.read('xl/sharedStrings.xml')):
            strings.append(''.join(part.text or '' for part in item.findall('.//{*}t')))
        details = dict(sheet_rows(workbook, 'xl/worksheets/sheet1.xml', strings))
        assert details[3]['A'] == 'April 11, 2018'
        assert details[25]['A'] == 'Please cite as follows if publications use this data:'
        rows_by_number = dict(sheet_rows(workbook, 'xl/worksheets/sheet3.xml', strings))
        assert rows_by_number[3]['A'] == 'FIPS Code'
        assert rows_by_number[3]['I'] == 'County-Level Index'
        assert rows_by_number[3]['P'] == 'Collective Efficacy'
        counties = {}
        for number, cells in rows_by_number.items():
            if number <= 3:
                continue
            code = cells['A']
            assert re.fullmatch(r'[0-9]{5}', code) and code not in counties
            counties[code] = cells
        assert len(counties) == 3142
        assert set(county['E'] for county in counties.values()) == JURISDICTIONS
        county_scores = Counter()
        for county in counties.values():
            for column in ('I', 'J', 'K', 'M', 'N', 'O', 'P'):
                if column in county:
                    assert Decimal(county[column]).is_finite()
                    county_scores[rows_by_number[3][column]] += 1
        assert county_scores['County-Level Index'] == 2992
        assert counties['01001']['I'] == '2.1922899999999999E-2'
        assert 'I' not in counties['01011']
        assert counties['11001']['E'] == 'DC'
        print('Workbook worksheets:', len(sheets), '| county IDs:', len(counties), '| states plus DC:', len(JURISDICTIONS))
        print('Numerical cells:', dict(county_scores))
        print('Blank main scores:', len(counties) - county_scores['County-Level Index'])
        alternatives = sum('I' in county and 'J' not in county for county in counties.values())
        assert alternatives == 95
        print('Filled main scores without a four-subindex score:', alternatives)
        assert sum(county['E'] == 'CT' for county in counties.values()) == 8
        print('Five-digit ID examples:', [(code, counties[code]['C']) for code in ('01001', '02270', '46102', '09001', '11001') if code in counties])


def check_record():
    """Assert that the source record has exactly the 24 required fields."""
    record = (DIRECTORY / 'record.md').read_text()
    rows = re.findall(r'^\| ([^|]+?) \| (.+) \|$', record, re.M)
    assert tuple(name for name, _ in rows[1:]) == RECORD_FIELDS
    assert all(value.strip() for _, value in rows)
    for path in (DIRECTORY / 'record.md', DIRECTORY / 'requests.md'):
        assert count_credentials(path.read_bytes()) == 0
        for link in re.findall(r'\]\(([^)]+)\)', path.read_text()):
            if not link.startswith(('#', 'https://')):
                assert (DIRECTORY / link).is_file(), (path, link)
    print('Required record fields:', len(rows) - 1)


if __name__ == '__main__':
    print('Request evidence:', dict(check_requests()))
    check_workbook()
    check_record()
