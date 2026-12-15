"""Census publication that synchronizes owner edits without ending useful work."""
from __future__ import annotations

import hashlib
from contextlib import contextmanager
import os
import signal
import subprocess
import threading
import time

from substancenet_execution_publication import GitPublication
from substancenet_execution_state import atomic_json, redact, utc_now
from substancenet_census_auth import census_git_authentication
from substancenet_census_sync import synchronize_census_repository


class CensusPublication(GitPublication):
    def __init__(self, repository, state_directory, logger, snapshot, enabled=True, publish_every=10,
                 deadline=None, stop_event=None):
        super().__init__(repository, state_directory, logger, deadline=deadline, stop_event=stop_event,
                         enabled=enabled, publish_every=publish_every)
        self.snapshot_name = snapshot
        self.owner_controls = None
        self.authorized_documents = {}
        self.authentication = {}
        self._git_context = threading.local()

    @contextmanager
    def authenticated(self):
        environment = dict(os.environ)
        previous = getattr(self._git_context, "environment", None)
        with census_git_authentication(self.repository, self.state_directory, environment=environment) as details:
            self._git_context.environment = environment
            try:
                yield details
            finally:
                self._git_context.environment = previous

    def git(self, *arguments, timeout=180, check=True, binary=False):
        if self.stop_event is not None and self.stop_event.is_set():
            raise TimeoutError("Git operation was not started because the run is stopping.")
        if self.deadline is not None:
            timeout = min(timeout, self.deadline - time.monotonic())
        if timeout <= 0:
            raise TimeoutError("Git operation reached its configured deadline.")
        environment = dict(getattr(self._git_context, "environment", None) or os.environ)
        environment["GIT_TERMINAL_PROMPT"] = "0"
        process = subprocess.Popen(["git", "-C", str(self.repository), *arguments], env=environment,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        started = time.monotonic()
        try:
            while True:
                try:
                    stdout, stderr = process.communicate(timeout=min(1, timeout))
                    break
                except subprocess.TimeoutExpired:
                    if time.monotonic() - started >= timeout or (self.stop_event is not None and self.stop_event.is_set()):
                        raise TimeoutError("Git " + arguments[0] + " reached its operation timeout; publication will retry.")
        except BaseException:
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

    def authorize_generated_document(self, name, content):
        if name not in {"QUESTIONS.md", "CENSUS.md"}:
            raise ValueError("Only the census question interface and launch guide are generated documents.")
        self.authorized_documents[name] = hashlib.sha256(content).hexdigest()

    def validate_paths(self, paths):
        normal = []
        for name in paths:
            if name in self.authorized_documents:
                path = self.repository / name
                if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != self.authorized_documents[name]:
                    raise ValueError("A generated control document changed after review: " + name)
                normal.append(name)
            else:
                normal.extend(super().validate_paths([name]))
        return sorted(set(normal))

    def local_ready(self):
        return (self.git("branch", "--show-current") == "main"
                and not self.git("ls-files", "--unmerged", "-z", binary=True)
                and not self.git("diff", "--cached", "--name-only", "-z", binary=True)
                and all(self.git("rev-parse", "--quiet", "--verify", ref, check=False)[0]
                        for ref in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD")))

    def synchronize(self):
        with self.authenticated() as authentication:
            self.authentication = dict(authentication)
            return synchronize_census_repository(self, self.snapshot_name)

    def push(self):
        if not self.enabled:
            return {"state": "local_only", "commit": self.git("rev-parse", "HEAD")}
        self.last_publish_attempt = time.monotonic()
        try:
            with self.authenticated() as authentication:
                self.authentication = dict(authentication)
                synchronize_census_repository(self, self.snapshot_name)
                target = self.git("rev-parse", "HEAD")
                remote = self.git("rev-parse", "origin/main")
                if self.git("merge-base", "--is-ancestor", target, remote, check=False)[0] != 0:
                    revisions = f"{remote}..{target}"
                    for commit in self.git("rev-list", revisions).splitlines():
                        if self.overrides:
                            self.overrides.check_unpublished_commit(commit)
                    for line in self.git("rev-list", "--objects", revisions).splitlines():
                        self.scan_object(line.split(" ", 1)[0])
                    try:
                        self.git("push", "origin", "HEAD:main", timeout=900)
                    except (RuntimeError, TimeoutError):
                        self.git("fetch", "origin", "main")
                        if self.git("merge-base", "--is-ancestor", target, "origin/main", check=False)[0]:
                            raise
                self.authentication.update(authentication_verified=True, verified_utc=utc_now())
                result = {"state": "published", "commit": target, "time": utc_now()}
                self.published_commits += 1
                self.queued_commits = 0
                self.last_publish_failure = self.last_publish_error = None
                atomic_json(self.pending_path, result)
                self.logger("publication_finished", message="Committed work published to main.")
                return result
        except Exception as error:
            result = {"state": "pending", "reason": redact(error), "time": utc_now()}
            self.last_publish_failure, self.last_publish_error = time.monotonic(), result["reason"]
            atomic_json(self.pending_path, result)
            self.logger("publication_pending", reason=result["reason"])
            return result
