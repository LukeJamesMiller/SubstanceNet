"""Validate the owner-supplied browser capture without executing scripts or using the network."""

from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urlsplit


CAPTURE_PATH = Path("manual/row_45/Eviction Lab Data Downloads.html")
EVIDENCE_PATH = Path(__file__).with_name("capture-inventory.json")
EXPECTED_SIZE = 44_688
EXPECTED_HASH = "559d9bebcdef8f5e1a67d44f38ce1d62c06c0066365acc240f542b884ef240b5"
EXPECTED_ROWS = 15
PUBLISHER_PAGE = "https://data-downloads.evictionlab.org/#estimating-eviction-prevalance-across-us/"
STORAGE_HOST = "eviction-lab-data-downloads.s3.amazonaws.com"
OBJECT_PREFIX = "/estimating-eviction-prevalance-across-us/"
LICENSE_URL = "https://opendatacommons.org/licenses/by/1-0/"
LICENSE_NOTICE = "This data is shared under the terms of the Open Data Commons Attribution License (ODC-BY 1.0)."
CITATION_START = "Gromis, Ashley, Ian Fellows, James R. Hendrickson, Lavar Edmonds"
CREDENTIAL_PATTERN = re.compile(
    rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\bsk\.[\w-]{20,}\.[\w-]{10,}|"
    rb"(?:X-Amz-Signature|X-Amz-Security-Token|access_token|api_key)=[^&\s\"']{12,}", re.I
)


class BrowserCapture(HTMLParser):
    """Read serialized table rows, attribution paragraphs, and navigation evidence."""

    def __init__(self):
        super().__init__()
        self.publisher_origin = None
        self.metadata = {}
        self.links = []
        self.forms = 0
        self.paragraphs = []
        self.rows = []
        self.paragraph = None
        self.row = None
        self.cell = None
        self.object_url = None

    def handle_comment(self, text):
        """Read the browser's saved-from URL comment."""
        match = re.fullmatch(r"\s*saved from url=\(\d+\)(\S+)\s*", text)
        if match:
            self.publisher_origin = match.group(1)

    def handle_starttag(self, tag, attributes):
        """Collect source metadata and the tags needed to parse the table."""
        attribute_map = dict(attributes)
        if tag == "meta" and attribute_map.get("name", "").startswith("citation_"):
            self.metadata[attribute_map["name"]] = attribute_map["content"]
        elif tag == "form":
            self.forms += 1
        elif tag in {"p", "blockquote"}:
            self.paragraph = []
        elif tag == "tr":
            self.row = []
            self.object_url = None
        elif tag == "td":
            self.cell = []
        elif tag == "a":
            address = attribute_map.get("href", "")
            self.links.append(address)
            if self.row is not None:
                self.object_url = address

    def handle_data(self, text):
        """Read text, including text inside links and the quoted citation."""
        if self.cell is not None:
            self.cell.append(text)
        if self.paragraph is not None:
            self.paragraph.append(text)

    def handle_endtag(self, tag):
        """Record complete rows and paragraphs with layout whitespace collapsed."""
        if tag in {"p", "blockquote"} and self.paragraph is not None:
            self.paragraphs.append(" ".join("".join(self.paragraph).split()))
            self.paragraph = None
        elif tag == "td":
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr":
            if self.row:
                assert len(self.row) == 4
                name, relative_age, timestamp, size = self.row
                self.rows.append({"name": name, "url": self.object_url,
                                  "relative_age_as_displayed": relative_age,
                                  "timestamp_as_displayed": timestamp, "size_as_displayed": size})
            self.row = None


def main():
    """Check the captured bytes, provenance and rendered listing, then save the inventory."""
    original = CAPTURE_PATH.read_bytes()
    digest = sha256(original).hexdigest()
    assert len(original) == EXPECTED_SIZE
    assert digest == EXPECTED_HASH
    assert not CREDENTIAL_PATTERN.search(original), "Possible credential pattern in capture"
    capture = BrowserCapture()
    capture.feed(original.decode("utf-8"))
    capture.close()
    assert capture.publisher_origin == PUBLISHER_PAGE
    assert capture.metadata["citation_public_url"] == PUBLISHER_PAGE
    assert capture.forms == 0
    assert LICENSE_URL in capture.links
    assert any(LICENSE_NOTICE in paragraph for paragraph in capture.paragraphs)
    assert len(capture.rows) == EXPECTED_ROWS
    assert len({entry["name"] for entry in capture.rows}) == EXPECTED_ROWS
    for entry in capture.rows:
        location = urlsplit(entry["url"])
        assert location.scheme == "https"
        assert location.netloc == STORAGE_HOST
        assert location.path == OBJECT_PREFIX + entry["name"]
        assert not location.query and not location.fragment
    citations = [paragraph for paragraph in capture.paragraphs if CITATION_START in paragraph]
    assert len(citations) == 1
    output = {"owner_capture_path": str(CAPTURE_PATH), "publisher_page": capture.publisher_origin,
              "retrieval_time": None, "size_bytes": len(original), "sha256": digest,
              "citation_metadata": capture.metadata, "citation": citations[0],
              "license_notice": LICENSE_NOTICE, "license_url": LICENSE_URL,
              "objects": capture.rows}
    EVIDENCE_PATH.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(f"Validated {EXPECTED_ROWS} unique object links, license, citation and capture hash. No forms, credential patterns, or network requests.")


if __name__ == "__main__":
    main()
