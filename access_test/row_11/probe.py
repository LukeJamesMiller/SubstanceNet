"""Inspect one public resource for the NCHS model-based county overdose rates test."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

from access_test.row_10.probe import FILE_KIND, NON_ENDORSEMENT, PUBLIC_LICENSE, inspect, reviewed_body

ROOT = Path(__file__).resolve().parent
RESOURCES = json.loads((ROOT / 'resources.json').read_text())
HOST_RULES = {urlsplit(address).hostname: name for name, (kind, address) in RESOURCES.items() if kind == 'robots'}
COUNTY_API = 'county API test'
PROFILE_IDS = ('rpvx-m2md', 'p56q-jrxg', 'pbkm-d27e')
LICENSE_PATH = 'works-policy'
CURRENT_POLICY = 'works-current'
DATA_KINDS = {COUNTY_API, FILE_KIND}
ALLOWED_KINDS = DATA_KINDS | {'document', 'robots', 'policy', 'license metadata'}


def check_public_license(directory):
    """Check all three county table licenses and the linked non-endorsement wording."""
    for identifier in PROFILE_IDS:
        profile = json.loads(reviewed_body(directory, identifier, RESOURCES))
        assert profile['id'] == identifier and profile['license']['name'] == PUBLIC_LICENSE
        assert profile['license']['termsLink'] == RESOURCES[LICENSE_PATH][1]
    forwarding_page = reviewed_body(directory, LICENSE_PATH, RESOURCES)
    assert RESOURCES[CURRENT_POLICY][1].encode() in forwarding_page
    assert NON_ENDORSEMENT in reviewed_body(directory, CURRENT_POLICY, RESOURCES)


def main():
    """Use the shared size-limited probe and the row-specific address list."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('resource', choices=RESOURCES)
    parser.add_argument('--directory', type=Path, required=True)
    arguments = parser.parse_args()
    inspect(arguments.directory, arguments.resource, resources=RESOURCES, host_rules=HOST_RULES,
            allowed_kinds=ALLOWED_KINDS, data_kinds=DATA_KINDS, preflight=check_public_license)


if __name__ == '__main__':
    main()
