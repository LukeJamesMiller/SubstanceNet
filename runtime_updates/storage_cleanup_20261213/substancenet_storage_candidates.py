"""Disk-backed preservation hints; metadata only, with no payload reads.

Only the supervisor may call this module. Read-only packing workers may query
preservation_content_candidates by (sha256, size_bytes, private). A hint is not
deletion evidence: the cleanup gate verifies the yielded destination and the
actual local file before publishing a new path-specific restoration receipt.
"""

from contextlib import contextmanager
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
from urllib.parse import parse_qs, quote, unquote, urlsplit


REPOSITORY = "LukeJamesMiller/SubstanceNet"
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
OBJECT_ID = re.compile(r"[0-9a-f]{40,64}\Z")
DRIVE_ID = re.compile(r"[A-Za-z0-9_-]+\Z")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def nonnegative_integer(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value >= 0 else None
    if isinstance(value, str) and re.fullmatch(r"[0-9]+", value):
        return int(value)
    return None


def relative_path(value):
    if not isinstance(value, str) or not value or "\x00" in value or "\\" in value:
        return None
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        return None
    return path.as_posix()


def private_destination(proof):
    if proof.get("kind") == "drive":
        return proof.get("private") is True
    if proof.get("kind") == "archive_member":
        return private_destination(proof.get("archive", {}))
    return False


class PreservationCandidates:
    """Index saved receipts and census asset metadata once for this process.

    progress_callback, when supplied, receives one dictionary per checkpoint.
    build() returns counts. candidates() yields helper-compatible destinations.
    No candidate from this module is independently authorized for deletion.
    """

    def __init__(self, gate, progress_callback=None):
        self.gate = gate
        self.db = gate.db
        self.repository = Path(gate.repository)
        self.progress_callback = progress_callback
        self.built = False
        self.release_cache = {}
        self.failed_release_tags = set()
        self.counts = {"receipts_read": 0, "assets_read": 0, "candidate_hints": 0,
                       "complete_splits": 0, "limitations": 0}
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS preservation_content_candidates(
          sha256 TEXT NOT NULL,size_bytes INTEGER NOT NULL,destination TEXT NOT NULL,
          private INTEGER NOT NULL DEFAULT 0,source TEXT NOT NULL,priority INTEGER NOT NULL,
          PRIMARY KEY(sha256,size_bytes,destination));
        CREATE INDEX IF NOT EXISTS preservation_content_lookup
          ON preservation_content_candidates(sha256,size_bytes,private,priority);
        CREATE TABLE IF NOT EXISTS preservation_catalog_assets(
          asset_id TEXT PRIMARY KEY,sha256 TEXT NOT NULL,size_bytes INTEGER NOT NULL,
          details TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS preservation_candidate_limitations(
          code TEXT NOT NULL,source TEXT NOT NULL,detail TEXT NOT NULL,
          PRIMARY KEY(code,source));
        CREATE INDEX IF NOT EXISTS file_preservation_content
          ON files(sha256,size) WHERE receipt IS NOT NULL;
        """)
        self.db.commit()

    def _progress(self, **details):
        if self.progress_callback is not None:
            self.progress_callback({"operation": "index_existing_preservation", **self.counts, **details})

    def _limitation(self, code, source, detail):
        self.db.execute("INSERT OR REPLACE INTO preservation_candidate_limitations VALUES (?,?,?)",
                        (code, str(source), detail))
        self.counts["limitations"] += 1

    def _insert(self, checksum, size, destination, source, priority=0):
        cursor = self.db.execute(
            "INSERT OR IGNORE INTO preservation_content_candidates VALUES (?,?,?,?,?,?)",
            (checksum, size, canonical(destination), int(private_destination(destination)), source, priority))
        self.counts["candidate_hints"] += cursor.rowcount

    def register_receipt(self, receipt):
        """Add a newly prepared receipt to read-only workers' content hints."""
        if not isinstance(receipt, dict):
            return False
        checksum, size = receipt.get("sha256"), receipt.get("size_bytes")
        proof = self._shape(receipt.get("destination"), checksum, size)
        if proof is None:
            return False
        self._insert(checksum, size, proof, "ledger", 0)
        # The supervisor controls the surrounding ledger transaction/commit.
        return True

    def _shape(self, proof, checksum, size, depth=0):
        """Whitelist receipt fields instead of copying arbitrary metadata."""
        if depth > 4 or not isinstance(proof, dict) or not SHA256.fullmatch(str(checksum)):
            return None
        size = nonnegative_integer(size)
        if size is None:
            return None
        kind = proof.get("kind")
        if proof.get("repository", REPOSITORY) != REPOSITORY:
            return None
        if kind == "github_release":
            asset_id = nonnegative_integer(proof.get("asset_id"))
            release_id = nonnegative_integer(proof.get("release_id"))
            if not asset_id or not release_id:
                return None
            return {"kind": kind, "repository": REPOSITORY, "asset_id": asset_id,
                    "release_id": release_id, "sha256": checksum, "size_bytes": size}
        if kind == "drive":
            file_id = str(proof.get("file_id", ""))
            if not DRIVE_ID.fullmatch(file_id):
                return None
            result = {"kind": kind, "file_id": file_id, "sha256": checksum, "size_bytes": size}
            if proof.get("private") is True:
                result["private"] = True
            if re.fullmatch(r"[0-9a-f]{32}", str(proof.get("md5", ""))):
                result["md5"] = proof["md5"]
            return result
        if kind == "git":
            commit, path = str(proof.get("commit", "")), relative_path(proof.get("path"))
            if not OBJECT_ID.fullmatch(commit) or path is None:
                return None
            result = {"kind": kind, "repository": REPOSITORY, "commit": commit,
                      "path": path, "sha256": checksum, "size_bytes": size}
            if OBJECT_ID.fullmatch(str(proof.get("blob", ""))):
                result["blob"] = proof["blob"]
            return result
        if kind == "github_split":
            parts = proof.get("parts")
            if not isinstance(parts, list) or not parts:
                return None
            normalized = []
            for part in parts:
                if not isinstance(part, dict):
                    return None
                prepared = self._shape({**part, "kind": "github_release"},
                                       part.get("sha256"), part.get("size_bytes"), depth + 1)
                if prepared is None:
                    return None
                normalized.append(prepared)
            if sum(part["size_bytes"] for part in normalized) != size:
                return None
            result = {"kind": kind, "parts": normalized, "sha256": checksum, "size_bytes": size}
            if proof.get("ordered_parts_verified") is True:
                result["ordered_parts_verified"] = True
            return result
        if kind == "archive_member":
            archive = proof.get("archive")
            if not isinstance(archive, dict):
                return None
            member = relative_path(proof.get("member"))
            if (member is None or proof.get("membership_verified") is not True
                    or proof.get("member_sha256") != checksum
                    or proof.get("member_size_bytes") != size):
                return None
            saved = self._shape(archive, archive.get("sha256"), archive.get("size_bytes"), depth + 1)
            if saved is None or saved["kind"] == "archive_member":
                return None
            return {"kind": kind, "archive": saved, "member": member,
                    "member_sha256": checksum, "member_size_bytes": size,
                    "membership_verified": True}
        return None

    @contextmanager
    def _metadata(self, relative):
        relative = relative_path(relative)
        if relative is None:
            raise ValueError("Invalid metadata path")
        path = self.repository / relative
        if path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(self.repository.resolve()):
            with path.open(encoding="utf-8") as stream:
                yield stream
            return
        process = subprocess.Popen(["git", "-C", str(self.repository), "show", self.commit + ":" + relative],
                                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
        try:
            yield process.stdout
            if process.wait(timeout=30):
                raise OSError("Metadata is absent from the checkout and pinned Git commit")
        finally:
            process.stdout.close()
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()

    @staticmethod
    def _locator(value):
        if not isinstance(value, str):
            return None
        try:
            parsed = urlsplit(value)
            if parsed.scheme != "https" or parsed.username or parsed.password or parsed.port not in (None, 443):
                return None
            if parsed.hostname == "github.com" and not parsed.query:
                prefix = "/" + REPOSITORY + "/releases/download/"
                if parsed.path.startswith(prefix):
                    tail = parsed.path[len(prefix):].split("/", 1)
                    if len(tail) == 2:
                        tag, name = map(unquote, tail)
                        if tag and name and "\x00" not in tag + name:
                            return {"kind": "github_url", "tag": tag, "name": name}
            if parsed.hostname in {"drive.google.com", "drive.usercontent.google.com"}:
                match = re.fullmatch(r"/file/d/([A-Za-z0-9_-]+)(?:/[^/]*)?/?", parsed.path)
                file_id = match.group(1) if match else parse_qs(parsed.query).get("id", [None])[0]
                if isinstance(file_id, str) and DRIVE_ID.fullmatch(file_id):
                    return {"kind": "drive", "file_id": file_id}
        except (ValueError, TypeError):
            return None
        return None

    def _asset(self, record):
        if not isinstance(record, dict):
            return
        asset_id, checksum = record.get("asset_id"), record.get("sha256")
        size = nonnegative_integer(record.get("size_bytes"))
        if not isinstance(asset_id, str) or not SHA256.fullmatch(str(checksum)) or size is None:
            return
        if self.db.execute("SELECT 1 FROM preservation_candidate_limitations WHERE code='conflicting_asset' AND source=?",
                           (asset_id,)).fetchone():
            return
        values = list(record.get("locations", [])) if isinstance(record.get("locations"), list) else []
        for location in record.get("location_details", []):
            if isinstance(location, dict):
                values.append(location.get("path"))
        locators = {canonical(locator): locator for value in values if (locator := self._locator(value))}
        ordered = record.get("ordered_assets", [])
        if not isinstance(ordered, list) or any(not isinstance(item, str) for item in ordered):
            self._limitation("invalid_split_order", asset_id, "Ordered assets are not a list of census asset IDs")
            return
        details = {"locators": list(locators.values()), "ordered_assets": ordered}
        prior = self.db.execute("SELECT sha256,size_bytes,details FROM preservation_catalog_assets WHERE asset_id=?", (asset_id,)).fetchone()
        if prior and (prior[0] != checksum or prior[1] != size or prior[2] != canonical(details)):
            self._limitation("conflicting_asset", asset_id, "Conflicting catalog records for the same census asset ID")
            self.db.execute("DELETE FROM preservation_catalog_assets WHERE asset_id=?", (asset_id,))
            return
        self.db.execute("INSERT OR IGNORE INTO preservation_catalog_assets VALUES (?,?,?,?)",
                        (asset_id, checksum, size, canonical(details)))

    def _catalog_row(self, asset_id):
        row = self.db.execute("SELECT asset_id,sha256,size_bytes,details FROM preservation_catalog_assets WHERE asset_id=?",
                              (asset_id,)).fetchone()
        if row is None:
            return None
        return {"asset_id": row[0], "sha256": row[1], "size_bytes": row[2], **json.loads(row[3])}

    def _complete_parts(self, asset):
        ordered = asset["ordered_assets"]
        if not ordered or len(set(ordered)) != len(ordered) or asset["asset_id"] in ordered:
            return None
        parts = []
        for asset_id in ordered:
            part = self._catalog_row(asset_id)
            if (part is None or part["ordered_assets"]
                    or not any(item["kind"] == "github_url" for item in part["locators"])):
                return None
            parts.append(part)
        return parts if sum(part["size_bytes"] for part in parts) == asset["size_bytes"] else None

    def build(self):
        if self.built:
            return dict(self.counts)
        self.db.execute("DELETE FROM preservation_content_candidates")
        self.db.execute("DELETE FROM preservation_catalog_assets")
        self.db.execute("DELETE FROM preservation_candidate_limitations")
        for row in self.db.execute("SELECT path,sha256,size,receipt FROM files WHERE receipt IS NOT NULL ORDER BY rowid"):
            self.counts["receipts_read"] += 1
            try:
                receipt = json.loads(row[3])
                checksum, size = receipt.get("sha256"), receipt.get("size_bytes")
                proof = self._shape(receipt.get("destination"), checksum, size)
                if proof is not None and checksum == row[1] and size == row[2]:
                    self._insert(checksum, size, proof, "ledger", 0)
            except (TypeError, ValueError, KeyError):
                self._limitation("invalid_saved_receipt", row[0], "Receipt has no usable preservation shape")
            if self.counts["receipts_read"] % 1000 == 0:
                self.db.commit()
                self._progress()
        self.db.commit()
        try:
            self.commit = subprocess.run(["git", "-C", str(self.repository), "rev-parse", "HEAD"],
                                         check=True, capture_output=True, text=True).stdout.strip()
            snapshot = self.gate.config.get("snapshot", "first-2025-12")
            if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*", str(snapshot)):
                raise ValueError("Invalid snapshot")
            prefix = "census/" + snapshot + "/"
            with self._metadata(prefix + "MANIFEST.json") as stream:
                manifest = json.load(stream)
            assets = next(item for item in manifest["catalogs"] if item["name"] == "assets")
            seen = set()
            for shard in assets["shards"]:
                relative = relative_path(shard.get("path"))
                if relative is None or not relative.startswith(prefix + "catalog/") or relative in seen:
                    self._limitation("invalid_catalog_path", "assets", "Asset shard is outside the expected metadata catalog")
                    continue
                seen.add(relative)
                try:
                    with self._metadata(relative) as stream:
                        for line in stream:
                            if not line.strip():
                                continue
                            self.counts["assets_read"] += 1
                            try:
                                self._asset(json.loads(line))
                            except (ValueError, TypeError, KeyError):
                                self._limitation("invalid_catalog_record", relative + ":" + str(self.counts["assets_read"]),
                                                 "Invalid asset metadata record")
                            if self.counts["assets_read"] % 1000 == 0:
                                self.db.commit()
                                self._progress()
                except (OSError, ValueError, subprocess.SubprocessError):
                    self._limitation("unreadable_catalog_shard", relative, "Asset metadata could not be read completely")
            for row in self.db.execute("SELECT asset_id,sha256,size_bytes,details FROM preservation_catalog_assets ORDER BY asset_id"):
                asset = {"asset_id": row[0], "sha256": row[1], "size_bytes": row[2], **json.loads(row[3])}
                if asset["ordered_assets"]:
                    if self._complete_parts(asset) is None:
                        self._limitation("incomplete_split", asset["asset_id"], "Ordered parts lack complete GitHub locations, sizes, or digests")
                        continue
                    self.counts["complete_splits"] += 1
                elif not asset["locators"]:
                    continue
                self._insert(asset["sha256"], asset["size_bytes"],
                             {"kind": "catalog_asset", "asset_id": asset["asset_id"]}, "census_assets", 10)
        except (OSError, ValueError, TypeError, KeyError, StopIteration, subprocess.SubprocessError):
            self._limitation("catalog_unavailable", "assets", "Asset catalog unavailable; saved ledger candidates remain usable")
        self.db.commit()
        self.built = True
        self._progress(complete=True)
        return dict(self.counts)

    def _release(self, tag):
        if tag in self.release_cache:
            release = self.release_cache[tag]
            self.gate.remote_cache[("release", release["id"])] = release
            return release
        if tag in self.failed_release_tags:
            return None
        try:
            base = "/repos/" + REPOSITORY
            release = self.gate.client.github_get(base + "/releases/tags/" + quote(tag, safe=""))
            release_id = nonnegative_integer(release.get("id"))
            if not release_id or release.get("draft") is not False or not release.get("published_at"):
                raise ValueError("Release is not published")
            members, page = {}, 1
            while True:
                assets = self.gate.client.github_get(base + "/releases/" + str(release_id) + "/assets?per_page=100&page=" + str(page))
                if not isinstance(assets, list):
                    raise ValueError("Invalid asset page")
                for asset in assets:
                    identifier = nonnegative_integer(asset.get("id")) if isinstance(asset, dict) else None
                    if identifier:
                        members[identifier] = asset
                if len(assets) < 100:
                    break
                page += 1
            by_name = {}
            for asset in members.values():
                by_name.setdefault(asset.get("name"), []).append(asset)
            release = {**release, "_members": members, "_members_by_name": by_name}
            self.release_cache[tag] = release
            self.gate.remote_cache[("release", release_id)] = release
            return release
        except Exception as error:
            if isinstance(error, InterruptedError):
                raise
            self.failed_release_tags.add(tag)
            self._limitation("release_metadata_unavailable", hashlib.sha256(tag.encode()).hexdigest(), type(error).__name__)
            self.db.commit()
            return None

    def _resolve_locator(self, locator, checksum, size):
        if locator["kind"] == "drive":
            return {"kind": "drive", "file_id": locator["file_id"], "sha256": checksum, "size_bytes": size}
        release = self._release(locator["tag"])
        if release is None:
            return None
        matches = [asset for asset in release["_members_by_name"].get(locator["name"], [])
                   if asset.get("state") == "uploaded"
                   and asset.get("size") == size
                   and (not asset.get("digest") or asset["digest"] == "sha256:" + checksum)]
        if len(matches) != 1:
            return None
        return {"kind": "github_release", "repository": REPOSITORY,
                "asset_id": matches[0]["id"], "release_id": release["id"],
                "sha256": checksum, "size_bytes": size}

    def _resolve_catalog(self, reference):
        asset = self._catalog_row(reference["asset_id"])
        if asset is None:
            return
        if asset["ordered_assets"]:
            parts = self._complete_parts(asset)
            if parts is None:
                return
            resolved = []
            for part in parts:
                match = next((proof for locator in part["locators"] if locator["kind"] == "github_url"
                              if (proof := self._resolve_locator(locator, part["sha256"], part["size_bytes"])) is not None), None)
                if match is None:
                    return
                resolved.append(match)
            yield {"kind": "github_split", "parts": resolved,
                   "sha256": asset["sha256"], "size_bytes": asset["size_bytes"]}
            return
        for locator in asset["locators"]:
            proof = self._resolve_locator(locator, asset["sha256"], asset["size_bytes"])
            if proof is not None:
                yield proof

    def candidates(self, sha256, size, private=False):
        if not self.built:
            self.build()
        size = nonnegative_integer(size)
        if not SHA256.fullmatch(str(sha256)) or size is None:
            return
        seen = set()
        # This indexed live lookup also sees receipts created after build().
        for row in self.db.execute("SELECT receipt FROM files WHERE sha256=? AND size=? AND receipt IS NOT NULL", (sha256, size)):
            try:
                receipt = json.loads(row[0])
                proof = self._shape(receipt.get("destination"), sha256, size)
            except (TypeError, ValueError, KeyError):
                continue
            if proof is None or private and not private_destination(proof):
                continue
            key = canonical(proof)
            if key not in seen:
                seen.add(key)
                yield proof
        query = "SELECT destination FROM preservation_content_candidates WHERE sha256=? AND size_bytes=?"
        if private:
            query += " AND private=1"
        query += " ORDER BY priority,destination"
        for row in self.db.execute(query, (sha256, size)):
            reference = json.loads(row[0])
            values = self._resolve_catalog(reference) if reference.get("kind") == "catalog_asset" else [reference]
            for proof in values:
                if private and not private_destination(proof):
                    continue
                key = canonical(proof)
                if key not in seen:
                    seen.add(key)
                    yield proof
