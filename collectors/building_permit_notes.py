"""Attach the published annual Building Permits Survey coverage notes without allocating permits."""
import argparse
import csv
from datetime import datetime, timezone
import gzip
import io
import json
import re
import subprocess
from xml.etree import ElementTree
from zipfile import ZipFile

from census_gazetteer import ROOT, SNAPSHOTS, download, digest, policy_section, save_json, POLICIES
from derive_gazetteer import LONG_HEADER

FILE = 'footnote2025.xlsx'
ADDRESS = 'https://www.census.gov/construction/bps/xls/' + FILE
SOURCE_ROW = 'row_42'
COMPANION = 'co2025a.txt.sidecar.json'
TABLE = 'coverage-notes.csv.gz'
DICTIONARY = 'coverage-variables.json'
ISSUES = 'coverage-issues.json'
HEADERS = ['State Code', 'State Abbr', 'County', 'County Name', 'BPO ID', 'Place Name', 'Footnote']
PROGRAM = 'collectors/building_permit_notes.py'


def parse(body):
    """Read the single sheet in cell order, retaining padding and text codes."""
    with ZipFile(io.BytesIO(body)) as archive:
        assert archive.testzip() is None
        assert len(ElementTree.fromstring(archive.read('xl/workbook.xml')).findall('.//{*}sheet')) == 1
        strings = []
        for item in ElementTree.fromstring(archive.read('xl/sharedStrings.xml')):
            strings.append(''.join(node.text or '' for node in item.findall('.//{*}t')))
        sheet = ElementTree.fromstring(archive.read('xl/worksheets/sheet1.xml'))
        records = []
        for position, row in enumerate(sheet.findall('.//{*}row'), 1):
            record = []
            for column, cell in zip('ABCDEFG', row, strict=True):
                assert cell.attrib['r'] == f'{column}{position}' and cell.attrib['t'] == 's'
                record.append(strings[int(cell.findtext('{*}v'))])
            records.append(record)
        assert records[0] == HEADERS and len(records) > 1
        return records[1:]


def attach(label, end_month):
    """Collect the verified 2025 companion for an in-progress snapshot and check its long table."""
    assert re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]*', label)
    directory = SNAPSHOTS / label / SOURCE_ROW
    manifest_path = directory / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    assert manifest['end_month'] == end_month and manifest['snapshot'] == label
    if end_month < '2025-12':
        return
    if (directory / FILE).exists():
        raise FileExistsError(directory / FILE)
    sidecar = json.loads((directory / COMPANION).read_text())
    for terms in sidecar['terms_file']:
        path = ROOT / terms['path']
        original = path.read_bytes()
        assert digest(original) == terms['sha256']
        if policy_section(download(POLICIES[path.name])) != policy_section(original):
            raise RuntimeError('Changed Census policy. No coverage workbook requested.')
    body = download(ADDRESS)
    retrieved = datetime.now(timezone.utc).isoformat()
    records = parse(body)
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    sidecar.update(source_address=ADDRESS, retrieved_utc=retrieved, sha256=digest(body), file_name=FILE,
                   file_bytes=len(body), status_in_source='annual coverage notes; status not stated',
                   native_geography='permit-issuing place and county', collector=dict(path=PROGRAM, commit=revision),
                   notes='Source: U.S. Census Bureau, Building Permits Survey, 2025 annual footnotes. No endorsement implied.')
    (directory / FILE).write_bytes(body)
    save_json(directory / (FILE + '.sidecar.json'), sidecar)
    with (directory / TABLE).open('wb') as output, gzip.GzipFile(filename='', fileobj=output, mode='wb', mtime=0) as compressed, io.TextIOWrapper(compressed, newline='', encoding='utf-8') as text:
        writer = csv.writer(text)
        writer.writerow((*LONG_HEADER, 'source_record'))
        for position, record in enumerate(records, 1):
            for variable, value in zip(HEADERS, record, strict=True):
                writer.writerow(('permit issuing place', record[4], 'not stated', '2025-01-01', '2025-12-31', variable, value, '', 'observed' if value.strip() else 'missing_in_source', '2025', position))
    with gzip.open(directory / TABLE, 'rt', newline='', encoding='utf-8') as text:
        reader = csv.DictReader(text)
        for position, record in enumerate(records, 1):
            for variable, value in zip(HEADERS, record, strict=True):
                cell = next(reader)
                assert (cell['variable'], cell['value_as_published'], cell['source_record'], cell['geo_code']) == (variable, value, str(position), record[4])
        assert next(reader, None) is None
    save_json(directory / DICTIONARY, dict(variables=HEADERS, definitions='Source column headings as published; no further definitions in the workbook. All fields are identifiers or text.', input_sha256=digest(body)))
    save_json(directory / ISSUES, dict(input_sha256=digest(body), records=len(records), counties=len({record[0]+record[2] for record in records}), notes='BPO ID is retained with separate state and county fields. Notes describe the reporting geography. No permits were reassigned.'))
    for filename in (FILE, FILE+'.sidecar.json', TABLE, DICTIONARY, ISSUES):
        manifest['files'][filename] = digest((directory / filename).read_bytes())
    save_json(manifest_path, manifest)
    print(f'{label}: {len(body)} original bytes; {len(records)} seven-field records reconstructed.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    attach(arguments.snapshot, arguments.end_month)
