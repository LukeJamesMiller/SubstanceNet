"""Reconstruct each national SAIPE workbook and compare its measures to the text edition."""
import argparse
from collections import Counter
import csv
from decimal import Decimal
import gzip
import io
import json
import re

from derive_saipe_text import SNAPSHOTS, ROW, digest, measures, save_json
from read_continuum_workbooks import read_xls

TABLE = 'national-workbooks.long.csv.gz'
DICTIONARY = 'national-workbooks.variables.json'
ISSUES = 'national-workbooks.issues.json'
LAYOUT = 'national-workbooks.layout.json'
HEADER_ROWS = 4
GEO_FIELDS = ('state_field','county_field','postal_field','name_field')
COLUMNS = ('geo_type','geo_code','geo_vintage','period_start','period_end','variable','value_as_published',
           'value','value_flag','source_release',*GEO_FIELDS,'native_type')


def read_sheet(path):
    """Require the single published sheet and all 31 columns."""
    sheets = read_xls(path)
    assert len(sheets) == 1
    name, rows = next(iter(sheets.items()))
    assert name.lower() == path.stem.lower() and all(len(row) == 31 for row in rows)
    return name, rows


def generate(source, rows, year, writer, fields):
    """Keep the workbook cells typed and compare native measure pairs without replacement."""
    text_rows = {}
    for line in source.with_suffix('.txt').read_text(encoding='ascii').splitlines():
        key = (line[:2].strip().zfill(2),line[3:6].strip().zfill(3))
        assert key not in text_rows
        text_rows[key] = line
    counts = Counter()
    for row in rows[HEADER_ROWS:]:
        state, county, postal, area = row[:4]
        assert re.fullmatch(r'\d{2}',state) and re.fullmatch(r'\d{3}',county)
        code = state if county == '000' else state + county
        geography = 'county' if county != '000' else ('nation' if state == '00' else 'state')
        line = text_rows.pop((state,county))
        for (name, field), cell in zip(fields.items(),row[4:],strict=True):
            published = str(cell)
            text = line[field['start']-1:field['stop']].strip()
            numeric = isinstance(cell,(int,float))
            assert numeric or cell == '.', (source,name,cell)
            flag = 'modeled_by_source' if numeric else 'dot_in_source'
            if text in ('','.') or not numeric:
                category = f'workbook_{"number" if numeric else "dot"}_text_{text or "blank"}'
            elif Decimal(text) == Decimal(published):
                category = 'numbers_equal'
            else:
                category = 'numbers_differ'
            counts[category] += 1
            writer.writerow((geography,code,'not stated',year+'-01-01',year+'-12-31',name,published,
                             published if numeric else '',flag,year,state,county,postal,area,type(cell).__name__))
    assert not text_rows
    return counts


def reconstruct(table, sources, layout, fields):
    """Read the emitted CSV back into typed workbook rows and compare every cell."""
    with gzip.open(table,'rt',newline='') as stream:
        reader = csv.DictReader(stream)
        for source in sources:
            sheet, original = read_sheet(source)
            headers = layout[source.name]
            assert headers['sheet'] == sheet and headers['header_rows'] == original[:HEADER_ROWS]
            for expected in original[HEADER_ROWS:]:
                rebuilt = []
                for variable in fields:
                    item = next(reader)
                    assert item['variable'] == variable and item['source_release'] == '20'+source.name[3:5]
                    geography = [item[field] for field in GEO_FIELDS]
                    assert geography == expected[:4]
                    if not rebuilt:
                        rebuilt.extend(geography)
                    token = item['value_as_published']
                    convert = {'int':int,'float':float,'str':str}[item['native_type']]
                    rebuilt.append(convert(token))
                assert rebuilt == expected
        assert next(reader,None) is None


def derive(label):
    """Check both input formats, reconstruct workbooks and register the results."""
    directory = SNAPSHOTS / label / ROW
    manifest = json.loads((directory/'manifest.json').read_text())
    fields = measures()
    variables = {}
    layout = {}
    issues = {}
    hashes = {}
    sources = sorted(directory.glob('*.xls'))
    assert sources
    with gzip.GzipFile(directory/TABLE,'wb',compresslevel=3,mtime=0) as archive, io.TextIOWrapper(archive,newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(COLUMNS)
        for source in sources:
            for path in (source,source.with_suffix('.txt')):
                hashes[path.name] = digest(path.read_bytes())
                assert hashes[path.name] == manifest['files'][path.name]
            year = '20'+source.name[3:5]
            sheet, rows = read_sheet(source)
            layout[source.name] = dict(sheet=sheet,header_rows=rows[:HEADER_ROWS])
            for (name,field),heading in zip(fields.items(),rows[3][4:],strict=True):
                definition = dict(source_name=heading,source_definition=field['source_definition'],unit=field['unit'])
                assert variables.setdefault(name,definition) == definition
            issues[source.name] = generate(source,rows,year,writer,fields)
            print(f'{label}: compared {source.name}',flush=True)
    save_json(directory/LAYOUT,layout)
    reconstruct(directory/TABLE,sources,json.loads((directory/LAYOUT).read_text()),variables)
    save_json(directory/DICTIONARY,variables)
    save_json(directory/ISSUES,dict(source_sha256=hashes,paired_measure_counts=issues,
        dot_in_source='Literal dot; not replaced by an inferred value or classified as suppression.',
        date_discrepancy='The 2015 workbook states December 2016; the Census method citation states November 2016. Both precede January 2017.',
        geography='All paired state and county fields match the text file. Boundary vintage is not stated.'))
    for name in (TABLE,DICTIONARY,ISSUES,LAYOUT):
        manifest['files'][name] = digest((directory/name).read_bytes())
    save_json(directory/'manifest.json',manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
