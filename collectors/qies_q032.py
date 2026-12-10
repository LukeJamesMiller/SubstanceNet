"""Prepare checked CMS QIES quarters and build a private Q-032 registration overlay."""
import argparse
import fcntl
import hashlib
import mmap
from pathlib import Path
import re
import sys
from datetime import UTC, datetime
from json import dumps, loads
from urllib.request import Request, build_opener

# Never create bytecode in the repository being used as evidence.
sys.dont_write_bytecode = True

import iqies_q032 as release
from parse_row29 import BYTE_LIMIT, GIT_LIMIT, digest, read_json, screen
from release_original import PUBLIC_ROOT, REMOTE_CHECK, release_external_entry, verify_release_original
import stage_qies
from verify_iqies_overlay import verify as verify_overlay

BASE = 'e022b6e0ab32853bca28c0cdae2378d4b5493c1e'
ROOT, WORK, ROW_REL, SOURCE_REL = release.ROOT, release.WORK, release.ROW_REL, release.SOURCE_REL
SNAPSHOT = release.SNAPSHOT
ROW = release.ROW
EVIDENCE_DIR = SOURCE_REL / 'qies-q032'
DERIVED_DIR = ROW_REL / 'address-tables' / 'qies'
STAGING_DIR = Path(SNAPSHOT) / 'provider-of-services' / 'qies'
MANIFEST = 'manifest.json'
PLAN = 'qies-release-plan.json'
PREPARED = 'qies-prepared'
EVIDENCE_SCOPE = (*release.DEPENDENCIES, *release.Q032_EVIDENCE, 'collectors/iqies_q032.py',
                  'collectors/verify_iqies_overlay.py', 'collectors/release_original.py',
                  'access_test/row_16/evidence', 'access_test/row_29')
INITIAL_TRANSFER = ('2024-10-01', '25cbd95b347dfc92130d4a4a3bc7c79dc7bbd8fbd1a16fc294029f22e7bfcb09',
                    '6ec171239138369f5330d770b0bf2b6c846139b9ebe4baf39a7fcdfa07bf35f6')
SAFE_NAME = r'[A-Za-z0-9_][A-Za-z0-9._-]*\.csv'
SHA256 = r'[a-f0-9]{64}'
MAX_BATCH = 4
RELEASE_NOTICE = ('Source: Centers for Medicare & Medicaid Services. Original CMS Provider of Services '
                  'QIES hospital and non-hospital facility CSV. CMS does not endorse SubstanceNet.')
SOURCE_KEYS = ('file_name', 'file_bytes', 'sha256', 'source_address', 'release', 'coverage_start',
               'coverage_end', 'cms_catalog_title', 'retrieved_utc')
TRANSFER_KEYS = ('source_address', 'file_bytes', 'sha256', 'retrieved_utc', 'request')
TERMS = ('terms_file', 'catalog_evidence', 'cms_size_evidence')


def dependency_check():
    """Allow unrelated checkout advances but stop on changed collection/release evidence."""
    release.git('merge-base', '--is-ancestor', BASE, 'HEAD')
    assert not release.git('diff', '--name-only', BASE, '--', *EVIDENCE_SCOPE), 'Review changed QIES dependencies'
    assert not release.git('diff', '--cached', '--name-only', BASE, '--', *EVIDENCE_SCOPE)


def check_target(target):
    """Keep the Release tag target distinct from private execution provenance."""
    assert re.fullmatch('[a-f0-9]{40}', target)
    release.git('merge-base', '--is-ancestor', target, 'origin/main')


def safe_relative(value):
    """Refuse absolute, non-canonical and traversing overlay paths."""
    path = Path(value)
    assert not path.is_absolute() and '..' not in path.parts and value == path.as_posix() and path.parts
    return path


def write_private(path, value):
    """Screen generated receipts and write through the atomic private checkpoint helper."""
    path.parent.mkdir(parents=True, exist_ok=True)
    assert path.resolve() == path and path.is_relative_to(WORK)
    payload = (dumps(value, indent=2, sort_keys=True) + '\n').encode()
    screen(payload)
    temporary = path.with_name(path.name + '.tmp')
    with temporary.open('xb') as stream:
        stream.write(payload)
    temporary.replace(path)


