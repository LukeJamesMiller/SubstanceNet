"""Collect the Joint Economic Committee's 2018 cross-section without assigning it a measurement year."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import gzip
import io
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree
from zipfile import ZipFile

from census_gazetteer import ROOT, SNAPSHOTS, USER_AGENT, digest, download, save_json
from check_gazetteer_codes import county_codes
from derive_gazetteer import LONG_HEADER

EVIDENCE = ROOT / 'access_test/row_52/research_20261203T022819Z-35c5d659_f57f008f87cd/evidence'
ROW = 'row_52'
NAME = 'Social Capital Project Social Capital Index Data.xlsx'
TABLE = 'social-capital.csv.gz'
SHEETS = ('Contents', 'State Index', 'County Index', 'State Index Indicators', 'County Index Indicators',
          'State Indicators Not Used', 'County Indicators Not Used', 'State Benchmarks', 'County Benchmarks')
RELEASE = 'April 11, 2018'
POLICIES = {'lee-privacy': ('robots-lee', rb'<p align="left">Thank you for visiting.*?</div>'),
            'geography': ('robots-jec', rb'<article class="post clearfix">.*?</article>')}


def receipt(name):
    """Locate the verified baseline response and its public address."""
    return json.loads((EVIDENCE/(name+'.json')).read_text())


def check_terms(update):
    """Check present robots and compare substantive policy and report bodies before an update."""
    terms = []
    for name, (robots, pattern) in POLICIES.items():
        entry = receipt(name)
        saved = EVIDENCE/entry['body']
        assert digest(saved.read_bytes()) == entry['sha256']
        terms.append(dict(path=str(saved.relative_to(ROOT)), sha256=entry['sha256'], accepted=False))
        rules = RobotFileParser()
        rules.parse(download(receipt(robots)['address']).decode().splitlines())
        assert rules.can_fetch(USER_AGENT, entry['address'])
        if name == 'lee-privacy':
            assert rules.can_fetch(USER_AGENT, receipt('workbook')['address'])
        if update:
            old, = re.findall(pattern, saved.read_bytes(), re.S)
            new, = re.findall(pattern, download(entry['address']), re.S)
            if old != new:
                raise RuntimeError('Terms comparison differs: '+name)
    return terms


def worksheets(path):
    """Read lexical XML values, never converting a numeric cell through floating point."""
    with ZipFile(path) as archive:
        assert archive.testzip() is None
        names = ElementTree.fromstring(archive.read('xl/workbook.xml')).findall('.//{*}sheet')
        assert tuple(item.get('name') for item in names) == SHEETS
        strings = []
        for item in ElementTree.fromstring(archive.read('xl/sharedStrings.xml')):
            strings.append(''.join(node.text or '' for node in item.findall('.//{*}t')))
        for index, sheet in enumerate(SHEETS, 1):
            rows = {}
            for row in ElementTree.fromstring(archive.read(f'xl/worksheets/sheet{index}.xml')).findall('.//{*}row'):
                cells = {}
                for cell in row.findall('{*}c'):
                    assert cell.get('t') in (None, 'n', 's') and cell.find('{*}f') is None
                    value = cell.findtext('{*}v')
                    if value is not None:
                        column = re.fullmatch(r'([A-Z]+)\d+', cell.attrib['r'])[1]
                        cells[column] = strings[int(value)] if cell.get('t') == 's' else value
                rows[int(row.attrib['r'])] = cells
            yield sheet, rows


def derive(directory, reference):
    """Reshape eight source tables, keeping every identifier, benchmark and explicitly withheld field."""
    original = directory/NAME
    dictionary, layout, issues = {}, {}, {}
    with (directory/TABLE).open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as compressed:
        with io.TextIOWrapper(compressed, encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(LONG_HEADER)
            for sheet, rows in worksheets(original):
                if sheet == 'Contents':
                    layout[sheet] = rows
                    assert rows[3]['A'] == RELEASE
                    citation = rows[26]['A']+' '+rows[27]['A']
                    continue
                geography = sheet.split()[0].lower()
                headings = rows[3]
                layout[sheet] = {number: cells for number, cells in rows.items() if number <= 3}
                codes, flags = set(), Counter()
                for column, heading in headings.items():
                    variable = sheet+': '+heading
                    assert variable not in dictionary
                    unit = 'percent' if heading.startswith('%') else 'as labeled; no separate unit in workbook'
                    dictionary[variable] = dict(source_name=heading, definition=heading, unit=unit, sheet=sheet, column=column)
                for number, cells in rows.items():
                    if number <= 3:
                        continue
                    code = cells['A']
                    assert re.fullmatch('[0-9]{5}' if geography == 'county' else '[0-9]{2}', code)
                    assert code not in codes and cells.keys() <= headings.keys()
                    codes.add(code)
                    for column, heading in headings.items():
                        value = cells.get(column, '')
                        flag = 'observed' if value else 'missing_in_source'
                        if heading.endswith('\nSUPPRESSED'):
                            assert not value
                            flag = 'suppressed_by_source'
                        numeric = value if column != 'A' and re.fullmatch(r'[-+]?\d+(?:\.\d*)?(?:E[-+]?\d+)?', value, re.I) else ''
                        flags[flag] += 1
                        writer.writerow((geography, code, 'not stated', '', '', sheet+': '+heading, value, numeric, flag, RELEASE))
                assert len(codes) == (3142 if geography == 'county' else 51)
                issues[sheet] = dict(geographies=len(codes), flags=flags)
                if geography == 'county':
                    issues[sheet]['absent_from_release_year_reference'] = sorted(codes-reference)
    save_json(directory/'layout.json', layout)
    save_json(directory/'variables.json', dictionary)
    # Reconstruct the original sparse parsed records, including all nonmeasure fields.
    with gzip.open(directory/TABLE, 'rt', newline='') as stream:
        reader = csv.DictReader(stream)
        for sheet, rows in worksheets(original):
            for number, cells in rows.items():
                if sheet == 'Contents' or number <= 3:
                    assert layout[sheet][number] == cells
                    continue
                rebuilt = {}
                for column, heading in rows[3].items():
                    record = next(reader)
                    assert record['variable'] == sheet+': '+heading and record['variable'] in dictionary and record['geo_code'] == cells['A']
                    if record['value_as_published']:
                        rebuilt[column] = record['value_as_published']
                assert rebuilt == cells
        assert next(reader, None) is None
    save_json(directory/'issues.json', dict(source_sha256=digest(original.read_bytes()), sheets=issues,
        time='One cross-section with mixed input periods. No common observation dates. April 11 is publication only.',
        geography='Boundary vintage not stated. The 2018 county roster comparison does not assign a vintage. Two county indicators are state measures.',
        missing='The benchmark headings mark two fields SUPPRESSED in each geography. The Contents sheet explains the omission. Other blanks are not zeros.'))
    return citation


def collect(label, end_month):
    """Stage the entire published workbook and install only a verified source directory."""
    assert re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]*', label) and re.fullmatch(r'\d{4}-(0[1-9]|1[012])', end_month) and end_month >= '2018-04'
    destination = SNAPSHOTS/label/ROW
    if destination.exists():
        raise FileExistsError(destination)
    terms = check_terms(any(SNAPSHOTS.glob('*/row_52/manifest.json')))
    address = receipt('workbook')['address']
    body = download(address)
    retrieved = datetime.now(timezone.utc).isoformat()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temporary:
        staging = Path(temporary)/ROW
        staging.mkdir()
        original = staging/NAME
        original.write_bytes(body)
        baseline = next(worksheets(EVIDENCE/'workbook.body'))
        assert next(worksheets(original)) == baseline, 'Workbook contents or citation changed; stop for review.'
        reference = destination.parent/'row_01/all-geocodes-v2018.xlsx'
        citation = derive(staging, county_codes(reference) if reference.exists() else county_codes(SNAPSHOTS/'first-2025-12/row_01/all-geocodes-v2018.xlsx'))
        commit = subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT, text=True).strip()
        save_json(staging/(NAME+'.sidecar.json'), dict(source_row=52, source_name='Joint Economic Committee social capital index', source_address=address,
            request='GET; no query or form', retrieved_utc=retrieved, sha256=digest(body), file_name=NAME, file_bytes=len(body), release=RELEASE,
            status_in_source='not stated', terms_file=terms, native_geography='county and state', native_time_step='cross-section',
            coverage_start='mixed input periods; no common start', coverage_end='mixed input periods; no common end',
            collector=dict(path=str(Path(__file__).relative_to(ROOT)), commit=commit), snapshot=label, manual_steps='none', notes=citation))
        hashes = {path.name: digest(path.read_bytes()) for path in sorted(staging.iterdir())}
        save_json(staging/'manifest.json', dict(files=hashes, snapshot=label, end_month=end_month, snapshot_date=retrieved[:10]))
        staging.rename(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
