"""Locate each report in the combined DEA ARCOS retail drug summary PDFs."""
import argparse
import json
import re

from pypdf import PdfReader
from census_gazetteer import SNAPSHOTS, digest, save_json

ROW = 'row_22'
OUTPUT = 'combined-report-pages.json'
REPORT_NUMBER = re.compile(r'(?:report|rpt)[ _]+0?([123457])\b', re.I | re.ASCII)
EXPECTED = [1, 2, 3, 4, 5, 7]


def sections(path):
    """Use outline destinations, including the child destination of a PDF grouping node."""
    document = PdfReader(path)
    outline = document.outline
    locations = []
    for position, bookmark in enumerate(outline):
        if isinstance(bookmark, list):
            continue
        match = REPORT_NUMBER.search(bookmark.title.replace('_', ' '))
        if not match:
            continue
        page = document.get_destination_page_number(bookmark)
        if page is None:
            children = outline[position + 1]
            assert isinstance(children, list) and len(children) == 1
            page = document.get_destination_page_number(children[0])
        assert page is not None and 0 <= page < len(document.pages)
        locations.append(dict(report=int(match[1]), bookmark=bookmark.title, first_page=page+1))
    assert [item['report'] for item in locations] == EXPECTED, path.name
    # End pages are inclusive. Pages preceding the first report are not report data.
    for position, item in enumerate(locations):
        item['last_page'] = locations[position+1]['first_page']-1 if position+1 < len(locations) else len(document.pages)
        assert item['last_page'] >= item['first_page']
    return dict(pages=len(document.pages), preceding_pages=locations[0]['first_page']-1, sections=locations)


def profile(label):
    """Verify inputs against the source manifest before registering the page index."""
    directory = SNAPSHOTS / label / ROW
    manifest = json.loads((directory/'manifest.json').read_text())
    inventory = {}
    for path in sorted(directory.glob('report_yr_*.pdf')):
        checksum = digest(path.read_bytes())
        assert checksum == manifest['files'][path.name]
        inventory[path.name] = dict(sha256=checksum, **sections(path))
    assert inventory
    save_json(directory/OUTPUT, inventory)
    manifest['files'][OUTPUT] = digest((directory/OUTPUT).read_bytes())
    save_json(directory/'manifest.json', manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    profile(parser.parse_args().snapshot)
