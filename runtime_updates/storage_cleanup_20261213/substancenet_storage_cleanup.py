"""Preserve project files off-host before retiring verified local copies.

This is a disk-backed evidence gate, not a collection or profiling runner.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import subprocess
import tarfile
import urllib.parse
import urllib.request
import uuid
import zipfile

REPOSITORY = "LukeJamesMiller/SubstanceNet"
VERSION = 1
CHUNK = 1024 * 1024
SHARD_BYTES = 8 * 1024 * 1024
USAGE = r"""
Storage cleanup uses the installed agent's existing shell, publisher and budgets.
Set SUBSTANCENET_STORAGE_CLEANUP_CONFIG to the runner's config JSON path.
Python:
  from substancenet_storage_cleanup import StorageCleanup
  gate = StorageCleanup(config_path)
  gate.inventory()  # stat-only discovery; no census/profiling or payload download
  gate.prepare(path, destination, newly_saved=False)
  gate.prepare_archive(archive_path, destination, [{"path": local, "member": member}], newly_saved=True)
  with gate.batch_preparation():  # one durable preparation transaction per useful batch
      gate.prepare(path, destination)
  # A trusted streaming builder can register members without reading them again:
  gate.prepare_built_archive(archive_proof, [{"path": local, "member": member,
                              "sha256": digest, "identity": identity_before_copy}])
  gate.export_report(repository / 'storage' / 'cleanup' / task_key)
  # publish returned publication_paths with the agent's publish_files tool
  gate.confirm_publication(published_commit)
  gate.retire()  # only published receipts; fresh offsite identity check and local stat recheck
  gate.retain_required(paths, reason)  # operational code/control/docs, not bulk data
  gate.hold(paths, reason)             # records a specific unresolved file; others continue
Destination schemas:
  {"kind":"github_release","asset_id":123,"release_id":456}
  {"kind":"github_split","parts":[{"asset_id":123,"release_id":456,"size_bytes":100,"sha256":"..."}, ...]}
  {"kind":"git","commit":"40hex","path":"repository/relative/path"}
  {"kind":"drive","file_id":"owner-authorized-file-id"}
