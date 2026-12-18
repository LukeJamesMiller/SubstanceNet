#!/usr/bin/env python3
"""Check, install or undo a SubstanceNet format update on the stopped droplet.

Run from the extracted package with python3 runtime/tools/apply_format_support.py.
The default is a dry run. Add --apply to write or --rollback BACKUP to check a
previous installation. Add --apply to --rollback BACKUP to restore its files.
"""
import argparse
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import time


STATE = Path(".substancenet-runtime/e9ec1268e482f85d")
TASK = "517bfebe48b5ebafe1c6"
AGENT = "SubstanceNet_Next_Review_04"
MANIFEST = "FORMAT_MANIFEST.json"
BACKUP_PREFIX = "substancenet-format-backup-"
# The stopped controller may still use the exact predecessor of the scope correction.
# Only the controller prompts changed between these reviewed baselines.
PREVIOUS_CONTROLLER = {
    f"runtime/{AGENT}/AGENTS.md": "0a1d2036bdd14a4041e38faa5b6ff7827461ec0c463670d313dd7134234d56bd",
    f"runtime/{AGENT}/next_agent/agent.py": "5dab782187679414da41eb138a2dca940643ebc48b299795dd374d3a030fdbd6",
    f"runtime/{AGENT}/next_agent/supervisor.py": "4699e14f356821edb82f23e64c991dc2d929e08489fa9a8e3eb647f60eb1b3ae",
}
SOURCE = re.compile(
    r"runtime/(?:SubstanceNet/(?:substancenet_master_[a-z0-9_]+\.py|checks/test_[a-z0-9_]+\.py)"
    rf"|{AGENT}/(?:AGENTS\.md|next_agent/[a-z0-9_]+\.py|tests/test_[a-z0-9_]+\.py))"
)


def destination(key):
    if key == "AGENTS.md":
        return "SubstanceNet/AGENTS.md"
    if (not SOURCE.fullmatch(key) or key.endswith("/historical_fixes.py")
            or "/substancenet_master_lehd" in key):
        raise ValueError(f"Outside the format update scope: {key}")
    return key.removeprefix("runtime/")


def checked(path):
    if path.resolve() != path or path.is_symlink():
        raise ValueError(f"Refusing a linked path: {path}")
    if path.exists() and not path.is_file():
        raise ValueError(f"Expected a regular file: {path}")
    return path


def digest(data):
    return None if data is None else hashlib.sha256(data).hexdigest()


def load(path):
    return json.loads(checked(path).read_bytes())


@contextmanager
def stopped(home, wait_seconds=0):
    """Hold the same locks as the launcher. Do not change any owner controls."""
    state = home / STATE
    master = state / "parquet-master"
    stop = master / "stop.json"
    latest = master / "latest.json"
    locks = [state / "supervisor.lock", master / TASK / "next-agent/controller.lock"]
    if checked(latest).exists():
        task = load(latest)
        if task.get("task_key") != TASK:
            raise ValueError("Latest task does not match the reviewed master.")
        if task.get("work_directory"):
            work_lock = Path(task["work_directory"]) / ".parallel-coordinator.lock"
            if checked(work_lock).exists():
                locks.append(work_lock)
    deadline = time.monotonic() + wait_seconds
    with ExitStack() as stack:
        for path in locks:
            handle = stack.enter_context(checked(path).open("rb"))
            waiting = False
            while True:
                try:
                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() >= deadline or not checked(stop).is_file():
                        raise ValueError(f"Controller or conversion busy: {path.name}") from None
                    if not waiting:
                        print(f"Waiting for the stopped controller to release {path.name}", flush=True)
                        waiting = True
                    time.sleep(1)
        if not checked(stop).is_file():
            raise ValueError("Stop the controller first with ~/SubstanceNet/substancenet stop")
        yield stop


