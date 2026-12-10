#!/usr/bin/env python3
"""Preserve unique work and remove four explicitly identified old checkouts."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tarfile
from urllib.parse import urlsplit


STATE_ID = "e9ec1268e482f85d"
RESEARCH_RUN = "20261204T135333Z-0ab42e79"
TARGET_HEADS = {
    "row_19_a76374f8f7ee": "630be7ac099c72e70bbd28944e49433df16b39b7",
    "row_34_08a83762ceb4": "630be7ac099c72e70bbd28944e49433df16b39b7",
    "row_35_c3589372b803": "630be7ac099c72e70bbd28944e49433df16b39b7",
    "row_25_c8c849aaa6d5": "2f856e6bf17144cdf7a28f2dda004ecaf0fe9434",
}
GARBAGE_NAME = "tmp_pack_zmmuHr"
FREE_RESERVE_BYTES = 5_000_000_000
VERSION = 1


def running_git_process_names():
    result = subprocess.run(["ps", "-eo", "comm="], check=True, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return sorted({name for line in result.stdout.splitlines()
                   if (name := Path(line.strip()).name) == "git" or name.startswith("git-")})


def require_no_git_processes():
    names = running_git_process_names()
    if names:
        raise RuntimeError("Git processes are active; stop here: " + ", ".join(names))


def git(repository, *arguments, check=True):
    environment = os.environ.copy()
    environment.update(GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
    result = subprocess.run(["git", "-c", "gc.auto=0", "-c", "maintenance.auto=false",
                             "-C", str(repository), *arguments], env=environment,
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if check and result.returncode:
        raise RuntimeError("Git " + arguments[0] + " failed: " + result.stderr.decode(errors="replace")[-1500:])
    return result


def git_text(repository, *arguments):
    return git(repository, *arguments).stdout.decode().strip()


def git_path(repository, name):
    path = Path(git_text(repository, "rev-parse", "--git-path", name))
    return (repository / path).resolve() if not path.is_absolute() else path.resolve()


def common_directory(repository):
    path = Path(git_text(repository, "rev-parse", "--git-common-dir"))
    return (repository / path).resolve() if not path.is_absolute() else path.resolve()


def validate_repository(repository):
    if Path(git_text(repository, "rev-parse", "--show-toplevel")).resolve() != repository:
        raise RuntimeError("--repo must identify the main SubstanceNet checkout root")
    common = common_directory(repository)
    if Path(git_text(repository, "rev-parse", "--absolute-git-dir")).resolve() != common:
        raise RuntimeError("--repo must identify the main checkout, not a linked worktree")
    origin = git_text(repository, "remote", "get-url", "origin")
    if origin.startswith("git@github.com:"):
        name = origin.split(":", 1)[1]
    else:
        address = urlsplit(origin)
        if (address.hostname != "github.com" or address.password or address.query or address.fragment
                or (address.username and address.scheme != "ssh")):
            raise RuntimeError("The checkout origin is not the expected SubstanceNet repository")
        name = address.path
    name = name.strip("/").lower()
    if name.endswith(".git"):
        name = name[:-4]
    identity = "github.com/" + name
    if (identity != "github.com/lukejamesmiller/substancenet"
            or hashlib.sha256(identity.encode()).hexdigest()[:16] != STATE_ID):
        raise RuntimeError("The checkout does not match the verified SubstanceNet runtime identity")
    return common


@contextmanager
def supervisor_lock(state_directory):
    path = state_directory / "supervisor.lock"
    try:
        descriptor = os.open(path, os.O_RDWR | os.O_NOFOLLOW)
    except OSError as error:
        raise RuntimeError("The existing runtime supervisor lock could not be opened") from error
    with os.fdopen(descriptor, "a+b") as lock:
        if not stat.S_ISREG(os.fstat(lock.fileno()).st_mode):
            raise RuntimeError("The existing supervisor lock is not a regular file")
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("The supervisor is running; wait for it to stop before cleanup") from None
        yield


def file_identity(path):
    value = path.lstat()
    return [value.st_dev, value.st_ino, value.st_mode, value.st_size, value.st_mtime_ns, value.st_ctime_ns]


def remove_reported_garbage(repository, common):
    path = common / "objects/pack" / GARBAGE_NAME
    if not path.exists() and not path.is_symlink():
        return dict(state="already_absent", path=str(path), bytes=0)
    before = file_identity(path)
    if path.is_symlink() or not stat.S_ISREG(before[2]) or path.resolve() != path:
        raise RuntimeError("The exact temporary pack path is not an ordinary repository file")
    require_no_git_processes()
    result = git(repository, "count-objects", "-v")
    reported = set()
    for line in (result.stdout + b"\n" + result.stderr).decode(errors="replace").splitlines():
        if "garbage found: " in line:
            value = Path(line.split("garbage found: ", 1)[1].strip())
            reported.add((repository / value).resolve() if not value.is_absolute() else value.resolve())
    if path not in reported:
        raise RuntimeError("Git did not identify the exact temporary pack as garbage; it was retained")
    require_no_git_processes()
    if file_identity(path) != before:
        raise RuntimeError("The temporary pack changed during inspection; it was retained")
    path.unlink()
    return dict(state="removed", path=str(path), bytes=before[3])


def private_directory(path):
    if path.is_symlink() or path.resolve() != path.absolute():
        raise RuntimeError("Recovery directory or an ancestor is redirected by a symbolic link")
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    if path.stat().st_uid != os.geteuid():
        raise RuntimeError("Recovery directory has unexpected ownership")
    os.chmod(path, 0o700)


def ensure_space(production_root, incoming=0):
    if shutil.disk_usage(production_root).free < FREE_RESERVE_BYTES + incoming:
        raise RuntimeError("Insufficient recovery-volume space to preserve the 5 GB free reserve; worktree retained")


def sync_directory(path):
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def write_bytes(path, content, production_root):
    ensure_space(production_root, len(content))
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("wb") as stream:
        os.chmod(temporary, 0o600)
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)
    sync_directory(path.parent)


def write_json(path, value, production_root):
    write_bytes(path, (json.dumps(value, indent=2, sort_keys=True) + "\n").encode(), production_root)


def nul_paths(content):
    return [os.fsdecode(value) for value in content.split(b"\0") if value]


def checked_path(root, name):
    relative = Path(name)
    if relative.is_absolute() or ".." in relative.parts or not relative.parts or relative.parts[0] == ".git":
        raise RuntimeError("A unique-file path escapes the selected worktree")
    path = root / relative
    if not path.parent.resolve().is_relative_to(root):
        raise RuntimeError("A unique-file parent resolves outside the selected worktree")
    return path


def unique_snapshot(worktree):
    arguments = ["--name-only", "--no-renames", "--no-ext-diff", "--no-textconv", "-z"]
    staged = nul_paths(git(worktree, "diff", "--cached", *arguments).stdout)
    working = nul_paths(git(worktree, "diff", *arguments).stdout)
    # Deliberately omit --exclude-standard: ignored files must also survive.
    untracked = nul_paths(git(worktree, "ls-files", "--others", "--directory", "--no-empty-directory", "-z").stdout)
    files = {}

    def inspect(name):
        name = name.rstrip("/")
        path = checked_path(worktree, name)
        if not path.exists() and not path.is_symlink():
            return
        identity = file_identity(path)
        if not any(test(identity[2]) for test in (stat.S_ISREG, stat.S_ISDIR, stat.S_ISLNK)):
            raise RuntimeError("A unique artifact is a special file; worktree retained: " + name)
        record = dict(stat=identity)
        if stat.S_ISLNK(identity[2]):
            record["link"] = os.readlink(path)
        files[name] = record
        if stat.S_ISDIR(identity[2]):
            for child in sorted(path.iterdir()):
                inspect(child.relative_to(worktree).as_posix())

    for name in sorted(set(staged + working + untracked)):
        inspect(name)
    index = git_path(worktree, "index")
    return dict(staged=staged, working=working, untracked=untracked,
                index_path=str(index), index_stat=file_identity(index), files=files)


def validate_worktree(repository, common, worktree, expected_head):
    if worktree.is_symlink() or worktree.resolve() != worktree:
        raise RuntimeError("The exact selected worktree path is redirected; it was retained")
    paths = {Path(os.fsdecode(line[9:])).resolve()
             for line in git(repository, "worktree", "list", "--porcelain", "-z").stdout.split(b"\0")
             if line.startswith(b"worktree ")}
    if worktree not in paths or common_directory(worktree) != common:
        raise RuntimeError("Selected directory is not a linked worktree of this repository")
    if git(worktree, "symbolic-ref", "-q", "HEAD", check=False).returncode != 1:
        raise RuntimeError("Selected old worktree is not detached; it was retained")
    if git_text(worktree, "rev-parse", "HEAD") != expected_head:
        raise RuntimeError("Selected worktree HEAD differs from the verified expected HEAD; it was retained")
    entries = git(worktree, "ls-files", "--stage", "-z").stdout.split(b"\0")
    if any(entry.startswith(b"160000 ") for entry in entries if entry):
        raise RuntimeError("Selected worktree contains a submodule; it was retained")
    if any(entry.split(b"\t", 1)[0].split()[-1] != b"0" for entry in entries if entry):
        raise RuntimeError("Selected worktree has an unmerged index; it was retained")
    flags = git(worktree, "ls-files", "-v", "-z").stdout.split(b"\0")
    if any(entry[:1].islower() or entry.startswith(b"S ") for entry in flags if entry):
        raise RuntimeError("Selected worktree has assume-unchanged or skip-worktree flags that can hide edits; it was retained")
    if any(line.startswith(b"160000 ") for line in git(worktree, "ls-tree", "-r", "-z", "HEAD").stdout.split(b"\0")):
        raise RuntimeError("Selected worktree HEAD contains a submodule; it was retained")


class SpaceCheckedWriter:
    def __init__(self, stream, production_root):
        self.stream, self.production_root = stream, production_root

    def write(self, data):
        ensure_space(self.production_root, len(data))
        return self.stream.write(data)


def save_patch(worktree, path, cached, production_root):
    temporary = path.with_name(path.name + ".tmp")
    environment = os.environ.copy()
    environment.update(GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
    command = ["git", "-C", str(worktree), "diff", "--binary", "--full-index", "--no-renames", "--no-ext-diff", "--no-textconv"]
    if cached:
        command.append("--cached")
    with temporary.open("wb") as stream, tempfile_error_stream(path.parent) as errors:
        os.chmod(temporary, 0o600)
        process = subprocess.Popen(command, env=environment, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=errors)
        try:
            while block := process.stdout.read(1024 * 1024):
                ensure_space(production_root, len(block))
                stream.write(block)
            if process.wait():
                raise RuntimeError("Git diff could not preserve the selected worktree changes")
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            process.kill()
            process.wait()
            raise
        finally:
            process.stdout.close()
    temporary.replace(path)
    sync_directory(path.parent)


@contextmanager
def tempfile_error_stream(directory):
    import tempfile
    with tempfile.TemporaryFile(dir=directory) as stream:
        yield stream


def preserve_worktree(repository, worktree, expected_head, backup, production_root):
    private_directory(backup)
    snapshot = unique_snapshot(worktree)
    required = sum(record["stat"][3] for record in snapshot["files"].values() if stat.S_ISREG(record["stat"][2]))
    ensure_space(production_root, required + snapshot["index_stat"][3] + 2_000_000)
    count = sum(not stat.S_ISDIR(record["stat"][2]) for record in snapshot["files"].values())
    print(f"Preserving {worktree.name}: {count} unique files ({required / 1024**3:.3f} GiB), plus Git changes", flush=True)
    metadata_path = backup / "metadata.json"
    if metadata_path.exists():
        saved = json.loads(metadata_path.read_bytes())
        if (saved.get("worktree") != str(worktree) or saved.get("head") != expected_head
                or saved.get("snapshot") != snapshot):
            raise RuntimeError("Existing recovery backup describes a different source state; both copies retained")
    reference = f"refs/maintenance/old-research-worktrees/{RESEARCH_RUN}/{worktree.name}"
    existing = git(repository, "rev-parse", "--verify", reference, check=False)
    if existing.returncode == 0 and existing.stdout.decode().strip() != expected_head:
        raise RuntimeError("The private recovery reference already points elsewhere; worktree retained")
    if existing.returncode:
        git(repository, "update-ref", reference, expected_head, "0" * 40)
    metadata = dict(version=VERSION, worktree=str(worktree), head=expected_head,
                    recovery_ref=reference, snapshot=snapshot)
    write_json(metadata_path, metadata, production_root)
    save_patch(worktree, backup / "staged.patch", True, production_root)
    save_patch(worktree, backup / "working.patch", False, production_root)
    write_bytes(backup / "index", Path(snapshot["index_path"]).read_bytes(), production_root)
    temporary = backup / "files.tar.tmp"
    with temporary.open("wb") as stream:
        os.chmod(temporary, 0o600)
        with tarfile.open(fileobj=SpaceCheckedWriter(stream, production_root), mode="w|", dereference=False) as archive:
            for name in sorted(snapshot["files"]):
                archive.add(checked_path(worktree, name), arcname=name, recursive=False)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(backup / "files.tar")
    sync_directory(backup)
    with tarfile.open(backup / "files.tar", "r:") as archive:
        members = {member.name.rstrip("/"): member for member in archive.getmembers()}
    if set(members) != set(snapshot["files"]):
        raise RuntimeError("Recovery archive file list differs; worktree retained")
    for name, record in snapshot["files"].items():
        member = members[name]
        if (stat.S_ISREG(record["stat"][2]) and not member.islnk() and member.size != record["stat"][3]) or (
                stat.S_ISLNK(record["stat"][2]) and (not member.issym() or member.linkname != record["link"])):
            raise RuntimeError("Recovery archive entry differs; worktree retained")
    if unique_snapshot(worktree) != snapshot:
        raise RuntimeError("Selected worktree changed during backup; worktree retained")
    sizes = {name: (backup / name).stat().st_size for name in ("files.tar", "staged.patch", "working.patch", "index")}
    write_json(backup / "backup-ready.json", dict(metadata, saved_bytes=sizes), production_root)
    return metadata


def cleanup(repository, production_root, home=None):
    repository, production_root = Path(repository).expanduser().resolve(), Path(production_root).expanduser().resolve()
    home = Path(home).expanduser().resolve() if home is not None else Path.home().resolve()
    if not production_root.is_dir() or production_root.is_relative_to(repository):
        raise RuntimeError("Recovery requires the existing separate production-volume directory")
    state = home / ".substancenet-runtime" / STATE_ID
    targets_root = state / "research_worktrees" / RESEARCH_RUN
    backup_root = production_root / "recovery" / ("old-research-worktrees-" + RESEARCH_RUN)
    report = dict(version=VERSION, recovery_directory=str(backup_root), worktrees=[])
    with supervisor_lock(state):
        require_no_git_processes()
        common = validate_repository(repository)
        report["garbage"] = remove_reported_garbage(repository, common)
        private_directory(backup_root)
        for name, expected_head in TARGET_HEADS.items():
            worktree = targets_root / name
            if not worktree.exists() and not worktree.is_symlink():
                report["worktrees"].append(dict(name=name, state="already_absent"))
                continue
            require_no_git_processes()
            validate_worktree(repository, common, worktree, expected_head)
            backup = backup_root / name
            metadata = preserve_worktree(repository, worktree, expected_head, backup, production_root)
            require_no_git_processes()
            validate_worktree(repository, common, worktree, expected_head)
            if unique_snapshot(worktree) != metadata["snapshot"]:
                raise RuntimeError("Selected worktree changed before removal; worktree retained")
            ensure_space(production_root)
            git(repository, "worktree", "remove", "--force", str(worktree))
            result = dict(name=name, state="removed", worktree=str(worktree), head=expected_head,
                          recovery_ref=metadata["recovery_ref"], backup=str(backup))
            write_json(backup / "complete.json", result, production_root)
            report["worktrees"].append(result)
            print("Removed " + name + "; unique work retained in " + str(backup), flush=True)
    report["root_available_bytes"] = shutil.disk_usage(Path("/")).free
    report["recovery_available_bytes"] = shutil.disk_usage(production_root).free
    print(f"Available: root {report['root_available_bytes'] / 1024**3:.2f} GiB; "
          f"data volume {report['recovery_available_bytes'] / 1024**3:.2f} GiB", flush=True)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--production-root", type=Path, required=True)
    args = parser.parse_args(argv)
    os.umask(0o077)
    try:
        result = cleanup(args.repo, args.production_root)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        parser.exit(1, "Cleanup stopped: " + str(error) + "\n")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
