"""Read a published Google Drive master using only its public file IDs.

The documented Drive v3 API transport takes a Google Cloud API key, not an
OAuth credential. The optional key-free download endpoint is attempted only
for an explicitly supplied receipt ID. A server refusing byte ranges is an
error; entire TARs are never downloaded as a fallback.
"""
from __future__ import annotations

from contextlib import closing
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, urlopen


class DriveTransportError(OSError):
    """Public Drive retrieval or response validation failed."""


class DriveRangeError(DriveTransportError):
    """The Drive download endpoint did not honor the requested byte range."""


PUBLIC_MASTER_FOLDER_URL = "https://drive.google.com/drive/folders/11gdn4YkowKsgS-al0WyPjhE-J1w_z2Nn"
PUBLIC_MASTER_RECEIPT_ID = "1_LfMkYByAIpt6tEskBV5aOhdkGNjO3nv"

_ID = re.compile(r"[A-Za-z0-9_-]{1,200}\Z")
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_CONTENT_RANGE = re.compile(r"bytes ([0-9]+)-([0-9]+)/([0-9]+)\Z")
_API_FILES = "https://www.googleapis.com/drive/v3/files"
_PUBLIC_DOWNLOAD = "https://drive.usercontent.google.com/download"
_MAX_RECEIPT_BYTES = 2 * 1024 * 1024
_MAX_LIST_BYTES = 1024 * 1024
_CHUNK = 1024 * 1024
_RETRY_CODES = frozenset({408, 429, 500, 502, 503, 504})


def _validate_id(value, label):
    if not isinstance(value, str) or _ID.fullmatch(value) is None:
        raise ValueError(f"Invalid {label}")
    return value


def _folder(folder_url):
    if isinstance(folder_url, str) and _ID.fullmatch(folder_url):
        return folder_url, None
    parsed = urlsplit(folder_url)
    match = re.fullmatch(r"/drive/(?:u/[0-9]+/)?folders/([A-Za-z0-9_-]{1,200})/?",
                         parsed.path)
    if (parsed.scheme != "https" or parsed.netloc != "drive.google.com"
            or not match):
        raise ValueError("Expected a public Google Drive folder URL or folder ID")
    resource = parse_qs(parsed.query).get("resourcekey", [])
    if len(resource) > 1:
        raise ValueError("Ambiguous Google Drive resource key")
    return match[1], _validate_id(resource[0], "folder resource key") if resource else None


def _unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _parse_object(body, label):
    try:
        value = json.loads(body, object_pairs_hook=_unique_json_object)
        if not isinstance(value, dict):
            raise ValueError
    except (ValueError, UnicodeError, RecursionError):
        raise DriveTransportError(f"Invalid JSON in {label}") from None
    return value


def _safe_name(name):
    # The portable master has a flat layout. Refuse all path separators.
    return (isinstance(name, str) and name not in ("", ".", "..", "COMPLETE.json")
            and not any(c in name for c in ("/", "\\", ":", "\x00"))
            and not any(ord(c) < 32 for c in name))


def _validate_receipt(receipt):
    files = receipt.get("verified_files")
    if receipt.get("state") != "complete" or not isinstance(files, list) or not files:
        raise DriveTransportError("The public master lacks a completed transfer receipt")
    result, identifiers = {}, set()
    for item in files:
        if not isinstance(item, dict):
            raise DriveTransportError("Invalid file entry in transfer receipt")
        name, file_id = item.get("name"), item.get("id")
        size, digest = item.get("bytes"), item.get("sha256")
        if (not _safe_name(name) or not isinstance(file_id, str)
                or not _ID.fullmatch(file_id) or type(size) is not int or size < 0
                or not isinstance(digest, str) or not _SHA256.fullmatch(digest)):
            raise DriveTransportError("Invalid file entry in transfer receipt")
        if name in result or file_id in identifiers:
            raise DriveTransportError("Duplicate name or file ID in transfer receipt")
        result[name] = dict(item)
        identifiers.add(file_id)
    if "verified_bytes" in receipt and (type(receipt["verified_bytes"]) is not int
            or receipt["verified_bytes"] != sum(item["bytes"] for item in result.values())):
        raise DriveTransportError("Transfer receipt byte count does not match its files")
    for filename in ("members.csv", "source-documents.sqlite3"):
        if filename not in result or not result[filename]["bytes"]:
            raise DriveTransportError(f"Missing required metadata file: {filename}")
    return result


