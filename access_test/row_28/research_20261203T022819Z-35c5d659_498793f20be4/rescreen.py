"""Rescreen public website evidence against the expanded credential patterns."""
import hashlib
import json
from pathlib import Path
from probe import ROOT, preserve, scan


def main():
    """Rebuild affected unpublished evidence from matching private originals."""
    for sidecar in sorted((ROOT / 'requests').glob('*.json')):
        details = json.loads(sidecar.read_bytes())
        if 'body_path' not in details:
            continue
        public = ROOT / details['body_path']
        if scan(public.read_bytes()) == 0:
            continue
        label = sidecar.stem
        private = Path.home() / details['quarantine']
        assert private.stat().st_mode & 0o077 == 0
        original = (private / f'{label}.original').read_bytes()
        assert hashlib.sha256(original).hexdigest() == details['sha256']
        public.unlink()
        preserve(label, original, details, private)
        sidecar.write_text(json.dumps(details, indent=2) + '\n')
        print(label, details['redaction_count'])


if __name__ == '__main__':
    main()
