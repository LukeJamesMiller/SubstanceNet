from contextlib import nullcontext
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "adapters"))
import source_pipeline as common
import wonder_d77_pipeline as adapter


class FakeControl:
    def __init__(self):
        self.data = {"active": None}
        self.started = 0
        self.holds = []
    def remaining_wait(self): return 0
    def begin_network(self): self.started += 1
    def throttle(self, retry_after): self.holds.append(retry_after)


class FakePage:
    def __init__(self, status):
        self.status = status
        self.handlers = []
        self.text = "D77 CDC WONDER Multiple Cause of Death data-use agreement. " * 8
    def on(self, name, callback): self.handlers.append(callback)
    def route(self, *args): pass
    def goto(self, *args, **kwargs):
        response = SimpleNamespace(status=self.status, headers={"retry-after": "1800"})
        for callback in self.handlers: callback(response)
        return response
    def locator(self, name): return SimpleNamespace(inner_text=lambda: self.text)
    def get_by_role(self, *args, **kwargs):
        return SimpleNamespace(count=lambda: 1, click=lambda: (_ for _ in ()).throw(AssertionError("capture must not accept")))


class D77Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
    def tearDown(self): self.temp.cleanup()

    def browser(self, status):
        page = FakePage(status)
        browser = SimpleNamespace(new_page=lambda **kwargs: page, close=Mock())
        playwright = SimpleNamespace(chromium=SimpleNamespace(launch=lambda **kwargs: browser))
        return SimpleNamespace(sync_playwright=lambda: nullcontext(playwright)), browser

    def test_public_capture_records_terms_without_acceptance(self):
        module, browser = self.browser(200)
        control = FakeControl()
        engine = SimpleNamespace(ENTRY={"D77": "https://wonder.cdc.gov/mcd-icd10.html"})
        with patch.dict(sys.modules, {"playwright.sync_api": module}):
            terms, receipt = adapter.capture_agreement(engine, control, self.base)
        self.assertGreater(terms.stat().st_size, 200)
        self.assertIn("D77", terms.read_text())
        self.assertNotIn("D176", terms.read_text())
        self.assertFalse(common.read(receipt)["accepted_during_capture"])
        self.assertEqual(control.started, 1)
        browser.close.assert_called_once()

    def test_429_extends_existing_cooldown_and_never_accepts(self):
        module, browser = self.browser(429)
        control = FakeControl()
        engine = SimpleNamespace(ENTRY={"D77": "https://wonder.cdc.gov/mcd-icd10.html"})
        with patch.dict(sys.modules, {"playwright.sync_api": module}), self.assertRaises(RuntimeError):
            adapter.capture_agreement(engine, control, self.base)
        self.assertEqual(control.holds, ["1800"])
        self.assertFalse((self.base / "d77-agreement.txt").exists())
        browser.close.assert_called_once()

    def test_finite_plan_requires_terms_before_each_query(self):
        jobs = [{"job_id": f"D77-2017-test-annual-{i:02}"} for i in (1, 2)]
        plan = adapter.build_tasks(self.base / "repo", "snapshot", self.base / "work", ROOT, jobs)
        self.assertEqual(len(plan["tasks"]), 6)
        queries = [task for task in plan["tasks"] if task["id"] != "wonder-d77-agreement" and not task.get("writes_checkout", False)]
        self.assertEqual(len(queries), 2)
        self.assertTrue(all(task["dependencies"] == ["wonder-d77-agreement-register"] for task in queries))
        self.assertTrue(all(task["resources"] == ["host:wonder"] for task in queries))

    def test_registration_updates_only_the_completed_job(self):
        repo = self.base / "repo"
        snapshot = repo / "snapshots/snapshot"
        snapshot.mkdir(parents=True)
        common.save(snapshot / "manifest.json", {"snapshot": "snapshot", "files": {}})
        common.save(repo / "collection_records/wonder/job-plan.json", {"jobs": [
            {"job_id": "D77-2017-a-annual-01", "database": "D77", "state": "pending"},
            {"job_id": "D77-2017-b-annual-01", "database": "D77", "state": "pending"}]})
        work = self.base / "work"
        work.mkdir()
        receipt = work / "receipt.json"
        common.save(receipt, {"file_name": "original.tsv"})
        package = common.new_package("snapshot", "row_09")
        common.add_repository_file(package, receipt, "collection_records/wonder/D77-2017-a-annual-01.json")
        package["wonder_job_updates"] = {"D77-2017-a-annual-01": {"query": {"database": "D77"}}}
        common.finish(work, package)
        common.integrate(SimpleNamespace(repo=repo, snapshot="snapshot", candidate=work / "package", workspace=work / "import"))
        jobs = common.read(repo / "collection_records/wonder/job-plan.json")["jobs"]
        self.assertEqual(jobs[0]["state"], "validated-private-original")
        self.assertEqual(jobs[1]["state"], "pending")


if __name__ == "__main__": unittest.main()
