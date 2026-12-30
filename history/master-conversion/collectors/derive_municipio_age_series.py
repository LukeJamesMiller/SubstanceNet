"""Reconstruct municipio age-and-sex series using their edition-specific Census layouts."""
import argparse
import csv
from datetime import datetime
import gzip
import io
import json
import re

from pypdf import PdfReader
from census_population import MANIFEST, NUMBER, ROW, SNAPSHOTS, county_codes, digest, save_json, screen
from derive_population_municipio_archives import FIELDS
from municipio_age_layouts import DIRECTORY, PRODUCTS, YEARS

DICTIONARY = 'municipio-age-series-definitions.json'
ISSUES = 'municipio-age-series-issues.json'
DATE_LINE = re.compile(r'^\s*(\d+) = (\d/\d/\d{3}\s?\d) ([^\n]+)', re.M)
BOUNDARY = re.compile(r'geographic boundaries for (?:the|these) \d{4} population estimates(?: series)? are as of January 1, (\d{4})')


def interpret(layout, measures, *, require_boundary=True):
    """Read age measures, date key and geographic reference from this edition, not its filename."""
    checksum = digest(layout.read_bytes())
    assert checksum == json.loads(layout.with_suffix('.pdf.json').read_text())['sha256']
    text = '\n'.join(page.extract_text() for page in PdfReader(layout).pages)
    definitions = {}
    for field in measures:
        definition, = re.findall(r'^ *'+field+r'[ \t]+([^\n]+)', text, re.M)
        definitions[field] = dict(source_name=field,definition=definition.strip(),unit='years' if field.startswith('MEDIAN_AGE') else 'persons')
    dates = {}
    for code, printed_date, description in DATE_LINE.findall(text):
        assert code not in dates
        date = datetime.strptime(printed_date.replace(' ',''),'%m/%d/%Y').date().isoformat()
        dates[code] = dict(date=date,description=description.strip())
    boundaries = BOUNDARY.findall(' '.join(text.split()))
    assert len(boundaries) == 1 or (not require_boundary and not boundaries)
    boundary = boundaries[0] if boundaries else ""
    return dict(layout=layout.name,layout_sha256=checksum,variables=definitions,dates=dates,boundary_year=boundary)


def derive_file(directory, files, year, product, municipio_directory=False):
    """Write numeric cells with all source coordinates, then rebuild each source record."""
    prefix = 'prm' if year == 2020 else 'cc'
    stem = f'{prefix}-est{year}-{product}'
    name = stem.upper()+'.csv' if year == 2020 else stem+'-72.csv'
    short_layout = year == 2020 and not municipio_directory
    if municipio_directory:
        assert year == 2020 and product == 'agesex'
        name = 'municipios-'+name
    original = directory/name
    receipt = json.loads((directory/(name+'.sidecar.json')).read_text())
    assert digest(original.read_bytes()) == files[name] == receipt['sha256']
    grouped = product == 'agesex'
    offset = 4 if grouped else 7
    with original.open(encoding='latin1' if grouped else 'utf-8-sig',newline='') as stream:
        header,*records = csv.reader(stream)
    trailing_empty_lines = 0
    while records and records[-1] == []:
        records.pop()
        trailing_empty_lines += 1
    measures = header[offset:]
    metadata = interpret(DIRECTORY/(stem+'.pdf'),measures)
    metadata.update(fields=header,source_sha256=receipt['sha256'])
    dates = metadata['dates']
    vintage = metadata['boundary_year']
    roster = county_codes(directory.parent/'row_01'/f'all-geocodes-v{vintage}.xlsx')
    territories = {code for code in roster if code.startswith('72')}
    assert len(territories) == 78
    identifiers = set()
    coordinates = set()
    seen_dates = set()
    table = directory/(original.stem+'.long.csv.gz')
    with table.open('wb') as raw, gzip.GzipFile(fileobj=raw,mode='wb',mtime=0) as compressed, io.TextIOWrapper(compressed,encoding='utf-8',newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(FIELDS)
        for position, record in enumerate(records,1):
            code = record[1 if grouped else 2]
            assert re.fullmatch(r'\d{1,3}',code) and record[0] in ('50','050')
            identifier = '72'+code.zfill(3)  # Composite GEOID; raw component stays in source descriptors.
            date_code = record[3 if grouped else 5]
            coordinate = (identifier,date_code,'' if grouped else record[6])
            assert coordinate not in coordinates and (grouped or record[1] == '72')
            coordinates.add(coordinate)
            identifiers.add(identifier)
            seen_dates.add(date_code)
            # The counties-directory 2020 file lacks code 14 from the July-updated layout.
            # Code 13 has no independently established month in this shorter file.
            date = '' if short_layout and date_code == '13' else dates[date_code]['date']
            descriptors = json.dumps(record[:offset],ensure_ascii=False)
            for field,value in zip(measures,record[offset:],strict=True):
                assert NUMBER.fullmatch(value),(field,value)
                writer.writerow(('county',identifier,vintage,date,date,field,value,value,'observed',receipt['release'],position,descriptors))
    expected_dates = set(dates) - ({'14'} if short_layout else set())
    assert seen_dates == expected_dates and identifiers == territories
    assert len(records) == 78*len(seen_dates)*(1 if grouped else 86)
    with gzip.open(table,'rt',encoding='utf-8',newline='') as stream:
        cells = csv.DictReader(stream)
        for position, original_row in enumerate(records,1):
            rebuilt = []
            for field in measures:
                cell = next(cells)
                descriptors = json.loads(cell['geographic_fields_json'])
                assert cell['source_record'] == str(position) and cell['variable'] == field
                if not rebuilt:
                    rebuilt.extend(descriptors)
                assert rebuilt[:offset] == descriptors
                rebuilt.append(cell['value_as_published'])
            assert rebuilt == original_row
        assert next(cells,None) is None
    screen(gzip.decompress(table.read_bytes()))
    files[table.name] = digest(table.read_bytes())
    issues = dict(records=len(records),trailing_empty_lines=trailing_empty_lines,measure_cells=len(records)*len(measures),explicit_suppressions=0,
        missing_cells=0,municipios=78,boundary_year=vintage,unmatched_county_codes=[],date_codes=len(seen_dates),
        unresolved_period_records=78 if short_layout else 0)
    if short_layout:
        issues['date_limitation'] = 'July-updated layout has 14 codes. The counties-directory CSV has only 13. Leave code 13 undated pending a matching file layout.'
        receipt['coverage_end'] = '2020; final month not verified for code 13'
        receipt_path = directory/(name+'.sidecar.json')
        save_json(receipt_path,receipt)
        files[receipt_path.name] = digest(receipt_path.read_bytes())
    print(name,issues,flush=True)
    return name,metadata,issues


def derive(label):
    """Register the checked tables separately from the Census originals."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    definitions = {}
    issues = {}
    for year in YEARS:
        for product in PRODUCTS:
            if product == 'syasex' and year < 2023:
                continue
            name,metadata,report = derive_file(directory,manifest['files'],year,product)
            definitions[name] = metadata
            issues[name] = report
    for name,document in ((DICTIONARY,definitions),(ISSUES,issues)):
        save_json(directory/name,document)
        body = (directory/name).read_bytes()
        screen(body)
        manifest['files'][name] = digest(body)
    save_json(directory/MANIFEST,manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
