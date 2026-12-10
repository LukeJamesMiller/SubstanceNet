# March 3, 2024 Wayback captures of HRSA shortage designation listings

Under Q-043, the Internet Archive replayed two PDFs from HRSA publisher addresses. Both exact raw replays returned HTTP 200 without a redirect, matched their indexed payload digest and archived publisher content length, and parsed in strict mode. The receipts record request and retrieval timestamps, Wayback capture timestamps and WARC identifiers, original publisher addresses, byte counts and SHA-256 hashes. The CDX index length is not the publisher PDF length. The saved Internet Archive access agreement and Wayback robots receipt were reused. Wayback returned HTTP 404 for robots.txt in the prior recorded check; Q-002 treats this as no robots rules. [HRSA attribution](NOTICE.md) and the [Open Database License 1.0](ODbL-1.0.txt) apply under Q-016. Cite the Internet Archive Wayback Machine as the retrieval route, not the publisher. No endorsement is implied.

**Neither PDF independently establishes a dated observation.** The [January 2, 2024 Federal Register notice 2023-28844](https://www.govinfo.gov/content/pkg/FR-2024-01-02/html/2023-28844.htm) states that HRSA published lists of designated shortage areas as of December 2, 2023. The saved notice links to a reusable listing page, not to a dated attachment or checksum for either exact PDF. The saved canonical listing page index had no matching entry and the March listing alias index shows a 302, not dated HTML binding a file to the notice. The PDFs' workflow dates are compatible with the notice, but do not establish that the observations are from its December 2 data pull.

| Listing | Wayback capture (UTC) | Bytes | Pages | PDF creation | PDF modification and XMP metadata date | XMP source modification (raw) |
|---|---|---:|---:|---|---|---|
| Primary care | 2024-03-03 09:55:11 | 1,327,521 | 473 | 2023-12-12 12:32:50 −06:00 | 2023-12-21 11:05:37 −06:00 | `D:20231212183059` |
| Mental health | 2024-03-03 09:55:14 | 1,234,552 | 489 | 2023-12-12 12:38:20 −06:00 | 2023-12-21 11:40:37 −06:00 | `D:20231212183214` |

Neither PDF prints an as-of date. The date-pattern matches from all 962 pages are numeric fragments of MSSA names. The two text extraction modes and the two structural checks found no date in report text, bookmarks or form fields. There were no pages with images or annotations.

## Native content

Each report prints 60 jurisdiction headings and county or county-equivalent labels. Within those labels, reports print named `Geographic Area`, `Population Group`, and `Facility` entries. The primary care PDF has 1,194 geographic area labels, 2,026 population group labels and 4,285 facility labels. The mental health PDF has 2,069 geographic area labels, 1,164 population group labels and 4,380 facility labels. These are print occurrences, not deduplicated designations or counts of whole-county shortage areas. Neither PDF supplies a county FIPS field, designation ID or row-level status field. The review found no suppression or withdrawal marker. Each explicitly prints “No Health Professional Service Areas (HPSAs) available for the County and County Equivalent Listing.” under U.S. Minor Islands; that statement is not a reported numerical zero. Plain and layout modes can split words differently, so the audit is not a lossless import parser.

## Disposition

Retain the two byte-exact PDFs and receipts as undated evidence. Do not register a December 2 snapshot, map county labels to FIPS, or produce derived designation records from these files. If a publisher-dated copy or a contemporaneous publisher artifact explicitly binds the exact files to the December 2 designation list, validate that evidence before preparing an import. Do not repeat these replays to seek date verification. The September 2024 replays were not requested.

`test_march_replays.py` records the retrieval program. `audit_march_pdfs.py` verifies the saved originals and compares them against the recorded index, notice and archive terms without a network request. It uses pypdf 5.9.0. `march-2024-audit.json` records the page and metadata audit. `march-2024-structural-check.json` records the bookmark and form check. No receipt has a verified observation date.
