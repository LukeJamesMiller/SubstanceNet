"""Inspect the CMS documentation and test a county-year without downloading the bulk file."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

from access_test.row_10.probe import NON_ENDORSEMENT, inspect, reviewed_body

ROOT = Path(__file__).resolve().parent
RESOURCES = json.loads((ROOT / 'resources.json').read_text())
DATA_HOST = 'data.cms.gov'
INITIAL_ROBOTS = 'data-robots'
FINAL_ROBOTS = 'data-robots-final'
HOST_RULES = {urlsplit(address).hostname: name for name, (kind, address) in RESOURCES.items()
              if kind == 'robots' and name != INITIAL_ROBOTS}
BULK_HEADERS = 'csv-headers'
DOCUMENT_KINDS = {'robots', 'document', 'policy', 'license metadata', 'file headers'}

DATA_KINDS = {'API test', 'coverage'}
SERIES_TITLE = 'Medicare Part D Opioid Prescribing Rates - by Geography'
REUSE_STATEMENT = ('Works of the U.S. Government are in the public domain, and you don’t need permission '
                   'to reuse them, but an attribution to the agency as the source is appreciated.').encode()


def check_terms(directory):
    """Require an open CMS entry with this product's government-works license before data access."""
    catalog = json.loads(reviewed_body(directory, 'legacy-catalog', RESOURCES))
    matches = [entry for entry in catalog['dataset'] if entry['title'] == SERIES_TITLE]
    assert len(matches) == 1
    entry = matches[0]
    assert entry['landingPage'] == RESOURCES['product'][1] and entry['accessRights'] == 'Open'
    assert entry['publisher']['name'] == 'Centers for Medicare & Medicaid Services'
    assert entry['license'] == RESOURCES['works-policy'][1]
    assert RESOURCES['works-current'][1].encode() in reviewed_body(directory, 'works-policy', RESOURCES)
    assert NON_ENDORSEMENT in reviewed_body(directory, 'works-current', RESOURCES)
    assert REUSE_STATEMENT in reviewed_body(directory, 'api-faq', RESOURCES)


def main():
    """Use the shared probe's robots, publication, timeout and response-size checks."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('resource', choices=RESOURCES)
    parser.add_argument('--directory', type=Path, required=True)
    arguments = parser.parse_args()
    # The data portal redirects /robots.txt to a dated rules file. Fail if the target changes.
    if urlsplit(RESOURCES[arguments.resource][1]).hostname == DATA_HOST and arguments.resource != INITIAL_ROBOTS:
        redirect = json.loads((arguments.directory / 'requests' / (INITIAL_ROBOTS + '.json')).read_bytes())
        assert redirect['status'] == 302 and redirect['redirect_not_followed'] == RESOURCES[FINAL_ROBOTS][1]
    if arguments.resource == BULK_HEADERS:
        check_terms(arguments.directory)
    inspect(arguments.directory, arguments.resource, resources=RESOURCES, host_rules=HOST_RULES,
            allowed_kinds=DOCUMENT_KINDS | DATA_KINDS, data_kinds=DATA_KINDS, preflight=check_terms)


if __name__ == '__main__':
    main()
