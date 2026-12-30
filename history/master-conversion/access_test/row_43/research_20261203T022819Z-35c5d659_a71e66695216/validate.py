"""Verify the CHAS access record, captured evidence and scoped data test."""

import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as xml_tree

sys.dont_write_bytecode = True
from probe import EVIDENCE, MAX_BYTES, USER_AGENT, credential_spans, digest

DIRECTORY = Path(__file__).resolve().parent
RECORD = DIRECTORY / 'record.md'
SPECIFICATION = DIRECTORY.parents[2] / 'protocols' / 'dataset_specification.md'
REQUEST_LIMIT = 24
CHAS_FIELDS = ('T8_LE30_CB50_PCT', 'T8_LE50_CB50_PCT', 'T8_LE80_CB50_PCT')
KNOWN_VALUES = (59.83, 42.6, 30.93)
NO_BODY = ('chas-index.html', 'chas-download-index.html', 'chas-faq.html', 'chas-api-guide.html')
PUBLIC_LAYER_PATH = '/arcgis/rest/services/cpdmaps/AcsThematicCounty/MapServer/4/query?'


def validate_record():
    """Check all specification field names, nonempty findings, and local links."""
    record_text = RECORD.read_text()
    field_pattern = r'^\| ([^|]+?) \| (.*) \|$'
    specification_text = SPECIFICATION.read_text()
    field_section = specification_text.split('### 2.5 The access record', 1)[1]
    field_section = field_section.split('### 2.6 Results', 1)[0]
    expected = re.findall(field_pattern, field_section, re.MULTILINE)[1:]
    record_fields = record_text.split('## Request evidence', 1)[0]
    findings = re.findall(field_pattern, record_fields, re.MULTILINE)[1:]
    assert [name for name, _ in findings] == [name for name, _ in expected]
    reference_labels = set(re.findall(r'^\[([^\]]+)\]: https://', record_text, re.MULTILINE))
    for name, finding in findings:
        assert finding.strip(), name
        assert re.search(r'\[[^\]]+\](?:\[[^\]]+\]|\([^)]+\))', finding), name
    for label in re.findall(r'\[[^\]\n]+\]\[([^\]\n]+)\]', record_text):
        assert label in reference_labels, label
    reused_sidecars = set()
    for target in re.findall(r'\[[^\]\n]+\]\(([^)]+)\)', record_text):
        if target.startswith(('https://', '#')):
            continue
        path = DIRECTORY / target
        assert path.is_file(), target
        if target.startswith('../../') and target.endswith('.json') and path.with_suffix('').is_file():
            reused_sidecars.add(path)
    return len(findings), reused_sidecars


def validate_response(sidecar):
    """Verify URL, timestamp, response size, credentials scan, and saved bytes."""
    request = json.loads(sidecar.read_text())
    assert request['address'].startswith('https://') and request['utc']
    assert 'status' in request
    if request.get('method') == 'HEAD':
        assert 'saved' not in request and 'content-length' in request
        return
    file_path = sidecar.parent / request.get('saved', sidecar.name.removesuffix('.json'))
    body = file_path.read_bytes()
    assert len(body) == request['bytes'] <= MAX_BYTES, sidecar.name
    assert digest(body) == request['sha256'], sidecar.name
    if 'original_sha256' in request:
        assert request['original_sha256'] == request['sha256'], sidecar.name
    assert not credential_spans(body), file_path.name


def validate_new_requests():
    """Verify which bounded requests ran and that protected routes were not sent data requests."""
    sidecars = []
    for path in sorted(EVIDENCE.glob('*.json')):
        values = json.loads(path.read_text())
        if 'user_agent' not in values:
            continue
        assert values['user_agent'] == USER_AGENT
        assert 'authorization' not in path.read_text().lower()
        assert '/hudapi/' not in values['address']
        assert 'services.arcgis.com' not in values['address']
        assert 'hudgis-hud.opendata.arcgis.com' not in values['address']
        validate_response(path)
        sidecars.append(path)
    assert len(sidecars) == REQUEST_LIMIT
    assert len(list(EVIDENCE.iterdir())) == 2 * len(sidecars) - 1
    for name in NO_BODY:
        result = json.loads((EVIDENCE / f'{name}.json').read_text())
        assert result['status'] == 202 and result['bytes'] == 0
    return len(sidecars)


def validate_sample():
    """Verify the single county, separate count, and distinct hosted metadata vintage."""
    request = json.loads((EVIDENCE / 'autauga-chas.json.json').read_text())
    assert PUBLIC_LAYER_PATH in request['address'] and request['status'] == 200
    data = json.loads((EVIDENCE / 'autauga-chas.json').read_text())
    assert len(data['features']) == 1
    attributes = data['features'][0]['attributes']
    assert attributes['GEOID'] == '01001'
    actual_values = tuple(attributes[field] for field in CHAS_FIELDS)
    assert actual_values == KNOWN_VALUES
    assert attributes['LF_LI_CB50_R'] == 0
    count = json.loads((EVIDENCE / 'county-chas-count.json').read_text())
    assert count == {'count': 3221}
    hosted = xml_tree.parse(EVIDENCE / 'county-item-metadata.xml')
    assert hosted.findtext('.//pubdate') == '20230821'
    assert '2016-2020' in hosted.findtext('.//abstract')
    assert 'YEAR' not in attributes


def main():
    """Run all worker-level checks and state their scope."""
    field_count, reused_sidecars = validate_record()
    for sidecar in reused_sidecars:
        validate_response(sidecar)
    new_count = validate_new_requests()
    validate_sample()
    for path in DIRECTORY.rglob('*'):
        if path.is_file():
            assert not credential_spans(path.read_bytes()), path.name
    print(f'PASS: {field_count} nonempty cited fields and all local links.')
    print(f'PASS: {new_count} new requests and {len(reused_sidecars)} reused provenance checks.')
    print('PASS: Response sizes, original hashes, credential-pattern scan and restricted-route checks.')
    print('PASS: One county result, published zero, 3,221 feature count and distinct hosted edition label.')


if __name__ == '__main__':
    main()
