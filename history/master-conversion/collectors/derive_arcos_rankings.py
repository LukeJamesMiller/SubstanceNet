"""Reconstruct the state rankings in DEA ARCOS retail drug summary Report 4 for 2015."""
import argparse
import csv
import json
import re
from collections import Counter
from decimal import Decimal

from pypdf import PdfReader
from census_gazetteer import SNAPSHOTS, digest, save_json
from derive_arcos_state_quarters import DRUG, HEADER, NUMBER, ROW, TERRITORIES

FILE = '2015_rpt4.pdf'
TITLE = 'CUMULATIVE DISTRIBUTION BY STATE IN GRAMS PER 100,000 POPULATION'
PAGE_HEADER = [f'ARCOS 3 - REPORT 4 {TITLE} Run Date: 03/07/2016', 'REPORTING PERIOD: 01/01/2015 TO 12/31/2015']
COLUMNS = 'RANK STATE 2010 POP TOTAL GRAMS GRAMS/100K POP'
MEASURES = {'RANK': 'rank', '2010 POP': 'persons', 'TOTAL GRAMS': 'grams', 'GRAMS/100K POP': 'grams per 100,000 population'}
TOTAL = 'U.S. GRAMS / PER 100K:'
VALUES = ' '.join([f'({NUMBER})'] * 3)
RANKED_ROW = re.compile(r'(\d+) ([A-Z. ]+) ' + VALUES)
TOTAL_ROW = re.compile(re.escape(TOTAL) + ' ' + VALUES)
EXPECTED_RECORDS = 1589
EXPECTED_TOTALS = 45


def parse_report(path):
    """Keep printed ranks and totals separate; reject any unrecognized data line."""
    records = {}
    code = name = None
    for page, content in enumerate(PdfReader(path).pages[1:], 2):
        lines = [' '.join(line.split()) for line in content.extract_text(extraction_mode='layout').splitlines() if line.strip()]
        assert lines[:2] == PAGE_HEADER
        for line in lines[2:]:
            if line == COLUMNS:
                continue
            heading = DRUG.fullmatch(line)
            if heading:
                code, name = heading.groups()
                continue
            assert code and name is not None
            total_row = TOTAL_ROW.fullmatch(line)
            if total_row:
                area = TOTAL
                cells = dict(zip(tuple(MEASURES)[1:], total_row.groups(), strict=True))
            else:
                ranked = RANKED_ROW.fullmatch(line)
                assert ranked, (page, line)
                rank, area, *values = ranked.groups()
                cells = dict(zip(MEASURES, [rank, *values], strict=True))
            key = (str(page), code, name, area)
            assert key not in records
            records[key] = cells
    assert len(records) == EXPECTED_RECORDS and sum(key[-1] == TOTAL for key in records) == EXPECTED_TOTALS
    return records


def derive(snapshot):
    """Write the observed cells and check exact reconstruction by page, drug and area."""
    directory = SNAPSHOTS / snapshot / ROW
    original = directory / FILE
    manifest_path = directory / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    checksum = digest(original.read_bytes())
    assert checksum == manifest['files'][FILE]
    release = json.loads((directory / (FILE + '.sidecar.json')).read_text())['release']
    records = parse_report(original)
    table = original.with_suffix('.long.csv')
    dictionary = {}
    counts = Counter()
    zeros = Counter()
    with table.open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(HEADER)
        for (page, code, name, area), cells in records.items():
            geography = 'national' if area == TOTAL else 'territory' if area in TERRITORIES else 'state'
            for column, raw in cells.items():
                year = '2010' if column == '2010 POP' else '2015'
                variable = f'ARCOS Report 4: {code}: {name}: {column}'
                dictionary[variable] = dict(source_name=column, drug_code=code, drug_name=name, definition=TITLE, unit=MEASURES[column])
                numeric = raw.replace(',', '')
                zeros[column] += Decimal(numeric) == 0
                counts[column] += 1
                writer.writerow((geography, area, 'not stated', year+'-01-01', year+'-12-31', variable, raw,
                                 numeric, 'observed', release, code, name, page, column))
    rebuilt = {}
    with table.open(newline='') as stream:
        for row in csv.DictReader(stream):
            key = tuple(row[field] for field in ('pdf_page', 'drug_code', 'drug_name', 'geo_code'))
            cells = rebuilt.setdefault(key, {})
            assert row['source_column'] not in cells and row['variable'] in dictionary
            cells[row['source_column']] = row['value_as_published']
    assert rebuilt == records
    dictionary_path = original.with_suffix('.variables.json')
    issues_path = original.with_suffix('.issues.json')
    save_json(dictionary_path, dictionary)
    issues = dict(source=FILE, source_sha256=checksum, records=len(records), cells=counts, zeros=zeros,
                  suppression_markers=0, area_labels=len({key[-1] for key in records}), drug_codes=len({key[1] for key in records}),
                  notes='2015 reporting period. The population column refers to 2010. National totals have no rank. Neither rates nor ranks were recalculated.')
    save_json(issues_path, issues)
    for output in (table, dictionary_path, issues_path):
        manifest['files'][output.name] = digest(output.read_bytes())
    save_json(manifest_path, manifest)
    print(issues)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
