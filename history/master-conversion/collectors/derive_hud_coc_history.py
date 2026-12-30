"""Reshape HUD CART features while retaining the publisher's coordinate and attribute text."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import UTC, datetime
import gzip
import io
import json
from pathlib import Path
import re

from hud_coc_history import MANIFEST, ROW, SNAPSHOTS, digest, save_json

ORIGINAL_PATTERN = 'cart-????-offset-????.json'
GEOMETRY = re.compile(rb'"geometry":(\{"rings":\[[0-9+.,Ee\[\]\- ]+\]\})')
COLUMNS = 'geo_type geo_code geo_vintage period_start period_end variable value_as_published value value_flag source_release feature_id source_sha256'.split()
DICTIONARY = 'cart-variable-dictionary.json'
ISSUES = 'cart-issues.json'
ROSTERS = 'cart-boundary-rosters.json'
MAX_FIELD = 100_000_000
NUMBER_TYPES = {'esriFieldTypeOID','esriFieldTypeInteger','esriFieldTypeSmallInteger','esriFieldTypeDouble','esriFieldTypeDate'}


def read_page(path, manifest):
    """Keep exact numeric lexemes, including coordinates, without parsing them as binary floats."""
    body = path.read_bytes()
    checksum = digest(body)
    assert checksum == manifest['files'][path.name]
    geometries = []

    def retain_geometry(match):
        """Move each complete geometry token out of the attribute parser without transforming it."""
        geometries.append(match.group(1).decode('ascii'))
        return b'"geometry":null'

    page = json.loads(GEOMETRY.sub(retain_geometry,body),parse_float=str,parse_int=str)
    assert len(geometries) == len(page['features']) and all(feature['geometry'] is None for feature in page['features'])
    return checksum, page, geometries


def derive(label):
    """Write and verify one bounded table per original. Keep boundary vintages separate."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    csv.field_size_limit(MAX_FIELD)
    dictionary = {}
    rosters = defaultdict(list)
    flags = Counter()
    for original in sorted(directory.glob(ORIGINAL_PATTERN)):
        checksum,page,geometries = read_page(original,manifest)
        receipt = json.loads(Path(str(original)+'.sidecar.json').read_text())
        assert receipt['sha256'] == checksum
        numeric = set()
        for field in page['fields']:
            name = field['name']
            if field['type'] in NUMBER_TYPES:
                numeric.add(name)
            dictionary[name] = dict(source_name=name, alias=field['alias'], source_type=field['type'], definition='not stated in query schema',unit='milliseconds since Unix epoch' if name == 'VINTAGE_DATE' else 'not stated in query schema')
        dictionary['geometry'] = dict(source_name='geometry',definition='Unmodified rings object in the HUD query response', unit='EPSG:3857 coordinate metres')
        output = original.with_suffix('.csv.gz')
        with gzip.GzipFile(output, 'wb', compresslevel=3, mtime=0) as packed:
            with io.TextIOWrapper(packed, encoding='utf-8', newline='') as stream:
                writer = csv.writer(stream,lineterminator='\n')
                writer.writerow(COLUMNS)
                for feature,geometry in zip(page['features'],geometries,strict=True):
                    attrs = feature['attributes']
                    vintage = datetime.fromtimestamp(int(attrs['VINTAGE_DATE'])/1000,UTC).date().isoformat()
                    code = attrs['COCNUM']
                    assert isinstance(code,str) and code
                    rosters[attrs['YEAR']+'/'+vintage].append(code)
                    for field,raw in [*attrs.items(),('geometry',geometry)]:
                        assert field in dictionary
                        flag = 'missing_in_source' if raw is None else 'observed'
                        flags[flag] += 1
                        writer.writerow(['coc',code,vintage[:4],'','',field,'null' if raw is None else raw,raw if field in numeric else '',flag,receipt['release'],attrs['OBJECTID'],checksum])
        # Compare with the original page in feature and field order, not with another edition.
        with gzip.open(output,'rt',newline='') as stream:
            records = csv.DictReader(stream)
            for feature,geom in zip(page['features'],geometries,strict=True):
                attrs = feature['attributes']
                for field,raw in [*attrs.items(),('geometry',geom)]:
                    record = next(records)
                    assert record['geo_code'] == attrs['COCNUM'] and record['feature_id'] == attrs['OBJECTID']
                    assert record['source_sha256'] == checksum and record['variable'] == field
                    assert record['value_as_published'] == ('null' if raw is None else raw)
                    assert record['value'] == (raw if raw is not None and field in numeric else '')
                    assert record['value_flag'] == ('missing_in_source' if raw is None else 'observed')
            assert next(records,None) is None
        manifest['files'][output.name] = digest(output.read_bytes())
    assert rosters
    save_json(directory/DICTIONARY,dictionary)
    save_json(directory/ROSTERS,rosters)
    save_json(directory/ISSUES,dict(features_by_edition={edition:len(codes) for edition,codes in rosters.items()},flags=flags,explicit_suppression_markers='none documented for the boundary layer',time='YEAR and VINTAGE_DATE are separate source fields, not an observation interval. Period bounds are empty.',geography='Codes are native identifiers. A polygon is not proof of a Point-in-Time report. Preserve repeated codes and source placeholders. No county overlay was computed.'))
    for name in (DICTIONARY,ROSTERS,ISSUES):
        manifest['files'][name] = digest((directory/name).read_bytes())
    save_json(directory/MANIFEST,manifest)
    print(len(dictionary), flags, {edition:len(codes) for edition,codes in rosters.items()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
