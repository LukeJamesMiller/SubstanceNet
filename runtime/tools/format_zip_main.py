"""Run this GitHub ZIP with python3 on the stopped SubstanceNet droplet."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile


def main():
    if sys.platform != "linux":
        sys.exit("Run this ZIP under the SubstanceNet account on the Linux droplet.")
    os.umask(0o077)
    installer = "runtime/tools/apply_format_support.py"
    manifest = "FORMAT_MANIFEST.json"
    with tempfile.TemporaryDirectory(prefix=".substancenet-format-",dir=Path.home()) as folder:
        root = Path(folder)
        with zipfile.ZipFile(sys.argv[0]) as archive:
            files = json.loads(archive.read(manifest))["files"]
            reader_tool = "runtime/tools/install_reader_dependencies.py"
            selected = [installer, manifest, "runtime/tools/reconcile_reporting.py", reader_tool, *files]
            selected.extend(["runtime/tools/reader_merges.json", "runtime/tools/data_signatures.py"])
            selected.extend("base/" + k for k, record in files.items() if record["before"])
            selected.extend("root-base/" + k for k, record in files.items() if record.get("root_before"))
            for key in selected:
                path = root / key
                if not path.resolve().is_relative_to(root) or path.resolve() != path:
                    sys.exit("Invalid installer path.")
                path.parent.mkdir(parents=True,exist_ok=True)
                with path.open("xb") as output:
                    output.write(archive.read(key))
        if sys.argv[1:2] == ["--readers"]:
            return subprocess.run([sys.executable, "-IB", str(root / reader_tool), *sys.argv[2:]]).returncode
        return subprocess.run([sys.executable, "-IB", str(root / installer), *sys.argv[1:]],
                              stdin=subprocess.DEVNULL).returncode


if __name__ == "__main__":
    sys.exit(main())
