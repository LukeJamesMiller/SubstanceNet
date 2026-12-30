"""Extract regional designation years and Location sections, not task-force tables."""
import argparse
import csv
import json
import re
from pypdf import PdfReader

from hidta_publications import DEPOSITS, MANIFEST, ROW, SNAPSHOTS, digest, save_json, screen

REPORTS = ['wh-report21.pdf'] + [identifier + '.pdf' for identifier, size in DEPOSITS.values()]
REGION = re.compile(r'(?m)^([^\n\f]+?) *\nDesignated in (\d{4}) *(?=\n)')
LOCATION = re.compile(r'(?ms)^ *Location[ \t]*(?=[\f\n])(.*?)^ *Initiatives[ \t]*$')
TABLE = 'regional-report-sections.csv'
DICTIONARY = 'regional-report-dictionary.json'
ISSUES = 'regional-report-issues.json'
FIELDS = ['geo_type','geo_code','geo_vintage','period_start','period_end','variable','value_as_published','value','value_flag','source_release','regional_heading','pdf_page_start','pdf_page_end','source_sha256']
REGIONS_PER_REPORT = 33


def derive(label):
    """Retain pypdf's exact heading and section text, including page furniture and footnotes."""
    directory = SNAPSHOTS / label / ROW
    manifest = json.loads((directory / MANIFEST).read_text())
    parsed = []
    output = []
    for name in REPORTS:
        path = directory / name
        sidecar = json.loads((directory / (name + '.sidecar.json')).read_text())
        checksum = digest(path.read_bytes())
        assert checksum == manifest['files'][name] == sidecar['sha256']
        pages = PdfReader(path).pages
        text = '\f'.join(page.extract_text() for page in pages)
        headings = list(REGION.finditer(text))
        assert len(headings) == REGIONS_PER_REPORT
        assert len({heading.group(1).strip() for heading in headings}) == REGIONS_PER_REPORT
        for position, heading in enumerate(headings):
            stop = headings[position+1].start() if position+1 < len(headings) else len(text)
            sections = list(LOCATION.finditer(text,heading.end(),stop))
            assert len(sections) == 1, (name, heading.group(1))
            location = sections[0]
            region = heading.group(1)
            year = heading.group(2)
            description = location.group(1)
            assert description.strip()
            parsed.append((sidecar['release'],region,year,description))
            for variable,match,group in [('designation_year',heading,2),('location',location,1)]:
                start,end = match.span(group)
                first_page = 1 + text.count('\f',0,start)
                last_page = first_page + text.count('\f',start,end)
                output.append(['hidta','','','','',variable,text[start:end],year if variable == 'designation_year' else '', 'observed',sidecar['release'],region,first_page,last_page,checksum])
        print(name,len(headings),'regions',flush=True)
    with (directory/TABLE).open('w',newline='') as stream:
        writer = csv.writer(stream,lineterminator='\n')
        writer.writerow(FIELDS)
        writer.writerows(output)
    # Rebuild the parsed region record from its two long-form variables in source order.
    with (directory/TABLE).open(newline='') as stream:
        records = csv.DictReader(stream)
        for expected in parsed:
            year,location = next(records),next(records)
            assert year['variable'] == 'designation_year' and location['variable'] == 'location'
            for field in ('regional_heading','source_release','source_sha256'):
                assert year[field] == location[field]
            assert (year['source_release'],year['regional_heading'],year['value_as_published'],location['value_as_published']) == expected
        assert next(records,None) is None
    save_json(directory/DICTIONARY,dict(designation_year=dict(source_name='Designated in',unit='calendar year',note='Year for the regional HIDTA. Not a county designation date.'),location=dict(source_name='Location',definition='This section identifies the geographical location of the HIDTA, including the HIDTA-designated counties in its AOR.',unit='report text',note='Page breaks, printed notes and PDF text extraction spacing are retained. Page numbers in this table count from the PDF cover.')))
    save_json(directory/ISSUES,dict(regional_sections=len(parsed),explicit_suppression_markers=0,notes=['Report years do not establish county-level periods of validity. No county codes or boundary vintages were assigned.','Location sections can name offices and task-force facilities as well as designated areas. They are not county assignment lists.','For instance the Alaska descriptions name judicial districts. The 2024 Ohio description states 16 Ohio, three Kentucky and six Pennsylvania counties but gives a total of 24. Preserve the statement without correcting it.']))
    for name in (TABLE,DICTIONARY,ISSUES):
        body = (directory/name).read_bytes()
        screen(body)
        manifest['files'][name] = digest(body)
    save_json(directory/MANIFEST,manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
