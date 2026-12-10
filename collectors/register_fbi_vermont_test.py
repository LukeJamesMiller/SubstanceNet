"""Register the complete 2024 Vermont FBI incident ZIP retained under Q-019."""
import json
from pathlib import Path
import shutil

from census_gazetteer import save_json
from register_fbi_archives import ROOT, ROW, TERMS, digest
from derive_fbi_suspected_drugs import derive

SNAPSHOT = 'first-2025-12'
EVIDENCE = Path('access_test/row_46/research_20261203T193537Z-9fe6a610_dedc04fa9170')
RECEIPTS = EVIDENCE / 'receipts.jsonl'
SOURCE_KEY = '/nibrs/incident/2024/VT-2024.zip'
DESTINATION = ROOT / 'snapshots' / SNAPSHOT / ROW
MANIFEST = DESTINATION / 'manifest.json'


def register():
    """Reuse original request evidence; no browser, broker or publisher access."""
    receipts = [json.loads(line) for line in (ROOT / RECEIPTS).read_text().splitlines()]
    incident = {entry['action']: entry for entry in receipts if entry['product'] == 'incident'}
    broker = incident['broker']
    archive = incident['archive']
    assert broker['status'] == archive['status'] == 200
    assert archive['destination_path'] == broker['destination_path'] == SOURCE_KEY
    assert archive['destination_host'] == broker['destination_host']
    assert archive['query'] == broker['query'] == '[WITHHELD SIGNED QUERY]'
    original = ROOT / EVIDENCE / archive['saved_file']
    assert original.stat().st_size == archive['saved_bytes'] == int(archive['headers']['Content-Length'])
    assert digest(original) == archive['saved_sha256']
    target = DESTINATION / Path(SOURCE_KEY).name
    if target.exists():
        assert digest(target) == archive['saved_sha256']
    else:
        shutil.copyfile(original, target)
    sidecar = dict(source_row=46, source_name='FBI Crime Data Explorer', source_address=broker['address'],
                   request=dict(method='GET', destination=archive['address'], query=archive['query']),
                   retrieved_utc=archive['time_utc'], file_name=target.name, sha256=archive['saved_sha256'],
                   file_bytes=archive['saved_bytes'], release='2024', status_in_source='not stated',
                   terms_file={path: digest(ROOT / path) for path in TERMS}, terms_acceptance='No agreement accepted; Q-019 and Q-040',
                   native_geography='reporting agency', native_time_step='incident and reporting month',
                   coverage_start='2024', coverage_end='2024', snapshot=SNAPSHOT, manual_steps='None',
                   collector=dict(path=str(EVIDENCE / 'test_signed_links.py'), evidence_commit='c8c95db8',
                                  execution_commit='not recorded', provenance=str(RECEIPTS)),
                   notes='Source: Federal Bureau of Investigation, Uniform Crime Reporting Program. No endorsement implied. Whole access-test original reused without another request.')
    metadata = target.with_suffix('.zip.sidecar.json')
    if metadata.exists():
        assert json.loads(metadata.read_bytes()) == sidecar
    else:
        save_json(metadata, sidecar)
    manifest = json.loads(MANIFEST.read_bytes())
    for path in (target, metadata):
        manifest['files'][path.name] = digest(path)
    save_json(MANIFEST, manifest)
    derive(SNAPSHOT, target.name)


if __name__ == '__main__':
    register()
