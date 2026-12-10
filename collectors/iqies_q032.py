"""Prepare and transfer exactly eight staged iQIES originals under Q-032.

Only run draft and public modes in an explicitly authorized coordinator job.
No mode writes to the repository or to the original staging directories.
"""
import argparse
from datetime import UTC, datetime
import fcntl
import gzip
import hashlib
from pathlib import Path
from json import loads
import re
import shutil
import subprocess
from urllib.parse import quote
from urllib.request import Request, build_opener

from cms_iqies_batch import ROOT, SNAPSHOT, plan, write
from parse_row29 import digest, read_json, screen, verify_family
from publish_provider_of_services import ROW, REPORTS, STAGING, transfer
import release_original
from release_original import (ASSET_NAME_FIELD, PUBLIC_ROOT, REMOTE_CHECK, expected_release_asset_name,
                              release_external_entry, verify_release_original)

WORK = Path.cwd().resolve()
JOBS = WORK.parent.parent
BATCH = JOBS / '20261210T030948Z-cddc94dc/20261210T030948Z-cddc94dc-ff1beb4984ca/cms-iqies'
Q2_WORK = JOBS / '20261210T013227Z-766e1203/20261210T013227Z-766e1203-f9d5ce090e84'
BASE = '7d003bcea47fcf059cc64a25917d9585059284e0'
Q032_EVIDENCE = ('QUESTIONS.md', 'docs/history/questions-001-037.md')
DEPENDENCIES = ('collectors/cms_iqies_batch.py', 'collectors/cms_provider_of_services.py',
                'collectors/cms_geographic_rates.py', 'collectors/parse_row29.py',
                'collectors/publish_provider_of_services.py',
                str(Path(transfer.__file__).relative_to(ROOT)))
# The verifier is intentionally updated without rebasing the immutable collection inputs.
VERIFIER_SHA256 = '345436a9b40681bc62e481f1f351f67214b7a81bb32a42da68d14a98f2cca1d1'
BATCH_REPORT = 'iqies-batch-2026-12-10'
PLAN = 'plan.json'
PREPARED = 'prepared'
REMOTE = 'remote'
INTEGRATION = 'integration-plan.json'
FILES = 'files'
QUARTERS = ('2023-10-01', '2024-01-01', '2024-04-01', '2024-07-01', '2024-10-01',
            '2025-01-01', '2025-04-01', '2025-07-01')
Q2 = '2025-04-01'
# The 2024 Q2 upload already exists. Missing or changed identity is never a retry signal.
REUSE_ONLY = {'2024-04-01': 476169739}
ROW_REL = Path('snapshots') / SNAPSHOT / ROW
SOURCE_REL = REPORTS.relative_to(ROOT)
DERIVED = Path('address-tables/iqies')
MANIFEST = 'manifest.json'
FINGERPRINT_FIELDS = ('file_name', 'file_bytes', 'sha256', 'source_address', 'release',
                      'coverage_start', 'coverage_end', 'cms_resource_title')
API = f'https://{transfer.API_HOST}{transfer.API_PATH}/releases/tags/'
ASSET_FIELDS = ('name', 'id', 'size', 'state', 'digest', 'browser_download_url')
WANT_BYTES = 266_522_187


def git(*arguments):
    """Read the local repository without fetching or modifying it."""
    return subprocess.check_output(['git', '-C', str(ROOT), *arguments])


def screen_path(path):
    """Scan saved content without displaying potential credential values."""
    screen(path.read_bytes())
    if path.suffix == '.gz':
        screen(gzip.decompress(path.read_bytes()))


