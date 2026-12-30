"""Quarantine website credentials and verify publishable BLS probe evidence."""
import hashlib
import re

REDACTION = b'[REDACTED INCIDENTAL WEBSITE CREDENTIAL]'
TOKEN = re.compile(rb'\b(?:sk|pk|tk)\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{8,}|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})|-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----')
ASSIGNED = re.compile(rb'''(?i)["']?(?:api[_-]?key|access[_-]?token|password|client[_-]?secret)["']?\s*[:=]\s*["']([A-Za-z0-9_+/.-]{24,})["']''')
BROWSER_LICENSE = re.compile(rb'''["']?licenseKey["']?\s*:\s*["']([a-f0-9]{10,})["']''', re.I)


def credential_values(body):
    """Identify candidate credentials without displaying the matched values."""
    return set(TOKEN.findall(body)) | set(ASSIGNED.findall(body)) | set(BROWSER_LICENSE.findall(body))


def sha256(body):
    """Return the SHA-256 digest for the given bytes."""
    return hashlib.sha256(body).hexdigest()


def redact(original, matches):
    """Replace all occurrences of each identified value and count replacements."""
    sanitized = original
    count = 0
    for match in sorted(matches, key=len, reverse=True):
        count += sanitized.count(match)
        sanitized = sanitized.replace(match, REDACTION)
    assert not credential_values(sanitized)
    return sanitized, count


