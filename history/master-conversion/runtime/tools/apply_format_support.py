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


def merge(path, base, incoming, *, alternate=None):
    """Git reports conflicts without editing any participant."""
    if not base.is_file() or not incoming.is_file():
        raise ValueError("Missing merge input")
    old = path.read_bytes()
    bases = [('runtime',base)]
    if alternate is not None:
        bases.append(('repository root',alternate))
    for label, candidate in bases:
        if old == candidate.read_bytes():
            print(f"Verified {label} baseline: {path.name}")
            return incoming.read_bytes()
    for label, candidate in bases:
        result = subprocess.run(["git", "merge-file", "-p", "--", str(path), str(candidate), str(incoming)],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
        if result.returncode == 0:
            print(f"Preserving local edits using {label} baseline: {path}")
            return result.stdout
        if result.returncode < 0 or result.returncode > 127:
            raise ValueError(f"Git could not read the merge inputs for {path}")
    # An older optimization intentionally stopped reserving two copies of the
    # ACS archive. Retain it for the existing route. Size the new route separately.
    if alternate and path.name == 'substancenet_master_batch.py':
        ordinary = (b'        # Split restoration caches the ordered parts as well as the reassembled input.\n'
                    b'        input_bytes = size * (2 if family == acs_sequence.FAMILY else 1) if cached is None else 0\n')
        efficient = (b'        # A split restore stages one assembled input. The content lock shares\n'
                     b'        # that reservation across tables; a partial never counts as a cache hit.\n'
                     b'        input_bytes = size if cached is None else 0\n')
        changed = ordinary.replace(b'acs_sequence.FAMILY', b"acs_sequence.FAMILY or configuration.get('extra_reader') == 'acs_partitions'")
        combined = efficient.replace(b'input_bytes = size if', b"input_bytes = size * (2 if configuration.get('extra_reader') == 'acs_partitions' else 1) if")
        if (old.count(efficient) + old.count(combined) == 1
                and base.read_bytes().count(ordinary) == incoming.read_bytes().count(changed) == 1):
            with tempfile.TemporaryDirectory() as tmp:
                left, right = Path(tmp)/'old', Path(tmp)/'new'
                left.write_bytes(base.read_bytes().replace(ordinary,efficient))
                right.write_bytes(incoming.read_bytes().replace(changed,combined))
                return merge(path,left,right)
    raise ValueError(f"Conflict. Local edits retained at {path}. SHA-256 {digest(old)}")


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


CONVERTERS = tuple(f"runtime/SubstanceNet/substancenet_master_{name}.py"
                   for name in ("batch", "coverage", "data", "dispatch"))


def apply_reviewed_edits(key, old, recipe):
    """Use zero-based lines of one exact source revision. Copy every untouched byte."""
    if key not in CONVERTERS or digest(old) != recipe["sha256"] or old is None:
        raise ValueError(f"Converter differs from the reviewed version: {key}")
    lines = old.splitlines(keepends=True)
    cursor = 0
    output = []
    for edit in recipe["edits"]:
        start, stop = edit["start"], edit["stop"]
        if not cursor <= start <= stop <= len(lines):
            raise ValueError(f"Invalid converter edit range: {key}")
        output.extend(lines[cursor:start])
        output.append("".join(edit["insert"]).encode("utf-8"))
        cursor = stop
    output.extend(lines[cursor:])
    result = b"".join(output)
    if key.endswith("master_data.py"):
        # With -I the script directory is deliberately outside sys.path.
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        try:
            from data_signatures import pin_reader_transition
            result = pin_reader_transition(old, result)
        finally:
            sys.path.pop(0)
    compile(result, key, "exec")
    return result


def reviewed_converters(package, home, manifest, source):
    """Recognize the four related versions together, including a verified repeat."""
    if "reader_merges_sha256" not in manifest:
        return {}
    raw = checked(package / "runtime/tools/reader_merges.json").read_bytes()
    if digest(raw) != manifest["reader_merges_sha256"]:
        raise ValueError("Converter edit list differs from the package manifest.")
    recipes = json.loads(raw)
    if set(recipes) != set(CONVERTERS) or not set(recipes) <= manifest["files"].keys():
        raise ValueError("Incomplete converter edit list.")
    versions = {k: current(home / destination(k)) for k in CONVERTERS}
    accepted = {k: v for k,v in versions.items() if digest(v) == recipes[k]["sha256"]}
    if len(accepted) < len(recipes):
        # A repeat must reproduce the installed bytes from a verified original.
        # Do not accept a marker in a source file as proof of installation.
        for folder in home.glob(BACKUP_PREFIX + "*"):
            if folder.is_symlink() or not (folder / "backup.json").is_file():
                continue
            record = load(folder / "backup.json")
            if record.get("manifest_sha256") != digest(source):
                continue
            for key in recipes.keys() - accepted.keys():
                saved = record["files"].get(key)
                if not saved or saved["after"] != digest(versions[key]):
                    continue
                original = current(folder / key)
                if digest(original) == recipes[key]["sha256"]:
                    accepted[key] = original
    if not accepted:
        return {}  # Other supported GitHub baselines use the standard installer.
    if len(accepted) != len(recipes):
        missing = ", ".join(sorted(set(recipes) - set(accepted)))
        raise ValueError(f"Converter group has unreviewed changes. Kept all files. Check {missing}")
    merged = {}
    for key, original in accepted.items():
        result = apply_reviewed_edits(key, original, recipes[key])
        if versions[key] not in (original, result):
            raise ValueError(f"Local converter changed after installation: {key}")
        merged[key] = (versions[key], result)
    print("Verified all four converter versions and prepared the reviewed edits.")
    return merged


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

    reviewed = {} if rollback else reviewed_converters(package, home, manifest, source)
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
            if key in reviewed:
                expected, new = reviewed[key]
                if old != expected:
                    raise ValueError(f"Concurrent edit detected: {path}")
                if old == new:
                    continue
            elif hashes.get("companion"):
                # Optional runtime helpers are installed only when missing or
                # identical to their verified original repository version.
                if installed is not None and installed != before:
                    print(f"Retaining installed helper: {path.name}")
                    continue
                print(f"Staging required reader helper: {path.name}")
            elif installed and installed == PREVIOUS_CONTROLLER.get(key):
                print(f"Recognized prior controller file: {path}")
            elif (key == "runtime/SubstanceNet/substancenet_master_formats.py"
                  and installed and installed == hashes.get("previous_helper")):
                print(f"Verified previous format helper: {path.name}")
            elif installed != before:
                base = checked(package / "base" / key)
                if not (old is not None and before and base.is_file() and digest(base.read_bytes()) == before):
                    conflicts.append(f"Unexpected local version or missing verified merge base: {path}")
                    continue
                alternate = None
                if hashes.get("root_before"):
                    alternate = checked(package / 'root-base' / key)
                    if digest(alternate.read_bytes()) != hashes['root_before']:
                        raise ValueError(f"Invalid repository merge base for {key}")
                try:
                    new = merge(path, base, incoming, alternate=alternate)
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


def verify_readers(package, home, changes):
    """Load the staged readers with unchanged installed imports, without opening a dataset."""
    if not any(v.get('root_before') for v in load(package / MANIFEST)['files'].values()):
        return
    repo = home / 'SubstanceNet'
    interpreter = home / 'substancenet-parquet/bin/python'
    probe = """
import sys
from pathlib import Path
sys.path[:0] = sys.argv[1:]
import pyarrow.parquet
from substancenet_master_parallel import private_output_mount
from substancenet_master_format_audit import classify
from substancenet_master_data import _FORMAT_READER_DEFINITIONS, _FORMAT_SIGNATURE_PAIRS, _reader_ast_signature
from substancenet_master_coverage import CANONICAL_JOB
from substancenet_master_native_layers import county_list_layout
from substancenet_master_native_text import options
from substancenet_master_native_json import convert
from substancenet_master_partitions import convert
from substancenet_master_acs_partitions import convert
if 'native_extra' not in _FORMAT_READER_DEFINITIONS or 'private-unresolved' not in CANONICAL_JOB:
    raise RuntimeError('Missing native reader or journal update')
if set(_FORMAT_SIGNATURE_PAIRS) != set(_FORMAT_READER_DEFINITIONS) - {'native_extra'}:
    raise RuntimeError('Missing compatibility mapping for existing reader')
for fmt, (added, previous) in _FORMAT_SIGNATURE_PAIRS.items():
    if added != _reader_ast_signature(fmt) or added == previous:
        raise RuntimeError('Unexpected reader fingerprint for ' + fmt)
print('Verified compatibility mappings for', len(_FORMAT_SIGNATURE_PAIRS), 'existing readers.')
cases = [
    dict(row=3,format='xls',name='List 1'),
    dict(row=5,format='zip',archive_member='group.gdb',name='group.gdb#boundary'),
    dict(row=6,format='zip',archive_member='gazetteer.txt',name='gazetteer.txt'),
    dict(row=18,format='jsonl',name='records.jsonl'),
    dict(row=51,format='tab',name='county.tab')]
for i, table in enumerate(cases):
    table.update(schema_complete=True,table_id='sample-'+str(i),asset_id='file-'+str(i))
routes = classify(cases,Path.cwd())
if any(len(routes.get(t['table_id'], [])) != 1 for t in cases):
    raise RuntimeError('Missing or ambiguous conversion route: '+str(routes))
"""
    with tempfile.TemporaryDirectory(dir=home, prefix='.sn-verify-') as tmp:
        for item in changes:
            if item.path.parent == repo and item.path.suffix == '.py':
                (Path(tmp)/item.path.name).write_bytes(item.new)
        result = subprocess.run([str(interpreter), '-IB', '-c', probe, tmp, str(repo),
                                 str(home/'substancenet-runtime')], cwd=tmp,
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
        if result.returncode:
            raise ValueError("Staged reader check failed before installation. " + result.stderr[-1200:])
        print(result.stdout.strip())
    print('Verified staged imports and five conversion routes.', flush=True)


def deploy(package, home, apply=False, rollback=None, sync_reports=False):
    with stopped(home, wait_seconds=120 if apply and sync_reports else 0) as marker:
        changes = list(plans(package, home, rollback))
        if not rollback:
            verify_readers(package, home, changes)
        if sync_reports and apply and not rollback:
            # Run the verified helper from this package, never from the checkout.
            sys.path.insert(0, str(package / 'runtime/tools'))
            try:
                from reconcile_reporting import reconcile
                reconcile(home)
            finally:
                sys.path.pop(0)
            # The repository contract may now match the incoming version.
            refreshed = list(plans(package, home, rollback))
            if [c for c in changes if c.key != "AGENTS.md"] != [c for c in refreshed if c.key != "AGENTS.md"]:
                raise ValueError("Installed sources changed during report synchronization. Check the working files.")
            changes = refreshed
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
