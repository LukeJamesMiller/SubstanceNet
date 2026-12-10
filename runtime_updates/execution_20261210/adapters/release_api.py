"""Release API transport with bounded, credential-free failure diagnostics."""
from __future__ import annotations

import http.client
import json
import os
from pathlib import Path
import re
from email.utils import parsedate_to_datetime
import socket
import ssl
import time

TRANSIENT_HTTP_STATUSES = frozenset((408, 500, 502, 503, 504))
READ_RETRY_DELAYS = (5.0, 15.0, 30.0)
MUTATION_ATTEMPTS = 2


class ReleaseAPIError(RuntimeError):
    def __init__(self, details):
        self.details = details
        self.status = details["status"]
        self.codes = {item.get("code") for item in details.get("errors", [])}
        self.retryable = self.status in TRANSIENT_HTTP_STATUSES or (
            bool(details.get("transport_error")) and
            (self.status is None or 200 <= self.status < 300))
        fields = ", ".join("/".join(item.get(key, "") for key in ("resource", "field", "code"))
                           for item in details.get("errors", []))
        outcome = (f"returned HTTP {self.status}" if self.status is not None
                   else "transport failure " + details.get("transport_error", "unknown"))
        super().__init__(f"GitHub {details['method']} {details['route']} {outcome}: "
                         + details.get("message", "API request rejected")
                         + (" [" + fields + "]" if fields else ""))


def _safe_text(value, token):
    text = str(value)
    secrets = {token, *(value for name, value in os.environ.items()
                       if len(value) >= 8 and any(word in name.upper()
                           for word in ("TOKEN", "SECRET", "PASSWORD", "API_KEY")))}
    for secret in sorted((s for s in secrets if s), key=len, reverse=True):
        text = text.replace(secret, "[REDACTED]")
    text = re.sub(r"(?:github_pat_|gh[pousr]_)[A-Za-z0-9_]+", "[REDACTED]", text)
    return " ".join(text.split())[:500]


def _save_error(directory, details):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / "release-api-last-error.json"
    temporary = target.with_suffix(".json.tmp")
    with temporary.open("w") as stream:
        json.dump(details, stream, indent=2, sort_keys=True)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(target)


def wait_before_retry(error, attempt=0):
    """Bound local retries while honoring a server-provided retry time."""
    delay = READ_RETRY_DELAYS[min(attempt, len(READ_RETRY_DELAYS) - 1)]
    value = error.details.get("retry_after")
    if value:
        try:
            specified = float(value)
        except ValueError:
            try:
                specified = parsedate_to_datetime(value).timestamp() - time.time()
            except (ValueError, TypeError, OverflowError):
                specified = 0
        if 0 <= specified < float("inf"):
            delay = max(delay, specified)
    print(f"GitHub recovery: waiting {delay:g}s before checking {error.details['route']}", flush=True)
    while delay > 0:
        interval = min(delay, 30.0)
        time.sleep(interval)
        delay -= interval


def make_release_service(transfer, diagnostic_directory):
    """Retry reads; leave uncertain writes to operation-specific reconciliation."""
    class ReleaseService(transfer.ReleaseService):
        def request(self, method, route, expected, body=None, asset=None):
            attempts = len(READ_RETRY_DELAYS) + 1 if method in ("GET", "HEAD") and asset is None else 1
            for attempt in range(attempts):
                try:
                    return self._request_once(method, route, expected, body=body, asset=asset)
                except ReleaseAPIError as error:
                    if not error.retryable or attempt + 1 == attempts:
                        raise
                    wait_before_retry(error, attempt)

        def _request_once(self, method, route, expected, body=None, asset=None):
            host = transfer.API_HOST if asset is None else transfer.UPLOAD_HOST
            transfer.require(route.startswith(transfer.API_PATH + "/") or route == transfer.API_PATH,
                             "GitHub request outside SubstanceNet")
            headers = {"Accept": transfer.GITHUB_ACCEPT, "Authorization": "Bearer " + self.token,
                       "User-Agent": transfer.AGENT, "X-GitHub-Api-Version": transfer.GITHUB_VERSION}
            if method != "GET":
                time.sleep(max(0.0, transfer.MUTATION_INTERVAL - (time.monotonic() - self.last_mutation)))
                self.last_mutation = time.monotonic()
            request_document = body
            if body is not None:
                body = json.dumps(body).encode()
                headers["Content-Type"] = "application/json"
            if asset is not None:
                headers.update({"Content-Type": "application/octet-stream", "Content-Length": str(asset.stat().st_size)})
            connection = http.client.HTTPSConnection(host, timeout=transfer.TIMEOUT)
            response = None
            try:
                if asset is None:
                    connection.request(method, route, body=body, headers=headers)
                else:
                    with asset.open("rb") as stream:
                        connection.request(method, route, body=stream, headers=headers)
                response = connection.getresponse()
                limit = transfer.METADATA_LIMIT if response.status in expected else 16_384
                payload = response.read(limit + 1)
                if response.status not in expected:
                    try:
                        error = json.loads(payload) if len(payload) <= limit else {}
                    except (ValueError, UnicodeError):
                        error = {}
                    if not isinstance(error, dict):
                        error = {}
                    details = dict(status=response.status, method=method, host=host,
                                   route=route.split("?", 1)[0],
                                   message=_safe_text(error.get("message", "API request rejected"), self.token))
                    errors = error.get("errors", [])
                    details["errors"] = [{key: _safe_text(item[key], self.token)
                                          for key in ("resource", "field", "code")
                                          if isinstance(item.get(key), str)}
                                         for item in errors[:8] if isinstance(item, dict)] if isinstance(errors, list) else []
                    for header, field in (("X-GitHub-Request-Id", "request_id"), ("Retry-After", "retry_after")):
                        value = response.getheader(header)
                        if value:
                            details[field] = _safe_text(value, self.token)
                    if isinstance(request_document, dict):
                        details["requested_release"] = {key: _safe_text(request_document[key], self.token)
                                                        for key in ("tag_name", "target_commitish")
                                                        if isinstance(request_document.get(key), str)}
                    _save_error(diagnostic_directory, details)
                    raise ReleaseAPIError(details)
                transfer.require(len(payload) <= limit, "GitHub metadata response exceeds limit")
                if response.status == 204:
                    transfer.require(not payload, "Unexpected response body for HTTP 204")
                    return {"status": 204}
                if response.status == 404:
                    return {"status": 404}
                try:
                    return json.loads(payload)
                except (ValueError, UnicodeError):
                    details = dict(status=response.status, method=method, host=host,
                                   route=route.split("?", 1)[0], errors=[],
                                   transport_error="InvalidJSONResponse",
                                   message="Incomplete or invalid GitHub metadata; transport receipts and existing uploads are retained")
                    _save_error(diagnostic_directory, details)
                    raise ReleaseAPIError(details) from None
            except (TimeoutError, ConnectionError, http.client.HTTPException, socket.gaierror, ssl.SSLEOFError) as error:
                # A write may already have committed remotely. Never resend it
                # here; the caller first reconciles its release/tag/asset.
                details = dict(status=getattr(response, "status", None), method=method, host=host,
                               route=route.split("?", 1)[0], errors=[],
                               transport_error=type(error).__name__,
                               message="Connection interrupted; transport receipts and existing uploads are retained")
                _save_error(diagnostic_directory, details)
                raise ReleaseAPIError(details) from None
            finally:
                connection.close()

    return ReleaseService()
