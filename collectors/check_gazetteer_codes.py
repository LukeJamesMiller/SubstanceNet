"""Compare every Gazetteer county code with its matching Census estimates vintage."""
import argparse
import csv
import gzip
import re
from xml.etree import ElementTree
from zipfile import ZipFile

from census_gazetteer import SNAPSHOTS
from derive_gazetteer import COUNTS, TABLE

NAMESPACE = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
WORKSHEET = 'xl/worksheets/sheet1.xml'
STRINGS = 'xl/sharedStrings.xml'


def county_codes(workbook):
    """Read only the three key columns for this membership check, not for collection."""
    result = set()
    with ZipFile(workbook) as archive:
        strings = [''.join(item.itertext()) for item in ElementTree.fromstring(archive.read(STRINGS))]
        with archive.open(WORKSHEET) as source:
            for _, row in ElementTree.iterparse(source):
                if row.tag != NAMESPACE + 'row':
                    continue
                fields = []
                for cell in row[:3]:
                    value = cell.find(NAMESPACE + 'v')
                    if value is None:
                        break
                    fields.append(strings[int(value.text)] if cell.get('t') == 's' else value.text)
                if fields[:1] == ['050']:
                    assert len(fields) == 3 and re.fullmatch('[0-9]{2}', fields[1]) and re.fullmatch('[0-9]{3}', fields[2])
                    identifier = fields[1] + fields[2]
                    assert identifier not in result
                    result.add(identifier)
                row.clear()
    assert len(result) > 3000
    return result


def check(label):
    """Report concrete exceptions without changing the source or assigning another vintage."""
    directory = SNAPSHOTS / label
    gazetteer = {year: set() for year in COUNTS}
    with gzip.open(directory / 'row_06' / TABLE, 'rt', newline='') as stream:
        for cell in csv.DictReader(stream):
            assert re.fullmatch('[0-9]{5}', cell['geo_code'])
            gazetteer[int(cell['geo_vintage'])].add(cell['geo_code'])
    for year, identifiers in gazetteer.items():
        assert len(identifiers) == COUNTS[year]
        workbook = directory / 'row_01' / f'all-geocodes-v{year}.xlsx'
        reference = county_codes(workbook)
        print(year, len(identifiers), len(reference), 'not in reference:', sorted(identifiers - reference), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    check(parser.parse_args().snapshot)
