"""Verify the manual Harvard Dataverse handoff and reconstruct release 17."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from census_gazetteer import ROOT, SNAPSHOTS, digest, save_json
from check_gazetteer_codes import county_codes

ACCESS = ROOT / 'access_test/row_51'
EVIDENCE = ACCESS / 'research_20261203T022819Z-35c5d659_7c8699b13d42/evidence'
NOTICE = ACCESS / 'research_20261203T193537Z-9fe6a610_6276bd2182b3/guest-notice.txt'
RETURNS = 'countypres_2000-2024.tab'
BOOK = 'County Presidential Returns 2000-2024.md'
SOURCES = 'sources-president.csv'
ARCHIVE = ROOT / 'manual/row_51/dataverse_files.zip'
COLUMNS = 'year state state_po county_name county_fips office candidate party candidatevotes totalvotes version mode'.split()
MEASURES = ['candidatevotes', 'totalvotes']
CONTEXT = [name for name in COLUMNS if name not in MEASURES]
STANDARD = 'geo_type geo_code geo_vintage period_start period_end variable value_as_published value value_flag source_release'.split()
LONG = 'election-returns.csv.gz'
RELEASE = 'V17'
ROW = 'row_51'
PROGRAM = 'collectors/mit_election_returns.py'
CITATION = 'MIT Election Data and Science Lab, 2018, "County Presidential Election Returns 2000-2024", https://doi.org/10.7910/DVN/VOQCHQ, Harvard Dataverse, V17.'


def derive(directory, label):
    """Write one cell per vote field with the full original record context."""
    with (directory / RETURNS).open(newline='') as stream:
        reader = csv.DictReader(stream, delimiter='\t')
        assert reader.fieldnames == COLUMNS
        records = list(reader)
    assert len(records) == 94409
    definitions = dict(re.findall(r'### (\w+)[ \t]*\n\s*- \*\*Description\*\*: ([^\n]+)', (directory / BOOK).read_text()))
    assert set(definitions) == set(COLUMNS)
    dictionary = {name: dict(source_name=name, definition=definitions[name].strip(), unit='votes') for name in MEASURES}
    save_json(directory / 'variables.json', dictionary)
    flags = Counter()
    geo_types = Counter()
    modes = Counter()
    years = Counter()
    exceptions = {}
    rosters = {}
    for year in sorted({record['year'] for record in records}):
        workbook = SNAPSHOTS / label / 'row_01' / f'all-geocodes-v{year}.xlsx'
        if workbook.exists():
            rosters[year] = county_codes(workbook)
            exceptions[year] = Counter()
    with (directory / LONG).open('wb') as binary:
        with gzip.GzipFile(filename='', fileobj=binary, mode='wb', mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding='utf-8', newline='') as stream:
                writer = csv.writer(stream)
                writer.writerow(STANDARD + ['source_record'] + CONTEXT)
                for position, record in enumerate(records, 1):
                    code = record['county_fips']
                    year = record['year']
                    geo_type = 'county'
                    if record['state_po'] == 'AK':
                        assert record['county_name'].startswith('DISTRICT ')
                        geo_type = 'election district'
                    elif code == 'NA' or len(code) > 5:
                        geo_type = 'other reporting area'
                    if year in rosters and code not in rosters[year]:
                        exceptions[year][code] += 1
                    geo_types[geo_type] += 1
                    years[year] += 1
                    modes[record['mode']] += 1
                    for measure in MEASURES:
                        raw = record[measure]
                        assert raw.isascii() and raw.isdigit()
                        flags['observed'] += 1
                        flags['printed zeros'] += int(raw == '0')
                        writer.writerow([geo_type, code, '', year+'-01-01', year+'-12-31', measure, raw, raw, 'observed', RELEASE, position] + [record[name] for name in CONTEXT])
    # Reassemble each record from the two serialized rows without relying on keyed uniqueness.
    with gzip.open(directory / LONG, 'rt', newline='') as stream:
        cells = csv.DictReader(stream)
        for position, original in enumerate(records, 1):
            rebuilt = {}
            for measure in MEASURES:
                cell = next(cells)
                assert cell['source_record'] == str(position) and cell['variable'] == measure
                assert cell['geo_code'] == original['county_fips'] and cell['value'] == cell['value_as_published']
                for name in CONTEXT:
                    assert cell[name] == original[name]
                    rebuilt[name] = cell[name]
                rebuilt[measure] = cell['value_as_published']
            assert rebuilt == original
        assert next(cells, None) is None
    save_json(directory / 'issues.json', dict(returns_sha256=digest((directory / RETURNS).read_bytes()), codebook_sha256=digest((directory / BOOK).read_bytes()),
        years=years, geography_record_counts=geo_types, modes=modes, blank_party=sum(not record['party'] for record in records), vote_cells=flags,
        suppression_markers=0, literal_code_exceptions_by_election_year=exceptions, no_matching_annual_reference=sorted(years.keys()-rosters.keys()),
        notes='Boundary vintage unstated. Comparison uses literal identifiers, without padding. Period bounds denote the election year, not a continuous voting period. Alaska reports districts; see codebook warning on 2004. Totals repeat across records. Blank mode is not TOTAL. No disaggregation, geographic conversion or vote summation was applied.'))


def collect(label, end_month):
    """Validate actual supplied bytes against the dated depositor metadata. Never submit a guestbook."""
    assert re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]*', label) and end_month == '2025-12'
    destination = SNAPSHOTS / label / ROW
    assert not destination.exists()
    release, = [entry for entry in json.loads((EVIDENCE / 'dv-versions.body').read_bytes())['data'] if entry['versionNumber']==17]
    assert release['license']['rightsIdentifier']=='CC0-1.0' and len(release['files'])==3
    revision = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    terms = [dict(path=str(path.relative_to(ROOT)),sha256=digest(path.read_bytes()),accepted='Owner guestbook download; collector accepted nothing.') for path in (NOTICE, EVIDENCE/'cc0.body')]
    destination.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temporary, ZipFile(ARCHIVE) as archive:
        staging = Path(temporary) / ROW
        staging.mkdir()
        for attachment in release['files']:
            metadata = attachment['dataFile']
            name = metadata.get('originalFileName', metadata['filename'])
            assert name in (RETURNS, BOOK, SOURCES)
            body = (ROOT / 'manual/row_51' / RETURNS).read_bytes() if name == RETURNS else archive.read(name)
            assert metadata['checksum'] == dict(type='MD5',value=hashlib.md5(body).hexdigest())
            assert len(body) == metadata.get('originalFileSize',metadata['filesize'])
            (staging/name).write_bytes(body)
            save_json(staging/(name+'.sidecar.json'),dict(source_row=51,source_name='MIT Election Lab county presidential returns',source_address=f"https://dataverse.harvard.edu/api/access/datafile/{metadata['id']}?format=original",request='Unsigned publisher identifier. Exact browser request not supplied.',retrieved_utc='Not stated. Owner reported 202612031415 without a zone.' if name==RETURNS else 'Not stated for original ZIP handoff.',sha256=digest(body),file_name=name,file_bytes=len(body),release=RELEASE,status_in_source='RELEASED; vote certification not stated',terms_file=terms,native_geography='county and other election reporting areas' if name==RETURNS else 'documentation',native_time_step='presidential election year' if name==RETURNS else 'documentation',coverage_start='2000' if name==RETURNS else 'not stated',coverage_end='2024' if name==RETURNS else 'not stated',collector=dict(path=PROGRAM,commit=revision),snapshot=label,manual_steps='Owner supplied depositor original via Q-020.' if name==RETURNS else 'Unchanged member of owner guestbook ZIP; identical file ID and checksum in V17.',notes=CITATION))
        derive(staging,label)
        files={path.name:digest(path.read_bytes()) for path in sorted(staging.iterdir())}
        save_json(staging/'manifest.json',dict(snapshot=label,end_month=end_month,snapshot_date=datetime.now(timezone.utc).date().isoformat(),files=files))
        staging.rename(destination)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments=parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
