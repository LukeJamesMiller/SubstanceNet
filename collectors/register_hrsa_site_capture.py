"""Register one verified HRSA archive file and reconstruct each native table offline."""
import argparse
import io
import json
from pathlib import Path
import shutil
from zipfile import ZipFile
from xml.etree import ElementTree

from index_changed_source import index
from parse_hrsa_sites import write_checked_table
from recover_hrsa_site_years import CAPTURES, ROOT
from register_hrsa_sites import digest, save
from validate_hrsa_original import MAIN, csv_rows, require, xml_rows

COLLECTOR = 'collectors/recover_hrsa_site_years.py (acquisition code preserved at cf829c4f)'
ROW = 'row_28'


def register(workspace, capture, snapshot):
    """Identify the edition by its internal date, not its archive timestamp."""
    root = ROOT / 'snapshots' / snapshot / ROW
    manifest = json.loads((root / 'manifest.json').read_text())
    prefix = 'sites-' + capture
    receipt = json.loads((workspace / 'receipts' / (prefix + '.json')).read_text())
    profile = json.loads((workspace / (prefix + '-profile.json')).read_text())
    source = workspace / receipt['body']
    require(receipt['complete'] and receipt['http_status'] == 200, 'Incomplete transfer')
    require(digest(source) == receipt['sha256'] == profile['sha256'], 'Wrong staged original')
    require(profile['verified_cdx_payload_digest'] and profile['capture_timestamp_utc'] == capture, 'Wrong capture')
    date = profile['internal_refresh_date']
    require(profile['scope'] == 'in scope' and date[:7] <= manifest['end_month'], 'Out of scope')
    directory = root / date
    directory.mkdir(exist_ok=False)
    target = directory / receipt['url'].rsplit('/', 1)[1]
    shutil.copyfile(source, target)
    body = target.read_bytes()
    require(digest(target) == profile['sha256'], 'Copy failed')
    sidecar = json.loads(next(root.glob('*.csv.sidecar.json')).read_text())
    sidecar.update(source_address=receipt['url'], retrieved_utc=receipt['finished_utc'], sha256=profile['sha256'],
                   file_name=str(target.relative_to(root)), file_bytes=len(body), release='Warehouse refresh ' + date,
                   coverage_start=date, coverage_end=date, collector=COLLECTOR, capture_utc=receipt['headers']['Memento-Datetime'],
                   publisher_address=receipt['url'].split('id_/')[1], snapshot=snapshot)
    save(directory / (target.name + '.sidecar.json'), sidecar)
    checks = []
    if CAPTURES[capture] == 'xlsx':
        with ZipFile(io.BytesIO(body)) as workbook:
            sheets = ElementTree.fromstring(workbook.read('xl/workbook.xml')).find(MAIN + 'sheets')
            require(len(sheets) == 2 and sheets[1].get('name') == 'Data Dictionary', 'Unexpected workbook layout')
        tables = [('sites', list(xml_rows(body, 1, False))), ('dictionary', list(xml_rows(body, 2, False)))]
    else:
        tables = [('sites', list(csv_rows(body)))]
    for label, records in tables:
        primary = label == 'sites'
        width = profile['columns'] if primary else len(records[0])
        count = profile['rows'] if primary else len(records) - 1
        check = write_checked_table(directory / (label + '.csv.gz'), records, count, width,
                                    primary and profile['header_only_terminal_delimiter'])
        checks.append(dict(**check, source_sha256=profile['sha256'], refresh_date=date))
    save(directory / 'verification.json', checks)
    for path in directory.iterdir():
        manifest['files'][str(path.relative_to(root))] = digest(path)
    save(root / 'manifest.json', manifest)
    index(snapshot, ROW)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workspace', type=Path)
    parser.add_argument('capture', choices=CAPTURES)
    parser.add_argument('snapshot')
    args = parser.parse_args()
    register(args.workspace, args.capture, args.snapshot)
