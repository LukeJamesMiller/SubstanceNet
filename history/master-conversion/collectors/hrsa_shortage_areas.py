"""Collect the two dated HRSA shortage-area listings authorized by Q-016."""
import argparse
from collections import Counter
import csv
from datetime import UTC, datetime
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from census_gazetteer import ROOT, SNAPSHOTS, digest, download, save_json

TEST = ROOT / 'access_test/row_27/research_20261203T193537Z-9fe6a610_cfa7132117a3'
sys.path.insert(0, str(TEST))
from validate_workbooks import EXPECTED, EXPECTED_HEADERS, read_rows
from test_workbooks import FILES, check_robots, screen_body

LICENSE = ROOT / 'access_test/row_09/evidence/odc-plain.txt'
NOTICE = 'Contains information from the HRSA Data Warehouse (https://healthdata.gov/d/b9j7-b9an), made available under the Open Database License 1.0 (https://opendatacommons.org/licenses/odbl/1.0/). The same license applies to these derived tables. No HRSA or HHS endorsement is implied.'
DATE = '2024-10-15'
RELEASE = 'November 5, 2024 Federal Register notice'
FIELDS = ('source_row_number', 'geo_type', 'geo_code', 'geo_vintage', 'period_start', 'period_end', 'variable', 'value_as_published', 'value', 'value_flag', 'source_release')
SOURCE = 'HRSA shortage area designations'
ROW = 'row_27'


def derive(directory, filename, product):
    """Rebuild every row from its five text observations. Do not invent HPSA codes."""
    with ZipFile(directory / filename) as archive:
        assert archive.testzip() is None
        headers, *records = read_rows(archive)
    sheet, discipline, expected_rows = EXPECTED[product]
    assert Path(filename).stem == sheet and len(records) == expected_rows and headers == EXPECTED_HEADERS
    inventory = Counter()
    table = directory / (product + '.csv')
    with table.open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(FIELDS)
        for position, record in enumerate(records, 2):
            assert record[2] == discipline and all(value.strip() for value in record)
            kind = record[3].strip().lower()
            inventory[kind] += 1
            for variable, value in zip(headers, record, strict=True):
                writer.writerow((position, kind, '', '', DATE, DATE, variable, value, '', 'observed', RELEASE))
    with table.open(newline='') as stream:
        reader = csv.DictReader(stream)
        for position, original in enumerate(records, 2):
            reconstructed = []
            for variable in headers:
                cell = next(reader)
                assert cell['source_row_number'] == str(position) and cell['variable'] == variable
                reconstructed.append(cell['value_as_published'])
            assert tuple(reconstructed) == original
        assert next(reader, None) is None
    return dict(source_file=filename, sha256=digest((directory / filename).read_bytes()), records=len(records),
                state_county_label_pairs=len({record[:2] for record in records}), designation_types=inventory,
                blank_cells=0, explicit_suppression_markers=0, suppression_policy='not stated')


def collect(label, end_month):
    """Stage the complete verified 2024 workbooks. Stop if their undated URLs have rotated."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', label) and end_month == '2025-12'
    destination = SNAPSHOTS / label / ROW
    if destination.exists():
        raise FileExistsError(destination)
    terms = json.loads(Path(str(LICENSE) + '.json').read_text())
    assert digest(LICENSE.read_bytes()) == terms['sha256']
    if any(SNAPSHOTS.glob('*/row_27/manifest.json')):
        if digest(download(terms['address'])) != terms['sha256']:
            raise RuntimeError('Changed license. Source skipped before data requests.')
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temporary:
        staging = Path(temporary) / ROW
        staging.mkdir()
        profiles = {}
        for product, address in FILES.items():
            check_robots(address)
            receipt = json.loads((TEST / (product + '-receipt.json')).read_text())
            body = download(address)
            retrieved = datetime.now(UTC).isoformat()
            assert digest(body) == receipt['sha256'], 'Re-identify the edition at the undated URL'
            assert screen_body(body) == 0
            filename = address.rsplit('/', 1)[1]
            (staging / filename).write_bytes(body)
            save_json(staging / (filename + '.sidecar.json'), dict(source_row=27, source_name=SOURCE,
                source_address=address, request='GET; no query', retrieved_utc=retrieved, sha256=digest(body),
                file_name=filename, file_bytes=len(body), release=RELEASE, status_in_source='not stated',
                terms_file=dict(path=str(LICENSE.relative_to(ROOT)), sha256=terms['sha256'], accepted=False, authority='Q-016'),
                native_geography='facility, geographic area or population group; state and county labels',
                native_time_step='notice as-of date', coverage_start=DATE, coverage_end=DATE,
                collector=dict(path=str(Path(__file__).relative_to(ROOT)), commit=revision), snapshot=label,
                manual_steps='none', notes=NOTICE))
            profiles[product] = derive(staging, filename, product)
        save_json(staging / 'issues.json', dict(products=profiles, geography='No HPSA code or county FIPS. County labels are not whole-county designations.',
                  status='Designated or proposed for withdrawal. No row-level status column.', boundary_vintage='not stated'))
        dictionary = {field: dict(source_name=field, definition='not stated separately from the column heading', unit='text label') for field in EXPECTED_HEADERS}
        save_json(staging / 'dictionary.json', dictionary)
        (staging / 'NOTICE.md').write_text(NOTICE + '\n')
        (staging / 'ODbL-1.0.txt').write_bytes(LICENSE.read_bytes())
        hashes = {path.name: digest(path.read_bytes()) for path in sorted(staging.iterdir())}
        save_json(staging / 'manifest.json', dict(snapshot=label, end_month=end_month, snapshot_date=datetime.now(UTC).date().isoformat(), files=hashes))
        staging.rename(destination)
        print(json.dumps(profiles, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
