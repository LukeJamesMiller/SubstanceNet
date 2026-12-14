"""Rclone uploads with Google Drive metadata preservation proofs.

Credentials are read from the selected private rclone configuration. They never
enter command arguments, logs, receipts, or exceptions. Payloads are never
downloaded for verification. The caller supplies digests recorded while reading
the source; the Drive API supplies the corresponding stored-content digests.

Drive API: https://developers.google.com/workspace/drive/api/reference/rest/v3/files
Limited access: https://developers.google.com/workspace/drive/api/guides/limited-expansive-access
Rclone: https://rclone.org/commands/rclone_copyto/
"""
from __future__ import annotations

import configparser
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid


DRIVE_API = "https://www.googleapis.com/drive/v3"
FOLDER_MIME_TYPE = "application/vnd.google-apps.folder"
PRIVATE_FOLDER_NAME = "SubstanceNet-private-cleanup"
FILE_FIELDS = (
    "id,name,mimeType,size,sha256Checksum,md5Checksum,version,headRevisionId,"
    "parents,trashed,modifiedTime,ownedByMe,shared,appProperties,"
    "inheritedPermissionsDisabled,permissions(id,type,role,view,deleted),"
    "capabilities(canAddChildren,canListChildren,canShare,canDisableInheritedPermissions)"
)


def utc_now():
    return datetime.now(timezone.utc).isoformat()


class DriveTransferError(RuntimeError):
    """An exact object could not receive a valid preservation proof."""


class DrivePrivacyError(DriveTransferError):
    """Private originals do not have an established private destination."""


class DriveApiError(DriveTransferError):
    def __init__(self, status, reason):
        self.status = int(status)
        self.reason = reason
        super().__init__(f"Drive API HTTP {self.status} ({reason})")


class _SameHostRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        if urllib.parse.urlsplit(new_url).netloc != "www.googleapis.com":
            raise DriveTransferError("Drive API attempted a redirect outside its metadata host")
        return super().redirect_request(request, response, code, message, headers, new_url)


def _validated_identifier(value):
    value = str(value)
    if not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise DriveTransferError("Invalid Drive file or folder identifier")
    return value


def _relative_parts(value, *, allow_empty=False):
    value = str(value)
    if value in {"", "."} and allow_empty:
        return ()
    path = PurePosixPath(value)
    if (not value or path.is_absolute() or ".." in path.parts
            or any(character in value for character in ("\x00", "\n", "\r", "\\"))
            or not path.parts):
        raise DriveTransferError("Expected a safe relative Drive path")
    return path.parts


def _file_identity(path):
    value = os.stat(path, follow_symlinks=False)
    if not stat.S_ISREG(value.st_mode):
        raise DriveTransferError("Upload source must be an ordinary regular file")
    return (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns, value.st_ctime_ns)


