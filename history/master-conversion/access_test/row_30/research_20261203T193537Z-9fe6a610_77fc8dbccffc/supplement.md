# Row 30: SAMHSA treatment facility listings — 2024 HHS catalog history

**Deferred.** The HHS history rows provide no new official annual directory or attachment address for the 2024 substance use edition. Both point to the same SAMHSA landing page that previously returned HTTP 403. No facility listing was requested. This supplement updates the [row 30 access record](../research_20261203T022819Z-35c5d659_9645a24ca7ae/record.md); it does not replace it.

## Profile versus history rows

The [2024 directory profile, `4p2u-z9ym`](https://healthdata.gov/api/views/4p2u-z9ym.json) is an HHS link record with no table columns. It names the [SAMHSA 2024 report page](https://www.samhsa.gov/data/report/2024-national-directory-drug-and-alcohol-use-treatment) and the [HHS archive repository, `a5cf-hdbr`](https://healthdata.gov/d/a5cf-hdbr). The [archive profile](https://healthdata.gov/api/views/a5cf-hdbr.json) describes a tabular change log. Its `update_date` column cache lists two entries. Neither profile is a version of the facility directory. The [prior receipt log](../research_20261203T022819Z-35c5d659_9645a24ca7ae/requests.jsonl) records both profiles.

The [archive resource request](https://healthdata.gov/resource/a5cf-hdbr.json?$limit=20) returned HTTP 200 at `2026-12-03T20:32:39.566748+00:00`. The unchanged [JSON response](evidence/directory-2024-history.body) is 5,854 bytes. Its SHA-256 is `7876ce67702988bb20bd9d8c1d811f68fef7a8b5b8711aecc7fe4d51e729d374`. The [receipt](requests.jsonl) records the exact URL, method, UTC time, status, format, size, and hash. It returned two actual change records, matching the count in the profile:

| History date (U.S. Eastern time per archive profile) | Recorded change | Link to the updated source |
|---|---|---|
| July 30, 2025 | No recorded changes. | [SAMHSA 2024 report page](https://www.samhsa.gov/data/report/2024-national-directory-drug-and-alcohol-use-treatment) |
| September 5, 2025 | Added `Harvest Source Title`, `Harvest Source URI`, and `Last Harvest Performed`. The last harvest is recorded as `2025-07-14 08:37:24`. | [The same SAMHSA 2024 report page](https://www.samhsa.gov/data/report/2024-national-directory-drug-and-alcohol-use-treatment) |

Both rows have empty column-level metadata and change lists. Neither reports facility data row or column counts, facility addresses, service observations, or a data-file distribution descriptor. The archived descriptions say the directory is available in PDF and Excel, but the only URLs in the response are the SAMHSA report page and the HHS archive itself. The change dates and harvest timestamp are catalog activity, not original directory release dates. The edition label remains 2024; the profile says it is based on the 2023 National Substance Use and Mental Health Services Survey. This follow-up does not verify an October release schedule, a 2025 edition, or access to any parallel annual mental health directory. It does not prove the historical files are unavailable.

## Terms, access barriers, and next technical step

The archived notice says “Public - No restrictions on access”. This is an access statement, not evidence of redistribution rights. No license, attribution clause, or automation clause for the annual directory was found in these history rows. The retained [HHS.gov website policy request](../../row_19/research_20261203T022819Z-35c5d659_d396bbe929ef/requests.jsonl) returned HTTP 403 on `2026-12-03T02:39:46.127338+00:00`; the [SAMHSA website policy request](../research_20261203T022819Z-35c5d659_9645a24ca7ae/requests.jsonl) returned HTTP 403 on `2026-12-03T03:03:25.098544+00:00`. Neither denial establishes the terms. The [retained HHS Data Portal robots file](../../row_12/evidence/hhs-robots.txt) ([receipt with address, time and hash](../../row_12/requests/hhs-robots.json)) permits the catalog `/resource/` path and states `Crawl-delay: 1`. This rule is for `healthdata.gov`, not SAMHSA's website. The request used the Q-002 User-Agent and did not follow redirects.

The SAMHSA report page returned HTTP 403 on `2026-12-03T03:03:00.118792+00:00` ([prior receipt and evidence](../research_20261203T022819Z-35c5d659_9645a24ca7ae/requests.jsonl)). It was not retried. Ordinary citation and non-endorsement are authorized; no annual-file reuse determination was made. No credential, registration, agreement, or manual-only step was established. A new official annual attachment or materially changed access is needed to check terms and headers before any facility-data test. Do not use the current FindTreatment.gov directory or HHS catalog metadata as a substitute. No new owner question is warranted on this evidence.

## Checks run

- The [adapted row 19 probe](history_probe.py) made one HHS catalog request. It returned HTTP 200. No other endpoint was requested. No redirect was followed. The saved response is under 10 MB and passed the credential-pattern screen. No redaction or quarantine was needed.
- The [offline validator](validate_history.py) passed. It checked response bytes and SHA-256, the original link and archive profiles, archive counts and fields, the actual metadata changes, every URL in both rows, the applicable robots rules, and the previously recorded report and policy denials.
- The same validator checked the concurrent row 20 receipt. The row 20 HHS request started at `2026-12-03T20:32:18.486310+00:00`; the row 30 request started 21.080438 seconds later. This passes both the requested 20-second spacing and the HHS crawl delay.
- No facility-data test ran. Annual file size, applicable terms, release timing, complete geography, facility fields, and data retention are still unverified. Cross-source checks and registration are for the coordinator.
