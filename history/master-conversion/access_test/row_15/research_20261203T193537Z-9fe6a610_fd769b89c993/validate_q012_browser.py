"""Verify the row 15 browser documentation package and earlier denial receipts offline."""

import hashlib
import json
from pathlib import Path


REPOSITORY = Path(__file__).resolve().parents[3]
ROW = REPOSITORY / "access_test/row_15"
BROWSER_DIRECTORY = ROW / "q012_browser_20261203"
BROWSER_NOTES = BROWSER_DIRECTORY / "notes.md"
BROWSER_REVIEW = REPOSITORY / "manual/packages/cdc-browser-20261203/BROWSER_REVIEW.md"
MANIFEST = REPOSITORY / "manual/packages/cdc-browser-20261203/observation_manifest.json"
CHECKSUMS = REPOSITORY / "manual/packages/cdc-browser-20261203/SHA256SUMS.txt"
PACKAGE_FILES = [
    BROWSER_NOTES,
    BROWSER_REVIEW,
    MANIFEST,
    REPOSITORY / "manual/packages/cdc-browser-20261203/Q011_Q012_Rulings.md",
    REPOSITORY / "manual/packages/cdc-browser-20261203/STATUS_ENTRY.md",
]
PRIOR_TEST = ROW / "research_20261203T022819Z-35c5d659_adcdb67934bb"
POLICY_URL = "https://www.cdc.gov/other/agencymaterials.html"
ROBOTS_URL = "https://www.cdc.gov/robots.txt"
PAGE_BASE = "https://www.cdc.gov/overdose-prevention/data-research/facts-stats/"
TABLES_OBSERVED_AT = "2026-12-03T02:01:17.776Z"
POLICY_OBSERVED_AT = "2026-12-03T02:02:27.654Z"
UPDATE_DATE = "2026-08-11"
YEAR_CHOICES = list(range(2024, 2018, -1))
BYTE_LIMIT = 10_000_000
SOURCE_NOTICE = "Source for all dispensing data: IQVIA Xponent 2019–2024."
UPDATE_NOTICE = "Note: Data are subject to change with future updates."
POLICY_CLAUSE = "You may not change the substantive content of the materials"
USER_AGENT = "SubstanceNet-collector (research dataset; University of Missouri-Kansas City)"
SERIES = (
    ("buprenorphine", "buprenorphine-dispensing-maps.html", 479, "Belbuca and Butrans"),
    ("naloxone", "naloxone-dispensing-rate-maps.html", 483, "Over-the-counter naloxone"),
)


def require(condition, description):
    """Stop with an explicit error if an evidence check fails."""
    if not condition:
        raise ValueError(description)


def verify_package_hashes():
    """Verify package files relevant to row 15 without changing or copying them."""
    published_checksums = {}
    for entry in CHECKSUMS.read_text(encoding="utf-8").splitlines():
        expected_digest, relative_name = entry.split(maxsplit=1)
        require(relative_name not in published_checksums, f"Duplicate checksum: {relative_name}")
        published_checksums[relative_name] = expected_digest
    for package_file in PACKAGE_FILES:
        relative_path = package_file.relative_to(REPOSITORY).as_posix()
        package_bytes = package_file.read_bytes()
        actual_digest = hashlib.sha256(package_bytes).hexdigest()
        require(actual_digest == published_checksums[package_file.name if package_file.parent == CHECKSUMS.parent else relative_path], f"SHA-256 mismatch: {relative_path}")
        require(0 < len(package_bytes) <= BYTE_LIMIT, f"Unexpected file size: {relative_path}")
        print(f"Package SHA-256 PASS | {relative_path} | {len(package_bytes)} bytes | {actual_digest}")
    require(sorted(BROWSER_DIRECTORY.iterdir()) == [BROWSER_NOTES], "Row 15 browser package inventory changed")
    print("Row 15 browser directory inventory PASS: notes.md only")


def verify_saved_response(receipt_path, response_path, expected_status=None):
    """Check retained bytes against the original request metadata without a network request."""
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    response_bytes = response_path.read_bytes()
    require(receipt["body_saved"], f"Response not marked saved: {receipt_path.name}")
    require(receipt["address"].startswith("https://"), f"Missing HTTPS address: {receipt_path.name}")
    require(bool(receipt["utc"]), f"Missing request time: {receipt_path.name}")
    if expected_status is not None:
        require(receipt["status"] == expected_status, f"HTTP status differs: {receipt_path.name}")
    require(0 < len(response_bytes) == receipt["bytes"] <= BYTE_LIMIT, f"Size mismatch: {response_path.name}")
    require(hashlib.sha256(response_bytes).hexdigest() == receipt["sha256"], f"SHA-256 mismatch: {response_path.name}")
    return receipt, response_bytes


