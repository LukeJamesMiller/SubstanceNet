"""Reshape both complete national decennial county code lists. No geography is attributed."""
import argparse
import csv
import gzip
import io
import json
import re
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from census_gazetteer import SNAPSHOTS, digest, save_json
from derive_gazetteer import LONG_HEADER

PRODUCTS = {'2010': ('national_county.txt', ',', ('STATE', 'STATEFP', 'COUNTYFP', 'COUNTYNAME', 'CLASSFP')),
            '2020': ('national_county2020.txt', '|', ('STATE', 'STATEFP', 'COUNTYFP', 'COUNTYNS', 'COUNTYNAME', 'CLASSFP', 'FUNCSTAT'))}
TABLE = 'decennial_codes.csv.gz'
DEFINITIONS = {'STATE': 'State abbreviation', 'STATEFP': 'State FIPS Code', 'COUNTYFP': 'County FIPS Code',
               'COUNTYNS': 'County National Standard (NS) Code', 'COUNTYNAME': 'County Name', 'CLASSFP': 'FIPS Class Code', 'FUNCSTAT': 'Functional Status'}


def parse(directory, year):
    """Read source cells as strings. The 2010 text file has no header."""
    name, delimiter, columns = PRODUCTS[year]
    with (directory / name).open(encoding='utf-8', newline='') as stream:
        reader = csv.reader(stream, delimiter=delimiter)
        if year == '2020':
            assert tuple(next(reader)) == columns
        for record in reader:
            assert len(record) == len(columns) and re.fullmatch('[0-9]{2}', record[1]) and re.fullmatch('[0-9]{3}', record[2])
            yield record


def derive(label):
    """Build the long table and reconstruct the parsed source rows before publication."""
    directory = SNAPSHOTS / label / 'row_01'
    manifest_path = directory / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    inputs = {}
    counts = Counter()
    flags = Counter()
    with TemporaryDirectory() as temporary:
        staging = Path(temporary)
        with (staging / TABLE).open('wb') as stream, gzip.GzipFile(filename='', mode='wb', fileobj=stream, mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding='utf-8', newline='') as text:
                writer = csv.writer(text)
                writer.writerow(LONG_HEADER)
                for year, (name, _, columns) in PRODUCTS.items():
                    inputs[name] = digest((directory / name).read_bytes())
                    assert inputs[name] == manifest['files'][name]
                    for record in parse(directory, year):
                        counts[year] += 1
                        for column, cell in zip(columns, record, strict=True):
                            flag = 'observed' if cell else 'missing_in_source'
                            flags[flag] += 1
                            writer.writerow(('county', record[1] + record[2], year, year+'-01-01', year+'-12-31', column, cell, '', flag, year))
        with gzip.open(staging / TABLE, 'rt', newline='') as stream:
            reader = csv.DictReader(stream)
            assert tuple(reader.fieldnames) == LONG_HEADER
            for year, (_, _, columns) in PRODUCTS.items():
                for record in parse(directory, year):
                    rebuilt = []
                    for column in columns:
                        cell = next(reader)
                        assert cell['variable'] == column and column in DEFINITIONS and cell['source_release'] == year
                        assert cell['geo_code'] == record[1] + record[2]
                        rebuilt.append(cell['value_as_published'])
                    assert rebuilt == record
            assert next(reader, None) is None
        assert counts == {'2010': 3235, '2020': 3235}
        save_json(staging / 'decennial-inputs.json', {'table': TABLE, 'input_sha256': inputs})
        dictionary = []
        for column, definition in DEFINITIONS.items():
            dictionary.append(dict(variable=column, source_name=column, definition=definition,
                                   unit='text', notes='Identifier or label, not a numerical measure.'))
        save_json(staging / 'decennial-variables.json', dictionary)
        issues = ['# Census decennial county code lists', '', 'Source: U.S. Census Bureau. Each list has 3,235 rows, including territories.',
                  'The ISO dates label the census vintage, not a county boundary effective date.',
                  '2010 has five fields. 2020 adds the county National Standards code and functional status.',
                  f"{flags['observed']:,} observed cells; {flags['missing_in_source']:,} empty cells. No documented suppression marker.",
                  'Keep geographic codes as text. The numeric value column does not represent a code.']
        (staging / 'decennial-issues.md').write_text('\n\n'.join(issues)+'\n')
        for path in staging.iterdir():
            checksum = digest(path.read_bytes())
            target = directory / path.name
            if target.exists():
                assert digest(target.read_bytes()) == checksum
            else:
                target.write_bytes(path.read_bytes())
            manifest['files'][target.name] = checksum
        save_json(manifest_path, manifest)
    print(dict(counts), dict(flags))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
