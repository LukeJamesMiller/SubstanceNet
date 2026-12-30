# CMS Provider of Services Q4 2025 local parsing handoff

**Result:** The three published Q4 2025 originals were parsed and reconstructed locally. The output has one address record per source record, in original file order. It retains every field and cell, including secondary street address, provider identifiers, and native geographic codes. There was no county assignment, filter, deduplication, type coercion, or join across products. No network, shared staging writes, Git changes, or publication occurred.

| Product and original | Rows | Fields | Gzip parts | Total part bytes | Largest part bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Quality Improvement and Evaluation System (QIES), `Hospital_and_other.DATA.Q4_2025.csv` | 77,522 | 473 | 2 | 6,267,396 | 4,162,025 |
| Internet Quality Improvement and Evaluation System (iQIES), `POS_File_iQIES_Q4_2025.csv` | 58,001 | 130 | 3 | 6,708,706 | 2,720,866 |
| Clinical Laboratories (CLIA), `POS_CLIA_Q4_2025.csv` | 671,570 | 103 | 7 | 47,335,112 | 7,409,722 |
| **Total** | **807,093** | **706 product-specific columns** | **12** | **60,311,214** | **7,409,722** |

## Review artifacts

- [`parse_row29.py`](../../collectors/parse_row29.py) builds the address tables and verifies the reconstructed source records.
- [`row29/qies/`](../../snapshots/first-2025-12/row_29/address-tables/qies/), [`row29/iqies/`](../../snapshots/first-2025-12/row_29/address-tables/iqies/) and [`row29/clia/`](../../snapshots/first-2025-12/row_29/address-tables/clia/) contain gzip CSV parts, a per-product manifest, a reconstruction receipt, and a variable dictionary. The manifests record source hashes, CMS and GitHub Release URLs, source sidecar paths, part hashes, size, order, and row and field counts.
- [`build_row29_dictionary.py`](../../collectors/build_row29_dictionary.py) and [`row29/dictionary_checks.json`](../../snapshots/first-2025-12/row_29/address-tables/dictionary_checks.json) document the saved publisher dictionaries and matching checks. The date-linked Q4 2025 iQIES workbook supplies label, definition, data format and mapping-sheet references. The linked QIES and CLIA PDFs have a printed April 2023 layout date. The JSON dictionaries index CMS definition text by exact CSV header. PDF definitions are indexed by provider category and by the printed page containing the SAS name. The JSON is not a replacement for the publisher layouts, value lists or workbook mapping sheets. Units not separately verified are null; applicable unit text is retained in the CMS definitions.
- [`row29/DATA_ISSUES.md`](../../snapshots/first-2025-12/row_29/address-tables/DATA_ISSUES.md), [`audit_row29_location_codes.py`](../../collectors/audit_row29_location_codes.py) and [`row29/location_code_audit.json`](../../snapshots/first-2025-12/row_29/address-tables/location_code_audit.json) report missing address values, literal geography exceptions, and provider-type counts. The targeted native-code audit resolves the cause of the observed shape exceptions; it does not compare source editions or presentation formats.
- The private worker handoff checksum file hashes the code, documentation and generated artifacts for private transfer to the coordinator.

## Executed checks

1. Verified three original sizes and SHA-256 hashes against the saved Release manifest and published sidecars. Verified the sidecar hashes and that the coverage interval was October–December 2025. Used existing local copies totaling 352,767,462 bytes. Did not perform a fresh publisher or Release request.
2. Verified exact header case and order, strict CSV parsing, expected row counts, published sidecar state-label counts and published sidecar blank-identifier counts. Checked provider identifier and geographic code shape and missingness without coercion. County reference-list validation is not applicable to an assigned county key here: no such key was created, and the source FIPS vintage is unverified.
3. Read every part back, checked compressed and uncompressed hashes and sizes, and reassembled each table in recorded order. Compared all 807,093 records and 113,379,746 data cells to the strict source CSV parse. All were equal. The canonical CSV byte stream, with only its first header retained, also matched the original QIES and CLIA hashes. It did not match the original iQIES bytes. The iQIES parsed records were equal; canonical serialization is not an unchanged publisher copy.
4. Checked the two PDF and one workbook dictionary sizes and SHA-256 hashes against local evidence receipts. The workbook ZIP integrity check passed. Mapped definition text and source labels to 473/473 QIES, 130/130 iQIES and 103/103 CLIA fields. Verified variable dictionary field order against each table manifest.
5. Scanned all three originals and the uncompressed CSV part payloads for Mapbox token patterns and available credential environment values. No match. Scanned the generated dictionary and report artifacts and code for the same indicators. The staged artifacts did not expose any credential.
6. All parts are independently readable CSV gzip files, with one repeated header per part and a 32 MiB uncompressed cap. The largest compressed file was 7,409,722 bytes. Every file is below GitHub's per-file limit. No full snapshot, historical coverage, or repository-wide check was run.

## Reproduce

Run from a private scratch directory containing the three scripts. Use Python 3.12.3 and zlib 1.3. Dictionary extraction also requires `c++` (used GCC 13.3.0), `pkg-config`, and Poppler 24.02.0 with development headers and library. No Python package is needed. The dictionary program compiles the repository's saved PDF text helper only in private scratch.

```sh
REPOSITORY=/home/substancenet/SubstanceNet
RELEASE_STAGING=/mnt/substancenet_data/substancenet-release-staging
python3 -B parse_row29.py build "$REPOSITORY" "$RELEASE_STAGING" row29-rebuilt
python3 -B build_row29_dictionary.py "$REPOSITORY" row29-rebuilt
python3 -B audit_row29_location_codes.py row29-rebuilt
```

Use a fresh output directory for `build`. It runs the reconstruction check automatically. To recheck saved parts, use `python3 -B parse_row29.py verify "$REPOSITORY" "$RELEASE_STAGING" row29`. To read a product as one logical table, read the parts in manifest order with a CSV reader, keep the first header only, and keep every column as text. The CMS originals remain the authoritative byte-for-byte copies.
