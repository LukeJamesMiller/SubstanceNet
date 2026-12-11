#!/usr/bin/env python3
"""Install the execution entrypoint alongside the existing SubstanceNet runtime.

No existing supervisor module, budget module, repository file, credential, or
spending ledger is replaced. New execution files are backed up when updated.
Installation uses the same repository lock as both runtime entrypoints.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import tempfile
from urllib.parse import urlsplit
import uuid

VERSION = "2026-12-execution-11"
MANIFEST_NAME = "EXECUTION_UPDATE_MANIFEST.json"
PRESERVED_MODULES = {
    "substancenet_supervisor.py", "substancenet_production.py",
    "substancenet_budget.py", "substancenet_overrides.py",
    "substancenet_status.py", "substancenet_research.py",
    "substancenet_context.py", "substancenet_gates.py",
    "substancenet_reporting.py",
}
ENTRYPOINTS = {"substancenet_run.py", "substancenet_workflows.py", "substancenet_recipes.py",
               "substancenet_worker_capacity.py", "substancenet_worker_coordination.py"}


class InstallationError(RuntimeError):
    pass


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical_repository_identity(remote_url):
    """Keep the original supervisor's ledger and lock identity."""
    match = re.fullmatch(r"git@github\.com:(.+)", remote_url, re.I)
    if match:
        repository_path = match.group(1)
    else:
        parsed = urlsplit(remote_url)
        if parsed.hostname is None or parsed.hostname.lower() != "github.com":
            return remote_url
        if parsed.password or (parsed.username and parsed.scheme != "ssh"):
            raise InstallationError("Keep Git credentials in the environment, not the origin URL.")
        if parsed.query or parsed.fragment:
            raise InstallationError("The GitHub origin must not contain a query or fragment.")
        repository_path = parsed.path
    repository_path = repository_path.strip("/").lower()
    if repository_path.endswith(".git"):
        repository_path = repository_path[:-4]
    if len(repository_path.split("/")) != 2:
        raise InstallationError("The GitHub origin must identify one owner and repository.")
    return "github.com/" + repository_path


