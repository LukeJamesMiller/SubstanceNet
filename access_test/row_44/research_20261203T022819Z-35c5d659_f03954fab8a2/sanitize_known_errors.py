"""Publish only redacted copies of the two privately retained HUD error pages."""

import json
from pathlib import Path

from probe import EVIDENCE, QUARANTINE, credential_spans, digest

ERROR_PAGES = ('exchange-index.html', 'exchange-homeless.html')
REDACTION = b'[REDACTED WEBSITE CREDENTIAL]'


def sanitize_error(name):
    """Verify the quarantine original and replace only matched token values."""
    sidecar = EVIDENCE / f'{name}.json'
    metadata = json.loads(sidecar.read_text())
    body = (QUARANTINE / name).read_bytes()
    assert len(body) == metadata['original_bytes']
    assert digest(body) == metadata['original_sha256']
    spans = credential_spans(body)
    assert len(spans) == 1
    for start, stop in spans:
        token = body[start:stop]
        assert body.count(token) == 1
        body = body[:start] + REDACTION + body[stop:]
    assert not credential_spans(body)
    public_name = f'{name}.sanitized'
    (EVIDENCE / public_name).write_bytes(body)
    metadata.pop('withheld', None)
    metadata.update(saved=public_name, bytes=len(body), sha256=digest(body), redactions=len(spans),
                    redaction_method='Replace only the incidental HTML csrf_token input value. Original bytes retained in private quarantine.')
    sidecar.write_text(json.dumps(metadata, indent=2) + '\n')


if __name__ == '__main__':
    for error_page in ERROR_PAGES:
        sanitize_error(error_page)
