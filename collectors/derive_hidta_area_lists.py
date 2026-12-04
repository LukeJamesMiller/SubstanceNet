"""Index reviewed county and parish lists within regional membership descriptions."""
import argparse
from collections import Counter
import csv
import json
import re

from hidta_designations import MANIFEST, ROW, SNAPSHOTS, digest, save_json, screen

SECTIONS = 'regional-report-sections.csv'
TABLE = 'county-list-extract.csv'
DICTIONARY = 'county-list-dictionary.json'
ISSUES = 'county-list-issues.json'
FIELDS = ('geo_type','geo_code','geo_vintage','period_start','period_end','variable','value_as_published',
          'value','value_flag','source_release','regional_heading','state_context','section_offset','source_sha256')
# Endpoints bound lists within their membership clauses, excluding office locations and surrounding prose.
LISTS = {
    'Michigan': ('Michigan','Allegan','Wayne',12),
    'Northwest': ('Washington','Benton','Yakima',15),
    'Arizona': ('Arizona','Cochise','Yuma',9),
    'Central Florida': ('Florida','Brevard','Volusia',10),
    'Central Valley California': ('California','Butte','Tulare',15),
    'Houston': ('Texas','Aransas','Walker',18),
    'Indiana': ('Indiana','Allen','Vigo',7),
    'Los Angeles': ('California','Los Angeles','San Bernardino',4),
    'Nevada': ('Nevada','Clark','Washoe',2),
    'New Mexico': ('New Mexico','Bernalillo','Valencia',17),
    'North Florida': ('Florida','Alachua','Union',13),
    'Northern California': ('California','Alameda','Sonoma',13),
    'San Diego/Imperial Valley': ('California','Imperial','San Diego',2),
    'South Texas': ('Texas','Bexar','Zavala',15),
    'West Texas': ('Texas','Brewster','Terrell',12),
}
EARLY_LISTS = {'Central Valley California': ('California','Fresno','Tulare',12),
               'Indiana': ('Indiana','Allen','Vanderburgh',6)}
# County or parish counts read within each reviewed state list. A tuple follows report order.
MULTISTATE = {
    'Gulf Coast': {'Alabama':6,'Arkansas':4,'Louisiana':8,'Mississippi':8,'Tennessee':1,'Florida':2},
    'Liberty Mid-Atlantic': {'Pennsylvania':(5,5,6),'New Jersey':(3,5,5),'Delaware':1},
    'Midwest': {'Illinois':(1,3,3),'Iowa':8,'Kansas':14,'Missouri':16,'Nebraska':11,'North Dakota':8,'South Dakota':13},
    'New England': {'Massachusetts':7,'Connecticut':3,'Rhode Island':1,'Vermont':1,'Maine':1,'New Hampshire':2},
    'North Central': {'Wisconsin':8,'Minnesota':7},
    'Ohio': {'Ohio':(15,15,16),'Kentucky':3,'Pennsylvania':(4,6,6)},
    'Rocky Mountain': {'Colorado':13,'Montana':6,'Utah':5,'Wyoming':6},
    'Texoma': {'Texas':17,'Oklahoma':(8,8,9)},
}
REPORT_ORDER = ('2021','2023','2024')
STATE_HEADING = re.compile(r'[•\uf0b7]\s*([A-Z][A-Za-z ]+):\s*')
LIST_END = re.compile(r'[\f\uf0ab]|\n\s*\n\s*\d+ ')
TRAILING = re.compile(r'[\s;.\d]+$')
STATE_LIST = re.compile(r'[•\uf0b7]\s*(Kentucky|Tennessee|Virginia|West Virginia)\s*\((\d+)\)\s*:')
# Discard only delimiters, references and page furniture, never characters inside a name.
SEPARATOR = re.compile(r'(?:\s*\d+)?\s*,(?:\d+)?\s*(?:\d+\s+)?(?:and\s+)?|(?<!Lewis)\s+and\s+')
NAME = re.compile(r'[A-ZÀ-Ö][A-Za-zÀ-ÿ.’\-]*(?:\s+[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ.’\-]*)*')


def extract(text, start, stop, expected):
    """Parse a bounded comma list, retaining the exact span of each extracted name."""
    cursor = start
    names = []
    for separator in SEPARATOR.finditer(text,start,stop):
        names.append((cursor,separator.start()))
        cursor = separator.end()
    names.append((cursor,stop))
    assert len(names) == expected, (text[start:stop],len(names),expected)
    for left,right in names:
        token = text[left:right]
        assert NAME.fullmatch(token), repr(token)
        yield left,token


