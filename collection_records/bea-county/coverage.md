# BEA county observations through 2025

Source: U.S. Bureau of Economic Analysis.

## Results

`bea_county_additions/` holds six new original JSON responses from the ordinary signed-out BEA iTable form. All six returned HTTP 200. They total 17,215,447 bytes. The release footnotes date the tables December 2, 2026 and label 2025 as new. The observations span 2017–2025. No study year after 2025 was requested. The form selected its published **All counties in the U.S.** option and native levels.

| Publisher table and line | Series | Published units | Derived rows |
|---|---|---|---:|
| CAINC1 line 1 | Personal income | Thousands of current dollars | 28,341 |
| CAGDP1 line 1 | Real GDP | Thousands of chained 2017 dollars | 28,143 |
| CAGDP1 line 3 | Current-dollar GDP | Thousands of current dollars | 28,143 |
| CAINC30 line 60 | Income maintenance benefits | Thousands of current dollars | 28,341 |
| CAINC30 line 70 | Unemployment insurance compensation | Thousands of current dollars | 28,341 |
| CAINC30 line 80 | Retirement and other | Thousands of current dollars | 28,341 |

CAINC30 is the current **Economic profile** table. Its three broad transfer categories are separate additions, not a continuation of CAINC35. CAINC30 documents that income maintenance includes several programs and other assistance. It does not publish those components separately. Do not equate “Retirement and other” with a single CAINC35 line. Do not combine or splice the broad series with historic CAINC35 records. No total transfer series was collected as a substitute. The original real and current-dollar GDP series are separate; no price adjustment, ratio, or comparison was calculated. The task did not require the GDP quantity index or industry detail.

Each series has 3,113 numeric rows in each of 2017–2019, 3,114 in each of 2020–2023, and 3,115 in each of 2024–2025. There are 169,650 derived records: 168,150 numeric and 1,500 unavailable. Every unavailable cell retains `(NA)`. No suppression marker was observed in these six level queries. Whole responses also retain presentation, footnotes and form metadata. There is no source label of provisional or final on these responses.

## Geography

Identifiers remain strings with leading zeros. BEA uses eight historical Connecticut county codes through 2023 and nine planning regions for 2024–2025. The eight observed older codes in 2022 and 2023 do not match the Census row 1 observation-year code lists because Census had already switched its listing. Each series also holds 23 Virginia combination identifiers and one Maui–Kalawao combination. These 24 combination codes do not occur in row 1. Bedford County also includes the independent city of Bedford per publisher footnote. Source footnotes preserve the Alaska boundary changes. `bea_county_additions/issues.json` lists observed or combination code exceptions by year and lists unavailable source rows separately. No county attribution, remapping, join or uniform geography vintage was assigned.

## Terms, route, and remaining detailed coverage limit

- `https://www.bea.gov/about/policies-and-information/linking`: “Organizations are free to link to the BEA Web site (www.bea.gov), and unless stated otherwise, the information posted on the BEA Web site is in the public domain and may be used or reproduced without specific permission.” The same page says: `A citation such as "Source: U.S. Bureau of Economic Analysis" would be appreciated.` No acceptance, credentials, or manual action was necessary for iTable.
- Both hosts’ robots files returned HTTP 200 and are in `bea_county_additions/documentation/`. The `apps.bea.gov` policy allows `/iTable/` and `/itable/` more specifically than `Disallow: /`. It excludes the linked `/regional/downloadzip.htm` route and the historical `/regional/histdata/releases/1123lapi/CAINC35.zip` path. Neither excluded route was requested. The keyed API was not used. The collector checks the longest matching literal robots path; Python 3.11's standard robot parser's first-match result on this file is not the longest-path result.
- The current iTable form catalog does not list CAINC35. The BEA [discontinued data tables](https://www.bea.gov/itable/discontinued-data-tables) record already captured in the repository identifies the discontinuation. The registered Q-027 owner archive remains the original, previously verified through 2022. It was neither duplicated nor compared with these releases. Q-017 remains binding: detailed county CAINC35 observations for 2023–2025 are absent. Separate state tables do not remedy the county data gap. No concrete official successor with the detailed county program lines was established in this bounded search.

## Checks and integration

- `derive_bea_county.py` checks exact selected table and line, study years, publisher release, units, unique five-character geography codes, reconciliation to Census codes by observation year, native availability and all source-to-derived record counts. It reconstructs the entire inner publisher table, including header markup, row order, cell styles and footnotes. All six reconstructed tables match their parsed originals. The outer response remains preserved byte for byte.
- `bea_county_additions/additions-manifest.json` verifies 40 entries, including the six sidecars and derived tables. Its paths are relative to `bea_county_additions/`. `audit_bea_package.py` checks file membership, all recorded hashes, all six data sidecars and common credential patterns. Its actual result is saved in `BEA_PACKAGE_AUDIT.json`.
- `bea_capture.py` and `bea_county_jobs.py` performed the private collection. `derive_bea_county.py` performed the private local verification. The assigned Git base was an ancestor of the read-only checkout observed as `a8df640d9141f744d7f0a44765a9c4ac19277a10` at task start. The executable files were uncommitted private workspace copies, not invoked from either commit. `evidence/` preserves request receipts and original private collection outputs. No shared files or Git state were changed.
- The registered additions are in [the iTable snapshot directory](../../snapshots/first-2025-12/row_36/itable/). The six original responses are unchanged. Registration qualified sidecar paths and completed the documentation sidecars using the saved request receipts. The [private package inventory](private-package-manifest.json) describes the files **before** registration. The [row manifest](../../snapshots/first-2025-12/row_36/manifest.json) describes the registered files.
- The [collection programs](../../collectors/bea_county/) preserve the executed source. To check a registered series offline, call `derive_bea_county.reconstruct` with the `itable` directory and series name; compare the result to `table_from_response` on its saved JSON. At registration all six reconstructed tables matched. The historical CAINC35 files were not replaced. Row 36 is Complete with limitations. No owner action is needed.
