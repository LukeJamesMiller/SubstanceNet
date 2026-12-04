"""Collect the historical Continuum of Care polygons on HUD's own GIS service."""
import argparse
from collections import Counter
from datetime import UTC, datetime
import json
from pathlib import Path
import subprocess
import time
from urllib.error import HTTPError
from urllib.parse import urlencode

from census_health_insurance import screen
from hud_coc_boundaries import ROOT, SNAPSHOTS, ROW, SOURCE, EVIDENCE, POLICIES, digest, download, save_json

ENDPOINT = 'https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/4/query'
NOTICES = (*POLICIES, 'egis-robots.txt', 'cart-info.txt', 'cart-metadata-srv.txt')
INVENTORY = 'cart-vintages.txt'
FIELDS = 'cart-dc.txt'
PAGE_SIZE = 24
FIRST_LABEL = 'first-2025-12'
MANIFEST = 'manifest.json'


def notice_inventory(label):
    """Use the verified HUD policies and direct-service notices, not hosted Esri terms."""
    notices = []
    for name in NOTICES:
        path = EVIDENCE/name
        receipt = json.loads((ROOT/Path(str(path)+'.json')).read_text())
        body = (ROOT/path).read_bytes()
        assert digest(body) == receipt['sha256']
        if label != FIRST_LABEL:
            try:
                current = download(receipt['address'])
            except HTTPError as error:
                assert error.code == receipt['status'] == 404 and name == 'egis-robots.txt'
            else:
                assert current == body, 'HUD policy or service notice changed; stop'
        notices.append(dict(path=str(path), sha256=receipt['sha256'], accepted=False))
    return notices


def collect(label, end_month):
    """Page through all attributes and full geometries in object-ID order; verify vintage totals."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    assert manifest['snapshot'] == label and manifest['end_month'] == end_month
    notices = notice_inventory(label)
    expected = Counter()
    for feature in json.loads((ROOT/EVIDENCE/INVENTORY).read_text())['features']:
        entry = feature['attributes']
        if '2016' <= entry['YEAR'] <= end_month[:4]:
            expected[entry['YEAR'],entry['VINTAGE_DATE']] = int(entry['FEATURES'])
    schema = json.loads((ROOT/EVIDENCE/FIELDS).read_text())
    columns = {field['name'] for field in schema['fields']}
    revision = subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    started = time.monotonic()
    observed = Counter()
    for year in sorted({key[0] for key in expected}):
        total = sum(count for key,count in expected.items() if key[0] == year)
        previous_id = -1
        for offset in range(0,total,PAGE_SIZE):
            query = dict(where=f"YEAR='{year}'", outFields='*', returnGeometry='true', orderByFields='OBJECTID ASC', resultRecordCount=PAGE_SIZE,resultOffset=offset,f='json')
            address = ENDPOINT+'?'+urlencode(query)
            path = directory/f'cart-{year}-offset-{offset:04}.json'
            fresh = path.name not in manifest['files']
            if fresh:
                assert not path.exists()
                print(f'{time.monotonic()-started:.1f}s: {year}, offset {offset}/{total}', flush=True)
                body = download(address)
                retrieved = datetime.now(UTC).isoformat()
                screen(body)
            else:
                body = path.read_bytes()
                assert digest(body) == manifest['files'][path.name]
            response = json.loads(body)
            assert response['geometryType'] == schema['geometryType'] and response['spatialReference'] == schema['spatialReference']
            assert len(response['features']) == min(PAGE_SIZE,total-offset)
            for feature in response['features']:
                attributes = feature['attributes']
                assert set(attributes) == columns and attributes['YEAR'] == year
                assert attributes['OBJECTID'] > previous_id
                previous_id = attributes['OBJECTID']
                observed[year,attributes['VINTAGE_DATE']] += 1
                assert feature['geometry']['rings']
            if fresh:
                receipt = dict(source_row=5,source_name=SOURCE,source_address=address,request=query,retrieved_utc=retrieved,sha256=digest(body),file_name=path.name,file_bytes=len(body),release=f'HUD CART YEAR={year}',status_in_source='not stated',terms_file=notices,native_geography='Continuum of Care',native_time_step='annual boundary edition',coverage_start=year,coverage_end=year,collector=dict(path='collectors/hud_coc_history.py',commit=revision),snapshot=label,manual_steps='none',notes='Source: HUD. YEAR is a boundary label, not a validity interval. VINTAGE_DATE is preserved on each feature.')
                path.write_bytes(body)
                sidecar = Path(str(path)+'.sidecar.json')
                save_json(sidecar,receipt)
                manifest['files'][path.name] = receipt['sha256']
                manifest['files'][sidecar.name] = digest(sidecar.read_bytes())
                save_json(directory/MANIFEST,manifest)
    assert observed == expected, 'Incomplete feature counts by year and vintage date'
    print(f'{sum(observed.values())} features across {len(observed)} vintage groups')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot,arguments.end_month)
