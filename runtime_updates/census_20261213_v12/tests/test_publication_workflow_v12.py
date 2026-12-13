"""Checked publication replacement and technical/external failure routing.

Uses the real CensusRun methods with a publisher that performs no Git or network
operations. Shared execution modules must be available on PYTHONPATH.
"""
import importlib.util
from pathlib import Path
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
AVAILABLE = importlib.util.find_spec("substancenet_execution_state") is not None
if AVAILABLE:
    from substancenet_execution_census import CensusRun


def publisher_module(revision, failure=None):
    created = []

    class FixturePublisher:
        def __init__(self, repository, state_directory, logger, snapshot,
                     enabled=True, publish_every=1):
            self.repository, self.state_directory = repository, state_directory
            self.logger, self.snapshot = logger, snapshot
            self.enabled, self.publish_every = enabled, publish_every
            self.revision = revision
            self.pending_path = Path(state_directory) / "pending-publication.json"
            self.owner_controls, self.overrides = None, None
            self.authorized_documents, self.authentication = {}, {}
            self.scanned = set()
            self.queued_commits = self.published_commits = 0
            self.last_publish_attempt = self.last_publish_failure = self.last_publish_error = None
            self.checkpoints = []
            created.append(self)

        def checkpoint(self, paths, message, force=False):
            self.checkpoints.append((paths, message, force))
            if failure is not None:
                raise RuntimeError(failure)
            return {"state": "published", "commit": "fixture-" + revision,
                    "time": "2026-12-13T00:00:00Z"}

    return SimpleNamespace(CensusPublication=FixturePublisher,
                           __census_binding_revision__=revision, created=created)


