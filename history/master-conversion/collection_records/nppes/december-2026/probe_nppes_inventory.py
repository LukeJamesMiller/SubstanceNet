"""Check specific official NPPES archive leads; never follow redirects."""
import argparse
import importlib.util
from pathlib import Path
import json
import re
import sys
from urllib.robotparser import RobotFileParser

WORKSPACE = Path(__file__).resolve().parent
REPOSITORY = Path(__file__).resolve().parents[3]
PRIOR = REPOSITORY / 'access_test/row_26/research_20261203T022819Z-35c5d659_2880855c15ca'
CMS_ROBOTS = REPOSITORY / 'access_test/row_16/evidence/cms-robots.txt'
REQUESTS = {
    'cms-sitemap': 'https://www.cms.gov/sitemap.xml',
    'cms-website-archive': 'https://www.cms.gov/about-cms/web-policies-important-links/about-website/archive',
    'bulk-directory': 'https://download.cms.gov/nppes/',
}
ADDITIONAL_CREDENTIALS = rb'(?i:\b(?:X-Amz-(?:Signature|Credential|Security-Token)|X-Goog-Signature|access_token|api_key)=[^\s&"<>]+|\bbearer\s+eyJ[\w.-]+)'


def main():
    """Run bounded documentation requests, reusing recorded product and host rules."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('labels', nargs='+', choices=REQUESTS)
    labels = parser.parse_args().labels
    sys.dont_write_bytecode = True
    module_spec = importlib.util.spec_from_file_location('row26_probe', PRIOR / 'probe.py')
    probe = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(probe)
    # Raw publisher bodies, including any quarantined bytes, belong outside Git.
    private_run = Path.cwd().resolve()
    if private_run.is_relative_to(REPOSITORY) or any(private_run.iterdir()):
        raise ValueError('Run the probe from an empty private directory outside the repository')
    probe.ROOT = private_run
    probe.LOG = private_run / 'requests.jsonl'
    probe.QUARANTINE = private_run / 'private' / 'quarantine'
    probe.OTHER_PATTERN = re.compile(probe.OTHER_PATTERN.pattern + b'|' + ADDITIONAL_CREDENTIALS)
    (private_run / 'evidence').mkdir(exist_ok=True)
    cms_rules = RobotFileParser()
    cms_rules.parse(CMS_ROBOTS.read_text().splitlines())
    for label in labels:
        address = REQUESTS[label]
        if address.startswith('https://www.cms.gov/'):
            assert cms_rules.can_fetch(probe.AGENT, address)
        else:
            assert address == REQUESTS['bulk-directory']
            prior_receipts = [json.loads(line) for line in (PRIOR / "requests.jsonl").read_text().splitlines()]
            assert any(receipt["address"] == "https://download.cms.gov/robots.txt" and receipt["status"] == 404 for receipt in prior_receipts)
        probe.probe(label, address, 'GET', 'documentation')


if __name__ == '__main__':
    main()
