"""Check whether the public Drive attachment route permits a size-only LAUS test."""
from pathlib import Path
from urllib import parse, robotparser
import json
import re
import time

from probe import AGENT, ARTIFACTS, COUNTY, MAX_BYTES, PAUSE_SECONDS, fetch

ATTACHMENT_ROOT = 'https://drive.usercontent.google.com'
ROBOTS = ATTACHMENT_ROOT + '/robots.txt'
DOWNLOAD = ATTACHMENT_ROOT + '/download'
VIEW_EVIDENCE = ARTIFACTS / 'probe.json'
RESULTS = ARTIFACTS / 'download-probe.json'
PRIVATE_ROOT = Path.home() / '.substancenet-drive'


def persist(log):
    """Record the response or blocker even when later requests cannot run."""
    RESULTS.write_text(json.dumps(log, indent=2) + '\n')


def check():
    """Never request any county body. Try one small series dictionary only if allowed."""
    robots_record, body = fetch(ROBOTS)
    log = dict(robots=robots_record, files=[])
    persist(log)
    status = robots_record.get('status', 0)
    rules = robotparser.RobotFileParser()
    if status == 200 and body is not None:
        text = body.decode()
        for line in text.splitlines():
            if not re.fullmatch(r'(?:[\w-]+: [^?\n\r]*|\s*|#.*)', line):
                log['blocker'] = 'Unexpected robots format; requires review before file requests.'
                persist(log)
                return
        # Keep the original robots text only when it is entirely public directives.
        if all(not line or line.split(':', 1)[0].lower() in {'user-agent', 'allow', 'disallow', 'crawl-delay', 'request-rate'} for line in text.splitlines()):
            (ARTIFACTS / 'attachment-robots.txt').write_bytes(body)
        rules.parse(text.splitlines())
    elif 400 <= status < 500:
        rules.allow_all = True
    else:
        log['blocker'] = 'Attachment robots are unavailable; no file request made.'
        persist(log)
        return
    time.sleep(max(PAUSE_SECONDS, rules.crawl_delay(AGENT) or 0))
    for original in json.loads(VIEW_EVIDENCE.read_text()):
        identifier = original['drive_file_id']
        assert re.fullmatch(r'[A-Za-z0-9_-]+', identifier)
        download_url = DOWNLOAD + '?' + parse.urlencode(dict(id=identifier, export='download'))
        entry = {field: original[field] for field in ('file_name', 'drive_file_id', 'view_url', 'publisher_url', 'publisher_retrieval_utc', 'publisher_retrieval_note')}
        entry['download_url'] = download_url
        log['files'].append(entry)
        if not rules.can_fetch(AGENT, download_url):
            entry['blocker'] = 'Robots disallows the attachment path; no request made.'
        else:
            entry['head'], unused_body = fetch(download_url, method='HEAD')
        persist(log)
        time.sleep(max(PAUSE_SECONDS, rules.crawl_delay(AGENT) or 0))
        head = entry.get('head', {})
        length = head.get('advertised_bytes') or ''
        if entry['file_name'] == COUNTY or head.get('status') != 200 or not length.isdecimal():
            continue
        if 'html' in (head.get('type') or '').lower() or int(length) > MAX_BYTES:
            continue
        local = PRIVATE_ROOT / identifier / entry['file_name']
        if local.exists():
            entry['blocker'] = 'Processing copy exists; do not download or overwrite it without checking its existing registration.'
            persist(log)
            continue
        entry['get'], payload = fetch(download_url)
        get_metadata = entry['get']
        if get_metadata.get('status') == 200 and payload and b'series_id' in payload.splitlines()[0].split():
            assert len(payload) == int(length)
            PRIVATE_ROOT.mkdir(mode=0o700, exist_ok=True)
            assert not PRIVATE_ROOT.is_symlink() and PRIVATE_ROOT.stat().st_mode & 0o077 == 0
            local.parent.mkdir(mode=0o700, exist_ok=True)
            assert not local.parent.is_symlink() and local.parent.stat().st_mode & 0o077 == 0
            with local.open('xb') as output:
                output.write(payload)
            local.chmod(0o600)
            entry['local_processing_copy'] = str(local)
            entry['agent_download_utc'] = get_metadata['checked_utc']
            entry['bytes'] = len(payload)
            entry['sha256'] = get_metadata['body_sha256']
        elif payload:
            entry['blocker'] = 'Response was not a LAUS series dictionary; no processing copy saved.'
        persist(log)


if __name__ == '__main__':
    check()
