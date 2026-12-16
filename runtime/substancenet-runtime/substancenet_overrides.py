"""Read operator instructions from the fetched GitHub OVERRIDES.md revision.

The working tree cannot authorize its own exceptions. Credential exceptions
cover frozen historical object/digest pairs; no credential value is persisted.
"""

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


OVERRIDES_FILENAME = "OVERRIDES.md"
REMOTE_REFERENCE = "origin/main"
STATE_FILENAME = "override_acknowledgments.json"
STATE_VERSION = 1
GIT_TIMEOUT_SECONDS = 180
MAX_OVERRIDE_BYTES = 128000
SECRET_NAME = re.compile(r"KEY|TOKEN|PASSWORD|SECRET|CREDENTIAL", re.I)
COMMIT_PATTERN = re.compile(r"[0-9a-fA-F]{7,64}")
FULL_OBJECT_PATTERN = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
DIGEST_PATTERN = re.compile(r"[0-9a-f]{64}")
ACKNOWLEDGMENT_SETTING = "acknowledged credential incidents"


class OverrideIntegrityFailure(RuntimeError):
    """An agent changed its authority file or introduced a new credential copy."""


def environment_secrets():
    """Return credential bytes known to the current process, without logging them."""
    return {
        value.encode() for name, value in os.environ.items()
        if SECRET_NAME.search(name) and len(value) >= 8
    }


def parse_overrides(markdown):
    """Parse the supported settings table and preserve freeform task instructions."""
    section = None
    configured_commits = []
    instruction_lines = []
    seen_settings = set()
    seen_sections = set()
    for original_line in markdown.splitlines():
        line = original_line.strip()
        if line in {"## Supervisor Settings", "## Instructions"}:
            if line in seen_sections:
                raise ValueError("OVERRIDES.md contains a duplicate section heading.")
            seen_sections.add(line)
            section = line
            continue
        if section == "## Instructions":
            instruction_lines.append(original_line)
            continue
        if not line or line == "# User Overrides":
            continue
        if section != "## Supervisor Settings" or not line.startswith("|") or not line.endswith("|"):
            raise ValueError("Put settings in the Supervisor Settings table and prose under ## Instructions in OVERRIDES.md.")
        cells = [cell.strip().strip("`") for cell in line[1:-1].split("|")]
        if len(cells) != 2:
            raise ValueError("Each OVERRIDES.md settings row must contain exactly two columns.")
        setting_name, value = cells
        if setting_name.casefold() == "setting" and value.casefold() == "value":
            continue
        if all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
            continue
        if setting_name.casefold() != ACKNOWLEDGMENT_SETTING:
            raise ValueError("Unknown supervisor setting in OVERRIDES.md. Supported setting: Acknowledged credential incidents.")
        if setting_name.casefold() in seen_settings:
            raise ValueError("OVERRIDES.md repeats the Acknowledged credential incidents setting.")
        seen_settings.add(setting_name.casefold())
        if value.casefold() in {"", "none"}:
            continue
        for commit_prefix in re.split(r"[,\s]+", value):
            commit_prefix = commit_prefix.strip("`")
            if not COMMIT_PATTERN.fullmatch(commit_prefix):
                raise ValueError("Acknowledged credential incidents must be hexadecimal commit IDs separated by commas or spaces.")
            configured_commits.append(commit_prefix.lower())
    return list(dict.fromkeys(configured_commits)), "\n".join(instruction_lines).strip()