def ranges(region,year,text):
    """Read the declared state subtotals or the reviewed endpoints of a single county list."""
    if region == 'Appalachia':
        headings = list(STATE_LIST.finditer(text))
        assert len(headings) == 4
        for position,heading in enumerate(headings):
            limit = headings[position+1].start() if position+1 < len(headings) else len(text)
            body = text[heading.end():limit].strip().removesuffix('.')
            start = text.index(body,heading.end(),limit)
            yield heading[1],start,start+len(body),int(heading[2])
    elif region in MULTISTATE:
        headings = list(STATE_HEADING.finditer(text))
        states = MULTISTATE[region]
        assert [heading[1] for heading in headings] == list(states)
        for position,heading in enumerate(headings):
            limit = headings[position+1].start() if position+1 < len(headings) else len(text)
            body = text[heading.end():limit]
            body = LIST_END.split(body,1)[0]
            body = TRAILING.sub('',body)
            count = states[heading[1]]
            if isinstance(count,tuple):
                count = count[REPORT_ORDER.index(year)]
            yield heading[1],heading.end(),heading.end()+len(body),count
    else:
        state,first,last,count = EARLY_LISTS.get(region,LISTS[region]) if year == '2021' else LISTS[region]
        # Only search after the introduction: Los Angeles also names an office in the lead sentence.
        start = text.index(first,text.index(':')+1)
        stop = text.index(last,start)+len(last)
        yield state,start,stop,count


def run(label):
    """Verify provenance, write indexed county names and read every name back against its clause."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    assert digest((directory/SECTIONS).read_bytes()) == manifest['files'][SECTIONS]
    with (directory/SECTIONS).open(newline='') as stream:
        sources = list(csv.DictReader(stream))
    sections = {}
    counts = Counter()
    expected = []
    for record in sources:
        region = record['regional_heading'].strip().removesuffix(' HIDTA')
        if record['variable'] != 'location' or region not in (*LISTS,*MULTISTATE,'Appalachia'):
            continue
        release = record['source_release']
        key = release,record['regional_heading']
        assert key not in sections
        text = sections[key] = record['value_as_published']
        for state,start,stop,count in ranges(region,release[:4],text):
            for offset,token in extract(text,start,stop,count):
                geography = 'parish' if state == 'Louisiana' else 'county'
                variable = geography + '_name'
                expected.append((geography,'','','','',variable,token,'','observed',*key,state,str(offset),record['source_sha256']))
                counts[release] += 1
    assert len(sections) == 3*(len(LISTS)+len(MULTISTATE)+1)
    with (directory/TABLE).open('w',newline='') as stream:
        writer = csv.writer(stream,lineterminator='\n')
        writer.writerow(FIELDS)
        writer.writerows(expected)
    with (directory/TABLE).open(newline='') as stream:
        reader = csv.DictReader(stream)
        for parsed,cell in zip(expected,reader,strict=True):
            assert tuple(cell.values()) == parsed
            text = sections[cell['source_release'],cell['regional_heading']]
            name = cell['value_as_published']
            offset = int(cell['section_offset'])
            assert text[offset:offset+len(name)] == name
    save_json(directory/DICTIONARY,dict(parish_name=dict(source_name='Location',unit='parish name',definition='Name in the Louisiana portion of the counties and parishes list.'),county_name=dict(source_name='Location',unit='county name',definition='Name in an explicit list of counties in the regional description.',note='Text from the PDF reader, including within-name spacing. State context is from the regional description, not a county code.')))
    save_json(directory/ISSUES,dict(county_and_parish_mentions_by_report=counts,regional_sections=len(sections),remaining_sections=99-len(sections),suppression_markers=0,notes=['No geographic identifier, boundary vintage, or county-level validity interval supplied. No county crosswalk applied.','Report text has unusual spellings and PDF character spacing. Do not normalize the name or infer a county match.','This is a partial name index. Absence from the index is not evidence of nondesignation. Original Location clauses retain all punctuation and notes.']))
    for name in (TABLE,DICTIONARY,ISSUES):
        payload = (directory/name).read_bytes()
        screen(payload)
        manifest['files'][name] = digest(payload)
    save_json(directory/MANIFEST,manifest)
    print(dict(counts))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    run(parser.parse_args().snapshot)
