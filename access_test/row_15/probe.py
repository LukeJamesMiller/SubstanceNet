"""Inspect public documentation for CDC buprenorphine and naloxone dispensing rates. Never fetch rate tables."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

from access_test.row_10.probe import inspect

ROOT = Path(__file__).resolve().parent
RESOURCES = json.loads((ROOT / 'resources.json').read_text())
HOST_RULES = {urlsplit(address).hostname: name for name, (kind, address) in RESOURCES.items() if kind == 'robots'}
DOCUMENT_KINDS = {'robots', 'policy', 'document', 'file headers'}


def main():
    """Request documentation or check map headers without reading its table."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('resource', choices=RESOURCES)
    parser.add_argument('--directory', type=Path, required=True)
    arguments = parser.parse_args()
    inspect(arguments.directory, arguments.resource, resources=RESOURCES, host_rules=HOST_RULES,
            allowed_kinds=DOCUMENT_KINDS, data_kinds=())


if __name__ == '__main__':
    main()
