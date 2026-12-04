# CDC opioid dispensing rates — Q-011 browser documentation

**Row 14 remains Ready on the official CDC Archives route.** The [row 14 access record][record] documents the successful 2018 numerical test. This supplement replaces its findings that separate browser evidence was absent and that the direction of the attribution change was unverified. It does not replace the recorded request outcomes. This follow-up made no HTTP requests.

## Registered documentation

The supplied [browser review][review], [observation manifest][manifest] and [row 14 notes][notes] were added in `c6aafa4`. All three match [the supplied SHA-256 list][checksums]. The hashes authenticate the local documents against that list, not the browser responses. The package contains notes about inspected pages, not their original response bodies or headers. The recorded times are browser observation times, not original publication dates or archive capture dates. The browser observations are signed out. The manifest's description of proposed rulings reflects preparation of the package. The binding permission is [Q-011][ruling].

| Public address | Browser observation (UTC) | What the supplied documents establish |
|---|---|---|
| [Current CDC Opioid Dispensing Rate Maps][live] | 2026-12-03 02:01:17.776 | The page showed an August 11, 2026 update and six year choices, 2019–2024. The county table showed `Location`, `Opioid Dispensing Rate`, and `Year`. It is separate from the state table. The county `Download Data (CSV)` button had no `href` and was not activated. No export address, filename, response, or coverage was verified. |
| [CDC Archives 2018 county page][archive18] | 2026-12-03 02:01:51.537 | Official archive page with a map and an HTML county table. No separate data-file link was found. It states that the page is archived and no longer updated. The December 7, 2020 last-review date is not an archive capture or publication date. The notes list adjacent [2017][archive17] and [2019][archive19] links. The browser review did not open the 2017 link. |
| [CDC Archives 2019 county page][archive19] | 2026-12-03 02:02:51.111 | Official archive page. The title and navigation say 2019. The table caption says 2018. The September 17, 2021 last-review date does not establish which year the table describes. No original 2019 HTML or numerical extract is in the package. |
| [CDC agency materials policy][policy] | 2026-12-03 02:02:27.654 | The page showed an October 28, 2026 last-review date. The review records the clause “You may not change the substantive content of the materials”. It also describes attribution, prominent nonendorsement and a free-source notice. The [previously saved CDC Search excerpt][policy-excerpt] supplies the exact free-source clause: “You must state that the material is otherwise available on the agency website for no charge.” The browser review does not supply a verbatim full policy copy. |

The [methods link on the archived 2018 page][methods] was inaccessible to the browser review's web retrieval service on 2026-12-03. The manifest does not give an exact attempt time or HTTP status. This is a documentation gap. It is not the same tested path as the [CDC Archives alias][methods-alias] that previously returned HTTP 404, or the [legacy CDC address][methods-legacy] that previously returned HTTP 403. The [row 14 access record][record] retains those outcomes and the applicable robots receipts. The review also says its web retrieval service could not open two GitHub evidence links from the questions. It does not supply separate statuses or attempt times for those links. Neither failure affects Q-011 approval.

## Edition cross-check and definition break

The [2018 archive test receipt][archive-receipt] records an HTTP 200 GET at 02:30:46 UTC on 2026-12-03. The [unchanged HTML][archive-body] is 281,154 bytes with SHA-256 `3ef013d978230185b9cac6684ccf5cde7bd7bb609b0eed24f8176312f9c0e7a9`. The HTML corroborates the browser notes on the archive notice, last-review date, source credit, methods link and adjacent years. Its caption is “U.S. County Prescribing Rates, 2018”. The validated columns are `County`, `State`, `County FIPS Code`, and `Opioid Dispensing Rate per 100`. There are 2,881 distinct county identifiers in the 50 states and District of Columbia. Four- and five-digit identifiers remain as published. There are no nonnumeric rate markers in the published rows. The observed table does not establish the county boundary vintage or the treatment of counties missing from the table. The earlier [2016][head16], [2017][head17] and [2020][head20] HEAD results are HTTP 200 without advertised lengths. They do not establish those tables' data years, sizes or periods of release. The candidate note's endpoint of 2019 for the older series is not verified; the official archive also has a page labeled 2020. The latest release published before January 2017 remains unverified.

The [archived 2019 page][archive19] states, as quoted in the supplied notes: “Starting in 2019, prescriptions were based on the location of the prescriber, rather than the location of the pharmacy.” This documents the shift **from pharmacy location to prescriber location in 2019**. The [current page][live] notes describe rates per 100 persons using Census population denominators. The current series excludes mail-order prescriptions and methadone dispensed through treatment programs. The notes describe county-map coverage of approximately 98% of U.S. counties represented in the source each year. The county legend indicates that unavailable rates can reflect no dispensed prescriptions or no reported prescribers. Do not treat unavailable rates as zero. The exact CSV markers, disclosure rules, county identifiers and geographic vintage are still unverified. The current page says “Note: Data are subject to change with future updates.” No 2025 edition, release lag, numerical revision history or current export size was verified.

