"""Read Report 1 in the 2016 and 2017 DEA ARCOS retail drug summary reports."""
import argparse
import csv
import gzip
import io
import json
import re
import subprocess
from collections import Counter
from decimal import Decimal
from tempfile import TemporaryDirectory

from census_gazetteer import SNAPSHOTS, digest, save_json
from derive_arcos_later_combined import build_extractor, PAGE_INDEX
from derive_arcos_state_quarters import NUMBER, PERIODS, ROW, TERRITORIES
from derive_arcos_zip_prefixes import COLUMNS, COLUMN_LINE, DRUG, STATE, TABLE_COLUMNS, TITLE, TOTAL

EXPECTED = {2016: (19865, 1537), 2017: (21004, 1597)}
SUBTOTAL_ONLY = {2016: set(), 2017: {('9668', 'MINNESOTA'), ('9801', 'GUAM')}}
PREFIX = re.compile(r'\d{1,3}')
MEASURE = re.compile(NUMBER)
FUSED_HEADING = COLUMN_LINE.replace('4 TOTAL', '4TOTAL')


def parse(path, section, year, executable):
    """Consume complete pages. A state or drug may continue across a page break."""
    pages = subprocess.check_output([executable, path], text=True).split('\f')
    records = []
    unusual = []
    state = code = name = None
    closed_blocks = set()
    prefix_keys = set()
    for page in range(section['first_page'], section['last_page'] + 1):
        lines = [' '.join(line.split()) for line in pages[page-1].splitlines() if line.strip()]
        assert 'ARCOS 3 - REPORT 1' in lines[0] and f'01/01/{year} TO 12/31/{year}' in lines[0]
        assert lines[1] == TITLE
        body = iter(lines[2:])
        for line in body:
            if line == COLUMN_LINE:
                continue
            if year == 2017 and line == FUSED_HEADING:
                unusual.append((page, line))
                continue
            heading = DRUG.fullmatch(line)
            if heading:
                code, name = heading.groups()
                state = None
                continue
            region = STATE.fullmatch(line)
            if region:
                state = region.group(1)
                continue
            label, *values = line.split()
            assert state and code and name is not None
            block = (code, state)
            assert block not in closed_blocks
            if label == TOTAL:
                closed_blocks.add(block)
                # Two annual quantities are printed below the subtotal row.
                if len(values) == len(COLUMNS) - 1:
                    values.append(next(body))
            else:
                assert PREFIX.fullmatch(label) and (code, state, label) not in prefix_keys
                prefix_keys.add((code, state, label))
            assert len(values) == len(COLUMNS) and all(MEASURE.fullmatch(raw) for raw in values), (page, line)
            records.append((str(page), code, name, state, label, values))
    assert (len(prefix_keys), len(closed_blocks)) == EXPECTED[year]
    prefix_blocks = {(code, state) for code, state, label in prefix_keys}
    assert prefix_blocks <= closed_blocks and closed_blocks - prefix_blocks == SUBTOTAL_ONLY[year]
    return records, unusual


def write_table(path, year, records, release, checksum, unusual):
    """Preserve every prefix string, all four quarters, and the printed annual quantity."""
    table = path.with_suffix('.rpt1.long.csv.gz')
    variables = path.with_suffix('.rpt1.variables.json')
    issues = path.with_suffix('.rpt1.issues.json')
    dictionary = {}
    widths = Counter()
    zeros = 0
    subtotals = {}
    with table.open('wb') as target, gzip.GzipFile(filename='', fileobj=target, mode='wb', mtime=0) as packed:
        with io.TextIOWrapper(packed, encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(TABLE_COLUMNS)
            for page, code, name, state, label, values in records:
                geography, identifier = 'zip_prefix', label
                if label == TOTAL:
                    geography = 'territory' if state in TERRITORIES else 'state'
                    identifier = state
                else:
                    widths[len(label)] += 1
                variable = f'ARCOS Report 1: {code}: {name}'
                dictionary[variable] = dict(source_name=name, definition=TITLE, drug_code=code, unit='grams')
                for heading, (start, end), raw in zip(COLUMNS, PERIODS, values, strict=True):
                    numeric = raw.replace(',', '')
                    zeros += Decimal(numeric) == 0
                    if label == TOTAL:
                        subtotals[(code, state, heading)] = Decimal(numeric)
                    writer.writerow((geography, identifier, 'not stated', f'{year}-{start}', f'{year}-{end}', variable,
                                     raw, numeric, 'observed', release, code, name, page, heading, state, label))
    with gzip.open(table, 'rt', newline='') as stream:
        reader = csv.DictReader(stream)
        for page, code, name, state, label, values in records:
            for heading, raw in zip(COLUMNS, values, strict=True):
                cell = next(reader)
                assert (cell['pdf_page'], cell['drug_code'], cell['drug_name'], cell['source_state'], cell['source_zip_column'],
                        cell['source_column'], cell['value_as_published']) == (page, code, name, state, label, heading, raw)
                assert cell['geo_code'] == (state if label == TOTAL else label)
                assert cell['variable'] in dictionary and cell['value_flag'] == 'observed'
        assert next(reader, None) is None
    # Both reports publish these state-level cells. Compare them without reconciling differences.
    state_values = {}
    with path.with_suffix('.rpt2.long.csv').open(newline='') as stream:
        for cell in csv.DictReader(stream):
            if cell['geo_type'] != 'national':
                key = (cell['drug_code'], cell['geo_code'], cell['source_column'])
                assert key not in state_values
                state_values[key] = Decimal(cell['value'])
    common = subtotals.keys() & state_values.keys()
    save_json(variables, dictionary)
    save_json(issues, dict(source=path.name, source_sha256=checksum, records=len(records), cells=len(records)*len(COLUMNS),
                           subtotal_without_prefix=sorted(SUBTOTAL_ONLY[year]), prefix_width_counts=dict(widths), printed_zeros=zeros, suppression_markers=0, unusual_text=unusual,
                           shared_subtotal_cells=len(common), unequal=sum(subtotals[key] != state_values[key] for key in common),
                           only_report_1=len(subtotals.keys()-common), only_report_2=len(state_values.keys()-common),
                           notes='Printed prefix strings are not padded. These are not county codes. Printed subtotals and annual values are retained without recomputation.'))
    return table, variables, issues


def derive(label):
    """Verify each input and register the reconstructed outputs in the snapshot."""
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
            section, = [entry for entry in index[path.name]['sections'] if entry['report'] == 1]
            release = json.loads(path.with_suffix('.pdf.sidecar.json').read_text())['release']
            records, unusual = parse(path, section, year, executable)
            for output in write_table(path, year, records, release, checksum, unusual):
                manifest['files'][output.name] = digest(output.read_bytes())
            save_json(manifest_path, manifest)
            print(year, len(records), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
