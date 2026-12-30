"""Reconstruct the household and person totals from the first page of each DC report."""
import argparse
import csv
import json
from pathlib import Path
import re

from pypdf import PdfReader
from hud_point_in_time import ROW, SNAPSHOTS, digest, save_json, screen

OUTPUT = 'dc-household-and-person-totals.csv'
DICTIONARY = 'dc-totals-dictionary.json'
ISSUES = 'dc-totals-issues.json'
FIELDS = 'geo_type geo_code geo_vintage period_start period_end variable value_as_published value value_flag source_release source_sha256 row_heading column_heading'.split()
ROWS = ('Total Homeless Households', 'Total Homeless Persons')
COLUMNS = ('Emergency Shelter', 'Transitional Housing', 'Unsheltered', 'Total')


def derive(label):
    """Use the printed headings including footnote marks, not a common shelter definition."""
    directory = SNAPSHOTS/label/ROW
    manifest = directory/'manifest.json'
    metadata = json.loads(manifest.read_text())
    records = []
    expected = []
    variables = {}
    for original in sorted(directory.glob('*DC-500*.pdf')):
        receipt = json.loads(Path(str(original)+'.sidecar.json').read_text())
        assert digest(original.read_bytes()) == receipt['sha256']
        lines = PdfReader(original).pages[0].extract_text(extraction_mode='layout').splitlines()
        columns = next(re.split(r' {2,}', line.strip()) for line in lines if line.strip().startswith('Emergency Shelter'))
        assert tuple(column.rstrip('*') for column in columns) == COLUMNS
        for heading in ROWS:
            matches = [line.strip().split() for line in lines if line.strip().startswith(heading+' ')]
            assert len(matches) == 1
            cells = matches[0][len(heading.split()):]
            assert len(cells) == len(columns)
            for column,cell in zip(columns,cells,strict=True):
                assert re.fullmatch(r'\d{1,3}(?:,\d{3})*',cell)
                variable = heading+' / '+column
                flagged = column.endswith('**')
                variables[variable] = dict(source_name=variable,unit=heading.split()[-1].lower(),definition='Printed row total by column category. Retain the footnote in its report.')
                records.append(['coc','DC-500','not stated',receipt['coverage_start'],receipt['coverage_end'],variable,cell,cell.replace(',',''),'potentially_incomplete_by_source' if flagged else 'observed',receipt['release'],receipt['sha256'],heading,column])
            expected.append((receipt['sha256'],heading,columns,cells))
    output = directory/OUTPUT
    with output.open('w',newline='') as stream:
        writer = csv.writer(stream,lineterminator='\n'); writer.writerow(FIELDS); writer.writerows(records)
    with output.open() as stream:
        parsed = iter(csv.DictReader(stream))
        for checksum,heading,columns,cells in expected:
            rebuilt = []
            for column in columns:
                record = next(parsed)
                assert (record['source_sha256'],record['row_heading'],record['column_heading']) == (checksum,heading,column)
                assert record['variable'] in variables and record['geo_code'] == 'DC-500'
                rebuilt.append(record['value_as_published'])
            assert rebuilt == cells
        assert next(parsed,None) is None
    save_json(directory/DICTIONARY,variables)
    save_json(directory/ISSUES,dict(reconstructed_rows=len(expected),measure_cells=len(records),suppressed_in_totals=0,scope='Two summary lines only; subgroup cells remain in the original reports.',potentially_incomplete_by_source='HUD cautions that 2021 unsheltered and total counts may be missing data. Printed counts are retained.',category_break='Safe Haven is included in transitional housing in 2017–2024 and in emergency shelter in 2025.'))
    for name in (OUTPUT,DICTIONARY,ISSUES):
        body = (directory/name).read_bytes(); screen(body); metadata['files'][name] = digest(body)
    save_json(manifest,metadata)
    print(len(expected),len(records),len(variables))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
