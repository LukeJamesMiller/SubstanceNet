# Q-011 / Q-012 public documentation review

Review date: December 2, 2026, America/Chicago. Machine timestamps below are UTC.

## Findings

The live opioid, buprenorphine, and naloxone map pages loaded in the browser. Their source panels and data tables were expanded. Each relevant map exposes a `Download Data (CSV)` button. The controls are buttons without an `href`; no stable file address was exposed by the inspected control. The buttons were not clicked, so export contents, filenames, filters, and request routes remain unverified.

No separate IQVIA permission prompt, redistribution license, substantive-change notice, or suggested-citation block was found beside the inspected current tables. The pages identify IQVIA Xponent as their source. This absence is limited to the inspected pages and controls; it is not proof of an unrestricted license for the underlying IQVIA database.

## General CDC policy

Public address: https://www.cdc.gov/other/agencymaterials.html

Browser observation: `2026-12-03T02:02:27.654Z`. The page showed a last-review date of October 28, 2026.

Exact substantive-content clause: “You may not change the substantive content of the materials”.

The policy also requires agency attribution, a prominent nonendorsement disclaimer, and notice of free availability from the agency. It identifies contractor-produced and third-party-licensed material as possible exceptions to the general public-domain statement. It does not expressly classify every numerical transformation or grant rights to IQVIA's underlying database. The proposed rulings accept the disclosed conditions for use of the published aggregates and preserve source observations separately from derived work.

## Current public pages

All three pages displayed an August 11, 2026 update and year controls covering 2019–2024. The observations below were recorded at `2026-12-03T02:01:17.776Z` after the table and source panels were opened.

| Series | Public page | Inspected control |
|---|---|---|
| County opioid dispensing | https://www.cdc.gov/overdose-prevention/data-research/facts-stats/opioid-dispensing-rate-maps.html | County map's data table and CSV button; the same page also has a distinct state map. |
| State buprenorphine dispensing | https://www.cdc.gov/overdose-prevention/data-research/facts-stats/buprenorphine-dispensing-maps.html | State data table and CSV button. |
| State naloxone dispensing | https://www.cdc.gov/overdose-prevention/data-research/facts-stats/naloxone-dispensing-rate-maps.html | State data table and CSV button. |

The row-specific notes contain the short exact source and update notices, geographic scope, and methodological caveats. These observations do not establish complete study-period coverage or successful export retrieval.

## Historical opioid editions

The official CDC Archive 2018 county page was readable. It explicitly identifies itself as archived and no longer updated. Its historical review date is not an archive-capture timestamp. The page contains an HTML table, a map image, source attribution, and links to adjacent years; no separate CSV/XLSX/ZIP export link was found in the inspected page.

The 2019 county page was also readable. It explicitly documents the change to prescriber geography beginning in 2019. Its title and navigation say 2019, while the table caption says 2018. Retain this conflict and verify the year before using that table. The current 2019–2024 edition supplies an independent route for investigating overlapping years.

Archive URLs and exact observation times are in the row-14 notes and manifest.

## Retrieval limitations

The 2018 archive page's methodology link points to https://archive.cdc.gov/drugoverdose/rxrate-maps/index.html. The web retrieval service could not access it. No HTTP status was supplied, so this is recorded as a retrieval failure, not an inferred 403 or 404. That overview was not reviewed in the browser.

The two GitHub evidence links pasted in the questions were inaccessible through the web retrieval service. This review therefore checks the official policy directly; it does not certify the bytes in those repository excerpts.

The droplet's reported HTTP 403 failures were not retested. Browser readability does not establish unattended collection from the droplet. This package includes no numerical exports and performs no source coverage validation.
