# Row 47: ACS 5-year county tables

**Ready by public bulk file.** One 2020–2024 ACS Detailed Table returned 3,199 distinct county or county-equivalent records. That is evidence of the route, not a complete county roster or a decision to use that table. No selected variables, boundary treatment or file alternative has been fixed. The full multi-edition storage requirement remains open.

| Field | Finding |
| --- | --- |
| Row | 47 in [the candidate list](../../../protocols/candidate_sources.md). |
| Source | ACS 5-year county tables. The U.S. Census Bureau publishes the [American Community Survey Summary File][summary] for ACS Detailed Tables. |
| Official pages | [Summary File][summary], [2024 files][table2024], [2025 files][table2025], [file inventory][inventory], [2024 five-year directory][five-directory], [2015 directory][old-directory], [release index][calendar], [2015 release][historic], [2020 release][pandemic], [2024 release][latest], [2025 updates][next], [2025 schedule][schedule], [boundaries by year][geography], [2022 boundaries][ct-boundaries], [2022 table changes][ct], [comparison guidance][comparison], and [data suppression][suppression]. See [request evidence](#request-evidence) for exact addresses and failed leads. |
| Routes | Bulk: [American Community Survey Summary File inventory][inventory] and [2024 edition][five-directory]. The directory offers individual Detailed Tables and an all-table ZIP. The older standards are sequence-based, with [archived data and documentation folders][old-directory]. Alternate interactive table route: [data.census.gov for 2024][portal], linked by the [2024 release notice][latest]; neither a manual-only barrier nor a distinct county Detailed Table period is established. Alternate [Census Data API][api] is documented in the same release notice; neither the portal nor API was called for data. |
| Barrier | None for the [bulk directory and its table files][five-directory]. The [Census Data API terms][apiterms] are separate from the bulk files; API consent and API key infrastructure were not exercised. The [interactive route][portal] was identified, not tested; no independent barrier check there. |
| Terms files | See [policy and robots evidence](#policy-and-robots-evidence). The Bureau-wide Open Government, policies and citation pages apply to the same Census Bureau program and file-server hosts used by [row 42](../../row_42/research_20261203T022819Z-35c5d659_992de5b12ed6/record.md#policy-and-robots-evidence). No indication on the [Summary File page][summary] or [download page][table2024] displaces them. |
| Terms result | **Bulk passes under open data and ordinary citation.** [Open Government][open] says, “The U.S. Census Bureau publishes its data as open data, meaning it is freely available for use and re-use by the public.” The [API terms][apiterms] separately say, “You agree to indemnify and hold harmless the Census Bureau, its contractors, employees, agents, and the like from and against any and all claims and expenses including attorney's fees, arising out of your use of the API, including but not limited to violation of this Agreement.” The API terms were not accepted or relied on. |
| Automated access | The [website robots file][webrobots] says `Disallow: /search-results.html` under `User-agent: *`. No probe used that path. The [file-server robots file][filerobots] has no group matching SubstanceNet. The [agency policies][policy] and [file product page][summary] state no bulk automation restriction. No API calls or browser sessions were used. |
| Attribution wording | [Citation guidance][cite] says, “Use the suggested citation if one is provided with the publication, data, code, or tool.” Cite the U.S. Census Bureau, American Community Survey 5-Year Estimates, period and Detailed Table ID. The [sample file][sample] has no separate wording; retain any release notes and avoid implying endorsement. |
| Test fetch | [Table B08503][sample] GET at 2026-12-03T03:55:34.086346+00:00 returned HTTP 200, 3,039,296 bytes of pipe-delimited text. [Original response](evidence/sample.body); [request and SHA-256](evidence/sample.json). [Whole-archive HEAD][archive] at 2026-12-03T03:55:35.347216+00:00 returned HTTP 200, `application/zip`, `Content-Length: 12370801169`. [Recorded header reply](evidence/archive.json); no archive body requested. |
| Native geography | [2022 boundaries][ct-boundaries] and the [annual boundaries index][geography] identify county and county equivalent as summary level `050`. Legal areas use the annual vintage, generally January 1 of the reference year; check the listed date for each geography and year. [Table B08503][sample] carries `GEO_ID`; the normal county records match `0500000US` followed by a two-character state code and three-character county code, e.g. `0500000US01001`. Keep codes as text. |
| Area covered | [Table B08503][sample] has 3,199 distinct county and county-equivalent rows across all 50 states, DC and Puerto Rico (78 rows). There are no rows for other territories at this summary level in this test. The table has 28,462 geographic rows overall. It does not prove all counties appear in every table. The [program description][summary] says the file contains all geographies for which ACS publishes its Detailed Tables. |
| Native time step | Annual release of overlapping five-calendar-year estimates, each with margins of error. [2024 release][latest] says the 2020–2024 product uses data from January 1, 2020 through December 31, 2024. Annual release is not an annual observation window. |
| First and last period | [Comparison guidance][comparison] cites the 2005–2009 ACS 5-year estimates; the [file inventory][inventory] starts with a 2005 directory, which is not proof of a 5-year product then. Latest verified is 2020–2024, [released January 29, 2026][latest]. [2025 file page][table2025] lists only one-year material; the [2025 five-year schedule][schedule] says `TBD` and no five-year data were verified there. |
| Collection period held | The [directory][inventory] lists vintages ending 2017, 2018, 2019, 2020, 2021, 2022, 2023 and 2024 (windows 2013–2017 through 2020–2024). The [annual release index][calendar] links historical release editions. The in-span release sequence by vintage is 2016, 2017, 2018, 2019, 2020, 2021, 2022 and 2023; 2020 was published [March 17, 2022][pandemic]. The release day for each other historical edition was not individually verified. The latest pre-January-2017 general five-year release is the [2011–2015 edition, December 8, 2016][historic]; its [file directory][old-directory] remains listed. The vintage ending 2024 is available but its January 2026 publication is outside the 2017–2025 release-date span. Do not treat the unopened 2021–2025 window as available. |
| Release schedule | Annual, with varying lag. [2011–2015][historic] came out the following December, [2016–2020][pandemic] in March of the second year after the reference year, and [2020–2024][latest] in January of the second year after the reference year. The [2025 updates][next] give October 29 for the 2025 **one-year** estimates, not a five-year schedule. The candidate's October lead does not describe the tested five-year series. |
| Revisions | The [2024 release notice][latest] directs users to [Errata Notes][errata] and published January 29 as the standard release. The [2024 data directory][five-directory] shows some table file timestamps later than January 29, e.g. B08006 on March 30; timestamps alone do not establish what changed. Whether earlier bytes remain available and whether individual files carry provisional or final flags: not stated in the tested [headers and sample][sample]. |
| History kept | The [file inventory][inventory] preserves vintage folders including 2009 and 2015. The [release notice][historic] confirms the older five-year files; the older generic sequence-based help page responded 404. Not stated whether Census retains every replacement within each vintage. An historical numerical file was not downloaded. |
| Suppression | The [Census release-rules page][suppression] distinguishes suppressed or unavailable tables and estimates and links the [rules document][rules]. The document was saved but could not be converted to text locally; no full enumeration of table rules is asserted. [B08503][sample] has 2,352 county estimate cells with the native marker `-666666666` and 2,352 county margin-of-error cells with `-222222222`. Keep these markers and preserve absence of a table or row separately. A complete marker dictionary and release-rule mapping were not verified. |
| Definition breaks | The [2020 release][pandemic] describes revised methods to reduce nonresponse bias due to pandemic-related collection disruptions, with a standard 2016–2020 release, not the experimental 2020 one-year series. The [comparison guidance][comparison] advises comparing nonoverlapping windows. The [Census county change notices][countychanges20] document Connecticut's replacement of eight historical counties by nine planning regions; [2022 ACS geography changes][ctlead] identify the relevant ACS edition, and all nine planning-region IDs are present in the [2024 sample][sample]. The [2010s county change record][countychanges10] documents the 2019 Valdez-Cordova split; the [sample][sample] has Alaska codes `02063` and `02066`, not `02261`. The first ACS table using the Alaska change was not verified. The [2022 table-change notes][ct] document changed housing categories and new tables; the [Summary File page][summary] says table-based delivery starts with 2018 and is the sole format from the 2022 release. Verify further year- and variable-specific changes before aligning chosen variables. |
| Size | [2024 complete five-year ZIP header][archive]: 12,370,801,169 bytes (about 12.37 GB), the largest single file verified. The same [directory][five-directory] lists 1,198 `.dat` files, about 48.4 GB total by its rounded directory sizes; these are alternate representations of the table data and should not be added to the ZIP estimate. At the 2024 ZIP size, nine editions would be about 111 GB; this is a scale illustration, not an inventory total. Earlier formats, true full-period size and county-only storage options are unverified. A full unfiltered series needs a storage ruling if it cannot fit, before collection. |
| Rate limits | A numeric request limit is not stated in the [file-server robots][filerobots], [Summary File page][summary] or [file directory][five-directory]. The probe spaced calls, checked verified host policies, and did not test thresholds. |
| Needs from Luke | None to use the working [bulk route][five-directory]. No credential, account, consent, payment or manual copy is needed. The §2.9 storage decision, if required for the full source, is separate from proving access. Storage decision: [Q-031](../../../QUESTIONS.md#q-031-open). |
| Result | **Ready.** [Bulk terms][open] pass and the [sample][sample] contains published county values. Technical next steps: inventory earlier sequence files and release days, verify variable-specific breaks and marker definitions, and measure practical storage before snapshot design. |

## Technical outcomes and open checks

- The [generic technical-documentation lead][documents] and [linked sequence-based overview][seq] both returned HTTP 404. No credentials or substitute source were used. The [official vintage directory][inventory] and the [2015 release notice][historic] give a route to the older material without relying on those pages. Test a linked vintage-specific sequence page if the historical route is used. The 404s do not block the 2024 bulk route.
- The [Census data release rules][rules] PDF returned HTTP 200 and its hash and size passed. `pdftotext` is not installed on this worker; the PDF extraction did not run. The saved [suppression landing page][suppression] and direct [sample][sample] support the limited findings above. Extract the PDF and verify the release-specific definitions before use.
- The first shell invocation used `python`; that executable was not available and sent no requests. The probe ran with `python3`. The first county validation used a mistaken minimum row-count expectation of 3,210 and failed. Inspection found 3,199 valid county-or-equivalent rows. The updated check asserts the measured shape with reports by jurisdiction, not full county coverage.
- The [release schedule][schedule] and [2025 Summary File page][table2025] did not show 2021–2025 five-year results. Check them when the schedule changes, rather than substituting the one-year 2025 release.

## Policy and robots evidence

These earlier responses were reused without new requests.

| Evidence | Address | UTC | SHA-256 |
|---|---|---|---|
| [Agency policies](../../row_01/evidence/policies.html) | <https://www.census.gov/about/policies.html> | 2026-12-02T21:46:40+00:00 | `64a9b8fa19800f7f0083c7fbf9f53338f5b210cca76c1ee12b676f72dbaeae84` |
| [Open Government](../../row_01/evidence/open-gov.html) | <https://www.census.gov/about/policies/open-gov.html> | 2026-12-02T21:43:20+00:00 | `d852565863684ce5a7f9f9d97d620cd40499889b16cd4e9e49f5d307173c0f71` |
| [Open Data](../../row_01/evidence/open-data.html) | <https://www.census.gov/topics/research/research-transparency-public-access/open-data.html> | 2026-12-02T21:46:43+00:00 | `93d00da45a86668b8aa8a101f3c934e2bc90a4c89826eb858f59429da626812a` |
| [Citation guidance](../../row_01/evidence/citation.html) | <https://www.census.gov/about/policies/citation.html> | 2026-12-02T21:43:19+00:00 | `57fc505296550fa204f2aef22e9c1fc0e54553f9b8e3e6fb2f3d7223c8199137` |
| [Website robots](../../row_01/evidence/census-robots.txt) | <https://www.census.gov/robots.txt> | 2026-12-02T21:43:01+00:00 | `3e644e79e72fc4eb5fd91d3d35f26fee38a05c13ffb9f36918606c1ca08f3871` |
| [File-server robots](../../row_01/evidence/files-robots.txt) | <https://www2.census.gov/robots.txt> | 2026-12-02T21:43:01+00:00 | `556079bfdc70dd9a582e93f15d6ce906c00338960ece05ef6126e29ada018627` |
| [API terms](../../row_02/evidence/api-terms.html) | <https://www.census.gov/data/developers/about/terms-of-service.html> | 2026-12-02T21:53:35+00:00 | `7c64ac73ad63906ef277ce604822596794200f5dbc97dfb9bbb93228fb10459e` |

## Request evidence

Each manifest gives the UTC request time, exact URL, HTTP status and response headers. GET manifests give the local body name, byte count and SHA-256.

| Request | Method | HTTP | Body bytes | Manifest |
| --- | --- | --- | --- | --- |
| [archive][archive] | HEAD | 200 | HEAD only | [archive.json](evidence/archive.json) |
| [calendar][calendar] | GET | 200 | 345185 | [calendar.json](evidence/calendar.json) |
| [comparison][comparison] | GET | 200 | 399186 | [comparison.json](evidence/comparison.json) |
| [ct-boundaries][ct-boundaries] | GET | 200 | 325897 | [ct-boundaries.json](evidence/ct-boundaries.json) |
| [ct][ct] | GET | 200 | 339749 | [ct.json](evidence/ct.json) |
| [documents][documents] | GET | 404 | 27248 | [documents.json](evidence/documents.json) |
| [five-directory][five-directory] | GET | 200 | 285933 | [five-directory.json](evidence/five-directory.json) |
| [geography][geography] | GET | 200 | 332698 | [geography.json](evidence/geography.json) |
| [historic][historic] | GET | 200 | 352477 | [historic.json](evidence/historic.json) |
| [inventory][inventory] | GET | 200 | 19070 | [inventory.json](evidence/inventory.json) |
| [latest][latest] | GET | 200 | 355145 | [latest.json](evidence/latest.json) |
| [modern-data][modern-data] | GET | 200 | 15330 | [modern-data.json](evidence/modern-data.json) |
| [modern][modern] | GET | 200 | 15316 | [modern.json](evidence/modern.json) |
| [next][next] | GET | 200 | 342935 | [next.json](evidence/next.json) |
| [old-directory][old-directory] | GET | 200 | 15296 | [old-directory.json](evidence/old-directory.json) |
| [pandemic][pandemic] | GET | 200 | 356131 | [pandemic.json](evidence/pandemic.json) |
| [rules][rules] | GET | 200 | 4487276 | [rules.json](evidence/rules.json) |
| [sample][sample] | GET | 200 | 3039296 | [sample.json](evidence/sample.json) |
| [schedule][schedule] | GET | 200 | 337684 | [schedule.json](evidence/schedule.json) |
| [seq][seq] | GET | 404 | 27248 | [seq.json](evidence/seq.json) |
| [summary][summary] | GET | 200 | 356836 | [summary.json](evidence/summary.json) |
| [suppression][suppression] | GET | 200 | 337094 | [suppression.json](evidence/suppression.json) |
| [table2024][table2024] | GET | 200 | 355571 | [table2024.json](evidence/table2024.json) |
| [table2025][table2025] | GET | 200 | 351788 | [table2025.json](evidence/table2025.json) |

[archive]: https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/5YRData.zip
[calendar]: https://www.census.gov/programs-surveys/acs/news/data-releases.html
[comparison]: https://www.census.gov/programs-surveys/acs/guidance/comparing-acs-data.html
[ct-boundaries]: https://www.census.gov/programs-surveys/acs/geography-acs/geography-boundaries-by-year.2022.html
[ct]: https://www.census.gov/programs-surveys/acs/technical-documentation/table-and-geography-changes/2022/5-year.html
[documents]: https://www.census.gov/programs-surveys/acs/technical-documentation/summary-file-documentation.html
[five-directory]: https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/
[geography]: https://www.census.gov/programs-surveys/acs/geography-acs/geography-boundaries-by-year.html
[historic]: https://www.census.gov/programs-surveys/acs/news/data-releases/2015/release.html
[inventory]: https://www2.census.gov/programs-surveys/acs/summary_file/
[latest]: https://www.census.gov/programs-surveys/acs/news/data-releases/2024/release.html
[modern-data]: https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/
[modern]: https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/
[next]: https://www.census.gov/programs-surveys/acs/news/data-releases/2025/release.html
[old-directory]: https://www2.census.gov/programs-surveys/acs/summary_file/2015/
[pandemic]: https://www.census.gov/programs-surveys/acs/news/data-releases/2020/release.html
[rules]: https://www2.census.gov/programs-surveys/acs/tech_docs/data_suppression/ACS_Data_Release_Rules.pdf
[sample]: https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/acsdt5y2024-b08503.dat
[schedule]: https://www.census.gov/programs-surveys/acs/news/data-releases/2025/release-schedule.html
[seq]: https://www.census.gov/programs-surveys/acs/data/summary-file/sequence-based.html
[summary]: https://www.census.gov/programs-surveys/acs/data/summary-file.html
[suppression]: https://www.census.gov/programs-surveys/acs/technical-documentation/data-suppression.html
[table2024]: https://www.census.gov/programs-surveys/acs/data/summary-file.2024.html
[table2025]: https://www.census.gov/programs-surveys/acs/data/summary-file.2025.html
[open]: https://www.census.gov/about/policies/open-gov.html
[policy]: https://www.census.gov/about/policies.html
[cite]: https://www.census.gov/about/policies/citation.html
[apiterms]: https://www.census.gov/data/developers/about/terms-of-service.html
[webrobots]: https://www.census.gov/robots.txt
[filerobots]: https://www2.census.gov/robots.txt
[portal]: https://data.census.gov/cedsci/table?q=acs&y=2024
[api]: https://www.census.gov/data/developers/data-sets/acs-5year.html
[errata]: https://www.census.gov/programs-surveys/acs/technical-documentation/errata.html
[ctlead]: https://www.census.gov/programs-surveys/acs/technical-documentation/table-and-geography-changes/2022/geography-changes.html
[countychanges20]: https://www.census.gov/programs-surveys/geography/technical-documentation/county-changes.html
[countychanges10]: https://www.census.gov/programs-surveys/geography/technical-documentation/county-changes.2010.html

## Checks run

`validate.py` passed for the 24 populated record fields and their reference labels, the 24 request manifests and 23 original body hashes, the 10 MB per-response cap, the configured credential pattern scan, and the 15-column sample with 3,199 unique county identifiers. An independent hash check passed for all seven reused policy and robots files. The estimate and margin-of-error markers occurred in their respective column types. The repository-wide 61-source checks are outside this worktree's task. The older release days, complete suppression definitions, and total period storage have not passed verification.

## Storage assessment

The national 2020–2024 ZIP advertises 12,370,801,169 bytes. The 1,198 loose table files are a separate route, not additional bytes to add to the ZIP. This edition was released in January 2026. Earlier editions differ in format and their total size is unmeasured. Seven lossless parts would fit the planned release-asset size limit for the measured ZIP. No live upload was tested. Storage awaits a separate owner decision; file access remains Ready. See the [evidence](../research_20261203T193537Z-9fe6a610_0b1947e551e9/supplement.md).

If selected, publish the original release files as public GitHub Release assets. Split oversized files losslessly. Keep the ordered parts manifest, reassembly program, hashes, source addresses and provenance in Git. See [Q-031](../../../QUESTIONS.md#q-031-ruled).
