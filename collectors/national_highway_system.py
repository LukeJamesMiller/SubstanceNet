"""Collect the next bounded set of native line features for each authorized edition."""
import argparse
from datetime import UTC, datetime
from io import BytesIO
import json
import math
from pathlib import Path
import subprocess
from urllib.parse import urlencode
from zipfile import ZipFile, ZIP_DEFLATED

from census_gazetteer import ROOT, SNAPSHOTS, digest, download, save_json
from census_health_insurance import screen
from highway_inventory import BASE, CREDIT, EVIDENCE, LAYERS, RECORDS

PAGE_SIZES = {'2024.05.01': 500, '2025.08.08': 200}
PAGES_PER_EDITION = 50
ROW = 'row_59'
SOURCE = 'FHWA National Highway System'
PROGRAM = 'collectors/national_highway_system.py'
MANIFEST = 'manifest.json'
MEMBER = 'features.json'


def collect(label, end_month):
    """Package every page with unchanged edition metadata. Do not transfer a bare feature file."""
    assert (label, end_month) == ('first-2025-12', '2025-12'), 'A later snapshot requires a fresh terms and inventory check.'
    revision = subprocess.check_output(['git','rev-parse','HEAD'], text=True, cwd=ROOT).strip()
    directory = SNAPSHOTS / label / ROW
    directory.mkdir(exist_ok=True)
    manifest_path = directory / MANIFEST
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else dict(snapshot=label, end_month=end_month, snapshot_date=datetime.now(UTC).date().isoformat(), files={})
    for version, (layer, notices) in LAYERS.items():
        page_size = PAGE_SIZES[version]
        with ZipFile(RECORDS / f'{version}-inventory.zip') as inventory:
            counts = json.loads(inventory.read('inventory.json'))['features']
            count, = [feature['attributes'] for feature in counts]
            assert count['VERSION'] == version
            total = count['segments']
            metadata = {name:inventory.read(name) for name in notices}
        terms = []
        for name, content in metadata.items():
            assert content == (EVIDENCE / name).read_bytes()
            terms.append(dict(path=str((EVIDENCE/name).relative_to(ROOT)), sha256=digest(content), accepted=False))
        cursor = -1
        collected = 0
        for prior in sorted(directory.glob(f'{version}-*.zip.sidecar.json')):
            receipt = json.loads(prior.read_bytes())
            assert digest(prior.read_bytes()) == manifest['files'][prior.name]
            assert receipt['previous_object_id'] == cursor
            cursor = receipt['last_object_id']
            collected += receipt['feature_count']
        for page in range(PAGES_PER_EDITION):
            if collected == total:
                break
            query = dict(where=f'OBJECTID > {cursor}', outFields='*', orderByFields='OBJECTID ASC', returnGeometry='true', resultRecordCount=page_size, f='json')
            address = BASE + layer + '/query?' + urlencode(query)
            print(version, collected, '/', total, flush=True)
            body = download(address)
            retrieved = datetime.now(UTC).isoformat()
            screen(body)
            decoded = json.loads(body)
            assert decoded['geometryType'] == 'esriGeometryPolyline' and decoded['spatialReference']['wkid'] == 4326
            features = decoded['features']
            assert 0 < len(features) <= min(total-collected, page_size)
            fields = {column['name'] for column in decoded['fields']}
            previous = cursor
            vertices = 0
            for feature in features:
                attributes = feature['attributes']
                assert attributes['VERSION'] == version and fields == set(attributes)
                assert attributes['OBJECTID'] > cursor
                cursor = attributes['OBJECTID']
                for path in feature['geometry']['paths']:
                    assert len(path) >= 2
                    for point in path:
                        assert len(point) >= 2 and all(math.isfinite(number) for number in point[:2])
                        assert -180 <= point[0] <= 180 and -90 <= point[1] <= 90
                        vertices += 1
            original = dict(member=MEMBER, sha256=digest(body), bytes=len(body), address=address, retrieved_utc=retrieved)
            buffer = BytesIO()
            with ZipFile(buffer, 'w', ZIP_DEFLATED) as archive:
                archive.writestr(MEMBER, body)
                archive.writestr('receipt.json', json.dumps(original, indent=2))
                archive.writestr('ACKNOWLEDGMENT.txt', CREDIT)
                for name, content in metadata.items():
                    archive.writestr(name, content)
            destination = directory / f'{version}-{collected:07d}.zip'
            assert not destination.exists()
            payload = buffer.getvalue()
            destination.write_bytes(payload)
            with ZipFile(destination) as archive:
                assert archive.testzip() is None and archive.read(MEMBER) == body
                for name, content in metadata.items():
                    assert archive.read(name) == content
            sidecar = Path(str(destination)+'.sidecar.json')
            save_json(sidecar, dict(source_row=59, source_name=SOURCE, source_address=address, request=query, retrieved_utc=retrieved,
                file_name=destination.name, file_bytes=len(payload), sha256=digest(payload), original_response=original,
                release=version, status_in_source='not marked provisional or final', terms_file=terms, native_geography='road segment',
                native_time_step='dated network edition', coverage_start=version.replace('.','-'), coverage_end=version.replace('.','-'),
                collector=dict(path=PROGRAM,commit=revision), snapshot=label, manual_steps='none', notes='Generated distribution ZIP. Original feature query bytes and complete publisher metadata are members. Preserve the metadata in every transfer under Q-022.',
                previous_object_id=previous, last_object_id=cursor, feature_count=len(features), coordinate_count=vertices))
            manifest['files'][destination.name] = digest(payload)
            manifest['files'][sidecar.name] = digest(sidecar.read_bytes())
            save_json(manifest_path, manifest)
            collected += len(features)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    arguments = parser.parse_args()
    collect(arguments.snapshot, arguments.end_month)