def keep(source, destination, files):
    """Preserve a screened evidence artifact and inventory its exact destination bytes."""
    relative = safe_relative(destination.as_posix())
    target = WORK / PREPARED / relative
    assert source.is_file() and not source.is_symlink()
    assert target.resolve() == target
    release.screen_path(source)
    release.preserve(source, target)
    files[relative.as_posix()] = digest(target)


def verify_program(program, available):
    """Bind a historical parser invocation to its hashed program and repository base."""
    assert program['path'] == 'stage_qies.py' and re.fullmatch(SHA256, program['sha256'])
    assert program['parser_path'] == 'collectors/parse_row29.py'
    revision = program['repository_base_commit']
    assert re.fullmatch('[a-f0-9]{40}', revision)
    release.git('merge-base', '--is-ancestor', revision, 'HEAD')
    committed = release.git('show', f"{revision}:{program['parser_path']}")
    assert hashlib.sha256(committed).hexdigest() == program['parser_sha256'] == digest(ROOT / program['parser_path'])
    return available.get(program['sha256'])


def check_derived(directory, checked, record, sidecar):
    """Validate the saved reconstruction receipt and check each compressed part's identity."""
    manifest_path = directory / MANIFEST
    manifest = read_json(manifest_path)
    assert manifest['family'] == 'qies' and digest(manifest_path) == checked['derived_manifest_sha256']
    assert {key: manifest['source'][key] for key in SOURCE_KEYS} == {key: record[key] for key in SOURCE_KEYS}
    assert digest(sidecar) == manifest['source']['sidecar_sha256']
    assert checked['encoding'] == record['source_encoding']
    assert checked['encoding']['source_decoder'] in ('utf-8-sig', 'latin-1')
    assert all(manifest['source'][key] == value for key, value in checked['encoding'].items())
    assert checked['records'] == manifest['records'] == record['csv_profile']['records'] > 0
    assert manifest['fields'] == record['csv_profile']['fields'] and len(manifest['fields']) == checked['fields']
    assert checked['cells'] == manifest['cells'] == checked['records'] * checked['fields']
    assert checked['source_sha256'] == record['sha256'] and checked['original_bytes'] == record['file_bytes']
    assert all(checked[key] == record[key] for key in ('coverage_start', 'coverage_end'))
    assert checked['canonical_csv_sha256'] == manifest['canonical_csv_sha256']
    parts = manifest['parts']
    assert len(parts) == checked['parts'] > 0
    end_record = 0
    sizes = []
    names = {MANIFEST}
    for index, part in enumerate(parts, 1):
        name = f'part-{index:03d}.csv.gz'
        assert part['file'] == name and 0 < part['csv_bytes'] <= BYTE_LIMIT
        assert 0 < part['bytes'] < GIT_LIMIT
        assert part['first_source_record'] == end_record + 1 and part['rows'] > 0
        end_record += part['rows']
        assert part['last_source_record'] == end_record
        path = directory / name
        assert path.stat().st_size == part['bytes'] and digest(path) == part['sha256']
        sizes.append(part['bytes'])
        names.add(name)
    assert end_record == checked['records'] and sum(sizes) == checked['part_bytes'] and max(sizes) == checked['max_part_bytes']
    assert {path.name for path in directory.iterdir()} == names
    return manifest['source']['reconstruction_program'], sorted(names)