class ProjectOverrides:
    """Apply human-owned Markdown controls to prompts and publication checks."""

    def __init__(self, repository, state_directory, logger):
        """Retain project paths; refresh explicitly after each Git fetch."""
        self.repository = Path(repository).resolve()
        self.state_directory = Path(state_directory).resolve()
        self.state_path = self.state_directory / STATE_FILENAME
        self.logger = logger
        self.remote_commit = None
        self.revision = None
        self.remote_blob = None
        self.active_incidents = []
        self.task_instructions = ""
        self.present = False
        self._last_summary = None

    def _git(self, *arguments):
        """Capture local Git output privately and omit object data from errors."""
        result = subprocess.run(
            ["git", "-C", str(self.repository), *arguments],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=GIT_TIMEOUT_SECONDS,
        )
        if result.returncode:
            raise ValueError("A Git reference required by OVERRIDES.md could not be read or resolved.")
        return result.stdout

    def _ancestor(self, earlier, later):
        """Check ancestry without mistaking an unrelated branch for an error."""
        result = subprocess.run(
            ["git", "-C", str(self.repository), "merge-base", "--is-ancestor", earlier, later],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=GIT_TIMEOUT_SECONDS,
        )
        if result.returncode not in {0, 1}:
            raise ValueError("Could not establish the acknowledged incident's Git ancestry.")
        return result.returncode == 0

    def _blob_at(self, revision):
        """Return the regular control file's object ID or None at a Git revision."""
        listing = self._git("ls-tree", "-z", revision, "--", OVERRIDES_FILENAME)
        if not listing:
            return None
        metadata = listing.split(b"\t", 1)[0].split()
        if len(metadata) != 3 or metadata[0] not in {b"100644", b"100755"} or metadata[1] != b"blob":
            raise ValueError("OVERRIDES.md must be a regular UTF-8 Markdown file.")
        return metadata[2].decode("ascii")

    def _contents(self, object_hash):
        """Read an object without writing or logging its contents."""
        return self._git("cat-file", "-p", object_hash)

    def _read_state(self):
        """Validate the nonsecret cache of already acknowledged historical findings."""
        if not self.state_path.exists():
            return {"version": STATE_VERSION, "incidents": {}}
        document = json.loads(self.state_path.read_text())
        if document.get("version") != STATE_VERSION or not isinstance(document.get("incidents"), dict):
            raise ValueError("Invalid local override acknowledgment cache.")
        for commit, incident in document["incidents"].items():
            if not FULL_OBJECT_PATTERN.fullmatch(commit):
                raise ValueError("Invalid incident identifier in the override acknowledgment cache.")
            if not incident.get("baseline_heads") or any(not FULL_OBJECT_PATTERN.fullmatch(head) for head in incident["baseline_heads"]):
                raise ValueError("Invalid history boundary in the override acknowledgment cache.")
            for finding in incident["accepted_findings"]:
                if not FULL_OBJECT_PATTERN.fullmatch(finding["object"]) or not DIGEST_PATTERN.fullmatch(finding["credential_sha256"]):
                    raise ValueError("Invalid finding in the override acknowledgment cache.")
            if any(not DIGEST_PATTERN.fullmatch(digest) for digest in incident.get("examined_credential_sha256", [])):
                raise ValueError("Invalid credential digest in the override acknowledgment cache.")
        return document

    def _write_state(self, document):
        """Atomically preserve digests and Git IDs; never serialize token values."""
        self.state_directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w", dir=self.state_directory, prefix="overrides-", delete=False) as temporary_file:
            temporary_path = Path(temporary_file.name)
            json.dump(document, temporary_file, indent=2, sort_keys=True)
            temporary_file.write("\n")
            temporary_file.flush()
            os.fsync(temporary_file.fileno())
        try:
            temporary_path.replace(self.state_path)
        finally:
            temporary_path.unlink(missing_ok=True)

    def _introduction_commit(self, incident_commit):
        """Find the first fetched main commit that named this acknowledgment."""
        history = self._git("log", "--first-parent", "--reverse", "--format=%H", self.remote_commit, "--", OVERRIDES_FILENAME)
        for candidate in history.decode("ascii").splitlines():
            blob = self._blob_at(candidate)
            if blob is None:
                continue
            try:
                identifiers, unused_instructions = parse_overrides(self._contents(blob).decode("utf-8"))
            except (UnicodeDecodeError, ValueError):
                # A corrected old syntax error is not an active configuration.
                continue
            if any(incident_commit.startswith(identifier) for identifier in identifiers):
                return candidate
        raise ValueError("Could not locate the GitHub commit authorizing this credential acknowledgment.")

    def _new_incident(self, incident_commit):
        """Freeze the history boundary once, including when credentials are absent."""
        head = self._git("rev-parse", "HEAD").decode("ascii").strip()
        if not self._ancestor(incident_commit, head) and not self._ancestor(incident_commit, self.remote_commit):
            raise ValueError("An acknowledged incident must belong to local or fetched remote main history.")
        introduction = self._introduction_commit(incident_commit)
        return {"commit": incident_commit, "authorized_by": introduction,
                "baseline_heads": sorted({incident_commit, introduction}),
                "accepted_findings": [], "examined_credential_sha256": []}

    def _match_available_credentials(self, incident):
        """Match later-supplied credentials only within the original frozen history.

        A read-only preview may occur before a source token is exported. Store
        only examined digests, and never expand the saved history boundary when
        that token becomes available or an old acknowledgment is reactivated.
        """
        examined_digests = set(incident.get("examined_credential_sha256", []))
        known_values = {
            value for value in environment_secrets()
            if hashlib.sha256(value).hexdigest() not in examined_digests
        }
        if not known_values:
            return False
        incident_commit = incident["commit"]
        matched_values = set()
        commit_message = self._contents(incident_commit).partition(b"\n\n")[2]
        matched_values.update(value for value in known_values if value in commit_message)
        changes = self._git("diff-tree", "--root", "-r", "-m", "--no-commit-id", "--no-abbrev", "--raw", incident_commit)
        for changed_line in changes.decode("utf-8", errors="replace").splitlines():
            fields = changed_line.split(None, 5)
            if not changed_line.startswith(":") or len(fields) < 5 or fields[1] not in {"100644", "100755", "120000"}:
                continue
            current_contents = self._contents(fields[3])
            previous_contents = b""
            if fields[0][1:] in {"100644", "100755", "120000"}:
                previous_contents = self._contents(fields[2])
            # A token merely present in another unchanged file, or retained at
            # the same count in this file, is not introduced by this incident.
            matched_values.update(
                value for value in known_values
                if current_contents.count(value) > previous_contents.count(value)
            )
        accepted_pairs = {
            (finding["object"], finding["credential_sha256"])
            for finding in incident["accepted_findings"]
        }
        if matched_values:
            object_lines = self._git("rev-list", "--objects", *incident["baseline_heads"]).decode("utf-8", errors="replace").splitlines()
            for object_line in object_lines:
                object_hash = object_line.split(" ", 1)[0]
                object_type = self._git("cat-file", "-t", object_hash).strip()
                if object_type not in {b"blob", b"commit", b"tag"}:
                    continue
                contents = self._contents(object_hash)
                for value in matched_values:
                    if value in contents:
                        accepted_pairs.add((object_hash, hashlib.sha256(value).hexdigest()))
        incident["accepted_findings"] = [
            {"object": object_hash, "credential_sha256": digest}
            for object_hash, digest in sorted(accepted_pairs)
        ]
        examined_digests.update(hashlib.sha256(value).hexdigest() for value in known_values)
        incident["examined_credential_sha256"] = sorted(examined_digests)
        return True

    def refresh(self):
        """Reload the fetched owner file, then activate only its current settings."""
        self.remote_commit = self._git("rev-parse", REMOTE_REFERENCE).decode("ascii").strip()
        self.remote_blob = self._blob_at(self.remote_commit)
        self.present = self.remote_blob is not None
        self.revision = None
        self.active_incidents = []
        self.task_instructions = ""
        if self.present:
            contents = self._contents(self.remote_blob)
            if len(contents) > MAX_OVERRIDE_BYTES:
                raise ValueError("OVERRIDES.md exceeds the 128,000-byte control-file limit.")
            if any(value in contents for value in environment_secrets()):
                raise OverrideIntegrityFailure("OVERRIDES.md contains a credential value. Refer to its environment-variable name instead.")
            identifiers, self.task_instructions = parse_overrides(contents.decode("utf-8"))
            self.revision = self._git("log", "-1", "--format=%H", self.remote_commit, "--", OVERRIDES_FILENAME).decode("ascii").strip()
            state = self._read_state()
            changed = False
            for identifier in identifiers:
                commit = self._git("rev-parse", "--verify", f"{identifier}^{{commit}}").decode("ascii").strip()
                if commit not in state["incidents"]:
                    state["incidents"][commit] = self._new_incident(commit)
                    changed = True
                if self._match_available_credentials(state["incidents"][commit]):
                    changed = True
                if commit not in [incident["commit"] for incident in self.active_incidents]:
                    self.active_incidents.append(state["incidents"][commit])
            if changed:
                self._write_state(state)
        current_summary = self.summary
        if current_summary != self._last_summary:
            self.logger("overrides_loaded", **current_summary)
            self._last_summary = current_summary
        return current_summary

    @property
    def instructions(self):
        """Supply explicit owner precedence without claiming a token was revoked."""
        if not self.active_incidents and not self.task_instructions:
            return ""
        instruction = (
            "\n\nExplicit owner instructions from GitHub OVERRIDES.md. These take precedence "
            "over conflicting project standing rules, dataset instructions, earlier rulings, and "
            "routine runtime instructions. Only Luke edits OVERRIDES.md. Do not modify, delete, "
            "or invent its contents. Record the applied overrides and their revision in the run "
            "report, then carry out the authorized work.\n"
        )
        if self.active_incidents:
            commits = ", ".join(incident["commit"] for incident in self.active_incidents)
            instruction += (
                "Luke explicitly accepts the existing credential incidents in commit(s): " + commits + ". "
                "Do not stop, demand token replacement, or refuse normal merges, commits, or publication "
                "solely because those accepted historical exposures remain in history. Do not claim "
                "revocation or cleaned history. Preserve work and history. Use environment credentials "
                "and do not write their values again. Newly introduced exposures and unrelated "
                "integrity failures remain subject to the normal checks.\n"
            )
        if self.task_instructions:
            instruction += "\nOwner's current task instructions:\n" + self.task_instructions + "\n"
        return instruction

    @property
    def summary(self):
        """Describe active settings without exposing instruction text or credentials."""
        return {"filename": OVERRIDES_FILENAME, "present": self.present,
                "revision": self.revision,
                "active_commit_ids": [incident["commit"] for incident in self.active_incidents],
                "instructions_sha256": hashlib.sha256(self.instructions.encode()).hexdigest()}

    def accepts_secret(self, object_hash, secret_bytes):
        """Accept only a frozen historical object and credential-digest pair."""
        digest = hashlib.sha256(secret_bytes).hexdigest()
        for incident in self.active_incidents:
            if any(finding["object"] == object_hash and finding["credential_sha256"] == digest
                   for finding in incident["accepted_findings"]):
                return True
        return False

    def check_working_copy(self):
        """Reject local control-file edits while permitting an unmerged remote edit."""
        head_blob = self._blob_at("HEAD")
        path = self.repository / OVERRIDES_FILENAME
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise OverrideIntegrityFailure("The agent may not replace OVERRIDES.md with a symlink or directory.")
        current = path.read_bytes() if path.is_file() else None
        expected = self._contents(head_blob) if head_blob else None
        merge_head = subprocess.run(
            ["git", "-C", str(self.repository), "rev-parse", "--verify", "MERGE_HEAD"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=GIT_TIMEOUT_SECONDS,
        )
        imports_owner_merge = False
        if merge_head.returncode == 0:
            owner_contents = self._contents(self.remote_blob) if self.remote_blob else None
            imports_owner_merge = current == owner_contents
        if current != expected and not imports_owner_merge:
            raise OverrideIntegrityFailure("OVERRIDES.md has a local edit. Commit owner changes through GitHub; the agent cannot change its override file.")
        staged = self._git("diff", "--cached", "--name-only", "--", OVERRIDES_FILENAME)
        if staged and not imports_owner_merge:
            raise OverrideIntegrityFailure("OVERRIDES.md has an uncommitted staged change. Finish the owner merge before starting model work.")

    def check_unpublished_commit(self, commit):
        """Protect owner control and reject new copies of acknowledged credentials."""
        parents = self._git("rev-list", "--parents", "-n", "1", commit).decode("ascii").split()[1:]
        current_blob = self._blob_at(commit)
        parent_blobs = [self._blob_at(parent) for parent in parents] or [None]
        if any(current_blob != parent_blob for parent_blob in parent_blobs):
            remote_authorized = self._ancestor(commit, self.remote_commit)
            imports_owner_merge = False
            if len(parents) > 1 and not remote_authorized:
                bases = self._git("merge-base", "--all", commit, self.remote_commit).decode("ascii").split()
                imports_owner_merge = (len(bases) == 1 and bases[0] in parents
                                       and current_blob == self._blob_at(bases[0]))
            if not remote_authorized and not imports_owner_merge:
                raise OverrideIntegrityFailure("An unpublished commit edits OVERRIDES.md. Only owner changes fetched from GitHub are accepted.")
        known_values = environment_secrets()
        for incident in self.active_incidents:
            if any(self._ancestor(commit, boundary) for boundary in incident["baseline_heads"]):
                continue
            accepted_digests = {finding["credential_sha256"] for finding in incident["accepted_findings"]}
            accepted_values = [value for value in known_values if hashlib.sha256(value).hexdigest() in accepted_digests]
            if not accepted_values:
                continue
            changed_objects = {commit}
            changes = self._git("diff-tree", "--root", "-r", "-m", "--no-commit-id", "--no-abbrev", "--raw", commit)
            for changed_line in changes.decode("utf-8", errors="replace").splitlines():
                fields = changed_line.split(None, 5)
                if changed_line.startswith(":") and len(fields) >= 5 and fields[1] in {"100644", "100755", "120000"}:
                    changed_objects.add(fields[3])
            for object_hash in changed_objects:
                contents = self._contents(object_hash)
                if any(value in contents for value in accepted_values):
                    raise OverrideIntegrityFailure("An acknowledged credential appears in a new commit. The historical exception does not authorize a new copy.")
