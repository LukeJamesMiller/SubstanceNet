"""Extract explicitly named designations and removals. Do not construct a county panel."""
import argparse
import csv
from datetime import datetime
import json
import re

from hidta_designations import MANIFEST, ROW, SNAPSHOTS, digest, save_json, screen

TABLE = 'designation-events.csv'
DICTIONARY = 'designation-events-dictionary.json'
ISSUES = 'designation-events-issues.json'
HEADER = ['geo_type','geo_code','geo_vintage','period_start','period_end','variable','value_as_published','value','value_flag','source_release','area_name','state','regional_group','source_clause_as_published','source_sha256']
# Counts are from the body of each notice, not its index title.
COUNTS = [(2,0),(16,2),(3,0),(10,0),(13,6),(12,1),(3,0),(6,0),(6,0),(5,0)]
NEW = re.compile(r'The new (?:counties/cities|counties|areas) are (.*?)\.(?= The Director| FOR FURTHER| Authority:| Dated:)', re.S)
GROUP = re.compile(r'(.*?) as part of the (.*)',re.S)
STATE_GROUP = re.compile(r'(.+?) (?:County|Counties|counties) in ([A-Z][a-z]+(?: [A-Z][a-z]+)*)')
GROUP_NUMBER = re.compile(r'(?:^|;? (?:and )?)\(\d+\) ')


def areas(text):
    """Split printed coordinated county names without resolving them to FIPS identifiers."""
    if text == 'the First, Third, and Fourth Judicial Districts of Alaska':
        return [('judicial_district',name,'Alaska') for name in ('First','Third','Fourth')]
    result = []
    for component in re.split(r'(?<=HIDTA) and | and (?=the Eastern Band)|(?<=Kentucky) and (?=Macon)|(?<=Pennsylvania) and (?=Butler)|(?<=Tennessee) and (?=Wood)|(?<=Jersey) and (?=Oneida|Bucks)|, (?=Boyd County)|, and (?=Fayette County)',text):
        if 'Reservation' in component:
            name,separator,state = component.partition(' in ')
            result.append(('reservation',name.removeprefix('the '),state))
            continue
        matched = STATE_GROUP.fullmatch(component)
        assert matched, component
        names,state = matched.groups()
        for name in re.split(r', (?:and )?| and ',names):
            result.append(('county',name,state))
    return result


def event_groups(text):
    """Read the actual designation clauses. Keep joint regional references intact."""
    additions = NEW.search(text)
    if additions:
        listing = additions[1]
    else:
        listing = re.search(r'These areas are (the First, Third, and Fourth Judicial Districts of Alaska)\.',text)[1]
    groups = [(part,'designation','') for part in GROUP_NUMBER.split(listing) if part]
    effective = re.search(r'effective ([A-Z][a-z]+ \d+, \d{4})\.',text)
    if effective:
        date = datetime.strptime(effective[1],'%B %d, %Y').date().isoformat()
        removed = re.search(r'The (?:six areas removed from HIDTA designation are|area removed from HIDTA designation is) (.*?)\. The Executive',text)
        if removed:
            for part in GROUP_NUMBER.split(removed[1]):
                if part:
                    groups.append((part,'removal',date))
        else:
            removed = re.search(r'The two counties removed from HIDTA county designation within the (.*?) are (.*?)\. The Executive',text)
            assert removed
            groups.append((removed[2]+' as part of the '+removed[1],'removal',date))
    return groups


def original_clause(original,clause):
    """Locate the unmodified statement, including publisher line wraps and shared geography."""
    if clause.startswith('Orange and San Patricio'):
        clause = 'The two counties removed from HIDTA county designation within the Houston HIDTA are Orange and San Patricio counties in Texas'
    pattern = re.escape(clause).replace(r'\ ',r'\s+').replace(r'\-',r'-\s*').replace('/',r'/\s*')
    found = re.findall(pattern,original)
    assert len(found) == 1, clause
    return found[0]


def derive(label):
    """Verify published counts and reconstruct each parsed event from the long table."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    paths = sorted(directory.glob('*.htm'))
    records = []
    issues = {}
    for path,expected in zip(paths,COUNTS,strict=True):
        receipt = json.loads((directory/(path.name+'.sidecar.json')).read_text())
        checksum = digest(path.read_bytes())
        assert checksum == receipt['sha256'] == manifest['files'][path.name]
        original = path.read_bytes().decode('ascii')
        text = ' '.join(original.split())
        # Remove line breaks within three printed region names for parsing only.
        normalized = text.replace('Mid- Atlantic','Mid-Atlantic').replace('York/ New','York/New').replace('Atlanta/ Carolinas','Atlanta/Carolinas')
        counts = dict(designation=0,removal=0)
        for clause,action,date in event_groups(normalized):
            clause = clause.rstrip(';')
            matched = GROUP.fullmatch(clause)
            places,region = matched.groups() if matched else (clause,'')
            named = areas(places)
            for position,(kind,name,state) in enumerate(named):
                actual_region = region
                if region.endswith(', respectively'):
                    assert len(named) == 2 and region == 'Central Florida and North Florida HIDTAs, respectively'
                    actual_region = ('Central Florida','North Florida')[position]
                wording = 'removed' if action == 'removal' else 'designated'
                assert wording in text
                records.append([kind,'','',date,date,action,wording,'','observed',receipt['release'],name,state,actual_region,original_clause(original,clause),checksum])
                counts[action] += 1
        assert tuple(counts.values()) == expected,(path.name,counts,expected)
        issues[path.name] = counts
    with (directory/TABLE).open('w',newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(HEADER)
        writer.writerows(records)
    with (directory/TABLE).open(newline='') as stream:
        reader = csv.reader(stream)
        assert next(reader) == HEADER and list(reader) == records
    save_json(directory/DICTIONARY,{'designation':{'source_word':'designated','unit':'named area event'},'removal':{'source_word':'removed','unit':'named area event'},'notes':'Source: Office of National Drug Control Policy. Dates are stated effective days only. Blank identifiers, vintages, regions and states are not inferred. The source clause retains the original wording and line breaks. Region names are parsed from that clause.'})
    save_json(directory/ISSUES,dict(notices=issues,explicit_suppressions=0,notes='No Federal Register notice provides FIPS codes. The September 2019 title says eleven areas; the text designates 13. Three judicial districts and two reservation events were not assigned to counties. Notice publication does not date an addition.'))
    for name in (TABLE,DICTIONARY,ISSUES):
        body = (directory/name).read_bytes()
        screen(body)
        manifest['files'][name] = digest(body)
    save_json(directory/MANIFEST,manifest)
    print(f'{len(records)} named events reconstructed across {len(paths)} notices')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
