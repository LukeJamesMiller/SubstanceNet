"""Release API transport with bounded, credential-free failure diagnostics."""
from __future__ import annotations

import http.client
import json
import os
from pathlib import Path
import re
import time


class ReleaseAPIError(RuntimeError):
    def __init__(self, details):
        self.details = details
        self.status = details["status"]
        self.codes = {item.get("code") for item in details.get("errors", [])}
        fields = ", ".join("/".join(item.get(key, "") for key in ("resource", "field", "code"))
                           for item in details.get("errors", []))
        super().__init__(f"GitHub {details['method']} {details['route']} returned HTTP {self.status}: "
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


def make_release_service(transfer, diagnostic_directory):
    """Retain existing upload/publish methods; improve their HTTP error reporting."""
    class ReleaseService(transfer.ReleaseService):
        def request(self, method, route, expected, body=None, asset=None):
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
                return json.loads(payload)
            finally:
                connection.close()

    return ReleaseService()