def preserve(source, destination):
    """Copy an immutable evidence artifact, never replacing a differing file."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists():
        shutil.copyfile(source, destination)
    assert digest(source) == digest(destination), str(destination)


def verify_q2_package():
    """Map the existing Q2 checksum list from its private layout to durable paths."""
    documents = REPORTS / 'iqies-q2-2025'
    checksum_rows = (documents / 'SHA256SUMS').read_text().splitlines()
    assert len(checksum_rows) == 22, 'Unexpected Q2 checksum roster'
    assert len({line.split('  ', 1)[1] for line in checksum_rows}) == len(checksum_rows)
    for line in checksum_rows:
        expected, name = line.split('  ', 1)
        location = Path(name)
        assert not location.is_absolute() and '..' not in location.parts
        if location.parts[0] == 'derived':
            path = ROOT / ROW_REL / DERIVED / Q2 / location.name
        elif location.parts[0] == 'staging':
            path = STAGING.joinpath(*location.parts[1:])
        elif name == 'HANDOFF.md':
            path = Q2_WORK / name
            assert (documents / name).read_bytes().startswith(path.read_bytes()), name
        else:
            path = documents / location
        assert digest(path) == expected, name
        screen_path(path)


def verify_source_index():
    """Verify the affected row's local file set and hash entries, not the whole snapshot."""
    directory = ROOT / ROW_REL
    manifest = read_json(directory / MANIFEST)
    top = read_json(directory.parent / MANIFEST)
    actual = {path.relative_to(directory).as_posix(): path for path in directory.rglob('*') if path.is_file()}
    assert set(actual) == set(manifest['files']) | {MANIFEST}
    indexed = {name.removeprefix(ROW + '/'): value for name, value in top['files'].items()
               if name.startswith(ROW + '/')}
    assert indexed == {**manifest['files'], MANIFEST: digest(directory / MANIFEST)}
    assert all(digest(actual[name]) == value for name, value in manifest['files'].items())
    return manifest, top


