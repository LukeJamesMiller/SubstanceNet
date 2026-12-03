"""Verify saved follow-up evidence and the scope of the county routes."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import xml.etree.ElementTree as xml

from probe import BODY_LIMIT, REQUEST_LIMIT, SECRET, WEBSITE_PATTERN

DIRECTORY = Path(__file__).resolve().parent
EVIDENCE = DIRECTORY / 'evidence'
EARLIER = DIRECTORY.parent / 'research_20261203T022819Z-35c5d659_52da2aba29f6' / 'evidence'
AGENCY_POLICY = DIRECTORY.parents[1] / 'row_14' / 'evidence' / 'notice-rights.txt'
CHECKED_OLD_LABELS = ('svi2-robots', 'atsdr-robots', 'landscan-robots', 'landscan-site',
                      'inventory-script', 'download-page', 'documentation-2016')
LANDSCAN_IDENTIFIERS = {2016: '1523377', 2018: '1523375', 2020: '1523373', 2021: '1527701'}
ITEM = 'f2af3fd35858443293b75d5f73c7d4d3'
CDC_LICENSE = ('These data are available to the public at large with no constraints or limitations.')
ORNL_LICENSE = ('These datasets are offered under the Creative Commons Attribution '
                '4.0 International License.')
POLICY_PAGE = 'https://www.cdc.gov/other/agencymaterials.html'


def verify_receipt(receipt):
    """Check the address, time, size, hash, and absence of credential-pattern matches."""
    record = json.loads(receipt.read_text())
    assert record['url'].startswith('https://') and record['retrieved_at_utc']
    body = (receipt.parent / record['body']).read_bytes()
    assert len(body) == record['bytes'] <= BODY_LIMIT
    assert sha256(body).hexdigest() == record['sha256']
    assert not SECRET.search(body) and not WEBSITE_PATTERN.search(body)
    return record


def main():
    """Check all receipts and compare the publisher's metadata with the claimed scope."""
    receipts = sorted(EVIDENCE.glob('*.request.json'))
    assert len(receipts) == REQUEST_LIMIT
    records = [verify_receipt(receipt) for receipt in receipts]
    for label in CHECKED_OLD_LABELS:
        verify_receipt(EARLIER / f'{label}.request.json')
    for candidate in DIRECTORY.rglob('*'):
        if candidate.is_file():
            content = candidate.read_bytes()
            assert not SECRET.search(content) and not WEBSITE_PATTERN.search(content), candidate.name
    assert len({record['url'] for record in records}) == len(receipts)
    assert not any('/Documents/download' in record['url'] or '/query?' in record['url'] for record in records)
    print(f'Receipts: {len(records)} new, {len(CHECKED_OLD_LABELS)} reused; statuses: '
          f'{dict(sorted(Counter(record["status"] for record in records).items()))}; hashes, cap and scans pass.')
    print('No duplicate addresses in this follow-up. No numerical data requests.')

    ornl_script = (EVIDENCE / 'ornl-portal-script.body').read_text()
    assert ORNL_LICENSE in ornl_script
    for year, identifier in LANDSCAN_IDENTIFIERS.items():
        metadata = (EVIDENCE / f'ornl-usa-{year}-day.body').read_bytes()
        xml.fromstring(metadata)
        assert f'LandScan USA {year}'.encode() in metadata
        assert f'https://doi.org/10.48690/{identifier}'.encode() in metadata
    datacite = json.loads((EVIDENCE / 'datacite-usa-2021.body').read_bytes())['data']['attributes']
    assert datacite['titles'][0]['title'] == 'LandScan USA 2021' and datacite['rightsList'] == []
    assert datacite['publicationYear'] == 2022
    print('Four ORNL metadata titles and DOIs match. DataCite confirms 2021 title and no registered rights field.')

    for year, input_year in ((2014, 2012), (2018, 2018), (2020, 2020), (2022, 2021)):
        suffix = '-standard' if year == 2022 else ''
        documentation = (EVIDENCE / f'documentation-{year}{suffix}.extracted.txt').read_text()
        assert f'LandScan {input_year} estimates' in documentation and 'E_DAYPOP' in documentation
    assert 'LandScan' not in (EVIDENCE / 'documentation-2010.extracted.txt').read_text()
    selector = xml.fromstring((EVIDENCE / 'county-selector.body').read_bytes())
    assert selector.find(".//State[@value='DistrictofColumbia']") is not None
    item = json.loads((EVIDENCE / 'arcgis-cdc-county-item.body').read_bytes())
    assert item['id'] == ITEM and item['owner'] == 'data_cdc' and CDC_LICENSE in item['licenseInfo']
    service = json.loads((EVIDENCE / 'arcgis-cdc-service-schema.body').read_bytes())
    assert service['serviceItemId'] == ITEM and service['capabilities'] == 'Query,Extract'
    assert any(layer['id'] == 1 and layer['name'] == 'SVI2022 US county' for layer in service['layers'])
    assert 'csv' in service['supportedExportFormats'].split(',')
    print('Official documentation, DC selector, CDC item notice and matching county layer verified.')

    indexed_policy = json.loads(AGENCY_POLICY.read_bytes())['highlighting'][POLICY_PAGE]['strippedContent'][0]
    assert 'You may not change the substantive content of the materials' in indexed_policy
    assert 'You must state that the material is otherwise available on the agency website for no charge' in indexed_policy
    print('Both nonroutine clauses appear in the saved CDC Search excerpt.')


if __name__ == '__main__':
    main()
