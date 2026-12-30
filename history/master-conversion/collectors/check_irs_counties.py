"""Compare IRS county endpoints to filing-year rosters without assigning boundary vintages."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
from zipfile import ZipFile

from derive_irs_migration import LEGACY_ENCODING, MANIFEST, ROW, SNAPSHOTS, SPECIAL, digest, save_json

OUTPUT = 'filing-year-county-exceptions.json'


def compare(label):
    """Check identifiers from each CSV, including the focal counties on summary records."""
    root = SNAPSHOTS / label
    directory = root / ROW
    manifest = json.loads((directory / MANIFEST).read_text())
    results = {}
    rosters = {}
    for path in sorted(directory.glob('*migrationdata.zip')):
        pair = path.name[:4]
        with ZipFile(path) as archive:
            for direction in ('inflow','outflow'):
                member = 'county'+direction+pair+'.csv'
                encoding = 'cp1252' if pair in LEGACY_ENCODING else 'utf-8-sig'
                exceptions = {}
                for index, prefix in enumerate(('y1','y2')):
                    year = 2000 + int(pair[2*index:2*index+2])
                    if year not in rosters:
                        with gzip.open(root / 'row_01' / f'annual-geographies-{year}.csv.gz','rt',newline='') as reference:
                            rosters[year] = {row['geo_code'] for row in csv.DictReader(reference) if row['geo_type']=='county'}
                        assert len(rosters[year]) > 3100
                    counts = Counter()
                    with io.TextIOWrapper(archive.open(member), encoding=encoding, newline='') as stream:
                        for record in csv.DictReader(stream):
                            state, county = record[prefix+'_statefips'], record[prefix+'_countyfips']
                            if int(state) in SPECIAL or int(county) == 0:
                                continue
                            code = state.zfill(2)+county.zfill(3)
                            if code not in rosters[year]:
                                counts[code] += 1
                    exceptions[str(year)] = counts
                results[member] = exceptions
    save_json(directory / OUTPUT, results)
    manifest['files'][OUTPUT] = digest((directory / OUTPUT).read_bytes())
    save_json(directory / MANIFEST,manifest)
    print('Distinct filing-year exception identifiers:',sorted({code for pair in results.values() for counts in pair.values() for code in counts}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    compare(parser.parse_args().snapshot)