**The archived 2019 conflict is not resolved.** The identical 2018 year text in the 2018 download and in the reported 2019 caption is a label comparison, not a comparison of the observations. The 2018 table demonstrates what the archive publishes for that page only. Neither the title nor the prescriber-location notice determines the year of the observations on the disputed page. Do not use or relabel the archived 2019 values. If a verified current CSV becomes accessible, retain its explicit year fields and look for corroboration of the historical table's data year from publisher documentation or an edition-specific artifact. Do not infer year equality or pool the two geographic bases on the basis of overlap.

## Permissions and remaining access work

[Q-011][ruling] authorizes the published CDC county aggregates and the official CDC Archives copies. It does not grant rights to underlying IQVIA data. The current page is quoted in the notes as “Source for all dispensing data: IQVIA Xponent 2019–2024.” The archived 2018 page credits “Source: Centers for Disease Control and Prevention, National Center for Injury Prevention and Control”. No additional table-specific notice was found beside the inspected live county table or on the 2018 archive page. This does not remove the disclosed general policy conditions. Retain CDC/IQVIA credit, nonendorsement and a notice that originals are available free from CDC. Preserve the observations, definitions, units, geography and caveats. Identify derived outputs separately as SubstanceNet calculations.

The [authorized live GET][live-receipt] returned HTTP 403 and a 481-byte HTML denial at 02:30:42 UTC on 2026-12-03. The earlier browser documentation confirms the control exists, not that the export works from the droplet. No export request or consent, sign-in, payment or credential is documented. Wait for a verified official export address or a material access change before another numerical test. No new owner permission is needed. The archive test remains sufficient for Ready, not for every year or the current edition.

## Checks run

- `sha256sum -c SHA256SUMS.txt` matched all six entries in the supplied package. The [row-specific validator](validate_browser.py) reports the sizes and hashes of the three applicable browser evidence files separately.
- The [offline validation log](validation.txt) checks consistency of the four Q-011 page entries with the notes and review, then reruns the [existing request and table validator][prior-validator]. The recorded request bodies match their sizes and hashes and pass the prior credential guard. The county table, credit, dates and navigation agree with the browser documentation where comparable. No prior request was repeated.
- An initial static import of the prior validator failed because its directory name contains a hyphen. The corrected dynamic import and all validation checks passed. These checks do not verify absent browser-response bytes or the disputed 2019 values.

Run the validator from the repository root:

```sh
python3 -B -m access_test.row_14.research_20261203T193537Z-9fe6a610_9e83e397fcca.validate_browser
```

[record]: ../research_20261203T022819Z-35c5d659_76f17483a0d7/record.md
[prior-validator]: ../research_20261203T022819Z-35c5d659_76f17483a0d7/validate_q011.py
[review]: ../../../manual/packages/cdc-browser-20261203/BROWSER_REVIEW.md
[notes]: ../q011_browser_20261203/notes.md
[manifest]: ../../../manual/packages/cdc-browser-20261203/observation_manifest.json
[checksums]: ../../../manual/packages/cdc-browser-20261203/SHA256SUMS.txt
[ruling]: ../../../QUESTIONS.md#q-011-ruled
[live]: https://www.cdc.gov/overdose-prevention/data-research/facts-stats/opioid-dispensing-rate-maps.html
[archive17]: https://archive.cdc.gov/www_cdc_gov/drugoverdose/rxrate-maps/county2017.html
[archive18]: https://archive.cdc.gov/www_cdc_gov/drugoverdose/rxrate-maps/county2018.html
[archive19]: https://archive.cdc.gov/www_cdc_gov/drugoverdose/rxrate-maps/county2019.html
[policy]: https://www.cdc.gov/other/agencymaterials.html
[policy-excerpt]: ../evidence/notice-rights.txt
[methods]: https://archive.cdc.gov/drugoverdose/rxrate-maps/index.html
[methods-alias]: https://archive.cdc.gov/www_cdc_gov/drugoverdose/rxrate-maps/index.html
[methods-legacy]: https://www.cdc.gov/drugoverdose/rxrate-maps/index.html
[archive-receipt]: ../research_20261203T022819Z-35c5d659_76f17483a0d7/requests/archive-2018-get.json
[archive-body]: ../research_20261203T022819Z-35c5d659_76f17483a0d7/evidence/archive-2018.response
[head16]: ../research_20261203T022819Z-35c5d659_76f17483a0d7/requests/archive-2016-head.json
[head17]: ../research_20261203T022819Z-35c5d659_76f17483a0d7/requests/archive-2017-head.json
[head20]: ../research_20261203T022819Z-35c5d659_76f17483a0d7/requests/archive-2020-head.json
[live-receipt]: ../research_20261203T022819Z-35c5d659_76f17483a0d7/requests/current-get.json
