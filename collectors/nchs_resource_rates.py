"""Collect the unformatted county-rate resource as published."""
import argparse
import csv
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import subprocess
from time import sleep
from urllib.parse import urlencode

from census_gazetteer import ROOT, SNAPSHOTS, digest, download, save_json
from cdc_county_overdose import POLICY, POLICY_BODY, checked_host
from nchs_modeled_rates import EVIDENCE, HOST, PROFILE, PUBLIC_POLICY, ROW

CODE = 'rpvx-m2md'
RESOURCE = HOST+'/resource/'+CODE+'.csv'
FILE_NAME = CODE+'-resource.csv'


def collect_resource(label, end_month):
    """Request all records in key order, without a geographic or time filter."""
    directory = SNAPSHOTS/label/ROW
    manifest_path = directory/'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    assert manifest['end_month'] == end_month and manifest['snapshot'] == label
    if CODE+'.csv' not in manifest['files']:
        return  # Edition is outside this snapshot's release window.
    original = directory/FILE_NAME
    if original.exists():
        raise FileExistsError(original)
    checked_host('https://www.usa.gov', [POLICY], 10)
    saved_article, = POLICY_BODY.findall(PUBLIC_POLICY.read_bytes())
    live_article, = POLICY_BODY.findall(download(POLICY))
    if saved_article != live_article:
        raise RuntimeError('USAGov policy changed. Skipped before data request.')
    checked_host(HOST,[PROFILE.format(CODE), RESOURCE],1)
    profile = json.loads(download(PROFILE.format(CODE)))
    saved = json.loads((EVIDENCE/(CODE+'.txt')).read_bytes())
    for field in ('license','licenseId','attribution','description'):
        if profile.get(field) != saved.get(field):
            raise RuntimeError(f'Changed {field}. Skipped before data request.')
    size = int(profile['columns'][0]['cachedContents']['count'])
    query = {'$limit':str(size+1),'$order':'fips,year'}
    address = RESOURCE+'?'+urlencode(query)
    sleep(1)
    body = download(address)
    retrieved = datetime.now(timezone.utc).isoformat()
    source = csv.DictReader(io.StringIO(body.decode('utf-8-sig'),newline=''))
    names = {column['fieldName']:column['name'] for column in profile['columns']}
    assert source.fieldnames == list(names)
    seen = set()
    for record in source:
        key = record['fips'], record['year']
        assert key not in seen and None not in record and None not in record.values()
        seen.add(key)
    assert len(seen) == size
    bulk_file = CODE+'.csv'
    metadata = json.loads((directory/(bulk_file+'.sidecar.json')).read_text())
    revision = datetime.fromtimestamp(profile['rowsUpdatedAt'],timezone.utc).date()
    assert metadata['release'].endswith(str(revision))
    commit = subprocess.check_output(['git','rev-parse','HEAD'],text=True,cwd=ROOT).strip()
    metadata.update(source_address=address,request=query,retrieved_utc=retrieved,sha256=digest(body),file_name=FILE_NAME,file_bytes=len(body),collector={'path':str(Path(__file__).relative_to(ROOT)),'commit':commit},notes=profile['metadata']['custom_fields']['Data Quality']['Suggested Citation'].replace('[Last accessed date]',retrieved[:10])+' No federal endorsement is implied.')
    sidecar = directory/(FILE_NAME+'.sidecar.json')
    original.write_bytes(body)
    save_json(sidecar,metadata)
    for artifact in (original,sidecar):
        manifest['files'][artifact.name] = digest(artifact.read_bytes())
    save_json(manifest_path,manifest)
    print(FILE_NAME,len(body),len(seen),flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect_resource(arguments.snapshot,arguments.end_month)
