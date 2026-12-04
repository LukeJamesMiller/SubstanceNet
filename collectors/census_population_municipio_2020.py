"""Recover the full 2020 date coverage from the Census municipios directory."""
import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urljoin

from census_population import CREDIT, MANIFEST, ROOT, ROW, SNAPSHOTS, SOURCE, USER_AGENT
from census_population import digest, download, policies, save_json, screen
from derive_municipio_age_series import derive_file
from inventory_municipio_characteristics import DIRECTORY, LINK

LISTING = DIRECTORY/'2020-asrh.html'
PUBLISHED_NAME = 'PRM-EST2020-AGESEX.csv'
LOCAL_NAME = 'municipios-'+PUBLISHED_NAME
DEFINITIONS = 'municipios-2020-agesex-definitions.json'
ISSUES = 'municipios-2020-agesex-issues.json'


def collect(label, end_month):
    """Preserve the separately listed original and rebuild every municipio-date row."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',label) and end_month == '2025-12'
    directory = SNAPSHOTS/label/ROW
    manifest = directory/MANIFEST
    metadata = json.loads(manifest.read_text())
    files = metadata['files']
    corpus = LISTING.read_bytes()
    listing_record = json.loads(LISTING.with_suffix('.html.json').read_text())
    assert digest(corpus) == listing_record['sha256'] and PUBLISHED_NAME.encode() in LINK.findall(corpus)
    address = urljoin(listing_record['address'],PUBLISHED_NAME)
    if LOCAL_NAME not in files:
        assert not (directory/LOCAL_NAME).exists()
        notices, rules = policies(any(path != manifest for path in SNAPSHOTS.glob(f'*/{ROW}/{MANIFEST}')))
        assert rules.can_fetch(USER_AGENT,address)
        body = download(address)
        retrieved = datetime.now(UTC).isoformat()
        screen(body)
        assert body.startswith(b'SUMLEV,MUNICIPIO,')
        (directory/LOCAL_NAME).write_bytes(body)
        sidecar = directory/(LOCAL_NAME+'.sidecar.json')
        revision = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
        save_json(sidecar,dict(source_row=2,source_name=SOURCE,source_address=address,request='GET; no query',
            retrieved_utc=retrieved,sha256=digest(body),file_name=LOCAL_NAME,file_bytes=len(body),release='Vintage 2020',
            status_in_source='not stated',terms_file=notices,native_geography='Puerto Rico municipio',
            native_time_step='population and median age at reference date',coverage_start='2010-04-01',coverage_end='2020-07-01',
            collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=revision),snapshot=label,manual_steps='none',
            notes=CREDIT+' Local filename distinguishes the municipios directory. Census filename: '+PUBLISHED_NAME))
        files[LOCAL_NAME] = digest(body)
        files[sidecar.name] = digest(sidecar.read_bytes())
        save_json(manifest,metadata)
    _,definitions,report = derive_file(directory,files,2020,'agesex',municipio_directory=True)
    for name, document in ((DEFINITIONS,definitions),(ISSUES,report)):
        save_json(directory/name,document)
        content = (directory/name).read_bytes()
        screen(content)
        files[name] = digest(content)
    save_json(manifest,metadata)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
