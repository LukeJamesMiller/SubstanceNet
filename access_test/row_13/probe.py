"""Inspect one public resource for the NCHS provisional COVID-19 deaths by county test."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

from access_test.row_10.probe import FILE_KIND, NON_ENDORSEMENT, PUBLIC_LICENSE, inspect, reviewed_body

ROOT = Path(__file__).resolve().parent
RESOURCES = json.loads((ROOT / 'resources.json').read_text())
HOST_RULES = {urlsplit(address).hostname: name for name, (kind, address) in RESOURCES.items() if kind == 'robots'}
PUBLIC_API = 'public API test'
PROFILE = 'weekly-profile'
DATASET_ID = 'ite7-j2w7'
LICENSE_PATH = 'works-policy'
CURRENT_POLICY = 'works-current'
DATA_KINDS = {PUBLIC_API, FILE_KIND}
ALLOWED_KINDS = DATA_KINDS | {'document', 'robots', 'policy', 'license metadata'}


def check_public_license(directory):
    """Check the weekly table's own license and the notice it links to."""
    profile = json.loads(reviewed_body(directory, PROFILE, RESOURCES))
    assert profile['id'] == DATASET_ID and profile['license']['name'] == PUBLIC_LICENSE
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