@unittest.skipUnless(AVAILABLE, "shared execution runtime must be on PYTHONPATH")
class PublicationWorkflowTests(unittest.TestCase):
    def fixture(self, root):
        run = CensusRun.__new__(CensusRun)
        run.repository, run.state_directory = root / "repository", root / "state"
        run.logger = Mock()
        run.args = SimpleNamespace(snapshot="fixture", no_publish=False, worker_stall_seconds=300)
        run.controls = Mock()
        run.workflow = SimpleNamespace(pump=Mock(), _event=Mock(), _repair_outcomes=Mock(),
                                       mark_instruction_application=Mock())
        run.repair_supervisor = Mock()
        original = publisher_module("original")
        run.publisher = original.CensusPublication(run.repository, run.state_directory, run.logger,
                                                   snapshot=run.args.snapshot)
        run.publisher.owner_controls = run.controls
        run.publisher.authorized_documents = {"QUESTIONS.md": "reviewed-content-digest"}
        run.publisher.overrides = object()
        run.publisher.authentication = {"mode": "existing_git_authentication", "authentication_verified": True}
        run.publisher.scanned = {"already-reviewed-object"}
        run.publisher.queued_commits, run.publisher.published_commits = 3, 11
        run.publisher.last_publish_attempt = 123.5
        run.publisher.last_publish_failure, run.publisher.last_publish_error = 121.0, "prior retryable failure"
        run._publication_binding_revision = None
        run.publication_lock, run.record_lock = threading.RLock(), threading.RLock()
        run.publication = {"state": "pending", "last_confirmed": {"commit": "previous-confirmed"}}
        run.repository_synchronized = True
        run.public_paths = {"STATUS.md", "census/fixture/PROGRESS.md"}
        run.authentication = {}
        run._publication_work = None
        run.issues, run._question_details = [], {}
        run.write_local = Mock(return_value={"checkpoint_sequence": 9})
        run.public_documents, run.ask_for_dependency = Mock(), Mock()
        return run

    def test_refresh_preserves_controls_authentication_and_queued_state(self):
        with tempfile.TemporaryDirectory() as directory:
            run = self.fixture(Path(directory))
            previous = run.publisher
            checked = publisher_module("checked-one")
            run.repair_supervisor.checked_module.return_value = checked
            run._refresh_publication_binding()
            replacement = run.publisher
            self.assertIsNot(replacement, previous)
            for name in ("owner_controls", "authorized_documents", "overrides", "authentication", "scanned"):
                self.assertIs(getattr(replacement, name), getattr(previous, name), name)
            for name in ("queued_commits", "published_commits", "last_publish_attempt", "last_publish_failure", "last_publish_error"):
                self.assertEqual(getattr(replacement, name), getattr(previous, name), name)
            self.assertEqual(replacement.snapshot, "fixture")
            self.assertTrue(replacement.enabled)
            self.assertEqual(replacement.publish_every, 1)
            self.assertEqual(run._publication_binding_revision, "checked-one")
            run.workflow.mark_instruction_application.assert_called_once_with("checked-one")
            run._refresh_publication_binding()
            self.assertIs(run.publisher, replacement)
            self.assertEqual(len(checked.created), 1)

    def test_next_publish_selects_new_checked_revision_and_confirms_it(self):
        with tempfile.TemporaryDirectory() as directory:
            run = self.fixture(Path(directory))
            first, second = publisher_module("checked-one"), publisher_module("checked-two")
            run.repair_supervisor.checked_module.return_value = first
            self.assertTrue(run.publish())
            previous = run.publisher
            run.issues.append({"work_id": "publication", "message": "old publication failure"})
            # A completed repair is collected before selecting the next binding.
            run.workflow._repair_outcomes.side_effect = lambda: setattr(run.repair_supervisor.checked_module, "return_value", second)
            self.assertTrue(run.publish(final=True))
            self.assertIsNot(run.publisher, previous)
            self.assertEqual(run.publisher.revision, "checked-two")
            self.assertEqual(len(previous.checkpoints), 1)
            self.assertEqual(len(run.publisher.checkpoints), 1)
            self.assertIn("final", run.publisher.checkpoints[0][1])
            self.assertTrue(run.publisher.checkpoints[0][2])
            self.assertEqual(run.publication["last_confirmed"]["commit"], "fixture-checked-two")
            self.assertEqual(run.publication["last_confirmed"]["checkpoint_sequence"], 9)
            dispatched = run.workflow.pump.work_dispatched.call_args.args[0]
            completed = run.workflow.pump.submit.call_args.args[0]
            self.assertEqual(dispatched["binding_revision"], "checked-two")
            self.assertEqual(completed["binding_revision"], "checked-two")
            self.assertEqual(completed["invocation_id"], dispatched["invocation_id"])
            self.assertEqual(completed["kind"], "completed")
            self.assertIn("resolved_utc", run.issues[0])
            self.assertIsNone(run._publication_work)
            run.workflow._event.assert_not_called()
            run.ask_for_dependency.assert_not_called()

    def test_technical_failure_routes_exact_attempt_to_repair(self):
        with tempfile.TemporaryDirectory() as directory:
            run = self.fixture(Path(directory))
            run.repair_supervisor.checked_module.return_value = publisher_module(
                "checked-broken", "Publication manifest contains an invalid generated path")
            self.assertFalse(run.publish())
            run.ask_for_dependency.assert_not_called()
            run.workflow._event.assert_called_once()
            target, event = run.workflow._event.call_args.args
            dispatched = run.workflow.pump.work_dispatched.call_args.args[0]
            self.assertEqual(target, "publication")
            self.assertEqual(event["kind"], "failure")
            self.assertEqual(event["binding_revision"], "checked-broken")
            self.assertEqual(event["invocation_id"], dispatched["invocation_id"])
            self.assertEqual(event["input_signature"], "github-main")
            self.assertEqual(event["evidence"], [str(run.publisher.pending_path)])
            self.assertEqual(run.publication["state"], "pending")
            self.assertEqual(run.publication["last_confirmed"]["commit"], "previous-confirmed")
            self.assertEqual(run.publisher.queued_commits, 3)
            self.assertIsNone(run._publication_work)
            run.workflow.pump.submit.assert_not_called()

    def test_actual_credential_denials_request_owner_input_without_code_repair(self):
        reasons = (
            "fatal: could not read Username for 'https://github.com': terminal prompts disabled",
            "fatal: Authentication failed for 'https://github.com/example/repository.git/'",
            "git@github.com: Permission denied (publickey).",
            "remote: Write access to repository not granted.",
            "remote: Permission to example/repository.git denied to fixture-user.\n"
            "fatal: unable to access 'https://github.com/example/repository.git/': The requested URL returned error: 403",
        )
        with tempfile.TemporaryDirectory() as directory:
            for reason in reasons:
                with self.subTest(reason=reason):
                    run = self.fixture(Path(directory))
                    run._publication_failure(reason, {"invocation_id": "credential-attempt", "binding_revision": "checked-one"})
                    run.ask_for_dependency.assert_called_once()
                    self.assertEqual(run.ask_for_dependency.call_args.args[0], "census-publication")
                    self.assertIn("Local work continues", run.ask_for_dependency.call_args.args[2])
                    run.workflow._event.assert_not_called()
                    run.workflow.pump.submit.assert_not_called()

    def test_refresh_without_supervisor_retains_existing_publisher(self):
        with tempfile.TemporaryDirectory() as directory:
            run = self.fixture(Path(directory))
            run.repair_supervisor = None
            previous = run.publisher
            run._refresh_publication_binding()
            self.assertIs(run.publisher, previous)
            run.workflow.mark_instruction_application.assert_not_called()


if __name__ == "__main__":
    unittest.main()
