"""Inventory the two authorized National Highway System layers before geometry collection."""
import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
from urllib.parse import urlencode
from zipfile import ZipFile, ZIP_DEFLATED

from census_gazetteer import ROOT, digest, download
from census_health_insurance import screen

EVIDENCE = next((ROOT / 'access_test/row_59').glob('*/supplement.md')).parent
RECORDS = ROOT / 'collection_records/highways'
BASE = 'https://services.arcgis.com/xOi1kZaI0eWDREZv/arcgis/rest/services/'
LAYERS = {
    '2024.05.01': ('National_Highway_System_NHS/FeatureServer/16', ('fhwa-item.response', 'may-item-xml.response')),
    '2025.08.08': ('NTAD_National_Highway_System/FeatureServer/0', ('ntad-item.response', 'ntad-iso.response', 'august-layer-xml.response')),
}
CREDIT = 'Acknowledgment of the Federal Highway Administration (FHWA) and Bureau of Transportation Statistics (BTS) [distributor].'


def inventory(version):
    """Bundle the original grouped count response with vintage-specific notices."""
    layer, notices = LAYERS[version]
    receipts = json.loads((EVIDENCE / 'requests.json').read_text())
    verified = {}
    for name in (*notices, 'arcgis-policy.response', 'services-robots.response'):
        content = (EVIDENCE / name).read_bytes()
        receipt, = [entry for entry in receipts if entry['name'] == name.removesuffix('.response')]
        assert digest(content) == receipt['sha256']
        if name in notices:
            assert version.encode() in content
            verified[name] = content
    # Group the entire layer rather than selecting the expected vintage by assumption.
    query = dict(where='1=1', groupByFieldsForStatistics='VERSION', returnGeometry='false', f='json',
                 outStatistics=json.dumps([dict(statisticType='count', onStatisticField='OBJECTID', outStatisticFieldName='segments')]))
    address = BASE + layer + '/query?' + urlencode(query)
    path = RECORDS / f'{version}-inventory.zip'
    if not path.exists():
        retrieved = datetime.now(UTC).isoformat()
        body = download(address)
        screen(body)
        RECORDS.mkdir(parents=True, exist_ok=True)
        with ZipFile(path, 'x', ZIP_DEFLATED) as archive:
            archive.writestr('inventory.json', body)
            archive.writestr('receipt.json', json.dumps(dict(address=address, retrieved_utc=retrieved, sha256=digest(body), bytes=len(body)), indent=2))
            archive.writestr('ACKNOWLEDGMENT.txt', CREDIT)
            for name, content in verified.items():
                archive.writestr(name, content)
    with ZipFile(path) as archive:
        assert archive.testzip() is None
        for name, content in verified.items():
            assert archive.read(name) == content
        body = archive.read('inventory.json')
        receipt = json.loads(archive.read('receipt.json'))
        assert digest(body) == receipt['sha256'] and len(body) == receipt['bytes'] and receipt['address'] == address
        result = json.loads(body)
        assert not result.get('exceededTransferLimit')
        if 'error' in result:
            raise ValueError(result['error'])
        print(version, [feature['attributes'] for feature in result['features']])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('version', choices=LAYERS)
    inventory(parser.parse_args().version)
