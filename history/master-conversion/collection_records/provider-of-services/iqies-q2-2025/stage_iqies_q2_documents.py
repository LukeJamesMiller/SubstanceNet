"""Retain the CMS attachments linked by the dated iQIES Q2 2025 resources API."""
import io
from pathlib import Path
import shutil
import time
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlsplit
from urllib.request import Request, build_opener
from urllib.robotparser import RobotFileParser
from zipfile import ZipFile

from stage_iqies_q2_2025 import (COOLDOWN, HOST, NoRedirect, POLICIES, QUARTER, REPOSITORY,
                                RESERVE, RESOURCE, SNAPSHOT, TERMS_NAMES, USER_AGENT, catalog, digest,
                                now, output, read_json, screen, write_receipt)

DOCUMENTS = Path('documentation')
ALLOWED_SUFFIXES = {'.pdf', '.zip'}


def collect():
    """Download only the two linked documents with the reviewed host's pacing."""
    terms, dated, resource, original_name = catalog()
    rules = RobotFileParser()
    rules.parse((REPOSITORY / POLICIES / TERMS_NAMES[-1]).read_text().splitlines())
    delay = rules.crawl_delay(USER_AGENT)
    assert delay == 10
    if COOLDOWN.exists():
        assert float(COOLDOWN.read_text()) <= time.time()
    entries = read_json((REPOSITORY / RESOURCE).with_suffix('.body'))['data']
    for attachment in entries:
        address = attachment['downloadURL']
        if address == resource['downloadURL']:
            continue
        parsed = urlsplit(address)
        assert parsed.scheme == 'https' and parsed.netloc == HOST and not parsed.query and not parsed.fragment
        assert rules.can_fetch(USER_AGENT, address)
        name = unquote(Path(parsed.path).name)
        assert Path(name).name == name and Path(name).suffix.lower() in ALLOWED_SUFFIXES
        path = output(DOCUMENTS / name)
        sidecar = DOCUMENTS / (name + '.sidecar.json')
        attempt = DOCUMENTS / (name + '.transfer.json')
        assert not path.exists() and not output(attempt).exists(), 'Do not repeat a prior GET'
        path.parent.mkdir(parents=True, exist_ok=True)
        assert shutil.disk_usage(path.parent).free - attachment['fileSize'] > RESERVE
        time.sleep(delay)
        transfer = dict(address=address, method='GET', requested_utc=now(), outcome='started')
        write_receipt(attempt, transfer)
        request = Request(address, headers={'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity'})
        try:
            with build_opener(NoRedirect()).open(request, timeout=60) as response:
                transfer.update(http_status=response.status, content_type=response.headers.get('Content-Type') or 'not sent')
                assert response.status == 200 and response.headers.get('Content-Encoding') in (None, 'identity')
                payload = response.read(attachment['fileSize'] + 1)
            transfer['finished_utc'] = now()
            assert len(payload) == attachment['fileSize'], 'Document bytes differ from CMS metadata'
            screen(payload)
            if path.suffix == '.zip':
                with ZipFile(io.BytesIO(payload)) as archive:
                    assert archive.testzip() is None
                    members = archive.namelist()
                    for member in members:
                        screen(archive.read(member))
            else:
                assert payload.startswith(b'%PDF-') and b'%%EOF' in payload[-1024:]
                members = 'not an archive'
            with path.open('xb') as stream:
                stream.write(payload)
            write_receipt(sidecar, dict(source_row=29, source_name='CMS Provider of Services file', source_address=address,
                          request='GET; no query', retrieved_utc=transfer['finished_utc'], sha256=digest(path), file_name=name,
                          file_bytes=len(payload), release=attachment['name'], status_in_source='documentation', terms_file=terms,
                          native_geography='not an observation payload', native_time_step='not an observation payload',
                          coverage_start='documentation; see CMS title', coverage_end='documentation; see CMS title',
                          collector=dict(path=Path(__file__).name, script_sha256=digest(Path(__file__)),
                                         execution='private worker script'), snapshot=SNAPSHOT, manual_steps='none',
                          notes='Source: Centers for Medicare & Medicaid Services. CMS does not endorse these outputs. '
                                f'Linked by the dated iQIES resources API for {QUARTER}; consult the attachment title for scope.',
                          archive_members=members))
            write_receipt(attempt, {**transfer, 'outcome': 'whole document staged and screened'})
        except HTTPError as error:
            write_receipt(attempt, {**transfer, 'finished_utc': now(), 'http_status': error.code,
                                    'retry_after': error.headers.get('Retry-After') or 'not sent', 'outcome': 'HTTP failure'})
            error.close()
            raise SystemExit(f'CMS HTTP {error.code}; evidence in {attempt}') from None
        except (AssertionError, URLError, OSError) as error:
            write_receipt(attempt, {**transfer, 'finished_utc': now(), 'outcome': 'validation or transport failure',
                                    'error': str(error)})
            raise


if __name__ == '__main__':
    assert __debug__
    collect()
