# September 2024 archive captures of HRSA shortage designation listings

The Internet Archive returned both original HRSA PDFs without a redirect (HTTP 200). Each PDF matches its indexed capture digest and archived content length. The primary care listing is 908,455 bytes and 276 pages. The mental health listing is 943,958 bytes and 285 pages. The [audit](september-2024-audit.json) and the receipt beside each original record what was verified under Q-043 and Q-016. The [HRSA notice](NOTICE.md) and [license](ODbL-1.0.txt) apply.

**No dated observation was added to the snapshot.** Neither PDF states its observation date. The [July 2024 Federal Register notice](../../../../snapshots/first-2025-12/row_27/2024-14477.htm) describes an April 15 release, but does not identify these exact files. The June creation and modification metadata and the September Wayback timestamps cannot supply the missing date.

Each listing has 60 jurisdiction headings and reports facility, population and geographic designations under county or county-equivalent labels. These labels do not imply countywide designation. Neither file supplies county FIPS codes. Both print an explicit no-listing notice for U.S. Minor Islands; this is not a zero count. The audit counts printed labels, not distinct designations. It found no suppression or withdrawal legend. No row-level status was inferred.

The next archive targets are the March 3, 2024 captures, for which the [January notice](../../../../snapshots/first-2025-12/row_27/2023-28844.htm) identifies December 2, 2023 as a possible reporting date. Verify the link to the exact files before registering that date.

For offline verification, copy `september-2024/` to a scratch directory and run `audit_september_pdfs.py` there using pypdf 5.9.0. It extracts the text into the scratch copy. Compare the resulting JSON to the saved audit. The retrieval script is preserved as executed; no replay is required to check these originals.
