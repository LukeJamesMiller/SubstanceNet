"""Scoped commits and bounded Git publication, independent of model requests."""
from __future__ import annotations

from pathlib import Path, PurePosixPath
import json
import os
import re
import signal
import subprocess
import time

from substancenet_execution_state import atomic_json, redact, secret_values, utc_now


PROTECTED = {"OVERRIDES.md", "QUESTIONS.md", "AGENTS.md", "standing_rules.md", "dataset_specification.md", "candidate_sources.md"}
PRIVATE_KEY = re.compile(rb"-----BEGIN (?:[A-Z0-9]+ )?PRIVATE KEY-----")


class GitPublication:
    def __init__(self, repository, state_directory, logger, deadline=None, stop_event=None, enabled=True, publish_every=10):
        self.repository = Path(repository).resolve()
        self.state_directory = Path(state_directory)
        self.logger = logger
        self.deadline = deadline
        self.stop_event = stop_event
        self.enabled = enabled
        if type(publish_every) is not int or not 1 <= publish_every <= 1000:
            raise ValueError("publish_every must be an integer between 1 and 1000.")
        self.publish_every = publish_every
        self.queued_commits = 0
        self.last_publish_attempt = time.monotonic()
        self.last_publish_failure = None
        self.last_publish_error = None
        self.overrides = None
        self.scanned = set()
        self.pending_path = self.state_directory / "execution" / "publication.json"
        self.published_commits = 0

    def git(self, *arguments, timeout=180, check=True, binary=False):
        if self.stop_event is not None and self.stop_event.is_set():
            raise TimeoutError("Git operation was not started because the run is stopping.")
        if self.deadline is not None:
            timeout = min(timeout, self.deadline - time.monotonic())
        if timeout <= 0:
            raise TimeoutError("Git operation was not started because the run deadline was reached.")
        environment = os.environ.copy()
        environment["GIT_TERMINAL_PROMPT"] = "0"
        process = subprocess.Popen(["git", "-C", str(self.repository), *arguments], env=environment,
                                   stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   start_new_session=True)
        started = time.monotonic()
        try:
            while True:
                try:
                    stdout, stderr = process.communicate(timeout=min(1, timeout))
                    break
                except subprocess.TimeoutExpired:
                    if time.monotonic() - started >= timeout or (self.stop_event is not None and self.stop_event.is_set()):
                        raise TimeoutError("Git " + arguments[0] + " did not finish within its execution limit.")
        except BaseException:
            try:
                os.killpg(process.pid, signal.SIGTERM)
                process.communicate(timeout=3)
            except (ProcessLookupError, subprocess.TimeoutExpired):
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.communicate()
            raise
        if check and process.returncode:
            raise RuntimeError("Git " + arguments[0] + " failed: " + redact(stderr.decode(errors="replace")[-4000:]))
        if not check:
            return process.returncode, stdout, stderr
        return stdout if binary else stdout.decode().strip()

    def synchronize(self):
        if self.git("branch", "--show-current") != "main":
            raise RuntimeError("Run against the main checkout; the current branch is not main.")
        self.git("fetch", "origin", "main")
        current = self.git("rev-parse", "HEAD")
        remote = self.git("rev-parse", "origin/main")
        if current != remote:
            remote_ancestor = self.git("merge-base", "--is-ancestor", remote, current, check=False)[0] == 0
            if not remote_ancestor:
                local_ancestor = self.git("merge-base", "--is-ancestor", current, remote, check=False)[0] == 0
                if local_ancestor:
                    self.git("merge", "--ff-only", "origin/main")
                else:
                    # A prior status-only push can create a harmless divergence.
                    # Use an ordinary merge; preserve both status texts privately
                    # if STATUS.md is the sole conflict. Never force-push/rebase.
                    if self.git("status", "--porcelain"):
                        raise RuntimeError("Local and remote commits diverge and uncommitted files remain. Preserve those files before merging; no files were reset.")
                    code, _, _ = self.git("merge", "--no-edit", "origin/main", check=False)
                    if code:
                        conflicts = self.git("diff", "--name-only", "--diff-filter=U").splitlines()
                        if conflicts != ["STATUS.md"]:
                            self.git("merge", "--abort", check=False)
                            raise RuntimeError("Git merge needs a substantive conflict resolution: " + ", ".join(conflicts))
                        recovery = self.state_directory / "execution" / "status-merge"
                        recovery.mkdir(parents=True, exist_ok=True)
                        for number, label in ((2, "local"), (3, "remote")):
                            (recovery / (label + ".md")).write_bytes(self.git("show", f":{number}:STATUS.md", binary=True))
                        (self.repository / "STATUS.md").write_bytes((recovery / "local.md").read_bytes())
                        self.git("add", "--", "STATUS.md")
                        self.git("commit", "--no-edit")
                        self.logger("status_merge_recovered", message="Preserved both status reports and merged remote changes.")
        self.refresh_controls()

    def refresh_controls(self):
        # Keep the installed override incident handling; do not reopen old incidents.
        try:
            from substancenet_overrides import ProjectOverrides
        except ImportError:
            raise RuntimeError("The existing substancenet_overrides.py module is missing from the runtime.") from None
        if self.overrides is None:
            self.overrides = ProjectOverrides(self.repository, self.state_directory, self.logger)
        self.overrides.refresh()
        self.overrides.check_working_copy()

    @staticmethod
    def validate_paths(paths):
        normalized = []
        for name in paths:
            path = PurePosixPath(name)
            if (not isinstance(name, str) or not name or str(path) == "." or path.is_absolute()
                    or ".." in path.parts or name.startswith(":") or "\\" in name
                    or any(character in name for character in "*?[]\x00\r\n")):
                raise ValueError("Publication paths must be explicit repository-relative paths.")
            if str(path) in PROTECTED or path.parts[0] in {".git", "protocols"} or any(part.startswith(".env") for part in path.parts):
                raise ValueError("The execution publisher does not edit or commit owner controls or credentials.")
            normalized.append(str(path))
        return sorted(set(normalized))

    def commit_paths(self, paths, description):
        paths = self.validate_paths(paths)
        if not paths:
            return None
        if self.git("diff", "--cached", "--name-only"):
            raise RuntimeError("The Git index already contains staged work. Its contents were preserved; the runtime did not commit unrelated changes.")
        existing = [p for p in paths if (self.repository / p).exists() or self.git("ls-files", "--", p)]
        if not existing:
            return None
        self.git("add", "--", *existing)
        if not self.git("diff", "--cached", "--name-only"):
            return None
        try:
            for path in self.git("diff", "--cached", "--name-only").splitlines():
                self.validate_paths([path])
            objects = self.git("diff", "--cached", "--raw", "--no-abbrev").splitlines()
            for row in objects:
                fields = row.split()
                if len(fields) >= 4 and fields[3] != "0" * 40:
                    self.scan_object(fields[3])
            self.git("commit", "-m", ("Execute SubstanceNet: " + description.replace("\n", " "))[:200])
        except Exception:
            # Restore only this checkpoint's index entries. Working files and
            # unrelated unstaged work remain intact, including on commit failure.
            try:
                self.git("reset", "--", *existing)
            except Exception:
                pass
            raise
        return self.git("rev-parse", "HEAD")

    def scan_object(self, object_id):
        if object_id in self.scanned:
            return
        kind = self.git("cat-file", "-t", object_id)
        if kind not in {"blob", "commit", "tag"}:
            self.scanned.add(object_id)
            return
        size = int(self.git("cat-file", "-s", object_id))
        if kind == "blob" and size >= 100 * 1024 * 1024:
            raise RuntimeError("A new Git file reaches the 100 MiB limit. Use the approved Release storage route.")
        content = self.git("cat-file", kind, object_id, binary=True)
        if PRIVATE_KEY.search(content):
            raise RuntimeError("A private key appeared in unpublished output; publication is paused for this batch.")
        for secret in secret_values():
            raw = secret.encode()
            if raw in content and not (self.overrides and self.overrides.accepts_secret(object_id, raw)):
                raise RuntimeError("An environment credential appeared in unpublished output; publication is paused for this batch.")
        self.scanned.add(object_id)

    def push(self):
        if not self.enabled:
            return {"state": "local_only"}
        self.last_publish_attempt = time.monotonic()
        try:
            self.git("fetch", "origin", "main")
            self.refresh_controls()
            target = self.git("rev-parse", "HEAD")
            remote = self.git("rev-parse", "origin/main")
            if self.git("merge-base", "--is-ancestor", target, remote, check=False)[0] == 0:
                result = {"state": "published", "commit": target, "time": utc_now()}
                atomic_json(self.pending_path, result)
                self.queued_commits = 0
                self.last_publish_failure = self.last_publish_error = None
                return result
            if self.git("merge-base", "--is-ancestor", remote, target, check=False)[0]:
                raise RuntimeError("Remote main advanced independently. Local commits are preserved; merge them on the next launch.")
            revisions = f"{remote}..{target}"
            for commit in self.git("rev-list", revisions).splitlines():
                if self.overrides:
                    self.overrides.check_unpublished_commit(commit)
            for line in self.git("rev-list", "--objects", revisions).splitlines():
                self.scan_object(line.split(" ", 1)[0])
            try:
                self.git("push", "origin", "HEAD:main", timeout=900)
            except (TimeoutError, RuntimeError) as first_error:
                # A lost response does not establish that the push failed.
                self.git("fetch", "origin", "main")
                if self.git("merge-base", "--is-ancestor", target, "origin/main", check=False)[0]:
                    if isinstance(first_error, TimeoutError) and not (self.stop_event and self.stop_event.is_set()):
                        self.git("push", "origin", "HEAD:main", timeout=900)
                    else:
                        raise first_error
            self.published_commits += 1
            self.queued_commits = 0
            self.last_publish_failure = self.last_publish_error = None
            result = {"state": "published", "commit": target, "time": utc_now()}
            atomic_json(self.pending_path, result)
            self.logger("publication_finished", message="Committed work published to main.")
            return result
        except Exception as error:
            result = {"state": "pending", "reason": redact(error), "time": utc_now()}
            self.last_publish_failure = time.monotonic()
            self.last_publish_error = result["reason"]
            atomic_json(self.pending_path, result)
            self.logger("publication_pending", reason=result["reason"])
            return result

    def checkpoint(self, paths, description, force=False):
        commit = self.commit_paths(paths, description)
        if commit is None:
            return {"state": "unchanged"}
        self.queued_commits += 1
        if not self.enabled:
            return {"state": "local_only", "commit": commit}
        cooling_down = self.last_publish_failure is not None and time.monotonic()-self.last_publish_failure < 300
        if force or (not cooling_down and (self.queued_commits >= self.publish_every or time.monotonic()-self.last_publish_attempt >= 600)):
            return self.push()
        result = {"state": "queued", "commit": commit, "queued_commits": self.queued_commits, "time": utc_now()}
        pending_record = dict(result)
        if cooling_down:
            pending_record.update(state="pending", reason=self.last_publish_error, retry_cooldown_seconds=300)
        atomic_json(self.pending_path, pending_record)
        self.logger("publication_queued", message=f"Committed locally; {self.queued_commits}/{self.publish_every} checkpoints queued for one push.")
        return result
