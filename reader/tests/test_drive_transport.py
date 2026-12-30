from contextlib import contextmanager
import hashlib
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

from substancenet_reader.drive_transport import (
    DriveRangeError, DriveTransportError, PUBLIC_MASTER_FOLDER_URL,
    PUBLIC_MASTER_RECEIPT_ID, PublicDriveTransport,
)


def receipt_body(extra=None):
    items = {"members.csv": b"index", "source-documents.sqlite3": b"catalog", "rows.tar": b"abcdefghij"}
    data = {
        "state": "complete",
        "verified_files": [
            {"name": name, "id": f"id_{i}", "bytes": len(payload),
             "sha256": hashlib.sha256(payload).hexdigest()}
            for i, (name, payload) in enumerate(items.items())
        ],
        "verified_bytes": sum(map(len, items.values())),
    }
    if extra:
        data.update(extra)
    return json.dumps(data).encode()


class Response(BytesIO):
    def __init__(self, body, *, status=200, headers=None):
        super().__init__(body)
        self.status = status
        self.headers = headers or {}
        self.bytes_read = 0

    def getcode(self):
        return self.status

    def read(self, size=-1):
        body = super().read(size)
        self.bytes_read += len(body)
        return body


class DriveTransportTests(unittest.TestCase):
    def test_default_public_receipt_and_range(self):
        receipt = Response(receipt_body())
        result = Response(b"def", status=206,
                          headers={"Content-Range": "bytes 3-5/10", "Content-Length": "3"})
        with patch("substancenet_reader.drive_transport.urlopen",
                   side_effect=[receipt, result]) as opener:
            transport = PublicDriveTransport(PUBLIC_MASTER_FOLDER_URL)
            self.assertEqual(transport.receipt_id, PUBLIC_MASTER_RECEIPT_ID)
            self.assertEqual(transport.read_range("rows.tar", 3, 3), b"def")
            self.assertEqual(transport.read_range("rows.tar", 10, 0), b"")
            self.assertEqual(opener.call_count, 2)
            first, second = [call.args[0] for call in opener.call_args_list]
            self.assertEqual(urlsplit(first.full_url).netloc, "drive.usercontent.google.com")
            self.assertEqual(parse_qs(urlsplit(first.full_url).query)["id"], [PUBLIC_MASTER_RECEIPT_ID])
            self.assertEqual(second.get_header("Range"), "bytes=3-5")
            self.assertTrue(receipt.closed and result.closed)

    def test_api_listing_and_media(self):
        listing = Response(json.dumps({"files": [{"id": "receipt", "name": "COMPLETE.json",
                                                  "resourceKey": "abc123"}]}).encode())
        receipt = Response(receipt_body())
        with patch("substancenet_reader.drive_transport.urlopen",
                   side_effect=[listing, receipt]) as opener:
            transport = PublicDriveTransport("folder", api_key="test-key")
            self.assertEqual(transport.receipt_id, "receipt")
            list_request, media_request = [call.args[0] for call in opener.call_args_list]
            query = parse_qs(urlsplit(list_request.full_url).query)
            self.assertIn("'folder' in parents", query["q"][0])
            self.assertEqual(query["key"], ["test-key"])
            self.assertEqual(urlsplit(media_request.full_url).path, "/drive/v3/files/receipt")
            self.assertEqual(media_request.get_header("X-goog-drive-resource-keys"), "receipt/abc123")

    def test_file_list_pagination_rejects_duplicates(self):
        listings = [
            {"files": [{"name": "COMPLETE.json", "id": "a"}], "nextPageToken": "next"},
            {"files": [{"name": "COMPLETE.json", "id": "b"}]},
        ]
        with patch("substancenet_reader.drive_transport.urlopen",
                   side_effect=[Response(json.dumps(listing).encode()) for listing in listings]):
            with self.assertRaisesRegex(DriveTransportError, "multiple"):
                PublicDriveTransport("folder", api_key="test-key")

    def test_no_key_arbitrary_folder_requires_receipt(self):
        with self.assertRaisesRegex(ValueError, "receipt|COMPLETE"):
            PublicDriveTransport("other_folder")
        with self.assertRaisesRegex(ValueError, "folder URL"):
            PublicDriveTransport("https://example.com/drive/folders/abc", receipt_id="receipt")

    def test_full_body_rejected_without_read(self):
        whole_archive = Response(b"abcdefghij", status=200)
        with patch("substancenet_reader.drive_transport.urlopen",
                   side_effect=[Response(receipt_body()), whole_archive]):
            transport = PublicDriveTransport("folder", receipt_id="receipt")
            with self.assertRaisesRegex(DriveRangeError, "key"):
                transport.read_range("rows.tar", 1, 2)
            self.assertEqual(whole_archive.bytes_read, 0)
            self.assertTrue(whole_archive.closed)

    def test_invalid_ranges_and_partial_bodies(self):
        for header, payload in (
            ("bytes 0-1/9", b"ab"), ("bytes 1-2/10", b"bc"),
            ("bytes 0-1/10", b"a"), ("bytes 0-1/10", b"abc"), ("", b"ab"),
        ):
            with self.subTest(header=header, payload=payload):
                response = Response(payload, status=206, headers={"Content-Range": header})
                with patch("substancenet_reader.drive_transport.urlopen",
                           side_effect=[Response(receipt_body()), response]):
                    transport = PublicDriveTransport("folder", receipt_id="receipt")
                    with self.assertRaises(DriveRangeError):
                        transport.read_range("rows.tar", 0, 2)
                    with self.assertRaises(ValueError):
                        transport.read_range("rows.tar", 9, 2)

    def test_metadata_atomic_integrity_and_cache(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "members.csv"
            path.write_bytes(b"older")
            with patch("substancenet_reader.drive_transport.urlopen",
                       side_effect=[Response(receipt_body()), Response(b"wrong"), Response(b"index")]) as opener:
                transport = PublicDriveTransport("folder", receipt_id="receipt")
                with self.assertRaisesRegex(DriveTransportError, "SHA-256"):
                    transport.download_metadata("members.csv", path)
                self.assertEqual(path.read_bytes(), b"older")
                self.assertEqual(transport.download_metadata("members.csv", path), path)
                self.assertEqual(path.read_bytes(), b"index")
                transport.download_metadata("members.csv", path)
                self.assertEqual(opener.call_count, 3)
                transport.download_metadata("COMPLETE.json", Path(temporary) / "COMPLETE.json")
                self.assertEqual((Path(temporary) / "COMPLETE.json").read_bytes(), receipt_body())
                self.assertFalse(list(Path(temporary).glob(".substancenet-*")))
                with self.assertRaisesRegex(ValueError, "TAR"):
                    transport.download_metadata("rows.tar", Path(temporary) / "rows.tar")

    def test_bad_receipt_rejected(self):
        good = json.loads(receipt_body())
        for files, kwargs in (
            (good["verified_files"], {"state": "pending"}),
            (good["verified_files"] + [good["verified_files"][0]], {}),
            ([{**good["verified_files"][0], "name": "../escape"}] + good["verified_files"][1:], {}),
            (good["verified_files"], {"verified_bytes": 999}),
        ):
            with self.subTest(files=files):
                altered = receipt_body({"verified_files": files, **kwargs})
                with patch("substancenet_reader.drive_transport.urlopen", return_value=Response(altered)):
                    with self.assertRaises(DriveTransportError):
                        PublicDriveTransport("folder", receipt_id="receipt")

    def test_html_receipt_rejected_and_key_not_in_error(self):
        with patch("substancenet_reader.drive_transport.urlopen",
                   return_value=Response(b"<html>", headers={"Content-Type": "text/html"})):
            with self.assertRaisesRegex(DriveTransportError, "HTML"):
                PublicDriveTransport("folder", receipt_id="receipt")
        with patch("substancenet_reader.drive_transport.urlopen",
                   side_effect=HTTPError("https://example.com/?key=secret-key", 403, "forbidden", {}, None)):
            with self.assertRaises(DriveTransportError) as error:
                PublicDriveTransport("folder", api_key="secret-key")
            self.assertNotIn("secret-key", str(error.exception))

    def test_transient_retry_is_bounded(self):
        err = HTTPError("https://example.com", 503, "busy", {}, None)
        with (patch("substancenet_reader.drive_transport.urlopen",
                    side_effect=[err, Response(receipt_body())]) as opener,
              patch("substancenet_reader.drive_transport.time.sleep") as sleep):
            PublicDriveTransport("folder", receipt_id="receipt")
            self.assertEqual(opener.call_count, 2)
            sleep.assert_called_once()


if __name__ == "__main__":
    unittest.main()
