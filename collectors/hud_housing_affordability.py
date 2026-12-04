"""Collect the complete, undated HUD county thematic layer, including its native polygons."""
import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import re
import subprocess
import time
from urllib.error import HTTPError
from urllib.parse import urlencode

from census_health_insurance import screen
from hud_coc_boundaries import ROOT, SNAPSHOTS, EVIDENCE, POLICIES, digest, download, save_json

ROW = 'row_43'
SOURCE = 'HUD Comprehensive Housing Affordability Strategy'
PROGRAM = 'collectors/hud_housing_affordability.py'
SERVICE = 'https://egis.hud.gov/arcgis/rest/services/cpdmaps/AcsThematicCounty/MapServer/4/query'
METADATA = Path('access_test/row_43/research_20261203T022819Z-35c5d659_a71e66695216/evidence')
NOTICES = [EVIDENCE/name for name in (*POLICIES,'egis-robots.txt')] + [METADATA/'county-chas-layer.json', METADATA/'county-chas-metadata.xml']
PAGE = 50
MANIFEST = 'manifest.json'
RELEASE = 'HUD eGIS AcsThematicCounty layer 4 (undated)'
FIRST = 'first-2025-12'


def terms(label):
    """Check only the policies and service notices applicable to HUD's own host."""
    notices = []
    for path in NOTICES:
        receipt = json.loads((ROOT/Path(str(path)+'.json')).read_text())
        body = (ROOT/path).read_bytes()
        assert digest(body) == receipt['sha256']
        if label != FIRST:
            try:
                current = download(receipt['address'])
            except HTTPError as error:
                assert path.name == 'egis-robots.txt' and error.code == receipt['status'] == 404
            else:
                assert current == body, 'HUD notice changed; do not collect'
        notices.append(dict(path=str(path),sha256=digest(body),accepted=False))
    return notices


def collect(label,end_month):
    """Enumerate object IDs and require every full feature in stable ID order."""
    assert re.fullmatch(r'[\w-]+',label) and re.fullmatch(r'\d{4}-(0[1-9]|1[012])',end_month)
    notices = terms(label)
    revision = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    directory = SNAPSHOTS/label/ROW
    directory.mkdir(parents=True,exist_ok=True)
    manifest = dict(snapshot=label,end_month=end_month,snapshot_date=datetime.now(UTC).date().isoformat(),files={})
    if (directory/MANIFEST).exists():
        manifest = json.loads((directory/MANIFEST).read_text())
        assert manifest['snapshot'] == label and manifest['end_month'] == end_month
    schema = json.loads((ROOT/METADATA/'autauga-chas.json').read_text())['fields']
    columns = {field['name'] for field in schema}
    started = time.monotonic()

    def page(name,query,validate):
        """Keep original bytes only after checking content and response completeness."""
        path = directory/name
        if name in manifest['files']:
            body = path.read_bytes()
            assert digest(body) == manifest['files'][name]
            response = json.loads(body)
            validate(response)
            return response
        assert not path.exists()
        print(f'{time.monotonic()-started:.1f}s {name}',flush=True)
        address = SERVICE+'?'+urlencode(query)
        body = download(address)
        retrieved = datetime.now(UTC).isoformat()
        screen(body)
        response = json.loads(body)
        validate(response)
        path.write_bytes(body)
        receipt = dict(source_row=43,source_name=SOURCE,source_address=address,request=query,retrieved_utc=retrieved,file_name=name,file_bytes=len(body),sha256=digest(body),release=RELEASE,status_in_source='not stated',terms_file=notices,native_geography='county',native_time_step='not stated in thematic service',coverage_start='not stated',coverage_end='not stated',collector=dict(path=PROGRAM,commit=revision),snapshot=label,manual_steps='none',notes='Source: HUD and U.S. Census Bureau. The separate hosted edition does not date this thematic layer.')
        sidecar = Path(str(path)+'.sidecar.json')
        save_json(sidecar,receipt)
        manifest['files'][name] = digest(body)
        manifest['files'][sidecar.name] = digest(sidecar.read_bytes())
        save_json(directory/MANIFEST,manifest)
        return response

    def validate_ids(response):
        """Reject duplicates or absent object identifiers before requesting pages."""
        identifiers = response['objectIds']
        assert response['objectIdFieldName'] == 'OBJECTID' and identifiers and len(identifiers) == len(set(identifiers))

    inventory = page('object-ids.json',dict(where='1=1',returnIdsOnly='true',f='json'),validate_ids)
    identifiers = sorted(inventory['objectIds'])
    for offset in range(0,len(identifiers),PAGE):
        def validate_features(response):
            """Verify this exact inventory slice, all fields, text geocodes and polygons."""
            features = response['features']
            assert [feature['attributes']['OBJECTID'] for feature in features] == identifiers[offset:offset+PAGE]
            assert response['spatialReference']['latestWkid'] == 3857
            for feature in features:
                assert set(feature['attributes']) == columns and feature['geometry']['rings']
                assert re.fullmatch('[0-9]{5}',feature['attributes']['GEOID'])
        query = dict(where='1=1',outFields='*',returnGeometry='true',orderByFields='OBJECTID ASC',resultOffset=offset,resultRecordCount=PAGE,f='json')
        page(f'counties-{offset:04}.json',query,validate_features)
    print(f'{len(identifiers)} features; {len(columns)} attributes each')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
