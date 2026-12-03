"""Validate the row 56 inventory and prepared transfer with no network connections."""
from collections import Counter
import gzip
import json
from pathlib import Path
import tempfile
from unittest.mock import patch
from datetime import datetime

import inventory
import transfer_draft as transfer

ROOT = inventory.ROOT
SYNTHETIC_CONTENT = transfer.OD_HEADER + b'\n010010001001001,010010001001002,1,1,0,0,1,0,0,1,0,0,20261203\n'
GATE_SNAPSHOT = 'offline-example'
COLLECTOR_COMMIT = 'a' * 40
EXPECTED_FILES = {str(year): 600 if year < 2022 else 588 for year in range(2017, 2025)}


def check_receipts():
    """Verify exact captured metadata and request pacing, including reused evidence."""
    current_receipts = []
    for path in sorted(inventory.EVIDENCE.glob('*.json')):
        receipt, body = inventory.read_receipt(inventory.EVIDENCE, path.stem)
        assert receipt['status'] == 200 and receipt['user_agent'] == inventory.AGENT
        assert 'error' not in receipt
        assert body is not None if receipt['method'] == 'GET' else body is None
        current_receipts.append(receipt)
    ordered = sorted(datetime.fromisoformat(receipt['utc']) for receipt in current_receipts)
    assert all((next_time - previous).total_seconds() >= inventory.INTERVAL
               for previous, next_time in zip(ordered, ordered[1:]))
    assert len(current_receipts) == 53
    print('New HTTP 200 receipts:', len(current_receipts), Counter(row['method'] for row in current_receipts))
    print('Smallest same-host interval (seconds):', min((later - earlier).total_seconds()
                                                          for earlier, later in zip(ordered, ordered[1:])))
    print('Largest new saved response (bytes):', max(row.get('bytes', 0) for row in current_receipts))
    print('Total new saved metadata bytes:', sum(row.get('bytes', 0) for row in current_receipts))
    for label, name in (('lodes72-technical', b'%PDF'), ('lodes7-ca-version', b'Format Version 7.5'),
                        ('lodes8-ca-version', b'Format Version 8.5')):
        _, body = inventory.read_receipt(inventory.EVIDENCE, label)
        assert name in body
    print('Historical metadata shows LODES7 California 7.5, not 7.2. Current California shows 8.5.')


def check_inventory():
    """Rebuild byte-identical manifests and verify coverage and both published parts."""
    manifest_path = ROOT / 'lodes8-od-inventory.csv'
    receipts_path = ROOT / 'workplace-receipts.json'
    prior = manifest_path.read_bytes(), receipts_path.read_bytes()
    inventory.build()
    assert prior == (manifest_path.read_bytes(), receipts_path.read_bytes())
    state_indexes = json.loads(receipts_path.read_text())
    assert len(state_indexes) == 52 and all(entry['status'] == 200 for entry in state_indexes)
    assets = transfer.source_assets()
    assert Counter(asset['year'] for asset in assets) == EXPECTED_FILES
    counts = Counter((asset['workplace'], asset['year']) for asset in assets)
    assert len(counts) == 397 and set(counts.values()) == {12}
    for asset_group in transfer.release_groups(assets, GATE_SNAPSHOT).values():
        assert len(asset_group) <= transfer.MAX_ASSETS
        dimensions = Counter((asset['workplace'], asset['part'], asset['job_type']) for asset in asset_group)
        assert set(dimensions.values()) == {1}
        assert {asset['part'] for asset in asset_group} == {'aux', 'main'}
        assert {asset['job_type'] for asset in asset_group} == {f'JT0{number}' for number in range(6)}
        assert all(asset['url'].startswith(inventory.CURRENT) and asset['checksum_url'] for asset in asset_group)
        assert all(asset['bytes'] < transfer.ASSET_LIMIT for asset in asset_group)
    assert all(asset['workplace'] not in {'pr', 'ak'} for asset in assets)
    assert {asset['year'] for asset in assets if asset['workplace'] == 'mi'} == set(EXPECTED_FILES) - {'2022', '2023', '2024'}
    assert max(assets, key=lambda asset: asset['bytes'])['filename'] == 'ca_od_main_JT00_2024.csv.gz'
    print('Inventory SHA-256:', transfer.file_digest(manifest_path))
    print('Size-basis counts:', dict(Counter(asset['size_basis'] for asset in assets)))
    print('52 indexes; 397 covered workplace-years; 4,764 files with checksum links; 8 release groups.')
    return assets


