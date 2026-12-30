"""Index the mixed-geography and qualified Location lists in three ONDCP reports."""
import argparse
from collections import Counter
import csv
import json
import re

from derive_hidta_area_lists import FIELDS, SECTIONS, SEPARATOR
from hidta_designations import MANIFEST, ROW, SNAPSHOTS, digest, save_json, screen

TABLE = 'mixed-location-mentions.csv'
ISSUES = 'mixed-location-issues.json'
DICTIONARY = 'mixed-location-dictionary.json'
COLUMNS = (*FIELDS, 'source_context')
REGIONS = ('Alaska','Atlanta-Carolinas','Chicago','Hawaii','New York/New Jersey','Oregon-Idaho',
           'Puerto Rico','South Florida','Washington/Baltimore')
# Match wrapped endpoint words without altering the text saved for each place.
def endpoint(name):
    """Match a reviewed endpoint in extracted PDF text."""
    return re.compile(r'\s+'.join(map(re.escape,name.split())))


def clauses(region, year):
    """Give state context, native unit, relationship, first/last names and checked list length."""
    early = year == '2021'
    latest = year == '2024'
    if region == 'Alaska':
        yield 'Alaska','judicial_district','aligned districts','First','Fourth',3
    elif region == 'Atlanta-Carolinas':
        yield 'Georgia','county','designated areas','Bartow','Henry',13
        yield 'North Carolina','county','designated areas','Alamance','Durham',3
        yield 'North Carolina','reservation','designated areas','Eastern Band','Reservation',1
        yield 'North Carolina','county','designated areas','Gaston','Union',13 if latest else 12
        yield 'South Carolina','county','designated areas','Charleston','Richland',6
    elif region == 'Chicago':
        yield 'Illinois','county','2019 composition' if early else 'encompassed counties','Cook','DuPage',5 if early else 6
        if early:
            yield 'Illinois','county','designated in 2020','Lake County','Lake County',1
    elif region == 'Hawaii':
        if latest:
            yield 'Hawaii','state','represents','State of Hawaii','State of Hawaii',1
            yield 'Hawaii','county','represents','City & County of Honolulu','Kauai County',4
        else:
            yield 'Hawaii','county','comprises counties','Honolulu','Kauai',4
    elif region == 'New York/New Jersey':
        yield 'New York','county','NYC counties','Bronx','Queens',5
        yield 'New York','county','comprises counties','Albany','Westchester',21 if early else 23 if latest else 22
        yield 'New Jersey','county','comprises counties','Bergen','Union',9
    elif region == 'Oregon-Idaho':
        if early:
            yield '','designated_area','designated areas; no state partition','Ada','Washington',16
        else:
            yield 'Idaho','designated_area','designated areas','Ada','Kootenai',4
            yield 'Oregon','designated_area','designated areas','Clackamas','Washington',12
    elif region == 'Puerto Rico':
        yield '','territory','comprises','Puerto Rico','Puerto Rico',1
        yield 'Puerto Rico','municipality','explicitly included','Culebra','Vieques',2
        territory = 'USVI' if latest else 'U.S. Virgin Islands'
        yield '','territory','comprises',territory,territory,1
    elif region == 'South Florida':
        yield 'Florida','county','task force locations','Broward','St. Lucie' if latest else 'Palm Beach',8 if latest else 6
    elif region == 'Washington/Baltimore':
        yield '','federal_district','listed jurisdiction','District of Columbia','District of Columbia',1
        yield 'Maryland','county','listed as county','Allegany','Worcester',15
        yield 'Maryland','city','listed as city','City of Baltimore','City of Baltimore',1
        yield 'Virginia','county','listed as county','Arlington','Warren',12
        yield 'Virginia','city','listed as city','Alexandria','Virginia Beach',13 if early else 14
        yield 'West Virginia','county','listed as county','Berkeley','Mineral',3
    else:
        raise ValueError(region)


def cells(record,region):
    """Read only within the reviewed clauses; retain exact offsets for every text span."""
    release = record['source_release']
    text = record['value_as_published']
    cursor = 0
    # Office and introductory references before these delimiters are not list entries.
    if region in ('Puerto Rico','Washington/Baltimore') or (region == 'Hawaii' and release[:4] != '2024'):
        cursor = text.index(':')+1
    for state,unit,context,first,last,count in clauses(region,release[:4]):
        start = endpoint(first).search(text,cursor)
        assert start, (region,first)
        stop = endpoint(last).search(text,start.start())
        assert stop, (region,last)
        cursor = start.start()
        spans = []
        for match in SEPARATOR.finditer(text,cursor,stop.end()):
            spans.append((cursor,match.start()))
            cursor = match.end()
        spans.append((cursor,stop.end()))
        assert len(spans) == count, (region,first,len(spans),count)
        for left,right in spans:
            name = text[left:right]
            assert name and name[0].isupper() and name[-1].isalpha(), (region,repr(name))
            yield (unit,'','','','','location_name',name,'','observed',release,record['regional_heading'],state,str(left),record['source_sha256'],context)
        cursor = stop.end()


def derive(label):
    """Verify the source table, write the mentions and reconstruct their source spans."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    assert digest((directory/SECTIONS).read_bytes()) == manifest['files'][SECTIONS]
    sections = {}
    counts = Counter()
    output = []
    with (directory/SECTIONS).open(newline='') as stream:
        for record in csv.DictReader(stream):
            region = record['regional_heading'].strip().removesuffix(' HIDTA')
            if region.startswith('Puerto Rico and'):
                region = 'Puerto Rico'
            if record['variable'] != 'location' or region not in REGIONS:
                continue
            key = record['source_release'],record['regional_heading']
            assert key not in sections
            sections[key] = record['value_as_published']
            for cell in cells(record,region):
                output.append(cell)
                counts[cell[0]] += 1
    assert len(sections) == 27
    with (directory/TABLE).open('w',newline='') as stream:
        writer = csv.writer(stream,lineterminator='\n')
        writer.writerow(COLUMNS)
        writer.writerows(output)
    with (directory/TABLE).open(newline='') as stream:
        for expected,cell in zip(output,csv.DictReader(stream),strict=True):
            assert tuple(cell.values()) == expected
            text = sections[cell['source_release'],cell['regional_heading']]
            start = int(cell['section_offset'])
            name = cell['value_as_published']
            assert text[start:start+len(name)] == name
    save_json(directory/DICTIONARY,dict(location_name=dict(source_name='Location',unit='place name',definition='Named place in a regional description. Read source_context with the original Location clause.')))
    save_json(directory/ISSUES,dict(sections=len(sections),mentions_by_printed_unit=counts,explicit_suppressions=0,notes=['South Florida names task force locations, not a formal designation schedule.','Hopewell appears in the Virginia county clause; no geographic code or corrected classification was assigned.','The New York/New Jersey 2024 list names 37 counties although the introduction says 36.','Judicial districts, territories, municipalities and the reservation remain separate units. No partial area was expanded into whole counties. No dates of validity were assigned.']))
    for name in (TABLE,DICTIONARY,ISSUES):
        body = (directory/name).read_bytes()
        screen(body)
        manifest['files'][name] = digest(body)
    save_json(directory/MANIFEST,manifest)
    print(len(output),dict(counts))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
