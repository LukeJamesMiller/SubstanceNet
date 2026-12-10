"""Stage and reconstruct dated CMS QIES originals in a private workspace."""
import argparse
import codecs
from collections import Counter
import csv
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
import json
import mmap
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.parse import unquote, urlsplit
from urllib.request import Request, build_opener

CATALOG_NAME = 'legacy-catalog.txt'
TITLE = 'Provider of Services File - Quality Improvement and Evaluation System'
SNAPSHOT = 'first-2025-12'
SNAPSHOT_MANIFEST = Path('snapshots') / SNAPSHOT / 'row_29/manifest.json'
FAMILY = 'qies'
OUTPUT = 'cms-qies'
PROGRAM = 'stage_qies.py'
HOLD = {'2025-01-01': 'CMS label and filename conflict', '2025-07-01': 'previous HTTP 429; no retry authorized for this task'}
HOLD_FILENAMES = {'pqwb.posq.clia.data.mar25.csv', 'hospital_and_other.data.q3_2025.csv'}
DISK_RESERVE = 5_000_000_000
SIZE_CEILING = 2 * 1024 ** 3
CHUNK = 1024 ** 2
READ_TIMEOUT = 60  # Network inactivity, not a total transfer deadline.
COOLDOWN_SECONDS = 300
RELEASE_TEMPLATE = '{root}{snapshot}-pos-{family}-{quarter}/{name}'
QUARTER_PATTERN = r'\d{4}-(01|04|07|10)-01'
UTF8_SOURCE = 'utf-8-sig'
BYTE_MAPPING = 'latin-1'