class DriveTransfer:
    """Use an existing rclone remote without changing its configuration.

    Share ``work_directory`` between worker processes. Destination creation and
    identical upload names are coordinated with per-purpose filesystem locks.
    A progress callback receives dictionaries and never receives secret output.
    ``begin_verification_epoch`` starts a new current-metadata check operation.
    """

    def __init__(self, remote_name, folder_id, work_directory, progress_callback=None):
        self.remote_name = str(remote_name).removesuffix(":")
        if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", self.remote_name):
            raise DriveTransferError("Invalid rclone remote name")
        self.folder_id = _validated_identifier(folder_id)
        self.work_directory = Path(work_directory).expanduser().resolve()
        self.work_directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.progress_callback = progress_callback
        self.rclone = shutil.which("rclone")
        if not self.rclone:
            raise DriveTransferError("rclone is not installed or is absent from PATH")
        identity = hashlib.sha256((self.remote_name + "\0" + self.folder_id).encode()).hexdigest()[:20]
        self.catalog_path = self.work_directory / f"drive-destinations-{identity}.json"
        self.lock_prefix = identity
        self._configuration_path = None
        self._access_token = None
        self._token_expiry = 0.0
        self._token_lock = threading.RLock()
        self._cache_lock = threading.RLock()
        self._opener = urllib.request.build_opener(_SameHostRedirect())
        self._folder_metadata = {}
        self._epoch_metadata = {}
        self._proof_cache = {}

    def _emit(self, **event):
        if self.progress_callback:
            self.progress_callback({"utc": utc_now(), **event})

    @contextmanager
    def _file_lock(self, purpose):
        name = hashlib.sha256(purpose.encode()).hexdigest()[:24]
        path = self.work_directory / f"drive-{self.lock_prefix}-{name}.lock"
        descriptor = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX)
            yield
        finally:
            fcntl.flock(descriptor, fcntl.LOCK_UN)
            os.close(descriptor)

    def _small_rclone(self, arguments, *, timeout=120):
        try:
            result = subprocess.run(
                [self.rclone, *arguments], stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout,
                text=True, check=False,
            )
        except subprocess.TimeoutExpired:
            raise DriveTransferError("Rclone metadata/configuration command timed out") from None
        except OSError:
            raise DriveTransferError("Rclone metadata/configuration command could not start") from None
        if result.returncode:
            # Do not echo a configuration command's captured output.
            raise DriveTransferError(f"Rclone metadata/configuration command exited with code {result.returncode}")
        return result.stdout

    def _read_private_configuration(self):
        if self._configuration_path is None:
            configured = os.environ.get("RCLONE_CONFIG")
            if configured:
                self._configuration_path = Path(configured).expanduser()
            else:
                output = self._small_rclone(["config", "file"], timeout=30)
                lines = [line.strip() for line in output.splitlines() if line.strip()]
                if not lines:
                    raise DriveTransferError("Rclone did not identify its private configuration file")
                self._configuration_path = Path(lines[-1]).expanduser()
        parser = configparser.RawConfigParser(interpolation=None)
        try:
            with self._configuration_path.open("r", encoding="utf-8") as stream:
                parser.read_file(stream)
        except (OSError, configparser.Error):
            # Selected-remote output is captured internally for encrypted configs.
            text = self._small_rclone(["config", "show", self.remote_name], timeout=30)
            parser = configparser.RawConfigParser(interpolation=None)
            try:
                parser.read_string(text)
            except configparser.Error:
                raise DriveTransferError("The selected private rclone configuration could not be read") from None
        if not parser.has_section(self.remote_name):
            raise DriveTransferError(f"Rclone remote {self.remote_name!r} is not configured")
        section = parser[self.remote_name]
        if section.get("type") != "drive":
            raise DriveTransferError("The selected rclone remote is not Google Drive")
        if section.get("root_folder_id", "").strip() != self.folder_id:
            raise DriveTransferError("Rclone root_folder_id differs from the approved destination")
        try:
            token = json.loads(section.get("token", "{}"))
            access_token = token.get("access_token")
            if not isinstance(access_token, str) or not access_token:
                raise ValueError
            expiry = token.get("expiry", "")
            token_expiry = datetime.fromisoformat(expiry.replace("Z", "+00:00")).timestamp() if expiry else 0.0
        except (ValueError, TypeError, AttributeError):
            raise DriveTransferError("The selected rclone remote has no usable saved OAuth token") from None
        return access_token, token_expiry

    def _authorization(self, *, reload=False):
        with self._token_lock:
            if reload or not self._access_token or self._token_expiry <= time.time() + 60:
                access_token, expiry = self._read_private_configuration()
                if expiry <= time.time() + 60:
                    # Rclone owns token refresh and atomic config writes, including
                    # when several upload processes share this configuration.
                    self._small_rclone(["about", self.remote_name + ":", "--json"], timeout=120)
                    access_token, expiry = self._read_private_configuration()
                self._access_token, self._token_expiry = access_token, expiry
            return self._access_token

    def _request(self, method, route, *, parameters=None, body=None):
        if not route.startswith("/files") or "?" in route or ".." in route:
            raise DriveTransferError("Unsupported Drive metadata route")
        url = DRIVE_API + route
        if parameters:
            url += "?" + urllib.parse.urlencode(parameters)
        payload = None if body is None else json.dumps(body, separators=(",", ":")).encode()
        reloaded = False
        for attempt in range(4):
            headers = {"Authorization": "Bearer " + self._authorization(), "Accept": "application/json",
                       "User-Agent": "SubstanceNet-storage-cleanup"}
            if payload is not None:
                headers["Content-Type"] = "application/json"
            request = urllib.request.Request(url, data=payload, headers=headers, method=method)
            try:
                with self._opener.open(request, timeout=120) as response:
                    return json.load(response)
            except urllib.error.HTTPError as error:
                status = error.code
                reason = "request_failed"
                try:
                    document = json.loads(error.read(65536))
                    failures = document.get("error", {}).get("errors", [])
                    candidate = failures[0].get("reason", "request_failed") if failures else "request_failed"
                    if isinstance(candidate, str) and re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", candidate):
                        reason = candidate
                except (ValueError, TypeError, AttributeError):
                    pass
                if status == 401 and not reloaded:
                    previous = self._access_token
                    self._authorization(reload=True)
                    reloaded = True
                    if self._access_token != previous:
                        continue
                retryable = status in {429, 500, 502, 503, 504} or reason in {"rateLimitExceeded", "userRateLimitExceeded", "backendError"}
                if method in {"GET", "PATCH"} and retryable and attempt < 3:
                    time.sleep(min(2 ** attempt, 8))
                    continue
                raise DriveApiError(status, reason) from None
            except (urllib.error.URLError, TimeoutError, OSError):
                if method in {"GET", "PATCH"} and attempt < 3:
                    time.sleep(min(2 ** attempt, 8))
                    continue
                raise DriveTransferError("Drive metadata request failed at the network layer") from None
        raise DriveTransferError("Drive metadata request did not complete")

    def _metadata(self, file_id):
        return self._request("GET", "/files/" + _validated_identifier(file_id),
                             parameters={"fields": FILE_FIELDS, "supportsAllDrives": "true"})

    def _permissions(self, metadata):
        if isinstance(metadata.get("permissions"), list) and metadata["permissions"]:
            return metadata["permissions"]
        result = []
        token = None
        while True:
            parameters = {"fields": "nextPageToken,permissions(id,type,role,view,deleted)",
                          "supportsAllDrives": "true", "pageSize": 100}
            if token:
                parameters["pageToken"] = token
            page = self._request("GET", "/files/" + _validated_identifier(metadata["id"]) + "/permissions",
                                 parameters=parameters)
            result.extend(page.get("permissions", []))
            token = page.get("nextPageToken")
            if not token:
                return result

    def _privacy_evidence(self, metadata):
        try:
            permissions = self._permissions(metadata)
        except DriveTransferError as error:
            return {"private": False, "privacy_verified": False, "privacy_reason": str(error)}
        effective = [permission for permission in permissions
                     if not permission.get("deleted") and permission.get("view") != "metadata"]
        broad = sorted({permission.get("type") for permission in effective
                        if permission.get("type") in {"anyone", "domain"}})
        verified = bool(effective)
        return {"private": verified and not broad, "privacy_verified": verified,
                "broad_permission_types": broad, "permission_count": len(effective),
                "inherited_permissions_disabled": bool(metadata.get("inheritedPermissionsDisabled")),
                "privacy_method": "Drive effective permission metadata"}

    def folder_info(self):
        metadata = self._metadata(self.folder_id)
        if metadata.get("trashed") or metadata.get("mimeType") != FOLDER_MIME_TYPE:
            raise DriveTransferError("The approved destination is unavailable or is not a folder")
        if not metadata.get("capabilities", {}).get("canAddChildren"):
            raise DriveTransferError("The authenticated account cannot add files to the approved folder")
        self._folder_metadata[self.folder_id] = metadata
        return {"folder_id": self.folder_id, "name": metadata.get("name"), "can_add_children": True,
                "checked_utc": utc_now(), **self._privacy_evidence(metadata)}

    def _load_catalog(self):
        if self.catalog_path.exists():
            try:
                result = json.loads(self.catalog_path.read_text())
            except (OSError, ValueError):
                raise DriveTransferError("The private Drive destination catalog is unreadable") from None
            if result.get("remote_name") != self.remote_name or result.get("root_folder_id") != self.folder_id:
                raise DriveTransferError("The private Drive destination catalog identifies another destination")
            return result
        return {"version": 1, "remote_name": self.remote_name, "root_folder_id": self.folder_id, "folders": {}}

    def _save_catalog(self, catalog):
        temporary = self.catalog_path.with_name(self.catalog_path.name + "." + uuid.uuid4().hex + ".tmp")
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                json.dump(catalog, stream, indent=2, sort_keys=True)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.catalog_path)
        finally:
            temporary.unlink(missing_ok=True)

    def _find_named(self, parent_id, name, *, folders_only=False, private_marker=False):
        escaped = name.replace("\\", "\\\\").replace("'", "\\'")
        query = f"'{_validated_identifier(parent_id)}' in parents and name = '{escaped}' and trashed = false"
        if folders_only:
            query += f" and mimeType = '{FOLDER_MIME_TYPE}'"
        if private_marker:
            query += " and appProperties has { key='substancenet_private_cleanup' and value='1' }"
        found = []
        token = None
        while True:
            parameters = {"q": query, "fields": "nextPageToken,files(" + FILE_FIELDS + ")", "pageSize": 100,
                          "supportsAllDrives": "true", "includeItemsFromAllDrives": "true"}
            if token:
                parameters["pageToken"] = token
            page = self._request("GET", "/files", parameters=parameters)
            found.extend(page.get("files", []))
            token = page.get("nextPageToken")
            if not token:
                return found

    def _ensure_folder_locked(self, catalog, parent_id, name, *, limited=False):
        key = parent_id + "\0" + name + ("\0private" if limited else "")
        entry = catalog["folders"].get(key)
        metadata = None
        if entry:
            try:
                metadata = self._metadata(entry["folder_id"])
            except DriveApiError as error:
                if error.status != 404:
                    raise
        if metadata is None and not entry:
            found = self._find_named(parent_id, name, folders_only=True, private_marker=limited)
            if len(found) > 1:
                raise DriveTransferError("Duplicate destination folders require a stable folder ID")
            if found:
                metadata = found[0]
                entry = {"folder_id": metadata["id"], "parent_id": parent_id, "name": name}
        if metadata is None:
            if not entry:
                generated = self._request("GET", "/files/generateIds", parameters={"count": 1, "space": "drive"})
                identifiers = generated.get("ids", [])
                if len(identifiers) != 1:
                    raise DriveTransferError("Drive did not reserve a destination folder ID")
                entry = {"folder_id": _validated_identifier(identifiers[0]), "parent_id": parent_id, "name": name}
                catalog["folders"][key] = entry
                self._save_catalog(catalog)
            body = {"id": entry["folder_id"], "name": name, "mimeType": FOLDER_MIME_TYPE, "parents": [parent_id]}
            if limited:
                body["appProperties"] = {"substancenet_private_cleanup": "1"}
            try:
                metadata = self._request("POST", "/files", parameters={"fields": FILE_FIELDS, "supportsAllDrives": "true"}, body=body)
            except DriveTransferError as error:
                # An uncertain create is reconciled by its reserved ID. Never
                # create another folder blindly after a lost response. A clear
                # permission/validation rejection retains its original cause.
                if isinstance(error, DriveApiError) and error.status not in {408, 409, 500, 502, 503, 504}:
                    raise
                try:
                    metadata = self._metadata(entry["folder_id"])
                except DriveApiError as lookup_error:
                    if lookup_error.status == 404:
                        raise error
                    raise
        if (metadata.get("trashed") or metadata.get("mimeType") != FOLDER_MIME_TYPE
                or parent_id not in metadata.get("parents", []) or metadata.get("name") != name):
            raise DriveTransferError("Recorded destination folder identity changed")
        if not metadata.get("capabilities", {}).get("canAddChildren"):
            raise DriveTransferError("Cannot write into a required destination folder")
        if limited:
            if not metadata.get("inheritedPermissionsDisabled"):
                if not metadata.get("capabilities", {}).get("canDisableInheritedPermissions"):
                    raise DrivePrivacyError("The account cannot make the quarantine destination a limited-access folder")
                self._request("PATCH", "/files/" + metadata["id"],
                              parameters={"fields": "id,inheritedPermissionsDisabled", "supportsAllDrives": "true"},
                              body={"inheritedPermissionsDisabled": True})
                metadata = self._metadata(metadata["id"])
            privacy = self._privacy_evidence(metadata)
            if not metadata.get("inheritedPermissionsDisabled") or not privacy.get("private"):
                raise DrivePrivacyError("The limited-access quarantine folder still lacks verified private content access")
        catalog["folders"][key] = {"folder_id": metadata["id"], "parent_id": parent_id, "name": name}
        self._save_catalog(catalog)
        self._folder_metadata[metadata["id"]] = metadata
        return metadata

    def ensure_private_destination(self):
        if self.folder_id not in self._folder_metadata:
            self.folder_info()
        with self._file_lock("destination-folders"):
            catalog = self._load_catalog()
            metadata = self._ensure_folder_locked(catalog, self.folder_id, PRIVATE_FOLDER_NAME, limited=True)
        return {"folder_id": metadata["id"], "root_folder_id": self.folder_id,
                "relative_path": PRIVATE_FOLDER_NAME, "private": True,
                "inherited_permissions_disabled": True}

    def ensure_directory(self, relative_directory, private=False):
        parts = _relative_parts(relative_directory, allow_empty=True)
        if self.folder_id not in self._folder_metadata:
            self.folder_info()
        base = self.ensure_private_destination() if private else {
            "folder_id": self.folder_id, "relative_path": "", "private": False,
        }
        current = base["folder_id"]
        with self._file_lock("destination-folders"):
            catalog = self._load_catalog()
            for name in parts:
                cache_key = current + "\0" + name
                cached = catalog["folders"].get(cache_key)
                if not private and cached and cached["folder_id"] in self._folder_metadata:
                    current = cached["folder_id"]
                else:
                    current = self._ensure_folder_locked(catalog, current, name)["id"]
            if private:
                # A previously created descendant can have its own broad
                # permission even when its limited-access ancestor is private.
                # Check the actual upload parent before sending any payload.
                metadata = self._metadata(current)
                if not self._privacy_evidence(metadata).get("private"):
                    raise DrivePrivacyError("The exact quarantine upload folder lacks verified private content access")
        relative = "/".join(filter(None, (base["relative_path"], *parts)))
        return {"folder_id": current, "root_folder_id": self.folder_id, "relative_path": relative, "private": bool(private)}

    def begin_verification_epoch(self):
        """Refresh each distinct Drive object once during the next operation."""
        with self._cache_lock:
            self._epoch_metadata.clear()
            self._proof_cache.clear()

    def verify_file(self, file_id, size_bytes, sha256, md5=None):
        file_id = _validated_identifier(file_id)
        size_bytes = int(size_bytes)
        sha256 = str(sha256).lower()
        md5 = str(md5).lower() if md5 else None
        if size_bytes < 0 or not re.fullmatch(r"[0-9a-f]{64}", sha256):
            raise DriveTransferError("A valid source size and SHA-256 digest are required")
        if md5 is not None and not re.fullmatch(r"[0-9a-f]{32}", md5):
            raise DriveTransferError("Invalid recorded MD5 digest")
        with self._cache_lock:
            if file_id not in self._epoch_metadata:
                self._epoch_metadata[file_id] = self._metadata(file_id)
            metadata = self._epoch_metadata[file_id]
            version = str(metadata.get("version", ""))
            key = (file_id, version, size_bytes, sha256, md5)
            if key in self._proof_cache:
                return dict(self._proof_cache[key])
            if metadata.get("trashed") or str(metadata.get("mimeType", "")).startswith("application/vnd.google-apps."):
                raise DriveTransferError("Drive preservation object is trashed or is not stored binary content")
            try:
                remote_size = int(metadata["size"])
            except (KeyError, ValueError, TypeError):
                raise DriveTransferError("Drive metadata omitted the content size") from None
            if remote_size != size_bytes:
                raise DriveTransferError("Drive object size differs from the recorded source")
            remote_sha256 = metadata.get("sha256Checksum")
            remote_md5 = metadata.get("md5Checksum")
            if remote_sha256:
                if str(remote_sha256).lower() != sha256:
                    raise DriveTransferError("Drive SHA-256 differs from the recorded source")
                method = "drive_api_sha256"
            elif md5 and remote_md5:
                if str(remote_md5).lower() != md5:
                    raise DriveTransferError("Drive MD5 differs from the recorded source")
                method = "drive_api_md5"
            else:
                raise DriveTransferError("Drive has no matching available checksum; retain the local object")
            if md5 and remote_md5 and str(remote_md5).lower() != md5:
                raise DriveTransferError("Drive MD5 differs from the recorded source")
            revision = metadata.get("headRevisionId")
            if not version and not revision:
                raise DriveTransferError("Drive metadata omitted its version and revision identity")
            proof = {"kind": "drive", "file_id": file_id, "size_bytes": size_bytes, "sha256": sha256,
                     "version": version, "head_revision_id": revision, "verification_method": method,
                     "verified_utc": utc_now(), "url": f"https://drive.google.com/file/d/{file_id}/view",
                     "parents": metadata.get("parents", []), **self._privacy_evidence(metadata)}
            if remote_md5:
                proof["md5"] = str(remote_md5).lower()
            self._proof_cache[key] = proof
            return dict(proof)

    def _upload_process(self, source, parent_id, filename, size_bytes):
        log_name = hashlib.sha256((parent_id + "\0" + filename).encode()).hexdigest()[:20]
        log_path = self.work_directory / f"rclone-upload-{log_name}-{os.getpid()}.log"
        arguments = [self.rclone, "copyto", str(source), self.remote_name + ":" + filename,
                     "--drive-root-folder-id", parent_id, "--immutable", "--size-only", "--ignore-checksum",
                     "--drive-chunk-size", "32M", "--buffer-size", "8M", "--transfers", "1", "--checkers", "1",
                     "--retries", "3", "--low-level-retries", "5", "--timeout", "2m", "--contimeout", "30s",
                     "--stats", "30s", "--stats-one-line", "--stats-log-level", "NOTICE", "--log-level", "NOTICE",
                     "--use-json-log"]
        # The duplicate rclone checksum pass is replaced, not omitted: a
        # successful command is followed by verify_file against the supplied
        # digest. No caller receives a preservation proof before that check.
        descriptor = os.open(log_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        started = time.monotonic()
        with os.fdopen(descriptor, "wb") as output:
            process = subprocess.Popen(arguments, stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT)
            try:
                while True:
                    self._emit(stage="upload", rclone_pid=process.pid, local_path=str(source),
                               destination_name=filename, total_bytes=size_bytes,
                               elapsed_seconds=round(time.monotonic() - started, 1))
                    try:
                        return_code = process.wait(timeout=30)
                        break
                    except subprocess.TimeoutExpired:
                        continue
            except BaseException:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=15)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
                raise
        if return_code:
            raise DriveTransferError(f"Rclone upload exited with code {return_code}; private log: {log_path}")

    def upload_file(self, local_path, relative_path, expected_sha256, expected_md5=None, *, private=False):
        parts = _relative_parts(relative_path)
        source = Path(local_path).expanduser().absolute()
        before = _file_identity(source)
        size_bytes = before[2]
        if not re.fullmatch(r"[0-9a-fA-F]{64}", str(expected_sha256)):
            raise DriveTransferError("Upload requires the source SHA-256 recorded by its builder or ledger")
        if expected_md5 is not None and not re.fullmatch(r"[0-9a-fA-F]{32}", str(expected_md5)):
            raise DriveTransferError("Invalid recorded MD5 digest")
        directory = self.ensure_directory("/".join(parts[:-1]), private=private)
        parent_id, filename = directory["folder_id"], parts[-1]
        remote_relative_path = "/".join(filter(None, (directory["relative_path"], filename)))
        with self._file_lock("upload:" + parent_id + "\0" + filename):
            found = self._find_named(parent_id, filename)
            if len(found) > 1:
                raise DriveTransferError("Duplicate Drive objects share the destination name; no overwrite was attempted")
            newly_saved = not found
            if found:
                metadata = found[0]
            else:
                self._upload_process(source, parent_id, filename, size_bytes)
                if _file_identity(source) != before:
                    raise DriveTransferError("The local object changed during upload; retain it for reconciliation")
                for attempt in range(4):
                    found = self._find_named(parent_id, filename)
                    if found:
                        break
                    if attempt < 3:
                        time.sleep(2 ** attempt)
                if len(found) != 1:
                    raise DriveTransferError("The completed upload has no unique Drive file identity")
                metadata = found[0]
            with self._cache_lock:
                self._epoch_metadata[metadata["id"]] = metadata
                self._proof_cache = {key: value for key, value in self._proof_cache.items() if key[0] != metadata["id"]}
            proof = self.verify_file(metadata["id"], size_bytes, expected_sha256, expected_md5)
            if private and not proof.get("private"):
                raise DrivePrivacyError("The uploaded quarantine object has not retained private content access")
            if _file_identity(source) != before:
                raise DriveTransferError("The local object changed while its preservation proof was prepared")
            proof.update(remote_name=self.remote_name, remote_path=remote_relative_path,
                         root_folder_id=self.folder_id, parent_id=parent_id, newly_saved=newly_saved)
            self._emit(stage="upload_verified", file_id=proof["file_id"], size_bytes=size_bytes,
                       newly_saved=newly_saved, private=proof["private"])
            return proof
