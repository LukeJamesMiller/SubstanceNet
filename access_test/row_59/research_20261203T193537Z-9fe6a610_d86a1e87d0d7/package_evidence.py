"""Package the unmodified National Highway System test with original metadata."""
import hashlib
import json
import math
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent
BASELINE = ROOT.parent / 'research_20261203T022819Z-35c5d659_29babc761c0d'
RECEIPTS = ROOT / 'requests.json'
ARCHIVE = ROOT / 'nhs-2025-08-08-one-feature.zip'
ACKNOWLEDGMENT = 'Acknowledgment of the Federal Highway Administration (FHWA) and Bureau of Transportation Statistics (BTS) [distributor].'
CONDITION = 'The original metadata entry cannot be modified or deleted from any data transfer.'
LIMIT = 10_000_000
SENSITIVE = re.compile(rb'\b(?:sk|pk)\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----', re.I)
FEATURE_LABEL = 'august-feature'
BUNDLE_NAMES = {
    FEATURE_LABEL: 'august-feature.response',
    'ntad-item': 'ntad-item.response',
    'ntad-iso': 'ntad-iso.response',
    'august-layer-xml': 'august-layer-xml.response',
}
NOTICE_NAME = 'ACKNOWLEDGMENT.txt'
RECEIPT_NAME = 'bundle-receipts.json'


def check_original(entry, original):
    """Check length, source provenance, digest, and incidental credential patterns."""
    assert entry['url'].startswith('https://') and entry['time_utc']
    assert len(original) == entry['bytes'] <= LIMIT
    assert hashlib.sha256(original).hexdigest() == entry['sha256']
    assert not SENSITIVE.search(original)


def check_metadata(documents):
    """Verify that both metadata entries for August carry the applicable terms and credit."""
    august = json.loads(documents['ntad-item'])
    assert august['accessInformation'] == ACKNOWLEDGMENT
    assert CONDITION in august['licenseInfo'] and '2025.08.08' in august['licenseInfo']
    item_metadata = ElementTree.fromstring(documents['ntad-iso'])
    layer_metadata = ElementTree.fromstring(documents['august-layer-xml'])
    assert item_metadata.findtext('.//pubdate') == '20250808'
    assert layer_metadata.findtext('.//pubDate') == '2025-08-08'
    assert item_metadata.findtext('.//useconst') == august['licenseInfo']
    assert august['licenseInfo'] in [element.text for element in layer_metadata.findall('.//useLimit')]
    assert item_metadata.findtext('.//datacred') == ACKNOWLEDGMENT
    assert layer_metadata.findtext('.//idCredit') == ACKNOWLEDGMENT
    may = json.loads((ROOT / 'fhwa-item.response').read_bytes())
    may_metadata = ElementTree.parse(ROOT / 'may-item-xml.response').getroot()
    assert '2024.05.01' in may['licenseInfo'] and CONDITION in may['licenseInfo']
    assert may['accessInformation'] == may_metadata.findtext('.//datacred') == ACKNOWLEDGMENT
    assert may_metadata.findtext('.//useconst') == may['licenseInfo']
    print('PASS: May item JSON/XML and August item JSON/XML and layer XML match their vintage terms and acknowledgment.')


def check_geometry(body):
    """Verify one published line, its version, spatial reference, and untouched source fields."""
    sample = json.loads(body)
    assert 'error' not in sample and len(sample['features']) == 1
    assert sample['geometryType'] == 'esriGeometryPolyline' and sample['spatialReference']['wkid'] == 4326
    assert sample['exceededTransferLimit'] is True
    feature = sample['features'][0]
    attributes = feature['attributes']
    assert attributes['OBJECTID'] == 1 and attributes['VERSION'] == '2025.08.08'
    assert attributes['YEAR'] == 2020 and attributes['UPDATE_DAT'] is None
    paths = feature['geometry']['paths']
    assert len(paths) == 1 and len(paths[0]) == 3597
    for point in paths[0]:
        assert len(point) == 2 and all(isinstance(value, (int, float)) and math.isfinite(value) for value in point)
        longitude, latitude = point
        assert -180 <= longitude <= 180 and -90 <= latitude <= 90
    print('PASS: One unmodified WGS 84 polyline; OBJECTID 1, version 2025.08.08, 3,597 coordinate pairs; source null intact.')


def build_archive(receipts, original):
    """Write exact response bytes with the term-bearing metadata, credit, and receipts."""
    members = {member: original[label] for label, member in BUNDLE_NAMES.items()}
    members[NOTICE_NAME] = (ACKNOWLEDGMENT + '\n').encode()
    members[RECEIPT_NAME] = (json.dumps([receipts[label] for label in BUNDLE_NAMES], indent=2) + '\n').encode()
    with ZipFile(ARCHIVE, 'x', compression=ZIP_DEFLATED) as archive:
        for member, content in members.items():
            archive.writestr(ZipInfo(member), content, compress_type=ZIP_DEFLATED)


def main():
    """Validate all receipts and keep geometry distributable only with metadata."""
    receipt_list = json.loads(RECEIPTS.read_text())
    receipts = {entry['name']: entry for entry in receipt_list}
    assert len(receipt_list) == len(receipts) == 10
    assert not SENSITIVE.search(RECEIPTS.read_bytes())
    previous = {entry['name']: entry for entry in json.loads((BASELINE / 'requests.json').read_text())}
    original = {}
    for label, entry in receipts.items():
        if label == FEATURE_LABEL and ARCHIVE.exists():
            with ZipFile(ARCHIVE) as archive:
                body = archive.read(BUNDLE_NAMES[label])
        else:
            body = (ROOT / entry['body']).read_bytes()
        check_original(entry, body)
        if label in previous:
            assert entry == previous[label]
            assert body == (BASELINE / previous[label]['body']).read_bytes()
        original[label] = body
    print('PASS: Ten receipts verified; seven reused responses and receipt entries match original evidence byte for byte.')
    check_metadata(original)
    check_geometry(original[FEATURE_LABEL])
    if not ARCHIVE.exists():
        build_archive(receipts, original)
    with ZipFile(ARCHIVE) as archive:
        assert archive.testzip() is None
        assert set(archive.namelist()) == set(BUNDLE_NAMES.values()) | {NOTICE_NAME, RECEIPT_NAME}
        for label, member in BUNDLE_NAMES.items():
            assert archive.read(member) == original[label]
        assert archive.read(NOTICE_NAME) == (ACKNOWLEDGMENT + '\n').encode()
        assert json.loads(archive.read(RECEIPT_NAME)) == [receipts[label] for label in BUNDLE_NAMES]
    staged = ROOT / receipts[FEATURE_LABEL]['body']
    if staged.exists():
        assert staged.read_bytes() == original[FEATURE_LABEL]
        staged.unlink()
    assert ARCHIVE.stat().st_size <= LIMIT
    print('PASS: ZIP CRCs, exact feature and metadata bytes, acknowledgment, and enclosed provenance; no loose geometry response.')
    print(f'{ARCHIVE.name}: {ARCHIVE.stat().st_size} bytes; SHA-256 {hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()}')


if __name__ == '__main__':
    main()
