"""Exercise the actual supervisor, subprocess workers, catalogs and resumption.

Requires the installed shared SubstanceNet execution modules on PYTHONPATH.
The fixture has no network work or model requests and uses a private state root.
"""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
AVAILABLE = importlib.util.find_spec("substancenet_execution_state") is not None


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n")


@unittest.skipUnless(AVAILABLE, "shared execution runtime must be on PYTHONPATH")
class CensusRuntimeIntegrationTests(unittest.TestCase):
    def prepare(self, root):
        repo = root / "repository"
        repo.mkdir()
        production = root / "production"
        production.mkdir()
        snapshot = "fixture-census"
        rows = (1, 2, 18, 45)
        records = repo / "collection_records"
        records.mkdir()
        (records / "PROGRESS.md").write_text(
            "| Row | Source | State | Work | Limitation |\n"
            "|---|---|---|---|---|\n"
            "| 1 | Annual table | Complete | retained | None |\n"
            "| 2 | Recorded remote original | Complete | retained | None |\n"
            "| 18 | Declared partition family | Complete | retained | None |\n"
            "| 45 | Excluded source | Excluded from first version | excluded | Owner exclusion retained |\n")
        write_json(records / "execution/collection-closeout.json", {
            "collection_closed": True, "snapshot": snapshot, "remaining_rows": [],
            "counts": {"selected": len(rows)}, "sources": {str(row): {"state": "Excluded from first version" if row == 45 else "Complete"} for row in rows}})
        (repo / "OVERRIDES.md").write_text("# User Overrides\n\n## Supervisor Settings\n\n| Setting | Value |\n|---|---|\n\n## Instructions\n\nDescribe retained data.\n")
        schema = [{"name": "county", "type": "string"}, {"name": "year", "type": "integer"}, {"name": "value", "type": "number"}]
        for row in (1, 2):
            directory = repo / "snapshots" / snapshot / f"row_{row:02d}"
            directory.mkdir(parents=True)
            name = "annual.csv" if row == 1 else "remote.csv"
            descriptor = {"file_name": name, "fields": schema, "rows": 3 if row == 1 else 2000000,
                          "coverage_start": "2018-01-01", "coverage_end": "2020-12-31",
                          "native_time_step": "annual", "native_geography": "county"}
            write_json(directory / "schema.json", descriptor)
            manifest = {"snapshot": snapshot, "files": {"schema.json": hashlib.sha256((directory / "schema.json").read_bytes()).hexdigest()}}
            if row == 1:
                payload = b"county,year,value\n001,2018,1.5\n001,2019,2.0\n001,2020,3.0\n"
                (directory / name).write_bytes(payload)
                manifest["files"][name] = hashlib.sha256(payload).hexdigest()
            else:
                manifest["external_originals"] = {name: {"file_bytes": 123456789, "sha256": "2" * 64,
                    "asset_url": "https://example.invalid/retained/remote.csv"}}
            write_json(directory / "manifest.json", manifest)
        directory = repo / "snapshots" / snapshot / "row_18"
        directory.mkdir(parents=True)
        fields = ["provider", "claims"]
        descriptor = {"fields": fields, "format": "ordered string header array, then ordered string record arrays", "records": 2000000,
            "coverage_start": "2022-01-01", "coverage_end": "2022-12-31", "native_time_step": "annual", "native_geography": "provider",
            "parts": [{"path": f"part-{index}.jsonl.gz", "records": 1000000} for index in range(2)]}
        write_json(directory / "parts/manifest.json", descriptor)
        write_json(directory / "manifest.json", {"snapshot": snapshot,
            "files": {"parts/manifest.json": hashlib.sha256((directory / "parts/manifest.json").read_bytes()).hexdigest()},
            "external_derived": {f"parts/part-{index}.jsonl.gz": {"file_bytes": 1000000, "sha256": str(index + 3) * 64,
                "asset_url": f"https://example.invalid/retained/part-{index}.jsonl.gz"} for index in range(2)}})
        for command in (["git", "init", "-q", "-b", "main"], ["git", "config", "user.name", "Census fixture"],
                        ["git", "config", "user.email", "fixture@example.invalid"], ["git", "remote", "add", "origin", "https://github.com/example/metadata-census-fixture.git"],
                        ["git", "add", "."], ["git", "commit", "-qm", "Create isolated census fixture"]):
            subprocess.run(command, cwd=repo, check=True, capture_output=True)
        return repo, production, snapshot

    def run_census(self, root, repo, production, snapshot):
        import substancenet_execution_census as census
        output = io.StringIO()
        args = ["--repo", str(repo), "--production-root", str(production), "--snapshot", snapshot,
                "--no-publish", "--no-development", "--budget-usd", "0", "--reserve-gb", "0.01",
                "--minutes", "0", "--exit-when-blocked"]
        with patch.object(census, "state_path", return_value=root / "state"), contextlib.redirect_stdout(output):
            status = census.main(args)
        latest = json.loads((root / "state/census/latest.json").read_text())
        return status, latest, output.getvalue()

    def test_full_pipeline_and_repeat_use_same_retained_evidence(self):
        from substancenet_census_storage import read_source_receipt
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            repo, production, snapshot = self.prepare(root)
            status, latest, log = self.run_census(root, repo, production, snapshot)
            self.assertEqual(status, 0, log[-12000:])
            self.assertIn(latest["state"], {"complete", "complete_with_limitations"})
            self.assertEqual(set(latest["stages_finished"]), set("ABCDEF"))
            self.assertEqual(latest["counters"]["sources_assessed"], 4)
            self.assertEqual(latest["counters"]["data_sources_total"], 3)
            self.assertEqual(latest["counters"]["failed"], 0)
            self.assertEqual(latest["repair"].get("model_calls", 0), 0)
            report = (repo / "census" / snapshot / "REPORT.md").read_text()
            self.assertIn("2018", report)
            self.assertIn("annual", report.lower())
            self.assertTrue((repo / "census" / snapshot / "SOURCE_SUMMARY.csv").is_file())
            receipt_path = production / "census/state" / snapshot / "row_18/profile.json"
            first = read_source_receipt(receipt_path)
            self.assertEqual(first["record"]["metrics"]["targeted_payload_inspections"], 0)
            first["record"].close()
            first_bytes = receipt_path.read_bytes()
            status, second, log = self.run_census(root, repo, production, snapshot)
            self.assertEqual(status, 0, log[-12000:])
            self.assertEqual(second["counters"]["sources_assessed"], 4)
            self.assertEqual(first_bytes, receipt_path.read_bytes())


if __name__ == "__main__":
    unittest.main()
