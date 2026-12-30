"""Reconstruct Report 2 in the 2018–2025 DEA ARCOS retail drug summary reports."""
import argparse
import csv
from decimal import Decimal
import gzip
import io
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from census_gazetteer import ROOT, SNAPSHOTS, digest, save_json
from derive_arcos_state_quarters import HEADER, HEADINGS, NUMBER, PERIODS, ROW, TERRITORIES
from profile_arcos_sections import OUTPUT as PAGE_INDEX

EXTRACTOR = ROOT / 'access_test/row_22/research_20261203T022819Z-35c5d659_13c714513598/pdf_extract.cc'
POPPLER_VERSION = '24.02.0'
EXPECTED = {2018: (827, 15), 2019: (825, 15), 2020: (826, 15), 2021: (825, 15),
            2022: (825, 15), 2023: (813, 15), 2024: (770, 14), 2025: (767, 14)}
COLUMNS = HEADINGS[3]
TITLE = 'RETAIL DRUG DISTRIBUTION BY STATE WITHIN DRUG CODE'
COLUMN_LINE = 'STATE ' + ' '.join(COLUMNS)
HEADER_EXCEPTION = {(2019, 394): COLUMN_LINE.replace('3RD QUARTER', 'J 3RD QUARTER')}
DRUG_LINE = re.compile(r'DRUG: (\w+) - (.+)')
DATA_LINE = re.compile('(.+?)' + f' ({NUMBER})' * len(COLUMNS))
FOOTER = re.compile(r'\d+ of \d+|Apr \d+, 2020 \d+:\d+:\d+ [AP]M')


def build_extractor(directory):
    """Build the existing ARCOS layout reader against the verified Poppler version."""
    version = subprocess.check_output(['pkg-config', '--modversion', 'poppler'], text=True).strip()
    assert version == POPPLER_VERSION, version
    executable = Path(directory) / 'extract-arcos-layout'
    flags = subprocess.check_output(['pkg-config', '--cflags', '--libs', 'poppler'], text=True).split()
    subprocess.run(['g++', str(EXTRACTOR), '-o', str(executable), *flags], check=True)
    return executable


def parse_section(path, executable, section, year):
    """Account for each line, retaining the printed label even when it is clipped."""
    pages = subprocess.check_output([executable, path]).decode('utf-8').split('\f')
    records = {}
    codes = set()
    totals = set()
    current_code = current_name = None
    for page_number in range(section['first_page'], section['last_page'] + 1):
        lines = [' '.join(line.split()) for line in pages[page_number - 1].splitlines() if line.strip()]
        assert f'01/01/{year} TO 12/31/{year}' in lines[0] and 'ARCOS 3 - REPORT 02' in lines[0]
        assert lines[1] == TITLE
        for line in lines[2:]:
            if line in (COLUMN_LINE, HEADER_EXCEPTION.get((year, page_number))) or FOOTER.fullmatch(line):
                continue
            heading = DRUG_LINE.fullmatch(line)
            if heading:
                current_code, current_name = heading.groups()
                codes.add(current_code)
                continue
            match = DATA_LINE.fullmatch(line)
            assert match and current_code, (page_number, line)
            label, *values = match.groups()
            if label[0].isdigit():
                assert label.split()[0] == current_code and current_code not in totals
                totals.add(current_code)
            else:
                assert re.fullmatch('[A-Z ]+', label) and current_code not in totals
            key = (page_number, current_code, current_name, label)
            assert key not in records
            records[key] = values
    assert codes == totals and (len(records), len(codes)) == EXPECTED[year]
    return records


def write_table(path, records, year, release, checksum, section):
    """Keep printed totals and quarterly observations. Rebuild every row in order."""
    table = path.with_suffix('.rpt2.long.csv.gz')
    dictionary = {}
    zeros = 0
    with table.open('wb') as target, gzip.GzipFile(filename='', mode='wb', fileobj=target, mtime=0) as zipped:
        with io.TextIOWrapper(zipped, encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(HEADER)
            for (page, code, name, label), values in records.items():
                geography = 'national' if label[0].isdigit() else 'territory' if label in TERRITORIES else 'state'
                variable = f'ARCOS Report 2: {code}: {name}'
                dictionary[variable] = dict(source_name=name, drug_code=code, definition=TITLE, unit='grams')
                for raw, heading, (start, end) in zip(values, COLUMNS, PERIODS, strict=True):
                    numeric = raw.replace(',', '')
                    zeros += Decimal(numeric) == 0
                    writer.writerow((geography, label, 'not stated', f'{year}-{start}', f'{year}-{end}', variable,
                                     raw, numeric, 'observed', release, code, name, page, heading))
    rebuilt = {}
    with gzip.open(table, 'rt', newline='') as stream:
        for row in csv.DictReader(stream):
            key = (int(row['pdf_page']), row['drug_code'], row['drug_name'], row['geo_code'])
            cells = rebuilt.setdefault(key, [])
            assert row['source_column'] == COLUMNS[len(cells)] and row['variable'] in dictionary
            cells.append(row['value_as_published'])
    assert list(rebuilt.items()) == list(records.items())
    variables = path.with_suffix('.rpt2.variables.json')
    issues = path.with_suffix('.rpt2.issues.json')
    save_json(variables, dictionary)
    save_json(issues, dict(source=path.name, source_sha256=checksum, section=section, records=len(records),
                           measures=len(records)*len(COLUMNS), zeros=zeros, suppression_markers=0,
                           drug_codes=len(dictionary), national_rows=len(dictionary),
                           extra_heading_text={page: text for (edition, page), text in HEADER_EXCEPTION.items() if year == edition},
                           notes='Each drug block ends with its own aggregate row. Its label may be clipped. No area or drug was filled in. The annual total is the printed value.'))
    print(year, len(records), len(dictionary), zeros, flush=True)
    return table, variables, issues


def derive(label):
    """Verify the PDF hashes and register the reconstructed tables in the source manifest."""
    directory = SNAPSHOTS / label / ROW
    manifest_path = directory / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    index = json.loads((directory / PAGE_INDEX).read_text())
    with TemporaryDirectory() as temporary:
        executable = build_extractor(temporary)
        for year in EXPECTED:
            if year > int(manifest['end_month'][:4]):
                continue
            path = directory / f'report_yr_{year}.pdf'
            checksum = digest(path.read_bytes())
            assert checksum == manifest['files'][path.name] == index[path.name]['sha256']
            section, = [entry for entry in index[path.name]['sections'] if entry['report'] == 2]
            release = json.loads(path.with_suffix('.pdf.sidecar.json').read_text())['release']
            records = parse_section(path, executable, section, year)
            for output in write_table(path, records, year, release, checksum, section):
                manifest['files'][output.name] = digest(output.read_bytes())
            save_json(manifest_path, manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
