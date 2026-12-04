"""Add the Q-036 county counts and documentation alongside the separate modeled estimates."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import io
import json
from pathlib import Path
import re
import subprocess
from xml.etree import ElementTree
from zipfile import ZipFile

from eviction_lab import ROOT, SNAPSHOTS, ROW, NAME, RELEASE, STANDARD, digest, save_json, county_codes
from index_changed_source import index

REGISTER = ROOT / 'manual/packages/collection-20261204/registration.json'
COUNTS = 'county_proprietary_2000_2018.csv'
BOOK = 'county_eviction_estimates_codebook.xlsx'
README = 'README_estimating_eviction.txt'
TABLE = 'proprietary-counts.csv.gz'
CONTEXT = ('id', 'name', 'parent_location', 'year', 'type')
MEASURES = ('filings', 'filing_rate', 'threatened', 'threatened_rate', 'judgements', 'judgement_rate')
UNITS = ('filings', 'rate', 'households', 'rate', 'judgments', 'rate')
NAMESPACE = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
MANIFEST = 'manifest.json'
PROGRAM = 'collectors/eviction_handoff.py'


def document_estimates(directory):
    """Read the estimate codebook only for the variables to which the README assigns it."""
    with ZipFile(directory / BOOK) as archive:
        assert archive.testzip() is None
        strings = [''.join(node.itertext()) for node in ElementTree.fromstring(archive.read('xl/sharedStrings.xml'))]
        rows = []
        for row in ElementTree.fromstring(archive.read('xl/worksheets/sheet1.xml')).iter(NAMESPACE+'row'):
            cells = [strings[int(cell.findtext(NAMESPACE+'v'))] for cell in row if cell.get('t') == 's']
            if cells:
                rows.append(cells)
    assert rows.pop(0) == ['variable_name','variable_type','variable_label']
    variables = json.loads((directory / 'variables.json').read_text())
    assert [row[0] for row in rows] == next(csv.reader(io.StringIO((directory / NAME).read_text().splitlines()[0])))
    for field, source_type, definition in rows:
        if field in variables:
            variables[field].update(definition=definition, source_type=source_type, notes='Definition from '+BOOK+'. Keep the published coding.')
    save_json(directory / 'variables.json', variables)
    issues = json.loads((directory / 'issues.json').read_text())
    issues['notes'] = 'The estimates codebook defines LT as landlord-tenant cases. Blank meanings are not specified. Filings are cases, not unique households or completed evictions. No observation after 2018.'
    save_json(directory / 'issues.json', issues)


def parse_counts(directory):
    """Keep six count and rate fields separate; verify every source cell and each missing flag."""
    roster = defaultdict(set)
    missing = Counter()
    with (directory / COUNTS).open(newline='') as original, (directory / TABLE).open('wb') as binary:
        reader = csv.DictReader(original)
        assert tuple(reader.fieldnames) == CONTEXT+MEASURES
        with gzip.GzipFile(filename='', fileobj=binary, mode='wb', mtime=0) as zipped, io.TextIOWrapper(zipped, newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow([*STANDARD, *CONTEXT])
            for record in reader:
                code = record['id']
                year = record['year']
                assert re.fullmatch(r'[0-9]{5}', code) and code not in roster[year] and record['type'] == 'observed'
                roster[year].add(code)
                for field in MEASURES:
                    raw = record[field]
                    assert not raw or re.fullmatch(r'\d+(\.\d+)?', raw)
                    missing[field] += int(not raw)
                    writer.writerow(['county', code, '', year+'-01-01', year+'-12-31', field, raw, raw,
                        'observed' if raw else 'missing_in_source', RELEASE, *(record[key] for key in CONTEXT)])
    with gzip.open(directory / TABLE, 'rt', newline='') as stream, (directory / COUNTS).open(newline='') as original:
        cells = csv.DictReader(stream)
        for record in csv.DictReader(original):
            rebuilt = {}
            for field in MEASURES:
                cell = next(cells)
                assert cell['variable'] == field and cell['value'] == cell['value_as_published']
                assert cell['value_flag'] == ('observed' if record[field] else 'missing_in_source')
                assert cell['geo_code'] == record['id']
                for key in CONTEXT:
                    assert rebuilt.setdefault(key, cell[key]) == cell[key]
                rebuilt[field] = cell['value_as_published']
            assert rebuilt == record
        assert next(cells, None) is None
    assert sorted(roster) == [str(year) for year in range(2000,2019)] and all(len(codes)==3143 for codes in roster.values())
    exceptions = {}
    unchecked = []
    for year, codes in sorted(roster.items()):
        workbook = directory.parent / 'row_01' / f'all-geocodes-v{year}.xlsx'
        if workbook.exists():
            exceptions[year] = sorted(codes - county_codes(workbook))
        else:
            unchecked.append(year)
    save_json(directory/'proprietary-issues.json', dict(input_sha256=digest((directory/COUNTS).read_bytes()),
        table=TABLE, county_years=59717, first_year=2000, last_year=2018, missing_cells=missing, suppression_markers=0,
        boundary_vintage='not stated', not_in_year_roster=exceptions, years_without_roster=unchecked,
        notes='Blank cells have no stated reason. Do not substitute modeled estimates. The estimates codebook is not a codebook for proprietary rates.'))
    variables = {}
    for field, unit in zip(MEASURES, UNITS, strict=True):
        variables[field] = dict(source_name=field, unit=unit, definition=field,
            notes='Published heading. README describes proprietary counts of eviction filings, households threatened with eviction, and eviction judgments. Rate denominator not verified.')
    save_json(directory/'proprietary-variables.json', variables)
    print('Verified 59,717 proprietary records; blank measure cells:', sum(missing.values()))


def integrate(label, end_month):
    """Extend the selected snapshot from the registered originals without a new request."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label)
    directory = SNAPSHOTS / label / ROW
    index(label, ROW)
    manifest = json.loads((directory/MANIFEST).read_text())
    assert manifest['end_month'] == end_month
    original_receipt = json.loads((directory/(NAME+'.sidecar.json')).read_text())
    terms = original_receipt['terms_file']
    assert digest((ROOT/terms['path']).read_bytes()) == terms['sha256']
    items = [item for item in json.loads(REGISTER.read_text()) if item['row']==45]
    assert {Path(item['path']).name for item in items} == {BOOK, COUNTS, README}
    revision = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    for item in items:
        source = ROOT / item['path']
        destination = directory / source.name
        body = source.read_bytes()
        assert len(body) == item['file_bytes'] and digest(body) == item['sha256'] and not destination.exists()
        destination.write_bytes(body)
        receipt = original_receipt.copy()
        receipt.update(file_name=source.name, file_bytes=len(body), sha256=item['sha256'], source_address=item['source_address'],
            retrieved_utc=item['retrieved_utc'], manual_steps='Owner supplied the unchanged attachment under Q-036.',
            collector=dict(path=PROGRAM, commit=revision))
        if source.name != COUNTS:
            receipt.update(native_geography='product documentation', native_time_step='not applicable; documentation',
                           coverage_start='not applicable; documentation', coverage_end='not applicable; documentation')
        save_json(directory/(source.name+'.sidecar.json'), receipt)
    parse_counts(directory)
    document_estimates(directory)
    for path in sorted(directory.iterdir()):
        if path.name != MANIFEST:
            manifest['files'][path.name] = digest(path.read_bytes())
    save_json(directory/MANIFEST, manifest)
    index(label, ROW)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    integrate(arguments.snapshot, arguments.end_month)