GitHub Releases must be published, asset uploaded, size/hash matching a current API response.
If the provider supplies no SHA-256 digest, stream and hash the remote object once per batch.
A split original is matched against ordered byte segments of the actual local file.
Git objects must occur in a confirmed origin/main ancestor. Staged or unmerged changes remain
held. Modified working-tree bytes require exact verified private Drive preservation, an
unchanged stage-zero index, and a published receipt identifying the preserved edited bytes.
Archive membership is verified against every listed local file before receipts are prepared;
only ordinary regular-file members are accepted. Do not put credentials, private runtime state,
or private logs in public archives. Use existing Release upload workers for public files;
this helper does not upload files or overwrite remote assets.
Every deletion has a restoration receipt committed on GitHub BEFORE unlinking. Git-tracked
working copies use skip-worktree, retaining their index and history. The receipt records a
restore command. Clear skip-worktree before restoration. Clean tracked bytes can be restored
from their confirmed Git content. A modified_worktree receipt instead restores the exact
bytes identified by receipt.destination; restoring HEAD is not a replacement for those edits.
CLI: --config FILE inventory|status|export --output DIR|confirm --commit SHA|retire|verify.
CLI prepare --batch FILE consumes JSONL {path,destination,newly_saved} entries. Batch workers
can call the Python API to avoid model calls per file. Errors hold only affected files.
No arbitrary data-read, total-time, file-count, or model-call allowance is added here.
The owner's run/project budget and controls remain enforced by the agent.
"""


def now():
    return datetime.now(timezone.utc).isoformat()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def digest_bytes(value):
    return hashlib.sha256(value).hexdigest()


def identity(path):
    value = os.stat(path, follow_symlinks=False)
    return stat_identity(value)


def stat_identity(value):
    return {"device": value.st_dev, "inode": value.st_ino, "size_bytes": value.st_size,
            "mtime_ns": value.st_mtime_ns, "ctime_ns": value.st_ctime_ns,
            "mode": value.st_mode, "uid": value.st_uid, "links": value.st_nlink,
            "allocated_bytes": value.st_blocks * 512}


def stable_identity(value):
    return {k: value[k] for k in ("device", "inode", "size_bytes", "mtime_ns", "ctime_ns")}


def safe_relative(value):
    path = Path(str(value))
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise ValueError("Expected a repository/archive relative path")
    return path.as_posix()


def private_name(path):
    name = Path(path).name.lower()
    return (name == ".env" or name.startswith(".env.") or name in {"id_rsa", "id_ed25519", "credentials.json", "cookies.txt"}
            or name.endswith((".pem", ".key", ".log"))
            or bool(re.search(r"(?:^|[._-])(secret|credentials|password|token|stderr|stdout)(?:[._-]|$)", name)))


def private_material(path):
    return private_name(path) or "private_quarantine" in {part.lower() for part in Path(path).parts}


class PreservationError(RuntimeError):
    pass


class CredentialSafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, newurl):
        redirected = super().redirect_request(request, fp, code, message, headers, newurl)
        if redirected is not None and urllib.parse.urlsplit(request.full_url).netloc != urllib.parse.urlsplit(newurl).netloc:
            redirected.remove_header("Authorization")
        return redirected


class RemoteClient:
    """Bounded-memory reads; credentials are never included in saved receipts."""
    def __init__(self):
        self.token = next((os.environ[n] for n in ("SUBSTANCENET_RELEASE_TOKEN", "GITHUB_TOKEN", "GH_TOKEN", "GITHUB_API_TOKEN") if os.environ.get(n)), None)

    def github_get(self, route):
        if not route.startswith("/repos/" + REPOSITORY + "/"):
            raise PreservationError("GitHub request outside the project")
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "SubstanceNet-storage-cleanup", "X-GitHub-Api-Version": "2022-11-28"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        with urllib.request.urlopen(urllib.request.Request("https://api.github.com" + route, headers=headers), timeout=120) as response:
            return json.load(response)

    @contextmanager
    def stream(self, url):
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme != "https" or parsed.hostname not in {"github.com", "api.github.com", "drive.usercontent.google.com", "drive.google.com"}:
            raise PreservationError("Unsupported durable storage host")
        headers = {"User-Agent": "SubstanceNet-storage-cleanup"}
        if parsed.hostname == "api.github.com" and self.token:
            headers.update(Authorization="Bearer " + self.token, Accept="application/octet-stream")
        with urllib.request.build_opener(CredentialSafeRedirect()).open(urllib.request.Request(url, headers=headers), timeout=120) as response:
            yield response


class StorageCleanup:
    def __init__(self, config_path, *, remote_client=None):
        self.config_path = Path(config_path).expanduser().resolve()
        self.config = json.loads(self.config_path.read_text())
        self.repository = Path(self.config["repository"]).expanduser().resolve()
        self.roots = [Path(p).expanduser().absolute() for p in self.config["roots"]]
        self.session = Path(self.config["session_directory"]).expanduser().resolve()
        self.session.mkdir(parents=True, exist_ok=True)
        self.protected = [Path(p).expanduser().absolute() for p in self.config.get("protected_paths", [])]
        self.protected += [self.session, self.repository / ".git"]
        self.db = sqlite3.connect(self.session / "storage.sqlite", timeout=60)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS files(
          path TEXT PRIMARY KEY,root TEXT,identity TEXT NOT NULL,size INTEGER NOT NULL,allocated INTEGER NOT NULL,
          device INTEGER NOT NULL,inode INTEGER NOT NULL,status TEXT NOT NULL DEFAULT 'pending',sha256 TEXT,
          hash_identity TEXT,reason TEXT,receipt_id TEXT,receipt TEXT,publication_commit TEXT,publication_path TEXT,
          newly_saved INTEGER NOT NULL DEFAULT 0,deleted_utc TEXT,reclaimed_bytes INTEGER NOT NULL DEFAULT 0);
        CREATE UNIQUE INDEX IF NOT EXISTS receipts ON files(receipt_id) WHERE receipt_id IS NOT NULL;
        CREATE INDEX IF NOT EXISTS file_receipt ON files(receipt_id) WHERE receipt_id IS NOT NULL;
        CREATE INDEX IF NOT EXISTS file_status ON files(status);
        CREATE INDEX IF NOT EXISTS file_content_inode ON files(device,inode,hash_identity) WHERE sha256 IS NOT NULL;
        CREATE TABLE IF NOT EXISTS scan_errors(path TEXT PRIMARY KEY,reason TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS exclusions(path TEXT PRIMARY KEY,reason TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS link_changes(before_identity TEXT PRIMARY KEY,after_identity TEXT NOT NULL,receipt_id TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS unpublished_file_receipts ON files(receipt_id)
          WHERE receipt IS NOT NULL AND publication_commit IS NULL;
        CREATE TABLE IF NOT EXISTS disposition_dirty(path TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS publication_shards(
          sequence INTEGER PRIMARY KEY AUTOINCREMENT,path TEXT UNIQUE NOT NULL,kind TEXT NOT NULL,
          sha256 TEXT NOT NULL,size_bytes INTEGER NOT NULL,record_count INTEGER NOT NULL,
          created_utc TEXT NOT NULL,publication_commit TEXT);
        CREATE TABLE IF NOT EXISTS publication_receipts(
          receipt_id TEXT PRIMARY KEY,shard_path TEXT NOT NULL,receipt_sha256 TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS publication_receipt_shard ON publication_receipts(shard_path);
        CREATE INDEX IF NOT EXISTS unpublished_shards ON publication_shards(sequence)
          WHERE publication_commit IS NULL;
        CREATE TABLE IF NOT EXISTS confirmed_receipts(
          receipt_id TEXT NOT NULL,publication_commit TEXT NOT NULL,publication_path TEXT NOT NULL,
          receipt_sha256 TEXT NOT NULL,
          PRIMARY KEY(receipt_id,publication_commit,publication_path));
        CREATE TRIGGER IF NOT EXISTS files_disposition_insert AFTER INSERT ON files BEGIN
          INSERT OR IGNORE INTO disposition_dirty(path) VALUES(NEW.path);
        END;
        CREATE TRIGGER IF NOT EXISTS files_disposition_update
          AFTER UPDATE OF status,size,sha256,reason,receipt_id,publication_commit,publication_path,deleted_utc,reclaimed_bytes ON files
          WHEN OLD.status IS NOT NEW.status OR OLD.size IS NOT NEW.size OR OLD.sha256 IS NOT NEW.sha256
            OR OLD.reason IS NOT NEW.reason OR OLD.receipt_id IS NOT NEW.receipt_id
            OR OLD.publication_commit IS NOT NEW.publication_commit OR OLD.publication_path IS NOT NEW.publication_path
            OR OLD.deleted_utc IS NOT NEW.deleted_utc OR OLD.reclaimed_bytes IS NOT NEW.reclaimed_bytes
        BEGIN
          INSERT OR IGNORE INTO disposition_dirty(path) VALUES(NEW.path);
        END;
        """)
        self.client = remote_client or RemoteClient()
        self.remote_cache = {}
        self.git_verified = set()
        self.git_trees = {}
        self.git_tree_modes = {}
        self.git_indexes = {}
        self.git_heads = {}
        self.git_fetched = False
        self.receipt_cache = None
        self._preparation_depth = 0
        self.drive_transfer = None
        self._setdefault("created_utc", now())
        self._setdefault("inventory_complete", False)
        self._setdefault("filesystems_before", self._filesystems())
        self.db.commit()

    def close(self):
        reader = getattr(self, "_blob_reader", None)
        if reader is not None:
            reader.stdin.close()
            reader.stdout.close()
            try:
                reader.wait(timeout=5)
            except subprocess.TimeoutExpired:
                reader.kill()
                reader.wait()
        self.db.close()

    def _commit_preparation(self):
        if self._preparation_depth == 0:
            self.db.commit()

    @contextmanager
    def batch_preparation(self):
        """Commit a preparation batch together; never batch across an unlink gate."""
        name = "cleanup_preparation_" + str(self._preparation_depth)
        self.db.execute("SAVEPOINT " + name)
        self._preparation_depth += 1
        try:
            yield self
        except BaseException:
            self.db.execute("ROLLBACK TO SAVEPOINT " + name)
            self.db.execute("RELEASE SAVEPOINT " + name)
            raise
        else:
            self.db.execute("RELEASE SAVEPOINT " + name)
        finally:
            self._preparation_depth -= 1

    def _set(self, key, value):
        self.db.execute("INSERT OR REPLACE INTO meta VALUES (?,?)", (key, canonical(value)))

    def _setdefault(self, key, value):
        self.db.execute("INSERT OR IGNORE INTO meta VALUES (?,?)", (key, canonical(value)))

    def _get(self, key, default=None):
        row = self.db.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def _filesystems(self):
        results = []
        seen = set()
        for root in self.roots:
            if root.exists():
                value = root.stat()
                if value.st_dev not in seen:
                    info = os.statvfs(root)
                    results.append({"path": str(root), "device": value.st_dev, "free_bytes": info.f_bavail * info.f_frsize,
                                    "total_bytes": info.f_blocks * info.f_frsize})
                    seen.add(value.st_dev)
        return results

    def _is_protected(self, path):
        return any(path == p or path.is_relative_to(p) for p in self.protected) or ".git" in path.parts

    def _safe_path(self, path):
        path = Path(path).expanduser()
        if ".." in path.parts:
            raise PreservationError("Parent-directory traversal is not allowed")
        path = Path(os.path.abspath(path))
        if not any(path.is_relative_to(root) and path != root for root in self.roots) or self._is_protected(path):
            raise PreservationError("File is outside the cleanup scope or protected: " + str(path))
        for parent in [path, *path.parents]:
            if parent.is_symlink():
                raise PreservationError("Symbolic links are not followed: " + str(path))
        if path.exists() and not stat.S_ISREG(identity(path)["mode"]):
            raise PreservationError("Only ordinary files can be retired: " + str(path))
        return path

    def _identity_matches(self, expected, current):
        previous, target = canonical(stable_identity(expected)), canonical(stable_identity(current))
        seen = set()
        while previous != target:
            if previous in seen:
                return False
            seen.add(previous)
            change = self.db.execute("SELECT after_identity FROM link_changes WHERE before_identity=?", (previous,)).fetchone()
            if change is None:
                return False
            previous = change[0]
        return True

    def inventory(self):
        self.db.execute("DELETE FROM scan_errors")
        self.db.execute("DELETE FROM exclusions")
        self._set("inventory_complete", False)
        self.db.commit()
        scanned = 0
        seen_roots = []
        covered_roots = []
        alias_targets = {}
        for candidate in self.roots:
            try:
                if candidate.is_symlink():
                    alias_targets[candidate] = candidate.resolve(strict=True)
                elif candidate.is_dir() and candidate.resolve(strict=True) == candidate:
                    covered_roots.append(candidate)
            except (OSError, RuntimeError):
                continue
        target_directories = set(alias_targets.values())
        inventoried_targets = set()
        covered_aliases = []
        for root in sorted(self.roots, key=lambda p: len(p.parts)):
            if any(root == previous or root.is_relative_to(previous) for previous in seen_roots):
                continue
            seen_roots.append(root)
            if root.is_symlink():
                try:
                    target = alias_targets.get(root)
                    covered = target is not None and target.is_dir() and any(
                        target == other or target.is_relative_to(other) for other in covered_roots if other != root)
                except (OSError, RuntimeError):
                    target, covered = None, False
                if covered:
                    covered_aliases.append((root, target))
                else:
                    reason = ("Configured root symbolic link has no valid directory target" if target is None or not target.is_dir()
                              else "Configured root symbolic-link target is outside the declared real roots: " + str(target))
                    self.db.execute("INSERT OR REPLACE INTO scan_errors VALUES (?,?)", (str(root), reason))
                continue
            if not root.exists():
                self.db.execute("INSERT OR REPLACE INTO exclusions VALUES (?,?)", (str(root), "Configured optional root is absent"))
                continue
            def failed(error):
                self.db.execute("INSERT OR REPLACE INTO scan_errors VALUES (?,?)", (str(error.filename or root), type(error).__name__))
            for directory, directories, filenames in os.walk(root, followlinks=False, onerror=failed):
                directory = Path(directory)
                if directory in target_directories:
                    inventoried_targets.add(directory)
                allowed = []
                for name in directories:
                    candidate = directory / name
                    reason = None
                    if candidate.name == "lost+found" and directory == root:
                        reason = "Filesystem recovery directory; not project data"
                    elif candidate.is_symlink():
                        reason = "Symbolic-link directory; target not traversed"
                    elif self._is_protected(candidate):
                        reason = "Operational or Git-internal protected directory"
                    if reason:
                        self.db.execute("INSERT OR REPLACE INTO exclusions VALUES (?,?)", (str(candidate), reason))
                    else:
                        allowed.append(name)
                directories[:] = allowed
                for name in filenames:
                    path = directory / name
                    if self._is_protected(path) or path.is_symlink():
                        self.db.execute("INSERT OR REPLACE INTO exclusions VALUES (?,?)", (str(path), "Protected file or symbolic link"))
                        continue
                    try:
                        value = identity(path)
                        if not stat.S_ISREG(value["mode"]):
                            self.db.execute("INSERT OR REPLACE INTO exclusions VALUES (?,?)", (str(path), "Non-regular filesystem entry"))
                            continue
                        old = self.db.execute("SELECT identity,status FROM files WHERE path=?", (str(path),)).fetchone()
                        encoded = canonical(value)
                        if old is None:
                            self.db.execute("INSERT INTO files(path,root,identity,size,allocated,device,inode,status) VALUES (?,?,?,?,?,?,?,'pending')",
                                            (str(path), str(root), encoded, value["size_bytes"], value["allocated_bytes"], value["device"], value["inode"]))
                        elif not self._identity_matches(json.loads(old["identity"]), value):
                            self.db.execute("UPDATE files SET identity=?,size=?,allocated=?,device=?,inode=?,status='pending',sha256=NULL,hash_identity=NULL,reason='File changed or was recreated',receipt_id=NULL,receipt=NULL,publication_commit=NULL,publication_path=NULL,newly_saved=0,deleted_utc=NULL,reclaimed_bytes=0 WHERE path=?",
                                            (encoded, value["size_bytes"], value["allocated_bytes"], value["device"], value["inode"], str(path)))
                        scanned += 1
                        if scanned % 1000 == 0:
                            self.db.commit()
                    except OSError as error:
                        failed(error)
        # A lexical prefix alone is not coverage: the target may have been pruned
        # by a protected-directory rule or never reached after a traversal error.
        excluded_directories = [(Path(row["path"]), row["reason"]) for row in self.db.execute(
            "SELECT path,reason FROM exclusions")]
        for root, target in covered_aliases:
            if target in inventoried_targets:
                reason = "Configured root aliases an already inventoried directory: " + str(target)
            else:
                exclusion = next((reason for path, reason in excluded_directories
                                  if target == path or target.is_relative_to(path)), None)
                if exclusion is None and self._is_protected(target):
                    exclusion = "Operational or Git-internal protected directory"
                if exclusion is None:
                    self.db.execute("INSERT OR REPLACE INTO scan_errors VALUES (?,?)", (
                        str(root), "Configured root target was not reached during the declared real-root inventory: " + str(target)))
                    continue
                reason = "Configured root aliases an excluded directory: " + str(target) + "; " + exclusion
            self.db.execute("INSERT OR REPLACE INTO exclusions VALUES (?,?)", (str(root), reason))
        # An unexplained disappearance is not proof of preservation.
        for row in self.db.execute("SELECT path,status FROM files WHERE status!='deleted'"):
            if not Path(row["path"]).exists():
                if row["status"] == "unlinking":
                    proof_row = self.db.execute("SELECT * FROM files WHERE path=?", (row["path"],)).fetchone()
                    try:
                        self._published_receipt(proof_row)
                        receipt = json.loads(proof_row["receipt"])
                        self._destination(receipt["destination"], receipt["size_bytes"], receipt["sha256"])
                        self.db.execute("UPDATE files SET status='deleted',deleted_utc=?,reason='Recovered absence after a durable published unlink intent; reclaimed allocation not asserted' WHERE path=?", (now(), row["path"]))
                    except (OSError, ValueError, PreservationError, KeyError) as error:
                        self.db.execute("UPDATE files SET status='held',reason=? WHERE path=?", ("Interrupted unlink reconciliation: " + type(error).__name__, row["path"]))
                else:
                    self.db.execute("UPDATE files SET status='held',reason='File disappeared without a recorded deletion receipt' WHERE path=?", (row["path"],))
            elif row["status"] == "unlinking":
                self.db.execute("UPDATE files SET status='authorized',reason='Resuming durable unlink intent' WHERE path=?", (row["path"],))
        self._set("inventory_complete", not bool(self.db.execute("SELECT 1 FROM scan_errors LIMIT 1").fetchone()))
        self._set("inventory_utc", now())
        self.db.commit()
        return self.summarize()

    def _row(self, path):
        path = self._safe_path(path)
        row = self.db.execute("SELECT * FROM files WHERE path=?", (str(path),)).fetchone()
        if row is None:
            raise PreservationError("File has not been inventoried: " + str(path))
        return row

    def _hash(self, path):
        row = self._row(path)
        before = identity(path)
        if not self._identity_matches(json.loads(row["identity"]), before):
            raise PreservationError("File changed after inventory; refresh inventory before preserving it")
        key = canonical(stable_identity(before))
        if row["sha256"] and row["hash_identity"] and self._identity_matches(json.loads(row["hash_identity"]), before):
            if row["identity"] != canonical(before) or row["hash_identity"] != key:
                self.db.execute("UPDATE files SET identity=?,hash_identity=? WHERE path=?", (canonical(before), key, str(path)))
                self._commit_preparation()
            return row["sha256"], before
        # Reuse a current hash of the same physical inode, not a filename or size match.
        other = self.db.execute("SELECT sha256 FROM files WHERE device=? AND inode=? AND hash_identity=? AND sha256 IS NOT NULL LIMIT 1", (before["device"], before["inode"], key)).fetchone()
        if other:
            self.db.execute("UPDATE files SET identity=?,sha256=?,hash_identity=? WHERE path=?", (canonical(before), other[0], key, str(path)))
            self._commit_preparation()
            return other[0], before
        checksum = hashlib.sha256()
        with Path(path).open("rb") as stream:
            while block := stream.read(CHUNK):
                checksum.update(block)
        if stable_identity(identity(path)) != stable_identity(before):
            raise PreservationError("File changed while hashing")
        value = checksum.hexdigest()
        self.db.execute("UPDATE files SET sha256=?,hash_identity=? WHERE path=?", (value, key, str(path)))
        self._commit_preparation()
        return value, before

    def _stream_digest(self, url, expected_size):
        count = 0
        checksum = hashlib.sha256()
        with self.client.stream(url) as stream:
            while block := stream.read(CHUNK):
                count += len(block)
                if count > expected_size:
                    raise PreservationError("Remote content is larger than its expected size")
                checksum.update(block)
        if count != expected_size:
            raise PreservationError("Remote content size differs from local content")
        return checksum.hexdigest()

    def _github_asset(self, asset_id, release_id, expected_size, expected_sha):
        asset_id, release_id = int(asset_id), int(release_id)
        key = ("github_release", asset_id, release_id, expected_size, expected_sha)
        if key in self.remote_cache:
            return self.remote_cache[key]
        base = "/repos/" + REPOSITORY
        release_key = ("release", release_id)
        release = self.remote_cache.get(release_key)
        if release is None:
            release = self.client.github_get(f"{base}/releases/{release_id}")
            if release.get("id") != release_id or release.get("draft") is not False or not release.get("published_at"):
                raise PreservationError("Release is not a confirmed published durable destination")
            members = {}
            page = 1
            # The dedicated assets route avoids relying on an abbreviated release listing.
            while True:
                assets = self.client.github_get(f"{base}/releases/{release_id}/assets?per_page=100&page={page}")
                members.update({int(a["id"]): a for a in assets})
                if len(assets) < 100:
                    break
                page += 1
            release = {**release, "_members": members}
            self.remote_cache[release_key] = release
        if asset_id not in release["_members"]:
            raise PreservationError("Asset is absent from the stated published release")
        asset = release["_members"][asset_id]
        if asset.get("id") != asset_id or asset.get("state") != "uploaded" or asset.get("size") != expected_size:
            raise PreservationError("Remote asset identity, uploaded state, or size does not match")
        remote_digest = asset.get("digest")
        if remote_digest:
            if remote_digest != "sha256:" + expected_sha:
                raise PreservationError("Remote SHA-256 differs from local content")
        else:
            actual = self._stream_digest("https://api.github.com" + base + f"/releases/assets/{asset_id}", expected_size)
            if actual != expected_sha:
                raise PreservationError("Downloaded remote SHA-256 differs from local content")
        value = {"kind": "github_release", "repository": REPOSITORY, "asset_id": asset_id, "release_id": release_id,
                 "release_tag": release["tag_name"], "url": asset.get("browser_download_url"),
                 "size_bytes": expected_size, "sha256": expected_sha, "verified_utc": now()}
        self.remote_cache[key] = value
        return value

    def _git(self, *arguments, cwd=None, check=True, environment=None):
        result = subprocess.run(["git", "-C", str(cwd or self.repository), *map(str, arguments)],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, env=environment)
        if check and result.returncode:
            raise PreservationError("Git verification failed: " + " ".join(map(str, arguments[:3])))
        return result

    def _published_commit(self, commit):
        if not re.fullmatch(r"[0-9a-f]{40,64}", str(commit)):
            raise PreservationError("A full commit object ID is required")
        if commit in self.git_verified:
            return
        remote = self._git("remote", "get-url", "origin").stdout.decode().strip()
        if re.fullmatch(r"(?:git@)?github\.com:" + re.escape(REPOSITORY) + r"(?:\.git)?", remote):
            accepted = True
        else:
            parsed = urllib.parse.urlsplit(remote)
            accepted = (parsed.scheme in {"https", "ssh"} and parsed.hostname == "github.com"
                        and parsed.path.strip("/").removesuffix(".git") == REPOSITORY)
        if not accepted:
            raise PreservationError("Origin is not the established SubstanceNet repository")
        if not self.git_fetched:
            environment = dict(os.environ)
            try:
                from substancenet_census_auth import census_git_authentication
            except ImportError:
                # The standalone helper can still use a previously configured Git credential helper/SSH.
                environment.setdefault("GIT_TERMINAL_PROMPT", "0")
                self._git("fetch", "--no-tags", "origin", "main", environment=environment)
            else:
                with census_git_authentication(self.repository, environment=environment):
                    self._git("fetch", "--no-tags", "origin", "main", environment=environment)
            self.git_fetched = True
        if self._git("merge-base", "--is-ancestor", commit, "refs/remotes/origin/main", check=False).returncode:
            raise PreservationError("Receipt/object commit is not confirmed on origin/main")
        self.git_verified.add(commit)

    def _destination(self, proof, size, checksum, path=None, *, preparing=False):
        kind = proof.get("kind")
        if kind == "github_release":
            return self._github_asset(proof["asset_id"], proof["release_id"], size, checksum)
        if kind == "github_split":
            parts = proof.get("parts", [])
            if not parts or sum(int(p["size_bytes"]) for p in parts) != size:
                raise PreservationError("Split parts do not cover the full original size")
            normalized = []
            if preparing:
                if path is None:
                    raise PreservationError("Ordered split verification requires the local original")
                before = identity(path)
                with Path(path).open("rb") as stream:
                    for part in parts:
                        remaining = int(part["size_bytes"])
                        if remaining < 0 or not re.fullmatch(r"[0-9a-f]{64}", part["sha256"]):
                            raise PreservationError("Invalid split part size or hash")
                        h = hashlib.sha256()
                        while remaining:
                            block = stream.read(min(CHUNK, remaining))
                            if not block:
                                raise PreservationError("Incomplete ordered split original")
                            remaining -= len(block)
                            h.update(block)
                        if h.hexdigest() != part["sha256"]:
                            raise PreservationError("Ordered split-part hash differs from the local original")
                    if stream.read(1):
                        raise PreservationError("Split parts omit trailing local bytes")
                if stable_identity(identity(path)) != stable_identity(before):
                    raise PreservationError("Original changed during split verification")
            for part in parts:
                normalized.append(self._github_asset(part["asset_id"], part["release_id"], int(part["size_bytes"]), part["sha256"]))
            return {"kind": kind, "parts": normalized, "size_bytes": size, "sha256": checksum, "ordered_parts_verified": True,
                    "verified_utc": now()}
        if kind == "drive":
            file_id = str(proof["file_id"])
            if not re.fullmatch(r"[A-Za-z0-9_-]+", file_id):
                raise PreservationError("Invalid Drive file identity")
            key = (kind, file_id, size, checksum)
            if key not in self.remote_cache:
                if self.drive_transfer is not None:
                    try:
                        verified = self.drive_transfer.verify_file(file_id, size, checksum, md5=proof.get("md5"))
                    except (RuntimeError, OSError, ValueError) as error:
                        raise PreservationError(str(error)) from error
                    if verified.get("kind") != "drive" or str(verified.get("file_id")) != file_id:
                        raise PreservationError("Drive verification returned a different object identity")
                    if verified.get("size_bytes") != size or verified.get("sha256") != checksum:
                        raise PreservationError("Drive checksum metadata does not match the required content")
                    self.remote_cache[key] = verified
                else:
                    # Backwards-compatible fallback for an older standalone launcher.
                    # The authenticated continuation injects DriveTransfer and never uses it.
                    url = "https://drive.usercontent.google.com/download?export=download&id=" + file_id + "&confirm=t"
                    if self._stream_digest(url, size) != checksum:
                        raise PreservationError("Drive file SHA-256 differs from local content")
                    self.remote_cache[key] = {"kind": kind, "file_id": file_id, "url": url, "size_bytes": size,
                                              "sha256": checksum, "verified_utc": now()}
            verified = self.remote_cache[key]
            if proof.get("private") is True and verified.get("private") is not True:
                raise PreservationError("The private Drive preservation object has broad or unverified access")
            return verified
        if kind == "git":
            commit = str(proof["commit"])
            relative = safe_relative(proof["path"])
            self._published_commit(commit)
            blob = self._tree_blobs(self.repository, commit).get(relative)
            if not blob:
                raise PreservationError("Published Git blob missing")
            if not preparing and proof.get("blob") == blob and proof.get("sha256") == checksum and proof.get("size_bytes") == size:
                return proof
            if not hasattr(self, '_blob_reader'):
                self._blob_reader = subprocess.Popen(
                    ["git", "-C", str(self.repository), "cat-file", "--batch"],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE)
                self._blob_digests = {}
            if blob not in self._blob_digests:
                process = self._blob_reader
                process.stdin.write(blob.encode() + b"\n")
                process.stdin.flush()
                header = process.stdout.readline().split()
                if len(header) != 3 or header[:2] != [blob.encode(), b"blob"]:
                    raise PreservationError("Published Git blob batch response invalid")
                actual_size = remaining = int(header[2])
                actual = hashlib.sha256()
                while remaining:
                    block = process.stdout.read(min(CHUNK, remaining))
                    if not block:
                        raise PreservationError("Truncated Git blob")
                    remaining -= len(block)
                    actual.update(block)
                if process.stdout.read(1) != b"\n":
                    raise PreservationError("Invalid Git blob framing")
                self._blob_digests[blob] = actual_size, actual.hexdigest()
            if self._blob_digests[blob] != (size, checksum):
                raise PreservationError("Published Git blob hash differs from local file")
            return {"kind": kind, "repository": REPOSITORY, "commit": commit, "path": relative,
                    "blob": blob, "size_bytes": size, "sha256": checksum, "verified_utc": now()}
        if kind == "archive_member" and not preparing:
            archive = proof["archive"]
            self._destination(archive, int(archive["size_bytes"]), archive["sha256"])
            if proof.get("member_sha256") != checksum or proof.get("member_size_bytes") != size or not proof.get("membership_verified"):
                raise PreservationError("Archive member proof does not match local content")
            return proof
        raise PreservationError("Unsupported preservation proof; archive members require prepare_archive")

    def _tree_blobs(self, tree, commit):
        key = (tree, commit)
        if key not in self.git_trees:
            blobs, modes = {}, {}
            for record in self._git("ls-tree", "-rz", commit, cwd=tree).stdout.split(b"\0"):
                if record:
                    meta, name = record.split(b"\t", 1)
                    mode, kind, oid = meta.decode().split()
                    if kind == "blob" and mode in {"100644", "100755"}:
                        blobs[os.fsdecode(name)] = oid
                        modes[os.fsdecode(name)] = mode
            self.git_trees[key] = blobs
            self.git_tree_modes[key] = modes
        return self.git_trees[key]

    def _tracked(self, path, verified=None, *, preserved=None):
        path = self._safe_path(path)
        tree = None
        for parent in Path(path).parents:
            if (parent / ".git").exists():
                tree = parent
                break
        if tree is None:
            return None
        relative = str(Path(path).relative_to(tree))
        index = self.git_indexes.get(tree)
        if index is None:
            index = {}
            for record in self._git("ls-files", "--stage", "-z", cwd=tree).stdout.split(b"\0"):
                if record:
                    meta, name = record.split(b"\t", 1)
                    index.setdefault(os.fsdecode(name), []).append(meta.decode().split())
            self.git_indexes[tree] = index
        records = index.get(relative)
        if not records:
            return None
        if len(records) != 1 or records[0][2] != "0":
            raise PreservationError("Tracked path has an unresolved Git index state")
        fields = records[0]
        head = self._git("rev-parse", "HEAD", cwd=tree).stdout.decode().strip() if tree not in self.git_heads else self.git_heads[tree]
        self.git_heads[tree] = head
        if (self._tree_blobs(tree, head).get(relative) != fields[1]
                or self.git_tree_modes[(tree, head)].get(relative) != fields[0]):
            raise PreservationError("Tracked path has staged changes; preserve its edits first")
        record = {"worktree": str(tree), "path": relative, "blob": fields[1],
                  "restore": ["git", "-C", str(tree), "update-index", "--no-skip-worktree", "--", relative],
                  "restore_content": ["git", "-C", str(tree), "restore", "--worktree", "--source=HEAD", "--", relative]}

        def modified_record(checksum, size):
            return {**record, "modified_worktree": True, "index_mode": fields[0],
                    "worktree_sha256": checksum, "worktree_size_bytes": size,
                    "restore_content": {"source": "receipt.destination", "path": str(path),
                                        "sha256": checksum, "size_bytes": size,
                                        "require_exact_bytes": True}}

        index_matches = bool(verified and verified.get("blob") == fields[1]
                             and verified.get("worktree") == str(tree) and verified.get("path") == relative)
        if verified and verified.get("modified_worktree") is True:
            if not index_matches or verified.get("index_mode") != fields[0]:
                raise PreservationError("Git index changed after the modified-worktree preservation receipt")
            checksum, size = verified.get("worktree_sha256"), verified.get("worktree_size_bytes")
            row, current = self._row(path), identity(path)
            if (not re.fullmatch(r"[0-9a-f]{64}", str(checksum)) or isinstance(size, bool)
                    or size != current["size_bytes"] or row["sha256"] != checksum or not row["hash_identity"]
                    or not self._identity_matches(json.loads(row["hash_identity"]), current)):
                raise PreservationError("Modified working-tree content differs from its preserved identity")
            return modified_record(checksum, size)

        if not index_matches:
            actual_blob = self._git("hash-object", "--no-filters", "--", str(path), cwd=tree).stdout.decode().strip()
            if actual_blob != fields[1]:
                if not preserved:
                    raise PreservationError("Tracked path has uncommitted changes; do not retire it")
                checksum, before = preserved["sha256"], preserved["identity"]
                size, destination = before["size_bytes"], preserved["destination"]
                row, current = self._row(path), identity(path)
                if (not re.fullmatch(r"[0-9a-f]{64}", str(checksum)) or not stat.S_ISREG(current["mode"])
                        or not self._identity_matches(json.loads(row["identity"]), before)
                        or not self._identity_matches(before, current)):
                    raise PreservationError("Modified working-tree source differs from its preservation identity")
                if (row["sha256"] and row["hash_identity"]
                        and self._identity_matches(json.loads(row["hash_identity"]), current)
                        and row["sha256"] != checksum):
                    raise PreservationError("Modified working-tree checksum conflicts with its valid saved checksum")
                if destination.get("kind") == "drive":
                    private = self._destination(destination, size, checksum)
                elif (destination.get("kind") == "archive_member"
                      and destination.get("archive", {}).get("kind") == "drive"):
                    self._destination(destination, size, checksum)
                    archive = destination["archive"]
                    private = self._destination(archive, archive["size_bytes"], archive["sha256"])
                else:
                    raise PreservationError("Modified working-tree bytes require verified private Drive preservation")
                if private.get("private") is not True:
                    raise PreservationError("Modified working-tree bytes require verified private Drive preservation")
                return modified_record(checksum, size)
        return record

    def _save_prepared(self, path, destination, checksum, before, newly_saved=False):
        verified = None
        if destination.get("kind") == "git" and destination.get("sha256") == checksum:
            verified = {"worktree": str(self.repository), "path": destination["path"], "blob": destination["blob"]}
        tracked = self._tracked(path, verified=verified,
                                preserved={"sha256": checksum, "identity": before, "destination": destination})
        receipt = {"version": VERSION, "path": str(path), "sha256": checksum, "size_bytes": before["size_bytes"],
                   "identity": before, "destination": destination, "git_worktree": tracked,
                   "newly_saved": bool(newly_saved), "prepared_utc": now(),
                   "authorization": "Owner requested saving Droplet data elsewhere and deleting local copies already preserved"}
        receipt["receipt_id"] = digest_bytes(canonical(receipt).encode())
        if stable_identity(identity(path)) != stable_identity(before):
            raise PreservationError("Local file changed while its preservation proof was prepared")
        self.db.execute("UPDATE files SET status='preserved',receipt_id=?,receipt=?,reason=NULL,publication_commit=NULL,publication_path=NULL,newly_saved=?,sha256=?,hash_identity=?,identity=? WHERE path=?",
                        (receipt["receipt_id"], canonical(receipt), int(newly_saved), checksum,
                         canonical(stable_identity(before)), canonical(before), str(path)))
        self._commit_preparation()
        return receipt

    def prepare(self, path, destination, newly_saved=False):
        path = self._safe_path(path)
        if private_name(path) and destination.get("kind") not in {"git", "drive"}:
            raise PreservationError("Private-looking files must not enter public preservation archives")
        checksum, before = self._hash(path)
        proof = self._destination(destination, before["size_bytes"], checksum, path, preparing=True)
        if private_material(path) and proof.get("kind") == "drive" and self.drive_transfer is not None and proof.get("private") is not True:
            raise PreservationError("Private material requires a verified private Drive destination")
        return self._save_prepared(path, proof, checksum, before, newly_saved)

    def prepare_built_archive(self, archive_proof, members, newly_saved=True):
        """Register a trusted streaming builder's exact member hashes and identities.

        The caller computes each digest while copying that file into this archive,
        checks its identity after copying, and verifies the resulting archive's hash
        at the durable destination. This method does not reread or extract content.
        """
        checksum = str(archive_proof.get("sha256", ""))
        size = archive_proof.get("size_bytes")
        if not re.fullmatch(r"[0-9a-f]{64}", checksum) or not isinstance(size, int) or isinstance(size, bool) or size < 0:
            raise PreservationError("The built archive needs an exact size and SHA-256")
        if archive_proof.get("kind") not in {"drive", "github_release", "github_split"}:
            raise PreservationError("The built archive must use a supported durable storage destination")
        remote = self._destination(archive_proof, size, checksum)
        receipt_ids = []
        seen_members, seen_paths = set(), set()
        with self.batch_preparation():
            for item in members:
                path = self._safe_path(item["path"])
                member = safe_relative(item["member"])
                if member in seen_members or str(path) in seen_paths:
                    raise PreservationError("The built archive contains a duplicate member or source path")
                seen_members.add(member)
                seen_paths.add(str(path))
                member_sha = str(item.get("sha256", ""))
                before = item["identity"]
                if not re.fullmatch(r"[0-9a-f]{64}", member_sha) or not stat.S_ISREG(before["mode"]):
                    raise PreservationError("A built archive member needs a regular-file identity and SHA-256")
                if "size_bytes" in item and item["size_bytes"] != before["size_bytes"]:
                    raise PreservationError("The built archive member size differs from its source identity")
                row = self._row(path)
                if not self._identity_matches(json.loads(row["identity"]), before):
                    raise PreservationError("The built archive source differs from the current inventory")
                current = identity(path)
                if not self._identity_matches(before, current):
                    raise PreservationError("A source changed after it was copied into the archive")
                if row["sha256"] and row["hash_identity"] and self._identity_matches(json.loads(row["hash_identity"]), before) and row["sha256"] != member_sha:
                    raise PreservationError("The streaming builder's member hash contradicts its valid recorded hash")
                if (private_material(path) or private_material(member)) and remote.get("private") is not True:
                    raise PreservationError("A private archive member requires a verified private destination")
                proof = {"kind": "archive_member", "archive": remote, "member": member,
                         "member_sha256": member_sha, "member_size_bytes": before["size_bytes"],
                         "membership_verified": True, "membership_method": "sha256-during-streaming-build"}
                receipt = self._save_prepared(path, proof, member_sha, current, newly_saved)
                receipt_ids.append(receipt["receipt_id"])
            if not receipt_ids:
                raise PreservationError("No built archive members were supplied")
        return {"members_prepared": len(receipt_ids), "receipt_ids": receipt_ids}

    def prepare_archive(self, archive_path, destination, members, newly_saved=False):
        archive_path = Path(archive_path).expanduser().resolve()
        if private_name(archive_path):
            raise PreservationError("Private-looking archive is not eligible for public storage")
        wanted = {}
        for item in members:
            path = self._safe_path(item["path"])
            member = safe_relative(item["member"])
            if private_name(path) or private_name(member) or member in wanted:
                raise PreservationError("Private-looking or duplicate archive member")
            checksum, before = self._hash(path)
            wanted[member] = (path, checksum, before)
        if not wanted:
            raise PreservationError("No archive membership mapping supplied")
        initial = identity(archive_path)
        with archive_path.open("rb") as stream:
            archive_sha = hashlib.file_digest(stream, "sha256").hexdigest()
        seen = set()
        def member_check(name, size, stream):
            if name in seen:
                raise PreservationError("Duplicate archive member name")
            seen.add(name)
            if name not in wanted:
                if private_name(name):
                    raise PreservationError("Archive contains private-looking material")
                return
            path, checksum, before = wanted[name]
            if size != before["size_bytes"]:
                raise PreservationError("Archive member size mismatch")
            h = hashlib.sha256()
            while block := stream.read(CHUNK):
                h.update(block)
            if h.hexdigest() != checksum:
                raise PreservationError("Archive member content does not match local file")
        if zipfile.is_zipfile(archive_path):
            with zipfile.ZipFile(archive_path) as archive:
                for entry in archive.infolist():
                    name = safe_relative(entry.filename.rstrip("/"))
                    if entry.is_dir():
                        continue
                    if stat.S_ISLNK(entry.external_attr >> 16):
                        raise PreservationError("Archive contains a symbolic link")
                    with archive.open(entry) as stream:
                        member_check(name, entry.file_size, stream)
        else:
            with tarfile.open(archive_path, mode="r|*") as archive:
                for entry in archive:
                    name = safe_relative(entry.name.rstrip("/"))
                    if entry.isdir():
                        continue
                    if not entry.isfile():
                        raise PreservationError("Archive contains a non-regular member")
                    with archive.extractfile(entry) as stream:
                        member_check(name, entry.size, stream)
        if set(wanted) - seen:
            raise PreservationError("Archive is missing required members")
        if stable_identity(identity(archive_path)) != stable_identity(initial):
            raise PreservationError("Archive changed during membership verification")
        remote = self._destination(destination, initial["size_bytes"], archive_sha, archive_path, preparing=True)
        receipts = []
        for member, (path, checksum, before) in wanted.items():
            proof = {"kind": "archive_member", "archive": remote, "member": member,
                     "member_sha256": checksum, "member_size_bytes": before["size_bytes"], "membership_verified": True}
            receipts.append(self._save_prepared(path, proof, checksum, before, newly_saved))
        return {"members_prepared": len(receipts), "receipt_ids": [r["receipt_id"] for r in receipts]}

    def hold(self, paths, reason):
        for path in paths:
            row = self._row(path)
            if row["status"] != "deleted":
                self.db.execute("UPDATE files SET status='held',reason=? WHERE path=?", (str(reason), row["path"]))
        self._commit_preparation()
        return self.summarize()

    def retain_required(self, paths, reason):
        if not str(reason).strip():
            raise PreservationError("Operational retention requires a specific reason")
        for path in paths:
            path = self._safe_path(path)
            row = self._row(path)
            name = path.name.lower()
            operational = path.is_relative_to(self.repository) and (
                path.suffix.lower() in {".py", ".sh", ".md", ".toml", ".yaml", ".yml", ".ini", ".cfg"}
                or name in {".gitignore", ".gitattributes", "requirements.txt", "manifest.json"}
                or name.endswith((".sidecar.json", ".reassembly.json")))
            if not operational or private_name(path):
                raise PreservationError("Bulk data/private state cannot be relabeled operational to complete cleanup")
            if row["status"] == "deleted":
                raise PreservationError("Deleted files cannot be retained")
            if row["receipt"]:
                checksum, current = self._hash(path)
                saved = json.loads(row["receipt"])
                if checksum != saved["sha256"] or stable_identity(current) != stable_identity(saved["identity"]):
                    raise PreservationError("Operational file changed after off-host preservation")
                self._destination(saved["destination"], current["size_bytes"], checksum)
            else:
                relative = path.relative_to(self.repository).as_posix()
                commit = self._git("rev-parse", "refs/remotes/origin/main").stdout.decode().strip()
                self.prepare(path, {"kind": "git", "commit": commit, "path": relative})
            self.db.execute("UPDATE files SET status='retained_required',reason=? WHERE path=?", (reason, str(path)))
        self._commit_preparation()
        return self.summarize()

    @staticmethod
    def _write_report_bytes(path, content, *, immutable=False):
        path = Path(path)
        if immutable and path.exists():
            raise PreservationError("An immutable audit shard already exists")
        temporary = path.with_name(path.name + ".tmp-" + uuid.uuid4().hex)
        try:
            with temporary.open("xb") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)

    def _initialize_audit_base(self, output):
        if self._get("incremental_audit_base") is not None:
            return
        relative = output.relative_to(self.repository).as_posix()
        result = self._git("rev-parse", "refs/remotes/origin/main", check=False)
        commit = result.stdout.decode().strip() if result.returncode == 0 else None
        names = []
        if commit and re.fullmatch(r"[0-9a-f]{40,64}", commit):
            tree = self._git("ls-tree", "-r", "--name-only", commit, "--", relative, check=False)
            if tree.returncode == 0:
                names = tree.stdout.decode().splitlines()
        else:
            commit = None
        restoration = [name for name in names if re.fullmatch(r"RESTORATION-\d{5}\.jsonl", Path(name).name)]
        dispositions = [name for name in names if re.fullmatch(r"DISPOSITIONS-\d{5}\.jsonl", Path(name).name)]
        self._set("incremental_audit_base", {
            "commit": commit, "restoration_paths": restoration, "disposition_paths": dispositions,
            "recorded_utc": now(),
            "meaning": "Retained published audit; later disposition records replace earlier records for the same path."})
        if not dispositions:
            # A new task needs one starting disposition snapshot. An existing task
            # keeps its published base instead of writing that snapshot again.
            self.db.execute("INSERT OR IGNORE INTO disposition_dirty(path) SELECT path FROM files")

    def _emit_audit_shard(self, output, kind, entries):
        if not entries:
            return
        prefix = "RESTORATION-DELTA" if kind == "restoration" else "DISPOSITION-CHANGES"
        relative = (output / (prefix + "-" + uuid.uuid4().hex + ".jsonl")).relative_to(self.repository).as_posix()
        body = b"".join((record + "\n").encode() for _, record in entries)
        if len(body) > SHARD_BYTES:
            raise PreservationError("A generated audit shard exceeds the configured shard size")
        self._write_report_bytes(self.repository / relative, body, immutable=True)
        self.db.execute("INSERT INTO publication_shards(path,kind,sha256,size_bytes,record_count,created_utc) VALUES (?,?,?,?,?,?)",
                        (relative, kind, digest_bytes(body), len(body), len(entries), now()))
        if kind == "restoration":
            self.db.executemany("INSERT INTO publication_receipts(receipt_id,shard_path,receipt_sha256) VALUES (?,?,?)",
                                ((identifier, relative, digest_bytes(record.encode())) for identifier, record in entries))
        else:
            self.db.executemany("DELETE FROM disposition_dirty WHERE path=?", ((identifier,) for identifier, _ in entries))

    def _export_new_receipts(self, output):
        entries, size, after = [], 0, ""
        while True:
            rows = self.db.execute(
                "SELECT f.receipt_id,f.receipt FROM files f INDEXED BY unpublished_file_receipts "
                "WHERE f.receipt_id>? AND f.receipt IS NOT NULL AND f.publication_commit IS NULL "
                "AND NOT EXISTS(SELECT 1 FROM publication_receipts p WHERE p.receipt_id=f.receipt_id) "
                "ORDER BY f.receipt_id LIMIT 2048", (after,)).fetchall()
            if not rows:
                break
            for row in rows:
                record = row["receipt"]
                length = len(record.encode()) + 1
                if length > SHARD_BYTES:
                    raise PreservationError("A preservation receipt exceeds the audit shard size")
                if entries and size + length > SHARD_BYTES:
                    self._emit_audit_shard(output, "restoration", entries)
                    entries, size = [], 0
                entries.append((row["receipt_id"], record))
                size += length
                after = row["receipt_id"]
        self._emit_audit_shard(output, "restoration", entries)

    def _export_disposition_changes(self, output):
        entries, size, after = [], 0, ""
        while True:
            rows = self.db.execute(
                "SELECT f.path,f.status,f.size,f.sha256,f.reason,f.receipt_id,f.publication_commit,"
                "f.publication_path,f.deleted_utc,f.reclaimed_bytes FROM disposition_dirty d "
                "CROSS JOIN files f ON f.path=d.path WHERE d.path>? ORDER BY d.path LIMIT 2048", (after,)).fetchall()
            if not rows:
                break
            for row in rows:
                record = canonical(dict(row))
                length = len(record.encode()) + 1
                if length > SHARD_BYTES:
                    raise PreservationError("A disposition record exceeds the audit shard size")
                if entries and size + length > SHARD_BYTES:
                    self._emit_audit_shard(output, "disposition", entries)
                    entries, size = [], 0
                entries.append((row["path"], record))
                size += length
                after = row["path"]
        self._emit_audit_shard(output, "disposition", entries)

    def export_report(self, repository_output_directory):
        if self._preparation_depth:
            raise PreservationError("Finish the preparation transaction before exporting restoration records")
        output = Path(repository_output_directory).expanduser()
        if not output.is_absolute():
            output = self.repository / output
        output = output.resolve()
        if not output.is_relative_to(self.repository) or output == self.repository or ".git" in output.parts:
            raise PreservationError("Report directory must be within the repository")
        previous_output = self._get("report_directory")
        if previous_output and Path(previous_output) != output:
            raise PreservationError("Keep the existing report directory to preserve the incremental audit")
        output.mkdir(parents=True, exist_ok=True)
        if str(output) not in self.config.get("protected_paths", []):
            self.config.setdefault("protected_paths", []).append(str(output))
            temporary = self.config_path.with_suffix(".tmp")
            temporary.write_text(json.dumps(self.config, indent=2) + "\n")
            temporary.replace(self.config_path)
            self.protected.append(output)
        self._set("report_directory", str(output))
        self._initialize_audit_base(output)
        self.db.commit()
        self.db.execute("BEGIN IMMEDIATE")
        try:
            self._export_new_receipts(output)
            self._export_disposition_changes(output)
            audit = {"format": "published-base-and-ordered-deltas-v1", "base": self._get("incremental_audit_base"),
                     "shards": [dict(row) for row in self.db.execute(
                         "SELECT sequence,path,kind,sha256,size_bytes,record_count FROM publication_shards ORDER BY sequence")],
                     "restore": "Read base restoration records and restoration deltas; receipts retain exact source and destination identities.",
                     "dispositions": "Read the base dispositions at its recorded commit, then apply disposition shards in sequence order by path."}
            self._write_report_bytes(output / "AUDIT.json", (json.dumps(audit, indent=2) + "\n").encode())
            summary = self.summarize()
            self._write_report_bytes(output / "status.json", (json.dumps(summary, indent=2) + "\n").encode())
            counts = summary["counts"]
            report = ("# Droplet storage cleanup\n\nUpdated UTC: " + now() + "\n\nState: **" + summary["state"] + "**.\n\n"
                      + "| Work | Files | Bytes |\n|---|---:|---:|\n"
                      + "\n".join(f"| {label} | {counts[a]:,} | {counts[b]:,} |" for label, a, b in [
                          ("Inventoried", "files_total", "bytes_total"), ("Verified off-host", "remote_verified_files", "remote_verified_bytes"),
                          ("Newly saved off-host", "newly_saved_files", "newly_saved_bytes"), ("Local copies deleted", "deleted_files", "deleted_bytes"),
                          ("Remaining work", "remaining_files", "remaining_bytes"), ("Held", "blocked_files", "blocked_bytes")])
                      + "\n\nAllocated bytes unlinked (actual free-space change is in status.json): **" + str(summary["reclaimed_allocated_bytes"]) + "**.\n\n"
                      + "Protected operational directories, required code/control documents, and filesystem recovery entries are retained. "
                      + "Every deleted file has an off-host verification and a restoration receipt published before deletion. "
                      + "Logical file bytes and allocated filesystem bytes are separate; hard-linked copies do not each release disk blocks.\n\n"
                      + "## Audit format\n\n[AUDIT.json](AUDIT.json) identifies the retained published base and ordered immutable delta shards. "
                      + "Restoration deltas add receipts. Disposition changes replace the previous record for each path. "
                      + "Unchanged historical shards are not rewritten for progress updates.\n\n"
                      + "## Held-file reasons\n\n"
                      + (("| Reason | Files | Bytes |\n|---|---:|---:|\n"
                          + "\n".join("| " + str(item["reason"]).replace("|", "\\|").replace("\n", " ")
                                      + f" | {item['files']:,} | {item['bytes']:,} |"
                                      for item in summary["held_reason_summary"]))
                         if summary["held_reason_summary"] else "None.") + "\n\n"
                      + "## Current blockers\n\n" + ("\n".join("- " + str(b) for b in summary["blockers"]) or "None.") + "\n")
            self._write_report_bytes(output / "REPORT.md", report.encode())
            directory_fd = os.open(output, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
            paths = [row[0] for row in self.db.execute("SELECT path FROM publication_shards WHERE publication_commit IS NULL ORDER BY sequence")]
            paths.extend(str((output / name).relative_to(self.repository)) for name in ("AUDIT.json", "status.json", "REPORT.md"))
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
        return {"publication_paths": paths, "summary": summary}

    def confirm_publication(self, commit):
        if self._preparation_depth:
            raise PreservationError("Finish preparation before confirming publication")
        self._published_commit(commit)
        pending = self.db.execute("SELECT * FROM publication_shards WHERE publication_commit IS NULL ORDER BY sequence").fetchall()
        confirmed = 0
        with self.batch_preparation():
            for shard in pending:
                body = self._git("show", commit + ":" + shard["path"]).stdout
                if len(body) != shard["size_bytes"] or digest_bytes(body) != shard["sha256"]:
                    raise PreservationError("A published audit shard differs from its exported content: " + shard["path"])
                if shard["kind"] == "restoration":
                    for raw in body.splitlines():
                        receipt = json.loads(raw)
                        identifier = receipt["receipt_id"]
                        encoded = canonical(receipt)
                        expected = self.db.execute("SELECT receipt_sha256 FROM publication_receipts WHERE receipt_id=? AND shard_path=?",
                                                   (identifier, shard["path"])).fetchone()
                        if expected is None or expected[0] != digest_bytes(encoded.encode()):
                            raise PreservationError("A restoration receipt differs from its exported ledger record")
                        self.db.execute("INSERT OR REPLACE INTO confirmed_receipts VALUES (?,?,?,?)",
                                        (identifier, commit, shard["path"], expected[0]))
                        row = self.db.execute("SELECT receipt,status FROM files WHERE receipt_id=?", (identifier,)).fetchone()
                        if row is None:
                            continue  # superseded receipt remains part of the immutable audit
                        if row["receipt"] != encoded:
                            raise PreservationError("A current ledger receipt differs from the exact published receipt")
                        if row["status"] in {"preserved", "authorized"}:
                            self.db.execute("UPDATE files SET status='authorized',publication_commit=?,publication_path=? WHERE receipt_id=?",
                                            (commit, shard["path"], identifier))
                            confirmed += 1
                        elif row["status"] in {"retained_required", "held"}:
                            self.db.execute("UPDATE files SET publication_commit=?,publication_path=? WHERE receipt_id=?",
                                            (commit, shard["path"], identifier))
                self.db.execute("UPDATE publication_shards SET publication_commit=? WHERE sequence=?", (commit, shard["sequence"]))
        return {"authorized_files": confirmed, "commit": commit}

    def _published_receipt(self, row):
        self._published_commit(row["publication_commit"])
        expected = digest_bytes(row["receipt"].encode())
        recorded = self.db.execute(
            "SELECT receipt_sha256 FROM confirmed_receipts WHERE receipt_id=? AND publication_commit=? AND publication_path=?",
            (row["receipt_id"], row["publication_commit"], row["publication_path"])).fetchone()
        if recorded is not None:
            if recorded[0] != expected:
                raise PreservationError("The current receipt differs from its confirmed published content")
            return
        key = (row["publication_commit"], row["publication_path"])
        if self.receipt_cache is None or self.receipt_cache[0] != key:
            body = self._git("show", key[0] + ":" + key[1]).stdout
            values = {receipt["receipt_id"]: digest_bytes(canonical(receipt).encode()) for receipt in map(json.loads, body.splitlines())}
            self.receipt_cache = key, values
            self.db.executemany("INSERT OR REPLACE INTO confirmed_receipts VALUES (?,?,?,?)",
                                ((identifier, key[0], key[1], checksum) for identifier, checksum in values.items()))
        if self.receipt_cache[1].get(row["receipt_id"]) != expected:
            raise PreservationError("Exact restoration receipt is not in its published commit")

    def _unlink_verified(self, path, expected):
        # Traverse directory descriptors without following a swapped ancestor symlink.
        path = Path(path)
        directory = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY)
        try:
            for part in path.parts[1:-1]:
                next_directory = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
                os.close(directory)
                directory = next_directory
            actual = stat_identity(os.stat(path.name, dir_fd=directory, follow_symlinks=False))
            if stable_identity(actual) != stable_identity(expected) or not stat.S_ISREG(actual["mode"]):
                raise PreservationError("File or ancestor changed at the unlink gate")
            opened = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=directory)
            try:
                if stable_identity(stat_identity(os.fstat(opened))) != stable_identity(actual):
                    raise PreservationError("File changed while opening its unlink identity")
                os.unlink(path.name, dir_fd=directory)
                return stat_identity(os.fstat(opened))
            finally:
                os.close(opened)
        finally:
            os.close(directory)

    def retire(self, paths=None):
        if self._preparation_depth:
            raise PreservationError("Commit the preparation batch before deleting files")
        self.remote_cache.clear()  # one current metadata check per durable object
        if self.drive_transfer is not None:
            self.drive_transfer.begin_verification_epoch()
        self.git_indexes.clear()
        self.git_heads.clear()
        selected = set(map(str, paths)) if paths is not None else None
        deleted = held = 0
        rows = self.db.execute("SELECT path FROM files WHERE status='authorized' ORDER BY publication_commit,publication_path,path").fetchall()
        rows = [r for r in rows if selected is None or r["path"] in selected]
        failures = (OSError, ValueError, PreservationError, KeyError)
        def hold(path, error):
            self.db.execute("UPDATE files SET status='held',reason=? WHERE path=?", (type(error).__name__ + ": " + str(error), path))
        for offset in range(0, len(rows), 256):
            ready, tracked_groups = [], {}
            for pointer in rows[offset:offset + 256]:
                path = pointer["path"]
                try:
                    row = self._row(path)
                    receipt = json.loads(row["receipt"])
                    self._published_receipt(row)
                    before = identity(path)
                    if not self._identity_matches(receipt["identity"], before):
                        raise PreservationError("File changed after its preservation receipt")
                    self._destination(receipt["destination"], before["size_bytes"], receipt["sha256"])
                    tracked = self._tracked(path, verified=receipt["git_worktree"])
                    if tracked != receipt["git_worktree"]:
                        raise PreservationError("Git index or worktree identity changed after preservation")
                    if tracked:
                        tracked_groups.setdefault(tracked["worktree"], []).append(tracked["path"])
                    ready.append((path, row, before, tracked))
                except failures as error:
                    hold(path, error)
                    held += 1
            index_errors = {}
            for tree, names in tracked_groups.items():
                try:
                    subprocess.run(["git", "-C", tree, "update-index", "--skip-worktree", "-z", "--stdin"],
                                   input=b"".join(os.fsencode(n) + b"\0" for n in names),
                                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=True)
                except (OSError, subprocess.CalledProcessError):
                    index_errors[tree] = PreservationError("Batch Git skip-worktree update failed")
            self.db.executemany("UPDATE files SET status='unlinking',reason='Published receipt verified; unlink intent recorded' WHERE path=?",
                                ((p,) for p, _, _, _ in ready))
            self.db.commit()
            for path, row, before, tracked in ready:
                try:
                    if tracked and tracked["worktree"] in index_errors:
                        raise index_errors[tracked["worktree"]]
                    current = identity(path)
                    if not self._identity_matches(before, current):
                        raise PreservationError("File changed immediately before deletion")
                    after_unlink = self._unlink_verified(path, current)
                    if current["links"] > 1 and all(current[k] == after_unlink[k] for k in ("device", "inode", "size_bytes", "mtime_ns", "mode", "uid")):
                        self.db.execute("INSERT OR REPLACE INTO link_changes VALUES (?,?,?)", (canonical(stable_identity(current)), canonical(stable_identity(after_unlink)), row["receipt_id"]))
                    reclaimed = current["allocated_bytes"] if current["links"] == 1 else 0
                    self.db.execute("UPDATE files SET status='deleted',deleted_utc=?,reclaimed_bytes=?,reason=NULL WHERE path=?", (now(), reclaimed, path))
                    deleted += 1
                except failures as error:
                    hold(path, error)
                    held += 1
            self.db.commit()
        return {"deleted_files_this_batch": deleted, "held_files_this_batch": held, "summary": self.summarize()}

    def summarize(self):
        groups = {r["status"]: {"files": r["n"], "bytes": r["bytes"] or 0} for r in self.db.execute("SELECT status,COUNT(*) n,SUM(size) bytes FROM files GROUP BY status")}
        def n(statuses, field):
            return sum(groups.get(s, {}).get(field, 0) for s in statuses)
        total = sum(v["files"] for v in groups.values())
        remaining = n(["pending", "held", "preserved", "authorized", "unlinking"], "files")
        errors = [dict(r) for r in self.db.execute("SELECT path,reason FROM scan_errors ORDER BY path")]
        newly = self.db.execute("SELECT COUNT(*) n,COALESCE(SUM(size),0) bytes FROM files WHERE newly_saved=1 AND receipt IS NOT NULL").fetchone()
        complete = bool(self._get("inventory_complete")) and remaining == 0 and not errors
        blocked = [dict(r) for r in self.db.execute("SELECT path,reason FROM files WHERE status='held' ORDER BY path LIMIT 30")]
        held_reasons = [dict(r) for r in self.db.execute(
            "SELECT COALESCE(reason,'No recorded reason') reason,COUNT(*) files,COALESCE(SUM(size),0) bytes "
            "FROM files WHERE status='held' GROUP BY reason ORDER BY files DESC,reason")]
        counts = {"files_total": total, "bytes_total": sum(v["bytes"] for v in groups.values()),
                  "remote_verified_files": n(["preserved", "authorized", "unlinking", "deleted", "retained_required"], "files"),
                  "remote_verified_bytes": n(["preserved", "authorized", "unlinking", "deleted", "retained_required"], "bytes"),
                  "newly_saved_files": newly["n"], "newly_saved_bytes": newly["bytes"],
                  "deleted_files": n(["deleted"], "files"), "deleted_bytes": n(["deleted"], "bytes"),
                  "remaining_files": remaining, "remaining_bytes": n(["pending", "held", "preserved", "authorized", "unlinking"], "bytes"),
                  "blocked_files": n(["held"], "files"), "blocked_bytes": n(["held"], "bytes"),
                  "retained_required_files": n(["retained_required"], "files"), "retained_required_bytes": n(["retained_required"], "bytes")}
        allocated = self.db.execute("SELECT COALESCE(SUM(a),0) FROM (SELECT MAX(allocated) a FROM files GROUP BY device,inode)").fetchone()[0]
        before_filesystems = {entry["device"]: entry for entry in self._get("filesystems_before", [])}
        current_filesystems = self._filesystems()
        observed_deltas = [{"device": entry["device"], "path": entry["path"],
                            "free_bytes_change": entry["free_bytes"] - before_filesystems[entry["device"]]["free_bytes"]}
                           for entry in current_filesystems if entry["device"] in before_filesystems]
        return {"version": VERSION, "updated_utc": now(), "state": "complete" if complete else "blocked" if errors or blocked else "running" if self._get("inventory_complete") else "preparing",
                "complete": complete, "inventory_complete": self._get("inventory_complete"), "counts": counts,
                "inventoried_allocated_bytes": allocated,
                "reclaimed_allocated_bytes": self.db.execute("SELECT COALESCE(SUM(reclaimed_bytes),0) FROM files").fetchone()[0],
                "filesystems_before": self._get("filesystems_before"), "filesystems_current": current_filesystems,
                "observed_free_space_change": observed_deltas,
                "reclaimed_allocated_bytes_basis": "Allocated blocks at final unlink; actual filesystem free-space change is reported separately and may include other activity",
                "blockers": errors + blocked, "held_reason_summary": held_reasons,
                "excluded_paths": [dict(r) for r in self.db.execute("SELECT path,reason FROM exclusions ORDER BY path")],
                "operational_protected_paths": list(map(str, self.protected)), "database": str(self.session / "storage.sqlite")}

    def verify_completion(self, require_complete=True):
        self.inventory()  # final stat-only reconciliation catches new/changed files
        result = self.summarize()
        if require_complete and not result["complete"]:
            raise PreservationError("Storage cleanup is not complete: " + str(result["counts"]["remaining_files"]) + " files require preservation or disposition; inspect its report")
        return result


