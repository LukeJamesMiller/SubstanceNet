"""Reconstruct Census Small Area Health Insurance Estimates from edition-specific long tables."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import io
import json
import re
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from census_health_insurance import ROW, SNAPSHOTS, digest, inventory, save_json, screen
from profile_health_insurance import FIELDS, OUTPUT

VARIABLES = FIELDS[9:23]
DIMENSIONS = FIELDS[:9] + FIELDS[23:] + ['trailing_empty_field']
HEADER = ['geo_type','geo_code','geo_vintage','period_start','period_end','variable','value_as_published',
          'value','value_flag','source_release','source_row'] + DIMENSIONS
NUMBER = re.compile(r'\d+(?:\.\d+)?')
MANIFEST = 'manifest.json'
PROGRESS_INTERVAL = 100000


def record_digest(checksum, fields):
    """Frame each parsed row unambiguously; published fields contain neither tabs nor newlines."""
    assert not any('\t' in field or '\n' in field or '\r' in field for field in fields)
    checksum.update(('\t'.join(fields)+'\n').encode())


def verify(path):
    """Pivot the long table by original row position and hash every recovered source field."""
    checksum = hashlib.sha256()
    with gzip.open(path,'rt',encoding='utf-8',newline='') as stream:
        rows = csv.reader(stream,delimiter='\t',quoting=csv.QUOTE_NONE)
        assert next(rows) == HEADER
        for position, first in enumerate(rows,1):
            measures = []
            descriptors = first[11:]
            for index, variable in enumerate(VARIABLES):
                cell = first if index == 0 else next(rows)
                assert cell[5] == variable and cell[10] == str(position) and cell[11:] == descriptors
                assert cell[1] == (descriptors[2] if descriptors[4] == '40' else descriptors[2]+descriptors[3])
                measures.append(cell[6])
            record_digest(checksum,descriptors[:9]+measures+descriptors[9:])
    return checksum.hexdigest()


def derive(label, filename):
    """Read a whole archive, preserve printed fields, then register verified artifacts together."""
    directory = SNAPSHOTS/label/ROW
    year, = [year for year,name in inventory() if name == filename]
    prefix = Path(filename).stem
    manifest = json.loads((directory/MANIFEST).read_text())
    side = json.loads((directory/(filename+'.sidecar.json')).read_text())
    coverage = json.loads((directory/OUTPUT).read_text())[filename]
    checksum = digest((directory/filename).read_bytes())
    assert checksum == manifest['files'][filename] == side['sha256'] == coverage['sha256']
    flags = Counter()
    categories = Counter()
    records = Counter()
    notes = []
    dictionary = {}
    original = hashlib.sha256()
    started = time.monotonic()
    with TemporaryDirectory(dir=directory) as temporary, ZipFile(directory/filename) as archive:
        staging = Path(temporary)
        member, = archive.namelist()
        delimiter = ',' if member.lower().endswith('.csv') else '|'
        table = staging/(prefix+'-cells.tsv.gz')
        with io.TextIOWrapper(archive.open(member),encoding='latin1',newline='') as source, table.open('wb') as raw, gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0,compresslevel=3) as zipped, io.TextIOWrapper(zipped,encoding='utf-8',newline='') as output:
            for line in source:
                if line.startswith('year'+delimiter):
                    break
                notes.append(line.rstrip('\r\n'))
            assert line.rstrip('\r\n').split(delimiter) == FIELDS+['']
            preamble = '\n'.join(notes)
            assert 'Values for Kalawao' in preamble and 'MOEs of zero' in preamble
            for variable in VARIABLES:
                match = re.search(r'^\s*'+variable+r'\s+[\d.]+\s+([^\n]+)',preamble,re.M)
                assert match, variable
                dictionary[variable] = dict(source_name=variable,definition=match[1].strip(),unit='percentage points' if variable.lower().startswith('pct') and variable.endswith('_moe') else 'percent' if variable.lower().startswith('pct') else 'people')
            output.write('\t'.join(HEADER)+'\n')
            for position,row in enumerate(csv.reader(source,delimiter=delimiter),1):
                assert len(row) == len(FIELDS)+1 and row[0] == str(year) and row[-1] == ''
                record_digest(original,row)
                level = {'40':'state','50':'county'}[row[4]]
                code = row[2] if level == 'state' else row[2]+row[3]
                geography = [level,code,'not stated',f'{year}-01-01',f'{year}-12-31']
                records[row[4]] += 1
                categories[row[5]] += 1
                tail = [side['release'],str(position),*row[:9],*row[23:]]
                for variable, published in zip(VARIABLES,row[9:23],strict=True):
                    value = published.strip()
                    if code == '15005':
                        flag = 'missing_in_source'
                        value = ''
                    elif value == '.':
                        flag = 'missing_in_source'
                        value = ''
                    else:
                        assert NUMBER.fullmatch(value), (filename,variable,position)
                        flag = 'margin_reported' if variable.endswith('_moe') else 'modeled_by_source'
                    flags[flag] += 1
                    output.write('\t'.join([*geography,variable,published,value,flag,*tail])+'\n')
                if position % PROGRESS_INTERVAL == 0:
                    print(filename,position,round(time.monotonic()-started,1),'seconds',flush=True)
        assert records == coverage['records_by_geocat'] and verify(table) == original.hexdigest()
        save_json(staging/(prefix+'-variables.json'),dict(input_sha256=checksum,variables=dictionary,source_layout_and_notes=notes))
        save_json(staging/(prefix+'-issues.json'),dict(input_sha256=checksum,table=table.name,reconstructed_rows_sha256=original.hexdigest(),
            records_by_geocat=records,records_by_agecat=categories,value_flags=flags,explicit_suppression_markers=0,
            notes='Annual modeled estimates. State and county demographic strata differ. Preserve padded fields. Census treats Kalawao as missing. Printed zero margins denote less than one person or less than 0.1 percentage point. Boundary vintage is unstated. See annual-coverage.json for observation-year roster checks.'))
        for artifact in staging.iterdir():
            payload = artifact.read_bytes()
            screen(payload)
            target = directory/artifact.name
            assert len(payload) < 100_000_000 and not target.exists()
            artifact.replace(target)
            manifest['files'][target.name] = digest(payload)
        save_json(directory/MANIFEST,manifest)
        print(filename,records,flags,flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('archive',nargs='+')
    arguments = parser.parse_args()
    for archive_name in arguments.archive:
        derive(arguments.snapshot,archive_name)