def prepare_quarter(handoff, row, terms, quarter, target):
    """Bind saved CMS evidence, transfer bytes and checked output to one Release plan item."""
    directory = handoff / stage_qies.OUTPUT / quarter
    assert directory.resolve(strict=True) == directory
    receipt = directory / f'qies-{quarter}.json'
    transfer_path = directory / 'transfer.json'
    checked_path = directory / 'checked.json'
    record = read_json(receipt)
    checked = read_json(checked_path)
    collected = read_json(transfer_path)
    name = record['file_name']
    assert re.fullmatch(SAFE_NAME, name), 'Unreviewed GitHub asset spelling'
    tag = f'{SNAPSHOT}-pos-qies-{quarter}'
    assert record['planned_asset_url'] == PUBLIC_ROOT + tag + '/' + name
    assert (record['source_row'], record['snapshot'], record['release'], record['publication_status']) == (
        29, SNAPSHOT, f'qies {quarter}', 'staged only')
    expected = (row['file_name'], row['csv_url'], row['observation_interval'], row['catalog_title'],
                row['resource_label'] or None, row['receipt'] or None)
    observed = (name, record['source_address'], f"{record['coverage_start']}/{record['coverage_end']}",
                record['cms_catalog_title'], record['cms_resource_title'], record['cms_size_evidence'])
    assert observed == expected and record['terms_file'] == terms
    assert record['catalog_evidence'] == stage_qies.INVENTORY.relative_to(ROOT).as_posix()
    size = record['file_bytes']
    assert type(size) is int and 0 < size < release.transfer.ASSET_LIMIT
    assert collected['http_status'] == 200 and all(collected[key] == record[key] for key in TRANSFER_KEYS)
    assert collected['content_length'] in (None, size)
    assert not row['advertised_bytes'] or size == int(row['advertised_bytes'])
    assert datetime.fromisoformat(record['retrieved_utc']).tzinfo is not None
    original = directory / name
    assert not original.is_symlink() and original.stat().st_size == size and digest(original) == record['sha256']
    with original.open('rb') as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as payload:
        screen(payload)
    sidecar = directory / (name + '.sidecar.json')
    assert {key: value for key, value in record.items() if key not in ('csv_profile', 'source_encoding')} == read_json(sidecar)
    derived = directory / 'derived'
    assert not derived.is_symlink()
    reconstruction, names = check_derived(derived, checked, record, sidecar)
    # Preserve the exact stage program when available, not the release adapter as collector.
    # Repository-run batches do not carry a separate private script copy.
    tracked_program = ROOT / 'collectors/stage_qies.py'
    available = {digest(tracked_program): tracked_program}
    for path in sorted(handoff.glob('stage_qies*.py')):
        assert path.is_file() and not path.is_symlink()
        available[digest(path)] = path
    reconstruction_script = verify_program(reconstruction, available)
    assert reconstruction_script is not None, 'Missing exact reconstruction program'
    source_script = verify_program(record['collector'], available)
    if source_script is None:
        assert (quarter, record['sha256'], record['collector']['sha256']) == INITIAL_TRANSFER, 'Missing transfer program; review provenance'
    files = {}
    programs = {}
    for role, provenance, script in (('reconstruction', reconstruction, reconstruction_script),
                                     ('transfer', record['collector'], source_script)):
        destination = None
        if script is not None:
            destination = EVIDENCE_DIR / 'programs' / f"stage_qies-{provenance['sha256']}.py"
            keep(script, destination, files)
        programs[role] = dict(executed=provenance, archived_path=str(destination) if destination else None)
    evidence = EVIDENCE_DIR / quarter
    for path in (transfer_path, checked_path, sidecar):
        keep(path, evidence / path.name, files)
    keep(receipt, SOURCE_REL / SNAPSHOT / receipt.name, files)
    for part in names:
        keep(derived / part, DERIVED_DIR / quarter / part, files)
    return dict(quarter=quarter, tag=tag, revision=target, original=str(original), record=record,
                staging_path=(STAGING_DIR / quarter / name).as_posix(), files=files, programs=programs,
                checked=checked)


def check_pending(items, source):
    """Refuse collisions and late registrations before mutating a Release or preparing an overlay."""
    public_urls = {entry['source_address'] for entry in source['external_originals'].values()}
    names = set()
    for item in items:
        record = item['record']
        name = record['file_name']
        assert name not in names and name not in source['external_originals'] and record['source_address'] not in public_urls
        names.add(name)
        assert not (ROOT / ROW_REL / (name + '.sidecar.json')).exists()
        assert not (ROOT / DERIVED_DIR / item['quarter']).exists()
        for value, checksum in item['files'].items():
            relative = safe_relative(value)
            existing = ROOT / relative
            assert existing.resolve() == existing
            if existing.exists():
                assert relative.parent == EVIDENCE_DIR / 'programs' and digest(existing) == checksum


