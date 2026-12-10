# Row 29: CMS Provider of Services iQIES, Q2 2025

The unchanged Q2 2025 Internet Quality Improvement and Evaluation System (iQIES) CSV is staged and validated. Nothing was uploaded or registered in GitHub. No other quarter or provider product was requested. No owner action is needed.

## What the batch contains

| Artifact | Bytes or records | Location |
| --- | ---: | --- |
| CMS `POS_File_iQIES_HHA_ASC_and_Hospice_Providers_Q2_2025.csv` | 42,897,603 bytes | `staging/first-2025-12/provider-of-services/iqies/2025-04-01/` |
| Native address table | 40,259 records, 104 fields, 4,186,936 cells | `derived/iqies/2025-04-01/`, two gzip CSV parts totaling 4,025,615 bytes |
| Dated methodology PDF and linked data dictionary ZIP | 84,458 and 26,534 bytes | `documentation/`, with sidecars and transfer receipts |
| Collection receipt and publisher transfer evidence | One asset receipt, one CSV transfer receipt, one catalog validation receipt | `receipts/` |
| Derived methodology text | Text extracted locally from the saved PDF | `diagnostics/methodology-derived.txt` |

Source: Centers for Medicare & Medicaid Services. SubstanceNet does not imply CMS endorsement. The saved CMS catalog marks this product `public`, `Open`, and links the U.S. government-works notice. The [saved CMS access record](https://github.com/LukeJamesMiller/SubstanceNet/blob/d1db3f7ec34940baad1c7e9d8958a92805aba7b2/access_test/row_29/research_20261203T022819Z-35c5d659_c5757f3d645f/record.md) gives the exact terms and approved route. No terms were newly accepted. The catalog, notice and robots bytes were verified locally against their saved hashes before download. No fresh policy request was made. All three CMS GETs returned HTTP 200. Requests began at least ten seconds apart. There were no redirects or retries. The CSV did not return a Content-Length; its measured size matched the dated CMS resource metadata exactly. The three GETs returned 43,008,595 original bytes in total.

## Coverage and interpretation

- CMS catalogs the extract for April 1–June 30, 2025. All 40,259 `processing_date` cells say `07/01/2025`. The catalog modification date is July 16, 2025. None of these is a verified original publication date or evidence of facility operations on each day of the quarter.
- This release is for home health agencies, ambulatory surgical centers and hospice providers. It is not the QIES hospital and non-hospital product or the CLIA clinical laboratory product. Do not apply later iQIES provider scope retroactively, join families, or sum their rows to count independent facilities. Nothing here resolves Q1 QIES identity or Q3 QIES throttling.
- All 40,259 provider identifiers are nonblank and unique within this CSV. There are 5,802 leading-zero identifiers. All primary address fields are populated. The source has 55 distinct state or territory labels. On 509 records, all four native FIPS and SSA state and county components say `Not Available`; all other records pass the expected digit-width checks for these components. ZIP codes pass the published field shape check. No county identifier was created, no geographic definition vintage was inferred, and no county-list check was made for an assigned key.
- There are 1,654,815 `Not Applicable` cells, 448,187 `Not Available` cells and no empty-string cells. The methodology describes those two literals as inapplicability and unavailability, respectively. No explicit suppression literal from the parser's candidate scan was found. No value was recoded, filled, geocoded, deduplicated or dropped.
- The dated CMS resources link a dictionary labeled Q3 2025. The workbook matches every Q2 CSV field name exactly, and all 104 have definition text. Retain the Q3 label and the Q2 link as published. The dictionary program records CMS labels, definitions, formats and mapping references without assigning generic units. The linked methodology is explicitly labeled Q4 2023–Q2 2025.

## Q-032 integration and publication (coordinator only)

1. Verify `SHA256SUMS` in this private package. Keep the original CSV byte for byte. Its SHA-256 is `83ec95f81f638427f23b7aa275789a21317460bffb28900394cf32531cf7cb3e`. Copy it under the existing release staging root at `first-2025-12/provider-of-services/iqies/2025-04-01/POS_File_iQIES_HHA_ASC_and_Hospice_Providers_Q2_2025.csv`. Do not add it to ordinary Git history.
2. Copy `receipts/iqies-2025-04-01.json` to `collection_records/provider-of-services/first-2025-12/iqies-2025-04-01.json` for the existing `collectors/publish_provider_of_services.py` workflow. Preserve collection provenance: the private collector is identified by its script hash, and `collector.commit` is its repository evidence base, not a claim the private code was in that commit. Preserve the actual private code, terms references and receipts in the repository; update relative worker paths if rehomed. Link the transfer and catalog receipts from the collection record.
3. Publish the single original CSV asset to tag `first-2025-12-pos-iqies-2025-04-01`, under Q-032 and the existing Q-038 credential workflow. The exact intended URL is `https://github.com/LukeJamesMiller/SubstanceNet/releases/download/first-2025-12-pos-iqies-2025-04-01/POS_File_iQIES_HHA_ASC_and_Hospice_Providers_Q2_2025.csv`. The existing uploader expects a single original at that tag and does not require credentials from Luke. Keep the two small original CMS documents as supporting evidence with their own sidecars and receipts, separate from the release's data CSV. Record their snapshot or collection-evidence paths in the relevant indexes.
4. Register the published asset and a signed-out asset metadata receipt confirming its public URL, size and digest. Retain all existing Q4 entries. Add this quarter's derived parts and sidecars under a distinct subdirectory such as `snapshots/first-2025-12/row_29/address-tables/iqies/2025-04-01/`, and update the changed row and snapshot manifest paths and hashes. Do not overwrite the Q4 iQIES directory or combine dissimilar products. Mark this partition published only after verifying public metadata. Reclaim its staging copies only after the originals, outputs and provenance are verified in permanent storage.

## Reproduction and check scope

Run in a private job directory with Python 3.12.3, zlib 1.3, `c++`, `pkg-config` and Poppler 24.02.0. Scripts read the fixed repository at `/home/substancenet/SubstanceNet` and write into the current job. The CSV and documents were first collected by the two staging scripts below. Do not make another download simply to verify the package.

```sh
sha256sum -c SHA256SUMS
python3 -B stage_iqies_q2_2025.py first-2025-12 2025-12 --local
python3 -B validate_iqies_q2_metadata.py
```

To rebuild instead of verifying existing parts, run those last two commands in an otherwise fresh private directory with the three scripts, saved `staging/`, `documentation/`, and `receipts/csv-transfer.json`. The main script will build parts if the derived quarter directory does not exist. For a genuinely new Q2 collection, omit `--local` and use `stage_iqies_q2_documents.py` for the two named CMS attachments. The collection script refuses to repeat a prior request in its workspace and does not bypass an active recorded host cooldown. Run the local reproduction against the recorded pre-integration repository evidence; this partition-specific script intentionally refuses an already registered partition.

Executed checks: compared streamed and on-disk SHA-256; checked CMS size and dated resource identity, file and record widths, ordered headers, literal marker counts, geographic code shapes, and native provider identifiers; verified the compressed and uncompressed part hashes and sizes; reconstructed and compared all 40,259 source records and all 4,186,936 cells. The reconstructed parsed records match; canonical CSV serialization is not a replacement for CMS bytes. Validated the linked ZIP and nested Workbook CRCs and all 104 definition mappings. Extracted the PDF with the repository's Poppler helper because `pdftotext` is not installed. A local recheck passed without publisher requests. Credential screens covered originals, compressed content after decompression, and package metadata and scripts. No credentials matched. No Release check, cross-quarter comparison, repository-wide validation, or publication was performed.

### Repository registration

The paths above and `SHA256SUMS` describe the original private package. Collection programs, receipts, methodology text and supporting CMS documents are preserved here. The six derived files are in `snapshots/first-2025-12/row_29/address-tables/iqies/2025-04-01/`. The external CSV and its staging sidecar are under the release staging root at the path in step 1. The asset receipt was copied to the existing publisher's `first-2025-12` receipt directory. The original CSV is not yet a public Release asset at this checkpoint.
