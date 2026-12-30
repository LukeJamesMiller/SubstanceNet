"""Collect the separately selected CMS geographic prescribing-rate releases."""
import argparse
from collections import Counter
import csv
from datetime import date, datetime, timezone
import io
import json
from pathlib import Path
import re
import subprocess
from time import monotonic, sleep
from urllib.parse import unquote, urlsplit
from urllib.robotparser import RobotFileParser

from census_gazetteer import ROOT, SNAPSHOTS, USER_AGENT, download, digest, save_json
from cdc_county_overdose import POLICY, POLICY_BODY, checked_host

EVIDENCE = ROOT/'access_test/row_16/evidence'
HOST = 'https://data.cms.gov'
CATALOG = HOST+'/v1-1-data.json'
PRODUCTS = {16: ('Medicare Part D','CMS Medicare Part D opioid prescribing rates by geography'),
            17: ('Medicaid','CMS Medicaid opioid prescribing rates by geography')}
DELAY = 10


class CMSFiles:
    """Keep CMS requests on the reviewed host and space every request."""
    def __init__(self):
        """Read the saved, verified CMS robots policy and destination."""
        self.rules = RobotFileParser()
        self.rules.parse((EVIDENCE/'data-robots-final.txt').read_text().splitlines())
        self.last = monotonic()

    def get(self, address):
        """Fetch only a permitted direct file; unexpected redirects stop the collector."""
        assert address.startswith(HOST+'/') and self.rules.can_fetch(USER_AGENT,address)
        sleep(max(0,DELAY-(monotonic()-self.last)))
        self.last = monotonic()
        return download(address)


def entry(body, title):
    """Require a unique exact CMS catalog title."""
    selected, = [item for item in json.loads(body)['dataset'] if item['title']==title]
    return selected


def collect(number, label, end_month):
    """Retain every attachment offered for the dated distribution, without row filters."""
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',label) and date.fromisoformat(end_month+'-01')>=date(2017,1,1)
    prefix, source = PRODUCTS[number]
    title = prefix+' Opioid Prescribing Rates - by Geography'
    row = f'row_{number}'
    directory = SNAPSHOTS/label/row
    assert not directory.exists()
    client = CMSFiles()
    if any(SNAPSHOTS.glob('*/'+row+'/manifest.json')):
        # On updates recheck the reviewed rules, FAQ and government-works notice.
        from urllib.request import Request, build_opener, HTTPRedirectHandler
        from urllib.error import HTTPError
        class StopRedirect(HTTPRedirectHandler):
            """Inspect the first hop without following it."""
            def redirect_request(self,*args):
                """Return the redirect as an HTTPError for host validation."""
                return None
        try:
            with build_opener(StopRedirect()).open(Request(HOST+'/robots.txt',headers={'User-Agent':USER_AGENT}),timeout=40) as response:
                rules_body = response.read()
        except HTTPError as reply:
            assert reply.code==302 and reply.headers['Location']==json.loads((EVIDENCE/'data-robots-final.txt.json').read_bytes())['address']
            rules_body = client.get(reply.headers['Location'])
        assert rules_body==(EVIDENCE/'data-robots-final.txt').read_bytes(), 'Review changed robots rules'
        faq = json.loads((EVIDENCE/'api-faq.txt.json').read_bytes())['address']
        assert client.get(faq)==(EVIDENCE/'api-faq.txt').read_bytes(), 'Review changed CMS FAQ before downloading'
        checked_host('https://www.usa.gov',[POLICY],10)
        prior, = POLICY_BODY.findall((EVIDENCE/'works-current.txt').read_bytes())
        current, = POLICY_BODY.findall(download(POLICY))
        assert prior==current, 'Review changed government-works policy before downloading'
    catalog = entry(client.get(CATALOG),title)
    baseline = entry((EVIDENCE/'legacy-catalog.txt').read_bytes(),title)
    for field in ('license','accessLevel','accessRights'):
        assert catalog[field]==baseline[field], 'Review CMS catalog permissions before downloading'
    distribution, = [item for item in catalog['distribution'] if item['format']=='CSV']
    resources = json.loads(client.get(distribution['resourcesAPI']))['data']
    assert len(resources)==3 and resources[0]['downloadURL']==distribution['downloadURL']
    commit = subprocess.check_output(['git','rev-parse','HEAD'],text=True,cwd=ROOT).strip()
    terms = []
    for name in ('legacy-catalog.txt','api-faq.txt','works-current.txt'):
        path = EVIDENCE/name
        terms.append(dict(path=str(path.relative_to(ROOT)),sha256=digest(path.read_bytes()),accepted=False))
    directory.mkdir(parents=True)
    files = {}
    for resource in resources:
        address = resource['downloadURL']
        path = directory/unquote(Path(urlsplit(address).path).name)
        data = client.get(address)
        retrieved = datetime.now(timezone.utc).isoformat()
        assert len(data)==resource['fileSize']
        if path.suffix.lower()=='.csv':
            reader = csv.DictReader(io.StringIO(data.decode('utf-8-sig'),newline=''))
            assert 'Year' in reader.fieldnames
            years = Counter()
            for record in reader:
                assert None not in record and None not in record.values() and re.fullmatch(r'\d{4}',record['Year'])
                years[record['Year']] += 1
            assert any('2017'<=year<=end_month[:4] for year in years)
            start, end = min(years),max(years)
        else:
            assert path.suffix.lower()=='.pdf' and data.startswith(b'%PDF-') and b'%%EOF' in data[-1024:]
            start = end = 'documentation; no observation period'
        path.write_bytes(data)
        sidecar = directory/(path.name+'.sidecar.json')
        save_json(sidecar,dict(source_row=number,source_name=source,source_address=address,request='GET; no query',retrieved_utc=retrieved,
            sha256=digest(data),file_name=path.name,file_bytes=len(data),release=resource['name'],status_in_source='not stated',
            terms_file=terms,native_geography='as documented for the CMS geographic rate product',native_time_step='annual',
            coverage_start=start,coverage_end=end,collector=dict(path=str(Path(__file__).relative_to(ROOT)),commit=commit),snapshot=label,
            manual_steps='none',notes='Source: Centers for Medicare & Medicaid Services. No endorsement is implied. '+distribution['title']))
        for artifact in (path,sidecar):
            files[artifact.name] = digest(artifact.read_bytes())
        save_json(directory/'manifest.json',dict(snapshot=label,end_month=end_month,snapshot_date=retrieved[:10],files=files,rows_by_year=years))
        print(path.name,len(data),flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('row',type=int,choices=PRODUCTS)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.row,arguments.snapshot,arguments.end_month)
