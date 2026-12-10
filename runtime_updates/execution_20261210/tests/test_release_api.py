import io
import http.client
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

UPDATE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(UPDATE))
sys.path.insert(0, str(UPDATE / "adapters"))
import release_api
import source_pipeline as pipeline


class ReleaseApiTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.workspace = self.root / "job"
        self.workspace.mkdir()
        self.args = SimpleNamespace(workspace=self.workspace, repo=self.root / "repository")
        self.api_path = "/repos/owner/project"
        self.revision = "a" * 40
        self.asset = dict(id=12, name="original.zip", size=7, digest="sha256:abc", state="uploaded",
                          browser_download_url="https://github.com/owner/project/releases/download/data/original.zip")
        self.records = {"original.zip": dict(file_name="original.zip", file_bytes=7, sha256="abc")}
        self.paths = {"original.zip": self.root / "original.zip"}
        self.paths["original.zip"].write_bytes(b"fixture")
        self.release = dict(id=10, tag_name="data", draft=True, target_commitish=self.revision)
        self.published = dict(self.release, draft=False, published_at="2026-12-10T12:00:00Z")

    def tearDown(self):
        self.temporary.cleanup()

    def service(self, *, existing=False, create_error=None, upload_error=None):
        service = SimpleNamespace()
        def request(method, route, expected, body=None):
            if method == "GET" and route == self.api_path + "/releases/tags/data":
                return self.release if existing else {"status": 404}
            if method == "GET" and route == self.api_path + "/git/ref/heads/main":
                return {"object": {"type": "commit", "sha": self.revision}}
            if method == "POST":
                self.assertEqual(body["target_commitish"], self.revision)
                if create_error:
                    raise create_error
                return self.release
            if method == "GET" and route == self.api_path + "/releases/10":
                return self.published
            raise AssertionError((method, route))
        service.request = Mock(side_effect=request)
        service.pages = Mock(return_value=iter([]))
        service.verify_tag = Mock()
        service.list_assets = Mock(return_value={})
        service.upload = Mock(side_effect=upload_error, return_value=self.asset)
        service.publish = Mock()
        return service

    def run_publish(self, service):
        def check_remote(asset, record):
            self.assertEqual(asset["size"], record["file_bytes"])
            self.assertEqual(asset["digest"], "sha256:" + record["sha256"])
            self.assertEqual(asset["state"], "uploaded")
        transfer = SimpleNamespace(API_PATH=self.api_path, check_remote=check_remote)
        with patch.object(pipeline, "repository_modules"), patch.object(pipeline, "release_credential"), \
             patch.object(pipeline.importlib, "import_module", return_value=SimpleNamespace(transfer=transfer)), \
             patch.object(release_api, "make_release_service", return_value=service), \
             patch.object(release_api.time, "sleep"), \
             patch.object(pipeline.subprocess, "check_output", side_effect=AssertionError("local HEAD must not target a Release")):
            return pipeline.publish_originals(self.args, self.records, self.paths, "data", "original source")

    def test_new_release_targets_published_commit_while_local_commits_are_queued(self):
        service = self.service()
        result = self.run_publish(service)
        self.assertFalse(result["draft"])
        self.assertEqual(result["release_target_commitish"], self.revision)
        service.verify_tag.assert_called_once_with("data", self.revision, may_be_absent=True)
        service.upload.assert_called_once()
        receipt = json.loads((self.workspace / "data-release.json").read_text())
        self.assertEqual(receipt["release_id"], 10)

    def test_existing_draft_and_uploaded_asset_are_reused_without_new_target_lookup(self):
        service = self.service(existing=True)
        service.list_assets.return_value = {"original.zip": self.asset}
        self.run_publish(service)
        service.upload.assert_not_called()
        service.verify_tag.assert_not_called()
        self.assertFalse(any("/git/ref/" in call.args[1] for call in service.request.call_args_list))

    def test_lost_create_response_is_reconciled_once_without_duplicate_creation(self):
        error = release_api.ReleaseAPIError(dict(status=422, method="POST", route=self.api_path + "/releases",
            message="Validation Failed", errors=[dict(resource="Release", field="tag_name", code="already_exists")]))
        service = self.service(create_error=error)
        service.pages.side_effect = [iter([]), iter([self.release])]
        service.list_assets.return_value = {"original.zip": self.asset}
        result = self.run_publish(service)
        self.assertFalse(result["draft"])
        self.assertEqual(sum(call.args[0] == "POST" for call in service.request.call_args_list), 1)
        service.upload.assert_not_called()

    def test_duplicate_asset_response_reuses_only_matching_remote_asset(self):
        error = release_api.ReleaseAPIError(dict(status=422, method="POST", route=self.api_path + "/releases/10/assets",
            message="Validation Failed", errors=[dict(resource="ReleaseAsset", field="name", code="already_exists")]))
        service = self.service(existing=True, upload_error=error)
        service.list_assets.side_effect = [{}, {"original.zip": self.asset}]
        self.run_publish(service)
        self.assertEqual(service.list_assets.call_count, 2)
        self.assertEqual(service.upload.call_count, 1)

    def test_unclassified_validation_error_is_not_blindly_retried(self):
        error = release_api.ReleaseAPIError(dict(status=422, method="POST", route=self.api_path + "/releases",
            message="Validation Failed", errors=[dict(resource="Release", field="target_commitish", code="invalid")]))
        service = self.service(create_error=error)
        with self.assertRaises(release_api.ReleaseAPIError):
            self.run_publish(service)
        self.assertEqual(sum(call.args[0] == "POST" for call in service.request.call_args_list), 1)
        service.upload.assert_not_called()

    def test_invalid_published_reference_stops_before_release_creation(self):
        for target in ({"type": "tag", "sha": self.revision}, {"type": "commit", "sha": "main"}, {}):
            with self.subTest(target=target):
                service = SimpleNamespace(request=Mock(return_value={"object": target}))
                with self.assertRaisesRegex(RuntimeError, "valid published commit"):
                    pipeline.release_target_revision(service, self.api_path)

    def test_api_error_preserves_status_and_field_codes_without_credentials_or_raw_body(self):
        token = "fixture-token-do-not-log"
        class BaseService:
            def __init__(self):
                self.token, self.last_mutation = token, 0
        transfer = SimpleNamespace(ReleaseService=BaseService, API_HOST="api.github.com", UPLOAD_HOST="uploads.github.com",
            API_PATH=self.api_path, GITHUB_ACCEPT="application/vnd.github+json", AGENT="fixture", GITHUB_VERSION="2022-11-28",
            MUTATION_INTERVAL=0, TIMEOUT=60, METADATA_LIMIT=100_000,
            require=lambda condition, message: self.assertTrue(condition, message))
        payload = json.dumps({"message": "Validation Failed " + token,
                              "errors": [{"resource": "Release", "field": "target_commitish", "code": "invalid", "value": token}],
                              "unexpected": "raw body secret"}).encode()
        response = SimpleNamespace(status=422, read=io.BytesIO(payload).read,
                                   getheader=lambda name: "fixture-request" if name == "X-GitHub-Request-Id" else None)
        connection = Mock()
        connection.getresponse.return_value = response
        with patch.object(release_api.http.client, "HTTPSConnection", return_value=connection):
            service = release_api.make_release_service(transfer, self.workspace)
            with self.assertRaises(release_api.ReleaseAPIError) as captured:
                service.request("POST", self.api_path + "/releases", {201}, body={"target_commitish": self.revision, "tag_name": "data"})
        diagnostic = (self.workspace / "release-api-last-error.json").read_text()
        self.assertNotIn(token, diagnostic + str(captured.exception))
        self.assertNotIn("raw body secret", diagnostic)
        self.assertEqual(json.loads(diagnostic)["errors"], [{"resource": "Release", "field": "target_commitish", "code": "invalid"}])
        self.assertEqual(captured.exception.codes, {"invalid"})
        self.assertIn("target_commitish", str(captured.exception))
        connection.close.assert_called_once()

    def transport(self, responses):
        class BaseService:
            def __init__(self):
                self.token, self.last_mutation = "fixture-credential", 0
        transfer = SimpleNamespace(ReleaseService=BaseService, API_HOST="api.github.com", UPLOAD_HOST="uploads.github.com",
            API_PATH=self.api_path, GITHUB_ACCEPT="application/vnd.github+json", AGENT="fixture", GITHUB_VERSION="2022-11-28",
            MUTATION_INTERVAL=0, TIMEOUT=60, METADATA_LIMIT=100_000,
            require=lambda condition, message: self.assertTrue(condition, message))
        connections = []
        for item in responses:
            connection = Mock()
            if isinstance(item, Exception):
                connection.getresponse.side_effect = item
            else:
                status, value, headers = item
                connection.getresponse.return_value = SimpleNamespace(status=status,
                    read=io.BytesIO(json.dumps(value).encode()).read, getheader=lambda name, h=headers: h.get(name))
            connections.append(connection)
        return transfer, connections

    def error(self, status, method="POST", *, transport_error=None):
        return release_api.ReleaseAPIError(dict(status=status, method=method, route=self.api_path + "/releases",
            errors=[], message="temporary failure", transport_error=transport_error))

    def test_get_503_and_504_retry_without_changing_endpoint_or_credentials(self):
        transfer, connections = self.transport([(503, {}, {}), (504, {}, {}), (200, {"id": 10}, {})])
        with patch.object(release_api.http.client, "HTTPSConnection", side_effect=connections), \
             patch.object(release_api.time, "sleep") as sleep:
            service = release_api.make_release_service(transfer, self.workspace)
            result = service.request("GET", self.api_path + "/releases/10", {200})
        self.assertEqual(result, {"id": 10})
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [5.0, 15.0])
        for connection in connections:
            self.assertEqual(connection.request.call_args.args[:2], ("GET", self.api_path + "/releases/10"))
            connection.close.assert_called_once()

    def test_get_retries_stop_after_four_attempts_and_keep_diagnostic(self):
        transfer, connections = self.transport([(503, {}, {})] * 4)
        with patch.object(release_api.http.client, "HTTPSConnection", side_effect=connections) as opening, \
             patch.object(release_api.time, "sleep"):
            with self.assertRaises(release_api.ReleaseAPIError) as caught:
                release_api.make_release_service(transfer, self.workspace).request("GET", self.api_path, {200})
        self.assertEqual(opening.call_count, 4)
        self.assertEqual(caught.exception.status, 503)
        self.assertEqual(json.loads((self.workspace / "release-api-last-error.json").read_text())["status"], 503)

    def test_get_retry_obeys_retry_after_instead_of_shorter_local_backoff(self):
        transfer, connections = self.transport([(503, {}, {"Retry-After": "61"}), (200, {"id": 10}, {})])
        with patch.object(release_api.http.client, "HTTPSConnection", side_effect=connections), \
             patch.object(release_api.time, "sleep") as sleep:
            release_api.make_release_service(transfer, self.workspace).request("GET", self.api_path, {200})
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [30.0, 30.0, 1.0])

    def test_read_transport_timeout_retries_but_write_remote_disconnect_does_not(self):
        transfer, connections = self.transport([TimeoutError("fixture-credential"), (200, {"id": 10}, {})])
        with patch.object(release_api.http.client, "HTTPSConnection", side_effect=connections), \
             patch.object(release_api.time, "sleep"):
            self.assertEqual(release_api.make_release_service(transfer, self.workspace).request("GET", self.api_path, {200}), {"id": 10})
        self.assertNotIn("fixture-credential", (self.workspace / "release-api-last-error.json").read_text())
        transfer, connections = self.transport([http.client.RemoteDisconnected("fixture-credential")])
        with patch.object(release_api.http.client, "HTTPSConnection", side_effect=connections) as opening, \
             patch.object(release_api.time, "sleep"):
            with self.assertRaises(release_api.ReleaseAPIError) as caught:
                release_api.make_release_service(transfer, self.workspace).request("POST", self.api_path + "/releases", {201}, body={})
        self.assertEqual(opening.call_count, 1)
        self.assertTrue(caught.exception.retryable)
        self.assertNotIn("fixture-credential", str(caught.exception))

    def test_access_denials_and_validation_errors_are_not_retried(self):
        for status in (400, 401, 403, 422, 429):
            with self.subTest(status=status):
                transfer, connections = self.transport([(status, {}, {})])
                with patch.object(release_api.http.client, "HTTPSConnection", side_effect=connections) as opening:
                    with self.assertRaises(release_api.ReleaseAPIError):
                        release_api.make_release_service(transfer, self.workspace).request("GET", self.api_path, {200})
                self.assertEqual(opening.call_count, 1)

    def test_create_504_that_committed_is_reconciled_without_another_post(self):
        service = self.service(create_error=self.error(504))
        service.pages.side_effect = [iter([]), iter([self.release])]
        self.run_publish(service)
        self.assertEqual(sum(call.args[0] == "POST" for call in service.request.call_args_list), 1)

    def test_create_504_retries_once_only_after_fresh_absent_tag_and_draft_inventory(self):
        service = self.service()
        base_request = service.request.side_effect
        create_attempts = []
        def request(method, route, expected, body=None):
            if method == "POST":
                create_attempts.append(body)
                if len(create_attempts) == 1:
                    raise self.error(504)
            return base_request(method, route, expected, body=body)
        service.request.side_effect = request
        self.run_publish(service)
        self.assertEqual(len(create_attempts), 2)
        self.assertEqual(create_attempts[0], create_attempts[1])
        self.assertEqual(service.pages.call_count, 2)

    def test_create_retries_are_bounded_and_do_not_upload_without_confirmed_release(self):
        service = self.service(create_error=self.error(503))
        with self.assertRaises(release_api.ReleaseAPIError):
            self.run_publish(service)
        self.assertEqual(sum(call.args[0] == "POST" for call in service.request.call_args_list), 2)
        service.upload.assert_not_called()

    def test_502_upload_reuses_matching_completed_asset(self):
        service = self.service(existing=True, upload_error=self.error(502))
        service.list_assets.side_effect = [{}, {"original.zip": self.asset}]
        self.run_publish(service)
        self.assertEqual(service.upload.call_count, 1)

    def test_upload_connection_loss_retransmits_only_after_successful_absent_inventory(self):
        service = self.service(existing=True)
        service.upload.side_effect = [self.error(None, transport_error="RemoteDisconnected"), self.asset]
        service.list_assets.side_effect = [{}, {}]
        self.run_publish(service)
        self.assertEqual(service.upload.call_count, 2)
        self.assertEqual(service.list_assets.call_count, 2)

    def test_uncertain_upload_does_not_retry_when_reconciliation_is_unavailable(self):
        service = self.service(existing=True, upload_error=self.error(502))
        service.list_assets.side_effect = [{}, self.error(503, "GET")]
        with self.assertRaises(release_api.ReleaseAPIError):
            self.run_publish(service)
        self.assertEqual(service.upload.call_count, 1)

    def test_reconciled_upload_with_wrong_digest_is_preserved_and_rejected(self):
        service = self.service(existing=True, upload_error=self.error(502))
        service.list_assets.side_effect = [{}, {"original.zip": dict(self.asset, digest="sha256:wrong")}]
        with self.assertRaises(AssertionError):
            self.run_publish(service)
        self.assertEqual(service.upload.call_count, 1)
        service.publish.assert_not_called()
        self.assertFalse(any(call.args[0] == "DELETE" for call in service.request.call_args_list))

    def test_uncertain_publish_patch_that_committed_is_not_repeated(self):
        service = self.service(existing=True)
        service.publish.side_effect = self.error(504, "PATCH")
        result = self.run_publish(service)
        self.assertFalse(result["draft"])
        self.assertEqual(service.publish.call_count, 1)

    def test_uncertain_publish_patch_retries_once_when_release_is_still_a_draft(self):
        service = self.service(existing=True)
        base_request = service.request.side_effect
        states = iter([self.release, self.published])
        def request(method, route, expected, body=None):
            if method == "GET" and route == self.api_path + "/releases/10":
                return next(states)
            return base_request(method, route, expected, body=body)
        service.request.side_effect = request
        service.publish.side_effect = [self.error(504, "PATCH"), None]
        result = self.run_publish(service)
        self.assertFalse(result["draft"])
        self.assertEqual(service.publish.call_count, 2)

    def starter(self, **updates):
        return dict(self.asset, **dict(state="starter", size=0, digest=None) | updates)

    def service_with_delete(self, service, errors=None):
        base_request = service.request.side_effect
        outcomes = iter(errors or [None])
        def request(method, route, expected, body=None):
            if method == "DELETE":
                self.assertEqual(route, self.api_path + "/releases/assets/12")
                journals = list((self.workspace / "release-recovery").glob("*.json"))
                self.assertEqual(len(journals), 1)
                journal = json.loads(journals[0].read_text())
                self.assertEqual(journal["empty_asset_id"], 12)
                self.assertEqual(journal["expected_sha256"], "abc")
                outcome = next(outcomes)
                if outcome:
                    raise outcome
                return {"status": 204}
            return base_request(method, route, expected, body=body)
        service.request.side_effect = request
        return service

    def test_preexisting_empty_starter_is_deleted_after_confirmation_and_uploaded_once(self):
        service = self.service_with_delete(self.service(existing=True))
        starter = self.starter()
        service.list_assets.side_effect = [{"original.zip": starter}, {"original.zip": starter}, {}]
        result = self.run_publish(service)
        self.assertFalse(result["draft"])
        self.assertEqual(service.upload.call_count, 1)
        self.assertEqual(sum(call.args[0] == "DELETE" for call in service.request.call_args_list), 1)
        journal = json.loads(next((self.workspace / "release-recovery").glob("*.json")).read_text())
        self.assertTrue(journal["deletion_confirmed"])

    def test_nonzero_size_starter_is_recovered_without_treating_reported_size_as_complete(self):
        # Reproduce GitHub's observed 2021 LEHD metadata without allocating a
        # 90 MB fixture. The replacement payload is a small verified original.
        service = self.service_with_delete(self.service(existing=True))
        starter = self.starter(size=90_408_519)
        service.list_assets.side_effect = [{"original.zip": starter}, {"original.zip": starter}, {}]
        result = self.run_publish(service)
        self.assertFalse(result["draft"])
        service.upload.assert_called_once_with(self.release, self.paths["original.zip"])
        self.assertEqual(sum(call.args[0] == "DELETE" for call in service.request.call_args_list), 1)
        journal = json.loads(next((self.workspace / "release-recovery").glob("*.json")).read_text())
        self.assertEqual(journal["reported_asset_bytes"], 90_408_519)
        self.assertIsNone(journal["asset_digest"])
        self.assertTrue(journal["deletion_confirmed"])

    def test_nonzero_starter_lost_delete_response_reuses_absence_and_uploads_once(self):
        service = self.service_with_delete(self.service(existing=True), [self.error(None, "DELETE", transport_error="TimeoutError")])
        starter = self.starter(size=90_408_519)
        service.list_assets.side_effect = [{"original.zip": starter}, {"original.zip": starter}, {}]
        self.run_publish(service)
        self.assertEqual(sum(call.args[0] == "DELETE" for call in service.request.call_args_list), 1)
        self.assertEqual(service.upload.call_count, 1)

    def test_nonzero_starter_finishing_before_delete_is_reused(self):
        service = self.service(existing=True)
        service.list_assets.side_effect = [{"original.zip": self.starter(size=90_408_519)}, {"original.zip": self.asset}]
        self.run_publish(service)
        service.upload.assert_not_called()
        self.assertFalse(any(call.args[0] == "DELETE" for call in service.request.call_args_list))

    def test_new_502_starter_is_cleaned_and_only_one_replacement_is_uploaded(self):
        service = self.service_with_delete(self.service(existing=True))
        service.upload.side_effect = [self.error(502), self.asset]
        starter = self.starter()
        service.list_assets.side_effect = [{}, {"original.zip": starter}, {"original.zip": starter}, {}]
        self.run_publish(service)
        self.assertEqual(service.upload.call_count, 2)
        self.assertEqual(sum(call.args[0] == "DELETE" for call in service.request.call_args_list), 1)

    def test_lost_delete_response_is_reconciled_without_repeating_delete(self):
        service = self.service_with_delete(self.service(existing=True), [self.error(None, "DELETE", transport_error="TimeoutError")])
        starter = self.starter()
        service.list_assets.side_effect = [{"original.zip": starter}, {"original.zip": starter}, {}]
        self.run_publish(service)
        self.assertEqual(sum(call.args[0] == "DELETE" for call in service.request.call_args_list), 1)

    def test_failed_delete_retries_only_for_same_confirmed_empty_asset(self):
        service = self.service_with_delete(self.service(existing=True), [self.error(503, "DELETE"), None])
        starter = self.starter()
        service.list_assets.side_effect = [{"original.zip": starter}, {"original.zip": starter},
                                          {"original.zip": starter}, {}]
        self.run_publish(service)
        self.assertEqual(sum(call.args[0] == "DELETE" for call in service.request.call_args_list), 2)
        self.assertEqual(service.upload.call_count, 1)

    def test_unrelated_or_invalid_starter_and_digest_bearing_assets_are_never_deleted(self):
        for changed in (dict(digest="sha256:abc"), dict(name="unrelated.zip"), dict(id="12"),
                        dict(size=-1), dict(size=True), dict(size=None)):
            with self.subTest(changed=changed):
                (self.workspace / "data-release.json").unlink(missing_ok=True)
                service = self.service(existing=True)
                service.list_assets.return_value = {"original.zip": dict(self.starter(), **changed)}
                with self.assertRaisesRegex(RuntimeError, "not a recoverable incomplete upload"):
                    self.run_publish(service)
                self.assertFalse(any(call.args[0] == "DELETE" for call in service.request.call_args_list))
                service.upload.assert_not_called()

    def test_starter_with_changing_metadata_is_never_deleted(self):
        for changed in (dict(size=1), dict(id=44), dict(name="unrelated.zip"), dict(digest="sha256:abc")):
            with self.subTest(changed=changed):
                (self.workspace / "data-release.json").unlink(missing_ok=True)
                service = self.service(existing=True)
                starter = self.starter()
                service.list_assets.side_effect = [{"original.zip": starter}, {"original.zip": dict(starter, **changed)}]
                with self.assertRaisesRegex(RuntimeError, "changed during"):
                    self.run_publish(service)
                self.assertFalse(any(call.args[0] == "DELETE" for call in service.request.call_args_list))
                service.upload.assert_not_called()

    def test_starter_finishing_during_reconciliation_is_reused_without_deletion(self):
        service = self.service(existing=True)
        service.list_assets.side_effect = [{"original.zip": self.starter()}, {"original.zip": self.asset}]
        self.run_publish(service)
        self.assertFalse(any(call.args[0] == "DELETE" for call in service.request.call_args_list))
        service.upload.assert_not_called()

    def test_replacement_that_also_fails_does_not_delete_a_second_failed_asset(self):
        service = self.service_with_delete(self.service(existing=True))
        service.upload.side_effect = self.error(502)
        starter = self.starter()
        service.list_assets.side_effect = [{"original.zip": starter}, {"original.zip": starter}, {},
                                          {"original.zip": dict(starter, id=13)}]
        with self.assertRaises(release_api.ReleaseAPIError):
            self.run_publish(service)
        self.assertEqual(service.upload.call_count, 1)
        self.assertEqual(sum(call.args[0] == "DELETE" for call in service.request.call_args_list), 1)

    def test_saved_cleanup_rejects_another_starter_for_the_same_original(self):
        service = self.service_with_delete(self.service(existing=True))
        starter = self.starter()
        service.list_assets.side_effect = [{"original.zip": starter}, {"original.zip": starter}, {}]
        self.run_publish(service)
        # Reopen only the publication phase as if the replacement failed before
        # a complete publication receipt was saved.
        (self.workspace / "data-release.json").unlink()
        service = self.service(existing=True)
        service.list_assets.return_value = {"original.zip": dict(starter, id=13)}
        with self.assertRaisesRegex(RuntimeError, "already used"):
            self.run_publish(service)
        self.assertFalse(any(call.args[0] == "DELETE" for call in service.request.call_args_list))

    def test_cleanup_rejects_other_release_or_local_original_before_any_api_mutation(self):
        for changed_release, changed_record in (
                (dict(tag_name="unrelated"), {}), (dict(draft=False), {}), (dict(id="10"), {}),
                ({}, dict(file_name="unrelated.zip")), ({}, dict(file_bytes=0)), ({}, dict(file_bytes=8))):
            with self.subTest(release=changed_release, record=changed_record):
                service = self.service(existing=True)
                transfer = SimpleNamespace(API_PATH=self.api_path)
                with self.assertRaisesRegex(RuntimeError, "does not match"):
                    pipeline.recover_empty_release_asset(service, transfer, self.workspace,
                        dict(self.release, **changed_release), "data", self.paths["original.zip"],
                        dict(self.records["original.zip"], **changed_record), self.starter(), {})
                service.request.assert_not_called()
                service.list_assets.assert_not_called()

    def test_empty_asset_delete_cap_survives_restart(self):
        transfer = SimpleNamespace(API_PATH=self.api_path)
        for number in range(2):
            service = self.service(existing=True)
            service.list_assets.return_value = {"original.zip": self.starter()}
            service.request.side_effect = self.error(503, "DELETE")
            with patch.object(release_api.time, "sleep"):
                with self.assertRaisesRegex(RuntimeError, "deletion attempt limit"):
                    pipeline.recover_empty_release_asset(service, transfer, self.workspace, self.release,
                        "data", self.paths["original.zip"], self.records["original.zip"], self.starter(), {})
            self.assertEqual(service.request.call_count, 2 if number == 0 else 0)

    def test_lost_success_metadata_does_not_repeat_mutation_in_transport(self):
        transfer, connections = self.transport([(201, {}, {})])
        connections[0].getresponse.return_value.read = io.BytesIO(b'{"id":').read
        with patch.object(release_api.http.client, "HTTPSConnection", side_effect=connections) as opening, \
             patch.object(release_api.time, "sleep"):
            with self.assertRaises(release_api.ReleaseAPIError) as caught:
                release_api.make_release_service(transfer, self.workspace).request("POST", self.api_path + "/releases", {201}, body={})
        self.assertEqual(opening.call_count, 1)
        self.assertEqual(caught.exception.details["transport_error"], "InvalidJSONResponse")
        self.assertTrue(caught.exception.retryable)


if __name__ == "__main__":
    unittest.main()
