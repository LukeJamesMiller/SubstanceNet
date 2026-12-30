"""Remove superseded, reproducible source-map generations; never touch data."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import shutil

GENERATION = re.compile(r"[0-9a-f]{32}")
MAP_FILES = frozenset((
    "source-documents.sqlite3", "source-documents.sqlite3-journal",
    "source-documents.sqlite3-wal", "source-documents.sqlite3-shm",
    "source-documents.jsonl", "source-documents.csv",
    "table-locators.jsonl", "unresolved-links.jsonl",
))


def prune_source_map_generations(work, manifest):
    """Caller holds source-map.lock; the manifest is the active entrypoint."""
    work = Path(work)
    root = work / "source-map"
    removed = []
    errors = []
    result = {"removed_generations": removed, "errors": errors}
    current = manifest.get("generation")
    if not isinstance(current, str) or not GENERATION.fullmatch(current):
        return result
    if manifest.get("kind") != "private_master_source_documents":
        return result
    active = root / current
    expected = f"source-map/{current}/source-documents.sqlite3"
    files = manifest.get("files", {})
    if (files.get("index", {}).get("path") != expected
            or active.is_symlink() or not active.is_dir()):
        return result
    # Preserve every file named by the active manifest. No payload/source reads.
    for item in files.values():
        if not isinstance(item, dict):
            return result
        path = item.get("path")
        if not isinstance(path, str):
            return result
        relative = Path(path)
        if relative.is_absolute() or ".." in relative.parts:
            return result
        if relative.parts[:1] == ("source-map",):
            if relative.parts[:2] != ("source-map", current):
                return result
            if not (work / relative).is_file():
                return result
    try:
        before = shutil.disk_usage(root).free
        for candidate in sorted(root.iterdir()):
            if candidate.name == current or not GENERATION.fullmatch(candidate.name):
                continue
            try:
                if candidate.is_symlink() or not candidate.is_dir():
                    continue
                entries = list(candidate.iterdir())
                if any(p.name not in MAP_FILES or p.is_symlink() or not p.is_file()
                       for p in entries):
                    continue
                # Unlink only known generated map files; hardlinks in the
                # current generation keep their contents.
                for entry in entries:
                    entry.unlink()
                candidate.rmdir()
                removed.append(candidate.name)
            except OSError as error:
                errors.append(f"{candidate.name}: {error}")
        after = shutil.disk_usage(root).free
        result.update(free_before_bytes=before, free_after_bytes=after,
                      free_change_bytes=after-before)
    except OSError as error:
        errors.append(str(error))
    return result


def prune_current_source_map(work):
    work = Path(work).resolve()
    with (work / "source-map.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        manifest = json.loads((work / "master-entrypoint.json").read_text(encoding="utf-8"))
        return prune_source_map_generations(work, manifest)


def install_into_source_builder(path):
    """Apply the same narrow change to a local runtime variant if needed."""
    path = Path(path)
    source = path.read_text(encoding="utf-8")
    import_line = "from substancenet_master_map_cleanup import prune_source_map_generations\n"
    previous_line = '            previous = json.loads(entrypoint.read_text(encoding="utf-8"))\n'
    publish_line = "        _write_json(entrypoint, manifest)\n"
    previous_call = "            prune_source_map_generations(work, previous)\n"
    publish_call = "        prune_source_map_generations(work, manifest)\n"
    if import_line not in source:
        anchor = "from substancenet_master_catalog import EVIDENCE_REVISION\n"
        if source.count(anchor) != 1:
            raise ValueError("Cannot locate source-builder import")
        source = source.replace(anchor, import_line + anchor, 1)
    for anchor, call in ((previous_line, previous_call), (publish_line, publish_call)):
        if anchor + call not in source:
            if source.count(anchor) != 1:
                raise ValueError("Cannot locate source-map generation boundary")
            source = source.replace(anchor, anchor + call, 1)
    compile(source, str(path), "exec")
    if source == path.read_text(encoding="utf-8"):
        return False
    pending = path.with_name("." + path.name + ".map-cleanup-tmp")
    with pending.open("x", encoding="utf-8") as stream:
        stream.write(source)
    pending.chmod(path.stat().st_mode & 0o777)
    pending.replace(path)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--install-builder", type=Path)
    args = parser.parse_args()
    if args.install_builder:
        # This module must already be beside the builder so its import works.
        if Path(__file__).resolve().parent != args.install_builder.resolve().parent:
            parser.error("Place this module beside the installed builder first")
        print("Source-builder patch:", "applied" if install_into_source_builder(args.install_builder) else "already applied")
    print(json.dumps(prune_current_source_map(args.work), indent=2))


if __name__ == "__main__":
    main()
