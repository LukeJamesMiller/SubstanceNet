"""Reshape and reconstruct edition-specific highway features without geographic attribution."""
import argparse
from collections import Counter
import csv
from io import TextIOWrapper
import json
from pathlib import Path
import re
import time
import xml.etree.ElementTree as ElementTree
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from census_gazetteer import SNAPSHOTS, digest, save_json
from highway_inventory import CREDIT, EVIDENCE, LAYERS

ROW = 'row_59'
MANIFEST = 'manifest.json'
TABLE = 'native-segments.csv'
COLUMNS = 'geo_type geo_code geo_vintage period_start period_end variable value_as_published value value_flag source_release'.split()
GEOMETRY = re.compile(r',"geometry":(\{"paths":\[[^{}]*?\]\})')
NUMERIC = re.compile(r'-?(?:0|[1-9][0-9]*)(?:\.\d+)?(?:[eE][+-]?\d+)?')
PART_PAGES = 50
SIZE_LIMIT = 100_000_000
CSV_LIMIT = 16_000_000
UNKNOWN = 'not stated'


def member(name):
    """Fix container timestamps for local reproducibility."""
    info = ZipInfo(name)
    info.compress_type = ZIP_DEFLATED
    return info


def read_page(path, manifest):
    """Preserve numeric token spellings and capture each original geometry object as text."""
    assert digest(path.read_bytes()) == manifest['files'][path.name]
    with ZipFile(path) as archive:
        raw = archive.read('features.json')
        assert digest(raw) == json.loads(archive.read('receipt.json'))['sha256']
    text = raw.decode('utf-8')
    page = json.loads(text, parse_float=str, parse_int=str)
    shapes = GEOMETRY.findall(text)
    assert len(shapes) == len(page['features'])
    return page, shapes, digest(raw)


def source_cells(feature, shape):
    """Keep null, blank strings and literal spaces distinct; do not decode numeric sentinels."""
    assert set(feature) == {'attributes', 'geometry'}
    assert json.loads(shape, parse_float=str, parse_int=str) == feature['geometry']
    for name, value in feature['attributes'].items():
        if value is None:
            yield name, 'null', '', 'missing_in_source'
        else:
            assert isinstance(value, str)
            numeric = value if NUMERIC.fullmatch(value) else ''
            yield name, value, numeric, 'observed' if value.strip() else 'missing_in_source'
    yield 'geometry', shape, '', 'observed'


def dictionary(fields, edition):
    """Keep field descriptors from the feature layer and definitions where actually supplied."""
    descriptions = {}
    for notice in LAYERS[edition][1]:
        if 'xml' in notice:
            root = ElementTree.fromstring((EVIDENCE / notice).read_bytes())
            for field in root.findall('.//attr'):
                descriptions[field.findtext('attrlabl')] = field.findtext('attrdef') or UNKNOWN
    result = {}
    for field in fields:
        name = field['name']
        unit = 'miles' if name == 'MILES' else UNKNOWN
        result[name] = dict(source_field=field, definition=descriptions.get(name, UNKNOWN), unit=unit)
    result['geometry'] = dict(definition='esriGeometryPolyline', unit='longitude/latitude degrees (WKID 4326)', source_field='geometry')
    return result


def part(directory, edition, paths, manifest, stats, schema, last_id):
    """Write and then read the long table, checking all rows against each original feature."""
    output = directory / ('native-' + paths[0].name)
    day = edition.replace('.', '-')
    hashes = {}
    with ZipFile(output, 'w') as archive:
        for notice in LAYERS[edition][1]:
            archive.writestr(member(notice), (EVIDENCE / notice).read_bytes())
        archive.writestr(member('ACKNOWLEDGMENT.txt'), CREDIT)
        with TextIOWrapper(archive.open(member(TABLE), 'w'), encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(COLUMNS)
            for path in paths:
                page, shapes, checksum = read_page(path, manifest)
                hashes[path.name] = dict(archive_sha256=manifest['files'][path.name], feature_response_sha256=checksum)
                assert page['fields'] == schema and page['spatialReference']['wkid'] == '4326'
                for feature, shape in zip(page['features'], shapes, strict=True):
                    identifier = feature['attributes']['OBJECTID']
                    assert int(identifier) > last_id and feature['attributes']['VERSION'] == edition
                    last_id = int(identifier)
                    stats['segments'] += 1
                    for name, value, numeric, flag in source_cells(feature, shape):
                        writer.writerow(('road_segment', identifier, day[:4], day, day, name, value, numeric, flag, edition))
                        stats[flag] += 1
                        if flag == 'missing_in_source':
                            stats['null' if value == 'null' else 'blank_or_spaces'] += 1
        archive.writestr(member('input-hashes.json'), json.dumps(hashes, indent=2))
    with ZipFile(output) as archive, TextIOWrapper(archive.open(TABLE), encoding='utf-8', newline='') as stream:
        reader = csv.reader(stream)
        assert next(reader) == COLUMNS
        for path in paths:
            page, shapes, checksum = read_page(path, manifest)
            for feature, shape in zip(page['features'], shapes, strict=True):
                rebuilt = {}
                for name, value, numeric, flag in source_cells(feature, shape):
                    row = next(reader)
                    assert row == ['road_segment', feature['attributes']['OBJECTID'], day[:4], day, day, name, value, numeric, flag, edition]
                    if name == 'geometry':
                        assert json.loads(row[6], parse_float=str, parse_int=str) == feature['geometry']
                    else:
                        rebuilt[name] = None if row[8] == 'missing_in_source' and row[6] == 'null' else row[6]
                assert rebuilt == feature['attributes']
        assert next(reader, None) is None
        assert archive.testzip() is None
    assert output.stat().st_size < SIZE_LIMIT
    manifest['files'][output.name] = digest(output.read_bytes())
    return last_id


def derive(snapshot):
    """Build independent distributions with their original notices, not a county network."""
    directory = SNAPSHOTS / snapshot / ROW
    manifest = json.loads((directory / MANIFEST).read_bytes())
    csv.field_size_limit(CSV_LIMIT)
    started = time.monotonic()
    for edition in LAYERS:
        paths = sorted(directory.glob(f'{edition}-*.zip'))
        schema = read_page(paths[0], manifest)[0]['fields']
        stats = Counter()
        cursor = -1
        for offset in range(0, len(paths), PART_PAGES):
            cursor = part(directory, edition, paths[offset:offset+PART_PAGES], manifest, stats, schema, cursor)
            print(edition, stats['segments'], 'segments checked;', round(time.monotonic()-started), 'seconds', flush=True)
        issues = dict(counts=stats, explicit_suppression_markers='None documented. Literal code values retained.', geography='Edition-specific line segments. No county assignment.', period='Point-in-time network edition; YEAR is a separate source field.', blanks='Nulls keep the JSON token null. Empty and space-only strings retain the source text.')
        for name, content in [('variable-dictionary', dictionary(schema, edition)), ('data-issues', issues)]:
            output = directory / f'{edition}-{name}.json'
            save_json(output, content)
            manifest['files'][output.name] = digest(output.read_bytes())
    save_json(directory / MANIFEST, manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
