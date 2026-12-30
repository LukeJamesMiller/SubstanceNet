"""Find credential signatures without displaying matching values."""

from collections import Counter
import re
from pathlib import Path
import sys
from zipfile import ZipFile, is_zipfile

ROOT = Path(__file__).resolve().parent
PATTERNS = {
    'mapbox': rb'\b(?:sk|pk|tk)\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}',
    'jwt': rb'\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}',
    'aws': rb'\b(?:AKIA|ASIA)[0-9A-Z]{16}\b',
    'github_or_google': rb'\b(?:gh[pousr]_|github_pat_|AIza)[A-Za-z0-9_-]{20,}',
    'private_key': rb'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----',
    'named_credential': rb'''(?i)(?:["']|\b)(?:api[_-]?key|access[_-]?token|client[_-]?secret|licenseKey|secretAccessKey)["']?\s*[:=]\s*["']([A-Za-z0-9_./+%-]{9,})["']''',
    'signed_query': rb'(?i)(?:\?|&|&amp;)(?:X-Amz-Signature|X-Goog-Signature|access_token|api_key)=[A-Za-z0-9_-]{9,}',
}


def credential_counts(payload):
    """Return only the nonzero signature counts."""
    counts = Counter()
    for label, pattern in PATTERNS.items():
        found = len(re.findall(pattern, payload))
        if found:
            counts[label] = found
    return counts


def file_counts(path):
    """Read response bytes and unzip workbook members in memory for scanning."""
    payload = path.read_bytes()
    counts = credential_counts(payload)
    if is_zipfile(path):
        with ZipFile(path) as workbook:
            for member in workbook.namelist():
                counts.update(credential_counts(workbook.read(member)))
    if payload.startswith(bytes.fromhex('d0cf11e0a1b11ae1')):
        for offset in (0, 1):
            text = payload[offset:].decode('utf-16le', errors='ignore').encode('utf-8')
            counts.update(credential_counts(text))
    return counts


def main():
    """Scan every import candidate, including programs and machine-readable evidence."""
    findings = 0
    checked_count = 0
    for path in sorted(ROOT.rglob('*')):
        if not path.is_file():
            continue
        assert not path.is_symlink(), path
        checked_count += 1
        counts = file_counts(path)
        if counts:
            findings += sum(counts.values())
            print(path.relative_to(ROOT), dict(counts))
    print('Files scanned:', checked_count, 'credential signatures:', findings)
    sys.exit(bool(findings))


if __name__ == '__main__':
    main()
