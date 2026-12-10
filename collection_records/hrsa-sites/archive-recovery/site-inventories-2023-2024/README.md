# Row 28: HRSA health center site inventories

Q-041 accepted the Internet Archive access conditions for this research use. The originals are HRSA Bureau of Primary Health Care direct downloads. Internet Archive is the recovery route, not the publisher or licensor of HRSA data. The saved Wayback robots response is HTTP 404 and imposes no rule under Q-002. The unchanged terms evidence, publisher direct-file notice, and CDX index were reused and hash-checked. See each original sidecar for the terms evidence paths and SHA-256 hashes.

| Internal warehouse refresh | Wayback capture (UTC) | Original bytes | Site records | Native site fields | Dictionary rows × fields |
|---|---|---:|---:|---:|---:|
| 2023-03-22 | 2023-03-22 14:05:49 | 5,569,928 | 16,773 | 61 | 62 × 2 |
| 2024-05-31 | 2024-06-02 03:14:22 | 5,920,275 | 17,798 | 61 | 62 × 2 |

These are two distinct as-of inventories, not release histories or continuous coverage. The workbook field `Data Warehouse Record Create Date` establishes each as-of date. The capture dates identify archival events. Agent retrieval times are recorded separately. Exact publisher release dates are not asserted. Both originals are complete HTTP 200 responses. Replay lengths, archived publisher lengths, receipt SHA-256 hashes, CDX payload digests, and replay timestamps matched. The compressed CDX index length is not the publisher payload size.

Every native address and dictionary cell was reconstructed against its own original. The March 2023 refresh string is `2023/03/22`; the validator interpreted that spelling for coverage only. The table preserves it verbatim. Both inventories have unique nonblank BPHC site identifiers and cover all 50 states and DC plus the additional areas listed in the profiles. All original county code values have five characters. No county attribution, geographic filtering, imputation, or suppression recovery occurred. Neither workbook matched the existing validator's literal domestic-violence shelter label diagnostic; this is not a general claim about suppression or facility classification. Both workbook containers and decompressed members, derived table contents, and generated JSON were scanned for Mapbox secret-token, GitHub token, and private-key-header patterns, with zero matches. No alternate distribution or repeated April 2022 request was made.

## Registration and local reproduction

The two dated directories in [the snapshot](../../../../snapshots/first-2025-12/row_28/) contain ten registered files. `manifest_additions.json` records their hashes before import. `capture_evidence/` contains both HTTP receipts and both workbook profiles. Each receipt's `body` path describes the original private acquisition.

The private worker used repository helpers at `8bb7ba8d`. The first 2023 validation failed on the native `2023/03/22` spelling after a complete transfer. The coverage parser now accepts that spelling without changing the cell. The saved scripts take their input repository and private working directory from `SUBSTANCENET_REPO` and `SUBSTANCENET_JOB_DIR`. To regenerate the pre-import package offline, point the former at the pre-import checkout and the latter at an empty private workspace. Copy the two capture receipts into its `receipts/` directory. Copy each unchanged registered workbook to the relative `body` path in its receipt. Run `python3 -B build_registration.py` from this program directory. No fresh archive request is needed. The builder rejects duplicate dates if pointed at the post-import manifest.