class FakeCensus:
    """Serve one generated compressed fixture, not a Census data download."""

    def __init__(self, fixture):
        """Record a fixture and number of file transfers."""
        self.fixture = fixture
        self.download_count = 0

    def metadata(self, url):
        """Return the fixture checksum or a synthetic version document."""
        if url.endswith('/version.txt'):
            workplace = self.fixture['workplace'].upper()
            return f'{workplace} (synthetic)\nRelease Format Version 8.5\n'.encode()
        assert url == self.fixture['checksum_url']
        return f'{transfer.digest(SYNTHETIC_CONTENT)}  {self.fixture["filename"][:-3]}\n'.encode()

    def download(self, asset, compressed_path):
        """Write synthetic gzip bytes once in the allowed artifact prefix."""
        assert asset['filename'] == self.fixture['filename']
        temporary = compressed_path.with_suffix('.part')
        temporary.write_bytes(gzip.compress(SYNTHETIC_CONTENT, mtime=0))
        self.download_count += 1
        return temporary, 'synthetic-time', 'synthetic-time'


class FakeGitHub:
    """Exercise the draft lifecycle without creating or editing any real release."""

    def __init__(self, fixture):
        """Store state in memory only."""
        self.fixture = fixture
        self.assets = {}
        self.release = None
        self.upload_count = 0

    def draft(self, tag, collector_commit):
        """Simulate a stable draft across invocations."""
        if self.release is None:
            self.release = {'id': 1, 'tag_name': tag, 'draft': True, 'target_commitish': collector_commit}
        return self.release

    def list_assets(self, release):
        """Return an independent copy of the fixture asset mapping."""
        assert release == self.release
        return dict(self.assets)

    def upload(self, release, archive):
        """Return digest metadata for the fixture archive."""
        assert release['draft'] and archive.name == self.fixture['filename']
        assert archive.name not in self.assets
        self.upload_count += 1
        record = {'id': 1, 'name': archive.name, 'size': archive.stat().st_size, 'state': 'uploaded',
                  'digest': 'sha256:' + transfer.file_digest(archive), 'browser_download_url': self.fixture['asset_url']}
        self.assets[archive.name] = record
        return record

    def find_release(self, tag):
        """Retrieve the one in-memory release."""
        assert tag == self.release['tag_name']
        return self.release

    def verify_tag(self, tag, collector_commit, may_be_absent):
        """Verify the fixture commit and expected release state."""
        assert self.release['tag_name'] == tag and self.release['target_commitish'] == collector_commit
        assert self.release['draft'] == may_be_absent

    def publish(self, release):
        """Mark the in-memory fixture published."""
        release['draft'] = False


def expect_error(action, expected):
    """Ensure a negative check actually refuses the specified condition."""
    try:
        action()
    except RuntimeError as error:
        assert expected in str(error), str(error)
    else:
        raise AssertionError(f'Expected refusal: {expected}')


def check_prepared_transfer(assets):
    """Exercise integrity checks, staging, resumption and publication reconciliation offline."""
    archive = inventory.EARLIER / 'wy-2024.response'
    sidecar = (inventory.EARLIER / 'wy-2024-checksum.response').read_bytes()
    official_hash = transfer.verify_compressed(archive, sidecar, 'wy_od_aux_JT00_2024.csv.gz')
    assert official_hash == '10b1143d199a505476c3a0f23f47064577137ea8f2e58823ad06b7c7067c2dcc'
    expect_error(lambda: transfer.verify_compressed(archive, sidecar.replace(b'10b1', b'0000'),
                                                     'wy_od_aux_JT00_2024.csv.gz'), 'checksum mismatch')
    example = transfer.release_groups(assets, GATE_SNAPSHOT)['2024'][0]
    census, github = FakeCensus(example), FakeGitHub(example)
    approved = {'snapshot': GATE_SNAPSHOT, 'collector_commit': COLLECTOR_COMMIT,
                'terms': {'synthetic': {'sha256': 'fixture'}}}
    with tempfile.TemporaryDirectory(dir=ROOT) as directory:
        staging = Path(directory)
        transfer.stage_year(census, github, approved, [example], staging)
        transfer.stage_year(census, github, approved, [example], staging)
        assert census.download_count == github.upload_count == 1
        _, controls = transfer.paths_for(staging, example['year'])
        assert transfer.file_digest(controls / 'manifest.json')
        with patch.object(transfer, 'read_control_path', side_effect=lambda path: (controls / Path(path).name).read_bytes()):
            server_asset = github.assets[example['filename']]
            original_digest = server_asset['digest']
            server_asset['digest'] = 'sha256:' + '0' * 64
            expect_error(lambda: transfer.verify_then_publish(github, [example], staging, approved),
                         'GitHub asset size/digest/state mismatch')
            assert github.release['draft'] is True
            server_asset['digest'] = original_digest
            transfer.verify_then_publish(github, [example], staging, approved)
            assert github.release['draft'] is False
    print('Offline gzip checksum, corrupted checksum rejection, draft stage/resume and digest-gated publish passed.')


def main():
    """Run all local validations with network connection creation blocked."""
    with patch('socket.create_connection', side_effect=AssertionError('Network prohibited in offline check')):
        check_receipts()
        assets = check_inventory()
        check_prepared_transfer(assets)
    for path in sorted(ROOT.rglob('*')):
        if path.is_file():
            assert not inventory.SECRET.search(path.read_bytes()), path.name
    print('Credential-pattern scan passed for all artifacts.')


if __name__ == '__main__':
    main()
