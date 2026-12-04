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
COLUMN_TOLERANCE = 12
DASH = '—'
CARRYOVER_NOTE = ('†{code} conducted a sheltered-only count in 2022, and a partial unsheltered count in 2021. '
                  'Unsheltered totals are carried over from 2021 and as a result demographic sub-totals may not sum to reported population total.')
NO_UNSHELTERED_COUNT = ('**{code} did not conduct an unsheltered count in {year}, '
                        'for this reason no population by age subtotals are available for persons over age 24.')


def table_rows(original, carryover_notes):
    """Read every line inside the printed table bounds, including continuations."""
    columns = None
    for page_number, page in enumerate(PdfReader(original).pages, 1):
        section = None
        for line in page.extract_text(extraction_mode='layout').splitlines():
            text = line.strip()
            if text.startswith('†'):
                code = original.name.split('_')[3][:6]
                expected_note = CARRYOVER_NOTE.format(code=code)
                assert original.name.endswith('_2022.pdf') and text.startswith(expected_note)
                carryover_notes[original.name] = expected_note
                break
            if text.startswith('* Safe Haven'):
                break
            if text.startswith(SECTIONS):
                section, suffix = text.split(':', 1)
                assert suffix.strip() in ('', 'Sheltered')
                parent = ''
            elif text.startswith('Emergency Shelter'):
                columns = re.split(r' {2,}', text)
                centers = [line.index(column) + len(column) / 2 for column in columns]
                assert tuple(column.rstrip('*') for column in columns) == COLUMNS
            elif section and text and text != 'Sheltered':
                heading, *cells = re.split(r' {2,}', text)
                # A partially blank row needs layout positions, not left-packed values.
                if columns and len(cells) < len(columns):
                    assert heading in ('Children of Parenting Youth', 'Victims of Domestic Violence'), text
                    positioned = [''] * len(columns)
                    offset = line.index(heading) + len(heading)
                    for cell in cells:
                        start = line.index(cell, offset)
                        offset = start + len(cell)
                        distances = [abs(start + len(cell) / 2 - center) for center in centers]
                        index = distances.index(min(distances))
                        assert distances[index] < COLUMN_TOLERANCE and not positioned[index]
                        positioned[index] = cell
                    cells = positioned
                assert columns and len(cells) == len(columns), text
                if heading.startswith('Persons in households'):
                    parent = heading
                nested = heading.startswith(('Persons Age', 'Persons Over Age', 'Children Under Age'))
                assert not nested or parent
                yield page_number, section, parent if nested else '', heading, columns, cells


