"""Snapshot the supplied Eviction Lab county estimates without accessing excluded hosts."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import gzip
import io
import json
from pathlib import Path
import re
import runpy
import subprocess
from tempfile import TemporaryDirectory

from census_gazetteer import ROOT, SNAPSHOTS, digest, save_json
from check_gazetteer_codes import county_codes

VALIDATOR = ROOT / 'access_test/row_45/research_20261203T193537Z-9fe6a610_01992d4d9e96/validate_handoff.py'
EVIDENCE = runpy.run_path(str(VALIDATOR))
NAME = EVIDENCE['HANDOFF_FILE']
RELEASE = 'Estimating Eviction Prevalence across the United States. Deposited May 13, 2022.'
COLUMNS = EVIDENCE['COLUMNS']
CONTEXT = COLUMNS[:5]
MEASURES = COLUMNS[5:]
STANDARD = 'geo_type geo_code geo_vintage period_start period_end variable value_as_published value value_flag source_release'.split()
TABLE = 'county-estimates.csv.gz'
ROW = 'row_45'
PROGRAM = 'collectors/eviction_lab.py'


def classify(name, raw):
    """Do not infer observation status from the undocumented indicator codes."""
    if not raw:
        return 'missing_in_source'
    if name.startswith(('filings_', 'hh_threat_')):
        return 'published_estimate_or_bound'
    return 'observed'


def derive(directory, label):
    """Serialize the ten measures and indicators without altering any source string."""
    flags = Counter()
    roster = set()
    with (directory / NAME).open(newline='') as original, (directory / TABLE).open('wb') as binary:
        reader = csv.DictReader(original)
        assert tuple(reader.fieldnames) == COLUMNS
        with gzip.GzipFile(filename='', fileobj=binary, mode='wb', mtime=0) as zipped, io.TextIOWrapper(zipped, newline='') as text:
            writer = csv.writer(text)
            writer.writerow(STANDARD + ['source_record'] + list(CONTEXT))
            for position, record in enumerate(reader, 1):
                county = record['FIPS_county']
                year = record['year']
                roster.add(county)
                context = [record[name] for name in CONTEXT]
                for name in MEASURES:
                    raw = record[name]
                    flag = classify(name, raw)
                    flags[flag] += 1
                    writer.writerow(['county',county,'',year+'-01-01',year+'-12-31',name,raw,raw,flag,RELEASE,position]+context)
    # Re-read the written table; rebuild the original header, rows and line endings.
    rebuilt = io.StringIO(newline='')
    writer = csv.writer(rebuilt)
    writer.writerow(COLUMNS)
    with gzip.open(directory / TABLE,'rt',newline='') as stream:
        cells = csv.DictReader(stream)
        for position in range(1, 59718):
            record = {}
            for name in MEASURES:
                cell = next(cells)
                assert cell['source_record'] == str(position) and cell['variable'] == name
                assert cell['geo_code'] == cell['FIPS_county'] and cell['value'] == cell['value_as_published']
                for field in CONTEXT:
                    assert record.setdefault(field, cell[field]) == cell[field]
                record[name] = cell['value_as_published']
            writer.writerow([record[field] for field in COLUMNS])
        assert next(cells, None) is None
    assert rebuilt.getvalue().encode('ascii') == (directory / NAME).read_bytes()
    exceptions = {}
    unchecked = []
    for year in EVIDENCE['YEARS']:
        workbook = SNAPSHOTS / label / 'row_01' / f'all-geocodes-v{year}.xlsx'
        if workbook.exists():
            exceptions[year] = sorted(roster - county_codes(workbook))
        else:
            unchecked.append(year)
    dictionary = {}
    for name in MEASURES:
        unit = 'indicator code' if name.startswith('ind_') else 'households'
        if name.startswith('filings_'):
            unit = 'filings'
        dictionary[name] = dict(source_name=name, unit=unit, definition='Column-level wording unavailable without the codebook.', notes='Keep the printed indicator or count. Bounds are 95% credible intervals.')
    save_json(directory / 'variables.json', dictionary)
    save_json(directory / 'issues.json', dict(input_sha256=EVIDENCE['HANDOFF_SHA256'], county_years=59717, collection_county_years=6286,
        years_without_reference=unchecked, exceptions_by_observation_year=exceptions, boundary_vintage='not stated', value_flags=flags,
        suppression_markers=0, published_estimate_or_bound='Published point or interval endpoint in the combined court-record and modeled series. Specific estimation status is not inferred.',
        notes='Indicators describe source data availability. LT coding and blank meanings are unverified. Filings are cases, not unique households or completed evictions. No observation after 2018.'))


def collect(label, end_month):
    """Verify the pinned handoff and its terms capture for each snapshot."""
    assert re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]*', label) and re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])',end_month) and end_month >= '2017-01'
    body = EVIDENCE['verify_provenance']()
    EVIDENCE['verify_content'](body)
    capture = json.loads((ROOT / EVIDENCE['INVENTORY_PATH']).read_text())
    destination = SNAPSHOTS / label / ROW
    assert not destination.exists()
    destination.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temporary:
        directory = Path(temporary) / ROW
        directory.mkdir()
        (directory / NAME).write_bytes(body)
        save_json(directory / (NAME+'.sidecar.json'), dict(source_row=45,source_name='Eviction Lab',file_name=NAME,file_bytes=len(body),sha256=digest(body),
            source_address=EVIDENCE['SOURCE_FOLDER']+NAME,request='Listed public file address; exact manual request not supplied.',retrieved_utc='Not supplied.',
            release=RELEASE,status_in_source='not stated',terms_file=dict(path=EVIDENCE['CAPTURE_FILE'],sha256=capture['sha256'],accepted=False,notice=capture['license_notice'],url=capture['license_url']),
            native_geography='county',native_time_step='year',coverage_start='2000',coverage_end='2018',snapshot=label,
            collector=dict(path=PROGRAM,commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()),
            manual_steps='Owner supplied the unchanged county CSV under Q-028. Current publisher headers and terms were not obtained.',notes=capture['citation']))
        derive(directory, label)
        files = {path.name:digest(path.read_bytes()) for path in sorted(directory.iterdir())}
        save_json(directory/'manifest.json',dict(files=files,snapshot=label,end_month=end_month,snapshot_date=datetime.now(timezone.utc).date().isoformat()))
        directory.rename(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
