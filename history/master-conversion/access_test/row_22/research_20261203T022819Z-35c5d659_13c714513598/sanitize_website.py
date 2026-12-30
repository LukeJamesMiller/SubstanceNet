"""Quarantine incidental website identifiers and keep labeled evidence copies."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / 'redactions.json'
REQUESTS = ROOT / 'requests.jsonl'
PATTERN = re.compile(rb'(?i)(?P<parameter>csrf_token|jfwid)=[^"&#\s]+')
HTML_MEDIA_TYPE = 'text/html'
REPLACEMENT = rb'\g<parameter>=[REDACTED]'


def sanitize(quarantine):
    """Preserve exact originals in an account-only directory outside this worktree."""
    if ROOT in quarantine.resolve().parents:
        raise ValueError('Quarantine must not be under publishable artifacts')
    quarantine.mkdir(mode=0o700, exist_ok=False)
    entries = []
    for line in REQUESTS.read_text().splitlines():
        request = json.loads(line)
        media_type = request.get('headers', {}).get('Content-Type', '')
        if request.get('file') is None or not media_type.startswith(HTML_MEDIA_TYPE):
            continue
        original_path = ROOT / request['file']
        original = original_path.read_bytes()
        assert sha256(original).hexdigest() == request['sha256']
        counts = {}
        for match in PATTERN.finditer(original):
            parameter = match.group('parameter').decode().lower()
            counts[parameter] = counts.get(parameter, 0) + 1
        sanitized, count = PATTERN.subn(REPLACEMENT, original)
        if not count:
            continue
        original_path.chmod(0o600)
        quarantined = quarantine / original_path.name
        shutil.move(original_path, quarantined)
        assert sha256(quarantined.read_bytes()).hexdigest() == request['sha256']
        public_path = original_path.with_suffix('.sanitized.html')
        public_path.write_bytes(sanitized)
        entries.append({
            'label': request['label'], 'url': request['url'], 'utc': request['utc'],
            'original': {'bytes': len(original), 'sha256': request['sha256']},
            'sanitized': {'file': public_path.relative_to(ROOT).as_posix(),
                          'bytes': len(sanitized), 'sha256': sha256(sanitized).hexdigest()},
            'redaction_count': count, 'redactions_by_parameter': counts,
            'method': 'Only the values of the linked CSRF token and JSF window identifier were replaced by [REDACTED].',
        })
    MANIFEST.write_text(json.dumps(entries, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('quarantine', type=Path)
    sanitize(parser.parse_args().quarantine)
