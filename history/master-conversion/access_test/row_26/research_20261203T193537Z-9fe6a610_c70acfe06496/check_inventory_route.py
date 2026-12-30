"""Check the CMS-linked Medicare NPI Implementation documentation, not data."""
import argparse
from pathlib import Path
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
import re
import sys

ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / 'research_20261203T022819Z-35c5d659_2880855c15ca'
ROBOTS = ROOT.parents[1] / 'row_16' / 'evidence' / 'cms-robots.txt'
CMS_ROOT = 'https://www.cms.gov/medicare/regulations-guidance/administrative-simplification/'
LINKED_DOCUMENTS = {
    'cms-npi-implementation': (
        CMS_ROOT + 'medicare-npi-implementation', PRIOR / 'evidence' / 'cms-dissemination.sanitized.body',
    ),
    'cms-enumeration-reports': (
        CMS_ROOT + 'enumeration-reports', ROOT / 'evidence' / 'cms-npi-implementation.sanitized.body',
    ),
}
ADDITIONAL_CREDENTIALS = rb'(?i:\b(?:X-Amz-(?:Signature|Credential|Security-Token)|X-Goog-Signature|access_token|api_key)=[^\s&"<>]+|\bbearer\s+eyJ[\w.-]+)'


def main():
    """Reuse the bounded probe and the previously verified CMS.gov robots rules."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('label', choices=LINKED_DOCUMENTS)
    label = parser.parse_args().label
    address, referring_page = LINKED_DOCUMENTS[label]
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(PRIOR))
    import probe

    robots_parser = RobotFileParser()
    robots_parser.parse(ROBOTS.read_text().splitlines())
    assert robots_parser.can_fetch(probe.AGENT, address)
    assert robots_parser.crawl_delay(probe.AGENT) is None
    relative_path = urlsplit(address).path.encode()
    assert relative_path in referring_page.read_bytes()
    probe.ROOT = ROOT
    probe.LOG = ROOT / 'requests.jsonl'
    probe.QUARANTINE = Path.home() / '.substancenet-private-quarantine' / ROOT.name
    probe.OTHER_PATTERN = re.compile(probe.OTHER_PATTERN.pattern + b'|' + ADDITIONAL_CREDENTIALS)
    (ROOT / 'evidence').mkdir(exist_ok=True)
    probe.probe(label, address, 'GET', 'documentation')


if __name__ == '__main__':
    main()
