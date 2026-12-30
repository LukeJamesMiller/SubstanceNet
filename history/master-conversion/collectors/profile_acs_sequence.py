"""Check predecessor county geography and the Alabama sequence layout against the saved national originals."""
from collections import Counter
import csv
import io
from pathlib import Path
import re
import tarfile
from zipfile import ZipFile

from acs_summary_file import REPORTS, STAGING
from census_gazetteer import save_json

LABEL = 'first-2025-12'
YEAR = '2015'
DIRECTORY = STAGING/LABEL/'acs-summary-file'/YEAR
GEO = DIRECTORY/'2015_ACS_Geography_Files.zip'
DATA = DIRECTORY/'All_Geographies_Not_Tracts_Block_Groups.tar.gz'
NAME = re.compile(r'group1/([em])20155al(\d{4})000\.txt')
OUTPUT = REPORTS/LABEL/YEAR/'county-geography-check.json'


def profile():
    """Preserve all county IDs as text; join estimates and margins only by their native keys."""
    jurisdictions = Counter()
    identifiers = set()
    al_records = {}
    with ZipFile(GEO) as archive:
        for name in archive.namelist():
            if not name.endswith('.csv'):
                continue
            with archive.open(name) as stream:
                for row in csv.reader(io.TextIOWrapper(stream,encoding='latin-1')):
                    if row[2:4] != ['050','00']:
                        continue
                    code = row[9]+row[10]
                    assert re.fullmatch(r'[0-9]{5}',code) and row[48]=='05000US'+code and code not in identifiers
                    identifiers.add(code)
                    jurisdictions[row[1]] += 1
                    if row[1] == 'AL':
                        assert row[4] not in al_records
                        al_records[row[4]] = code
    counts = {}
    with tarfile.open(DATA,'r|*') as archive:
        for member in archive:
            match = NAME.fullmatch(member.name)
            if not match:
                continue
            kind, sequence = match.groups()
            counties = set()
            special = Counter()
            width = None
            for row in csv.reader((line.decode('ascii') for line in archive.extractfile(member))):
                assert row[:5] == ['ACSSF','2015'+kind+'5','al','000',sequence]
                if width is None:
                    width = len(row)
                assert len(row) == width
                if row[5] not in al_records:
                    continue
                county = al_records[row[5]]
                assert county not in counties
                counties.add(county)
                for cell in row[6:]:
                    if not re.fullmatch(r'-?[0-9]+(?:\.[0-9]+)?',cell):
                        special[cell] += 1
            counts[kind+sequence] = dict(counties=len(counties),measure_columns=width-6,non_numeric_literals=special)
    assert len(counts) == 244 and len(al_records) == 67
    save_json(OUTPUT,dict(geography_file=GEO.name,national_data_archive=DATA.name,county_count=len(identifiers),counties_by_jurisdiction=jurisdictions,alabama_sequences=counts))


if __name__ == '__main__':
    profile()
