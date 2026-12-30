"""Reuse the row 59 bounded probe with verified, unchanged metadata evidence."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
import xml.etree.ElementTree as xml

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent / 'research_20261203T022819Z-35c5d659_29babc761c0d'
BASELINE = {'arcgis-robots', 'services-robots', 'arcgis-policy', 'ntad-item', 'ntad-iso', 'ntad-layer', 'fhwa-item'}
MAY_ITEM_XML = 'https://www.arcgis.com/sharing/rest/content/items/21b8fa95d93d4669b15f73178f32545c/info/metadata/metadata.xml?format=default'
LAYER = 'https://services.arcgis.com/xOi1kZaI0eWDREZv/arcgis/rest/services/NTAD_National_Highway_System/FeatureServer/0'
HOST = 'services.arcgis.com'
ACKNOWLEDGMENT = 'Acknowledgment of the Federal Highway Administration (FHWA) and Bureau of Transportation Statistics (BTS) [distributor].'
QUERY = {'f': 'json', 'where': '1=1', 'orderByFields': 'OBJECTID ASC', 'resultRecordCount': 1, 'outFields': '*', 'returnGeometry': 'true'}
LOG = ROOT / 'requests.json'
TERMS = ROOT / 'data_terms.json'
AUGUST_REQUIRED = ['arcgis-policy', 'ntad-item', 'ntad-iso', 'august-layer-xml']


def load_baseline(probe):
    """Copy verified local evidence without changing bytes or acquisition timestamps."""
    records = json.loads((OLD / 'requests.json').read_text())
    selected = [entry for entry in records if entry['name'] in BASELINE]
    assert {entry['name'] for entry in selected} == BASELINE
    for entry in selected:
        original = (OLD / entry['body']).read_bytes()
        assert len(original) == entry['bytes'] and len(original) <= probe.LIMIT
        assert hashlib.sha256(original).hexdigest() == entry['sha256']
        assert not probe.SENSITIVE.search(original)
        (ROOT / entry['body']).write_bytes(original)
    LOG.write_text(json.dumps(selected, indent=2) + '\n')
    return selected


def verify_august_terms(records):
    """Require original August item and layer metadata before querying one feature."""
    evidence = {entry['name']: entry for entry in records}
    for name in AUGUST_REQUIRED:
        entry = evidence[name]
        assert entry['status'] == 200 and entry.get('body') and not entry.get('error')
        original = (ROOT / entry['body']).read_bytes()
        assert len(original) == entry['bytes']
        assert hashlib.sha256(original).hexdigest() == entry['sha256']
    item = json.loads((ROOT / evidence['ntad-item']['body']).read_text())
    assert item['url'] == LAYER.rsplit('/', 1)[0]
    assert 'Version 2025.08.08 database' in item['licenseInfo']
    assert 'The original metadata entry cannot be modified or deleted from any data transfer.' in item['licenseInfo']
    assert item['accessInformation'] == ACKNOWLEDGMENT
    for label in ('ntad-iso', 'august-layer-xml'):
        metadata = xml.parse(ROOT / evidence[label]['body']).getroot()
        assert metadata.tag == 'metadata'
        text = ' '.join(metadata.itertext())
        assert '20250808' in text or '2025-08-08' in text or '2025.08.08' in text
    TERMS.write_text(json.dumps({HOST: AUGUST_REQUIRED}, indent=2) + '\n')


def main():
    """Run only the selected, bounded metadata or feature step."""
    sys.dont_write_bytecode = True
    module = importlib.util.spec_from_file_location('prior_probe', OLD / 'probe.py')
    probe = importlib.util.module_from_spec(module)
    module.loader.exec_module(probe)
    probe.ROOT = ROOT
    probe.LOG = LOG
    operation = sys.argv[1]
    records = json.loads(LOG.read_text()) if LOG.exists() else load_baseline(probe)
    existing = {entry['name'] for entry in records}
    if operation == 'metadata':
        assert not {'may-item-xml', 'august-layer-xml'} & existing
        probe.attempt(records, 'may-item-xml', 'GET', MAY_ITEM_XML, 'documentation')
        probe.attempt(records, 'august-layer-xml', 'GET', LAYER + '/metadata', 'documentation')
    elif operation == 'feature':
        assert 'august-feature' not in existing
        verify_august_terms(records)
        probe.attempt(records, 'august-feature', 'GET', LAYER + '/query?' + urlencode(QUERY), 'data')
    else:
        raise ValueError('Expected metadata or feature')


if __name__ == '__main__':
    main()
