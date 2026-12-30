"""Collect the complete county-to-county workbooks for four documented ACS editions."""
import argparse
from datetime import datetime, timezone
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
import re
import subprocess
import time
from zipfile import ZipFile

from census_gazetteer import ROOT, SNAPSHOTS, POLICIES, EVIDENCE, digest, download, policy_section, save_json

ROW = 'row_55'
SOURCE = 'ACS county-to-county commuting flows'
PROGRAM = 'collectors/acs_commuting.py'
PAGES = ROOT / 'access_test/row_55/research_20261203T022819Z-35c5d659_7aa9bc56f9c5/evidence'
YEARS = (2010, 2013, 2015, 2020)
LINKEVIDENCE = 'vintage{}.response'
ADDRESS = re.compile(r'//www2\.census\.gov/programs-surveys/[^?#]+/table[12]\.xlsx')


class CountyWorkbooks(HTMLParser):
    """Read both county tables from each edition, including the interim travel-mode table."""
    def __init__(self):
        super().__init__()
        self.address = None
        self.text = []
        self.links = {}

    def handle_starttag(self, tag, attributes):
        """Start a title at the publisher's workbook link."""
        if tag == 'a':
            address = dict(attributes).get('href') or ''
            if ADDRESS.fullmatch(address):
                self.address = 'https:' + address
                self.text = []

    def handle_data(self, data):
        """Retain visible link wording, including nested spans."""
        if self.address:
            self.text.append(data)

    def handle_endtag(self, tag):
        """Validate the table's geographic level before accepting the inventory entry."""
        if tag == 'a' and self.address:
            title = ' '.join(''.join(self.text).split())
            assert 'County to Workplace County' in title or 'County to County' in title
            assert self.address not in self.links
            self.links[self.address] = title
            self.address = None


def collect(label, end_month):
    """Collect the inventoried originals without filtering places, modes, or margins."""
    assert re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]*', label)
    if end_month != '2025-12':
        raise ValueError('This release inventory is verified for the December 2025 snapshot only.')
    directory = SNAPSHOTS / label / ROW
    if directory.exists():
        raise FileExistsError(directory)
    update = any(SNAPSHOTS.glob('*/' + ROW + '/manifest.json'))
    terms = []
    for filename, address in POLICIES.items():
        path = EVIDENCE / filename
        saved = (ROOT / path).read_bytes()
        if update and policy_section(saved) != policy_section(download(address)):
            raise RuntimeError(f'Changed terms at {address}; skipping before data retrieval.')
        terms.append(dict(path=str(path), sha256=digest(saved), accepted=False))
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    directory.mkdir(parents=True)
    manifest = dict(snapshot=label, end_month=end_month, snapshot_date=datetime.now(timezone.utc).date().isoformat(), files={})
    start = time.monotonic()
    for year in YEARS:
        index = CountyWorkbooks()
        index.feed((PAGES / LINKEVIDENCE.format(year)).read_text())
        assert len(index.links) == 2
        for address, title in index.links.items():
            assert f'{year - 4}-{year}' in title
            name = f'{year}_' + address.rsplit('/', 1)[1]
            print(f'{time.monotonic()-start:.1f}s GET {name}', flush=True)
            body = download(address)
            retrieved = datetime.now(timezone.utc).isoformat()
            with ZipFile(BytesIO(body)) as archive:
                assert archive.testzip() is None and 'xl/worksheets/sheet1.xml' in archive.namelist()
            (directory / name).write_bytes(body)
            sidecar = directory / (name + '.sidecar.json')
            save_json(sidecar, dict(source_row=55, source_name=SOURCE, source_address=address,
                request='GET; no query or form', retrieved_utc=retrieved, file_name=name, file_bytes=len(body),
                sha256=digest(body), release=title, status_in_source='not stated', terms_file=terms,
                native_geography='residence county and workplace geography, including foreign destinations',
                native_time_step='pooled five-year estimates', coverage_start=f'{year-4}-01-01', coverage_end=f'{year}-12-31',
                collector=dict(path=PROGRAM, commit=revision), snapshot=label, manual_steps='none',
                notes='Source: U.S. Census Bureau, American Community Survey. Period is the survey window, not the release date.'))
            manifest['files'][name] = digest(body)
            manifest['files'][sidecar.name] = digest(sidecar.read_bytes())
            save_json(directory / 'manifest.json', manifest)
            time.sleep(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