class PublicDriveTransport:
    """Resolve a public, completed master and retrieve verified byte ranges.

    ``api_key`` selects Google's supported Drive v3 media API. The key identifies
    a Google Cloud project and does not grant access to a user's personal Drive.
    Without a key, the caller must supply the public file ID for COMPLETE.json.
    Only that receipt and its listed file IDs are used in key-free mode; no
    folder listing is performed. In that mode the endpoint is not guaranteed to
    implement Range, so callers must be ready for DriveRangeError.
    """

    def __init__(self, folder_url, api_key=None, receipt_id=None, *,
                 timeout=60, attempts=3):
        self.folder_id, self.folder_resource_key = _folder(folder_url)
        if api_key is not None and (not isinstance(api_key, str) or not api_key.strip()):
            raise ValueError("api_key must be a nonempty string or None")
        if type(attempts) is not int or not 1 <= attempts <= 10 or timeout <= 0:
            raise ValueError("Invalid Drive retry or timeout configuration")
        self._key = api_key
        self._timeout, self._attempts = timeout, attempts
        self._receipt_resource_key = None
        if receipt_id is not None:
            _validate_id(receipt_id, "receipt file ID")
        if api_key is not None:
            discovered_id, discovered_key = self._discover_receipt()
            if receipt_id is not None and receipt_id != discovered_id:
                raise DriveTransportError("Supplied receipt ID is not COMPLETE.json in this folder")
            receipt_id, self._receipt_resource_key = discovered_id, discovered_key
        if receipt_id is None and self.folder_id == _folder(PUBLIC_MASTER_FOLDER_URL)[0]:
            receipt_id = PUBLIC_MASTER_RECEIPT_ID
        if receipt_id is None:
            raise ValueError("Provide a Drive API key or the public COMPLETE.json file ID")
        self.receipt_id = receipt_id
        self._receipt_bytes = self._get_object_bytes(
            receipt_id, "COMPLETE.json", _MAX_RECEIPT_BYTES, self._receipt_resource_key)
        self.receipt = _parse_object(self._receipt_bytes, "COMPLETE.json")
        self.files = _validate_receipt(self.receipt)
        if self.receipt_id in {item["id"] for item in self.files.values()}:
            raise DriveTransportError("The transfer receipt references its own file ID")

    def close(self):
        """No persistent browser session or network response remains open."""

    def _request(self, url, parameters=None, *, byte_range=None, resource_key=None,
                 file_id=None):
        parameters = dict(parameters or {})
        if self._key is not None:
            parameters["key"] = self._key
        if parameters:
            url += "?" + urlencode(parameters)
        headers = {"Accept-Encoding": "identity", "User-Agent": "SubstanceNetReader"}
        if byte_range is not None:
            headers["Range"] = byte_range
        if resource_key is not None:
            headers["X-Goog-Drive-Resource-Keys"] = f"{file_id}/{resource_key}"
        return Request(url, headers=headers, method="GET")

    def _execute(self, request, label, consume):
        """Close every response even on rejection; retry only bounded transient failures."""
        for attempt in range(self._attempts):
            try:
                with closing(urlopen(request, timeout=self._timeout)) as response:
                    return consume(response)
            except HTTPError as error:
                status = error.code
                error.close()
                if status not in _RETRY_CODES or attempt + 1 == self._attempts:
                    raise DriveTransportError(
                        f"{label}: Drive returned HTTP {status}. Verify public sharing, "
                        "download permission, and API quota/configuration.") from None
            except DriveTransportError:
                raise
            except (URLError, TimeoutError, ConnectionError, http.client.HTTPException, OSError):
                if attempt + 1 == self._attempts:
                    raise DriveTransportError(f"{label}: Drive connection failed") from None
            time.sleep(min(2 ** attempt, 8))
        raise AssertionError("unreachable")

    @staticmethod
    def _check_headers(response, label, expected_length=None):
        headers = response.headers
        if (headers.get("Content-Encoding", "identity").lower() != "identity"
                or headers.get("Content-Type", "").split(";", 1)[0].lower() == "text/html"):
            raise DriveTransportError(f"{label}: Drive returned an encoded or HTML response instead of file bytes")
        if expected_length is not None and headers.get("Content-Length") is not None:
            try:
                length = int(headers["Content-Length"])
            except (TypeError, ValueError):
                length = -1
            if length != expected_length:
                raise DriveTransportError(f"{label}: unexpected Content-Length")

    def _bounded_response(self, response, label, maximum):
        if response.getcode() != 200:
            raise DriveTransportError(f"{label}: expected an HTTP 200 response")
        self._check_headers(response, label)
        length = response.headers.get("Content-Length")
        if length is not None:
            try:
                length = int(length)
            except (ValueError, TypeError):
                raise DriveTransportError(f"{label}: invalid Content-Length") from None
            if length < 0 or length > maximum:
                raise DriveTransportError(f"{label}: response exceeds the allowed size")
        body = response.read(maximum + 1)
        if len(body) > maximum or length is not None and len(body) != length:
            raise DriveTransportError(f"{label}: invalid or oversized response body")
        return body

    def _discover_receipt(self):
        parameters = {
            "q": f"'{self.folder_id}' in parents and trashed = false and name = 'COMPLETE.json'",
            "fields": "nextPageToken,files(id,name,resourceKey,mimeType)",
            "pageSize": 100,
        }
        results, tokens = [], set()
        for _ in range(20):
            request = self._request(_API_FILES, parameters,
                                    resource_key=self.folder_resource_key, file_id=self.folder_id)
            body = self._execute(request, "Public folder listing",
                                 lambda response: self._bounded_response(response, "Public folder listing", _MAX_LIST_BYTES))
            listing = _parse_object(body, "public folder listing")
            rows = listing.get("files")
            if not isinstance(rows, list):
                raise DriveTransportError("Invalid public folder listing")
            results.extend(rows)
            if len(results) > 1:
                raise DriveTransportError("Public folder contains multiple COMPLETE.json files")
            token = listing.get("nextPageToken")
            if not token:
                break
            if not isinstance(token, str) or token in tokens:
                raise DriveTransportError("Invalid public folder listing pagination")
            tokens.add(token)
            parameters["pageToken"] = token
        else:
            raise DriveTransportError("Public folder listing exceeded the pagination limit")
        if len(results) != 1 or not isinstance(results[0], dict) or results[0].get("name") != "COMPLETE.json":
            raise DriveTransportError("Public folder must contain exactly one COMPLETE.json")
        if str(results[0].get("mimeType", "")).startswith("application/vnd.google-apps."):
            raise DriveTransportError("COMPLETE.json must be a regular Drive file")
        try:
            return (_validate_id(results[0].get("id"), "receipt file ID"),
                    _validate_id(results[0]["resourceKey"], "receipt resource key")
                    if results[0].get("resourceKey") else None)
        except ValueError:
            raise DriveTransportError("Invalid receipt file identity in public folder listing") from None

    def _media_request(self, file_id, *, byte_range=None, resource_key=None):
        if self._key is not None:
            return self._request(f"{_API_FILES}/{file_id}", {"alt": "media"},
                                 byte_range=byte_range, resource_key=resource_key, file_id=file_id)
        parameters = {"id": file_id, "export": "download", "confirm": "t"}
        if resource_key:
            parameters["resourcekey"] = resource_key
        return self._request(_PUBLIC_DOWNLOAD, parameters, byte_range=byte_range)

    def _get_object_bytes(self, file_id, label, maximum, resource_key=None):
        request = self._media_request(file_id, resource_key=resource_key)
        return self._execute(request, label,
                             lambda response: self._bounded_response(response, label, maximum))

    def _file(self, name):
        try:
            return self.files[name]
        except KeyError:
            raise FileNotFoundError(f"Master receipt does not contain {name!r}") from None

    def download_metadata(self, name, dest):
        """Write one named non-TAR file atomically after checking its recorded digest.

        COMPLETE.json is the bootstrap object and is written as originally
        downloaded, without claiming a self-digest.
        """
        if name.lower().endswith(".tar"):
            raise ValueError("Whole TAR downloads are disabled; request only member byte ranges")
        dest = Path(dest)

        item = None if name == "COMPLETE.json" else self._file(name)
        if dest.is_file():
            if name == "COMPLETE.json":
                if dest.stat().st_size == len(self._receipt_bytes) and dest.read_bytes() == self._receipt_bytes:
                    return dest
            elif dest.stat().st_size == item["bytes"]:
                digest = hashlib.sha256()
                with dest.open("rb") as existing:
                    while block := existing.read(_CHUNK):
                        digest.update(block)
                if digest.hexdigest() == item["sha256"]:
                    return dest
        dest.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary_name = tempfile.mkstemp(prefix=".substancenet-", dir=dest.parent)
        os.close(descriptor)
        temporary = Path(temporary_name)
        try:
            if name == "COMPLETE.json":
                temporary.write_bytes(self._receipt_bytes)
            else:
                size = item["bytes"]
                request = self._media_request(item["id"])
                def consume(response):
                    if response.getcode() != 200:
                        raise DriveTransportError(f"{name}: expected an HTTP 200 response")
                    self._check_headers(response, name, size)
                    digest, count = hashlib.sha256(), 0
                    with temporary.open("wb") as output:
                        while count < size:
                            block = response.read(min(_CHUNK, size - count))
                            if not block:
                                raise DriveTransportError(f"{name}: truncated metadata")
                            count += len(block)
                            digest.update(block)
                            output.write(block)
                        if response.read(1) or count != size or digest.hexdigest() != item["sha256"]:
                            raise DriveTransportError(f"{name}: size or SHA-256 differs from the transfer receipt")
                self._execute(request, name, consume)
            os.replace(temporary, dest)
        finally:
            temporary.unlink(missing_ok=True)
        return dest

    def read_range(self, name, start, length):
        """Read exactly the selected inclusive-byte interval, never the whole TAR."""
        item = self._file(name)
        if (type(start) is not int or type(length) is not int or start < 0 or length < 0
                or start + length > item["bytes"]):
            raise ValueError("Requested byte range is outside the master file")
        if length == 0:
            return b""
        end = start + length - 1
        request = self._media_request(item["id"], byte_range=f"bytes={start}-{end}")

        def consume(response):
            status = response.getcode()
            if status != 206:
                message = f"{name}: Drive did not honor byte-range request (HTTP {status}); no full TAR downloaded"
                if self._key is None:
                    message += ". Use a Google Drive API key for the documented media API."
                raise DriveRangeError(message)
            match = _CONTENT_RANGE.fullmatch(response.headers.get("Content-Range", ""))
            if not match or tuple(map(int, match.groups())) != (start, end, item["bytes"]):
                raise DriveRangeError(f"{name}: incorrect Content-Range; no full TAR downloaded")
            self._check_headers(response, name, length)
            body = response.read(length + 1)
            if len(body) != length:
                raise DriveRangeError(f"{name}: truncated or oversized byte-range response")
            return body

        return self._execute(request, name, consume)
