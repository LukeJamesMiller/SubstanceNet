"""Reconstruct the national and municipio grouped-age intercensal tables."""
import argparse
import csv
import gzip
import io
import json
import re

from census_population import MANIFEST, NUMBER, ROW, SNAPSHOTS, county_codes, digest, save_json, screen
from census_population_intercensal_ages import NAMES
from derive_municipio_age_series import interpret
from derive_population_municipio_archives import FIELDS
from intercensal_age_inventory import DOCUMENTS, PDF

DESCRIPTORS = (['SUMLEV','STATE','COUNTY','STNAME','CTYNAME','YEAR'],['SUMLEV','MUNICIPIO','NAME','YEAR'])
DICTIONARY = 'intercensal-grouped-ages-dictionary.json'
ISSUES = 'intercensal-grouped-ages-issues.json'
VINTAGE = '2020'  # Layout p. 4: boundaries of the intercensal estimates are as 2020.


def derive(label):
    """Verify each value, row, date and county against the release layout and roster."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    files = manifest['files']
    roster = county_codes(directory.parent/'row_01'/f'all-geocodes-v{VINTAGE}.xlsx')
    dictionary = {}
    issues = {}
    for name,descriptors in zip(NAMES,DESCRIPTORS,strict=True):
        path = directory/name
        receipt = json.loads((directory/(name+'.sidecar.json')).read_text())
        assert digest(path.read_bytes()) == files[name] == receipt['sha256']
        with path.open(encoding='latin1',newline='') as stream:
            header,*records = csv.reader(stream)
        count = len(descriptors)
        measures = header[count:]
        assert header[:count] == descriptors and len(set(measures)) == len(measures) == 90
        metadata = interpret(DOCUMENTS/PDF,measures,require_boundary=False)
        metadata.update(boundary_year=VINTAGE,source_sha256=files[name],fields=header)
        dictionary[name] = metadata
        dates = metadata['dates']
        assert len(dates) == 12 and dates['12']['date'] == '2020-04-01'
        keys = set()
        identifiers = set()
        table = path.with_suffix('.long.csv.gz')
        with table.open('wb') as raw, gzip.GzipFile(fileobj=raw,mode='wb',mtime=0,compresslevel=3) as compressed, io.TextIOWrapper(compressed,encoding='utf-8',newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(FIELDS[:-1]+descriptors)
            for position,record in enumerate(records,1):
                assert record[0] in ('050','50')
                state,county = ('72',record[1]) if count == 4 else tuple(record[1:3])
                assert re.fullmatch(r'\d{1,2}',state) and re.fullmatch(r'\d{1,3}',county)
                code = state.zfill(2)+county.zfill(3)
                date = dates[record[count-1]]['date']
                assert (code,date) not in keys
                keys.add((code,date))
                identifiers.add(code)
                for field,value in zip(measures,record[count:],strict=True):
                    assert NUMBER.fullmatch(value), (field,value)
                    writer.writerow(['county',code,VINTAGE,date,date,field,value,value,'observed',receipt['release'],position]+record[:count])
        assert len(keys) == len(identifiers)*len(dates) and len(identifiers) == (78 if count == 4 else 3143)
        with gzip.open(table,'rt',encoding='utf-8',newline='') as stream:
            cells = csv.reader(stream)
            assert next(cells) == FIELDS[:-1]+descriptors
            for position,record in enumerate(records,1):
                rebuilt = []
                for field in measures:
                    cell = next(cells)
                    assert cell[5] == field and cell[6] == cell[7] and cell[8] == 'observed'
                    assert cell[10] == str(position) and cell[11:] == record[:count]
                    if not rebuilt:
                        rebuilt.extend(cell[11:])
                    rebuilt.append(cell[6])
                assert rebuilt == record
            assert next(cells,None) is None
        screen(gzip.decompress(table.read_bytes()))
        files[table.name] = digest(table.read_bytes())
        issues[name] = dict(records=len(keys),measure_cells=len(keys)*len(measures),counties=len(identifiers),
            boundary_year=VINTAGE,unmatched_codes=sorted(identifiers-roster),missing=0,explicit_suppressions=0)
        print(name,issues[name],flush=True)
    for name,body in ((DICTIONARY,dictionary),(ISSUES,issues)):
        save_json(directory/name,body)
        screen((directory/name).read_bytes())
        files[name] = digest((directory/name).read_bytes())
    save_json(directory/MANIFEST,manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