def prepare(handoff, quarters, target):
    """Prepare a bounded batch from existing artifacts, without downloads or reparsing cells."""
    assert handoff.is_dir() and not handoff.is_relative_to(ROOT)
    check_target(target)
    source, _ = release.verify_source_index()
    stage_qies.import_helpers()
    terms, candidates, _ = stage_qies.plan()
    assert set(quarters) <= candidates.keys(), 'Selected quarter absent from the unambiguous pending queue'
    items = [prepare_quarter(handoff, candidates[quarter], terms, quarter, target) for quarter in quarters]
    check_pending(items, source)
    plan = dict(qualification='local; staged only; no publish or new CMS transfer', base=BASE,
                prepared_against=release.git('rev-parse', 'HEAD').decode().strip(), items=items)
    if (WORK / PLAN).exists():
        prior = read_json(WORK / PLAN)
        assert prior['items'] == items and prior['base'] == BASE, 'Use a new private workspace for a changed batch'
    else:
        write_private(WORK / PLAN, plan)
    for item in items:
        checked = item['checked']
        print(item['quarter'], checked['original_bytes'], checked['records'], checked['cells'], checked['parts'], flush=True)


def load_items(quarters):
    """Check the saved plan and exact prepared payloads for explicitly selected jobs."""
    plan = read_json(WORK / PLAN)
    assert plan['base'] == BASE
    inventory = {item['quarter']: item for item in plan['items']}
    assert len(inventory) == len(plan['items']) and set(quarters) <= inventory.keys()
    items = [inventory[quarter] for quarter in quarters]
    for item in items:
        check_target(item['revision'])
        assert item['tag'] == f"{SNAPSHOT}-pos-qies-{item['quarter']}"
        for name, checksum in item['files'].items():
            path = WORK / PREPARED / safe_relative(name)
            assert path.resolve() == path and digest(path) == checksum, name
        name = f"qies-{item['quarter']}.json"
        assert read_json(WORK / PREPARED / SOURCE_REL / SNAPSHOT / name) == item['record']
    return items


def remote_state(item):
    """Keep resumable release state in a distinct private namespace."""
    directory = WORK / 'qies-remote' / item['quarter']
    assert directory.resolve() == directory
    for path in directory.glob('*.json'):
        assert path.resolve() == path
    return directory


def check_identity(candidate, item):
    """Reject a tag, target, or identifier mismatch before resuming a release."""
    assert candidate['tag_name'] == item['tag'] and candidate['target_commitish'] == item['revision']
    assert type(candidate['draft']) is bool and type(candidate['id']) is int and candidate['id'] > 0


def identity_receipt(item, release_id, asset):
    """Bind one QIES asset to its release across checkpoints."""
    return dict(tag=item['tag'], target=item['revision'], release_id=release_id, asset_id=asset['id'],
                digest=asset['digest'], size=asset['size'])


def draft_release(item, service, candidate):
    """Create or resume only a QIES draft and stop on ambiguous prior attempts."""
    state = remote_state(item)
    transfer = release.transfer
    if candidate is None:
        service.verify_tag(item['tag'], item['revision'], may_be_absent=True)
        attempt = state / 'create-attempt.json'
        assert not attempt.exists(), 'Review earlier draft attempt before retrying'
        write_private(attempt, dict(tag=item['tag'], started_utc=datetime.now(UTC).isoformat()))
        candidate = service.request('POST', transfer.API_PATH + '/releases', {201}, body=dict(
            tag_name=item['tag'], target_commitish=item['revision'], name=item['tag'], draft=True,
            body=RELEASE_NOTICE))
        assert candidate['draft'] is True
    check_identity(candidate, item)
    service.verify_tag(item['tag'], item['revision'], may_be_absent=candidate['draft'])
    asset = release.asset_on_release(service, candidate, item)
    if asset is None:
        original = Path(item['original'])
        record = item['record']
        assert candidate['draft'] and original.name == record['file_name'] and original.resolve() == original
        assert original.stat().st_size == record['file_bytes'] and digest(original) == record['sha256']
        attempt = state / 'upload-attempt.json'
        assert not attempt.exists(), 'Review earlier upload attempt before retrying'
        write_private(attempt, dict(tag=item['tag'], release_id=candidate['id'], started_utc=datetime.now(UTC).isoformat()))
        asset = service.upload(candidate, original)
    observed = release.verified_asset(asset, item, not candidate['draft'])
    checkpoint = state / 'asset-identity.json'
    identity = identity_receipt(item, candidate['id'], observed)
    if checkpoint.exists():
        assert read_json(checkpoint) == identity
    else:
        write_private(checkpoint, identity)
    print(item['quarter'], 'remote asset identity verified', flush=True)


