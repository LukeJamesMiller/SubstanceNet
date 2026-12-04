"""Reconstruct HUD's undated county indicators without assigning them to an ACS period."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
from pathlib import Path

from derive_hud_coc_history import COLUMNS, MAX_FIELD, NUMBER_TYPES, read_page
from hud_housing_affordability import ROW, SNAPSHOTS, MANIFEST, RELEASE, digest, save_json

PAGES = 'counties-????.json'
DICTIONARY = 'variable-dictionary.json'
ISSUES = 'data-issues.json'


def derive(label):
    """Keep source numeric lexemes and rings. Check every cell against the saved response."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    ids = set(json.loads((directory/'object-ids.json').read_text())['objectIds'])
    csv.field_size_limit(MAX_FIELD)
    dictionary = {}
    flags = Counter()
    codes = Counter()
    for original in sorted(directory.glob(PAGES)):
        checksum,page,geometries = read_page(original,manifest)
        receipt = json.loads(Path(str(original)+'.sidecar.json').read_text())
        assert receipt['sha256'] == checksum and receipt['release'] == RELEASE
        numeric = set()
        for field in page['fields']:
            name = field['name']
            if field['type'] in NUMBER_TYPES:
                numeric.add(name)
            dictionary[name] = dict(source_name=name,definition=field['alias'],unit='percent' if name.endswith('_PCT') else 'not specified in query schema',note='Published alias; descriptive definition not supplied in this layer.')
        dictionary['geometry'] = dict(source_name='geometry',definition='Original polygon rings',unit='EPSG:3857 metres')
        output = original.with_suffix('.csv.gz')
        with gzip.GzipFile(output,'wb',compresslevel=3,mtime=0) as packed:
            with io.TextIOWrapper(packed,encoding='utf-8',newline='') as stream:
                writer = csv.writer(stream,lineterminator='\n')
                writer.writerow(COLUMNS)
                for feature,geometry in zip(page['features'],geometries,strict=True):
                    attributes = feature['attributes']
                    code = attributes['GEOID']
                    codes[code] += 1
                    ids.remove(int(attributes['OBJECTID']))
                    for field,raw in [*attributes.items(),('geometry',geometry)]:
                        flag = 'missing_in_source' if raw is None else 'observed'
                        flags[flag] += 1
                        writer.writerow(['county',code,'','','',field,'null' if raw is None else raw,raw if field in numeric else '',flag,RELEASE,attributes['OBJECTID'],checksum])
        with gzip.open(output,'rt',newline='') as stream:
            records = csv.DictReader(stream)
            for feature,geometry in zip(page['features'],geometries,strict=True):
                attributes = feature['attributes']
                for field,raw in [*attributes.items(),('geometry',geometry)]:
                    record = next(records)
                    assert field in dictionary and record['variable'] == field
                    assert record['geo_code'] == attributes['GEOID'] and record['feature_id'] == attributes['OBJECTID']
                    assert record['geo_type'] == 'county' and record['geo_vintage'] == record['period_start'] == record['period_end'] == ''
                    assert record['source_sha256'] == checksum and record['source_release'] == RELEASE
                    assert record['value_as_published'] == ('null' if raw is None else raw)
                    assert record['value'] == (raw if raw is not None and field in numeric else '')
                    assert record['value_flag'] == ('missing_in_source' if raw is None else 'observed')
            assert next(records,None) is None
        manifest['files'][output.name] = digest(output.read_bytes())
    assert not ids and codes
    prefixes = Counter()
    for code,count in codes.items():
        prefixes[code[:2]] += count
    issues = dict(features=codes.total(),distinct_county_codes=len(codes),features_by_state_prefix=prefixes,flags=flags,suppression='No documented suppression marker. Source nulls do not imply suppression.',dates='Period and county vintage unknown. No year-specific county-list validation is possible. Do not assign a date from the hosted GIS item.',scope='This thematic layer is not a dated release inventory or all CHAS tabulations.')
    for name,content in ((ISSUES,issues),(DICTIONARY,dictionary)):
        save_json(directory/name,content)
        manifest['files'][name] = digest((directory/name).read_bytes())
    save_json(directory/MANIFEST,manifest)
    print(codes.total(),len(codes),len(dictionary),flags)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