def preflight():
    """Check inventory identity, original hashes, exact parsed reconstruction and output paths."""
    evidence_head = git('rev-parse', 'HEAD').decode().strip()
    git('merge-base', '--is-ancestor', BASE, evidence_head)
    scope = (str(ROW_REL), str(SOURCE_REL), 'access_test/row_29', 'access_test/row_16',
             *DEPENDENCIES, *Q032_EVIDENCE)
    assert not git('diff', '--name-only', BASE, '--', *scope), 'Changed preflight inputs; review scoped diff'
    assert not git('diff', '--cached', '--name-only', '--', *scope), 'Staged changes to preflight inputs'
    verify_q2_package()
    manifest, _ = verify_source_index()
    terms, candidates = plan()
    inventory = {quarter: (name, row) for quarter, name, row in candidates}
    assert set(inventory) == set(QUARTERS) - {Q2}
    assert {path.name for path in BATCH.iterdir()} == set(inventory)
    items = []
    output = WORK / PREPARED
    for quarter in QUARTERS:
        handoff = REPORTS / 'iqies-q2-2025' if quarter == Q2 else BATCH / quarter
        receipt = (REPORTS / SNAPSHOT if quarter == Q2 else handoff) / f'iqies-{quarter}.json'
        record = read_json(receipt)
        name = record['file_name']
        assert Path(name).name == name and name.endswith('.csv') and name not in manifest['external_originals']
        tag = f'{SNAPSHOT}-pos-iqies-{quarter}'
        assert record['planned_asset_url'] == PUBLIC_ROOT + tag + '/' + name
        relative_staging = Path(SNAPSHOT) / 'provider-of-services/iqies' / quarter / name
        original = (STAGING / relative_staging) if quarter == Q2 else handoff / name
        derived_rel = ROW_REL / DERIVED / quarter
        derived = (ROOT / derived_rel) if quarter == Q2 else handoff / 'derived'
        transfer_path = (handoff / 'receipts/csv-transfer.json') if quarter == Q2 else handoff / 'transfer.json'
        previous = derived / 'verification.json' if quarter == Q2 else handoff / 'checked.json'
        sidecar = original.with_name(name + '.sidecar.json')
        collected = read_json(transfer_path)
        assert all(record[key] == value for key, value in read_json(sidecar).items())
        assert collected['http_status'] == 200 and collected['sha256'] == record['sha256']
        size = record['file_bytes']
        assert (record['release'], record['coverage_start']) == (f'iqies {quarter}', quarter)
        assert record['source_row'] == 29 and record['snapshot'] == SNAPSHOT and record['publication_status'] == 'staged only'
        if quarter == Q2:
            assert digest(receipt) == digest(handoff / 'receipts' / receipt.name)
            assert (collected['bytes_received'], collected['advertised_bytes'], collected['address'], collected['finished_utc']) == (
                size, size, record['source_address'], record['retrieved_utc'])
            assert digest(handoff / record['collector']['path']) == record['collector']['script_sha256']
            assert digest(ROOT / record['collector']['parser_path']) == record['collector']['parser_sha256']
            for notice in record['terms_file']:
                assert digest(ROOT / notice['path']) == notice['sha256']
        else:
            source_name, row = inventory[quarter]
            assert (name, size, record['coverage_end'], record['catalog_evidence'], record['cms_resource_title']) == (
                source_name, int(row['advertised_bytes']), row['observation_interval'].split('/')[1], row['receipt'], row['resource_label'])
            assert (collected['file_bytes'], collected['source_address'], collected['retrieved_utc'], record['terms_file']) == (
                size, row['csv_url'], record['retrieved_utc'], terms)
            assert row['csv_url'] == record['source_address'] and not (ROOT / derived_rel).exists()
        assert original.stat().st_size == size < transfer.ASSET_LIMIT and digest(original) == record['sha256']
        revision = record['collector']['commit']
        assert re.fullmatch('[a-f0-9]{40}', revision)
        git('merge-base', '--is-ancestor', revision, 'origin/main')
        if quarter != Q2:
            collector_path = record['collector']['path']
            assert collector_path == 'collectors/cms_iqies_batch.py'
            assert hashlib.sha256(git('show', f'{revision}:{collector_path}')).hexdigest() == digest(ROOT / collector_path)
        provenance = {key: record[key] for key in FINGERPRINT_FIELDS}
        parsed = verify_family(original, record['csv_profile'], provenance, derived)
        assert parsed['cells'] == parsed['records'] * parsed['fields']
        assert read_json(previous) == (parsed if quarter == Q2 else {**parsed, 'sha256': record['sha256']})
        for path in (receipt, transfer_path, sidecar, previous):
            screen_path(path)
        if quarter != Q2:
            screen_path(original)
        derived_files = sorted(path for path in derived.iterdir() if path.is_file())
        preserve_files = {}
        for path in derived_files:
            if quarter != Q2:
                screen_path(path)
            relative = derived_rel / path.name
            if quarter != Q2:
                preserve(path, output / relative)
                preserve_files[relative.as_posix()] = digest(path)
        if quarter != Q2:
            evidence = SOURCE_REL / BATCH_REPORT / quarter
            destinations = ((receipt, SOURCE_REL / SNAPSHOT / receipt.name),
                            (transfer_path, evidence / transfer_path.name),
                            (sidecar, evidence / sidecar.name), (previous, evidence / previous.name))
            for path, relative in destinations:
                assert not (ROOT / relative).exists()
                preserve(path, output / relative)
                preserve_files[relative.as_posix()] = digest(path)
        items.append(dict(quarter=quarter, tag=tag, revision=revision, original=str(original.resolve()),
                          staging_path=str(relative_staging), receipt=str(receipt), receipt_sha256=digest(receipt),
                          record=record, reconstruction=parsed, files=preserve_files))
        print(quarter, size, parsed['records'], parsed['cells'], parsed['parts'], flush=True)
    assert len({item['record']['file_name'] for item in items}) == len(items)
    counts = {key: sum(item['reconstruction'][key] for item in items)
              for key in ('records', 'cells', 'parts', 'part_bytes')}
    counts['original_bytes'] = sum(item['record']['file_bytes'] for item in items)
    assert counts['original_bytes'] == WANT_BYTES
    previous_plan = read_json(WORK / 'prior-plan.json')
    assert previous_plan['totals'] == counts and previous_plan['items'] == items, 'Prior quarter plan differs'
    write(WORK / PLAN, dict(base=BASE, evidence_head=evidence_head, totals=counts, items=items))
    files = {name: checksum for item in items for name, checksum in item['files'].items()}
    assert len(files) == sum(len(item['files']) for item in items)
    assert {path.relative_to(output).as_posix() for path in output.rglob('*') if path.is_file()} == files.keys()
    write(WORK / 'prepared-manifest.json', dict(status='staged only', files=files, totals=counts,
          quarters={item['quarter']: {**item['reconstruction'], 'tag': item['tag'],
                                      'name': item['record']['file_name'], 'bytes': item['record']['file_bytes']}
                    for item in items}))
    print(counts, flush=True)


def identity(release, item):
    """Verify a release targets this exact quarter and collection revision."""
    assert release['tag_name'] == item['tag'] and release['target_commitish'] == item['revision']
    assert type(release['draft']) is bool
    assert type(release['id']) is int and release['id'] > 0
    assert release['id'] == REUSE_ONLY.get(item['quarter'], release['id']), 'Unexpected existing draft ID'


def verified_asset(asset, item, public):
    """Check the exact allowed remote spelling without editing the publisher record."""
    record = item['record']
    name = expected_release_asset_name(item['tag'], record['file_name'])
    transfer.check_remote(asset, dict(record, file_name=name))
    assert type(asset['id']) is int and asset['id'] > 0
    assert type(asset['size']) is int
    if public:
        expected = PUBLIC_ROOT + item['tag'] + '/' + name
        encoded = PUBLIC_ROOT + item['tag'] + '/' + quote(name, safe='')
        assert asset['browser_download_url'] in (expected, encoded), 'Unexpected GitHub download URL'
    return {field: asset[field] for field in ASSET_FIELDS}


