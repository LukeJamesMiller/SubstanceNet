#!/usr/bin/env python3
"""Exercise one real frozen native table without starting a production build.

This focused source case reads only the already collected, pinned Git artifact.
It does not fetch publisher observations, run the full census, or claim package
completion. Output stays in the supplied working directory.
"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from substancenet_master_catalog import EVIDENCE_REVISION, GitMetadataStore, VerifiedFileCache
from substancenet_master_data import build_table, MasterInterface, RECORD_ID_COLUMN


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    arguments = parser.parse_args()
    descriptor = json.loads((arguments.repo / "docs/master/direct_source_descriptor.json").read_text())
    cache = VerifiedFileCache(arguments.workspace / "inputs")
    try:
        store = GitMetadataStore(arguments.repo, cache, revision=EVIDENCE_REVISION)
        artifact = descriptor["artifact"]
        restored = store.file(artifact["location"]["path"], sha256=artifact["sha256"], size_bytes=artifact["size"])
        artifact["path"] = str(restored)
        artifact["verification"] = cache.verification(restored)
        root = arguments.workspace / "master"
        result = build_table(descriptor, root)
        interface = MasterInterface(root)
        batch = next(interface.scan(descriptor["table_id"], columns=["STATEFP", "COUNTYFP"], batch_size=16))
        record_id = batch.column(batch.schema.get_field_index(RECORD_ID_COLUMN))[0].as_py()
        trace = interface.trace(record_id, "COUNTYFP")
        summary = {"scope": "One real frozen-source implementation slice; not production master coverage or release packaging",
            "input_revision": EVIDENCE_REVISION, "source_row": descriptor["source_row"], "table_id": descriptor["table_id"],
            "row_count": result["row_count"], "field_count": result["field_count"],
            "input_sha256": artifact["sha256"], "output_sha256": result["data_files"][0]["sha256"],
            "output_bytes": result["data_files"][0]["size"], "pyarrow_version": result["implementation"]["pyarrow_version"],
            "first_record_statefp": batch.column(batch.schema.get_field_index("STATEFP"))[0].as_py(),
            "first_record_countyfp": batch.column(batch.schema.get_field_index("COUNTYFP"))[0].as_py(),
            "trace": trace, "package_mapping_gaps": result["package_mapping_gaps"]}
        (arguments.workspace / "direct_source_slice.json").write_text(json.dumps(summary, indent=2) + "\n")
        print(json.dumps({name: value for name, value in summary.items() if name != "trace"}, indent=2))
    finally:
        cache.close()


if __name__ == "__main__":
    main()
