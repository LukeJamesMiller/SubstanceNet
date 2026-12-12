"""One offline closure fixture: registration, exclusion proof and independent failure."""
from contextlib import ExitStack
from pathlib import Path
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import substancenet_execution_finish as finish
import substancenet_execution_progress as progress
from adapters import source_pipeline as common


class CollectionCompletionFixture(unittest.TestCase):
    def test_registration_exclusion_proof_and_independent_failure(self):
        with tempfile.TemporaryDirectory(prefix="collection-finish-fixture-") as temporary, ExitStack() as mocks:
            base = Path(temporary)
            repository, volume, state = base / "repo", base / "volume", base / "state"
            repository.mkdir()
            volume.mkdir()
            snapshot = "first-2025-12"
            snapshot_directory = repository / "snapshots" / snapshot
            common.save(snapshot_directory / "manifest.json", {"snapshot": snapshot, "files": {}})
            progress_path = repository / "collection_records/PROGRESS.md"
            progress_path.parent.mkdir(parents=True)

            def write_rows(include_failed=True):
                rows = [26, 27] + ([43] if include_failed else [])
                lines = ["| Row | Source | State | Files | Detail | Next |", "|---|---|---|---|---|---|"]
                lines.extend(f"| {row} | Source {row} | In progress | No snapshot files | Pending | Run |" for row in rows)
                progress_path.write_text("\n".join(lines) + "\n")

            write_rows()
            arguments = SimpleNamespace(repo=repository, production_root=volume, snapshot=snapshot,
                                        workers=1, reserve_gb=1, minutes=0, github_seconds=300,
                                        shell_seconds=30, console_format="human")
            runner = finish.CollectionCompletion(arguments, state, "offline-fixture-repository")
            runner.logger = lambda *args, **kwargs: None
            runner.publisher = SimpleNamespace(checkpoint=lambda *args, **kwargs: {"state": "published"},
                                               push=lambda: {"state": "published"})
            runner.public_report = lambda *args, **kwargs: None
            for row, description, *_ in finish.JOBS:
                runner.tasks[row] = {"id": f"row-{row:02d}", "description": description, "state": "pending"}

            def package_for(row, directory, files):
                package = common.new_package(snapshot, f"row_{row:02d}")
                for relative, value in files.items():
                    path = directory / relative
                    common.save(path, value)
                    common.add_file(package, path, relative)
                common.finish(directory, package)
                return directory / "package"

            candidate = package_for(27, runner.workspace / "registered-fixture", {"registered.json": {"observations": 1}})
            registered = ModuleType("adapters.fixture_registered")
            registered.run = lambda args: {
                "registration_required": True, "candidate": str(candidate),
                "disposition": {"state": "Complete with limitations", "reason": "Fixture original registered"},
            }
            missing = ModuleType("adapters.fixture_missing_proof")
            missing.run = lambda args, **kwargs: {
                "state": "Excluded from first version", "reason": "Fixture source was inaccessible",
                "evidence_files": ["definitely-missing.json"],
            }
            failed = ModuleType("adapters.fixture_failed")

            def local_failure(args, **kwargs):
                raise RuntimeError("Fixture local failure")

            failed.run = local_failure
            mocks.enter_context(patch.dict(sys.modules, {module.__name__: module for module in (registered, missing, failed)}))
            mocks.enter_context(patch("substancenet_recipes.summarize_sources", return_value={}))
            mocks.enter_context(patch("adapters.cms_fcc_pipeline.cms_inventory", return_value=([], [], None)))
            mocks.enter_context(patch("adapters.cms_fcc_pipeline.fcc_inventory", return_value=([], [], None)))
            mocks.enter_context(patch("adapters.acs_pipeline.summarize_acs", return_value=None))

            runner.run_job(27, "fixture registered", "fixture_registered", "run")
            runner.run_job(26, "fixture missing proof", "fixture_missing_proof", "run")
            runner.run_job(43, "fixture independent local failure", "fixture_failed", "run")
            runner.save_records()
            progress.refresh_progress(repository, snapshot)
            states = {row: cells[2] for row, cells in progress.read_progress(repository).items()}
            self.assertEqual(states, {26: "Blocked", 27: "Complete with limitations", 43: "Blocked"})
            self.assertTrue((snapshot_directory / "row_27/registered.json").is_file())
            self.assertFalse(common.read(repository / "collection_records/execution/collection-closeout.json")["collection_closed"])

            # A persisted result must pass the same durable-proof gate as a new result.
            runner.records["26"] = {**missing.run(None), "row": 26, "executed": True}
            runner.save_records()
            write_rows(include_failed=False)
            progress.refresh_progress(repository, snapshot)
            self.assertEqual(progress.read_progress(repository)[26][2], "Blocked")
            self.assertFalse(common.read(repository / "collection_records/execution/collection-closeout.json")["collection_closed"])

            disposition = {
                "state": "Excluded from first version", "reason": "Fixture HTTP 403 source attempt exhausted",
                "evidence_files": ["collection-finish/inventory.json", "collection-finish/month-access-failures.json"],
            }
            proof = package_for(26, runner.workspace / "exclusion-fixture", {
                "collection-finish/inventory.json": {"evidence": [{
                    "address": "https://download.cms.gov/nppes/NPI_Files.html",
                    "attempts": [{"status": "failed", "http_status": 403, "message": "Offline fixture"}],
                }]},
                "collection-finish/month-access-failures.json": {},
                "collection-finish/disposition.json": disposition,
            })
            valid = ModuleType("adapters.fixture_registered_proof")
            valid.run = lambda args, **kwargs: {
                "registration_required": True, "candidate": str(proof), "disposition": disposition,
            }
            mocks.enter_context(patch.dict(sys.modules, {valid.__name__: valid}))
            runner.run_job(26, "fixture registered source proof", "fixture_registered_proof", "run")
            self.assertEqual(runner.tasks[43]["state"], "failed")
            self.assertTrue(progress.exclusion_evidence_registered(repository, snapshot, 26, disposition))
            self.assertFalse(progress.exclusion_evidence_registered(repository, snapshot, 26, {**disposition, "reason": ""}))
            runner.save_records()
            progress.refresh_progress(repository, snapshot)
            self.assertEqual(progress.read_progress(repository)[26][2], "Excluded from first version")
            self.assertTrue(common.read(repository / "collection_records/execution/collection-closeout.json")["collection_closed"])


if __name__ == "__main__":
    unittest.main()