def verify_series(pages, notes, medicine, page_name, denial_size, exclusion):
    """Verify the browser provenance and denial independently for one medicine."""
    page_url = PAGE_BASE + page_name
    observation = pages[f"current_state_{medicine}"]
    require(observation["row"] == 15 and observation["question"] == "Q-012", f"{medicine}: wrong scope")
    require(observation["url"] == page_url, f"{medicine}: wrong page address")
    require(observation["observed_at_utc"] == TABLES_OBSERVED_AT, f"{medicine}: wrong browser time")
    require(observation["archive_copy"] is False, f"{medicine}: wrong archive status")
    require(observation["page_updated"] == UPDATE_DATE, f"{medicine}: page update differs")
    require(observation["year_choices"] == YEAR_CHOICES, f"{medicine}: year controls differ")
    require(observation["export_button_present"] is True, f"{medicine}: missing CSV control")
    require(observation["export_button_clicked"] is False, f"{medicine}: export control was used")
    require(observation["export_file_url"] is None, f"{medicine}: new export route to evaluate")
    require("without an href" in observation["export_file_url_note"], f"{medicine}: manifest does not explain null URL")

    # Compare the corresponding note, not the other medicine's section.
    section_heading = f"\n## {medicine.title()}\n"
    require(section_heading in notes, f"{medicine}: note missing")
    section = notes.split(section_heading, maxsplit=1)[1]
    section = section.split("\n## ", maxsplit=1)[0]
    expected_phrases = (
        page_url, SOURCE_NOTICE, UPDATE_NOTICE, exclusion,
        "all 50 states and the District of Columbia, 2019–2024",
        f"Location, {medicine.title()} Dispensing Rate, and Year",
        "Census populations supply", "Mail-order prescriptions are excluded",
        "prescriber", "exposes no `href`", "It was not activated",
    )
    for phrase in expected_phrases:
        require(phrase in section, f"{medicine}: missing documentation text: {phrase}")

    receipt_path = PRIOR_TEST / f"{medicine}-get.json"
    response_path = PRIOR_TEST / f"{medicine}-get.html"
    receipt, denial_bytes = verify_saved_response(receipt_path, response_path, expected_status=403)
    require(receipt["address"] == page_url, f"{medicine}: wrong GET address")
    require(receipt["method"] == "GET" and receipt["authority"] == "Q-012", f"{medicine}: wrong receipt scope")
    require(receipt["user_agent"] == USER_AGENT, f"{medicine}: wrong User-Agent")
    require(receipt["content_type"] == "text/html" and len(denial_bytes) == denial_size, f"{medicine}: wrong denial body metadata")
    denial_text = denial_bytes.lower()
    require(b"access denied" in denial_text and b"<table" not in denial_text, f"{medicine}: response is not a table-free denial")
    print(f"{medicine.title()} PASS: documentation only; previous HTTP 403 denial verified ({denial_size} bytes)")


def main():
    """Check package identity, terms provenance, and both medicine observations offline."""
    verify_package_hashes()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    require(manifest["schema_version"] == 1, "Unexpected observation manifest schema")
    require(manifest["numerical_export_test"] == "not_performed", "Numerical evidence may now exist")
    pages = {page["key"]: page for page in manifest["pages"]}
    require(len(pages) == len(manifest["pages"]), "Duplicate observation keys")
    policy = pages["cdc_agency_materials"]
    review_text = BROWSER_REVIEW.read_text(encoding="utf-8")
    require("Q-012" in policy["questions"] and policy["url"] == POLICY_URL, "CDC policy scope differs")
    require(policy["observed_at_utc"] == POLICY_OBSERVED_AT, "CDC policy observation time differs")
    require(policy["page_last_reviewed"] == "2026-10-28", "CDC policy stated review date differs")
    for phrase in (POLICY_URL, POLICY_OBSERVED_AT, POLICY_CLAUSE, "no numerical exports"):
        require(phrase in review_text, f"Missing browser review text: {phrase}")
    robots_receipt, _robots_body = verify_saved_response(
        ROW / "requests/web-robots.json", ROW / "evidence/web-robots.txt", expected_status=403,
    )
    require(robots_receipt["address"] == ROBOTS_URL, "Wrong robots address")
    policy_receipt, policy_extract = verify_saved_response(
        ROW / "requests/notice-rights.json", ROW / "evidence/notice-rights.txt", expected_status=200,
    )
    require(policy_receipt["address"].startswith("https://search.cdc.gov/"), "Wrong policy excerpt host")
    require(POLICY_CLAUSE.encode("utf-8") in policy_extract, "Prior exact policy clause not found")
    print("CDC policy provenance, saved policy excerpt, and HTTP 403 robots receipt PASS")

    notes = BROWSER_NOTES.read_text(encoding="utf-8")
    require(TABLES_OBSERVED_AT in notes and "August 11, 2026" in notes, "Observation or page update date absent from notes")
    for medicine, page_name, denial_size, exclusion in SERIES:
        verify_series(pages, notes, medicine, page_name, denial_size, exclusion)
    print("No numerical export passed for either medicine. No network requests made.")


if __name__ == "__main__":
    main()
