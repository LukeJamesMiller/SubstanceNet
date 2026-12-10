import io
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


if __name__ == "__main__":
    unittest.main()