def initialize(config_path):
    gate = StorageCleanup(config_path)
    try:
        return gate.summarize()
    finally:
        gate.close()


def summarize(config_path):
    return initialize(config_path)


def export_report(config_path, repository_output_directory):
    gate = StorageCleanup(config_path)
    try:
        return gate.export_report(repository_output_directory)
    finally:
        gate.close()


def verify_completion(config_path, require_complete=True):
    gate = StorageCleanup(config_path)
    try:
        return gate.verify_completion(require_complete)
    finally:
        gate.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, epilog=USAGE, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", default=os.environ.get("SUBSTANCENET_STORAGE_CLEANUP_CONFIG"))
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("inventory")
    commands.add_parser("status")
    commands.add_parser("verify")
    command = commands.add_parser("export")
    command.add_argument("--output", required=True)
    command = commands.add_parser("confirm")
    command.add_argument("--commit", required=True)
    commands.add_parser("retire")
    command = commands.add_parser("prepare")
    command.add_argument("--batch", required=True, help="JSONL entries with path,destination,newly_saved")
    args = parser.parse_args(argv)
    if not args.config:
        parser.error("--config or SUBSTANCENET_STORAGE_CLEANUP_CONFIG is required")
    gate = StorageCleanup(args.config)
    try:
        if args.command == "inventory": result = gate.inventory()
        elif args.command == "status": result = gate.summarize()
        elif args.command == "verify": result = gate.verify_completion()
        elif args.command == "export": result = gate.export_report(args.output)
        elif args.command == "confirm": result = gate.confirm_publication(args.commit)
        elif args.command == "retire": result = gate.retire()
        else:
            prepared = failed = 0
            with open(args.batch) as stream:
                for line in stream:
                    if not line.strip(): continue
                    item = json.loads(line)
                    try:
                        gate.prepare(item["path"], item["destination"], item.get("newly_saved", False))
                        prepared += 1
                    except (OSError, ValueError, PreservationError, KeyError) as error:
                        gate.hold([item["path"]], type(error).__name__ + ": " + str(error))
                        failed += 1
            result = {"prepared": prepared, "held": failed, "summary": gate.summarize()}
        print(json.dumps(result, indent=2))
    finally:
        gate.close()


if __name__ == "__main__":
    main()

