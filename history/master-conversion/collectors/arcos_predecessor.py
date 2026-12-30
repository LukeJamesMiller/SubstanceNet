"""Collect the six separately published 2015 ARCOS reports into an incomplete snapshot."""
import argparse
from datetime import datetime, timezone
from io import BytesIO
import json
import re
import subprocess
import time
from urllib.parse import urljoin

from pypdf import PdfReader
from census_gazetteer import ROOT, SNAPSHOTS, digest, download, save_json

ROW = 'row_22'
EVIDENCE = ROOT / 'access_test/row_22/research_20261203T022819Z-35c5d659_13c714513598'
INDEX = EVIDENCE / 'evidence/report-index.sanitized.html'
LINKS = re.compile(r'href="(2015/2015_rpt([123457]).pdf)"[^>]*title="([^"]+)"')
RANGES = re.compile(r'(\d{1,2}/\d{1,2}/2015)\s+(?:TO|THROUGH|-)\s+(\d{1,2}/\d{1,2}/2015)', re.I)
GEOGRAPHY = {'1':'registrant ZIP prefix by state', '2':'state or territory', '3':'state or territory',
             '4':'state or territory', '5':'state or territory', '7':'national'}
PROGRAM = 'collectors/arcos_predecessor.py'


def collect_predecessor(label, end_month):
    """Use the publisher's six links, not names extrapolated from combined editions."""
    assert re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]*', label)
    destination = SNAPSHOTS / label / ROW
    manifest = json.loads((destination/'manifest.json').read_text())
    assert manifest['snapshot'] == label and manifest['end_month'] == end_month
    receipts = {item['label']:item for item in map(json.loads, (EVIDENCE/'requests.jsonl').read_text().splitlines())}
    links = LINKS.findall(INDEX.read_text())
    assert len(links) == 6 and {number for _, number, _ in links} == set(GEOGRAPHY)
    template = json.loads((destination/'report_yr_2016.pdf.sidecar.json').read_text())
    assert digest((ROOT/template['terms_file']['path']).read_bytes()) == template['terms_file']['sha256']
    commit = subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT,text=True).strip()
    started = time.monotonic()
    for relative, number, title in links:
        address = urljoin(receipts['report-index']['url'], relative)
        name = relative.split('/')[-1]
        if name in manifest['files']:
            assert digest((destination/name).read_bytes()) == manifest['files'][name]
            continue
        assert not (destination/name).exists()
        print(f'{time.monotonic()-started:.1f}s: {title}', flush=True)
        body = download(address)
        timestamp = datetime.now(timezone.utc).isoformat()
        assert body.startswith(b'%PDF-') and body.rstrip().endswith(b'%%EOF')
        document = PdfReader(BytesIO(body))
        heading = document.pages[0].extract_text()
        spans = set(RANGES.findall(heading))
        assert len(spans) <= 1
        coverage = ['not verified from heading'] * 2
        if spans:
            coverage = [datetime.strptime(value,'%m/%d/%Y').date().isoformat() for value in spans.pop()]
        sidecar = dict(template, source_address=address, retrieved_utc=timestamp, sha256=digest(body),
            file_name=name,file_bytes=len(body),release='2015 '+title, native_geography=GEOGRAPHY[number],
            native_time_step='quarter and cumulative period' if number in ('1','2','3') else 'cumulative reporting period',
            coverage_start=coverage[0],coverage_end=coverage[1], collector=dict(path=PROGRAM,commit=commit),
            notes=dict(citation=template['notes']['citation'], pdf_created=document.metadata.get('/CreationDate','not stated'),
                       pages=len(document.pages),publication_date='not established by PDF creation date'))
        (destination/name).write_bytes(body)
        metadata = destination/(name+'.sidecar.json')
        save_json(metadata, sidecar)
        manifest['files'][name] = sidecar['sha256']
        manifest['files'][metadata.name] = digest(metadata.read_bytes())
        save_json(destination/'manifest.json', manifest)
        time.sleep(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect_predecessor(arguments.snapshot, arguments.end_month)
