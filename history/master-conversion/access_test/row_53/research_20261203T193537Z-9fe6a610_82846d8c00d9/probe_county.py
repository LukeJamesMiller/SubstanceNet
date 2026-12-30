"""Run the Q-029 test for the single publisher-designated county CSV."""

from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
DOCUMENTATION = HERE.parent / 'research_20261203T193537Z-9fe6a610_aeed8d4d4d9f'
DOCUMENT_EVIDENCE = DOCUMENTATION / 'evidence'
ORIGINAL = HERE.parent / 'research_20261203T022819Z-35c5d659_dd1b5a43bce0'
EVIDENCE = HERE / 'evidence'
IDENTIFIER = 'ec896b64-c922-4737-b759-e4bd7f73b8cc'
FILENAME = 'social_capital_county.csv'
LICENSE_FILENAME = 'license.pdf'
ADVERTISED_BYTES = 717799
CSV_PREFIX = b'county,county_name,'
REDIRECTS = {301, 302, 303, 307, 308}

# Reuse the Q-021 bounded request, rule checks, and safe body writer without
# writing bytecode into the prior worker's artifact directory.
sys.dont_write_bytecode = True
sys.path.insert(0, str(DOCUMENTATION))
import probe_documents as signed_probe

PUBLIC_ADDRESS = f'{signed_probe.PACKAGE}{IDENTIFIER}/download/{FILENAME}'
STORAGE_PATH = f'{signed_probe.BUCKET}{IDENTIFIER}/{FILENAME}'
STORAGE_ROBOTS = f'https://{signed_probe.STORAGE}/robots.txt'


def read_prior_body(directory, receipt_name):
    """Verify the byte length and digest of a retained response before using it."""
    receipt = json.loads((directory / f'{receipt_name}.json').read_text())
    body = (directory / receipt['body']).read_bytes()
    assert len(body) == receipt['bytes'] <= signed_probe.LIMIT
    assert sha256(body).hexdigest() == receipt['sha256']
    return receipt, body


def check_prerequisites():
    """Verify route inventory, robots evidence and documentation before the CSV request."""
    signed_probe.check_package_rules()
    robot_receipt, robot_body = read_prior_body(DOCUMENT_EVIDENCE, 'storage-robots')
    assert robot_receipt['address'] == STORAGE_ROBOTS
    assert robot_receipt['status'] == 403
    assert signed_probe.rules_allow(robot_receipt['status'], robot_body)
    metadata_receipt, metadata_body = read_prior_body(ORIGINAL / 'evidence', 'hdx-api')
    assert metadata_receipt['status'] == 200
    metadata = json.loads(metadata_body)['result']
    resources = [resource for resource in metadata['resources'] if resource['id'] == IDENTIFIER]
    assert len(resources) == 1
    assert resources[0]['url'] == PUBLIC_ADDRESS and resources[0]['size'] == ADVERTISED_BYTES
    license_receipt, license_body = read_prior_body(DOCUMENT_EVIDENCE, 'license-destination')
    readme_receipt, readme_body = read_prior_body(DOCUMENT_EVIDENCE, 'readme-destination')
    assert license_receipt['status'] == readme_receipt['status'] == 200
    assert license_body.startswith(b'%PDF-') and readme_body.startswith(b'%PDF-')
    assert not signed_probe.CREDENTIAL.search(license_body)
    return license_body


def accept_signed_target(location):
    """Recognize only the authorized HTTPS object on the robots-checked host."""
    try:
        target = urlsplit(location or '')
    except ValueError:
        return None
    if (target.scheme == 'https' and target.netloc == signed_probe.STORAGE
            and target.path == STORAGE_PATH and target.query and not target.fragment):
        return target
    return None


def record_response(label, receipt, body, signed_query=''):
    """Do not save redirects, error pages or unverified data as county evidence."""
    if receipt['status'] == 200 and body is not None and body.startswith(CSV_PREFIX):
        signed_probe.save_body(FILENAME, body, receipt, signed_query)
    elif 'note' not in receipt:
        receipt['note'] = 'No verified county CSV; body not retained'
    signed_probe.save_receipt(label, receipt)


def main():
    """Try the public URL once and follow at most one permitted redirect in memory."""
    license_body = check_prerequisites()
    EVIDENCE.mkdir(mode=0o755, exist_ok=False)
    signed_probe.EVIDENCE = EVIDENCE
    (EVIDENCE / LICENSE_FILENAME).write_bytes(license_body)
    broker = {'address': PUBLIC_ADDRESS}
    body, location = signed_probe.safe_request(PUBLIC_ADDRESS, broker)
    if broker['status'] not in REDIRECTS:
        record_response('county-public', broker, body)
        return
    target = accept_signed_target(location)
    if target is None:
        broker['note'] = 'Unexpected destination or missing signed query; redirect not followed'
        signed_probe.save_receipt('county-public', broker)
        return
    destination = {'destination_host': signed_probe.STORAGE, 'destination_path': STORAGE_PATH,
                   'query': signed_probe.WITHHELD}
    broker.update(destination)
    broker['note'] = 'Redirect body withheld; may contain authorization material'
    signed_probe.save_receipt('county-public', broker)
    time.sleep(signed_probe.MINIMUM_INTERVAL)
    destination['public_request'] = PUBLIC_ADDRESS
    body, _unused_location = signed_probe.safe_request(location, destination)
    record_response('county-destination', destination, body, target.query)


if __name__ == '__main__':
    main()
