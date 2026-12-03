"""Fetch and verify FHFA's complete annual county all-transactions workbook."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
from decimal import Decimal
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

EVIDENCE = ROOT / 'access_test/row_41/research_20261203T022819Z-35c5d659_b07f3f7247b1'
ROW = 'row_41'
NAME = 'hpi_at_county.xlsx'
TABLE = 'county-house-prices.csv.gz'
NAMESPACE = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
HEADINGS = ('State', 'County', 'FIPS code', 'Year', 'Annual Change (%)', 'HPI', 'HPI with 1990 base', 'HPI with 2000 base')
UNITS = ('abbreviation', 'name', 'identifier', 'year', 'percent', 'index', 'index', 'index')
POLICY = re.compile(rb'<div class="field field--name-body field--type-text-with-summary field--label-hidden field__item">(.*?)</div>', re.S)
CITATION = 'Source:  FHFA HPI®. Annual county all-transactions indexes, not seasonally adjusted. No FHFA endorsement is implied.'


def worksheet(path):
    """Yield the eight original XML fields, resolving shared strings but not rounding numbers."""
    with ZipFile(path) as archive:
        assert archive.testzip() is None
        workbook = ElementTree.fromstring(archive.read('xl/workbook.xml'))
        assert [sheet.get('name') for sheet in workbook.iter(NAMESPACE+'sheet')] == ['county']
        shared = []
        for entry in ElementTree.fromstring(archive.read('xl/sharedStrings.xml')):
            shared.append(''.join(node.text or '' for node in entry.iter(NAMESPACE+'t')))
        with archive.open('xl/worksheets/sheet1.xml') as source:
            number = 0
            for _, row in ElementTree.iterparse(source):
                if row.tag != NAMESPACE+'row':
                    continue
                number += 1
                assert int(row.attrib['r']) == number
                values = [''] * len(HEADINGS)
                for cell in row:
                    column = cell.attrib['r'].removesuffix(str(number))
                    assert column in tuple('ABCDEFGH') and cell.get('t') in (None, 's', 'n')
                    value = cell.findtext(NAMESPACE+'v', '')
                    if cell.get('t') == 's':
                        value = shared[int(value)]
                    values[ord(column)-ord('A')] = value
                yield values
                row.clear()


def derive(directory, original, snapshot):
    """Reshape and reconstruct all fields and preserve the workbook's introductory notes."""
    records = worksheet(original)
    notes = [next(records) for position in range(5)]
    assert tuple(next(records)) == HEADINGS
    release = notes[3][0].removeprefix('Last updated: ').rstrip('.')
    datetime.strptime(release, '%B %d, %Y')
    descriptions = re.search(r'Column A is (.+?)\. If a county', notes[2][0]).group(1)
    parts = re.split(r', (?:and )?Column [B-H] is ', descriptions)
    dictionary = {}
    for name, definition, unit in zip(HEADINGS, parts, UNITS, strict=True):
        dictionary[name] = dict(source_name=name, definition=definition, unit=unit)
    save_json(directory/'variables.json', dictionary)
    save_json(directory/'workbook-notes.json', notes)
    keys, flags, years, codes = set(), Counter(), Counter(), set()
    with (directory/TABLE).open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as compressed:
        with io.TextIOWrapper(compressed, encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(LONG_HEADER)
            for record in records:
                code, year = record[2:4]
                assert re.fullmatch(r'\d{5}', code) and re.fullmatch(r'\d{4}', year) and (code, year) not in keys
                keys.add((code, year))
                years[year] += 1
                codes.add(code)
                for index, (heading, value) in enumerate(zip(HEADINGS, record, strict=True)):
                    flag = 'missing_in_source' if value in ('', '.') else 'observed'
                    numeric = value if index >= 3 and flag == 'observed' else ''
                    assert not numeric or Decimal(numeric).is_finite()
                    flags[flag] += 1
                    writer.writerow(('county', code, 'not stated', year+'-01-01', year+'-12-31', heading, value, numeric, flag, release))
    # Reopen the original independently; rebuild the complete source field sequence from long cells.
    records = worksheet(original)
    for position in range(6):
        next(records)
    with gzip.open(directory/TABLE, 'rt', encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream)
        for record in records:
            reconstructed = []
            for heading in HEADINGS:
                cell = next(reader)
                assert cell['variable'] == heading and cell['geo_code'] == record[2] and heading in dictionary
                reconstructed.append(cell['value_as_published'])
            assert record == reconstructed
        assert next(reader, None) is None
    assert set(str(year) for year in range(2017, 2026)) <= set(years)
    reference = snapshot/'row_01/all-geocodes-v2025.xlsx'
    issues = dict(source_sha256=digest(original.read_bytes()), records=len(keys), county_codes=len(codes),
                  counts_by_year=years, flags=flags, suppression='No distinct disclosure marker documented. Do not infer the cause of a blank.',
                  outside_2025_reference=sorted(codes-county_codes(reference)) if reference.exists() else 'Reference unavailable',
                  geography='Current-location attribution. The 2025 comparison does not establish the source boundary vintage.',
                  revisions='Developmental estimates may change. Historical observation years are not historical publication vintages.')
    save_json(directory/'issues.json', issues)
    return release, min(years), max(years)


def collect(label, end_month):
    """Stage a full file from the recorded bulk route after checking access and policy."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label) and end_month == '2025-12'
    destination = SNAPSHOTS/label/ROW
    if destination.exists():
        raise FileExistsError(destination)
    entries = {entry['name']: entry for entry in json.loads((EVIDENCE/'requests.json').read_text())}
    address = entries['county-workbook']['url']
    rules = RobotFileParser()
    rules.parse(download(entries['fhfa-robots']['url']).decode().splitlines())
    assert rules.can_fetch(USER_AGENT, address)
    policy = entries['privacy']
    policy_path = EVIDENCE/policy['body']
    saved = policy_path.read_bytes()
    assert digest(saved) == policy['sha256']
    if any(SNAPSHOTS.glob('*/row_41/manifest.json')):
        assert rules.can_fetch(USER_AGENT, policy['url'])
        baseline, = POLICY.findall(saved)
        current, = POLICY.findall(download(policy['url']))
        if baseline != current:
            raise RuntimeError('FHFA policy body changed; no workbook requested.')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temporary:
        staging = Path(temporary)/ROW
        staging.mkdir()
        body = download(address)
        retrieved = datetime.now(timezone.utc).isoformat()
        original = staging/NAME
        original.write_bytes(body)
        release, first, last = derive(staging, original, destination.parent)
        commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        save_json(staging/(NAME+'.sidecar.json'), dict(source_row=41, source_name='FHFA House Price Index', source_address=address,
            request='GET; no query or form', retrieved_utc=retrieved, sha256=digest(body), file_name=NAME, file_bytes=len(body),
            release=release, status_in_source='developmental', terms_file=dict(path=str(policy_path.relative_to(ROOT)), sha256=policy['sha256'], accepted=False),
            native_geography='county', native_time_step='annual', coverage_start=first, coverage_end=last,
            collector=dict(path=str(Path(__file__).relative_to(ROOT)), commit=commit), snapshot=label, manual_steps='none', notes=CITATION))
        hashes = {path.name: digest(path.read_bytes()) for path in sorted(staging.iterdir())}
        save_json(staging/'manifest.json', dict(files=hashes, snapshot=label, end_month=end_month, snapshot_date=retrieved[:10]))
        staging.rename(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
