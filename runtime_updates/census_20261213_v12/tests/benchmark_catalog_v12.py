"""Explicit synthetic export benchmark; does not open acquired data payloads.

Run with a private temporary directory argument. The fixture is built once and
can be reused for profiling or restart checks without generating it again.
"""
import hashlib
import json
import resource
from pathlib import Path
import sys
import time
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from substancenet_census_storage import SQLiteStore, read_source_receipt, write_source_receipt, stream_json
import substancenet_census_worker_catalog as worker


def fixture(root):
    receipt = root / "source.json"
    if receipt.exists():
        return receipt
    started = time.monotonic()
    store = SQLiteStore(root / "source.sqlite")
    fields, schemas, tables = (store.sequence(name) for name in ("fields", "schemas", "tables"))
    for schema_index in range(5000):
        schema_fields = store.sequence(f"schema-{schema_index}-fields")
        for position in range(49):
            index = schema_index * 49 + position
            field = {"field_id": f"field-{index}", "name": f"variable_{position}", "schema_id": f"schema-{schema_index}",
                "position": position, "data_type": "integer", "storage_type": "integer", "logical_type": "count",
                "logical_type_evidence": "Recorded retained dictionary", "unit": "persons", "nullable": True,
                "description": "A retained variable definition with native population, period, geographic grain and qualifiers. " * 3,
                "universe": "Native survey universe", "concept": "Population characteristic", "role": "measure", "product_id": f"product-{schema_index}",
                "evidence": [f"row_47/dictionary-{schema_index}.json", "row_47/manifest.json"],
                "special_values": {"-999": "not available", "-888": "not applicable"}, "coverage": {"period": "2017-2023", "frequency": "annual"}}
            fields.append(field)
            schema_fields.append(fields[-1])
        schemas.append({"schema_id": f"schema-{schema_index}", "fields": schema_fields,
                        "evidence_class": "Recorded", "evidence": [f"row_47/dictionary-{schema_index}.json"]})
    for index in range(120000):
        tables.append({"table_id": f"table-{index}", "asset_id": f"asset-{index % 60000}", "schema_id": f"schema-{index % 5000}",
            "row_count": 1000, "row_count_evidence": "Recorded", "grain": ["county", "year"],
            "keys": ["county", "year"], "coverage": {"reference_period": "2017-2023", "frequency": "annual", "vintage": "2023"},
            "format": "csv", "evidence": [f"row_47/part-{index}.sidecar.json", "row_47/manifest.json"]})
    record = store.mapping("record")
    record.update({"row": 47, "name": "Synthetic shared-schema export fixture", "fields": fields, "schemas": schemas, "tables": tables})
    saved = write_source_receipt(receipt, {"synthetic_fixture": True}, record)
    saved.close()
    print(json.dumps({"fixture_seconds": round(time.monotonic()-started, 3), "fixture_bytes": store.path.stat().st_size}), flush=True)
    return receipt


def run(root):
    root.mkdir(parents=True, exist_ok=True)
    source = fixture(root)
    seed_path = root / "seed.json"
    seed = write_source_receipt(seed_path, {}, {"source_receipts": [str(source)]})
    seed.close()
    tasks, results = [], []
    for name, total in (("tables", 120000), ("fields", 245000), ("schemas", 5000)):
        job = {"name": name, "work_id": "catalog:" + name, "input_signature": "synthetic-shared-schema-1", "stage": "C", "total": total,
               "seed_path": str(seed_path), "repository": str(root), "directory": str(root / "catalog" / name),
               "result_path": str(root / (name + ".result.json")), "job_path": str(root / (name + ".job.json"))}
        stream_json(job["job_path"], job)
        started = time.monotonic()
        result = worker.execute_task({"job_path": job["job_path"]})
        elapsed = time.monotonic()-started
        assert result["catalog"]["records"] == total
        results.append({"name": name, "seconds": round(elapsed, 3), "records": total,
                        "bytes": sum(item["bytes"] for item in result["catalog"]["shards"]), "shards": len(result["catalog"]["shards"])})
        tasks.append(job)
        print(json.dumps(results[-1]), flush=True)
    started = time.monotonic()
    with patch.object(worker, "_entries", side_effect=AssertionError("A restart must reuse complete catalog receipts")):
        for job in tasks:
            assert worker.execute_task({"job_path": job["job_path"]})["reused"]
    report = {"synthetic": True, "exports": results, "resume_seconds": round(time.monotonic()-started, 6),
              "max_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, "base": str(root)}
    stream_json(root / "BENCHMARK_RESULT.json", report)
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
