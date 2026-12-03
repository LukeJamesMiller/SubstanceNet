"""Make bounded public FCC documentation and dataset profile requests; never fetch data bodies."""
import importlib.util
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / 'research_20261203T022819Z-35c5d659_04bab0d9fa1c'
PRIOR_RECEIPTS = ('robots-opendata', 'robots-map', 'robots-fcc', 'docs-robots')
BOX_ROBOTS = {'us-fcc.box.com': 'box-robots', 'us-fcc.app.box.com': 'app-box-robots'}
PROFILE_ROOT = 'https://opendata.fcc.gov/api/views/'
CATALOG_PATH = PRIOR / 'evidence' / 'opendata-catalog.body'


def load_probe():
    """Reuse the original request controls, incorporating retained robots receipts."""
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location('fcc_probe', PRIOR / 'probe.py')
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    probe.EVIDENCE = HERE / 'evidence'
    probe.EVIDENCE.mkdir(exist_ok=True)
    probe.HOSTS.update(BOX_ROBOTS)
    probe.HOSTS.add('public.boxcloud.com')
    probe.REQUEST_CAP = 24
    old_delay = probe.host_delay
    earlier = []
    for name in PRIOR_RECEIPTS:
        receipt = PRIOR / 'evidence' / f'{name}.json'
        entry = json.loads(receipt.read_bytes())
        if entry['body']:
            entry['body'] = str(receipt.parent / entry['body'])
        earlier.append(entry)
    def host_delay(address, logs):
        """Apply the longest-match RFC 9309 rule for the verified Box vanity paths."""
        parts = urlsplit(address)
        if parts.netloc in BOX_ROBOTS and parts.path.startswith(('/v/', '/s/')):
            receipt_name = BOX_ROBOTS[parts.netloc]
            receipt = json.loads((probe.EVIDENCE / f'{receipt_name}.json').read_bytes())
            assert receipt['status'] == 200
            body = (probe.EVIDENCE / receipt['body']).read_text()
            general = body.split('User-agent: *\n', 1)[1].split('User-agent:', 1)[0]
            rules = [line.split('#', 1)[0].strip() for line in general.splitlines()]
            # Box's specific share path allow is longer than the matching / disallow.
            prefix = parts.path[:3]
            assert f'Allow: {prefix}' in rules and 'Disallow: /' in rules
            assert not any(rule.startswith(f'Disallow: {prefix[:2]}') for rule in rules)
            return 1
        return old_delay(address, logs + earlier)

    probe.host_delay = host_delay
    return probe


def profiles(probe):
    """Open only new metadata profiles associated with the preserved FCC catalog."""
    catalog = json.loads(CATALOG_PATH.read_bytes())
    covered = {'9r8r-g7ut', 'kydr-hyy5'}
    for entry in catalog['dataset']:
        if not entry['title'].startswith('Fixed Broadband Deployment Data:'):
            continue
        identifier = entry['landingPage'].rsplit('/', 1)[-1]
        if identifier not in covered:
            probe.fetch(f'profile-{identifier}', 'GET', PROFILE_ROOT + identifier)


def main():
    """Request metadata profiles or one explicit approved documentation URL."""
    probe = load_probe()
    if sys.argv[1:] == ['profiles']:
        profiles(probe)
    else:
        name, method, url = sys.argv[1:]
        probe.fetch(name, method, url)


if __name__ == '__main__':
    main()
