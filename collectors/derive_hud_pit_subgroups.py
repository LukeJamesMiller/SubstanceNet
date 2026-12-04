"""Recover the subgroup counts from the saved District of Columbia HUD reports."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re

from pypdf import PdfReader
from derive_hud_pit_totals import COLUMNS, FIELDS, ROWS
from hud_point_in_time import ROW, SNAPSHOTS, digest, save_json, screen

TABLE = 'dc-subgroups.csv'
DICTIONARY = 'dc-subgroups-dictionary.json'
ISSUES = 'dc-subgroups-issues.json'
MANIFEST = 'manifest.json'
COUNTS = (45, 45, 45, 45, 45, 46, 54, 58, 49)  # Includes the two summary lines in the separate totals table.
PAGE_FIELDS = FIELDS + ['page', 'section', 'household_context']
SECTIONS = ('Summary ', 'Demographic summary ')
NUMBER = re.compile(r'\d{1,3}(?:,\d{3})*')
DASH = '—'


def table_rows(original):
    """Read every line inside the printed table bounds, including continuations."""
    columns = None
    for page_number, page in enumerate(PdfReader(original).pages, 1):
        section = None
        for line in page.extract_text(extraction_mode='layout').splitlines():
            text = line.strip()
            if text.startswith('* Safe Haven'):
                break
            if text.startswith(SECTIONS):
                section, suffix = text.split(':', 1)
                assert suffix.strip() in ('', 'Sheltered')
                parent = ''
            elif text.startswith('Emergency Shelter'):
                columns = re.split(r' {2,}', text)
                assert tuple(column.rstrip('*') for column in columns) == COLUMNS
            elif section and text and text != 'Sheltered':
                heading, *cells = re.split(r' {2,}', text)
                assert columns and len(cells) == len(columns), text
                if heading.startswith('Persons in households'):
                    parent = heading
                nested = heading.startswith(('Persons Age', 'Persons Over Age', 'Children Under Age'))
                assert not nested or parent
                yield page_number, section, parent if nested else '', heading, columns, cells


def derive(snapshot):
    """Write the subgroup table and reconstruct its printed rows in order."""
    directory = SNAPSHOTS / snapshot / ROW
    manifest = json.loads((directory / MANIFEST).read_text())
    dictionary = {}
    flags = Counter()
    expected = []
    totals = {}
    with (directory / TABLE).open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(PAGE_FIELDS)
        for original in sorted(directory.glob('*DC-500*.pdf')):
            receipt = json.loads(Path(str(original) + '.sidecar.json').read_text())
            checksum = digest(original.read_bytes())
            assert receipt['sha256'] == checksum == manifest['files'][original.name]
            date = receipt['coverage_start']
            year = int(date[:4])
            assert date == receipt['coverage_end'] and receipt['native_geography'].endswith('DC-500')
            printed = list(table_rows(original))
            assert len(printed) == COUNTS[year - 2017]
            totals[date] = len(printed) - len(ROWS)
            for page, section, parent, heading, columns, cells in printed:
                if heading in ROWS:
                    continue  # Already reconstructed in dc-household-and-person-totals.csv.
                expected.append((checksum, str(page), section, parent, heading, columns, cells))
                for column, cell in zip(columns, cells, strict=True):
                    pieces = [section, parent, heading, column]
                    variable = ' / '.join(filter(None, pieces))
                    numeric = cell.replace(',', '')
                    flag = 'observed'
                    if cell == DASH:
                        assert year == 2021 and column.endswith('**')
                        numeric = ''
                        flag = 'excluded_by_source'
                    else:
                        assert NUMBER.fullmatch(cell), cell
                        if column.endswith('**'):
                            flag = 'potentially_incomplete_by_source'
                    flags[flag] += 1
                    unit = 'households' if 'household type reported' in section else 'persons'
                    dictionary[variable] = dict(source_name=heading, definition=variable, unit=unit)
                    writer.writerow(['coc', 'DC-500', 'not stated', date, date, variable, cell,
                                     numeric, flag, receipt['release'], checksum, heading, column,
                                     page, section, parent])
    assert len(expected) == sum(totals.values())
    with (directory / TABLE).open() as stream:
        reader = csv.DictReader(stream)
        for checksum, page, section, parent, heading, columns, cells in expected:
            rebuilt = []
            for column in columns:
                record = next(reader)
                assert record['source_sha256'] == checksum and record['page'] == page
                assert record['section'] == section and record['household_context'] == parent
                assert record['row_heading'] == heading and record['column_heading'] == column
                assert record['geo_code'] == 'DC-500' and record['variable'] in dictionary
                rebuilt.append(record['value_as_published'])
            assert rebuilt == cells
        assert next(reader, None) is None
    save_json(directory / DICTIONARY, dictionary)
    save_json(directory / ISSUES, dict(subgroup_rows_by_count_date=totals, cells_by_flag=flags,
              suppression_markers=0, excluded_by_source='HUD excluded unsheltered and total subgroup counts in 2021. Preserve each printed dash without a numeric value.',
              caution='Counts refer to a single night in the Continuum of Care. Shelter definitions and demographic headings are report-specific. Do not sum overlapping subpopulations.'))
    for name in (TABLE, DICTIONARY, ISSUES):
        body = (directory / name).read_bytes()
        screen(body)
        manifest['files'][name] = digest(body)
    save_json(directory / MANIFEST, manifest)
    print(len(expected), flags, len(dictionary))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
