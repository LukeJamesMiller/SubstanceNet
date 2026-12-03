# Row 58: ACS county-to-county migration flows

**Result: Ready by public files, tested by headers only.** The Census Bureau ended county-to-county migration flows after 2016–2020. Starting with 2017–2021, the replacement identifies only the previous state, not the previous county. It cannot extend the county-pair series. [Product guidance][guidance] · [Break in series notice][break]

| Field | Finding |
|---|---|
| Row | 58 in [candidate sources](../../../protocols/candidate_sources.md#flows-and-edges). |
| Source | ACS county-to-county migration flows, published by the U.S. Census Bureau. [Product guidance][guidance] |
| Official pages | [Migration topic][topic], [migration tables][tables], [county-to-county guidance][guidance], [file index][directory], [edition and download inventory](#release-inventory), [2011–2015 documentation landing page][docs15], [2016–2020 documentation landing page][docs20], [2016–2020 methods PDF][methods], [API documentation][api], and [break in series notice][break]. See also [policy provenance](#policy-provenance). |
| Routes | Public XLSX and fixed-width TXT downloads on `www2.census.gov`. Publisher editions link current-residence and previous-residence workbooks and an all-flows text file. The editions also link a distinct in-, out-, net, and gross migration table, and separate county/MCD tables. The former [Census Flows Mapper][mapper] is described in the methods PDF and slated for discontinuation in calendar year 2024 in the break notice; it is not a verified current route. [Census Data API][api] documents the county-pair series 2006–2010 through 2016–2020 under `/data/{year}/acs/flows`; it holds no newer or older county-pair edition than the public files. No separate manual-only route was identified. |
| Barrier | None for [public files](#release-inventory). The [API documentation][api] says, “All data queries to the Census Data API now require an API key.” Use also carries a separate [API agreement][apiterms]. Neither was needed or tested. |
| Terms files | See [policy provenance](#policy-provenance). No file-specific license or condition was stated in the inspected [edition pages](#release-inventory) or [methods PDF][methods]. |
| Terms result | **Pass: attribution for files.** “The U.S. Census Bureau publishes its data as open data, meaning it is freely available for use and re-use by the public.” [Open Government][open]. The unused [API agreement][apiterms] contains another condition: “You agree to indemnify and hold harmless the Census Bureau, its contractors, employees, agents, and the like from and against any and all claims and expenses including attorney's fees, arising out of your use of the API, including but not limited to violation of this Agreement.” Under Q-001, no question is needed for an alternate route that does not hold additional data. This does not apply the row 2 API decision to row 58. |
| Automated access | The [website robots][webrobots] wildcard group has `Disallow: /search-results.html`; the [file host robots][filerobots] has no matching group or wildcard for `SubstanceNet-collector`. Neither disallows the tested paths. The [open-data guidance][open-data] and [product guidance][guidance] state no additional public-file automation provision. The reused [API host reply][apirobots] contained no robots rules; no API calls were sent. |
| Attribution wording | “Use the suggested citation if one is provided with the publication, data, code, or tool.” “Data users who create their own estimates using data from disseminated tables and other data should cite the Census Bureau as the source of the original data only.” “Conclusions drawn from any analysis of these data are the sole responsibility of the performing party.” [Census Bureau citation guidance][cite]. Cite the U.S. Census Bureau, ACS five-year edition, and County-to-County Migration Flows table. A product-specific mandatory citation is not stated in the inspected pages. |
| Test fetch | HEAD [2016–2020 previous-residence workbook][latest] at `2026-12-03T04:21:50.243881+00:00`. HTTP 200; advertised 50,659,510 bytes; XLSX MIME type. [Receipt](evidence/county-2020.json). The [national fixed-width file HEAD](evidence/text-2020.json) returned HTTP 200 and advertised 102,774,967 bytes. Six earlier workbook HEAD requests also returned HTTP 200. All identified national pair files exceed 10 MB, including the smaller [in/out/net/gross workbook listing][ed20] (32.5 MB). No numerical body was requested or validated. |
| Native geography | Directed pair from previous residence county or equivalent to current residence county or equivalent. The [2016–2020 methods PDF][methods], subsection “County-to-County Flow Files,” defines three fixed-width positions each for state and county, including leading zeros, and fields for foreign region and U.S. Island Areas in place of previous state. Appendix A describes county equivalents and says some earlier releases collapsed counties and independent cities. The exact county boundary vintage and county code roster for each edition were not stated in the reviewed documentation or checked against numeric files. |
| Area covered | [Methods PDF][methods], “Coverage and Group Quarters Population” and Appendix A: current residences in all 50 states, the District of Columbia and Puerto Rico, in housing units and group quarters. Origin can be a U.S. county, Puerto Rico municipio, aggregate `ISL` for U.S. Island Areas, or a published foreign region. U.S. Island Areas and foreign countries are not sampled destinations, so outmigration there is unavailable. The 2008–2012 package was the first to identify individual Puerto Rico municipios as origins for moves to the 50 states and District of Columbia; earlier files reported those origins as Puerto Rico as a whole. |
| Native time step | An estimate from five pooled survey years, published annually while the series ran, with a 90 percent margin of error. Respondents aged 1 year and older report current residence and residence one year earlier. The estimate resembles an annual flow over the window, not five annual records and not a five-year sum of moves. It is not the residence-to-workplace flow covered by [row 55](../../row_55/research_20261203T022819Z-35c5d659_7aa9bc56f9c5/record.md). [County-to-county guidance][guidance] · [API description][api] · [Methods PDF][methods] |
| First and last period | 2005–2009 through 2016–2020, twelve overlapping five-year windows on the [product listing][guidance]. The [API][api] begins at 2006–2010. |
| Collection period held | Publication evidence points to six releases in January 2017–December 2025: 2011–2015, 2012–2016, 2013–2017, 2014–2018, 2015–2019 and 2016–2020. The strongest identified candidate for the preceding release is 2010–2014. File and directory timestamps support this inventory but do not establish the first publication dates. Only the 2013–2017 through 2016–2020 windows include survey years within the collection period, and there is no county-to-county survey window ending after 2020. See [release inventory](#release-inventory) and [break notice][break]. |
| Release schedule | Annual overlapping five-year products before discontinuation. This is a special tabulation, not part of the standard annual ACS release. The [break notice][break] and [edition pages](#release-inventory) do not state a fixed month or publication lag. Tested file timestamps are roughly 19–25 months after the in-period survey windows end; these are not measured release lags. `October (x5)` is the candidate list's notebook-origin label, not a Census publication schedule. |
| Revisions | The [break notice][break], [guidance][guidance] and [2016–2020 methods PDF][methods] do not state a revision schedule or provisional/final markers. The HTTP `Last-Modified` timestamps do not establish revision history. |
| History kept | The [Census notice][break] says prior ACS five-year migration flows will remain on its migration topic page in tabular form. The [guide][guidance] retains all 12 ACS edition listings, and seven editions have verified county workbook headers. Earlier copies of the same release and exact retention of corrected files are not stated. |
| Suppression | The [2016–2020 methods PDF][methods], “Disclosure Avoidance” and “Blank Values,” says unstratified flow and mover counts are not suppressed. Characteristic flows in older editions omit small counts under the documented household and group-quarter rules (including one or two people from different households, one or two people in group quarters, or one person in group quarters and the rest from a single household). Complementary suppression is used for MSA and county/MCD characteristic products. Previous-residence characteristic summaries are blank without at least 50 unweighted cases. Blank cells also indicate out-of-scope or nonexistent measures. Characteristic flows suppressed at the pair level and flows with no database records are omitted, not assigned a numerical marker. Census describes the latter as zero-count estimates whose margins cannot be computed with standard replicate variance. Do not infer suppressed values or materialize absent pairs in this access test. |
| Definition breaks | The [methods PDF][methods] shows characteristic breakouts through 2011–2015 but not starting in 2012–2016. Its Appendix A documents the Puerto Rico questionnaire change and interruptions to Puerto Rico data collection from September to December 2017. The [break notice][break] attributes the change to state-to-county origins beginning with 2017–2021 to disclosure avoidance and data quality concerns. The discontinued county/MCD and metro flows and the new state-to-county table do not substitute for county pairs. |
| Size | Six previous-residence workbooks with in-period publication evidence total 323,750,055 advertised bytes; the preceding candidate adds 55,911,832 bytes. The largest measured single file is 102,774,967 bytes (2016–2020 `CtyxCty_US.txt`). Edition pages list all-flows text variants of about 105 to 109.8 MB each within this inventory, so some files may exceed GitHub's single-file limit; check exact sizes and split losslessly if required. The workbook estimate does not assume all formats or characteristics will be collected. [Release inventory](#release-inventory) |
| Rate limits | Not stated for this client in the [file-host robots][filerobots], [website robots][webrobots], or [product guidance][guidance]. Requests were serial. The excluded API may impose limits under its [agreement][apiterms]. |
| Needs from Luke | None for the tested [public file route](#release-inventory). No account, credential, consent screen, payment or manual download. No decision on formats, temporal assignment, or county geography was made. [Q-025](../../../QUESTIONS.md#q-025-open): Decide whether to retain the discontinued county-pair series. |
| Result | **Ready by the [public-file header test](evidence/county-2020.json)** under the over-10-MB rule. Source-specific terms pass. Exact publication dates, older geography, and data contents remain follow-up. |

## Release inventory

The [Census file directory][directory] and HTTP headers record modification dates. The edition pages label survey windows and do not provide a verified first-publication date. The 2010–2014 copy and directory have November 2016 timestamps. The next observed copy and directory have August 2017 timestamps. This makes 2010–2014 the latest verifiable pre-2017 file candidate, not proof that an earlier copy of 2011–2015 never existed. The header-verified sizes below represent one format per edition. Current-residence XLSX, national all-flows fixed-width TXT, and in-, out-, net, and gross migration links are recorded on each edition page. Workbook sort equality, higher-level aggregates and characteristics were not tested.

| Window | Edition | Previous-residence workbook HEAD receipt (records exact URL and time) | Advertised bytes | Last-Modified (UTC) |
|---|---|---|---:|---|
| 2010–2014 | [Table][ed14] | [Receipt](evidence/county-2014.json) | 55,911,832 | 2016-11-15 |
| 2011–2015 | [Table][ed15] | [Receipt](evidence/county-2015.json) | 55,408,563 | 2017-08-10 |
| 2012–2016 | [Table][ed16] | [Receipt](evidence/county-2016.json) | 55,326,459 | 2018-11-27 |
| 2013–2017 | [Table][ed17] | [Receipt](evidence/county-2017.json) | 54,601,375 | 2019-08-29 |
| 2014–2018 | [Table][ed18] | [Receipt](evidence/county-2018.json) | 54,425,733 | 2020-09-03 |
| 2015–2019 | [Table][ed19] | [Receipt](evidence/county-2019.json) | 53,328,415 | 2021-09-02 |
| 2016–2020 | [Table][ed20] | [Receipt](evidence/county-2020.json) | 50,659,510 | 2023-01-26 |

## Policy provenance

The scope of these public file and citation policies and both host robots files was already verified on [row 55](../../row_55/research_20261203T022819Z-35c5d659_7aa9bc56f9c5/record.md#reused-policy-and-robots-evidence). Its originals are saved in row 4. Row 2 supplies the separate, unused API evidence. The checks rehashed the earlier files.

| Saved file | Source address | Retrieved (UTC) | SHA-256 |
|---|---|---|---|
| [census-robots.txt](../../row_04/evidence/census-robots.txt) | [Census website robots][webrobots] | 2026-12-02T22:12:16+00:00 | `3e644e79e72fc4eb5fd91d3d35f26fee38a05c13ffb9f36918606c1ca08f3871` |
| [files-robots.txt](../../row_04/evidence/files-robots.txt) | [Census file-host robots][filerobots] | 2026-12-02T22:12:16+00:00 | `556079bfdc70dd9a582e93f15d6ce906c00338960ece05ef6126e29ada018627` |
| [policies.html](../../row_04/evidence/policies.html) | [Census policies][policies] | 2026-12-02T22:12:31+00:00 | `adc7bdb0071b359cebe92198be11b076a8639fc1e63b113fbd1648b0515d1120` |
| [open-gov.html](../../row_04/evidence/open-gov.html) | [Open Government][open] | 2026-12-02T22:12:37+00:00 | `d8684ec0f949327dd39e0484ab9c006a875df6002a886a44fb8b8c1e96d4a2f7` |
| [open-data.html](../../row_04/evidence/open-data.html) | [Open data guidance][open-data] | 2026-12-02T22:12:35+00:00 | `6874410fc776c7291eb01a1ee7a2847930c9703d1200978c8ab67fe487d5aaf9` |
| [citation.html](../../row_04/evidence/citation.html) | [Census citation guidance][cite] | 2026-12-02T22:12:38+00:00 | `799b93deac114ef8cf7388545b0b17cd9f210004ff3674cde173df33c710361c` |
| [api-terms.html](../../row_02/evidence/api-terms.html) | [Census Data API Terms of Service][apiterms] | 2026-12-02T21:53:35+00:00 | `7c64ac73ad63906ef277ce604822596794200f5dbc97dfb9bbb93228fb10459e` |
| [api-robots.txt](../../row_02/evidence/api-robots.txt) | [API robots address][apirobots] | 2026-12-02T21:53:35+00:00 | `aecf77c56fed985bf4c646d6ce04977e7390a61e1a0b2d2cd4051449b1dc9d6c` |

## Checks and follow-up

See [check output](checks.txt) for the receipt and file checks. The shell command named `python` was unavailable; no request ran in that invocation. `python3` ran all 24 requests. All returned HTTP 200. The PDFs were extracted locally using [Poppler 24.02.0](extract_pdf.cpp), since the `pdftotext` executable and checked Python PDF readers were unavailable. The unmodified responses and receipts are under [evidence](evidence/). Extracted text is a separate review artifact: [methods](methods-2020.txt) and [break notice](break-in-series.txt).

There is no access failure on the verified file route. The size rule prevented numerical inspection. If selected, establish first-publication dates, confirm geography and suppressed or absent rows against the edition-specific layouts, preserve original identifiers and foreign-region markers, and measure the selected files. Do not invent annual flows, outmigration to destinations outside the survey frame, or county origins for the state-to-county replacement. The global summary and question checks are for the coordinator.

[topic]: https://www.census.gov/topics/population/migration.html
[tables]: https://www.census.gov/topics/population/migration/data/tables.html
[guidance]: https://www.census.gov/topics/population/migration/guidance/county-to-county-migration-flows.html
[directory]: https://www2.census.gov/programs-surveys/demo/tables/geographic-mobility/
[docs15]: https://www.census.gov/topics/population/migration/guidance/county-to-county-migration-flows/2011-2015.html
[docs20]: https://www.census.gov/topics/population/migration/guidance/county-to-county-migration-flows/2016-2020.html
[methods]: https://www.census.gov/content/dam/Census/topics/population/migration/guidance-for-data-users/acs-migration-tutorial/2016-2020-Migration-Flows-Documentation.pdf
[break]: https://www2.census.gov/programs-surveys/demo/tables/geographic-mobility/2021/state-to-county-migration-2017-2021/state-to-county-migration-flows/migration-flows-transition-note.pdf
[api]: https://www.census.gov/data/developers/data-sets/acs-migration-flows.html
[mapper]: http://flowsmapper.geo.census.gov/
[ed14]: https://www.census.gov/data/tables/2014/demo/geographic-mobility/county-to-county-migration-2010-2014.html
[ed15]: https://www.census.gov/data/tables/2015/demo/geographic-mobility/county-to-county-migration-2011-2015.html
[ed16]: https://www.census.gov/data/tables/2016/demo/geographic-mobility/county-to-county-migration-2012-2016.html
[ed17]: https://www.census.gov/data/tables/2017/demo/geographic-mobility/county-to-county-migration-2013-2017.html
[ed18]: https://www.census.gov/data/tables/2018/demo/geographic-mobility/county-to-county-migration-2014-2018.html
[ed19]: https://www.census.gov/data/tables/2019/demo/geographic-mobility/county-to-county-migration-2015-2019.html
[ed20]: https://www.census.gov/data/tables/2020/demo/geographic-mobility/county-to-county-migration-2016-2020.html
[latest]: https://www2.census.gov/programs-surveys/demo/tables/geographic-mobility/2020/county-to-county-migration-2016-2020/county-to-county-migration-flows/county-to-county-2016-2020-previous-residence-sort.xlsx
[policies]: https://www.census.gov/about/policies.html
[open]: https://www.census.gov/about/policies/open-gov.html
[open-data]: https://www.census.gov/topics/research/research-transparency-public-access/open-data.html
[cite]: https://www.census.gov/about/policies/citation.html
[webrobots]: https://www.census.gov/robots.txt
[filerobots]: https://www2.census.gov/robots.txt
[apiterms]: https://www.census.gov/data/developers/about/terms-of-service.html
[apirobots]: https://api.census.gov/robots.txt
