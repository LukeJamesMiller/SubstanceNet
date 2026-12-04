"""Reconstruct historical municipio age and sex estimates using their published headings and layout."""
import argparse
import csv
from datetime import datetime
import gzip
import io
import json
import re
from zipfile import ZipFile

from pypdf import PdfReader
from census_population import MANIFEST, NUMBER, ROW, SNAPSHOTS, county_codes, digest, save_json, screen
from census_population_municipio_historical import YEARS
from inventory_municipio_characteristics import DIRECTORY
from derive_population_municipio_archives import FIELDS

LAYOUT = DIRECTORY/'cc-est2019-agesex.pdf'
DICTIONARY = 'historical-municipio-age-definitions.json'
ISSUES = 'historical-municipio-age-issues.json'


def source(path):
    """Extract the original rows, definitions, and reference dates without changing the values."""
    definitions = {}
    dates = {}
    if path.suffix == '.zip':
        with ZipFile(path) as archive:
            member, = [name for name in archive.namelist() if name.endswith('_with_ann.csv')]
            header, labels, *records = csv.reader(io.StringIO(archive.read(member).decode('latin1'), newline=''))
        offset = 3
        for name, label in zip(header[offset:], labels[offset:], strict=True):
            year, = re.findall(r'\b20\d\d\b', label)
            assert ('July 1' in label) != ('April 1' in label)
            dates[name] = year + ('-07-01' if 'July 1' in label else '-04-01')
            definitions[name] = dict(source_name=name, definition=label, unit='years' if 'Median age' in label else 'persons')
    else:
        receipt = json.loads(LAYOUT.with_suffix('.pdf.json').read_text())
        assert digest(LAYOUT.read_bytes()) == receipt['sha256']
        text = '\n'.join(page.extract_text() for page in PdfReader(LAYOUT).pages)
        with path.open(encoding='latin1', newline='') as stream:
            header, *records = csv.reader(stream)
        offset = 4
        for name in header[offset:]:
            label = re.search(r'^\s*'+name+r'\s+([^\n]+)', text, re.M)[1].strip()
            definitions[name] = dict(source_name=name, definition=label, unit='years' if 'Median age' in label else 'persons')
        for code, printed_date in re.findall(r'^\s*(\d+) = (\d+/\d+/\d{4})', text, re.M):
            dates[code] = datetime.strptime(printed_date,'%m/%d/%Y').date().isoformat()
        assert len(dates) == 12 and set(dates) == {row[3] for row in records}
    assert len(header) == len(set(header)) and len(definitions) == len(header)-offset
    return header, records, offset, definitions, dates


def derive(label):
    """Write long tables, independently reconstruct each parsed row, and verify the municipio roster."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    reports = {}
    dictionaries = {}
    for year in YEARS:
        packed = year < 2019
        name = f'PEP_{year}_PEPAGESEX.zip' if packed else 'prm-est2019-agesex.csv'
        path = directory/name
        sidecar = directory/(name+'.sidecar.json')
        receipt = json.loads(sidecar.read_text())
        assert digest(path.read_bytes()) == manifest['files'][name] == receipt['sha256']
        header, records, offset, definitions, dates = source(path)
        assert min(dates.values()) == '2010-04-01' and max(dates.values()) == f'{year}-07-01'
        receipt.update(coverage_start=min(dates.values()),coverage_end=max(dates.values()))
        table = directory/(path.stem+'.long.csv.gz')
        identifiers = set()
        count = 0
        with table.open('wb') as raw, gzip.GzipFile(fileobj=raw,mode='wb',mtime=0) as compressed, io.TextIOWrapper(compressed,encoding='utf-8',newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(FIELDS)
            for position, record in enumerate(records,1):
                identifier = record[1] if packed else '72'+record[1]
                assert re.fullmatch(r'72\d{3}',identifier)
                identifiers.add(identifier)
                descriptors = json.dumps(record[:offset],ensure_ascii=False)
                for field, value in zip(header[offset:],record[offset:],strict=True):
                    period = dates[field if packed else record[3]]
                    assert NUMBER.fullmatch(value), (field,value)
                    writer.writerow(('county',identifier,'',period,period,field,value,value,'observed',receipt['release'],position,descriptors))
                    count += 1
        assert len(identifiers) == 78 and len(records) == (78 if packed else 936)
        roster = county_codes(directory.parent/'row_01'/f'all-geocodes-v{year}.xlsx')
        with gzip.open(table,'rt',encoding='utf-8',newline='') as stream:
            cells = csv.DictReader(stream)
            for position, original in enumerate(records,1):
                rebuilt = []
                for field in header[offset:]:
                    cell = next(cells)
                    assert cell['source_record'] == str(position) and cell['variable'] == field
                    descriptors = json.loads(cell['geographic_fields_json'])
                    if not rebuilt:
                        rebuilt.extend(descriptors)
                    assert rebuilt[:offset] == descriptors
                    rebuilt.append(cell['value_as_published'])
                assert rebuilt == original
            assert next(cells,None) is None
        save_json(sidecar,receipt)
        screen(table.read_bytes())
        manifest['files'][sidecar.name] = digest(sidecar.read_bytes())
        manifest['files'][table.name] = digest(table.read_bytes())
        dictionaries[name] = dict(source_sha256=receipt['sha256'],fields=header,variables=definitions,dates=dates)
        reports[name] = dict(records=len(records),municipios=len(identifiers),observed=count,suppressed=0,
            outside_release_year_roster=sorted(identifiers-roster),geo_vintage='not established; no boundaries assigned')
        print(year,reports[name],flush=True)
    save_json(directory/DICTIONARY,dictionaries)
    save_json(directory/ISSUES,reports)
    for name in (DICTIONARY,ISSUES):
        body = (directory/name).read_bytes()
        screen(body)
        manifest['files'][name] = digest(body)
    save_json(directory/MANIFEST,manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