def read_signed_out(endpoint):
    """Read signed-out metadata from the exact public API address, without redirects."""
    transfer = release.transfer
    request = Request(endpoint, headers={'User-Agent': transfer.AGENT, 'Accept': transfer.GITHUB_ACCEPT})
    with build_opener(transfer.NoRedirect()).open(request, timeout=transfer.TIMEOUT) as response:
        assert response.status == 200 and response.url == endpoint
        body = response.read(transfer.METADATA_LIMIT + 1)
    assert len(body) <= transfer.METADATA_LIMIT
    screen(body)
    return loads(body)


def publish_release(item, service, candidate):
    """Publish only a previously checked asset and checkpoint its signed-out identity."""
    state = remote_state(item)
    prior = read_json(state / 'asset-identity.json')
    assert candidate is not None
    check_identity(candidate, item)
    service.verify_tag(item['tag'], item['revision'], may_be_absent=candidate['draft'])
    asset = release.asset_on_release(service, candidate, item)
    assert asset is not None
    observed = release.verified_asset(asset, item, not candidate['draft'])
    assert prior == identity_receipt(item, candidate['id'], observed)
    attempt = state / 'publish-attempt.json'
    if candidate['draft']:
        assert not attempt.exists(), 'Review earlier publication attempt before retrying'
        write_private(attempt, dict(tag=item['tag'], release_id=candidate['id'], started_utc=datetime.now(UTC).isoformat()))
        service.publish(candidate)
    service.verify_tag(item['tag'], item['revision'], may_be_absent=False)
    endpoint = release.API + item['tag']
    public = read_signed_out(endpoint)
    check_identity(public, item)
    assert public['id'] == prior['release_id'] and not public['draft'] and len(public['assets']) == 1
    observed = release.verified_asset(public['assets'][0], item, True)
    assert prior == identity_receipt(item, public['id'], observed)
    assert datetime.fromisoformat(public['published_at']).tzinfo is not None
    receipt = dict(tag=item['tag'], release_id=public['id'], target=item['revision'], endpoint=endpoint,
                   published_at=public['published_at'], asset=observed)
    checkpoint = state / 'public.json'
    if checkpoint.exists():
        saved = read_json(checkpoint)
        assert all(saved[key] == value for key, value in receipt.items())
    else:
        write_private(checkpoint, dict(receipt, checked_utc=datetime.now(UTC).isoformat()))
    print(item['quarter'], 'signed-out asset identity verified', flush=True)


def remote_batch(mode, items):
    """Delegate exact draft/checkpoint or publication operations to reviewed Q-032 helpers."""
    source, _ = release.verify_source_index()
    check_pending(items, source)
    service = release.transfer.ReleaseService()
    wanted = {item['tag'] for item in items}
    releases = {}
    for candidate in service.pages(release.transfer.API_PATH + '/releases'):
        if candidate['tag_name'] in wanted:
            assert candidate['tag_name'] not in releases
            releases[candidate['tag_name']] = candidate
    operation = draft_release if mode == 'draft' else publish_release
    for item in items:
        operation(item, service, releases.get(item['tag']))


def public_record(item):
    """Require matching signed-out and earlier asset-identity receipts for this Release."""
    directory = remote_state(item)
    public = read_json(directory / 'public.json')
    assert (public['tag'], public['target'], public['endpoint']) == (item['tag'], item['revision'], release.API + item['tag'])
    assert type(public['release_id']) is int and public['release_id'] > 0
    assert all(datetime.fromisoformat(public[key]).tzinfo is not None for key in ('published_at', 'checked_utc'))
    asset = release.verified_asset(public['asset'], item, True)
    assert public['asset'] == asset and asset['browser_download_url'] == item['record']['planned_asset_url']
    assert read_json(directory / 'asset-identity.json') == identity_receipt(item, public['release_id'], asset)
    return public, asset


