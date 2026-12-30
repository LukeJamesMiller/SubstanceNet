"""Check the already-present Q-020 ZIP against saved Dataverse metadata offline."""

import csv
import hashlib
import io
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

REPOSITORY = Path(__file__).resolve().parents[3]
ARCHIVE = REPOSITORY / "manual/row_51/dataverse_files.zip"
VERSION_RECEIPT = (
    REPOSITORY / "access_test/row_51/research_20261203T022819Z-35c5d659_7c8699b13d42"
    / "evidence/dv-versions.json"
)
ARCHIVE_SHA256 = "5c9fc55d0c4a712d0a1e321408312a86acd332773a4c529201c66c72fe168ad3"
RETURNS = "countypres_2000-2024.csv"
CODEBOOK = "County Presidential Returns 2000-2024.md"
SOURCE_LIST = "sources-president.csv"
MEMBER_NAMES = {RETURNS, CODEBOOK, SOURCE_LIST}
OBSERVED_VERSION = 20
REQUESTED_VERSION = 17
LIMIT_BYTES = 10_000_000
EXPECTED_COLUMNS = (
    "state", "county_name", "year", "state_po", "county_fips", "office",
    "candidate", "party", "candidatevotes", "totalvotes", "version", "mode",
)
EXPECTED_YEARS = {
    "2000": 12628, "2004": 9474, "2008": 9474, "2012": 9474,
    "2016": 9474, "2020": 22093, "2024": 21534,
}
EXPECTED_JURISDICTIONS = set(
    "AK AL AR AZ CA CO CT DC DE FL GA HI IA ID IL IN KS KY LA MA MD ME MI MN MO "
    "MS MT NC ND NE NH NJ NM NV NY OH OK OR PA RI SC SD TN TX UT VA VT WA WI WV WY".split()
)


def read_version_metadata():
    """Verify the saved metadata body before reading it."""
    receipt = json.loads(VERSION_RECEIPT.read_bytes())
    body = VERSION_RECEIPT.with_name(receipt["body"]).read_bytes()
    assert receipt["status"] == 200
    assert len(body) == receipt["bytes"]
    assert hashlib.sha256(body).hexdigest() == receipt["sha256"]
    versions = json.loads(body)["data"]
    assert len(versions) == 20
    return versions


def identify_member(member_name, payload, versions):
    """Use the deposited original's name, size and published MD5 jointly."""
    measured_md5 = hashlib.md5(payload, usedforsecurity=False).hexdigest()
    matches = []
    for version in versions:
        for entry in version["files"]:
            source_file = entry["dataFile"]
            size = source_file.get("originalFileSize", source_file["filesize"])
            name = source_file.get("originalFileName", source_file["filename"])
            checksum = source_file["checksum"]
            if name == member_name and size == len(payload):
                if checksum["type"] == "MD5" and checksum["value"] == measured_md5:
                    matches.append((version["versionNumber"], source_file["id"]))
    return {
        "bytes": len(payload), "md5": measured_md5,
        "sha256": hashlib.sha256(payload).hexdigest(), "version_and_file_id": matches,
    }


def profile_returns(payload):
    """Count raw fields without extracting or modifying the CSV."""
    stream = io.StringIO(payload.decode("utf-8"), newline="")
    records = csv.DictReader(stream, strict=True)
    assert tuple(records.fieldnames) == EXPECTED_COLUMNS
    year_counts = Counter()
    versions = Counter()
    jurisdictions = defaultdict(set)
    raw_counts = defaultdict(Counter)
    native_geographies = defaultdict(set)
    modes = defaultdict(Counter)
    for record in records:
        assert None not in record and None not in record.values()
        assert record["office"] == "US PRESIDENT"
        year = record["year"]
        state = record["state_po"]
        county_code = record["county_fips"]
        year_counts[year] += 1
        versions[record["version"]] += 1
        jurisdictions[year].add(state)
        modes[year][record["mode"]] += 1
        native_geographies[year].add((state, record["county_name"], county_code))
        if re.fullmatch(r"[0-9]+", county_code):
            raw_counts[year][f"county_fips_digits_{len(county_code)}"] += 1
        else:
            raw_counts[year][f"county_fips_literal_{county_code}"] += 1
        for field in ("candidatevotes", "totalvotes"):
            value = record[field]
            if value == "0" or not re.fullmatch(r"[0-9]+", value):
                raw_counts[year][f"{field}_literal_{value}"] += 1
        if record["party"] == "":
            raw_counts[year]["party_empty"] += 1
    assert year_counts == EXPECTED_YEARS
    assert versions == {"20260225": 94151}
    assert all(codes == EXPECTED_JURISDICTIONS for codes in jurisdictions.values())
    for year in EXPECTED_YEARS:
        raw_counts[year]["distinct_state_name_code_triples"] = len(native_geographies[year])
        raw_counts[year]["jurisdictions"] = len(jurisdictions[year])
    assert raw_counts["2020"]["county_fips_literal_NA"] == 4
    assert raw_counts["2024"]["candidatevotes_literal_NA"] == 37
    assert modes["2024"][""] == 2795
    return {"years": year_counts, "embedded_versions": versions,
            "raw_counts": raw_counts, "modes": modes}


def main():
    """Verify ZIP integrity and report the mismatch without displaying private inputs."""
    digest = hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()
    assert digest == ARCHIVE_SHA256
    versions = read_version_metadata()
    requested = next(version for version in versions if version["versionNumber"] == REQUESTED_VERSION)
    requested_file = next(entry["dataFile"] for entry in requested["files"]
                          if entry["dataFile"]["id"] == 13256842)
    assert requested_file["originalFileName"] == "countypres_2000-2024.tab"
    assert requested_file["originalFileFormat"] == "text/tsv"
    assert requested_file["originalFileSize"] == 8_614_032
    assert requested_file["filesize"] == 9_935_654
    with ZipFile(ARCHIVE) as archive:
        assert not archive.comment
        assert len(archive.infolist()) == len(MEMBER_NAMES)
        assert set(archive.namelist()) == MEMBER_NAMES
        assert all(not member.comment for member in archive.infolist())
        assert archive.testzip() is None
        identities = {}
        for member in archive.infolist():
            payload = archive.read(member)
            identities[member.filename] = identify_member(member.filename, payload, versions)
            assert (OBSERVED_VERSION, {
                RETURNS: 13573089, CODEBOOK: 11723285, SOURCE_LIST: 10493708,
            }[member.filename]) in identities[member.filename]["version_and_file_id"]
            if member.filename == RETURNS:
                profile = profile_returns(payload)
        assert identities[RETURNS]["version_and_file_id"] == [(OBSERVED_VERSION, 13573089)]
        assert identities[RETURNS]["bytes"] > LIMIT_BYTES
        assert len(archive.read(SOURCE_LIST).decode("utf-8").splitlines()) == 52
    print(json.dumps({
        "archive_bytes": ARCHIVE.stat().st_size, "archive_sha256": digest,
        "v17_requested_original_matches": False, "v20_original_exceeds_cap": True,
        "members": identities, "returns_profile": profile,
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
