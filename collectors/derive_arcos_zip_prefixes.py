"""Reconstruct the 2015 DEA ARCOS distribution tables for three-digit ZIP prefixes."""
import argparse
import csv
import gzip
import io
import json
import re
import time
from decimal import Decimal

from pypdf import PdfReader
from census_gazetteer import SNAPSHOTS, digest, save_json
from derive_arcos_state_quarters import HEADER, HEADINGS, NUMBER, PERIODS, ROW, TERRITORIES

FILE = '2015_rpt1.pdf'
TITLE = 'RETAIL DRUG DISTRIBUTION BY ZIP CODE WITHIN STATE BY GRAMS WT'
PAGE_HEADER = [f'ARCOS 3 - REPORT 1 {TITLE} Run Date: 03/07/2016', 'REPORTING PERIOD: 01/01/2015 TO 12/31/2015']
COLUMNS = HEADINGS[2]
COLUMN_LINE = 'ZIP CODE ' + ' '.join(COLUMNS)
DRUG = re.compile(r'DRUG CODE:\s*(\d{4}[A-Z]?)\s*DRUG NAME:\s*(.*)')
STATE = re.compile(r'STATE:\s*([A-Z ]+)')
PREFIX = re.compile(r'\d{3}')
TOTAL = 'TOTAL'
TABLE_COLUMNS = HEADER + ('source_state', 'source_zip_column')
EXPECTED_PREFIX_ROWS = 19708
EXPECTED_SUBTOTAL_ROWS = 1497
PAGE_INTERVAL = 100


def parse_report(original):
    """Follow the printed state and drug across page breaks, never filling an absent ZIP."""
    records = {}
    state = code = name = None
    started = time.monotonic()
    for page_number, page in enumerate(PdfReader(original).pages[1:], 2):
        if page_number % PAGE_INTERVAL == 0:
            print(f'{time.monotonic()-started:.1f}s: reading page {page_number}', flush=True)
        lines = [' '.join(line.split()) for line in page.extract_text(extraction_mode='layout').splitlines() if line.strip()]
        assert lines[:2] == PAGE_HEADER
        body = iter(lines[2:])
        for line in body:
            if line == COLUMN_LINE:
                continue
            drug_heading = DRUG.fullmatch(line)
            if drug_heading:
                code, name = drug_heading.groups()
                state = None
                continue
            state_heading = STATE.fullmatch(line)
            if state_heading:
                state = state_heading.group(1)
                continue
            prefix, *values = line.split()
            assert state and code and name is not None
            assert PREFIX.fullmatch(prefix) or prefix == TOTAL, (page_number, line)
            # Two printed subtotals wrap the annual cell onto the following line.
            if prefix == TOTAL and len(values) == len(COLUMNS)-1:
                values.append(next(body))
            assert len(values) == len(COLUMNS) and all(re.fullmatch(NUMBER, raw) for raw in values), (page_number, line)
            key = (str(page_number), code, name, state, prefix)
            assert key not in records
            records[key] = values
    totals = sum(key[-1] == TOTAL for key in records)
    assert totals == EXPECTED_SUBTOTAL_ROWS and len(records)-totals == EXPECTED_PREFIX_ROWS
    return records


def derive(label):
    """Write the long table and verify each reconstructed wide record against the PDF parse."""
    directory = SNAPSHOTS / label / ROW
    path = directory / FILE
    manifest_path = directory / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    checksum = digest(path.read_bytes())
    assert checksum == manifest['files'][FILE]
    release = json.loads((directory / (FILE+'.sidecar.json')).read_text())['release']
    records = parse_report(path)
    table = path.with_suffix('.long.csv.gz')
    dictionary = {}
    zeros = 0
    with table.open('wb') as raw_stream, gzip.GzipFile(filename='', fileobj=raw_stream, mode='wb', mtime=0) as packed:
        with io.TextIOWrapper(packed, encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(TABLE_COLUMNS)
            for (page, code, name, state, prefix), values in records.items():
                geography = 'zip_prefix'
                area = prefix
                if prefix == TOTAL:
                    geography = 'territory' if state in TERRITORIES else 'state'
                    area = state
                variable = f'ARCOS Report 1: {code}: {name}'
                dictionary[variable] = dict(source_name=name, definition=TITLE, drug_code=code, unit='grams')
                for heading, (start, end), raw in zip(COLUMNS, PERIODS, values, strict=True):
                    numeric = raw.replace(',', '')
                    zeros += Decimal(numeric) == 0
                    writer.writerow((geography, area, 'not stated', '2015-'+start, '2015-'+end, variable, raw, numeric,
                                     'observed', release, code, name, page, heading, state, prefix))
    rebuilt = {}
    with gzip.open(table, 'rt', newline='', encoding='utf-8') as stream:
        for cell in csv.DictReader(stream):
            key = tuple(cell[field] for field in ('pdf_page','drug_code','drug_name','source_state','source_zip_column'))
            values = rebuilt.setdefault(key, [])
            assert cell['source_column'] == COLUMNS[len(values)] and cell['variable'] in dictionary
            assert cell['geo_code'] == (key[-2] if key[-1] == TOTAL else key[-1])
            values.append(cell['value_as_published'])
    assert records == rebuilt
    dictionary_path = path.with_suffix('.variables.json')
    issues_path = path.with_suffix('.issues.json')
    save_json(dictionary_path, dictionary)
    issues = dict(source=FILE, source_sha256=checksum, prefix_rows=EXPECTED_PREFIX_ROWS, subtotal_rows=EXPECTED_SUBTOTAL_ROWS,
                  records=len(records), cells=len(records)*len(COLUMNS), drug_codes=len(dictionary), printed_zeros=zeros,
                  states_and_equivalents=len({key[-2] for key in records}), leading_zero_rows=sum(key[-1].startswith('0') for key in records),
                  suppression_markers=0, note='ZIP prefixes within states, not full ZIP codes or counties. State subtotals and annual totals are printed observations. Unlisted combinations remain absent.')
    save_json(issues_path, issues)
    for output in (table, dictionary_path, issues_path):
        manifest['files'][output.name] = digest(output.read_bytes())
    save_json(manifest_path, manifest)
    print(issues)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
