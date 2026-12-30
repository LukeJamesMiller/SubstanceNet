"""Verify the county archives by reference year; retain noise, withheld and size flags."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
from time import monotonic
from zipfile import ZipFile

from census_business_patterns import MANIFEST, ROW, SNAPSHOTS, digest, save_json

FLAGS = ('emp_nf','qp1_nf','ap_nf')
ISLANDS = {'60','66','69','72','78'}
OUTPUT = 'county-coverage.json'


def profile(label):
    """Count native identifiers and codes without interpreting a withheld zero as observed."""
    directory = SNAPSHOTS/label/ROW
    results = {}
    manifest = json.loads((directory/MANIFEST).read_text())
    started = monotonic()
    for path in sorted(directory.glob('*.zip')):
        checksum = digest(path.read_bytes())
        assert checksum == manifest['files'][path.name]
        year = 2000+int(path.name[3:5])
        counties = set()
        industries = set()
        states = set()
        flags = {name:Counter() for name in FLAGS}
        unavailable = 0
        with ZipFile(path) as archive, io.TextIOWrapper(archive.open(path.stem+'.txt'),encoding='ascii',newline='') as stream:
            reader = csv.reader(stream)
            headers = next(reader)
            fields = [name.lower() for name in headers]
            assert fields[:3] == ['fipstate','fipscty','naics']
            assert fields[3:fields.index('est')+1] == (['empflag'] if year <= 2017 else []) + ['emp_nf','emp','qp1_nf','qp1','ap_nf','ap','est']
            positions = [(fields.index(name),flags[name]) for name in FLAGS]
            first = fields.index('est')+1
            stop = fields.index('n1000_4')+1
            for count, record in enumerate(reader,1):
                state, county, industry = record[:3]
                assert len(state)==2 and len(county)==3 and state.isdigit() and county.isdigit()
                assert len(record)==len(fields) and industry
                counties.add(state+county)
                industries.add(industry)
                states.add(state)
                for position, tally in positions:
                    tally[record[position]] += 1
                    if record[position] in ('D','S'):
                        assert record[position+1]=='0'
                unavailable += record[first:stop].count('N')
        if 'pr_ia' in path.stem:
            assert states == ISLANDS
        else:
            assert len(states)==51 and not states.intersection(ISLANDS)
        roster = directory.parent/'row_01'/f'annual-geographies-{year}.csv.gz'
        exceptions = None
        if roster.exists():
            with gzip.open(roster,'rt',newline='') as reference:
                codes = {row['geo_code'] for row in csv.DictReader(reference) if row['geo_type']=='county'}
            exceptions = sorted(counties - codes)
        results[path.name] = dict(sha256=checksum,reference_year=year,records=count,fields=headers,state_codes=sorted(states),
            distinct_geo_codes=len(counties),distinct_industry_codes=len(industries),noise_flag_counts=flags,
            size_class_N_cells=unavailable, reference_year_roster_exceptions=exceptions)
        print(f'{monotonic()-started:.1f}s: {path.name}: {count} records',flush=True)
    save_json(directory/OUTPUT,results)
    manifest['files'][OUTPUT] = digest((directory/OUTPUT).read_bytes())
    save_json(directory/MANIFEST,manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    profile(parser.parse_args().snapshot)