def asset_on_release(service, release, item):
    """Refuse foreign assets and any name other than the exact expected spelling."""
    assets = service.list_assets(release)
    filename = expected_release_asset_name(item['tag'], item['record']['file_name'])
    assert set(assets) <= {filename}, 'Unexpected asset roster; review without auto-deletion'
    return assets.get(filename)


def checkpoint(path, entry):
    """Retain the first successful remote checkpoint and refuse identity changes."""
    if path.exists():
        assert read_json(path) == entry, path.name
    else:
        write(path, entry)


def asset_checkpoint(item, release_id, asset):
    """Bind the same exact asset across draft, publication and overlay checks."""
    assert release_id == REUSE_ONLY.get(item['quarter'], release_id), 'Unexpected existing draft ID'
    result = dict(tag=item['tag'], target=item['revision'], release_id=release_id,
                  asset_id=asset['id'], digest=asset['digest'], size=asset['size'])
    if asset['name'] != item['record']['file_name']:
        result[ASSET_NAME_FIELD] = asset['name']
    return result


def draft(item, service, release):
    """Create or resume one draft; never publish from this path."""
    state = WORK / REMOTE / item['quarter']
    state.mkdir(parents=True, exist_ok=True)
    original = Path(item['original'])
    record = item['record']
    assert original.name == record['file_name']
    if release is None:
        assert item['quarter'] not in REUSE_ONLY, 'Existing verified draft is missing; no creation attempted'
        service.verify_tag(item['tag'], item['revision'], may_be_absent=True)
        attempt = state / 'create-attempt.json'
        assert not attempt.exists(), 'Draft creation attempted previously; review GitHub before retry'
        write(attempt, dict(tag=item['tag'], started_utc=datetime.now(UTC).isoformat()))
        release = service.request('POST', transfer.API_PATH + '/releases', {201}, body=dict(
            tag_name=item['tag'], target_commitish=item['revision'], name=item['tag'], draft=True,
            body='Source: Centers for Medicare & Medicaid Services. Original CMS Provider of Services iQIES CSV. CMS does not endorse SubstanceNet.'))
        assert release['draft'] is True
    identity(release, item)
    service.verify_tag(item['tag'], item['revision'], may_be_absent=release['draft'])
    asset = asset_on_release(service, release, item)
    if asset is None:
        assert item['quarter'] not in REUSE_ONLY, 'Existing verified asset is missing; no upload attempted'
        assert release['draft'] is True
        assert original.stat().st_size == record['file_bytes'] and digest(original) == record['sha256']
        attempt = state / 'upload-attempt.json'
        assert not attempt.exists(), 'Upload attempted previously; review GitHub before retry'
        write(attempt, dict(tag=item['tag'], release_id=release['id'], started_utc=datetime.now(UTC).isoformat()))
        asset = service.upload(release, original)
    observed = verified_asset(asset, item, not release['draft'])
    checkpoint(state / 'asset-identity.json', asset_checkpoint(item, release['id'], observed))
    print(item['quarter'], 'draft asset verified' if release['draft'] else 'previously public asset matched', flush=True)


def publish(item, service, release):
    """Publish a reviewed draft, then verify it using signed-out public metadata only."""
    state = WORK / REMOTE / item['quarter']
    prior = read_json(state / 'asset-identity.json')
    assert release is not None
    identity(release, item)
    service.verify_tag(item['tag'], item['revision'], may_be_absent=release['draft'])
    candidate = asset_on_release(service, release, item)
    assert candidate is not None, 'Verified asset is missing; no publication attempted'
    asset = verified_asset(candidate, item, not release['draft'])
    assert prior == asset_checkpoint(item, release['id'], asset)
    service.publish(release)
    service.verify_tag(item['tag'], item['revision'], may_be_absent=False)
    endpoint = API + item['tag']
    request = Request(endpoint, headers={'User-Agent': transfer.AGENT, 'Accept': transfer.GITHUB_ACCEPT})
    # Public metadata must be signed out, from the exact GitHub repository endpoint.
    with build_opener(transfer.NoRedirect()).open(request, timeout=transfer.TIMEOUT) as response:
        assert response.status == 200 and response.url == endpoint
        body = response.read(transfer.METADATA_LIMIT + 1)
    assert len(body) <= transfer.METADATA_LIMIT
    public = loads(body)
    identity(public, item)
    assert public['id'] == release['id'] and public['draft'] is False and len(public['assets']) == 1
    observed = verified_asset(public['assets'][0], item, True)
    assert observed['id'] == prior['asset_id']
    assert datetime.fromisoformat(public['published_at']).tzinfo is not None
    path = state / 'public.json'
    content = dict(tag=item['tag'], release_id=public['id'], target=item['revision'], endpoint=endpoint,
                   published_at=public['published_at'], asset=observed)
    if path.exists():
        old = read_json(path)
        assert all(old[key] == value for key, value in content.items()), path.name
    else:
        write(path, dict(content, checked_utc=datetime.now(UTC).isoformat()))
    print(item['quarter'], 'verified public asset', flush=True)


