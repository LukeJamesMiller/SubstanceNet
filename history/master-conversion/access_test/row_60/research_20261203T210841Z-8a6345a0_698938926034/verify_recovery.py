"""Validate the row 60 recovery receipts and the historical metadata comparison."""

import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import stat
import sys
from urllib.parse import urlsplit

DIRECTORY = Path(__file__).resolve().parent
EVIDENCE = DIRECTORY / 'evidence'
PREVIOUS = DIRECTORY.parent / 'research_20261203T022819Z-35c5d659_408bb756f286' / 'evidence'
PROBE = PREVIOUS.parent / 'probe.py'
QUARANTINE = Path.home() / '.substancenet-private-quarantine' / DIRECTORY.name
MAXIMUM_BYTES = 10_000_000
COUNTY_IDS = {
    'hdx-resource-2020': '3e3a1a7e-b557-4191-80cf-33d8e66c2e51',
    'hdx-resource-2021a': '253359c5-c99b-40c3-b0a3-ab956b80f60a',
    'hdx-resource-2021b': 'c59fd5ac-0458-4e83-b6be-5334f0ea9a69',
}
EXPECTED_2021_DATE = '[2021-10-13T00:00:00 TO 2021-10-13T23:59:59]'


def load_json(path):
    """Read one saved JSON response or receipt."""
    return json.loads(path.read_bytes())


def source_text(name):
    """Decode the named GitHub documentation object for local checks."""
    item = load_json(EVIDENCE / f'{name}.body')
    assert item['encoding'] == 'base64'
    original = base64.b64decode(item['content'])
    assert len(original) == item['size']
    return original.decode()


def activity(offset):
    """Verify and query the saved activity snapshot for the documented offset."""
    name = f'hdx-history-{offset}'
    receipt = load_json(PREVIOUS / f'{name}.json')
    response = (PREVIOUS / receipt['body']).read_bytes()
    assert len(response) == receipt['bytes']
    assert hashlib.sha256(response).hexdigest() == receipt['sha256']
    return json.loads(response)['result'][0]['data']['package']


def county_resource(package, name):
    """Identify the exact county resource by its historically recorded ID."""
    matching = [resource for resource in package['resources'] if resource['id'] == COUNTY_IDS[name]]
    assert len(matching) == 1
    return matching[0]


def prior_urls():
    """Collect prior evidence addresses so none is inadvertently repeated."""
    addresses = set()
    for file_path in DIRECTORY.parent.glob('research_*/*/*.json'):
        if DIRECTORY not in file_path.parents:
            address = load_json(file_path).get('address')
            if address:
                addresses.add(address)
    for file_path in DIRECTORY.parent.glob('research_*/*head.json'):
        address = load_json(file_path).get('address')
        if address:
            addresses.add(address)
    return addresses


def main():
    """Assert request, hash, credential, and release comparison invariants."""
    sys.dont_write_bytecode = True
    module_spec = importlib.util.spec_from_file_location('original_probe', PROBE)
    original_probe = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(original_probe)
    receipt_paths = sorted(EVIDENCE.glob('*.json'))
    receipts = [load_json(receipt_path) for receipt_path in receipt_paths]
    assert len(receipts) == 20
    assert len({receipt['address'] for receipt in receipts}) == len(receipts)
    assert not {receipt['address'] for receipt in receipts}.intersection(prior_urls())
    for receipt in receipts:
        assert receipt['method'] == 'GET' and receipt['retrieved_utc'].endswith('+00:00')
        assert original_probe.count_credentials(receipt['address'].encode()) == 0
        response = (EVIDENCE / receipt['body']).read_bytes()
        assert len(response) == receipt['bytes'] <= MAXIMUM_BYTES
        assert hashlib.sha256(response).hexdigest() == receipt['sha256']
    artifacts = list(EVIDENCE.iterdir())
    artifacts.extend(sorted(DIRECTORY.glob('*.py')))
    artifacts.append(DIRECTORY / 'supplement.md')
    for artifact in artifacts:
        assert original_probe.count_credentials(artifact.read_bytes()) == 0, artifact.name
    document_receipt = load_json(EVIDENCE / 'meta-methodology.json')
    assert document_receipt['redaction_count'] == 2
    assert document_receipt['body'] == 'meta-methodology.sanitized.body'
    original_path = QUARANTINE / 'meta-methodology.body'
    assert not stat.S_IMODE(original_path.stat().st_mode) & 0o077
    assert not stat.S_IMODE(QUARANTINE.stat().st_mode) & 0o077
    original = original_path.read_bytes()
    assert len(original) == document_receipt['original_bytes']
    assert hashlib.sha256(original).hexdigest() == document_receipt['original_sha256']
    assert original_probe.count_credentials(original) == 2
    for name, resource_id in COUNTY_IDS.items():
        receipt = load_json(EVIDENCE / f'{name}.json')
        assert urlsplit(receipt['address']).query == f'id={resource_id}'
        assert receipt['status'] == 404
        body = load_json(EVIDENCE / receipt['body'])
        assert body['success'] is False and body['error']['__type'] == 'Not Found Error'
    august = activity(775)
    earlier_october = activity(750)
    later_october = activity(725)
    expanded_catalog = activity(700)
    assert august['dataset_date'] == '08/27/2020'
    assert earlier_october['dataset_date'] == later_october['dataset_date'] == EXPECTED_2021_DATE
    assert county_resource(august, 'hdx-resource-2020')['size'] == 175_639_499
    assert county_resource(earlier_october, 'hdx-resource-2021a')['size'] == 57_227_380
    later = county_resource(later_october, 'hdx-resource-2021b')
    last = county_resource(expanded_catalog, 'hdx-resource-2021b')
    fields = ('name', 'id', 'created', 'last_modified', 'size', 'url', 'hash')
    assert tuple(later[field] for field in fields) == tuple(last[field] for field in fields)
    assert later['size'] == 49_354_272
    assert '2024-03-15' in expanded_catalog['dataset_date']
    assert all(package['license_id'] == 'other-pd-nr' for package in (august, earlier_october, later_october))
    assert 'https://data.humdata.org/dataset/social-connectedness-index' in source_text('repo-readme')
    assert 'dir.sci_dat_county <- ""' in source_text('county-script')
    assert 'different data generation date' in source_text('covid-readme')
    assert load_json(EVIDENCE / 'repo-releases.body') == load_json(EVIDENCE / 'repo-tags.body') == []
    tree = load_json(EVIDENCE / 'repo-tree.body')
    assert tree['truncated'] is False and len(tree['tree']) == 142
    print('PASS: 20 receipts and bodies; 20 unique new addresses; SHA-256 and size checks; no publishable credential-pattern matches; account-only quarantine original verified; three historical resource-ID failures; four historical metadata comparisons; GitHub documentation and inventory checks.')
    print('Not tested: original historical county-pair file content, shape, geographic coverage, suppression markers, or byte counts.')


if __name__ == '__main__':
    main()