def dependencies(home):
    """Inspect the existing interpreters without pip, internet or bytecode writes."""
    data = home / "substancenet-parquet/bin/python"

    def available(exe, code):
        try:
            return subprocess.run([str(exe), "-IB", "-c", code], timeout=20,
                                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            return False

    def report(name, tests, remedy):
        for exe, code in tests:
            if available(exe, code):
                print(f"Available: {name} ({exe})")
                return
        print(f"Unavailable: {name}. {remedy}")

    report("Parquet writes", [(data, "import pyarrow.parquet")],
           "Restore pyarrow==20.0.0 in ~/substancenet-parquet.")
    report("XLS including IRS archives", [(data, "import xlrd; assert xlrd.__version__ == '2.0.2'")],
           "Install xlrd==2.0.2 in ~/substancenet-parquet for full support.")
    gdal = ('from osgeo import ogr; assert ogr.GetDriverByName("OpenFileGDB") '
            'and hasattr(ogr.Geometry, "ExportToIsoWkb")')
    report("FileGDB", [(exe, gdal) for exe in (data, Path("/usr/bin/python3"))],
           "Install python3-gdal for system Python or enable GDAL in ~/substancenet-parquet.")
    for module in ("openpyxl", "pypdf"):
        report("inspection with " + module, [(data, "import " + module)],
               f"Install {module} in ~/substancenet-parquet if needed.")
    try:
        drivers = subprocess.run(["ogrinfo", "--formats"], stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                 check=True, timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        drivers = b""
    for driver in ("OpenFileGDB", "ESRI Shapefile"):
        if driver.encode() in drivers:
            print(f"Available: {driver} preview (ogrinfo)")
        else:
            print(f"Unavailable: {driver} preview. Install gdal-bin with the {driver} driver.")


def merge(path, base, incoming):
    """Git reports conflicts without editing any participant."""
    if not base.is_file() or not incoming.is_file():
        raise ValueError("Missing merge input")
    result = subprocess.run(["git", "merge-file", "-p", "--", str(path), str(base), str(incoming)],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    if result.returncode:
        raise ValueError(f"Conflict. Keep the installed version and reconcile {path}")
    print(f"Preserving local edits: {path}")
    return result.stdout


@dataclass
class Change:
    key: str
    path: Path
    old: bytes | None
    new: bytes | None
    mode: int

    def reverse(self):
        return Change(self.key, self.path, self.new, self.old, self.mode)


def current(path):
    return checked(path).read_bytes() if path.exists() or path.is_symlink() else None


def plans(package, home, rollback):
    source = checked(package / MANIFEST).read_bytes()
    manifest = json.loads(source)
    if manifest["version"] != 1 or not manifest["files"]:
        raise ValueError("Unsupported or empty manifest")
    files = manifest["files"]
    if rollback:
        if rollback.parent != home or not rollback.name.startswith(BACKUP_PREFIX):
            raise ValueError("Choose an installer backup in your home directory.")
        saved = load(rollback / "backup.json")
        if saved["manifest_sha256"] != digest(source) or not saved["files"].keys() <= files.keys():
            raise ValueError("The backup belongs to a different update.")
        files = saved["files"]

    conflicts = []
    for key, hashes in sorted(files.items()):
        path = checked(home / destination(key))
        if not path.parent.is_dir():
            raise ValueError(f"Missing installation directory: {path.parent}")
        before, after = hashes["before"], hashes["after"]
        if (before is not None and not re.fullmatch("[0-9a-f]{64}", before)
                or not re.fullmatch("[0-9a-f]{64}", after)):
            raise ValueError(f"Invalid SHA-256 in manifest for {key}")
        old = current(path)
        installed = digest(old)
        if rollback:
            if installed == before:
                continue
            if installed != after:
                raise ValueError(f"Edited since installation. Refusing to roll back {path}")
            new = checked(rollback / key).read_bytes() if before else None
            if digest(new) != before:
                raise ValueError(f"Corrupt backup for {path}")
        else:
            incoming = checked(package / key)
            new = incoming.read_bytes()
            if digest(new) != after:
                raise ValueError(f"Package content differs from manifest: {key}")
            if installed == after:
                continue
            if installed and installed == PREVIOUS_CONTROLLER.get(key):
                print(f"Recognized prior controller file: {path}")
            elif installed != before:
                base = checked(package / "base" / key)
                if not (old is not None and before and base.is_file() and digest(base.read_bytes()) == before):
                    conflicts.append(f"Unexpected local version or missing verified merge base: {path}")
                    continue
                try:
                    new = merge(path, base, incoming)
                except ValueError as error:
                    conflicts.append(str(error))
                    continue
                if old == new:
                    continue
        if new is not None and path.suffix == ".py":
            compile(new, str(path), "exec")
        mode = stat.S_IMODE(path.stat().st_mode) & 0o777 if old is not None else 0o600
        yield Change(key, path, old, new, mode)
    if conflicts:
        raise ValueError("No files changed.\n" + "\n".join(conflicts))


def backup(home, package, changes):
    folder = Path(tempfile.mkdtemp(prefix=BACKUP_PREFIX, dir=home))
    files = {}
    for item in changes:
        if item.old is not None:
            path = folder / item.key
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(item.old)
            if path.read_bytes() != item.old:
                raise OSError(f"Could not verify backup for {item.key}")
        files[item.key] = dict(before=digest(item.old), after=digest(item.new))
    record = dict(manifest_sha256=digest((package / MANIFEST).read_bytes()), files=files)
    (folder / "backup.json").write_text(json.dumps(record, indent=2) + "\n")
    print(f"Backup: {folder}", flush=True)


def commit(item):
    """Use the destination filesystem. Never replace a new file that appeared meanwhile."""
    path = checked(item.path)
    if current(path) != item.old:
        raise ValueError(f"Concurrent edit detected: {path}")
    if item.new is None:
        path.unlink()
        return
    fd, name = tempfile.mkstemp(prefix=".sn-format-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(item.new)
            out.flush()
            os.fchmod(out.fileno(), item.mode)
            os.fsync(out.fileno())
        if item.old is None:
            os.link(name, path)
        else:
            if current(path) != item.old:
                raise ValueError(f"Concurrent edit detected: {path}")
            os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def deploy(package, home, apply=False, rollback=None, sync_reports=False):
    with stopped(home, wait_seconds=120 if apply and sync_reports else 0) as marker:
        changes = list(plans(package, home, rollback))
        if sync_reports and apply and not rollback:
            # Run the verified helper from this package, never from the checkout.
            sys.path.insert(0, str(package / 'runtime/tools'))
            try:
                from reconcile_reporting import reconcile
                reconcile(home)
            finally:
                sys.path.pop(0)
            # The repository contract may now match the incoming version.
            changes = list(plans(package, home, rollback))
        operation = "restore" if rollback else "install"
        print(f"Files to {operation}: {len(changes)}")
        for item in changes:
            print(f"  {item.path}")
        if not apply or not changes:
            print("Installation unchanged. Controller remains stopped.")
            return
        if not rollback:
            backup(home, package, changes)
        done = []
        try:
            for item in changes:
                if not checked(marker).is_file():
                    raise ValueError("Owner stop was withdrawn.")
                commit(item)
                done.append(item)
            for item in done:
                if current(item.path) != item.new:
                    raise ValueError(f"Verification failed: {item.path}")
        except BaseException:
            for item in reversed(done):
                try:
                    commit(item.reverse())
                except (ValueError, OSError) as error:
                    print(f"Manual recovery needed for {item.path}: {error}", file=sys.stderr)
            raise
        print(f"Verified {len(done)} source changes. Controller remains stopped.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="write the changes")
    mode.add_argument("--check", action="store_true", help="dry run (default)")
    parser.add_argument("--sync-reports", action="store_true", help="integrate the GitHub report branch during installation")
    parser.add_argument("--rollback", type=Path, metavar="BACKUP")
    args = parser.parse_args()
    home = Path.home().resolve()
    os.umask(0o077)
    try:
        if not args.rollback:
            dependencies(home)
        directory = args.rollback.expanduser().absolute() if args.rollback else None
        deploy(Path(__file__).resolve().parents[2], home, args.apply, directory, args.sync_reports)
    except (OSError, ValueError, TypeError, KeyError, SyntaxError, subprocess.SubprocessError) as error:
        sys.exit(f"Update stopped: {error}")


if __name__ == "__main__":
    main()
