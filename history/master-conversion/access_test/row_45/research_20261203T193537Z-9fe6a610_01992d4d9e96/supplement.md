# Row 45: Eviction Lab — Q-028 county estimates handoff

The CSV Luke supplied under [Q-028](../../../QUESTIONS.md#q-028-ruled) passes offline byte and content checks. Register it as positive external manual test evidence for the modeled county estimates. The publisher's browser response and file-specific documentation remain unverified. This supplement updates the [original access record](../research_20261203T022819Z-35c5d659_c9ed6c0211b8/record.md) and the [Q-018 directory review](../research_20261203T193537Z-9fe6a610_d65ac702e8ea/supplement.md). It does not establish an unattended route or a fixed source decision.

## Address, time and bytes

| Item | Finding |
|---|---|
| Publisher directory | [Eviction Lab Data Downloads](https://data-downloads.evictionlab.org/#estimating-eviction-prevalance-across-us/), verified in the [Q-018 capture inventory](../research_20261203T193537Z-9fe6a610_d65ac702e8ea/capture-inventory.json). |
| Listed publisher object | [`county_eviction_estimates_2000_2018.csv` at the unsigned Eviction Lab storage address](https://eviction-lab-data-downloads.s3.amazonaws.com/estimating-eviction-prevalance-across-us/county_eviction_estimates_2000_2018.csv). The capture displays 4 MB and a modification timestamp of `2022-05-13 13:50:53`, with no stated time zone. Neither is a receipt from downloading the object. |
| Owner handoff | [Repository-root CSV](../../../manual/row_45/county_eviction_estimates_2000_2018.csv), identified by Luke at the [GitHub handoff address](https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/refs/heads/main/county_eviction_estimates_2000_2018.csv). Commit `7a23d24f6a19e753a0572289dc42d1595711d675` added the file; its commit time is `2026-12-03T13:55:45-06:00`. That is a Git timestamp, not source retrieval time. GitHub is the handoff location, not an alternate first-party route. |
| Browser request and response | Not supplied. Actual publisher request address, retrieval time, status, headers, and a publisher checksum are not stated in the handoff. A matching filename and size class support the identification but do not prove byte identity with the publisher's object. |
| Offline byte check | 4,193,454 bytes, below the 10 MB cap. SHA-256 `c8c1c4c30395799079bb85741714fc5543cf68c4ce460abf6339a22461312971`. The worktree matches the Git blob byte for byte. ASCII CSV with 59,718 CRLF-terminated lines, including the header. No matching Mapbox secret-token pattern was found. |

No HTTP request, duplicate CSV, data rewrite, terms acceptance, or form submission occurred. The original owner upload is referenced in place. Both publisher hosts still disallow automation. See the [index robots file](https://data-downloads.evictionlab.org/robots.txt) and the [storage robots file](https://eviction-lab-data-downloads.s3.amazonaws.com/robots.txt), as saved and timed in the original access record.

## Coverage, definitions and flags

The [supplied CSV](../../../manual/row_45/county_eviction_estimates_2000_2018.csv) has 59,717 data rows and 15 columns. There are 19 calendar years, 2000–2018, with the same 3,143 distinct county codes in every year. There are no duplicate county-year keys. The 51 state codes cover the 50 states and the District of Columbia. No territory codes appear. `FIPS_state` is two digits and `FIPS_county` is five digits, with matching prefixes. Preserve both as text. Names do not vary by code within this file. The county boundary vintage and treatment of historical boundary changes are not established by a stable code roster.

The file holds 6,286 county-years in the collection period, 3,143 each in 2017 and 2018. It has no 2019–2025 observations and no year in the main 2019–2025 dataset window. No pre-January 2017 **release** was verified. The filename and data years do not date a release. The captured citation gives a May 13, 2022 deposit. The [publisher's July 2022 announcement](https://api.github.com/repos/EvictionLab/eviction-lab-website/contents/content/updates/blog/new-eviction-data/index.md?ref=development) documents the revised national series, not an October release schedule.

The [announcement](https://api.github.com/repos/EvictionLab/eviction-lab-website/contents/content/updates/blog/new-eviction-data/index.md?ref=development) says the series combines collected records with modeled estimates for missing counties. It defines households threatened with eviction as unique households with at least one filing in a year. Filings count cases, not unique households or evictions carried out. The file has a renting-household count field (`renting_hh`), a filing count field (`filings_estimate`) and a threatened-household count field (`hh_threat_estimate`). Both outcome fields have lower and upper bounds. The announcement describes the published intervals as 95% credible intervals. All seven count and bound fields contain nonnegative integers, and every published point lies within its bounds. The file has no separate rate field. The exact renter-household denominator method and column-level definitions require the codebook.

The following are literal flag combinations in the [supplied CSV](../../../manual/row_45/county_eviction_estimates_2000_2018.csv). The names refer to court-issued filings and observed threatened-household data. No codebook was supplied to establish the exact meaning of `LT`, the flag coding rules, or the meaning of a blank. Do not use these names alone to classify a row as a direct measurement or convert a blank to zero.

| `ind_filings_court_issued` | `ind_filings_court_issued_LT` | `ind_hht_observed` | 2000–2018 rows | 2017 rows | 2018 rows |
|---|---|---|---:|---:|---:|
| `0` | empty | `0` | 26,470 | 1,733 | 2,160 |
| `1` | `0` | `0` | 15,957 | 359 | 379 |
| `1` | `0` | `1` | 10,382 | 522 | 315 |
| `1` | `1` | `0` | 5,098 | 437 | 220 |
| `1` | `1` | `1` | 1,810 | 92 | 69 |

The 26,470 empty `ind_filings_court_issued_LT` cells are the only blank fields. Filing estimates contain 1,722 literal zeros. Threatened-household estimates contain 1,735 literal zeros. No textual suppression or missing marker appears in the seven count and bound fields. This check does not establish that the publisher has no suppression rules or that every literal zero is observed. Preserve the published zeros, flags and blanks. The legacy modeled files and weekly or monthly Eviction Tracking System files are separate products.

## Applicable notice and remaining work

The [Q-018 publisher directory capture](../research_20261203T193537Z-9fe6a610_d65ac702e8ea/supplement.md) identifies the modeled CSV by filename and address in the same folder as the following statement: “This data is shared under the terms of the Open Data Commons Attribution License (ODC-BY 1.0).” On that evidence the directory terms are **Attribution required**. The captured link is the [ODC-BY 1.0 license](https://opendatacommons.org/licenses/by/1-0/). This documented declaration is not a review of the full legal text or a claim that the [linked README](https://eviction-lab-data-downloads.s3.amazonaws.com/estimating-eviction-prevalance-across-us/README_estimating_eviction.txt) and [codebook](https://eviction-lab-data-downloads.s3.amazonaws.com/estimating-eviction-prevalance-across-us/county_eviction_estimates_codebook.xlsx) contain no further notices. Those files were not supplied or opened. The capture does not tie the earlier FAQ warning to this edition. Do not extend the directory finding to the earlier release or the tracking files.

Use the citation stated in the capture:

> Gromis, Ashley, Ian Fellows, James R. Hendrickson, Lavar Edmonds, Lillian Leung, Adam Porton, and Matthew Desmond. Estimating Eviction Prevalence across the United States. Princeton University Eviction Lab. https://data-downloads.evictionlab.org/#estimating-eviction-prevalance-across-us/. Deposited May 13, 2022.

Register the CSV portion of the Q-028 handoff. The source retrieval provenance, README and codebook requested under Q-028 are still missing. Do not open a duplicate permission question for ordinary attribution. The [`county_proprietary_2000_2018.csv` option](https://eviction-lab-data-downloads.s3.amazonaws.com/estimating-eviction-prevalance-across-us/county_proprietary_2000_2018.csv) remains listed and untested; this test does not establish its values or coverage. No collection work was performed.

## Checks run

The [offline validator](validate_handoff.py) first failed on a raw HTML text match because the license name is enclosed in an anchor tag. After matching the rendered text without that tag, it passed the owner upload byte comparison, SHA-256, size cap, CSV encoding and line endings, local pattern scan, capture hash, listed object address, license notice and citation, announcement passages, field structure, geography, county-year uniqueness, estimate bounds, and flag and zero counts. The two existing local copies in the worker and coordinator worktrees also returned the same SHA-256. Browser origin, response metadata, publisher hash and file-specific terms were not tested. Global access-phase checks are not part of this worker run.
