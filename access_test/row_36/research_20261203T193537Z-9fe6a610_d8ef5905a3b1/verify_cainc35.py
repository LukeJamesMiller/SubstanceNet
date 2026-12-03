"""Verify the BEA access supplement without making network requests."""

from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from xml.etree import ElementTree
from zipfile import ZipFile

from probe_cainc35 import ARTIFACT_DIRECTORY, LEADS, PRIOR_DIRECTORY

EVIDENCE = ARTIFACT_DIRECTORY / 'evidence'
PRIOR_EVIDENCE = PRIOR_DIRECTORY / 'evidence'
LIMIT = 10_000_000
CREDENTIAL_PATTERN = re.compile(
    rb'\b(?:[ps]k|tk)\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{10,}|'
    rb'(?:X-Amz-Signature|X-Goog-Signature)=[a-fA-F0-9]{32,}'
)
PRIOR_TERMS = ('terms.html', 'linking.html', 'apps-robots.txt', 'www-robots.txt')
EXCLUDED_PATHS = ('/histdata/', '/regional/histdata/', '/regional/downloadzip.htm')
EXPECTED_FAILURES = {'regional-archive.html': 307, 'county-income-2015-release.html': 404}
WORKBOOK = 'county-income-2022-release-workbook.xlsx'
HEAD_RECEIPT = 'county-income-2022-release-workbook.head'
EXPECTED_SHEET = 'Table 1'
EXPECTED_TITLE = 'Table 1. Per Capita Personal Income, by County, 2020–2022'


def read_receipt(directory, name):
    """Read a receipt and check the saved response byte count and digest."""
    receipt = json.loads((directory / f'{name}.json').read_text())
    assert receipt['address'].startswith('https://') and receipt['utc']
    if receipt['method'] == 'HEAD':
        assert 'saved' not in receipt and not (directory / name).exists()
        return receipt
    assert receipt['saved'] == name
    original = (directory / name).read_bytes()
    assert receipt['bytes'] == len(original) <= LIMIT
    assert receipt['sha256'] == sha256(original).hexdigest()
    assert not CREDENTIAL_PATTERN.search(original)
    return receipt


def verify_workbook():
    """Check that the same-vintage supplemental file is not CAINC35."""
    with ZipFile(EVIDENCE / WORKBOOK) as workbook:
        assert sum(member.file_size for member in workbook.infolist()) <= LIMIT
        assert workbook.testzip() is None
        for member in workbook.infolist():
            assert not CREDENTIAL_PATTERN.search(workbook.read(member))
        metadata = ElementTree.fromstring(workbook.read('xl/workbook.xml'))
        assert [entry.get('name') for entry in metadata.findall('.//{*}sheet')] == [EXPECTED_SHEET]
        shared_root = ElementTree.fromstring(workbook.read('xl/sharedStrings.xml'))
        strings = [''.join(element.itertext()) for element in shared_root.findall('.//{*}si')]
        assert EXPECTED_TITLE in strings
        for text in strings:
            assert 'CAINC35' not in text and 'transfer receipt' not in text.casefold()


def verify_selector():
    """Check the previously saved county and state table menu."""
    read_receipt(PRIOR_EVIDENCE, 'itable-app.json')
    application = json.loads((PRIOR_EVIDENCE / 'itable-app.json').read_text())
    menu = json.loads(application['Steps'][0]['Prompts'][0]['PromtData'])['Table']
    assert len(menu) == 77
    assert not any('CAINC35' in entry['CategoryText'] for entry in menu)
    transfers = [entry['CategoryText'] for entry in menu if 'transfer receipts' in entry['CategoryText'].casefold()]
    assert set(transfers) == {'SQINC35 Personal current transfer receipts', 'SAINC35 Personal current transfer receipts'}


def main():
    """Check new replies, reused policies, and both alternate-route findings."""
    for name in PRIOR_TERMS:
        read_receipt(PRIOR_EVIDENCE, name)
    receipt_paths = {path.name for path in EVIDENCE.glob('*.json')}
    assert receipt_paths == {f'{name}.json' for name in LEADS}
    for name, address in LEADS.items():
        receipt = read_receipt(EVIDENCE, name)
        assert receipt['address'] == address
        assert not urlsplit(address).path.startswith(EXCLUDED_PATHS)
        assert receipt['status'] == EXPECTED_FAILURES.get(name, 200)
    redirect = read_receipt(EVIDENCE, 'regional-archive.html')
    assert urlsplit(redirect['location']).path.startswith('/histdata/')
    headers = read_receipt(EVIDENCE, HEAD_RECEIPT)
    workbook = read_receipt(EVIDENCE, WORKBOOK)
    assert int(headers['content-length']) == workbook['bytes'] == 204596
    verify_workbook()
    verify_selector()
    print(f'{len(LEADS)} new receipts passed address, result, and evidence checks.')
    print('Four reused terms or robots receipts and the reused iTable receipt passed hash checks.')
    print('No excluded path requested. No checked body exceeded 10 MB. Credential scan matched none.')
    print('The 204,596-byte workbook passed CRC, single-sheet, title, and schema exclusion checks.')
    print('The 77-entry iTable menu contains two state transfer tables and no CAINC35.')


if __name__ == '__main__':
    main()
