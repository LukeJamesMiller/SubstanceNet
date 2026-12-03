"""Reconstruct the registrant ZIP-prefix distribution tables in the 2018–2025 ARCOS volumes."""
import argparse
import csv
from decimal import Decimal
import gzip
import io
import json
import re
import subprocess
from tempfile import TemporaryDirectory

from census_gazetteer import SNAPSHOTS, digest, save_json
from derive_arcos_later_combined import build_extractor, COLUMNS, DRUG_LINE, FOOTER, PAGE_INDEX
from derive_arcos_state_quarters import HEADER, NUMBER, PERIODS, ROW, TERRITORIES

COUNTS = {2018: 13784, 2019: 13733, 2020: 13686, 2021: 13677, 2022: 13634,
          2023: 13237, 2024: 12438, 2025: 12429}
TITLE = 'RETAIL DRUG DISTRIBUTION BY ZIP CODE WITHIN STATE'
COLUMN_LINE = 'REGISTRANT ZIP CODE 3 ' + ' '.join(COLUMNS)
EXTRA = {2019: {COLUMN_LINE.replace('3RD', 'J 3RD'), 'J'},
         2021: {COLUMN_LINE.replace('2ND QUARTER', '2ND QUARTER]')}}
STATE = re.compile(r'STATE: ([A-Z]{2}) - ([A-Z ]+)')
PREFIX = re.compile(r'\d{3}')
VALUE = re.compile(NUMBER)
TABLE_COLUMNS = (*HEADER, 'state_abbreviation', 'state_name', 'source_row_label')


def parse(path, year, section, executable):
    """Consume all nonblank lines and check that every drug–state block has one printed subtotal."""
    pages = subprocess.check_output([executable, path]).decode().split('\f')
    records = []
    totals = set()
    blocks = set()
    unusual = []
    code = name = abbreviation = state = None
    for page in range(section['first_page'], section['last_page'] + 1):
        lines = [' '.join(line.split()) for line in pages[page - 1].splitlines() if line.strip()]
        assert f'01/01/{year} TO 12/31/{year}' in lines[0] and 'ARCOS 3 - REPORT 01' in lines[0]
        assert lines[1] == TITLE
        for line in lines[2:]:
            if line == COLUMN_LINE or FOOTER.fullmatch(line):
                continue
            if line in EXTRA.get(year, set()):
                unusual.append((page, line))
                continue
            drug = DRUG_LINE.fullmatch(line)
            if drug:
                code, name = drug.groups()
                abbreviation = state = None
                continue
            region = STATE.fullmatch(line)
            if region:
                abbreviation, state = region.groups()
                continue
            label, *values = line.rsplit(' ', len(COLUMNS))
            assert code and abbreviation and len(values) == len(COLUMNS) and all(VALUE.fullmatch(raw) for raw in values), (page, line)
            key = (code, abbreviation)
            assert key not in totals
            if PREFIX.fullmatch(label):
                blocks.add(key)
            else:
                # Some subtotal labels truncate the word Total; preserve the complete printed label.
                assert label.startswith(abbreviation + ' ') and state in label and key in blocks, (page, label, state)
                totals.add(key)
            records.append((str(page), code, name, abbreviation, state, label, values))
    assert len(records) == COUNTS[year] and totals == blocks
    return records, unusual


def compare(path, totals):
    """Compare separately printed state quantities without replacing either value."""
    state_values = {}
    with gzip.open(path.with_suffix('.rpt2.long.csv.gz'), 'rt', newline='') as stream:
        for cell in csv.DictReader(stream):
            if cell['geo_type'] == 'national':
                continue
            key = (cell['drug_code'], cell['geo_code'], cell['source_column'])
            assert key not in state_values
            state_values[key] = Decimal(cell['value'])
    common = totals.keys() & state_values.keys()
    return dict(shared=len(common), unequal=sum(totals[key] != state_values[key] for key in common),
                only_report_1=len(totals.keys() - common), only_report_2=len(state_values.keys() - common))