def write_json(path, value):
    """Write a screened private receipt and replace the earlier checkpoint atomically."""
    data = (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()
    screen(data)
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_bytes(data)
    temporary.replace(path)


def now():
    """Return an offset-bearing UTC timestamp for transfer provenance."""
    return datetime.now(UTC).isoformat()


def plan():
    """Match unique direct URLs and observation intervals to the verified public CMS catalog."""
    terms = notices()
    catalog = entry((EVIDENCE / CATALOG_NAME).read_bytes(), TITLE)
    assert (catalog['accessLevel'], catalog['accessRights'], catalog['license']) == (
        'public', 'Open', 'https://www.usa.gov/government-works')
    registered = json.loads((ROOT / SNAPSHOT_MANIFEST).read_bytes())['external_originals']
    registered_urls = {item['source_address'] for item in registered.values()}
    candidates = {}
    excluded = {}
    count = 0
    with INVENTORY.open(newline='') as stream:
        for row in csv.DictReader(stream):
            if (row['family'], row['scope']) != (FAMILY, 'in-period observation'):
                continue
            count += 1
            quarter = row['quarter_start']
            assert re.fullmatch(QUARTER_PATTERN, quarter) and quarter not in candidates and quarter not in excluded
            address = row['csv_url']
            distribution, = [item for item in catalog['distribution'] if item.get('downloadURL') == address]
            assert (distribution['format'], distribution['temporal'], distribution['resourcesAPI']) == (
                'CSV', row['observation_interval'], row['resources_url'])
            assert distribution['temporal'].split('/')[0] == quarter
            if quarter in HOLD:
                excluded[quarter] = HOLD[quarter]
                continue
            parsed_url = urlsplit(address)
            name = unquote(Path(parsed_url.path).name)
            assert (parsed_url.scheme, parsed_url.netloc, parsed_url.query, parsed_url.fragment) == (
                'https', 'data.cms.gov', '', '')
            assert name == Path(name).name and name.lower().endswith('.csv') and name.lower() not in HOLD_FILENAMES
            if (REPORTS / SNAPSHOT / f'{FAMILY}-{quarter}.json').exists() or address in registered_urls or name in registered:
                excluded[quarter] = 'already registered or recorded in the checkout'
                continue
            if row['receipt']:
                metadata = ROOT / row['receipt']
                receipt = json.loads(metadata.read_bytes())
                body = metadata.parent / receipt['saved_body']
                assert receipt['url'] == row['resources_url'] and receipt['status'] == 200
                assert digest(body) == receipt['sha256'] and body.stat().st_size == receipt['bytes']
                resource, = [item for item in json.loads(body.read_bytes())['data'] if item.get('downloadURL') == address]
                assert resource['name'] == row['resource_label'] and resource['fileSize'] == int(row['advertised_bytes'])
            else:
                assert not row['advertised_bytes'] and not row['resource_label']
            candidates[quarter] = dict(row, file_name=name, catalog_title=distribution['title'])
    assert count == 30 and len({item['csv_url'] for item in candidates.values()}) == len(candidates)
    return terms, candidates, excluded


def guard_transfer(source, quarter, workspace, prior_scope):
    """Honor known cooldowns and refuse to duplicate an earlier private or shared attempt."""
    shared = STAGING / SNAPSHOT / 'provider-of-services'
    cooldown = shared / 'retry-after.txt'
    assert not cooldown.exists() or float(cooldown.read_text()) <= time.time(), 'Shared CMS cooldown active'
    assert not any((shared / FAMILY / quarter).glob('*')), 'Shared staging already has evidence for this QIES quarter'
    if prior_scope is None:
        return
    for pattern in ('*/*/cms-qies/*/transfer.json', '*/*/cms-iqies/*/transfer.json'):
        for path in prior_scope.glob(pattern):
            record = json.loads(path.read_bytes())
            assert record.get('cooldown_until_epoch', 0) <= time.time(), 'Private CMS cooldown active'
            if not path.is_relative_to(workspace):
                assert record.get('source_address') != source, 'Review or import prior private transfer; no duplicate request'


def transfer(client, row, destination, original, sidecar, terms, provenance):
    """Stream one whole permitted response, preserve interruptions, and record actual bytes and hashes."""
    address = row['csv_url']
    attempt = destination / 'transfer.json'
    partial = original.with_name(original.name + '.partial')
    assert not attempt.exists() and not partial.exists(), 'Prior request needs review; do not retry automatically'
    assert client.rules.can_fetch(USER_AGENT, address), 'Saved robots rules do not allow this URL'
    advertised = int(row['advertised_bytes']) if row['advertised_bytes'] else None
    assert shutil.disk_usage(destination).free > DISK_RESERVE + (advertised or SIZE_CEILING) * 3
    time.sleep(max(0, DELAY - (time.monotonic() - client.last)))
    client.last = time.monotonic()
    request = {'source_address': address, 'started_utc': now(), 'request': 'GET; no query'}
    write_json(attempt, request)
    print(f"GET {row['quarter_start']} {original.name}", flush=True)
    try:
        opener = build_opener(DirectOnly())
        with opener.open(Request(address, headers={'User-Agent': USER_AGENT}), timeout=READ_TIMEOUT) as response:
            request['http_status'] = response.status
            assert response.status == 200 and response.geturl() == address
            length = response.headers.get('Content-Length')
            length = int(length) if length else None
            request['content_length'] = length
            request['content_type'] = response.headers.get('Content-Type')
            assert response.headers.get('Content-Encoding', 'identity').lower() == 'identity'
            if length is not None:
                assert 0 < length <= SIZE_CEILING and (advertised is None or length == advertised)
            with partial.open('xb') as stream:
                written = 0
                while chunk := response.read(CHUNK):
                    written += len(chunk)
                    assert written <= SIZE_CEILING
                    stream.write(chunk)
            assert written and (length is None or written == length) and (advertised is None or written == advertised)
        with partial.open('rb') as stream:
            assert not stream.read(CHUNK).lstrip(b'\xef\xbb\xbf \t\r\n').startswith(b'<'), 'Unexpected HTML payload'
            with mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as payload:
                screen(payload)
        retrieved = now()
        source_hash = digest(partial)
        first, last = row['observation_interval'].split('/')
        receipt = dict(source_row=29, source_name=SOURCE, source_address=address, request=request['request'],
                       retrieved_utc=retrieved, file_name=original.name, file_bytes=written, sha256=source_hash,
                       release=f'{FAMILY} {first}', status_in_source='not stated', terms_file=terms,
                       native_geography='provider address with native geography fields', native_time_step='quarterly extract',
                       coverage_start=first, coverage_end=last, snapshot=SNAPSHOT, collector=provenance,
                       manual_steps='none', publication_status='staged only',
                       planned_asset_url=RELEASE_TEMPLATE.format(root=RELEASE_ROOT, snapshot=SNAPSHOT,
                                                                family=FAMILY, quarter=first, name=original.name),
                       cms_catalog_title=row['catalog_title'], cms_resource_title=row['resource_label'] or None,
                       catalog_evidence=str(INVENTORY.relative_to(ROOT)), cms_size_evidence=row['receipt'] or None,
                       notes='Source: Centers for Medicare & Medicaid Services. No endorsement implied. Catalog intervals label extracts, not facility operation dates.')
        partial.replace(original)
        write_json(sidecar, receipt)
        write_json(attempt, dict(request, retrieved_utc=retrieved, file_bytes=written, sha256=source_hash))
    except HTTPError as error:
        request['http_status'] = error.code
        if error.code == 429:
            header = error.headers.get('Retry-After')
            deadline = time.time() + COOLDOWN_SECONDS
            if header:
                publisher_deadline = time.time() + int(header) if header.isdigit() else parsedate_to_datetime(header).timestamp()
                deadline = max(deadline, publisher_deadline)
            request.update(retry_after=header, cooldown_until_epoch=deadline)
        write_json(attempt, dict(request, failed_utc=now(), error_type=type(error).__name__))
        raise
    except Exception as error:
        retained = partial.stat().st_size if partial.exists() else 0
        write_json(attempt, dict(request, failed_utc=now(), error_type=type(error).__name__, partial_bytes=retained))
        raise
    return receipt


def source_encoding(original):
    """Choose a strict decoder; log the reversible byte mapping when CMS supplies non-UTF-8."""
    decoder = codecs.getincrementaldecoder(UTF8_SOURCE)(errors='surrogateescape')
    invalid = Counter()
    valid_non_ascii = 0
    with original.open('rb') as stream:
        bom = stream.read(3) == codecs.BOM_UTF8
        stream.seek(0)
        for chunk in iter(lambda: stream.read(CHUNK), b''):
            text = decoder.decode(chunk)
            non_ascii = [ord(character) for character in re.findall(r'[^\x00-\x7f]', text)]
            for codepoint in non_ascii:
                if 0xDC80 <= codepoint <= 0xDCFF:
                    invalid[f'{codepoint - 0xDC00:02x}'] += 1
                else:
                    valid_non_ascii += 1
        invalid.update(f'{ord(character) - 0xDC00:02x}' for character in decoder.decode(b'', final=True))
    result = {'source_decoder': UTF8_SOURCE, 'utf8_invalid_bytes_hex': dict(invalid),
              'contains_utf8_bom': bom, 'utf8_valid_non_ascii_characters': valid_non_ascii}
    if invalid:
        # Do not reinterpret known UTF-8 alongside invalid bytes. A mixed file needs review.
        assert not bom and not valid_non_ascii, 'Possible mixed encodings; retain the original for review'
        result.update(source_decoder=BYTE_MAPPING,
                      interpretation='ISO-8859-1 reversible byte-to-codepoint mapping; publisher encoding unverified')
    return result


def strict_profile(original, encoding):
    """Check original record widths and count native labels and provider identifiers."""
    states = Counter()
    blank_ids = 0
    with original.open(encoding=encoding, newline='') as stream:
        reader = csv.reader(stream, strict=True)
        fields = next(reader)
        positions = {field.upper(): index for index, field in enumerate(fields)}
        assert len(positions) == len(fields) and qies_parser.REQUIRED <= positions.keys()
        for record in reader:
            assert len(record) == len(fields), f'Invalid CSV width at physical line {reader.line_num}'
            states[record[positions['STATE_CD']]] += 1
            blank_ids += record[positions['PRVDR_NUM']] == ''
    assert states
    return dict(fields=fields, records=sum(states.values()), records_by_state_label=states,
                blank_provider_identifiers=blank_ids)


def process(client, row, workspace, terms, provenance, prior_scope, verify_only):
    """Build complete text partitions and verify field-for-field equality in source order."""
    quarter = row['quarter_start']
    destination = workspace / OUTPUT / quarter
    assert destination.resolve() == destination, 'Unexpected symlink in output directory'
    destination.mkdir(parents=True, exist_ok=True)
    original = destination / row['file_name']
    sidecar = original.with_name(original.name + '.sidecar.json')
    assert not any(path.is_symlink() for path in destination.iterdir()), 'Unexpected symlink in quarter artifacts'
    if original.exists():
        receipt = json.loads(sidecar.read_bytes())
        assert original.stat().st_size == receipt['file_bytes'] and digest(original) == receipt['sha256']
    else:
        assert not verify_only and not sidecar.exists(), 'Original missing; no GET in verification mode'
        guard_transfer(row['csv_url'], quarter, workspace, prior_scope)
        receipt = transfer(client, row, destination, original, sidecar, terms, provenance)
    assert receipt['source_address'] == row['csv_url'] and receipt['file_name'] == original.name
    assert f"{receipt['coverage_start']}/{receipt['coverage_end']}" == row['observation_interval']
    checked = destination / 'checked.json'
    if checked.exists() and not verify_only:
        assert json.loads(checked.read_bytes())['source_sha256'] == receipt['sha256']
        return
    encoding = source_encoding(original)
    parsed = strict_profile(original, encoding['source_decoder'])
    derived = destination / 'derived'
    source = {field: receipt[field] for field in ('file_name', 'file_bytes', 'sha256', 'source_address', 'release',
                                                  'coverage_start', 'coverage_end', 'cms_catalog_title', 'retrieved_utc')}
    source.update(encoding)
    source['sidecar_sha256'] = digest(sidecar)
    source['reconstruction_program'] = provenance
    # The established parser reads SOURCE_ENCODING for its original-input stream only.
    # The derived stream remains standard UTF-8 CSV. Restore the module setting afterward.
    prior_encoding = qies_parser.SOURCE_ENCODING
    qies_parser.SOURCE_ENCODING = encoding['source_decoder']
    try:
        if not derived.exists():
            assert not verify_only, 'No derived directory to verify'
            incomplete = destination / 'derived.incomplete'
            qies_parser.build_family(original, parsed, source, incomplete, FAMILY)
            incomplete.replace(derived)
        if verify_only:
            # A later script revision can verify the saved result without rewriting its provenance.
            recorded = json.loads((derived / 'manifest.json').read_bytes())['source']
            source['reconstruction_program'] = recorded['reconstruction_program']
        result = qies_parser.verify_family(original, parsed, source, derived)
    finally:
        qies_parser.SOURCE_ENCODING = prior_encoding
    if not verify_only:
        write_json(destination / f'{FAMILY}-{quarter}.json', dict(receipt, csv_profile=parsed, source_encoding=encoding))
    verification = dict(result, coverage_start=receipt['coverage_start'], coverage_end=receipt['coverage_end'],
                        original_bytes=receipt['file_bytes'], derived_manifest_sha256=digest(derived / 'manifest.json'),
                        encoding=encoding)
    if verify_only:
        assert json.loads(checked.read_bytes()) == verification, 'Existing verification receipt mismatch'
    else:
        write_json(checked, verification)
    print(f'{quarter}: {result}', flush=True)


def main():
    """Validate the offline queue or run only explicitly selected quarters."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', required=True, type=Path)
    parser.add_argument('--prior-scope', type=Path, help='Read-only parent of existing production runs for row 29')
    parser.add_argument('--plan', action='store_true')
    parser.add_argument('--verify', action='store_true')
    parser.add_argument('quarters', nargs='*')
    options = parser.parse_args()
    assert __debug__, 'Run without -O so validation is active'
    repository = options.repo.resolve(strict=True)
    workspace = Path.cwd().resolve()
    assert workspace != Path.home() and not workspace.is_relative_to(repository)
    assert Path(__file__).resolve().is_relative_to(workspace) or Path(__file__).resolve().is_relative_to(repository)
    sys.path.insert(0, str(repository / 'collectors'))
    import_helpers()
    assert ROOT == repository
    terms, candidates, excluded = plan()
    if options.plan:
        assert not options.quarters and not options.verify
        print(json.dumps(dict(candidates=candidates, excluded=excluded, terms=terms), sort_keys=True, indent=2))
        return
    assert options.quarters and len(set(options.quarters)) == len(options.quarters)
    assert set(options.quarters) <= candidates.keys(), 'Quarter is outside the unambiguous missing QIES queue'
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    provenance = dict(path=PROGRAM, sha256=digest(Path(__file__)), repository_base_commit=revision,
                      parser_path='collectors/parse_row29.py', parser_sha256=digest(ROOT / 'collectors/parse_row29.py'))
    client = CMSFiles()
    prior_scope = options.prior_scope.resolve(strict=True) if options.prior_scope else None
    for quarter in options.quarters:
        process(client, candidates[quarter], workspace, terms, provenance, prior_scope, options.verify)


def import_helpers():
    """Load the approved parser, robots rules and catalog checks from the selected checkout."""
    global INVENTORY, RELEASE_ROOT, REPORTS, ROOT, SOURCE, STAGING, notices
    global CMSFiles, DELAY, EVIDENCE, entry, DirectOnly, USER_AGENT, digest, screen, qies_parser
    from cms_provider_of_services import INVENTORY, RELEASE_ROOT, REPORTS, ROOT, SOURCE, STAGING, notices
    from cms_geographic_rates import CMSFiles, DELAY, EVIDENCE, entry
    from census_gazetteer import DirectOnly, USER_AGENT
    import parse_row29 as qies_parser
    from parse_row29 import digest, screen
    assert not Path.cwd().resolve().is_relative_to(STAGING.resolve())


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    main()
