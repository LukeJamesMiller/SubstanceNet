"""Keep the two county designations as published, without inferring effective dates."""
import argparse
import csv
import json
import re

from hidta_publications import COUNTIES, MANIFEST, ROW, SNAPSHOTS, digest, save_json, screen

ORIGINAL = 'wh-release25.html'
TABLE = 'announcement-designations.csv'
DICTIONARY = 'announcement-designations-dictionary.json'
ISSUES = 'announcement-designations-issues.json'
LIST = re.compile(rb'<li>([^<>]+ County, [^<>]+ \([^<>]+ HIDTA\))</li>')
FIELDS = ['geo_type','geo_code','geo_vintage','period_start','period_end','variable','value_as_published','value','value_flag','source_release','source_sha256','county_name','state_name','regional_group']


def derive(label):
    """Read the announcement list, then reconstruct its entries from the long table."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    sidecar = json.loads((directory/(ORIGINAL+'.sidecar.json')).read_text())
    body = (directory/ORIGINAL).read_bytes()
    checksum = digest(body)
    assert checksum == sidecar['sha256'] == manifest['files'][ORIGINAL]
    entries = LIST.findall(body)
    assert tuple(entries) == COUNTIES
    with (directory/TABLE).open('w',newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(FIELDS)
        for entry in entries:
            text = entry.decode('ascii')
            county,remainder = text.split(', ')
            state,region = remainder[:-1].split(' (')
            writer.writerow(['county','','','','','announced_designation',text,'','observed',sidecar['release'],checksum,county,state,region])
    with (directory/TABLE).open(newline='') as stream:
        for record,entry in zip(csv.DictReader(stream),entries,strict=True):
            rebuilt = '{county_name}, {state_name} ({regional_group})'.format(**record)
            assert rebuilt == record['value_as_published'] == entry.decode('ascii')
    save_json(directory/DICTIONARY,{'announced_designation':dict(source_name='The White House Announces Two Newly Designated High Intensity Drug Trafficking Areas',unit='named area',definition='County, state and regional HIDTA listed in the designation announcement.')})
    save_json(directory/ISSUES,dict(county_designations=len(entries),county_codes_stated=0,effective_dates_stated=0,explicit_suppressions=0,notes='September 22, 2025 is the announcement date, not a verified effective date. The announcement gives names, not county codes or a geographic vintage.'))
    for name in (TABLE,DICTIONARY,ISSUES):
        payload = (directory/name).read_bytes()
        screen(payload)
        manifest['files'][name] = digest(payload)
    save_json(directory/MANIFEST,manifest)
    print('Reconstructed two announced county designations.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
