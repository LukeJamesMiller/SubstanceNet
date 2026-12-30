"""Inventory the dates and published HRSA links in each GovInfo listing notice."""
import argparse
from datetime import datetime
from html import unescape
import json
import re

from hrsa_designation_notices import MANIFEST, ROW, SNAPSHOTS, digest, save_json

AS_OF = re.compile(r'as of ([A-Z][a-z]+ \d{1,2}, \d{4})',re.I)
LINK = re.compile(r'<a href="(https?://[^"<>]+)"',re.I)
TAG = re.compile(r'<[^>]*>')
ATTACHMENT = re.compile(r'\.(xlsx?|csv|zip|pdf)(?:$|[?#])',re.I)
INVENTORY = 'notice-coverage.json'


def profile(label):
    """Use source wording for the status date. Never expand a notice into local designations."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    inventory = []
    for path in sorted(directory.glob('????-*.htm')):
        body = path.read_bytes()
        checksum = digest(body)
        assert checksum == manifest['files'][path.name]
        html = body.decode('utf-8')
        summary = html.split('SUMMARY:',1)[1].split('FOR FURTHER INFORMATION',1)[0]
        text = ' '.join(unescape(TAG.sub('',summary)).split())
        dates = AS_OF.findall(text)
        assert dates
        date = datetime.strptime(dates[0],'%B %d, %Y').date().isoformat()
        links = sorted(set(unescape(link) for link in LINK.findall(html)))
        inventory.append(dict(original=path.name,sha256=checksum,listing_as_of=date,source_date_text=dates[0],published_links=links,direct_file_links=[link for link in links if ATTACHMENT.search(link)]))
    assert len(inventory) == 11 and len({item['listing_as_of'] for item in inventory}) == 11
    save_json(directory/INVENTORY,inventory)
    manifest['files'][INVENTORY] = digest((directory/INVENTORY).read_bytes())
    save_json(directory/MANIFEST,manifest)
    print([(item['listing_as_of'],len(item['direct_file_links'])) for item in inventory])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    profile(parser.parse_args().snapshot)
