"""Inspect the CDC study lead and search the publisher index for county attachments."""
import argparse
import shutil
from pathlib import Path
from urllib.parse import urlencode

from access_test.row_10.probe import inspect

OUTPUT = Path(__file__).resolve().parent
EXISTING = OUTPUT.parents[1] / 'access_test/row_15'
SEARCH = 'https://search.cdc.gov/srch/internet/browse2?'
HOSTS = {'search.cdc.gov': 'search-robots', 'tools.cdc.gov': 'syndication-robots'}
RESOURCES = {
    'search-robots': ('robots', 'https://search.cdc.gov/robots.txt'),
    'syndication-robots': ('robots', 'https://tools.cdc.gov/robots.txt'),
    'study': ('document', 'https://tools.cdc.gov/api/v2/resources/media/401154/content.html'),
}
for medicine in ('buprenorphine', 'naloxone'):
    parameters = {'wt': 'json', 'q': f'"{medicine}" AND "dispensing" AND "county"',
                  'rows': '25', 'fl': 'title,url,description'}
    RESOURCES[medicine] = ('document', SEARCH + urlencode(parameters))


def main():
    """Reuse the recorded robots receipts and save each new documentation request once."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('resource', choices=('study', 'buprenorphine', 'naloxone'))
    selection = parser.parse_args().resource
    for identifier in HOSTS.values():
        for directory, suffix in [('evidence', '.txt'), ('requests', '.json')]:
            relative = Path(directory) / (identifier + suffix)
            (OUTPUT / directory).mkdir(exist_ok=True)
            if not (OUTPUT / relative).exists():
                shutil.copyfile(EXISTING / relative, OUTPUT / relative)
    inspect(OUTPUT, selection, resources=RESOURCES, host_rules=HOSTS,
            allowed_kinds={'document'}, data_kinds=())


if __name__ == '__main__':
    main()