def git_read(repository, *arguments):
    environment = os.environ.copy()
    environment.update(GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0")
    try:
        result = subprocess.run(
            ["git", "-C", str(repository), *arguments], env=environment,
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise InstallationError("Could not read the checkout's local Git configuration.") from error
    if result.returncode:
        raise InstallationError("--repo must be a Git checkout with an origin remote.")
    return result.stdout.strip()


def resolve_state_directory(repository):
    identity = canonical_repository_identity(git_read(repository, "remote", "get-url", "origin"))
    return Path.home() / ".substancenet-runtime" / digest(identity.encode())[:16]


def owned_directory(path):
    path = Path(path).expanduser().absolute()
    if path.is_symlink():
        raise InstallationError(f"Use the real directory path, not a symlink: {path}")
    try:
        metadata = path.stat()
    except FileNotFoundError as error:
        raise InstallationError(f"Directory does not exist: {path}") from error
    if not stat.S_ISDIR(metadata.st_mode) or metadata.st_uid != os.geteuid():
        raise InstallationError(f"Run the installer as the owner of {path}.")
    if not os.access(path, os.W_OK | os.X_OK):
        raise InstallationError(f"Directory is not writable: {path}")
    return path.resolve()


def regular_bytes(path):
    """Reject symlinks and special files instead of replacing their targets."""
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    except OSError as error:
        raise InstallationError(f"Expected a readable regular file: {path}") from error
    with os.fdopen(descriptor, "rb") as stream:
        metadata = os.fstat(stream.fileno())
        if not stat.S_ISREG(metadata.st_mode):
            raise InstallationError(f"Expected a regular file: {path}")
        return stream.read(), metadata


@contextmanager
def supervisor_lock(state_directory):
    """Use, never replace, the shared lock. The ledger is not opened."""
    state_directory = Path(state_directory)
    state_directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    owned_directory(state_directory)
    lock_path = state_directory / "supervisor.lock"
    descriptor = os.open(lock_path, os.O_RDWR | os.O_CREAT | os.O_CLOEXEC | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "a+b") as lock:
        metadata = os.fstat(lock.fileno())
        if not stat.S_ISREG(metadata.st_mode) or metadata.st_uid != os.geteuid():
            raise InstallationError("The existing supervisor lock has unexpected ownership or type.")
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise InstallationError(
                "The agent is running. Stop it and wait for the shell prompt, then rerun this installer."
            ) from error
        yield


def _allowed_path(name):
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or "\\" in name or str(path) != name:
        return False
    if path.name in PRESERVED_MODULES:
        return False
    if len(path.parts) == 1:
        return name in ENTRYPOINTS or (name.startswith("substancenet_execution_") and name.endswith(".py"))
    return path.parts[0] in {"adapters", "execution_update"} or name == "scripts/launch_execution.sh"


def package_payload(package):
    manifest_bytes, _ = regular_bytes(package / MANIFEST_NAME)
    manifest = json.loads(manifest_bytes)
    if manifest.get("version") != VERSION or not isinstance(manifest.get("files"), dict):
        raise InstallationError("Unrecognized execution update manifest.")
    if not ENTRYPOINTS.issubset(manifest["files"]):
        raise InstallationError("The update is missing an execution module.")
    payload = {}
    for name, specification in manifest["files"].items():
        if not isinstance(name, str) or not _allowed_path(name):
            raise InstallationError(f"The package contains an unsupported destination: {name}")
        for parent in (package / name).parents:
            if parent == package:
                break
            if parent.is_symlink():
                raise InstallationError(f"The package contains a symlink: {name}")
        data, _ = regular_bytes(package / name)
        if not isinstance(specification, dict) or digest(data) != specification.get("sha256"):
            raise InstallationError(f"Package checksum mismatch: {name}")
        mode = specification.get("mode", 0o600)
        if type(mode) is not int or mode not in (0o600, 0o700, 0o644, 0o755):
            raise InstallationError(f"Unsupported file mode: {name}")
        if name.endswith(".py"):
            compile(data, name, "exec")
        payload[name] = (data, mode)
    return manifest, payload


def atomic_write(destination, data, mode=0o600):
    descriptor, temporary = tempfile.mkstemp(prefix=".execution-update-", dir=destination.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
            os.fchmod(stream.fileno(), mode)
        os.replace(temporary, destination)
    finally:
        Path(temporary).unlink(missing_ok=True)


def install(runtime, repo, package=None, dry_run=False):
    runtime, repository = owned_directory(runtime), owned_directory(repo)
    package = Path(package or Path(__file__).parent).resolve()
    if runtime == repository or runtime in repository.parents or repository in runtime.parents:
        raise InstallationError("Runtime and repository must be separate directories.")
    if runtime == package or runtime in package.parents or package in runtime.parents:
        raise InstallationError("Extract the update outside the runtime directory.")
    if Path(git_read(repository, "rev-parse", "--show-toplevel")).resolve() != repository:
        raise InstallationError("--repo must point to the checkout root.")
    manifest, payload = package_payload(package)
    with supervisor_lock(resolve_state_directory(repository)):
        previous = {}
        changed = []
        for name, (incoming, mode) in payload.items():
            destination = runtime / name
            for parent in destination.parents:
                if parent == runtime:
                    break
                if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
                    raise InstallationError(f"Destination parent is not a real directory: {parent}")
            if destination.exists() or destination.is_symlink():
                data, metadata = regular_bytes(destination)
                if metadata.st_uid != os.geteuid():
                    raise InstallationError(f"Run as the owner of {destination}.")
                previous[name] = (data, stat.S_IMODE(metadata.st_mode))
                if incoming != data or mode != stat.S_IMODE(metadata.st_mode):
                    changed.append(name)
            else:
                previous[name] = (None, None)
                changed.append(name)
        if dry_run or not changed:
            return {"state": "validated" if dry_run else "already_installed", "version": VERSION,
                    "changes": changed, "backup": None, "preserved_existing_runtime": True}
        backup_root = runtime / "execution-update-backups"
        if backup_root.is_symlink():
            raise InstallationError("The backup directory must not be a symlink.")
        backup_root.mkdir(mode=0o700, exist_ok=True)
        backup = backup_root / (datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8])
        backup.mkdir(mode=0o700)
        for name in changed:
            prior, mode = previous[name]
            if prior is not None:
                destination = backup / name
                destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                atomic_write(destination, prior, mode)
        atomic_write(backup / "backup.json", (json.dumps({
            "version": VERSION, "changed_files": changed,
            "previously_absent": [name for name in changed if previous[name][0] is None],
        }, indent=2) + "\n").encode())
        touched = []
        created_directories = []
        try:
            ordered = sorted(changed, key=lambda name: (name == "substancenet_run.py", name))
            for name in ordered:
                destination = runtime / name
                missing_parents = []
                for parent in destination.parents:
                    if parent == runtime or parent.exists():
                        break
                    missing_parents.append(parent)
                for parent in reversed(missing_parents):
                    parent.mkdir(mode=0o700)
                    created_directories.append(parent)
                touched.append(name)
                atomic_write(destination, *payload[name])
            return {"state": "installed", "version": manifest["version"], "changes": changed,
                    "backup": str(backup), "preserved_existing_runtime": True}
        except BaseException:
            for name in reversed(touched):
                data, mode = previous[name]
                if data is None:
                    (runtime / name).unlink(missing_ok=True)
                else:
                    atomic_write(runtime / name, data, mode)
            for directory in reversed(created_directories):
                try:
                    directory.rmdir()
                except OSError:
                    pass
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", required=True, type=Path)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--dry-run", action="store_true")
    arguments = parser.parse_args()
    try:
        result = install(arguments.runtime, arguments.repo, dry_run=arguments.dry_run)
    except (InstallationError, OSError, ValueError, KeyError, TypeError, SyntaxError) as error:
        parser.exit(1, "Installation stopped: " + str(error) + "\n")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