def derive(snapshot, regional=False, regional_year=2023):
    """Write the subgroup table and reconstruct its printed rows in order."""
    directory = SNAPSHOTS / snapshot / ROW
    manifest = json.loads((directory / MANIFEST).read_text())
    table, dictionary_name, issues = (TABLE, DICTIONARY, ISSUES)
    if regional:
        table, dictionary_name, issues = (name.replace("dc-subgroups", "regional-counts" if regional_year == 2023 else f"regional-counts-{regional_year}") for name in (TABLE, DICTIONARY, ISSUES))
    dictionary = {}
    flags = Counter()
    expected = []
    totals = {}
    count_notes = {}
    carryover_notes = {}
    with (directory / table).open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(PAGE_FIELDS)
        for original in sorted(directory.glob('*.pdf')):
            if ('DC-500' in original.name) == regional:
                continue
            if regional and not original.name.endswith(f'_{regional_year}.pdf'):
                continue
            receipt = json.loads(Path(str(original) + '.sidecar.json').read_text())
            checksum = digest(original.read_bytes())
            assert receipt['sha256'] == checksum == manifest['files'][original.name]
            date = receipt['coverage_start']
            year = int(receipt['release'].split()[1])  # Table layout follows the edition, not the count date.
            code = receipt['native_geography'].split(': ')[1]
            assert date == receipt['coverage_end'] and code in original.name
            printed = list(table_rows(original, carryover_notes))
            note = None
            if year != 2021 and any(column.endswith('**') for column in printed[0][-2]):
                note = NO_UNSHELTERED_COUNT.format(code=code, year=year)
                page_text = PdfReader(original).pages[0].extract_text(extraction_mode='layout')
                if note not in page_text:
                    assert year in (2024, 2025) and not any(line.lstrip().startswith("**") for line in page_text.splitlines()), original.name
                    note = "Double asterisk printed without a matching note on the first page."
                count_notes[original.name] = note
            assert len(printed) == COUNTS[year - 2017]
            totals[code+" / "+date if regional else date] = len(printed) if regional else len(printed) - len(ROWS)
            for page, section, parent, heading, columns, cells in printed:
                if not regional and heading in ROWS:
                    continue  # Already reconstructed in dc-household-and-person-totals.csv.
                expected.append((code,checksum, str(page), section, parent, heading, columns, cells))
                for column, cell in zip(columns, cells, strict=True):
                    pieces = [section, parent, heading, column]
                    variable = ' / '.join(filter(None, pieces))
                    numeric = cell.replace(',', '')
                    flag = 'observed'
                    if cell == '':
                        flag = 'missing_in_source'
                    elif cell == '-' and note:
                        assert column.endswith('**') and heading.startswith(('Persons Age', 'Persons Over Age'))
                        numeric = ''
                        flag = 'unexplained_dash' if note.startswith('Double asterisk') else 'unavailable_age_subtotal'
                    elif cell == DASH:
                        assert year == 2021 and column.endswith('**')
                        numeric = ''
                        flag = 'excluded_by_source'
                    else:
                        assert NUMBER.fullmatch(cell), cell
                        if column.endswith('**'):
                            flag = 'count_note_in_source' if note else 'potentially_incomplete_by_source'
                            if note and note.startswith('Double asterisk'):
                                flag = 'unexplained_column_annotation'
                    if original.name in carryover_notes and column in ('Unsheltered', 'Total') and numeric:
                        assert flag == 'observed'
                        flag = 'report_has_carryover_note'
                    flags[flag] += 1
                    unit = 'households' if 'household type reported' in section else 'persons'
                    dictionary[variable] = dict(source_name=heading, definition=variable, unit=unit)
                    writer.writerow(['coc', code, 'not stated', date, date, variable, cell,
                                     numeric, flag, receipt['release'], checksum, heading, column,
                                     page, section, parent])
    assert len(expected) == sum(totals.values())
    with (directory / table).open() as stream:
        reader = csv.DictReader(stream)
        for code,checksum, page, section, parent, heading, columns, cells in expected:
            rebuilt = []
            for column in columns:
                record = next(reader)
                assert record['source_sha256'] == checksum and record['page'] == page
                assert record['section'] == section and record['household_context'] == parent
                assert record['row_heading'] == heading and record['column_heading'] == column
                assert record['geo_code'] == code and record['variable'] in dictionary
                rebuilt.append(record['value_as_published'])
            assert rebuilt == cells
        assert next(reader, None) is None
    save_json(directory / dictionary_name, dictionary)
    save_json(directory / issues, dict(rows_by_count_date=totals, cells_by_flag=flags,
              suppression_markers=0, count_notes=count_notes, carryover_notes=carryover_notes, report_has_carryover_note="Unsheltered or total count in a report that carries forward unsheltered totals. Not all subgroup cells are identified as carried forward.", unexplained_column_annotation="Numeric count under a double asterisk without a matching explanation on page one.", unexplained_dash="Printed hyphen under an unexplained double asterisk; no numeric value assigned.", unavailable_age_subtotal='Printed hyphen: no population by age subtotal is available.', count_note_in_source='Printed numeric count in a column carrying the report-specific unsheltered count note.', excluded_by_source='HUD excluded unsheltered and total subgroup counts in 2021. Preserve each printed dash without a numeric value.',
              caution='Counts refer to a single night in the Continuum of Care. Shelter definitions and demographic headings are report-specific. Do not sum overlapping subpopulations.'))
    for name in (table, dictionary_name, issues):
        body = (directory / name).read_bytes()
        screen(body)
        manifest['files'][name] = digest(body)
    save_json(directory / MANIFEST, manifest)
    print(len(expected), flags, len(dictionary))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('--regional', action='store_true')
    parser.add_argument('--regional-year', type=int, choices=range(2017, 2026), default=2023)
    arguments = parser.parse_args()
    derive(arguments.snapshot, arguments.regional, arguments.regional_year)