def overlay(items, bundle):
    """Prepare fresh row and snapshot indexes without modifying the checkout."""
    head = release.git('rev-parse', 'HEAD').decode().strip()
    source, top = release.verify_source_index()
    check_pending(items, source)
    receipts = read_json(ROOT / ROW_REL / REMOTE_CHECK)
    assert not bundle.exists() and bundle.parent == WORK and bundle.resolve() == bundle
    incomplete = bundle.with_name(bundle.name + '.incomplete')
    incomplete.mkdir()
    output = incomplete / release.FILES
    originals = []
    for item in items:
        public, asset = public_record(item)
        record = dict(item['record'])
        quarter = item['quarter']
        name = record['file_name']
        evidence = EVIDENCE_DIR / quarter
        sidecar = name + '.sidecar.json'
        record.update(publication_status='published Release asset', asset_url=asset['browser_download_url'],
                      release_asset_id=asset['id'], release_published_utc=public['published_at'],
                      release_target_commit=item['revision'], staging_path=item['staging_path'],
                      transfer_receipt=str(evidence / 'transfer.json'), collection_validation=str(evidence / 'checked.json'),
                      original_transfer_sidecar=str(evidence / sidecar),
                      program_provenance=item['programs'])
        assert item['tag'] not in receipts['releases'] and name not in receipts['assets']
        receipts['releases'][item['tag']] = {key: public[key] for key in ('endpoint', 'checked_utc', 'release_id', 'target', 'published_at')}
        receipts['assets'][name] = asset
        source['external_originals'][name] = release_external_entry(record)
        write_private(output / ROW_REL / sidecar, record)
        source['files'][sidecar] = digest(output / ROW_REL / sidecar)
        originals.append(record)
        for value, checksum in item['files'].items():
            path = safe_relative(value)
            if not (ROOT / path).exists():
                release.preserve(WORK / PREPARED / path, output / path)
            if path.is_relative_to(ROW_REL):
                source['files'][path.relative_to(ROW_REL).as_posix()] = checksum
    write_private(output / ROW_REL / REMOTE_CHECK, receipts)
    source['files'][REMOTE_CHECK] = digest(output / ROW_REL / REMOTE_CHECK)
    write_private(output / ROW_REL / MANIFEST, source)
    top['files'].update({f'{ROW}/{name}': checksum for name, checksum in source['files'].items()})
    top['files'][f'{ROW}/{MANIFEST}'] = digest(output / ROW_REL / MANIFEST)
    write_private(output / ROW_REL.parent / MANIFEST, top)
    for record in originals:
        verify_release_original(record, source, output / ROW_REL)
        for key in (*TERMS[1:], 'transfer_receipt', 'collection_validation', 'original_transfer_sidecar'):
            if record[key] is not None:
                relative = safe_relative(record[key])
                assert (output / relative).is_file() or (ROOT / relative).is_file(), key
    entries = {}
    for path in sorted(output.rglob('*')):
        if path.is_file():
            relative = path.relative_to(output)
            target = ROOT / relative
            assert target.resolve() == target
            entries[relative.as_posix()] = dict(before=digest(target) if target.is_file() else None, after=digest(path))
    write_private(incomplete / release.INTEGRATION, dict(base=head, quarters=[item['quarter'] for item in items], files=entries))
    verify_overlay(incomplete, False)
    incomplete.rename(bundle)
    print(bundle, flush=True)


def main():
    """Require explicit finite selections and separate flags for coordinator-only mutations."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('prepare', 'draft', 'public', 'overlay'))
    parser.add_argument('--quarter', action='append', required=True)
    parser.add_argument('--handoff', type=Path)
    parser.add_argument('--release-target')
    parser.add_argument('--bundle', type=Path)
    parser.add_argument('--execute-remote', action='store_true')
    options = parser.parse_args()
    assert __debug__ and WORK != Path.home() and not WORK.is_relative_to(ROOT)
    assert not WORK.is_relative_to(release.STAGING.resolve())
    quarters = sorted(set(options.quarter))
    assert 0 < len(quarters) == len(options.quarter) <= MAX_BATCH
    assert all(re.fullmatch(stage_qies.QUARTER_PATTERN, quarter) for quarter in quarters)
    assert options.execute_remote == (options.mode in ('draft', 'public'))
    assert (options.handoff is not None) == (options.release_target is not None) == (options.mode == 'prepare')
    assert (options.bundle is not None) == (options.mode == 'overlay')
    lock_path = WORK / '.qies-publication.lock'
    assert lock_path.resolve() == lock_path
    with lock_path.open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        dependency_check()
        if options.mode == 'prepare':
            prepare(options.handoff.resolve(strict=True), quarters, options.release_target)
        elif options.mode == 'overlay':
            overlay(load_items(quarters), options.bundle.absolute())
        else:
            remote_batch(options.mode, load_items(quarters))


if __name__ == '__main__':
    main()