def prepare_overlay(items):
    """Merge public-only records with the current row and parent indexes in a private overlay."""
    source, top = verify_source_index()
    directory = ROOT / ROW_REL
    receipts = read_json(directory / REMOTE_CHECK)
    head = git('rev-parse', 'HEAD').decode().strip()
    selection = ','.join(item['quarter'] for item in items).encode()
    bundle = WORK / ('integration-' + head[:12] + '-' + hashlib.sha256(selection).hexdigest()[:12])
    assert not bundle.exists(), 'Existing bundle; verify it or archive it inside the private workspace'
    working = bundle.with_name(bundle.name + '.incomplete')
    working.mkdir()
    overlay = working / FILES
    published_sidecars = []
    for item in items:
        public = read_json(WORK / REMOTE / item['quarter'] / 'public.json')
        assert public['tag'] == item['tag'] and public['target'] == item['revision'] and public['endpoint'] == API + item['tag']
        asset = verified_asset(public['asset'], item, True)
        assert type(public['release_id']) is int and public['release_id'] > 0
        assert datetime.fromisoformat(public['published_at']).tzinfo is not None
        assert datetime.fromisoformat(public['checked_utc']).tzinfo is not None
        checkpoint_path = WORK / REMOTE / item['quarter'] / 'asset-identity.json'
        assert read_json(checkpoint_path) == asset_checkpoint(item, public['release_id'], asset)
        record = dict(item['record'])
        name = record['file_name']
        sidecar = name + '.sidecar.json'
        mapped = asset['name'] != name
        public_url = asset['browser_download_url'] if mapped else record['planned_asset_url']
        if mapped:
            record[ASSET_NAME_FIELD] = asset['name']
        record.update(publication_status='published Release asset', asset_url=public_url,
                      release_asset_id=asset['id'], release_published_utc=public['published_at'],
                      staging_path=item['staging_path'])
        if item['quarter'] == Q2:
            q2_documents = SOURCE_REL / 'iqies-q2-2025'
            record['collector'] = dict(record['collector'], path=(q2_documents / record['collector']['path']).as_posix())
            record['transfer_receipt'] = (q2_documents / record['transfer_receipt']).as_posix()
            record['collection_validation'] = (ROW_REL / DERIVED / Q2 / 'verification.json').as_posix()
        else:
            record['transfer_receipt'] = str(SOURCE_REL / BATCH_REPORT / item['quarter'] / 'transfer.json')
            record['collection_validation'] = str(SOURCE_REL / BATCH_REPORT / item['quarter'] / 'checked.json')
        catalog_path = record['catalog_evidence']
        if isinstance(catalog_path, str):
            assert (ROOT / catalog_path).is_file(), catalog_path
        external = release_external_entry(record)
        assert source['external_originals'].get(name, external) == external
        source['external_originals'][name] = external
        release_receipt = {key: public[key] for key in ('endpoint', 'checked_utc', 'release_id', 'target')}
        if asset['browser_download_url'] != public_url:
            release_receipt['observed_browser_download_url'] = asset['browser_download_url']
        release_receipt['published_at'] = public['published_at']
        normalized_asset = dict(asset, browser_download_url=public_url)
        assert receipts['assets'].get(name, normalized_asset) == normalized_asset
        assert receipts['releases'].get(item['tag'], release_receipt) == release_receipt
        receipts['assets'][name] = normalized_asset
        receipts['releases'][item['tag']] = release_receipt
        destination = overlay / ROW_REL / sidecar
        destination.parent.mkdir(parents=True, exist_ok=True)
        write(destination, record)
        if sidecar in source['files']:
            assert source['files'][sidecar] == digest(destination)
        source['files'][sidecar] = digest(destination)
        published_sidecars.append(record)
        for relative, expected in item['files'].items():
            path = Path(relative)
            assert not path.is_absolute() and '..' not in path.parts
            prepared = WORK / PREPARED / path
            assert digest(prepared) == expected
            existing = ROOT / path
            if existing.exists():
                assert digest(existing) == expected, relative
            else:
                preserve(prepared, overlay / path)
            if path.is_relative_to(ROW_REL):
                row_path = path.relative_to(ROW_REL).as_posix()
                assert source['files'].get(row_path, expected) == expected
                source['files'][row_path] = expected
    write(overlay / ROW_REL / REMOTE_CHECK, receipts)
    source['files'][REMOTE_CHECK] = digest(overlay / ROW_REL / REMOTE_CHECK)
    write(overlay / ROW_REL / MANIFEST, source)
    top['files'].update({f'{ROW}/{name}': value for name, value in source['files'].items()})
    top['files'][f'{ROW}/{MANIFEST}'] = digest(overlay / ROW_REL / MANIFEST)
    write(overlay / ROW_REL.parent / MANIFEST, top)
    checks = (ROW_REL.parent / MANIFEST, ROW_REL / MANIFEST, ROW_REL / REMOTE_CHECK)
    for record in published_sidecars:
        verify_release_original(record, source, overlay / ROW_REL)
        for name in (record['collector']['path'], record['transfer_receipt'], record['collection_validation']):
            assert (overlay / name).is_file() or (ROOT / name).is_file(), name
    entries = {}
    for path in sorted(overlay.rglob('*')):
        if not path.is_file():
            continue
        relative = path.relative_to(overlay)
        existing = ROOT / relative
        assert not existing.exists() or relative in checks or digest(existing) == digest(path), str(relative)
        entries[relative.as_posix()] = {'before': digest(existing) if existing.exists() else None, 'after': digest(path)}
    assert git('rev-parse', 'HEAD').decode().strip() == head, 'Repository advanced during overlay preparation'
    assert top['files'][f'{ROW}/{MANIFEST}'] == entries[(ROW_REL / MANIFEST).as_posix()]['after']
    write(working / INTEGRATION, dict(base=head, quarters=[item['quarter'] for item in items], files=entries))
    working.rename(bundle)
    print('Integration bundle', bundle, 'prepared against', head, flush=True)


