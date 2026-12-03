"""Build and verify one table of native List 1 county memberships per delineation."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
import re
from xml.etree import ElementTree
from zipfile import ZipFile

from census_gazetteer import SNAPSHOTS, save_json, digest
from check_gazetteer_codes import county_codes, NAMESPACE, WORKSHEET, STRINGS
from derive_gazetteer import LONG_HEADER
from omb_delineations import ROW, MANIFEST
from read_continuum_workbooks import read_xls

COLUMNS = 'ABCDEFGHIJKL'
HEADER = LONG_HEADER + ('source_cell_type',)
SHEET = 'List 1'
PATTERN = '*_list1*.xls*'
HEADINGS = ('CBSA Code', 'Metropolitan Division Code', 'CSA Code', 'CBSA Title',
            'Metropolitan/Micropolitan Statistical Area', 'Metropolitan Division Title', 'CSA Title',
            'County/County Equivalent', 'State Name', 'FIPS State Code', 'FIPS County Code', 'Central/Outlying County')


def sheet_rows(path):
    """Read every nonempty worksheet row. Distinguish null from empty text."""
    if path.suffix == '.xls':
        sheets = read_xls(path)
        assert list(sheets) == [SHEET]
        return sheets[SHEET]
    with ZipFile(path) as archive:
        assert archive.testzip() is None
        sheet = ElementTree.fromstring(archive.read('xl/workbook.xml')).find(NAMESPACE + 'sheets')
        assert len(sheet) == 1 and sheet[0].attrib['name'] == SHEET
        strings = [''.join(entry.itertext()) for entry in ElementTree.fromstring(archive.read(STRINGS))]
        records = []
        for row in ElementTree.fromstring(archive.read(WORKSHEET)).find(NAMESPACE + 'sheetData'):
            fields = [None] * len(COLUMNS)
            for cell in row:
                assert cell.find(NAMESPACE + 'f') is None
                raw = cell.findtext(NAMESPACE + 'v')
                if raw is not None:
                    assert cell.get('t') == 's'
                    fields[COLUMNS.index(cell.attrib['r'].rstrip('0123456789'))] = strings[int(raw)]
            if any(cell is not None for cell in fields):
                records.append(fields)
        return records


def derive(label):
    """Keep all fields and notes. Rebuild and compare the text cells including code padding."""
    snapshot = SNAPSHOTS / label
    directory = snapshot / ROW
    manifest = json.loads((directory / MANIFEST).read_text())
    issues, layouts, inputs = {}, {}, {}
    paths = sorted(path for path in directory.glob(PATTERN) if path.suffix in ('.xls', '.xlsx'))
    assert paths
    for path in paths:
        release = path.name[:7]
        inputs[path.name] = digest(path.read_bytes())
        assert inputs[path.name] == manifest['files'][path.name]
        rows = sheet_rows(path)
        assert tuple(rows[2]) == HEADINGS
        layouts[release] = [rows[0], rows[1], rows[2]]
        codes, data = set(), []
        for fields in rows[3:]:
            assert len(fields) == len(HEADINGS)
            if re.fullmatch('[0-9]{5}', fields[0] or '') is None:
                assert fields[0] and not any(fields[1:])
                layouts[release].append(fields)
                continue
            code = fields[9] + fields[10]
            assert re.fullmatch('[0-9]{2}', fields[9]) and re.fullmatch('[0-9]{3}', fields[10]) and code not in codes
            codes.add(code)
            data.append((code, fields))
        assert 1800 < len(codes) < 2100
        table = directory / (release + '-memberships.csv.gz')
        flags = Counter()
        with table.open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as zipped:
            with io.TextIOWrapper(zipped, encoding='utf-8', newline='') as text:
                writer = csv.writer(text)
                writer.writerow(HEADER)
                for code, fields in data:
                    for variable, cell in zip(HEADINGS, fields, strict=True):
                        flag = 'missing_in_source' if cell in (None, '') else 'observed'
                        flags[flag] += 1
                        writer.writerow(('county', code, 'not stated', '', '', variable, cell, '', flag, release,
                                         'null' if cell is None else 'text'))
        with gzip.open(table, 'rt', newline='') as text:
            reader = csv.DictReader(text)
            for code, fields in data:
                rebuilt = []
                for variable in HEADINGS:
                    record = next(reader)
                    assert (record['geo_code'], record['variable'], record['source_release']) == (code, variable, release)
                    rebuilt.append(None if record['source_cell_type'] == 'null' else record['value_as_published'])
                assert rebuilt == fields
            assert next(reader, None) is None
        reference = county_codes(snapshot / 'row_01' / ('all-geocodes-v' + release[:4] + '.xlsx'))
        issues[release] = dict(counties=len(codes), flags=flags, outside_release_year_roster=sorted(codes-reference),
            dates='Delineation month is not a validity interval or a verified county boundary vintage.',
            absence='Unlisted counties are not observations. Blank optional memberships are not suppressed counts.')
        manifest['files'][table.name] = digest(table.read_bytes())
        print(release, len(codes), flags, flush=True)
    variables = {name: dict(source_name=name, definition=name, unit='code or categorical label',
                            note='Verbatim worksheet heading. See accompanying OMB bulletin for delineation criteria.') for name in HEADINGS}
    for name, content in [('issues.json', issues), ('inputs.json', inputs), ('variables.json', variables), ('worksheet-notes.json', layouts)]:
        save_json(directory / name, content)
        manifest['files'][name] = digest((directory / name).read_bytes())
    save_json(directory / MANIFEST, manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
