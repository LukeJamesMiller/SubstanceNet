"""Verify the date spans and geography in the Census population supplement originals."""
import argparse
from collections import Counter
import csv
from datetime import datetime
import io
import json
import re
from xml.etree import ElementTree
from zipfile import ZipFile

from census_population_supplement import INVENTORY, MANIFEST, ROW, SNAPSHOTS, digest, save_json

OUTPUT = 'municipio-and-intercensal-coverage.json'
SPAN = re.compile(r'((?:July|April) 1, \d{4}) to ((?:July|April) 1, \d{4})',re.I)
NUMBER = re.compile(r'-?\d+(?:\.\d+)?')


def summaries(name, path):
    """Inspect population rows, not metadata lines, and count markers without inferring values."""
    markers = Counter()
    if name.endswith('.csv'):
        with path.open(encoding='latin1',newline='') as stream:
            reader = csv.DictReader(stream)
            fields = reader.fieldnames
            assert fields[5] == 'CENSUS2010POP' and fields[-1] == 'POPESTIMATE2020'
            codes = set()
            for record in reader:
                assert record['STATE'] == '72' and re.fullmatch(r'\d{3}',record['COUNTY'])
                codes.add(record['COUNTY'])
                for field in fields[5:]:
                    if not NUMBER.fullmatch(record[field]):
                        markers[record[field]] += 1
        assert len(codes) == 79 and '000' in codes
        return '2010-04-01','2020-07-01',79,markers
    with ZipFile(path) as archive:
        if name.endswith('.zip'):
            note, = [member for member in archive.namelist() if member.endswith('.txt') and 'readme' not in member]
            title = archive.read(note).decode('latin1')
            member, = [member for member in archive.namelist() if member.endswith('_with_ann.csv')]
            records = list(csv.reader(io.StringIO(archive.read(member).decode('latin1'))))
            change = 'CHG' in name
            identifiers = set()
            for record in records[2:]:
                code = record[4 if change else 1]
                assert re.fullmatch(r'72(?:\d{3})?',code) and code not in identifiers
                identifiers.add(code)
                for text in record[7 if change else 3:]:
                    if not NUMBER.fullmatch(text):
                        markers[text] += 1
            count = len(identifiers)
            assert count == 78 + change
        else:
            strings = [''.join(entry.itertext()) for entry in ElementTree.fromstring(archive.read('xl/sharedStrings.xml'))]
            title = '\n'.join(text for text in strings if 'Estimates of' in text)
            sheet = ElementTree.fromstring(archive.read('xl/worksheets/sheet1.xml'))
            count = 0
            for row in sheet.findall('.//{*}row'):
                cells = row.findall('{*}c')
                if not cells or cells[0].get('t') != 's':
                    continue
                label = strings[int(cells[0].findtext('{*}v'))]
                if label == '.Geographic Area' or not (label.startswith('.') or label in ('Puerto Rico','United States')):
                    continue
                count += 1
                for cell in cells[1:]:
                    text = cell.findtext('{*}v')
                    if text is None:
                        continue
                    if cell.get('t') == 's':
                        markers[strings[int(text)]] += 1
                    else:
                        assert NUMBER.fullmatch(text),text
            assert count > 3100 if name.startswith('co-') else count == 79,(name,count)
    spans = set(SPAN.findall(title))
    assert len(spans) == 1,(name,spans)
    start, end = next(iter(spans))
    return datetime.strptime(start,'%B %d, %Y').date().isoformat(),datetime.strptime(end,'%B %d, %Y').date().isoformat(),count,markers


def verify(label):
    """Enrich sidecars only after checking original hashes and dates in the files."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    results = {}
    for entry in json.loads(INVENTORY.read_text()):
        name = entry['address'].rsplit('/',1)[1]
        path = directory/name
        sidecar = directory/(name+'.sidecar.json')
        receipt = json.loads(sidecar.read_text())
        assert digest(path.read_bytes()) == manifest['files'][name] == receipt['sha256']
        start,end,count,markers = summaries(name,path)
        receipt.update(coverage_start=start,coverage_end=end)
        save_json(sidecar,receipt)
        manifest['files'][sidecar.name] = digest(sidecar.read_bytes())
        results[name] = dict(sha256=receipt['sha256'],start=start,end=end,geographic_records=count,
                             nonnumeric_measure_strings=markers)
    save_json(directory/OUTPUT,results)
    manifest['files'][OUTPUT] = digest((directory/OUTPUT).read_bytes())
    save_json(directory/MANIFEST,manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    verify(parser.parse_args().snapshot)