def main():
    """Keep local verification, draft upload, publication and overlay generation separate."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('preflight', 'draft', 'public', 'overlay'))
    parser.add_argument('--quarter', choices=QUARTERS, action='append')
    parser.add_argument('--execute-remote', action='store_true', help='Coordinator only: permit GitHub mutations')
    options = parser.parse_args()
    if options.execute_remote != (options.mode in ('draft', 'public')):
        parser.error('--execute-remote is required for draft/public and forbidden for local modes')
    assert __debug__ and Path.cwd().resolve() == WORK and not WORK.is_relative_to(ROOT)
    assert digest(Path(release_original.__file__)) == VERIFIER_SHA256, 'Review changed Release verifier'
    with (WORK / '.publication.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if options.mode == 'preflight':
            assert options.quarter is None
            preflight()
            return
        saved = read_json(WORK / PLAN)
        assert saved['base'] == BASE and tuple(item['quarter'] for item in saved['items']) == QUARTERS
        items = [item for item in saved['items'] if options.quarter is None or item['quarter'] in options.quarter]
        for item in items:
            assert digest(Path(item['receipt'])) == item['receipt_sha256']
            assert read_json(Path(item['receipt'])) == item['record']
        if options.mode == 'overlay':
            prepare_overlay(items)
            return
        # Check that the prepared snapshot is still safe to release against this checkout.
        git('merge-base', '--is-ancestor', BASE, 'HEAD')
        assert not git('diff', '--name-only', BASE, '--', *DEPENDENCIES, *Q032_EVIDENCE)
        # Enumerate releases once per invocation. Stop on the first conflict or transport error.
        service = transfer.ReleaseService()
        wanted = {item['tag'] for item in items}
        releases = {}
        for release in service.pages(transfer.API_PATH + '/releases'):
            if release['tag_name'] in wanted:
                assert release['tag_name'] not in releases
                releases[release['tag_name']] = release
        operation = draft if options.mode == 'draft' else publish
        for item in items:
            operation(item, service, releases.get(item['tag']))


if __name__ == '__main__':
    main()