def write_table(path, year, records, unusual, checksum, release):
    """Write the printed quarters and year totals and read back each source row in order."""
    table = path.with_suffix('.rpt1.long.csv.gz')
    variables = path.with_suffix('.rpt1.variables.json')
    issues = path.with_suffix('.rpt1.issues.json')
    totals = {}
    dictionary = {}
    zeros = leading = prefixes = 0
    with table.open('wb') as target, gzip.GzipFile(filename='', fileobj=target, mode='wb', mtime=0) as packed:
        with io.TextIOWrapper(packed, encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(TABLE_COLUMNS)
            for page, code, name, abbreviation, state, label, values in records:
                is_prefix = bool(PREFIX.fullmatch(label))
                geography = 'zip_prefix' if is_prefix else 'territory' if state in TERRITORIES else 'state'
                identifier = label if is_prefix else abbreviation
                prefixes += is_prefix
                leading += is_prefix and label.startswith('0')
                variable = f'ARCOS Report 1: {code}: {name}'
                dictionary[variable] = dict(source_name=name, definition=TITLE, drug_code=code, unit='grams')
                for heading, (start, end), raw in zip(COLUMNS, PERIODS, values, strict=True):
                    numeric = raw.replace(',', '')
                    zeros += Decimal(numeric) == 0
                    if not is_prefix:
                        totals[(code, state, heading)] = Decimal(numeric)
                    writer.writerow((geography, identifier, 'not stated', f'{year}-{start}', f'{year}-{end}', variable, raw,
                                     numeric, 'observed', release, code, name, page, heading, abbreviation, state, label))
    with gzip.open(table, 'rt', newline='') as stream:
        reader = csv.DictReader(stream)
        for page, code, name, abbreviation, state, label, values in records:
            for heading, raw in zip(COLUMNS, values, strict=True):
                cell = next(reader)
                assert (cell['pdf_page'], cell['drug_code'], cell['drug_name'], cell['state_abbreviation'], cell['state_name'],
                        cell['source_row_label'], cell['source_column'], cell['value_as_published']) == (page, code, name, abbreviation, state, label, heading, raw)
                assert cell['variable'] in dictionary and cell['value_flag'] == 'observed'
                assert cell['geo_code'] == (label if PREFIX.fullmatch(label) else abbreviation)
        assert next(reader, None) is None
    save_json(variables, dictionary)
    save_json(issues, dict(source=path.name, source_sha256=checksum, records=len(records), cells=len(records)*len(COLUMNS),
                           prefix_records=prefixes, leading_zero_records=leading, subtotal_records=len(records)-prefixes,
                           observed_zeros=zeros, suppression_markers=0, unusual_text=unusual, report_2_comparison=compare(path, totals),
                           note='Registrant ZIP prefixes are nested within states. They are not counties or complete postal codes. Keep printed area and annual totals distinct from individual quarters and prefixes.'))
    print(year, len(records), prefixes, zeros, flush=True)
    return table, variables, issues
def derive(label):
    """Verify PDF and page index hashes before registering the outputs."""
    directory = SNAPSHOTS / label / ROW
    manifest_path = directory / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    index = json.loads((directory / PAGE_INDEX).read_text())
    with TemporaryDirectory() as temporary:
        executable = build_extractor(temporary)
        for year in COUNTS:
            if year > int(manifest['end_month'][:4]):
                continue
            path = directory / f'report_yr_{year}.pdf'
            checksum = digest(path.read_bytes())
            assert checksum == manifest['files'][path.name] == index[path.name]['sha256']
            section, = [entry for entry in index[path.name]['sections'] if entry['report'] == 1]
            parsed = parse(path, year, section, executable)
            release = json.loads(path.with_suffix('.pdf.sidecar.json').read_text())['release']
            for output in write_table(path, year, *parsed, checksum, release):
                manifest['files'][output.name] = digest(output.read_bytes())
            save_json(manifest_path, manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
