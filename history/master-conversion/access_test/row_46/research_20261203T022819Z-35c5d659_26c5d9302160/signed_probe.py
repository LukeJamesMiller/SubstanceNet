"""Verify the first-party link broker without following credential-bearing URLs."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener

from probe import AGENT, LOG, NoRedirect, ROOT, TIMEOUT
from sanitize import MANIFEST, QUARANTINE

BROKER = 'https://cde.ucr.cjis.gov/LATEST/s3/signedurl'
SAMPLES = {'arrest-link': 'master_files/asr/asr-2024.zip',
           'nibrs-link': 'nibrs/incident/2024/VT-2024.zip'}
LIMIT = 100_000


def test_link(label):
    """Save signed responses only in quarantine; retain minimal public replacements."""
    source_robots = next(json.loads(line) for line in LOG.read_text().splitlines()
                         if json.loads(line)['label'] == 'cde-robots')
    assert 400 <= source_robots['status'] < 500
    requested_key = SAMPLES[label]
    address = f'{BROKER}?{urlencode({"key": requested_key})}'
    event = dict(label=label, method='GET', url=address,
                 time_utc=datetime.now(timezone.utc).isoformat(), status=None)
    try:
        request = Request(address, headers={'User-Agent': AGENT})
        try:
            response = build_opener(NoRedirect()).open(request, timeout=TIMEOUT)
        except HTTPError as error:
            response = error
        with response:
            event['status'] = response.code
            event['headers'] = {'Content-Type': response.headers.get('Content-Type')}
            body = response.read(LIMIT + 1)
        assert len(body) <= LIMIT
        event.update(bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
        if event['status'] == 200:
            link = json.loads(body)[requested_key]
            parsed = urlsplit(link)
            assert parsed.scheme == 'https' and not parsed.username and not parsed.password
            assert not parsed.fragment
            event['storage_host'] = parsed.hostname
            if parsed.query:
                # The source sends this value; do not request it or put it in public evidence.
                assert body.count(parsed.query.encode()) == 1
                public = body.replace(parsed.query.encode(), b'[REDACTED SIGNED URL PARAMETERS]', 1)
                backup = QUARANTINE / f'{label}.body'
                assert QUARANTINE.stat().st_mode & 0o077 == 0
                with backup.open('xb') as stream:
                    backup.chmod(0o600)
                    stream.write(body)
                assert backup.read_bytes() == body
                path = ROOT / f'{label}.sanitized.json'
                path.write_bytes(public)
                event.update(path=path.name, sanitized=True)
                manifest = json.loads(MANIFEST.read_text())
                manifest.append(dict(label=label, url=address, time_utc=event['time_utc'],
                                     original_bytes=len(body), original_sha256=event['sha256'],
                                     public_path=path.name, public_bytes=len(public),
                                     public_sha256=hashlib.sha256(public).hexdigest(), redactions=1,
                                     method='Exact replacement of the signed URL query; original in account-only quarantine.'))
                MANIFEST.write_text(json.dumps(manifest, indent=2) + '\n')
            else:
                path = ROOT / f'{label}.body'
                path.write_bytes(body)
                event.update(path=path.name)
        else:
            # Keep status and original hash without saving a possibly signed error message.
            event['error'] = 'Non-200 link broker reply; no archive requested.'
    except (URLError, TimeoutError, AssertionError, KeyError, ValueError) as error:
        event['error'] = f'{type(error).__name__}: broker or bounded response check failed'
    with LOG.open('a') as logfile:
        logfile.write(json.dumps(event) + '\n')
    print(label, event['status'], event.get('bytes'), event.get('storage_host'), event.get('error', ''))


if __name__ == '__main__':
    import sys
    for sample in sys.argv[1:]:
        test_link(sample)
